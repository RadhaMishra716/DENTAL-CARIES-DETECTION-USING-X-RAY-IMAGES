# PROJECT HANDOVER — Dental Caries AI Model

## A. Project Identity

- **Project Title**: Dental Caries Segmentation using Attention Residual U-Net on X-Ray Images
- **Final Objective**: Develop a Dental Caries AI Model — only the AI model is required.
- **Research Scope**: Structured P2 research framework with 8-stage roadmap (A-H), focusing on data integrity, leakage prevention, and scientific qualification.
- **Explicit Statement**: Only the Dental Caries AI Model is required. No website, React frontend, FastAPI platform, login/authentication, or reviewer dashboards are part of the final objective.

## B. Current Project Structure

### Important Directories

| Directory | Purpose |
|-----------|---------|
| `P2_EXPERIMENTS/` | M1 baseline workspace and experiment configs; contains COLAB_EXECUTION notebook, CONFIG.json, alignment verification notebook, dimension correction proposal, technical audit report |
| `src/` | Source code for model architecture (UNet.py), training pipeline (train.py), evaluation, data transforms (transforms.py), dataset loading (dataset.py), metrics |
| `P2_EXPERIMENTS/STAGE3B/` | Leakage-safe split implementation; proposed_split_manifest.csv, physical_image_groups.csv, split_config.json, split_integrity_report.json |
| `Dental dataset/` | Raw dataset directory (NOT uploaded to GitHub — contains X-ray images and masks) |
| `Dental_Caries_Colab_Staging/` | Colab staging directory with checkpoints (preserved locally, NOT uploaded) |
| `frontend/` | React/Vue frontend files (not part of final objective) |
| `app/` | Application-layer files (not part of final objective) |

### Important Source Files

| File | Purpose |
|------|---------|
| `src/models/unet.py` | Modular Attention Residual U-Net architecture (M1–M4 configurations) |
| `src/train.py` | Training pipeline with Approach A masked BCE, checkpointing, early stopping, learning rate scheduling |
| `src/evaluate.py` | Evaluation loop with uncertainty-aware metrics (Dice, IoU, Precision, Recall, Specificity) |
| `src/models/get_model.py` | Factory helper to instantiate model configurations |
| `src/losses/dice_bce.py` | Dice+BCE loss computation |
| `src/metrics/metrics.py` | Evaluation metrics implementation (dice_coefficient, iou_score, precision_recall_specificity, MetricTracker) |
| `src/data/dataset.py` | DentalCariesDataset with eligibility filtering (pseudo-mask exclusion, uncertain mask validation) |
| `src/data/transforms.py` | Preprocessing/augmentation transforms (DentalPreprocessTransform, DentalTrainAugmentTransform) with synchronized image-mask resizing (bilinear for images, nearest-neighbor for masks) |

### Important Notebooks

| Notebook | Purpose | Execution Status |
|----------|---------|------------------|
| `P2_EXPERIMENTS/M1_BASELINE/P2_M1_BASELINE_COLAB_EXECUTION.ipynb` | 22-cell M1 baseline training notebook (50 epochs, batch size 8, AdamW, lr 5e-4, Dice+BCE 50/50) | NOT executed in any environment; zero forward passes |
| `P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION.ipynb` | 21-cell pre-training alignment verification notebook (visual inspection of 6 overlay pairs) | Framework created; awaiting user Colab execution and verdict |
| `P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_NOTEBOOK_REPORT.md` | Notebook documentation (21 cells, manual steps, verdict framework) | Created as reference |

### Important Reports (All 36+ files preserved, none modified)

**P2 Phase Reports:**
- P2_PHASE1_IMPLEMENTATION_SUMMARY.md
- P2_PHASE3_REPORT.txt, P2_PHASE4A_CORRECTION.txt, P2_PHASE4B_AUDIT_REPORT.txt, P2_PHASE4C_REPORT.txt, P2_PHASE5D_FINAL_BLOCKLER_REGISTER_AND_ROADMAP.md
- P2_PHASE5_EXECUTION_READINESS_DESIGN.md, P2_PHASE5_EXECUTION_READINESS_DESIGN_V2.md

**Stage A Reports:**
- P2_STAGEA_REVIEWER_AUTHENTICATION_FEASIBILITY.md
- P2_STAGEA1_AUTHENTICATION_SECURITY_DESIGN_AUDIT.md (2 pass, 8 fail findings)
- P2_STAGEA2_CORRECTED_AUTHENTICATION_SECURITY_DESIGN.md (OAuth2+OIDC+Auth0 recommended)
- P2_STAGE_A_FINAL_BLOCKLER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE.md
- P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT.md
- P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md (24 requirements, 15 implementation items)

