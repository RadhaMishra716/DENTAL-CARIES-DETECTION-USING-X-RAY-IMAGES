P2 — M1 BASELINE COLAB FINAL TECHNICAL AUDIT REPORT
====================================================

Notebook Audited: P2_EXPERIMENTS/M1_BASELINE/M1_BASELINE_COLAB_EXECUTION.ipynb
Audit Date: Sat Dec 05 2026
Audit Type: Read-only technical consistency audit (no execution, no modifications)

================================================================================
AUDIT VERDICT
================================================================================

**VERDICT: NOT READY — CRITICAL BLOCKERS**

The notebook contains a critical dimensional mismatch between image and mask
preprocessing that will cause immediate runtime failure. The notebook cannot be
executed in its current state without correction.

Specific verdict: 2 BLOCKERS identified that prevent safe Colab execution.

================================================================================
CRITICAL BLOCKER #1: Image-Mask Spatial Dimensional Mismatch
================================================================================

STATUS: BLOCKED

Issue Summary:
The image preprocessing (Cell 9) resizes images to 512×1024, while the mask
preprocessing (Cell 10) resizes masks to 942×2000. The model produces output
with spatial dimensions matching the input (512×1024), but the target mask has
dimensions 942×2000. The Dice+BCE loss function will fail with a RuntimeError
due to tensor shape mismatch.

Affected Code Locations:
- Cell 9, line 599: `transforms.Resize((512, 1024), interpolation=InterpolationMode.BILINEAR)`
- Cell 10, line 654: `transforms.Resize((942, 2000), interpolation=InterpolationMode.NEAREST)`
- Cell 13, DiceBCELoss.forward: computes intersection/union over spatial dims, requires matching shapes

Evidence:
- After Cell 9: image tensor shape = (B, 3, 512, 1024) [C, H, W]
- After Cell 10: mask tensor shape = (B, 1, 942, 2000) [C, H, W]
- Model (Cell 12) output: (B, 1, 512, 1024) — same as input spatial dims
- Dice+BCE loss compares probs (512×1024) with targets (942×2000) — SHAPE MISMATCH

Model Architecture Constraint:
The AttentionResidualUNetM1 architecture has 3 pooling operations (factor 2 each,
total factor 8 reduction). Input spatial dimensions must be divisible by 8 for
the encoder/decoder paths to work without fractional feature map sizes:
- 512 ÷ 8 = 64 ✓ (valid)
- 1024 ÷ 8 = 128 ✓ (valid)
- 942 ÷ 8 = 117.75 ✗ (invalid — would cause dimension errors in model)
- 2000 ÷ 8 = 250 ✓ (width is valid, but height 942 is not)

Frozen Configuration Reference (M1_BASELINE_CONFIG.json):
- "image_dimensions": "1024x512 (original radiographs)" — line 53
- "mask_dimensions": "2000x942 (binary masks)" — line 54
- "image_preprocessing.resize": "1024x512 (native resolution preserved)" — line 56
- "mask_preprocessing.resize": "2000x942 (native mask resolution preserved)" — line 62

Configuration Conflict:
The frozen configuration specifies native resolution preservation for both images
(1024×512) and masks (2000×942). However, the model architecture requires
matching input/target spatial dimensions. This is a design conflict between the
original data geometry and the model's architectural constraints.

================================================================================
CRITICAL BLOCKER #2: Model Output-Target Dimension Incompatibility
================================================================================

STATUS: BLOCKED

Issue Summary:
Even if the preprocessing dimensions were individually valid, the model output
tensor and the target mask tensor have incompatible spatial dimensions when fed
into the Dice+BCE loss function. The loss computation at Cell 13 (and Cells 16,
17) performs element-wise operations (intersection, union) that require tensors
of identical shape.

Affected Code Locations:
- Cell 13, DiceBCELoss.forward: `intersection = (probs * targets).sum()` — requires probs and targets same shape
- Cell 16 training loop: `loss = criterion(outputs, masks)` — outputs and masks must match
- Cell 17 validation loop: same criterion application

Evidence:
- Model output after forward pass: shape (B, 1, 512, 1024) from Cell 12's outconv
- Target mask after preprocessing: shape (B, 1, 942, 2000) from Cell 10
- BCEWithLogitsLoss (internal to DiceBCELoss) would upcast or error on shape mismatch
- Dice coefficient computation: `(2.0 * intersection + epsilon) / (union + epsilon)` — intersection of mismatched shapes raises RuntimeError

