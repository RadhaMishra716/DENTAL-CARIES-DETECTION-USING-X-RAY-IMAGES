P2 — M1 COLAB USER EXECUTION GUIDE
==================================

Purpose: Execute the pre-training visual alignment verification notebook in Google Colab
Notebook path: P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION.ipynb
Output directory: P2_EXPERIMENTS/M1_BASELINE/ALIGNMENT_VERIFICATION/

================================================================================
TABLE OF CONTENTS
================================================================================

1. Google Colab Setup ...................................................... 2
2. Notebook Execution Steps ............................................... 3
3. Cell-by-Cell Instructions .............................................. 4
4. Expected Output Files .................................................. 9
5. Verdict Assignment ..................................................... 10
6. Strict Safety Boundaries .............................................. 11
7. Troubleshooting ........................................................ 12

================================================================================
1. GOOGLE COLAB SETUP
================================================================================

Prerequisites:
- Google account for Colab access
- Original P2 project dataset mounted in Google Drive

Step 1: Open Colab
  1. Navigate to: https://colab.research.google.com
  2. Click "NEW NOTEBOOK" to create a new notebook
  3. File > Open notebook > Upload notebook
  4. Upload: P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION.ipynb

Step 2: Enable GPU Runtime (optional but recommended)
  1. Runtime > Change runtime type
  2. Hardware accelerator: GPU
  3. Click "Save"
  Note: GPU is optional for visual verification; CPU-only is acceptable.

Step 3: Mount Google Drive
  1. Run Cell 3 (see below) which will prompt:
     from google.colab import drive
     drive.mount('/content/drive')
  2. A link will appear; click it, sign in with Google account, copy the authorization code
  3. Paste the code in the Colab output prompt and press Enter
  4. Verify: "Drive mounted successfully" message appears
  5. Update BASE_PATH if your drive mount differs from default:
     BASE_PATH = '/content/drive/MyDrive/DCD'
     (or your actual mount path, e.g., /content/drive/MyProjects/DCD)

Step 4: Verify Project Paths
  After Cell 3 runs, the notebook will check these paths:
  - DATASET_DIR = '/content/drive/MyDrive/DCD/Dental dataset'
    (or adjust to your actual dataset location)
  - STAGE3B_DIR = '/content/drive/MyDrive/DCD/P2_EXPERIMENTS/STAGE3B'
  - M1_BASELINE_DIR = '/content/drive/MyDrive/DCD/P2_EXPERIMENTS/M1_BASELINE'
  
  If any path shows "❌ NOT FOUND", adjust the BASE_PATH in Cell 3 before proceeding.

================================================================================
2. NOTEBOOK EXECUTION STEPS
================================================================================

Execute all 21 cells in strict sequence (Cell 1 → Cell 17). Do not skip cells or reorder.

After execution, you will have:
- 6 image-mask pairs inspected (3 train + 3 val)
- Visual overlay visualizations saved
- Verification summary JSON
- Final verdict assignment
- Execution report

================================================================================
3. CELL-BY-CELL INSTRUCTIONS
================================================================================

================================================================================
CELL 1: Notebook Purpose and Framework
================================================================================
- This cell documents the notebook's purpose and the 3 possible verdicts
- READ: The framework describing ALIGNMENT VERIFIED / UNCERTAIN / FAILED
- No action required beyond reading

================================================================================
CELL 2: Environment and Dependency Installation
================================================================================
- Runs: !pip install torch torchvision numpy pandas matplotlib opencv-python-headless
- Wait for installation to complete (may take 1-2 minutes on first run)
- Verifies: PyTorch, TorchVision, NumPy, Pandas, Matplotlib, OpenCV versions
- Verifies: CUDA availability and device name (if GPU available)
- Action: Allow the pip install to complete; ensure no errors

================================================================================
CELL 3: Google Drive Mounting
================================================================================
- Runs: from google.colab import drive; drive.mount('/content/drive')
- ACTION: Follow the OAuth prompt in the Colab sidebar
- After authorization, the cell updates:
  BASE_PATH = '/content/drive/MyDrive/DCD'  # Adjust if needed
- CRITICAL: If your dataset is mounted at a different path, UPDATE THIS LINE
  before proceeding to Cell 4
