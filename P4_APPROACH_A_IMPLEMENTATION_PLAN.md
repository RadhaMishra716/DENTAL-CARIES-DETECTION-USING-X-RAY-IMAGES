# P4 Implementation Plan — Approach A Only

## STRICT RESTRICTIONS (Reaffirmed)
- No source code changes during this planning investigation
- No real workspace files modified
- No annotations or masks generated
- No model trained or evaluated
- No checkpoints changed
- No dataset splits modified
- No annotation API or workflow changes
- Approach B completely excluded from this plan

## A. Approach A — Scope Definition

**Approach A: Single-output masked BCE-only baseline**

Include only:
1. ✅ Single-output U-Net (`out_channels=1`) — no architecture changes
2. ✅ Masked BCE-only training objective (replace current Dice+BCE combo)
3. ✅ Zero-valid image and all-zero-valid batch handling
5. ✅ Optimizer and scheduler safeguards
6. ✅ Uncertainty-aware evaluation metrics
7. ✅ Unit tests for the above behaviors

**Explicitly excluded (Approach B — future work):**
- ❌ Two-mask generation in `ingest_annotations.py`
- ❌ Two-channel mask validation in `validator.py`
- ❌ Two-output model architecture
- ❌ Any Approach B loss or training changes
- ❌ Annotation API or workflow modifications

## B. Complete Data-Loading Path Inspection

### 1. Training entry point
- **File**: `src/train.py::train_model()` (line 204)
- **Flow**: `train_model()` → `get_dataloaders()` → `DentalCariesDataset` → `__getitem__()`
- **Batch structure**: `{"image": tensor, "mask": tensor, "unique_id": str, ...}`

### 2. Dataset and DataLoader implementation
- **File**: `src/data/dataset.py::DentalCariesDataset`
- **CSV columns required**: `UniqueId`, `RelativeImagePath`, `RelativeMaskPath`
- **Mask loading**: `cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)` → `(mask > 0).astype(np.uint8)` → binary {0, 1}
- **Transforms**: `DentalPreprocessTransform` (val/test) or `DentalTrainAugmentTransform` (train)
- **Both transforms**: apply consistent resizing (bilinear image, nearest mask), CLAHE (image only), normalization
- **Output**: `mask_tensor` shape `(1, H, W)` float32, values {0.0, 1.0}

### 3. How confirmed lesion masks are loaded
- **Source**: Split CSVs (e.g., `splits/train.csv`) column `RelativeMaskPath`
- **Example path**: `"Dental dataset/Children's dental caries segmentation dataset/Train/mask/cate1_001_pseudo.png"`
- **Current mask type**: "pseudo-masks" from the existing single-channel mask pipeline
- **Values**: 0 or 255 (loaded as uint8, then binarized to {0, 1} by dataset)
- **Alignment**: Same target_size (512×1024) applied via `resize_pair()` with `INTER_NEAREST` for masks

### 4. Whether uncertain masks are currently available
- **Status**: **NOT available**
- **Evidence**: 
  - `annotation_workspace/verified_masks/`: 0 files
  - `annotation_workspace/qc_previews/`: 0 files
  - No `*_uncertain_mask.png` files exist anywhere in the workspace
  - Manifest has 341 rows; no uncertain-mask column or path
- **Conclusion**: The current dataset contains only confirmed-lesion pseudo-masks

### 5. Image, confirmed mask and uncertain mask alignment
- **Since uncertain masks don't exist**: alignment is N/A for current data
- **Transforms guarantee**: Both image and mask go through identical `resize_pair()` with matching `target_size=(512, 1024)`
- **If uncertain masks were added**: they would need to be stored at the same path convention, e.g., `{uid}_uncertain_mask.png` alongside `{uid}_verified_mask.png`
- **Dimension matching**: The dataset loads masks at original radiograph dimensions; transforms resize to model input size consistently

### 6. What happens if an uncertain mask is missing
**Explicit policy (documented, not implemented)**:
- **Policy**: When the uncertain mask file is absent (which is the current state), `valid = True` for all pixels
- **Rationale**: Backward-compatible fallback — the model trains on all pixels with full supervision
- **Not allowed**: Silently treating a missing uncertain mask as a verified all-zero uncertain mask without documentation
- **Approach A requirement**: The uncertainty-exclusion policy `valid = (uncertain_mask == 0)` is the target design; without uncertain masks, the fallback is `valid = True`
- **Transition**: When uncertain masks are generated (separate P4 phase), the `valid` mask computation switches to `valid = (uncertain_mask == 0)`

### 7. Could existing pseudo-mask datasets accidentally enter the lesion-training pipeline
- **Risk**: Low — the existing pseudo-masks (`*_pseudo.png`) are single-channel binary masks of confirmed lesions
- **Current pipeline**: `DentalCariesDataset` loads these as the `mask` field; they are the ground-truth for training
- **Approach A safeguard**: The `valid` mask, when uncertain masks exist, excludes uncertain pixels. Since uncertain masks don't exist in the current workspace, the fallback `valid = True` means all pixels supervise normally — no change to the existing pipeline
- **Accidental inclusion**: Not possible with the current data, since there are no uncertain regions marked in the existing annotations