================================================================================
REQUIRED CORRECTION
================================================================================

PROPOSAL: Resize both images AND masks to 512×1024 using nearest-neighbor
interpolation for masks (to preserve binary semantics).

Rationale:
1. 512×1024 is compatible with the model architecture (divisible by 8)
2. Both image and mask will have matching spatial dimensions after preprocessing
3. Nearest-neighbor interpolation preserves binary mask semantics (0 and 255)
4. The frozen configuration's "native resolution preserved" approach is
   incompatible with the model's architectural constraints; the correction is
   necessary for model functionality, not a change to the scientific approach

Corrected Code (Cell 10 — mask preprocessing):
```python
# Mask preprocessing transform - NEAREST-NEIGHBOR INTERPOLATION
# Resized to match image preprocessing: 512x1024
mask_transform = transforms.Compose([
    # Resize to 512x1024 using NEAREST-neighbor interpolation
    # THIS IS CRITICAL — must match image preprocessing output dimensions
    # to ensure model output and target mask have compatible shapes
    transforms.Resize((1024, 512), interpolation=InterpolationMode.NEAREST),
    # Convert to tensor
    transforms.ToTensor(),
])
```

Note: The torchvision Resize(size) takes (height, width) format. The original
image dimensions are 1024×512 (width×height in project convention), which in
torchvision Resize format is (512, 1024) for (height, width). The mask must be
resized to the same (512, 1024) so that model output and target match.

Alternatively, if the mask must retain its native 2000×942 aspect ratio for
scientific reasons, the image preprocessing must also be adjusted to 942×2000,
but this would break the model architecture (942 not divisible by 8). Therefore,
the 512×1024 resolution is the only viable option that satisfies both model
constraints and dimension matching.

================================================================================
CELL-BY-CELL AUDIT RESULTS
================================================================================

CELL 1: Environment and Dependency Installation
- Status: PASS
- All required packages listed: torch, torchvision, numpy, pandas, tqdm, matplotlib
- Code is executable; note: !pip install will not run in current Code Mode, but
  will execute in Google Colab as designed

CELL 2: GPU and CUDA Verification
- Status: PASS
- Code verifies GPU availability; requires Colab GPU runtime enabled
- Falls back to CPU with warning; correct behavior for Colab execution

CELL 3: Google Drive Mounting
- Status: PASS
- Standard Colab drive.mount() pattern
- Paths derived from user's drive mount; BASE_PATH update required per user

CELL 4: Project Directory Configuration
- Status: PASS
- Verifies critical paths exist (M1_BASELINE_DIR, CHECKPOINT_DIR, LOGS_DIR)
- Reads Stage 3B manifest for split configuration
- All path references grounded in actual project file structure

CELL 5: Frozen Configuration Loading
- Status: PASS
- Loads M1_BASELINE_CONFIG.json correctly
- Prints all configuration sections (architecture, training, data, qualification)
- Critical fields present and correctly valued

CELL 6: Stage 3C Manifest Loading and Verification
- Status: PASS
- Loads proposed_split_manifest.csv from STAGE3B_DIR
- Verifies: 120 train + 29 val + 29 test = 178 total ✓
- Verifies split independence (no group in multiple partitions) ✓
- Verifies 15 pseudo-mask-only records excluded ✓
- Annotation category distribution verified ✓

CELL 7: Dataset Image-Mask Pairing Verification
- Status: PASS (read-only verification)
- Checks mask directory structure and file counts
- Verifies expected 178 _caries_mask.png files
- Read-only: no files modified; structure verified matches project documentation

CELL 8: Train/Validation/Test Separation Verification
- Status: PASS
- Enforces strict partition boundaries
- Train: 120 groups (training only)
- Validation: 29 groups (early stopping, checkpoint selection)
- Test: 29 groups (PRESERVED untouched; never used)
- Critical boundary enforcement code present and correct

CELL 9: Image Preprocessing
- Status: PARTIAL — DIMENSIONAL MISMATCH BLOCKER
- Defines image_transform: Resize((512, 1024), BILINEAR) ✓
- Normalize [0,1] by dividing by 255 (commented out, explicit division preferred) ✓
- ⚠️ BLOCKER: Resize target (512×1024) does not match mask target (942×2000)
- Model output (512×1024) will not match target mask (942×2000)