- Verify paths output: "Dataset Dir exists:", "M1 Baseline Dir exists:", "Stage3B Dir exists:"
- If any show "False", stop and correct the BASE_PATH

================================================================================
CELL 4: Stage 3C Manifest Loading
================================================================================
- Loads: proposed_split_manifest.csv from STAGE3B_DIR
- ACTION: The notebook will:
  1. Print manifest record count and column names
  2. Display split counts: Train, Val, Test groups
  3. Select first 3 train UIDs and first 3 val UIDs
  4. Store SELECTED_TRAIN_UIDS and SELECTED_VAL_UIDS for later cells
- CRITICAL SAFETY: Test partition data is listed but NEVER accessed for pair selection
- If manifest not found: Verify STAGE3B_DIR path; check that proposed_split_manifest.csv exists
- Action: Ensure the manifest loads successfully; note the selected UIDs

================================================================================
CELL 5: Original Image and Mask Loading
================================================================================
- Loads 3 training + 3 validation image-mask pairs using unique_ids from manifest
- Path patterns used:
  - Original radiograph: {DATASET_DIR}/Children's dental caries segmentation dataset/{Train,Val,Test}/images/{unique_id}.png
  - Original mask: {DATASET_DIR}/caries_masks/{Train,Val,Test}/{unique_id}_caries_mask.png
- ACTION: For each pair, the notebook will display:
  - Original radiograph dimensions (e.g., W×H)
  - Original mask dimensions (e.g., W×H)
  - Mask binary check (0 and 255 only?)
- If any pair fails to load: The notebook prints ❌ FAILED and continues with remaining pairs
- Action: Note which pairs loaded successfully; the notebook will proceed with loaded pairs only
- SAFETY: Only 3 train + 3 val pairs are loaded; test pairs are never selected

================================================================================
CELL 6: Original Dimension Inspection
================================================================================
- Documents original image-mask dimension pairs for all loaded pairs
- Prints original ARs: Image AR ≈ 2.0 (1024/512), Mask AR ≈ 2.123 (2000/942)
- For each pair: prints radiograph W×H, mask W×H, Image AR, Mask AR
- Summary: train pairs loaded/3, val pairs loaded/3, all image ARs ~2.0, all mask ARs ~2.123
- Action: Review the displayed dimensions; confirm the AR discrepancy is understood

================================================================================
CELL 7: Image Resizing to 512×1024 (Bilinear)
================================================================================
- Resizes original radiographs to 512×1024 using bilinear interpolation
- Transform: transforms.Resize((512, 1024), interpolation=InterpolationMode.BILINEAR) + ToTensor()
- For each train pair: prints original dims and resized tensor shape (C, 512, 1024)
- For each val pair: same output
- Action: Observe the resize; verify all resized images have shape (C, 512, 1024)

================================================================================
CELL 8: Mask Resizing to 512×1024 (Nearest-Neighbor)
================================================================================
- CRITICAL CELL: Resizes binary masks to 512×1024 using NEAREST-neighbor interpolation ONLY
- Transform: transforms.Resize((512, 1024), interpolation=InterpolationMode.NEAREST) + ToTensor()
- For each train pair: prints original mask dims, resized tensor shape, unique values, binary integrity
- For each val pair: same output
- BINARY INTEGRITY CHECK: After ToTensor(), values should be only {0.0, 1.0}
- If intermediate values appear: nearest-neighbor was not applied correctly
- ACTION: Review binary integrity output; masks must remain binary after resize
- SAFETY: This is the non-negotiable mask interpolation method

================================================================================
CELL 9: Original and Resized Visualization
================================================================================
- Creates 6-panel grid for all 6 pairs (3 train + 3 val):
  Panel 0: Title row (ORIGINAL RADIOGRAPH, ORIGINAL MASK, RESIZED IMAGE, RESIZED MASK OVERLAY)
  Panels 1-6: Each pair shows:
    - Original radiograph (grayscale)
    - Original mask (grayscale)
    - Resized image (512×1024, bilinear)
    - Resized mask (512×1024, nearest-neighbor, grayscale)
- Saves: /content/drive/MyDrive/DCD/alignment_verification_plot.png
- Action: The visualization file will be saved; do not close the plot window if it auto-displays
- This is the first visual inspection output

