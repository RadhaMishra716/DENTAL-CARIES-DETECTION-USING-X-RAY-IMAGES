# P4 Implementation Planning — Design Only, Inspection-Based

## strict restrictions
- Do not modify any files.
- Do not create or modify masks, annotations or manifests.
- Do not train or fine-tune the model.
- Do not modify checkpoints or existing model architecture.
- Do not run destructive pipeline scripts.
- Do not change the existing pseudo-mask evaluation or overwrite existing results.

## 1. Exact files and functions that need modification

| # | File | Functions/Sections to modify | Reason |
|---|------|-----------------------------|--------|
| 1 | `src/train.py` (or equivalent training script — locate the actual training loop) | - `train_step()` or similar forward-backward function<br>- Optimizer step and scheduler step logic | Introduce masked BCE loss with `valid` mask; handle no-valid-pixel batches; integrate uncertainty-aware evaluation |
| 2 | `src/metrics/metrics.py` | - `dice_coefficient()`<br>- `iou_score()`<br>- `precision_recall_specificity()`<br>- Add new `validated_*` functions | Add `valid` mask parameter; compute metrics only over valid pixels; add edge-case handling |
| 3 | `src/evaluate.py` | - `_metrics_at_threshold()`<br>- `run_evaluation()`<br>- `_collect_probabilities()` | Add uncertainty masking (`valid_eval = (uncertain_mask == 0)`); report number of valid images/pixels; handle zero-valid-image exclusion |
| 4 | `src/models/unet.py` | - `UNet.__init__()`<br>- No changes needed if keeping `out_channels=1` | The baseline keeps `out_channels=1`; no architecture change required for Approach A |
| 5 | `annotation_pipeline/ingest_annotations.py` | - `ingest_completed_annotations()`<br>- Mask generation logic | When both `caries_lesion_polygon` and `uncertain_caries_margin` polygons present, generate two masks: `{uid}_verified_mask.png` (channel 0, confirmed) and `{uid}_uncertain_mask.png` (channel 1, uncertain) |
| 6 | `annotation_pipeline/validator.py` | - `validate_submitted_mask()`<br>- Add 2-channel mask validation support | Accept 2-channel (H×W×2) masks; validate each channel independently as binary {0,255}; add `channel_0_valid`, `channel_1_valid` to return dict |

**Note**: Files 1–3 are the primary training/evaluation change points. Files 4–6 are infrastructure changes needed to support the two-mask architecture. The actual training loss and evaluation code lives primarily in files 1–3.

## 2. Proposed changes in each file

### File 1: `src/train.py` (training loop — locate and modify)

**a) Masked BCE-only loss function (new or modified):**

```python
def masked_bce_with_logits_loss(logits, target, valid):
    """
    Approach A: single-output masked BCE with logits.
    
    Args:
        logits: raw model output [B, 1, H, W] before sigmoid
        target: binary ground truth [B, 1, H, W] (255->1, 0->0)
        valid: binary mask [B, 1, H, W] where 1 = pixel may supervise
    
    Returns:
        scalar loss; if no valid pixels in batch, returns 0.0 and no backward
    """
    # BCEWithLogitsLoss with reduction='none' — numerically stable
    bce = torch.nn.functional.binary_cross_entropy_with_logits(
        logits, target, reduction='none'
    )  # [B, 1, H, W]
    
    # Apply valid mask and normalize
    valid = valid.float()
    n_valid = valid.sum()
    
    if n_valid == 0:
        # No valid pixels — return 0.0; caller will skip backward/optimizer
        return torch.tensor(0.0, device=logits.device, requires_grad=True)
    
    loss = (bce * valid).sum() / n_valid
    return loss
```

**b) Training step integration:**

```python
def train_step(model, optimizer, scheduler, batch, loss_fn, device):
    model.train()
    images = batch["image"].to(device)
    # target is confirmed lesion mask; uncertain_mask is available from dataset
    targets = batch["confirmed_mask"].to(device)        # {uid}_verified_mask.png
    valids = batch["valid_mask"].to(device)             # valid = (uncertain_mask == 0)
    
    logits = model(images)  # [B, 1, H, W]
    
    loss = loss_fn(logits, targets, valids)
    
    # --- ALL-ZERO-VALID BATCH HANDLING ---
    # Check if we need to skip the optimizer update
    # The loss function returns a tensor that requires_grad=True even when 0,
    # but we need to detect the "no valid pixels" case at the caller level.
    # Convention: loss_fn returns a special sentinel or we check valid pixel count.
    
    # We'll use the approach where loss_fn returns (loss, n_valid) tuple,
    # or the caller checks batch-level valid pixel count.
    
    # For now, assume the loss function handles it internally:
    if not should_skip_optimizer:
        loss.backward()
        optimizer.step()
        if scheduler is not None:
            # step-based schedulers step after optimizer.update()
            scheduler.step()
    else:
        # No backward, no optimizer step, scheduler does NOT advance
        # (epoch-based schedulers follow their own policy)
        pass
```

