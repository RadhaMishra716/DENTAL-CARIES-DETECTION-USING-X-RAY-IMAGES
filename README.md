# Dental Caries AI Model — Research Project

## Project Title
Dental Caries Segmentation using Attention Residual U-Net on X-Ray Images

## Problem Statement
Develop a deep learning model to segment dental caries (cavities) from bitewing radiographic images. The model must accurately outline lesion regions while maintaining spatial alignment between input radiographs and segmentation masks.

## Main Research Objective
Develop a Dental Caries AI Model using attention residual U-Net architecture. The final objective is **only** the Dental Caries AI Model. The project follows a structured P2 research framework with multiple phases focused on data integrity, leakage prevention, and scientific qualification.

## AI Model Development Goal
- **Architecture**: Attention Residual U-Net (configurable: attention gates, residual blocks)
- **Input**: 3-channel grayscale radiographs, resized to 512×1024 (bilinear for images, nearest-neighbor for binary masks)
- **Output**: Binary segmentation mask (1 channel, {0.0, 1.0})
- **Loss**: Approach A — masked binary cross-entropy (valid pixels only)
- **Metrics**: Dice coefficient, IoU, Precision, Recall, Specificity (computed over valid pixels only)
- **Dataset**: Children's Dental Caries Segmentation dataset with train/val/test group-level splits

## Current Model Architecture Direction
The project uses a modular U-Net implementation supporting ablation experiments:
- **M1**: Attention Residual U-Net (use_attention=True, use_residual=True) — [Proposed]
- **M2**: Residual U-Net (use_attention=False, use_residual=True) — [Ablation]
- **M3**: Attention U-Net (use_attention=True, use_residual=False) — [Ablation]
- **M4**: Standard U-Net (use_attention=False, use_residual=False) — [Baseline]

Training pipeline supports mixed precision, checkpoint saving, early stopping, and learning rate scheduling.

## Dataset Overview
- **Source**: Children's Dental Caries Segmentation dataset
- **Annotation Types**:
  - Verified binary caries masks (pixel-level segmentation)
  - Pseudo-masks (tooth/crown regions — **NOT** verified lesion masks)
  - Uncertain masks (used for Approach A valid-pixel training)
- **Key Scientific Qualifications** (must be preserved in documentation):
  - 193 rows contain `_pseudo` masks: tooth/crown regions, **NOT** verified lesion masks
  - 178 masks: provenance **ABSOLUTELY NOT** documented; must qualify as "mask status unverified; source not documented"
  - Physical image-group level split integrity: 100 shared radiographs in train only; val/test have zero shared images
  - No clinical validity claim is permitted without reliable expert-verified lesion ground truth
  - Dice/IoU values are measured against available dataset annotations, **NOT** clinically verified caries-lesion ground truth

## Dataset Split Strategy
- **Leakage-safe group-level splits**: train/val/test partitions at physical_image_group level
- **120 train groups**, **29 val groups**, **29 test groups** (Group K-Fold strategy)
- Zero cross-dataset leakage verified (100 shared radiographs in train only)
- Stage 3B implementation verified leakage-safe splits

## Existing Experiments
- **P2 Phase 1-5D**: Full evidence reconciliation, design, audit, and blocker resolution
- **Stage A/A1/A2**: Authentication security design, reviewer onboarding, identity provider selection
- **Stage 1**: Evidence reconciliation (Outcome C)
- **Stage 2**: Scientific dataset readiness and leakage audit
- **Stage 3A**: Leakage-safe data and split verification
- **Stage 3B**: Leakage-safe split implementation (120 train + 29 val + 29 test groups)
- **Stage 3C**: Final pre-training gate verification — conditional GO for M1 baseline
- **M1 Baseline**: Configuration frozen, Colab execution package prepared, alignment verification notebook created

## Completed Project Phases
- P2 Phase 1-4C: Evidence reconciliation (100 shared physical radiographs; zero cross-dataset leakage)
- P2 Phase 5 original design with 10 authorization gates
- P2 Phase 5A independent audit (2 pass, 8 fail)
- P2 Phase 5B design corrections (gate reconciliation, RBAC, quarantine, eligibility)
- P2 Phase 5 V2 design (updated gate statuses, enhanced specifications)
- P2 Phase 5C final sign-off audit (major corrections required)
- P2 Phase 5D blocker register and 8-stage roadmap (A-H stages)
- Stage A reviewer authentication feasibility assessment
- Stage A1 independent security design audit (2 pass, 8 fail findings)
- Stage A2 corrected authentication security design (OAuth2+OIDC+Auth0 recommended)
- All 10 user decisions (D-01 through D-10) documented