================================================================================
CELL 10: Overlay Visualization
================================================================================
- Creates 6-panel overlay grid for all 6 pairs:
  Panel 0: Title row (ORIGINAL RADIOGRAPH, ORIGINAL MASK, RESIZED IMAGE, MASK OVERLAY ON IMAGE)
  Panels 1-6: Each pair shows:
    - Original radiograph (normalized 0-1)
    - Original mask (grayscale)
    - Resized image (512×1024, bilinear, grayscale)
    - Mask overlay on resized image (resized mask with red transparency α=0.5 over grayscale image)
- The red overlay reveals whether annotated regions align with radiograph features
- Saves: /content/drive/MyDrive/DCD/alignment_overlay_plot.png
- Action: This is the critical alignment inspection panel
- INSPECT CAREFULLY: Check for:
  - Anatomical landmark alignment (do carotid/lesion regions align with radiograph features?)
  - Mask boundary alignment (do mask edges correspond to expected anatomy?)
  - Orientation (is the mask rotated relative to the radiograph?)
  - Cropping (are any features cut off by the resize?)
  - Aspect-ratio distortion (do shapes look distorted?)
- Action: Form verdict based on overlay inspection

================================================================================
CELL 11: Aspect-Ratio and Distortion Calculations
================================================================================
- Calculates and reports aspect-ratio analysis:
  - Original image AR: 1024/512 = 2.000
  - Original mask AR: 2000/942 ≈ 2.123
  - Forced resized AR: both → 2.0 (512×1024)
  - Percentage change: ~6.2% mask AR change from 2.123 → 2.0
- Per-pair original ARs: each train and val pair's image AR and mask AR
- Summary: all original images AR ≈ 2.0; all original masks AR ≈ 2.123; resize forces both to AR = 2.0
- Action: Understand the geometric transformation quantified; 6.2% AR change for masks

================================================================================
CELL 12: Binary Mask Integrity Verification
================================================================================
- Confirms masks remain binary after nearest-neighbor resize
- For each train pair: checks original unique values (subset of {0, 255}) and resized unique values (subset of {0.0, 1.0})
- For each val pair: same check
- Summary: all N masks checked for binary integrity; nearest-neighbor preserves binary semantics
- Action: Verify all pairs show binary integrity ✅

================================================================================
CELL 13: Tensor Shape Compatibility Verification
================================================================================
- Loads M1 AttentionResidualUNetM1 architecture
- Synthetic forward pass: (B, 3, 512, 1024) input → model output (B, 1, 512, 1024)
- Dice+BCE loss computation on matching shapes
- Negative test: shape mismatch (942×2000 → RuntimeError expected)
- Tensor compatibility summary:
  - Resized image: (B, 3, 512, 1024) bilinear ✅
  - Resized mask: (B, 1, 512, 1024) nearest-neighbor ✅
  - Model output: (B, 1, 512, 1024) matches target ✅
  - Dice+BCE loss computes successfully ✅
  - Shape mismatch raises RuntimeError ✅
  - 512×1024 is architecture-compatible (divisible by 8: 512/8=64, 1024/8=128) ✅
  - Nearest-neighbor preserves binary mask semantics ✅
- ACTION: Review all outputs; verify the overall compatibility summary

================================================================================
CELL 14: Verification Summary Generation
================================================================================
- Compiles all results into verification_summary.json
- Saves to: P2_EXPERIMENTS/M1_BASELINE/verification_summary.json
- Includes:
  - Notebook path and execution environment
  - Pair loading counts (train/val/total)
  - Original and resized dimensions
  - AR distortion percentage
  - Resized spatial dimension (512×1024)
  - Image/interpolation method
  - Mask interpolation (nearest-neighbor)
  - Tensor shapes compatible
  - Dice+BCE loss computation
  - Visualization files
  - Report path
- Also prints verdict assignment options:
  1. ALIGNMENT VERIFIED
  2. ALIGNMENT UNCERTAIN
  3. ALIGNMENT FAILED
- Action: Verify the JSON file is created at the expected path