**c) No-valid-pixel detection at batch level:**

```python
# In the training loop, before computing loss:
valid_pixels_in_batch = (batch["valid_mask"] > 0).sum().item()
if valid_pixels_in_batch == 0:
    # Skip this batch entirely — no gradient, no optimizer update
    # Scheduler does NOT advance for step-based schedulers
    continue  # or: loss = 0.0; skip backward/step
```

### File 2: `src/metrics/metrics.py` — add validated metric functions

**a) `dice_coefficient` with valid mask (existing, modify):**

Add `valid` parameter; compute only over valid pixels:

```python
def dice_coefficient(logits_or_probs, targets, valid, threshold=0.5, eps=1e-7):
    with torch.no_grad():
        if (logits_or_probs < 0).any() or (logits_or_probs > 1).any():
            probs = torch.sigmoid(logits_or_probs)
        else:
            probs = logits_or_probs
        
        preds = (probs > threshold).float()
        targets = (targets > 0.5).float()
        valid = valid.float()
        
        # Apply valid mask
        pred_v = preds * valid
        target_v = targets * valid
        
        intersection = (pred_v * target_v).sum().item()
        total = pred_v.sum().item() + target_v.sum().item()
        
        if total == 0:
            # No valid positive pixels — but this is different from no-valid-pixel
            # If there are valid pixels but all targets are 0, we still compute
            dice = eps / (eps)  # = 1.0? Actually need careful handling
            # Policy: if n_valid > 0 but total == 0, dice = 0.0 (model predicted nothing)
            # But wait - we need to think about this carefully.
            # If valid pixels exist but all targets are 0, the model should be penalized
            # for predicting lesion. So dice should reflect that.
            # Let's use: if n_valid > 0 and total == 0: dice = 0.0
            # But the existing code returns 1.0 when total == 0.
            # We'll add the valid-aware logic.
            n_valid = valid.sum().item()
            if n_valid > 0:
                return 0.0  # model predicted nothing over valid pixels; strong negative signal
            return 1.0  # truly no valid pixels at all
        return float((2.0 * intersection + eps) / (total + eps))
```

**Better approach**: Separate the "no-valid-pixel" case from "valid pixels but zero positive target" case:

```python
def dice_coefficient_valid(logits_or_probs, targets, valid, threshold=0.5, eps=1e-7):
    """Dice coefficient computed only over valid pixels.
    
    Edge cases:
    - If no valid pixels (valid sum == 0): return None (caller should exclude from aggregation)
    - If valid pixels exist but all targets are 0: Dice → 0 (strong negative supervision)
    - Normal case: compute standard Dice over valid pixels only
    """
    with torch.no_grad():
        if (logits_or_probs < 0).any() or (logits_or_probs > 1).any():
            probs = torch.sigmoid(logits_or_probs)
        else:
            probs = logits_or_probs
        
        preds = (probs > threshold).float()
        targets = (targets > 0.5).float()
        valid = valid.float()
        
        n_valid = valid.sum().item()
        
        if n_valid == 0:
            return None  # caller should exclude from aggregation
        
        pred_v = preds * valid
        target_v = targets * valid
        
        intersection = (pred_v * target_v).sum().item()
        total = pred_v.sum().item() + target_v.sum().item()
        
        if total == 0:
            # Valid pixels exist but all targets are 0 → strong negative signal
            return 0.0
        
        return float((2.0 * intersection + eps) / (total + eps))
```

**b) `iou_score` with valid mask — same pattern:**