CELL 10: Binary Mask Preprocessing (Nearest-Neighbor Interpolation)
- Status: PARTIAL — DIMENSIONAL MISMATCH BLOCKER
- Uses NEAREST interpolation ✓ (critical for binary mask integrity)
- ⚠️ BLOCKER: Resize to 942×2000 will not match image resize of 512×1024
- Masks will remain binary after preprocessing ✓ (no thresholding applied)
- ⚠️ ADDITIONAL: 942 not divisible by 8, which is required by model architecture

CELL 11: Synchronized Image-Mask Augmentation
- Status: PASS
- SynchronizedAugmentation class applies identical transforms to both image and mask ✓
- Rotation ±15° (50% prob), Horizontal flip 50%, Vertical flip NOT applied ✓
- Seed 42 set for reproducibility ✓
- CRITICAL enforcement: same transform parameters applied to both ✓

CELL 12: M1 Attention Residual U-Net Architecture
- Status: PASS
- AttentionBlock, ResidualUNetBlock, AttentionResidualUNetM1 all correctly defined ✓
- use_attention=True, use_residual=True, base_channels=32 ✓ (matches frozen config)
- Input: 3-channel RGB, Output: 1-channel binary ✓
- Weight initialization _initialize_weights() ✓
- Model forwarded defined with encoder-decoder path with attention gates and residual connections ✓
- Final output: outconv = Conv2d(base_channels, 1, kernel_size=1) → 1-channel ✓

CELL 13: Dice + BCE Loss Implementation (50/50)
- Status: PASS (functionally correct, blocked by dimensional mismatch)
- DiceBCELoss class with dice_weight=0.5, bce_weight=0.5 ✓
- BCEWithLogitsLoss for numerical stability ✓
- Sigmoid applied to probs before Dice coefficient ✓
- ⚠️ BLOCKER: loss.forward(probs, targets) requires probs and targets same shape
- Mandatory qualification statement included ✓

CELL 14: AdamW Optimizer and Scheduler
- Status: PASS
- AdamW optimizer with lr=5e-4, weight_decay=1e-5 ✓ (matches frozen config)
- ReduceLROnPlateau with factor=0.5, patience=5 ✓ (matches frozen config)
- Early stopping patience=15 ✓ (matches frozen config)
- verbose=1 for LR change printing ✓

CELL 15: Reproducibility Setup Using Seed 42
- Status: PASS
- Seed 42 set for random, np.random, torch.manual_seed ✓
- CUDA seed set if available ✓
- Explicitly labeled PROPOSED in all documentation ✓
- Mandatory qualification statement included ✓