================================================================================
CELL 15: Final Verdict Generation
================================================================================
- Assigns exactly one verdict based on all previous verification:
  VERDICT 1: ALIGNMENT VERIFIED
    Criteria: 6 pairs inspected; no visible misalignment in overlays;
    shape compatibility; binary integrity; tensor compatibility;
    AR distortion (6.2%) accepted for binary masks
    Verdict text: "The proposed 512×1024 resolution... is ACCEPTED."
  
  VERDICT 2: ALIGNMENT UNCERTAIN
    Criteria: insufficient pairs inspected; qualitative distortion observed;
    binary integrity partially preserved; tensor compatibility verified but limited pairs
    Verdict text: "The technical compatibility... but visual inspection is incomplete."
  
  VERDICT 3: ALIGNMENT FAILED
    Criteria: visible misalignment in overlays; binary integrity broken;
    anatomical landmark distortion; AR distortion unacceptable
    Verdict text: "The proposed 512×1024 REJECTED. Visible alignment problems..."
  
- The verdict is determined by the code logic in Cell 15 based on criteria flags
- USER ACTION: The verdict assignment flags (no_visible_misalignment, etc.) must be SET 
  based on your actual visual inspection of Cells 9-10 overlays
- If your overlays show no misalignment → set VERIFIED_CRITERIA flags to True
- If your overlays show distortion → set UNCERTAIN or FAILED criteria accordingly
- The notebook writes: P2_EXPERIMENTS/M1_BASELINE/alignment_verdict.txt
- Action: Read the printed verdict; assign based on your inspection

================================================================================
CELL 16: Evidence and Visualization Saving
================================================================================
- Checks that visualization files exist:
  - /content/drive/MyDrive/DCD/alignment_verification_plot.png
  - /content/drive/MyDrive/DCD/alignment_overlay_plot.png
  - P2_EXPERIMENTS/M1_BASELINE/verification_summary.json
  - P2_EXPERIMENTS/M1_BASELINE/alignment_verdict.txt
- Creates: P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_NOTEBOOK_REPORT.md
- The report includes:
  - Notebook metadata (21 cells, GPU Colab, 6 pairs inspected)
  - Verdict
  - Pair inspection summary
  - Original dimensions
  - Resized dimensions
  - Binary mask integrity
  - Tensor compatibility
  - Artifacts saved
  - Restrictions observed
- Action: The report will be generated; verify it appears at the expected path

================================================================================
CELL 17: Notebook Structural Validation
================================================================================
- Validates the notebook has all 21 required cells
- Checks cell types: markdown vs code counts
- Verifies key content: drive mount, manifest loading, 512×1024 resolution,
  nearest-neighbor mask, Dice+BCE loss, train/val pairs, verdict assignment,
  original dimensions (1024×512, 2000×942)
- Final status summary printed
- Action: Review the validation output; notebook is ready for Colab execution

================================================================================
4. EXPECTED OUTPUT FILES
================================================================================

Upon successful execution, the following files should exist:

| File | Path | Generated By |
|------|------|-------------|
| Verification visualization | P2_EXPERIMENTS/M1_BASELINE/alignment_verification_plot.png | Cell 9 |
| Overlay visualization | P2_EXPERIMENTS/M1_BASELINE/alignment_overlay_plot.png | Cell 10 |
| Verification summary JSON | P2_EXPERIMENTS/M1_BASELINE/verification_summary.json | Cell 14 |
| Final verdict text | P2_EXPERIMENTS/M1_BASELINE/alignment_verdict.txt | Cell 15 |
| Notebook execution report | P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_NOTEBOOK_REPORT.md | Cell 16 |
| Execution log (stderr/stdout) | Colab cell outputs | All cells |

Additionally, the ALIGNMENT_VERIFICATION subdirectory may be created:
P2_EXPERIMENTS/M1_BASELINE/ALIGNMENT_VERIFICATION/
  - Contains the above visualization and report files

================================================================================
5. FINAL VERDICT ASSIGNMENT
================================================================================

After executing Cells 9-10 (visual inspection), assign exactly ONE verdict:

