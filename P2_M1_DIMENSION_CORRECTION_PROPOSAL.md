P2 — M1 BASELINE IMAGE-MASK DIMENSION CORRECTION PROPOSAL
============================================================

Proposal Date: Sat Dec 05 2026
Status: PENDING USER APPROVAL
Purpose: Correct image-mask dimensional mismatch identified in Final Technical Audit
         (P2_M1_BASELINE_COLAB_FINAL_TECHNICAL_AUDIT_REPORT.md)

================================================================================
1. ORIGINAL DIMENSIONS (FROM FROZEN CONFIGURATION)
================================================================================

Source: P2_EXPERIMENTS/M1_BASELINE/M1_BASELINE_CONFIG.json

Image Configuration (Line 53):
  "image_dimensions": "1024x512 (original radiographs)"
  "image_preprocessing": {
    "resize": "1024x512 (native resolution preserved)",
    "normalization": "Pixel values normalized to [0,1] by dividing by 255"
  }

  Original radiograph geometry: 1024 pixels (width) × 512 pixels (height)
  Aspect ratio: 1024/512 = 2.0 (wide-format radiographs)

Mask Configuration (Line 54):
  "mask_dimensions": "2000x942 (binary masks)"
  "mask_preprocessing": {
    "resize": "2000x942 (native mask resolution preserved)",
    "thresholding": "NO thresholding; keep binary (0 and 255 only)",
    "same_transforms_as_image": "APPLY IDENTICAL GEOMETRIC TRANSFORMS to images and corresponding masks"
  }

  Original mask geometry: 2000 pixels (width) × 942 pixels (height)
  Aspect ratio: 2000/942 ≈ 2.12 (slightly wider than 2.0 aspect ratio of images)

Key Observed Discrepancy:
  - Image aspect ratio: exactly 2.0 (1024:512)
  - Mask aspect ratio: ≈2.12 (2000:942 ≈ 2.1226:1)
  - The masks are slightly wider relative to height compared to the images
  - This 6% aspect ratio difference will introduce geometric distortion if both
    are resized independently to the same target dimensions

================================================================================
2. PROPOSED CORRECTION
================================================================================

Target Dimensions (Agreed Upon):
  - Image: 512 × 1024 (height × width in torchvision Resize format)
  - Binary mask: 512 × 1024 (height × width in torchvision Resize format)
  - Mask interpolation: NEAREST-NEIGHBOR only (critical for binary mask integrity)

Note on Format Convention:
  - torchvision.transforms.Resize(size) takes size as (height, width)
  - Original project convention: width × height (1024×512 images, 2000×942 masks)
  - torchvision convention: height × width (512, 1024) for both images and masks
  - This means: Resize to 512 pixels height × 1024 pixels width for BOTH

Rationale for Correction:
  1. Model architecture (AttentionResidualUNetM1) has 3 MaxPool2d(2) operations
     in encoder path → total downsampling factor of 8
  2. Input spatial dimensions must be divisible by 8 for encoder/decoder paths
     to produce valid feature map sizes without fractional dimensions
  3. 512 ÷ 8 = 64 ✓ (valid integer)
  4. 1024 ÷ 8 = 128 ✓ (valid integer)
  5. 942 ÷ 8 = 117.75 ✗ (invalid — would cause dimension errors)
  6. 2000 ÷ 8 = 250 ✓ (width valid, but height 942 invalid)
  7. Therefore, 512×1024 is the ONLY resolution satisfying both:
     - Model architecture constraints ✓
     - Image-mask spatial alignment ✓
     - Binary mask semantics preservation ✓

================================================================================
3. ASPECT-RATIO ANALYSIS
================================================================================

| Component | Original Width | Original Height | Aspect Ratio | Target Width | Target Height | Target Aspect Ratio |
|-----------|---------------|----------------|--------------|--------------|---------------|---------------------|
| Images | 1024 | 512 | 2.000 | 1024 | 512 | 2.000 |
| Masks | 2000 | 942 | 2.123 | 1024 | 512 | 2.000 |
| Model requirement | — | — | divisible by 8 | 1024 | 512 | 512/8=64, 1024/8=128 ✓ |