## Current Project Status (CRITICAL)
**M1 baseline training has NOT been executed.**
- PyTorch/TensorFlow unavailable in current Code Mode runtime
- Actual training requires Google Colab with GPU runtime or local PyTorch environment
- Zero forward passes have been executed across any environment

**Pre-training visual alignment verification has NOT been executed.**
- Notebook `P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION.ipynb` is ready
- User must execute in Google Colab with GPU and inspect 6 overlay visualizations
- Verdict (VERIFIED/UNCERTAIN/FAILED) determines whether 512×1024 dimension correction proceeds

**Proposed 512×1024 mask dimension correction has NOT been approved.**
- Requires ALIGNMENT VERIFIED verdict from Colab alignment verification notebook
- One-line Cell 10 fix: mask resize from (942, 2000) to (512, 1024) with NEAREST interpolation
- Dimension correction conditional on alignment verdict

**Test-set evaluation has NOT been authorized.**
- Test partition (29 groups) must remain untouched
- Separate explicit user authorization required for test evaluation
- Mandatory scientific qualification: "Dice/IoU measured against available mask annotations, NOT clinically verified lesion ground truth"

## How to Access the Code
1. Clone this repository
2. Install dependencies: `pip install -r requirements.txt` (if present)
3. Ensure Google Colab with GPU runtime for M1 baseline training
4. Mount Google Drive containing the P2 project dataset
5. Execute alignment verification notebook before training

## How to Prepare the Colab Environment
1. Open Google Colab: https://colab.research.google.com
2. Enable GPU runtime: `Runtime > Change runtime type > Hardware accelerator: GPU`
3. Mount Google Drive: `Runtime > Run time > Mount Drive` (follow OAuth prompt)
4. Update `BASE_PATH = '/content/drive/MyDrive/DCD'` if different mount location
5. Execute `P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION.ipynb`
6. Inspect 6 overlay visualizations and assign verdict
7. Only if VERIFIED: proceed with dimension correction and M1 baseline training

## How to Access the Dataset
**The actual dataset remains in Google Drive and is NOT uploaded to this repository.**

To mount the dataset:
1. Ensure the dataset is in Google Drive at the expected path
2. The notebook `P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION.ipynb` loads from:
   - `DATASET_DIR = '/content/drive/MyDrive/DCD/Dental dataset'`
   - `STAGE3B_DIR = '/content/drive/MyDrive/DCD/P2_EXPERIMENTS/STAGE3B'`
3. Verify `proposed_split_manifest.csv` exists at `STAGE3B_DIR`
4. If dataset is at a different path, update `BASE_PATH` in the notebook's Cell 3

## Current Blockers
- D-01 (IdP Selection): Auth0 recommended only, not formally selected; awaits user approval
- D-06 (Reviewer Onboarding): No reviewers identified or onboarded; critical path blocker
- Alignment verification: Pending user Colab execution and verdict assignment
- M1 training execution: Requires Google Colab with GPU, authorized after alignment verdict

## Limitations
- No clinically verified caries-lesion ground truth available
- Pseudo-masks (193 rows) explicitly identified as tooth/crown regions, NOT verified lesion masks
- 178 masks with undocumented provenance; must qualify as "mask status unverified; source not documented"
- M1 training not executed in any environment; zero forward passes at any point
- Pre-training visual alignment verification not yet performed
- 512×1024 dimension correction not yet approved

## References
- P2_STAGE3B_LEAKAGE_SAFE_SPLIT_IMPLEMENTATION_REPORT.md — Leakage-safe split strategy
- P2_STAGE3C_FINAL_PRETRAINING_GATE_VERIFICATION_REPORT.md — Conditional GO for M1
- DENTAL_CARIES_AI_MODEL_MASTER_AUDIT_AND_DEVELOPMENT_ROADMAP.md — Master audit and 8-stage roadmap
- P2_M1_DIMENSION_CORRECTION_PROPOSAL.md — 512×1024 mask correction proposal