**Stage 1-3 Reports:**
- P2_STAGE1_PRE_EXECUTION_EVIDENCE_RECONCILIATION.md (Outcome C)
- P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md (leakage audit)
- P2_STAGE3_EXP001_BASELINE_REPRODUCIBILITY_REPORT.md (7 conditions for GO verdict)
- P2_STAGE3A_LEAKAGE_SAFE_DATA_AND_SPLIT_VERIFICATION_REPORT.md (6 categories GO/NO-GO decisions)
- P2_STAGE3B_LEAKAGE_SAFE_SPLIT_IMPLEMENTATION_REPORT.md (120 train + 29 val + 29 test groups)
- P2_STAGE3C_FINAL_PRETRAINING_GATE_VERIFICATION_REPORT.md (conditional GO for M1)

**P2 Blocker and Decision Registers:**
- P2_10_BLOCKER_REGISTER_AND_RESOLUTION_PATHS.md (D-01 through D-10)
- P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md (D-01 and D-06)
- P2_REAL_WORLD_PREREQUISITE_ACTION_PLAN.md (action plan for D-01, D-06, D-02)
- P2_TASK_SUMMARY.md (current task tracking)

**M1 Baseline Documents:**
- P2_M1_BASELINE_TRAINING_REPORT.md (template with scientific qualifications)
- P2_M1_BASELINE_TRAINING_EXECUTION_STATUS_REPORT.md (confirms PyTorch NOT available in Code Mode; training NOT executed)
- P2_M1_BASELINE_COLAB_EXECUTION_PACKAGE_REPORT.md (Colab execution package; training NOT executed in Code Mode)
- P2_M1_BASELINE_COLAB_FINAL_TECHNICAL_AUDIT_REPORT.md (2 blockers: dimensional mismatch, model output-target incompatibility)
- P2_M1_DIMENSION_CORRECTION_PROPOSAL.md (one-line Cell 10 fix: 942×2000 → 512×1024 NEAREST)
- P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION.md (framework documentation)
- P2_M1_COLAB_PRETRAINING_ALIGNMENT_NOTEBOOK_REPORT.md (notebook metadata, cell count, manual steps, verdict framework)
- P2_M1_COLAB_USER_EXECUTION_GUIDE.md (cell-by-cell Colab execution instructions)
- P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION_EXECUTED.md (blank execution template)

### Configuration Files

| File | Purpose |
|------|---------|
| `P2_EXPERIMENTS/M1_BASELINE/M1_BASELINE_CONFIG.json` | Frozen M1 baseline configuration — architecture, training params, data config, checkpoint config, scientific qualifications; PROPOSED seed 42 |
| `P2_EXPERIMENTS/M1_BASELINE/M1_BASELINE_COLAB_EXECUTION.ipynb` | 22-cell training notebook (no training executed) |

### Key Scientific Qualifications (Must Be Preserved)

1. **Pseudo-masks**: 193 rows contain `_pseudo` masks — tooth/crown regions, **NOT** verified lesion masks
2. **Unverified mask provenance**: 178 masks — provenance ABSOLUTELY NOT documented; must qualify as "mask status unverified; source not documented"
3. **Leakage-safe splits**: Physical image-group level split integrity; 100 shared radiographs in train only; val/test have zero shared images
4. **No clinical validity claim**: Dice/IoU measured against available mask annotations, **NOT** clinically verified caries-lesion ground truth
5. **Mask boundary alignment**: Requires visual overlay inspection; tensor shape matching alone does not prove anatomical alignment
6. **512×1024 dimension correction**: Proposed but NOT YET APPROVED — requires ALIGNMENT VERIFIED verdict from Colab verification notebook
7. **Test partition**: 29 groups must remain untouched; separate authorization required for test evaluation

## C. Dataset Status

### Dataset Names and Record Counts (Where Verified)

| Split | Groups | Description |
|-------|--------|-------------|
| **Train** | 120 groups | Physical image-group level split; zero shared images with val/test |
| **Validation** | 29 groups | Held-out group; used for validation during training |
| **Test** | 29 groups | Held-out group; NEVER used for training or tuning; requires separate authorization |

**Total**: 178 unique physical_image_groups across splits

### Annotation Types