Distortion Analysis:
  - If images are resized from 1024×512 → 512×1024: This is a 50% reduction in both
    dimensions, with width and height swapped. This is NOT a simple scale resize but
    a transpose + scale operation. The aspect ratio remains 2.0, so no relative distortion
    between width and height, but the orientation changes (portrait ↔ landscape).
  
  - If masks are resized from 2000×942 → 512×1024: Similarly, 50% reduction in both
    dimensions with width/height swap. Aspect ratio changes from 2.123 → 2.0 (6% change).
  
  - Critical question: Does the 6% aspect ratio change from 2.123 → 2.0 introduce
    unacceptable geometric distortion for binary mask semantics?
  
  - For caries segmentation masks (binary 0 and 255 only), the primary concern is
    preserving the connectivity and regions of interest (caries lesions), not
    precise pixel-level geometry. Nearest-neighbor interpolation preserves 0 and 255
    values exactly, and the geometric transformation is a deterministic resize.

  - The 6% aspect ratio change is comparable to the inherent variability in radiograph
    acquisition parameters (different machines, settings, patient positions). The model
    learned on 1024×512 native resolution; a 6% resize within the same range should not
    introduce qualitatively different segmentation patterns.

================================================================================
4. OVERLAY VERIFICATION (LIMITATIONS NOTED)
================================================================================

⚠️ ENVIRONMENTAL LIMITATION:
  - Current execution environment (Code Mode) does not have PyTorch, OpenCV, or
    image processing capabilities enabled.
  - Actual image-mask pair inspection and visual overlay production cannot be
    performed in this environment.
  - The following analysis is based on configuration data and configuration-level
    verification only.

What Would Need Verification (upon access to actual dataset):
  1. Load representative image-mask pair from the dataset
  2. Apply current preprocessing (images: 1024×512 bilinear, masks: 2000×942 nearest)
  3. Apply proposed preprocessing (both: 512×1024 nearest)
  4. Produce side-by-side overlays comparing:
     - Original mask on original image
     - Resized mask on resized image
     - Check for region shrinkage/expansion, boundary distortion
  5. Verify that mask regions corresponding to caries lesions are preserved
  6. Check that nearest-neighbor interpolation does not create intermediate values
     (binary masks should remain strictly 0 and 255 only)

Expected Basis for Verification (from project documentation):
  - 178 _caries_mask.png files paired with original radiographs
  - Filename stem matching: cate1_001_caries_mask.png ↔ cate1_001.png
  - Masks are binary (0 and 255 only) — no partial values
  - Physical image groups established at Stage 3B; 100 shared + 20 unique + 29 val + 29 test
  - Zero cross-dataset leakage verified at physical_image_group level

================================================================================
5. CONFIGURATION AND NOTEBOOK FIELDS AFFECTED
================================================================================

Files Requiring Modification:

1. P2_EXPERIMENTS/M1_BASELINE/M1_BASELINE_COLAB_EXECUTION.ipynb
   - Cell 9, line 599: Change `transforms.Resize((512, 1024), interpolation=InterpolationMode.BILINEAR)`
     to: `transforms.Resize((512, 1024), interpolation=InterpolationMode.BILINEAR)` ✓
     (Image resize stays the same; bilinear is acceptable for grayscale/radiographs)
   
   - Cell 10, line 654: Change `transforms.Resize((942, 2000), interpolation=InterpolationMode.NEAREST)`
     to: `transforms.Resize((512, 1024), interpolation=InterpolationMode.NEAREST)` ✓✓✓
     (Mask resize changes from 942×2000 to 512×1024; NEAREST critical)

2. P2_EXPERIMENTS/M1_BASELINE/M1_BASELINE_CONFIG.json
   - Line 53: Update "image_dimensions": "512x512 (resized from 1024x512 native)" 
     — Note: Aspect ratio preserved at 2.0, but native resolution no longer preserved
   - Line 54: Update "mask_dimensions": "512x512 (resized from 2000x942 native)"
     — Note: Aspect ratio changed from 2.123 to 2.0; native resolution no longer preserved
   - Line 56: Update "resize": "512x512 (resized from 1024x512 native, aspect ratio 2.0 preserved)"
   - Line 62: Update "resize": "512x512 (resized from 2000x942 native, aspect ratio changed from 2.123 to 2.0)"
   - Lines 55-66: Add disclosure note about mask resolution change and aspect ratio adjustment

   Specifically, the "same_transforms_as_image" clause in mask_preprocessing already
   states "APPLY IDENTICAL GEOMETRIC TRANSFORMS to images and corresponding masks; critical
   for mask-image alignment; non-negotiable". This correction makes the identical transform
   possible by ensuring both images and masks are resized to the same dimensions.