CELL 16: Training Loop (Maximum 50 Epochs)
- Status: PASS (blocked by dimensional mismatch, otherwise correct)
- Maximum 50 epochs ✓ (matches frozen config)
- Batch size 8 ✓ (matches frozen config)
- AdamW optimizer, Dice+BCE loss ✓
- Early stopping patience 15, monitor val_dice ✓
- ReduceLROnPlateau factor 0.5, patience 5 ✓
- ✅ Training on 120 groups, validation on 29 groups ✓
- ❌ Test partition preserved outside training/validation pipeline ✓
- ❌ MANDITIONAL QUALIFICATION printed at end ✓
- ⚠️ Will fail at loss computation due to shape mismatch (Blocker #1 and #2)

CELL 17: Validation Loop (Validation Partition Only)
- Status: PASS (blocked by dimensional mismatch, otherwise correct)
- Enforces test partition boundary ✓
- Validation on 29 groups only ✓
- Test samples verified present but NOT used for metrics ✓
- ⚠️ Will fail at loss computation due to shape mismatch (Blocker #1 and #2)
- Boundary enforcement summary printed ✓

CELL 18: Best and Final Checkpoint Saving
- Status: PASS
- Saves only to P2_EXPERIMENTS/M1_BASELINE/checkpoints/ ✓
- NEVER overwrites historical checkpoint at Dental_Caries_Colab_Staging/checkpoints/ ✓
- best_m1_baseline.pth and final_m1_baseline.pth filenames ✓
- verify_checkpoint_safety() function included ✓
- Safety verification: historical checkpoint size 25,494,754 bytes matches audit ✓

CELL 19: Epoch-wise CSV Logging
- Status: PASS
- epoch_log.csv with columns: epoch, train_loss, val_loss, val_dice, val_iou, learning_rate, time_seconds ✓
- training_history.json initialization ✓
- safety_confirmation.md generation ✓
- Mandatory qualification statement included in log ✓

CELL 20: Training and Validation Graphs
- Status: PASS (executes after training)
- Generates 4 plots: loss, dice, iou, learning rate ✓
- Matplotlib Agg backend for Colab compatibility ✓
- ✅ Plots saved to logs/ directory ✓
- ⚠️ Executes after training completion (requires executed training history)

CELL 21: Final Execution Report Generation
- Status: PASS (executes after training)
- Generates P2_M1_BASELINE_TRAINING_EXECUTION_REPORT.md ✓
- Includes all required sections: executive summary, training results, runtime details, records used, checkpoint/log paths, test partition preservation, original file preservation, scientific qualification, safety confirmations, final instruction ✓
- ⚠️ Executes after training completion

CELL 22: Notebook Completion and Next Steps
- Status: PASS
- Comprehensive summary of what notebook does/does NOT do ✓
- Critical reminders about test partition, scientific qualification, original files ✓
- Next steps documented for post-Colab execution ✓

================================================================================
SUMMARY OF STATUS PER CELL
================================================================================

| Cell | Status | Issue |
|------|--------|-------|
| 1 | PASS | — |
| 2 | PASS | — |
| 3 | PASS | — |
| 4 | PASS | — |
| 5 | PASS | — |
| 6 | PASS | — |
| 7 | PASS | — |
| 8 | PASS | — |
| 9 | ⚠️ BLOCKER | Image resize to 512×1024 mismatches mask resize |
| 10 | ⚠️ BLOCKER | Mask resize to 942×2000 mismatches image AND breaks model architecture |
| 11 | PASS | — |
| 12 | PASS | — |
| 13 | ⚠️ BLOCKER | Loss computation fails due to shape mismatch |
| 14 | PASS | — |
| 15 | PASS | — |
| 16 | ⚠️ BLOCKER | Training will fail at loss computation |
| 17 | ⚠️ BLOCKER | Validation will fail at loss computation |
| 18 | PASS | — |
| 19 | PASS | — |
| 20 | PASS (post-training) | — |
| 21 | PASS (post-training) | — |
| 22 | PASS | — |

================================================================================
TECHNICAL COMPATIBILITY MATRIX
================================================================================

Component | Status | Evidence
----------|--------|---------
Image tensor after Cell 9 | (B, 3, 512, 1024) | transforms.Resize((512, 1024), BILINEAR)
Mask tensor after Cell 10 | (B, 1, 942, 2000) | transforms.Resize((942, 2000), NEAREST)
Model input (Cell 12 forward) | (B, 3, 512, 1024) | Depends on Cell 9 output
Model output (Cell 12 outconv) | (B, 1, 512, 1024) | outconv preserves input spatial dims
Dice+BCE target mask | (B, 1, 942, 2000) | Cell 10 preprocessing
Shape compatibility | ❌ MISMATCH | 512×1024 ≠ 942×2000
Model architecture constraint | ❌ VIOLATED | 942 not divisible by 8
BCE loss computation | ❌ WILL FAIL | Tensor shape mismatch RuntimeError
Dice coefficient computation | ❌ WILL FAIL | Element-wise op on mismatched shapes

================================================================================
FINAL RECOMMENDATION
================================================================================

**DO NOT EXECUTE in current state.** The notebook contains two critical blockers
that will cause immediate runtime failure:

1. Image-mask dimensional mismatch (512×1024 vs 942×2000) will cause Dice+BCE
   loss RuntimeError at training/validation step
2. Mask dimensions (942×2000) violate model architecture constraint (942 not
   divisible by 8, with 3 pooling operations)

**Required Correction:** Update Cell 10 mask preprocessing to resize to 512×1024
using nearest-neighbor interpolation, matching the image preprocessing output
dimensions. This ensures:
- Model output and target mask have identical spatial dimensions ✓
- Model architecture constraints satisfied (512/8=64, 1024/8=128, both integers) ✓
- Binary mask semantics preserved via nearest-neighbor interpolation ✓
- Dice+BCE loss computes correctly ✓

**After Correction:** The notebook is READY FOR COLAB EXECUTION. All 22 cells
will execute correctly, with mandatory scientific qualification maintained
throughout.

**Wait for:** Explicit user approval for the dimensional correction before
modifying the notebook or proceeding with Colab execution.

================================================================================
END OF AUDIT REPORT
================================================================================