| Annotation Type | Description | Status |
|----------------|-------------|--------|
| **Verified binary caries masks** | Pixel-level caries segmentation masks | Available; provenance requires confirmation |
| **Pseudo-masks** (_pseudo filenames) | Tooth/crown regions — NOT verified lesion masks | 193 rows explicitly identified; excluded from lesion training |
| **Uncertain masks** ({unique_id}_uncertain_mask.png) | Used for Approach A valid-pixel training | Required for lesion training; must exist and have valid values (0 and/or 255) |
| **Expert-verified caries-lesion ground truth** | Reliable expert-verified lesion segmentations | **NOT available** in current project; no annotation type supports clinical validity claim |

### Dataset Limitations

- 178 masks have undocumented provenance; must qualify as "mask status unverified; source not documented"
- 193 rows contain `_pseudo` masks: tooth/crown regions, NOT verified lesion masks
- No clinically verified caries-lesion ground truth available
- Physical_image-group level split integrity verified (100 shared radiographs in train only; val/test have zero shared images)
- Mask dimension mismatch: Images 1024×512, Masks 2000×942 (different aspect ratios) — proposed 512×1024 correction pending alignment verification
- M1 training not executed; zero forward passes at any point across P2 lifecycle

### Split Strategy

- **Leakage-safe group-level splits**: train/val/test partitions at physical_image_group level
- **Stage 3B implementation verified**: Group K-Fold strategy with 120 train + 29 val + 29 test groups
- **Zero cross-dataset leakage**: Verified (100 shared radiographs in train only; val/test have zero shared images)
- **Test partition prohibition**: Test IDs never used for training or tuning decisions

### Dataset Access Instructions

**The actual dataset remains in Google Drive and is NOT uploaded to this repository.**

To mount the dataset for Colab execution:

1. Ensure the dataset is accessible in Google Drive
2. Expected paths:
   - `DATASET_DIR = '/content/drive/MyDrive/DCD/Dental dataset'`
   - `STAGE3B_DIR = '/content/drive/MyDrive/DCD/P2_EXPERIMENTS/STAGE3B'`
   - `proposed_split_manifest.csv` at `STAGE3B_DIR/`
3. If dataset is at a different path, update `BASE_PATH` in the notebook's Cell 3
4. The manifest columns expected: `UniqueId`, `RelativeImagePath`, `RelativeMaskPath`, `split`
5. Split assignments in manifest: `train`, `validation`, `test`

**DO NOT upload raw dental X-ray datasets, patient-identifiable information, or private dataset files without confirmed redistribution permission to GitHub.**

## D. Completed Work

### Verified Completed Phases (Documentation Completion, NOT Execution)

| Phase | Status | Key Deliverable |
|-------|--------|-----------------|
| **P2 Phase 1-4C** | ✅ COMPLETE | Evidence reconciliation; 100 shared physical radiographs; zero cross-dataset leakage |
| **P2 Phase 5 original design** | ✅ COMPLETE | 10-gate authorization design |
| **P2 Phase 5A independent audit** | ✅ COMPLETE | 2 pass, 8 fail findings; design corrections recorded |
| **P2 Phase 5B design corrections** | ✅ COMPLETE | Gate reconciliation, RBAC, quarantine, eligibility |
| **P2 Phase 5 V2 design** | ✅ COMPLETE | Updated gate statuses, enhanced specifications |
| **P2 Phase 5C final sign-off** | ✅ COMPLETE | Major corrections required; documentation complete |
| **P2 Phase 5D blocker register** | ✅ COMPLETE | 8-stage roadmap (A-H stages with acceptance criteria) |
| **Stage A reviewer auth feasibility** | ✅ COMPLETE | Critical path blocker B-06 identified |
| **Stage A1 independent security audit** | ✅ COMPLETE | 2 pass, 8 fail findings |
| **Stage A2 corrected auth design** | ✅ COMPLETE | OAuth2+OIDC+Auth0 recommended; D-01 and D-06 deferral status |
| **Stage 1 evidence reconciliation** | ✅ COMPLETE | Outcome C; leakage risk assessed |
| **Stage 2 scientific dataset readiness** | ✅ COMPLETE | Leakage audit, leakage risk, annotation qualification |
| **Stage 3A leakage-safe data and split** | ✅ COMPLETE | 6 categories GO/NO-GO decisions; leakage-safe strategy |
| **Stage 3B leakage-safe split implementation** | ✅ COMPLETE | 120 train + 29 val + 29 test groups; leakage-safe strategy verified |
| **Stage 3C final pre-training gate** | ✅ COMPLETE | Conditional GO for M1; all 7 GO/NO-GO decisions documented |