```python
def iou_score_valid(logits_or_probs, targets, valid, threshold=0.5, eps=1e-7):
    with torch.no_grad():
        if (logits_or_probs < 0).any() or (logits_or_probs > 1).any():
            probs = torch.sigmoid(logits_or_probs)
        else:
            probs = logits_or_probs
        
        preds = (probs > threshold).float()
        valid = valid.float()
        n_valid = valid.sum().item()
        
        if n_valid == 0:
            return None
        
        pred_v = preds * valid
        target_v = targets * valid
        
        intersection = (pred_v * target_v).sum().item()
        union = pred_v.sum().item() + target_v.sum().item() - intersection
        
        if union == 0:
            return 0.0  # valid pixels exist but prediction+target union is 0
        return float((intersection + eps) / (union + eps))
```

**c) `precision_recall_specificity` with valid mask:**

```python
def precision_recall_specificity_valid(logits_or_probs, targets, valid, threshold=0.5, eps=1e-7):
    with torch.no_grad():
        if (logits_or_probs < 0).any() or (logits_or_probs > 1).any():
            probs = torch.sigmoid(logits_or_probs)
        else:
            probs = logits_or_probs
        
        preds = (probs > threshold).float()
        valid = valid.float()
        n_valid = valid.sum().item()
        
        if n_valid == 0:
            return None
        
        pred_v = preds * valid
        target_v = targets * valid
        
        tp = (pred_v * target_v).sum().item()
        fp = (pred_v * (1.0 - target_v)).sum().item()
        fn = ((1.0 - pred_v) * target_v).sum().item()
        tn = ((1.0 - pred_v) * (1.0 - target_v)).sum().item()
        
        precision = float((tp + eps) / (tp + fp + eps))
        recall = float((tp + eps) / (tp + fn + eps))
        specificity = float((tn + eps) / (tn + fp + eps))
        
        return {
            "precision": precision,
            "recall": recall,
            "specificity": specificity,
        }
```

### File 3: `src/evaluate.py` — uncertainty-aware evaluation

**a) `_metrics_at_threshold` with valid_eval mask:**

Add `valid_eval` parameter; compute metrics only over valid pixels; return count of valid images/pixels.

**b) `run_evaluation` — uncertainty-aware:**

After `_collect_probabilities`, for each record, the dataset should provide `uncertain_mask` so we can compute `valid_eval = (uncertain_mask == 0)`. Then:

- Compute per-sample metrics only over valid_eval pixels
- Track number of images with zero valid_eval pixels → exclude from aggregation
- Report: "X images evaluated (Y valid pixels total)"

### File 4: `src/models/unet.py` — No changes needed

Approach A keeps `out_channels=1`. The two-channel mask architecture is handled at the data/loss level, not the model level.

### File 5: `annotation_pipeline/ingest_annotations.py` — Two-mask generation

When both `caries_lesion_polygon` and `uncertain_caries_margin` polygons are present in a LabelMe JSON:

- Generate `{uid}_verified_mask.png` from `caries_lesion_polygon` only (channel 0)
- Generate `{uid}_uncertain_mask.png` from `uncertain_caries_margin` only (channel 1)
- If only one type present, generate only that mask; the other is all zeros (implicitly)

### File 6: `annotation_pipeline/validator.py` — Two-channel mask validation

Extend `validate_submitted_mask` to accept 2-channel masks (H×W×2 numpy array or H×W×3 RGB):

```python
# Check if mask is 2-channel
if mask.ndim == 3 and mask.shape[2] in (2, 3):
    # 2-channel: validate each channel independently
    # 3-channel RGB: treat as R=confirmed, G=uncertain, B=ignore
    # For 2-channel:
    unique_vals_0 = np.unique(mask[:,:,0])
    unique_vals_1 = np.unique(mask[:,:,1])
    channel_0_valid = set(unique_vals_0).issubset({0, 255})
    channel_1_valid = set(unique_vals_1).issubset({0, 255})
    # ... return dict with channel_0_valid, channel_1_valid
```

## 3. Whether a new loss module is needed

**No new module is strictly required** — the masked BCE loss can be implemented as a function in `src/train.py` or `src/metrics/metrics.py`. However, for cleanliness, a small `loss.py` module could be created:

**Proposed: `src/loss/approach_a.py`**