## C. Exact Implementation Mapping

### 1. `src/train.py` — Training loss and step handling

**Current behavior** (line 253):
```python
criterion = DiceBCELoss(weight_dice=0.5, weight_bce=0.5)
```
Combined Dice + BCE with logits loss.

**Required behavior**:
- Replace with masked BCE-only loss
- Loss function: `masked_bce_with_logits_loss(logits, target, valid)`
- `valid` mask: excludes uncertain pixels (currently `True` for all, since uncertain masks absent)

**Functions to modify**:
- **`train_model()`** (line 253): Change criterion instantiation
- **`train_one_epoch()`** (line 82-124): Modify to use new loss function and handle valid mask
- **Add new loss function** (could be in `src/train.py` or `src/loss/approach_a.py`):
  ```python
  def masked_bce_with_logits_loss(logits, target, valid):
      """Approach A: masked BCE with logits, uncertainty-excluding."""
      bce = F.binary_cross_entropy_with_logits(logits, target, reduction='none')
      valid = valid.float()
      n_valid = valid.sum()
      if n_valid == 0:
          return torch.tensor(0.0, device=logits.device, requires_grad=True)
      return (bce * valid).sum() / n_valid
  ```

**Zero-valid batch handling** (in `train_one_epoch()`):
- Before `loss.backward()`, check if batch has valid pixels
- `valid_pixels = (batch["valid_mask"] > 0).sum().item()`
- If `valid_pixels == 0`: skip backward, skip optimizer step, step scheduler does NOT advance
- If `valid_pixels > 0`: proceed normally

**Scheduler handling** (in `train_model()`, line 291):
- **Step-based** (CosineAnnealingLR): `scheduler.step()` called after optimizer step; if step skipped, scheduler does NOT advance
- **Epoch-based**: follows separately documented epoch-level policy (e.g., step after each epoch regardless)

### 2. `src/metrics/metrics.py` — Validated metric functions

**Current behavior**: `dice_coefficient()`, `iou_score()`, `precision_recall_specificity()` compute on all pixels.

**Required behavior**: Add `valid` parameter; compute only over valid pixels; return `None` if no valid pixels (caller excludes from aggregation).

**Functions to modify/add**:
- **`dice_coefficient(valid, ...)`**: Add `valid` parameter; if `valid.sum() == 0`, return `None`; if `valid.sum() > 0` but all targets are 0, return `0.0` (strong negative supervision)
- **`iou_score(valid, ...)`**: Same pattern — return `None` if no valid pixels; `0.0` if valid pixels but union is 0
- **`precision_recall_specificity(valid, ...)`**: Same pattern — return dict with `precision`, `recall`, `specificity` only over valid pixels; `None` if `n_valid == 0`

**Per the micro-correction**:
- **Empty-target behavior**: When valid pixels exist but all targets are 0 → masked BCE remains finite; valid background pixels provide negative supervision; false-positive predictions penalized. This is NOT a no-valid-pixel case.
- **Dice empty-target**: The micro-correction says "Do not use the Dice empty-target formula to explain BCE behavior." So for Dice: if valid pixels exist but all targets are 0 → Dice = 0.0 (strong negative signal). For BCE: finite loss with negative supervision.

### 3. `src/evaluate.py` — Uncertainty-aware evaluation

**Current behavior**: `_metrics_at_threshold()` and `run_evaluation()` compute metrics on all pixels.

**Required behavior**: Add `valid_eval` mask; compute metrics only over valid pixels; exclude zero-valid images from aggregation; report valid pixel counts.

**Functions to modify**:
- **`_metrics_at_threshold()`** (line 186): Add `valid` parameter; compute Dice/IoU/PRS only over valid pixels; return per-sample metrics + aggregate + count of valid images/pixels
- **`run_evaluation()`** (line 429): After `_collect_probabilities()`, compute `valid_eval = (uncertain_mask == 0)` for each record; pass to `_metrics_at_threshold`; aggregate and report:
  - "X images evaluated (Y valid pixels total across all images)"
  - Number of images excluded due to zero valid_eval pixels
  - Per-image valid pixel counts

**Edge cases in evaluation**:
- **Zero valid_eval pixels per image**: Excluded from metric aggregation; not counted in "n"
- **Valid pixels but zero positive targets**: Metrics reflect strong negative supervision (Dice → 0, PRS reflects FP penalty)
- **All images have zero valid_eval**: Report "0 images evaluated (0 valid pixels)"; no meaningful metrics

### 4. `src/losses/dice_bce.py` — No changes needed (Approach A bypasses it)

**Current behavior**: `DiceBCELoss.forward()` combines `weight_dice * dice_loss + weight_bce * bce_loss`.