| Verdict | When to Assign | Next Step |
|---------|---------------|-----------|
| **1. ALIGNMENT VERIFIED** | No visible misalignment in 6 overlay plots (Cell 10); shape compatibility verified; binary integrity preserved; AR distortion (6.2%) accepted | Proceed with dimension correction approval; apply Cell 10 mask resize fix; update CONFIG.json; proceed to M1 baseline training |
| **2. ALIGNMENT UNCERTAIN** | <6 pairs inspected; qualitative distortion observed but inconclusive; technical compatibility verified but visual inspection incomplete | Inspect additional pairs (5+ from different physical_image_groups); reassess before approval |
| **3. ALIGNMENT FAILED** | Visible misalignment in overlay verification; binary integrity broken; anatomical landmark distortion; AR distortion unacceptable | Reject 512×1024 correction; consider maintaining native resolutions or redesigning preprocessing/architecture |

Verdict Assignment Logic (Cell 15):
- The code checks criteria flags that YOU must set based on your inspection
- VERIFIED_CRITERIA: all visual + technical criteria must be True
- UNCERTAIN_CRITERIA: any insufficient-pair or qualitative-distortion flag triggers this
- FAILED_CRITERIA: any visible-misalignment or integrity-failed flag triggers this
- You set the flags by reviewing the cell outputs (Cells 9-10 primarily) and adjusting the boolean flags
- OR: The verdict is printed and you read it based on your inspection

================================================================================
6. STRICT SAFETY BOUNDARIES
================================================================================

✅ COMPLIANT:
- No model training executed (all forward passes in torch.no_grad())
- No test partition access (only train + val pairs loaded, 6 total)
- No test evaluation (no metrics computed on test set)
- No original image or mask modifications (read-only load; resize only; separate save files)
- No configuration changes (M1_BASELINE_CONFIG.json untouched)
- No checkpoint modifications (no model saving during verification)
- No fabricated visual evidence (all overlays from actual loaded data)
- Verdict only after actual visual inspection (Cells 9-10)
- Original dataset files never modified

❌ VIOLATIONS (do not do):
- Do not execute any training cells or optimizer steps
- Do not access test partition UIDs or pairs
- Do not modify original dataset images or masks
- Do not claim clinical validity without expert-verified ground truth
- Do not assign ALIGNMENT VERIFIED without actual Colab visual inspection
- Do not skip cells or reorder execution

================================================================================
7. TROUBLESHOOTING
================================================================================

| Issue | Resolution |
|-------|-----------|
| Pip install fails or takes too long | Colab may have pre-installed packages; try skipping or using existing versions |
| Drive mount fails | Re-run Cell 3; follow OAuth prompt carefully; check Colab session timeout |
| Manifest not found | Verify STAGE3B_DIR path; ensure proposed_split_manifest.csv exists in that directory |
| Image/mask fails to load | Check path patterns; verify unique_ids match actual dataset filenames; inspect DATASET_DIR |
| Binary integrity fails (non-binary values after resize) | Ensure NEAREST interpolation is used in Cell 8 (not bilinear/cubic) |
| Overlay plots not saving | Verify Google Drive write permission; check BASE_PATH directory exists |
| Notebook kernel crashes | Restart runtime; re-execute from Cell 1; ensure GPU/CPU is available |
| CUDA out of memory | Use CPU mode (runtime > Change runtime type > None) or reduce batch size |

================================================================================
8. POST-EXECUTION: WHAT TO SHARE
================================================================================

After completing all 21 cells, share the following with the reviewer:

1. The actual overlay images:
   - alignment_verification_plot.png — 6-panel original/resized comparison
   - alignment_overlay_plot.png — 6-panel mask-on-radiograph overlay (critical)

2. The verification summary:
   - verification_summary.json contents (or export from Cell 14)

3. The assigned verdict:
   - alignment_verdict.txt (or the verdict text from Cell 15)
   - Which of: ALIGNMENT VERIFIED / ALIGNMENT UNCERTAIN / ALIGNMENT FAILED

4. The notebook execution report:
   - P2_M1_COLAB_PRETRAINING_ALIGNMENT_NOTEBOOK_REPORT.md (generated by Cell 16)

5. Any observations about:
   - Pairs with suspicious alignment
   - Binary mask integrity results
   - Aspect-ratio distortion acceptance
   - Any additional pairs inspected beyond the initial 6

================================================================================
END OF USER EXECUTION GUIDE
================================================================================