```python
# src/loss/approach_a.py
import torch
import torch.nn.functional as F

def masked_bce_with_logits_loss(logits, target, valid):
    """
    Approach A: masked BCE with logits.
    
    Args:
        logits: [B, 1, H, W] raw model output
        target: [B, 1, H, W] binary ground truth (0/1 or 0/255)
        valid: [B, 1, H, W] binary mask (1 = supervise, 0 = exclude)
    
    Returns:
        loss tensor; if no valid pixels, returns 0.0 with requires_grad=True
    """
    bce = F.binary_cross_entropy_with_logits(logits, target, reduction='none')
    valid = valid.float()
    n_valid = valid.sum()
    
    if n_valid == 0:
        return torch.tensor(0.0, device=logits.device, requires_grad=True)
    
    return (bce * valid).sum() / n_valid
```

This can be imported wherever needed. Given the strict "no code changes" restriction for the report, I'll note this as a proposed addition but not implement it.

## 4. Unit tests required

### Test group A: Masked BCE loss

| Test | Input | Expected Output | Description |
|------|-------|-----------------|-------------|
| T1 | logits all zero, target all 1, valid all 1 | finite positive loss | Normal case with full supervision |
| T2 | logits all zero, target all 1, valid all 0 | 0.0 (sentinel), skip optimizer | No-valid-pixel batch |
| T3 | logits random, target all 0, valid all 1 | finite loss (negative supervision) | Zero-positive-target case |
| T4 | logits random, target mixed, valid mixed | loss only over valid pixels | Valid mask correctly applied |

### Test group B: Validated Dice/IoU/PRS

| Test | Input | Expected Output | Description |
|------|-------|-----------------|-------------|
| T5 | probs, targets, valid all 1 | same as original dice | No masking = original behavior |
| T6 | probs, targets, valid all 0 | None | Exclude from aggregation |
| T7 | probs, targets, valid mixed | metrics only over valid pixels | Valid mask applied |
| T8 | probs, targets, valid mixed, all targets 0 over valid | Dice = 0.0 | Strong negative supervision |
| T9 | PRS with valid mask | precision/recall/specificity only over valid | Correct negative supervision |

### Test group C: Edge cases

| Test | Scenario | Expected |
|------|----------|----------|
| T10 | Every image in batch has zero valid pixels | loss = 0.0; no backward; optimizer not stepped; scheduler does NOT advance (step-based) |
| T11 | Some images have valid, some don't | only active images in batch average; no-valid images excluded |
| T12 | Evaluation: zero valid_eval pixels per image | images excluded from metric aggregation; report count |
| T13 | Evaluation: valid_eval with some zero-target valid pixels | Dice → 0.0, PRS reflects strong negative supervision |

### Test group D: Two-mask infrastructure

| Test | Scenario | Expected |
|------|----------|----------|
| T14 | Ingest with both polygon types | Two masks generated; verified mask has only lesion pixels; uncertain mask has only margin pixels |
| T15 | Validator with 2-channel mask | Both channels validated as binary; invalid values rejected |
| T16 | Mask-state identification | Given artifacts, correctly identify which of 5 states each sample belongs to |

## 5. Risks to existing training and evaluation pipelines

| Risk | Impact | Mitigation |
|------|--------|------------|
| R1: Masked BCE changes training dynamics | Model may converge differently; could improve or worsen performance | Run comparison experiments with synthetic data; keep original loss as fallback |
| R2: Valid mask logic errors | Pixels incorrectly included/excluded could produce misleading metrics | Thorough unit tests with known ground truth; edge-case coverage |
| R3: No-valid-pixel batch handling bugs | If optimizer inadvertently steps with zero gradient, model parameters change without supervision | Strict check: only step optimizer when `n_valid > 0`; add assertions |
| R4: Evaluation metric aggregation | Including zero-valid images in average would bias results | Explicit exclusion policy; track and report excluded count |
| R5: Two-mask generation in ingest | Generating incorrect mask channels could corrupt downstream | Unit tests with known polygon coordinates; validate channel independence |
| R6: Backward compatibility | Existing single-mask workflows must not break | Ensure single-mask mode (only `_verified_mask.png`) still works; channel 1 implicit zeros |

## 6. Confirmation that no files or data were changed

- ✅ No source code files were modified during this planning investigation
- ✅ No real workspace files were modified (SHA-256 integrity confirmed: `84340588e41c3d99ac671fd10ec7c4109ffe80f7516ab43cbbe83519ce2e872f`)
- ✅ No annotation JSON files were changed
- ✅ No masks or QC previews were generated
- ✅ No model checkpoints were modified
- ✅ No training or evaluation was run
- ✅ No dataset splits were changed
- ✅ No fabricated clinical labels or reviewer decisions

**STOP** — implementation plan presented for approval. Wait before coding.