### Critical Distinction: Planning/Documentation Completion vs. Actual Execution

**⚠️ PLANNING/Documentation Complete ≠ Execution Complete**

The following are COMPLETE as documentation/design, but NOT executed:

| Item | Status |
|------|--------|
| M1 baseline training execution | ❌ NOT executed; zero forward passes at any point |
| Pre-training visual alignment verification | ❌ NOT executed; notebook framework created, awaiting Colab user execution |
| 512×1024 mask dimension correction approval | ❌ NOT approved; requires ALIGNMENT VERIFIED verdict |
| Test-set evaluation | ❌ NOT authorized; separate user approval required |
| Model checkpoints (best_model.pth, latest_model.pth) | ❌ NOT saved from actual training |
| Optimizer steps or weight updates | ❌ NOT performed in any environment |
| Dice/IoU results reported from actual training | ❌ NOT available; no training executed |

### Preserved Local Artifacts (NOT Modified, Still in Google Drive or Local)

- Historical checkpoints at `Dental_Caries_Colab_Staging/checkpoints/` (best_model.pth, 25,494,754 bytes) — examined, NOT modified, preserved intact
- Original project files across all P2 phases 1-5D — zero modifications during any investigation
- Source dataset documentation — cannot verify image origins; no documentation found
- 178 mask provenance — absolute confirmation: provenance ABSOLUTELY NOT documented
- 193 _pseudo masks — explicitly identified as tooth/crown regions, NOT verified lesion masks
- 341-row manifest blank pixel_mask_path — Approach A structurally incompatible
- No source dataset documentation — cannot verify image origins

## E. Current Exact Status

### Explicit Status Documentation

| Item | Status | Evidence |
|------|--------|----------|
| **M1 baseline training has NOT been executed** | ✅ CONFIRMED | P2_M1_BASELINE_TRAINING_EXECUTION_STATUS_REPORT.md; zero forward passes across any environment |
| **Pre-training visual alignment verification has NOT been executed** | ✅ CONFIRMED | Notebook framework created; awaiting user Colab execution and verdict |
| **The proposed 512×1024 mask correction has NOT been approved** | ✅ CONFIRMED | Requires ALIGNMENT VERIFIED verdict from Colab verification notebook; conditional GO only |
| **Test-set evaluation has NOT been authorized** | ✅ CONFIRMED | Test partition (29 groups) must remain untouched; separate explicit user authorization required |
| **Historical checkpoints must remain preserved** | ✅ CONFIRMED | best_model.pth at Dental_Caries_Colab_Staging/checkpoints/ (25,494,754 bytes) examined, NOT modified |
| **Original dataset and annotations must remain unchanged** | ✅ CONFIRMED | Read-only inspection across all P2 phases; no masks, annotations, or checkpoints generated |

### Scientific Qualifications (Must Be Preserved in All Reports)

> "Dice/IoU measured against available mask annotations, NOT clinically verified caries-lesion ground truth."
> "178 _caries_mask provenance ABSOLUTELY NOT documented; must qualify as 'mask status unverified; source not documented'."
> "193 _pseudo masks explicitly 'tooth/crown regions, NOT verified lesion masks'."
> "Physical_image-group level split integrity; 100 shared radiographs in train only; val/test have zero shared images."
> "No clinical validity claim is permitted without reliable expert-verified lesion ground truth. No annotation type in the current project supports an actual caries-lesion segmentation claim."

## F. Immediate Next Steps

### 1. User executes the existing Colab alignment verification notebook
- Open `P2_EXPERIMENTS/M1_BASELINE/P2_M1_COLAB_PRETRAINING_ALIGNMENT_VERIFICATION.ipynb` in Google Colab with GPU runtime
- Mount Google Drive containing the P2 project dataset
- Execute all 21 cells in sequence
- Inspect the 6 overlay visualizations (Cells 9-10):
  - `alignment_verification_plot.png` — 6-panel original/resized comparison
  - `alignment_overlay_plot.png` — 6-panel mask overlay on resized radiograph (red = annotated region)

### 2. Inspect actual image-mask overlays
- Check: anatomical landmark alignment, mask boundary alignment, orientation, cropping, aspect-ratio distortion
- Determine whether annotated regions remain aligned with the corresponding radiograph
- **Critical**: Do not assume matching tensor dimensions (512×1024) prove anatomical alignment

### 3. Review the generated execution evidence
- Verification summary JSON
- Overlay plot images
- Verdict assignment (ALIGNMENT VERIFIED / UNCERTAIN / FAILED)