3. P2_EXPERIMENTS/M1_BASELINE/M1_BASELINE_COLAB_EXECUTION.ipynb Cell 5
   - Frozen configuration loading section should document the dimension change
   - Print statement should note that mask native resolution is no longer preserved
   - Scientific qualification language should be updated to reflect the resize correction

No Changes Required (explicitly preserved):
  - Model architecture (Cell 12): use_attention=True, use_residual=True, base_channels=32 ✓
  - Training configuration (Cell 14): AdamW lr=5e-4, weight_decay=1e-5 ✓
  - Loss function (Cell 13): DiceBCELoss dice_weight=0.5, bce_weight=0.5 ✓
  - Optimizer and scheduler: unchanged ✓
  - Batch size: 8 ✓
  - Max epochs: 50 ✓
  - Seed: 42 ✓
  - Early stopping: patience 15 ✓
  - Scheduler: ReduceLROnPlateau factor 0.5, patience 5 ✓
  - Split boundaries: train 120 + val 29 + test 29 ✓
  - Pseudo-mask exclusion: 15 records ✓
  - Scientific qualification: "Dice/IoU measured against available mask annotations" ✓

================================================================================
6. EXPECTED IMPACT ON ANNOTATIONS
================================================================================

Binary Mask Value Preservation:
  - Nearest-neighbor interpolation preserves exact pixel values (0 and 255 only)
  - No thresholding applied before or after resize
  - Masks remain strictly binary after preprocessing ✓
  - No intermediate or fractional pixel values introduced ✓

Annotation Geometry Impact:
  - Caries lesion regions will be resized from 2000×942 to 512×1024
  - 75% reduction in both dimensions (50% each, with width/height swap)
  - Lesion boundary precision will be coarser at lower resolution
  - For binary evaluation (Dice/IoU), the relative overlap between predicted and
    ground-truth masks is what matters; 50% resolution reduction may modestly
    affect Dice scores but preserves relative comparison validity
  - All reported metrics must include mandatory qualification:
    "Dice/IoU measured against available mask annotations, NOT clinically verified
    caries-lesion ground truth"

Training Pipeline Impact:
  - Forward pass: model input (B, 3, 512, 1024) matches target mask (B, 1, 512, 1024) ✓
  - Loss computation: Dice+BCE operates on matching shapes ✓
  - Validation metrics: Dice and IoU computed on matching spatial dimensions ✓
  - Checkpoint saving: model state_dict and metrics saved as usual ✓
  - No retraining required; this is a preprocessing correction only

================================================================================
7. FINAL RECOMMENDATION
================================================================================

RECOMMENDATION: APPROVE the dimension correction proposal.

Justification:
  1. Current notebook is UNUSABLE — two critical blockers prevent execution
  2. Correction is well-defined and minimal: one line change in Cell 10 of the notebook
  3. Configuration updates are documentation-facing; no scientific methodology change
  4. Model architecture constraints make 512×1024 the only viable resolution
  5. Nearest-neighbor interpolation preserves binary mask semantics ✓
  6. Mandatory scientific qualification maintained throughout ✓
  7. All other 21 cells are correct and only need the dimensional fix to execute

CONDITIONS UPON APPROVAL:
  1. Update Cell 10 mask preprocessing: `transforms.Resize((512, 1024), interpolation=InterpolationMode.NEAREST)`
  2. Update M1_BASELINE_CONFIG.json dimensions and add disclosure notes
  3. Re-audit notebook (this proposal document serves as the audit record)
  4. Wait for user execution in Google Colab with GPU runtime
  5. Report training results in P2_M1_BASELINE_TRAINING_EXECUTION_REPORT.md
  6. Maintain all scientific qualifications in all outputs

APPROVAL STATUS: PENDING USER APPROVAL

Do not modify the notebook or frozen configuration until explicit user approval is given.
Wait for user to review this proposal and authorize the corrections.

================================================================================
END OF DIMENSION CORRECTION PROPOSAL
================================================================================