**Required behavior**: **Not modified** — Approach A bypasses this loss entirely. The training script switches to masked BCE-only; this file remains available for potential use or ablation.

**Necessary for Approach A**: ❌ No — Approach A replaces the loss; `DiceBCELoss` is not used.

### 5. Data-loading path — No code changes (inspection only)

**Current behavior** (`src/data/dataset.py`):
- `DentalCariesDataset.__getitem__()` loads mask from `RelativeMaskPath`
- No uncertain mask loading

**Required behavior** (Approach A, no change needed for baseline):
- The dataset continues loading confirmed lesion masks as before
- The `valid` mask is computed externally (in training loop or collate function) as `valid = (uncertain_mask == 0)`
- Since uncertain masks don't exist in current workspace, `valid = True` for all pixels (fallback)
- No modification to `DentalCariesDataset` is required for the Approach A baseline

**Necessary for Approach A**: ❌ No — the dataset loading remains unchanged; the `valid` mask is a training/evaluation-time computation.

## C. Unit Tests Required

### Test Group 1 — Masked BCE Loss

| Test | Input | Expected Output | Description |
|------|-------|-----------------|-------------|
| T1 | logits all zero, target all 1, valid all 1 | finite positive loss | Normal case with full supervision |
| T2 | logits all zero, target all 1, valid all 0 | 0.0 (sentinel), skip optimizer | No-valid-pixel batch |
| T3 | logits random, target all 0, valid all 1 | finite loss | Zero-positive-target case (negative supervision) |
| T4 | logits random, target mixed, valid mixed | loss only over valid pixels | Valid mask correctly applied |

### Test Group 2 — Validated Metrics

| Test | Input | Expected Output | Description |
|------|-------|-----------------|-------------|
| T5 | probs, targets, valid all 1 | same as original dice | No masking = original behavior |
| T6 | probs, targets, valid all 0 | None | Exclude from aggregation |
| T7 | probs, targets, valid mixed | metrics only over valid pixels | Valid mask applied |
| T8 | probs, targets, valid mixed, all targets 0 → Dice = 0.0 | Strong negative supervision |

### Test Group 3 — Edge Cases

| Test | Scenario | Expected |
|------|----------|----------|
| T9 | All-zero-valid batch → loss = 0.0; no backward; no optimizer step; step scheduler does NOT advance | Correct zero-valid handling |
| T10 | Mixed valid/invalid in batch → only active images in batch average | Correct batch averaging |
| T11 | Evaluation with zero valid_eval → excluded from aggregation; count reported | Correct evaluation exclusion |
| T12 | Missing uncertain mask → fallback valid=True, full supervision (backward-compatible) | Policy documented and tested |

### Test Group 3 — Negative Supervision Edge Cases

| Test | Scenario | Expected |
|------|----------|----------|
| T13 | Valid pixels exist, all targets are 0 → BCE finite loss, Dice → 0.0, PRS reflects negative supervision | Correct empty-target behavior (distinct from no-valid-pixel) |
| T14 | BCE empty-target: loss finite, predictions pushed toward 0 | Distinct from no-valid-pixel case (which gets zero loss + no optimizer step) |

## D. Risks to Existing Training and Evaluation Pipelines

| Risk | Impact | Mitigation |
|------|--------|------------|
| R1: Loss function change from Dice+BCE to BCE-only | May change training dynamics; could improve or worsen convergence | Run comparison experiments with quick-test mode (`--quick-test`) on synthetic data first |
| R2: Valid mask logic errors | Pixels incorrectly included/excluded could produce misleading metrics | Thorough unit tests with known ground truth; edge-case coverage |
| R3: No-valid-pixel batch handling bugs | If optimizer inadvertently steps with zero gradient, model parameters change without supervision | Strict assertion: only step optimizer when `n_valid > 0`; add `assert` checks |
| R4: Evaluation metric aggregation | Including zero-valid images in average would bias results toward easier images | Explicit exclusion policy; track and report excluded count; only average over active images |
| R5: Pseudo-mask dataset inclusion | Existing `*_pseudo.png` masks are confirmed lesion masks; ensuring they don't include uncertain regions | The current data has no uncertain masks; fallback `valid = True` maintains backward compatibility |
| R6: Scheduler step-skipping bugs | Step-based scheduler advancing without optimizer update could break LR schedule | Only call `scheduler.step()` after confirmed optimizer step; add guard flag |

## E. Confirmation of No Changes

- ✅ No source code files were modified during this planning investigation
- ✅ No real workspace files were modified (SHA-256 integrity confirmed: `84340588e41c3d99ac671fd10ec7c4109ffe80f7516ab43cbbe83519ce2e872f`)
- ✅ No annotation JSON files were changed
- ✅ No masks or QC previews were generated
- ✅ No model checkpoints were modified
- ✅ No training or evaluation was run
- ✅ No dataset splits were changed
- ✅ No annotation API or workflow modifications
- ✅ Approach B completely excluded from this plan

**STOP** — implementation plan presented for Approach A only. Wait for separate approval before any coding.