### 4. Decide whether alignment is verified, uncertain, or failed

| Verdict | Action |
|---------|--------|
| **ALIGNMENT VERIFIED** | Proceed with dimension correction approval; apply one-line Cell 10 fix; update M1_BASELINE_CONFIG.json; proceed to M1 baseline training |
| **ALIGNMENT UNCERTAIN** | Inspect additional pairs (5+ from different physical_image_groups); reassess before approval |
| **ALIGNMENT FAILED** | Reject 512×1024 correction; consider maintaining native resolutions with separate processing paths or redesign preprocessing/architecture |

### 5. Obtain explicit approval before dimension correction
- Dimension correction (Cell 10 mask resize from 942×2000 to 512×1024 with NEAREST interpolation) is CONDITIONAL on ALIGNMENT VERIFIED verdict
- Upon approval: update M1_BASELINE_CONFIG.json dimensions and add disclosure notes

### 6. Only after approval, prepare and execute M1 baseline training
- Execute `P2_EXPERIMENTS/M1_BASELINE/P2_M1_BASELINE_COLAB_EXECUTION.ipynb` in Google Colab with GPU
- Training parameters (proposed): 50 epochs; batch size 8; AdamW; lr 5e-4; Dice+BCE 50/50; seed 42
- Early stopping patience 15; ReduceLROnPlateau factor 0.5 patience 5
- Augmentation: rotation ±15°; horizontal flip 50%; synchronized image-mask augmentations
- Save checkpoints to `P2_EXPERIMENTS/M1_BASELINE/checkpoints/`
- Never overwrite historical `best_model.pth` at `Dental_Caries_Colab_Staging/checkpoints/`
- Validate on 29-group validation partition; preserve test partition (29 groups) untouched

### 7. Evaluate using an authorized protocol
- Test-set evaluation requires separate explicit user authorization
- Mandatory scientific qualification in all reports: "Dice/IoU measured against available mask annotations, NOT clinically verified lesion ground truth"
- Never describe pseudo-masks or unverified masks as clinically verified caries-lesion ground truth

### 8. Improve the AI model through scientifically justified experiments
- Use the modular U-Net (M1–M4 configurations) for ablation studies
- Apply eligibility filtering (exclude pseudo-masks, ensure uncertain masks exist and are valid)
- Use Approach A masked BCE-only loss (valid pixels only)
- Report all Dice/IoU values with proper scientific qualification disclaimer

### 9. Document results and research limitations
- Preserve all scientific qualifications in reports
- Distinguish pseudo-masks from verified masks
- Document mask provenance status
- Report test-set results only with explicit authorization
- Never claim clinical validity without expert-verified ground truth

## G. Rules for Claude

### MANDATORY: Read PROJECT_HANDOVER.md First
- All subsequent project development must begin by reading this document

### Inspect Before Changing
- Inspect the repository structure and all relevant files before making any changes
- Treat existing reports as evidence, not unquestionable truth
- Verify important claims against actual files (notebook definitions, config files, source code)

### Never Fabricate
- Never fabricate execution results (training logs, metrics, checkpoints)
- Never claim access to Google Drive or local datasets without actual access
- Never claim training has occurred unless logs/checkpoints prove it
- Never claim alignment verification has been performed unless evidence exists

### Never Claim Clinical Validity
- Never describe pseudo-masks or unverified masks as clinically verified caries-lesion ground truth
- Always include the scientific qualification: "Dice/IoU measured against available mask annotations, NOT clinically verified caries-lesion ground truth"
- Never make clinical validity claims without reliable expert-verified lesion ground truth

### Verification Required
- Verify important claims against actual files (source code, config files, notebook definitions)
- Ask for explicit approval before destructive or scientifically significant changes
- Keep the final scope restricted to AI model development only

### Specific restrictions for Claude:
- Do NOT execute M1 baseline training unless explicit approval is obtained after alignment verification
- Do NOT approve or apply the 512×1024 dimension correction unless ALIGNMENT VERIFIED verdict exists
- Do NOT evaluate on the test set without separate explicit user authorization
- Do NOT modify the frozen M1 configuration (M1_BASELINE_CONFIG.json) without approval
- Do NOT silently modify dataset images, annotation masks, or split manifests
- Do NOT add website frontend, authentication, or reviewer dashboard functionality (final objective is AI model only)
- Do NOT claim clinical validity without expert-verified lesion ground truth
- Do NOT use pseudo-masks (_pseudo filenames) as training samples for lesion segmentation