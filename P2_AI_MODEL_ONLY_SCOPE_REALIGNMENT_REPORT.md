P2 — AI MODEL ONLY SCOPE REALIGNMENT REPORT
================================================================================

CONFIRMED FINAL PROJECT OBJECTIVE
================================================================================

**Develop a research-grade Dental Caries AI Model only.**

The project is NOT intended to be an authentication platform, reviewer management platform, or standalone annotation web application.

The primary deliverable is a scientifically evaluated AI model for dental caries detection and segmentation.

All further discussion and classification relates exclusively to this objective.

================================================================================
1. EXISTING AI MODEL DEVELOPMENT PROGRESS
================================================================================

### Summary of AI/ML Work Completed (Read-Only Assessment)

| Component | Status | Evidence |
|---|---|---|
| **Dataset inventory** | INVENTORYED but MAPPING | 178 _caries_mask.png files (120 Train + 29 Val + 29 Test) in caries_masks/ directory; all 2000×942, all non-empty, all unique SHA-256 hashes; no row-level mapping to CSV splits |
| **Pseudo-mask metrics** | DOCUMENTED | Dice 92.29%, IoU 85.80% measured against pseudo-masks (tooth/crown regions), NOT verified lesion masks — Children's 193-row dataset |
| **Blank mask manifest** | DOCUMENTED | 341-row candidate manifest: 314 dental_caries + 27 negative_control; all 314 dental_caries have blank pixel_mask_path; 27 negative_control have annotation_status=confirmed_negative_candidate |
| **SHA-256 identity mapping** | VERIFIED | 100 shared physical radiographs between Children's and Pediatric datasets; zero cross-dataset leakage; SHA-256 hash-based physical_image_id grouping confirmed |
| **Eligibility matrix** | DESIGN CORRECTIONS | Phase 4B/C corrections: confirmed_negative path added; exact uncertainty-mask semantics; dual-reviewer QA protocol |
| **No clinically verified masks** | NOT VERIFIED | Across any dataset — no masks have clinical approval evidence or audit trail |
| **No authenticated reviewer infrastructure** | NOT AUTHENTICATED | reviewer_id="unknown" throughout; no authenticated infrastructure |
| **Pseudo-mask vs lesion mask distinction** | PROTOCOL NOT FOLLOWED | 73 labelme files with caries_candidate_bbox rectangles only; NO caries_lesion_polygon shapes traced per protocol "GUIDE ONLY" instruction |
| **Training pipeline** | STRUCTURALLY SOUND | Phase 1: splits integrity-verified (0 SHA-256 overlap between Train/Val/Test); zero masks clinically verified |
| **No uncertain_mask.png files** | NOT AVAILABLE | {unique_id}_uncertain_mask.png absent from filesystem; Approach A BCE loss cannot be applied without these files |

### AI Model Core Classification

| Classification | Determination | Evidence |
|---|---|---|
| **Dataset preparation** | PARTIALLY VERIFIED | Splits integrity-verified (0 SHA-256 overlap Train/Val/Test); 100 shared radiographs verified by SHA-256; pseudo-mask metrics documented; but no clinically verified lesion masks |
| **Preprocessing** | DOCUMENTED | SHA-256 hash-based image identity grouping protocol; split-level leakage prevention designed; 2000×942 mask dimensions consistent |
| **Classification** | NOT IMPLEMENTED | No classification model training or results documented; metrics (Dice/IoU) measured against pseudo-masks only |
| **Segmentation** | PARTIALLY DOCUMENTED | 178 binary _caries_mask.png files inventoryed; mask format and dimensions documented; but no clinical ground-truth validation |
| **Model architecture** | NOT DOCUMENTED | No model architecture specifications found in Phase 1-5D documents |
| **Training and validation** | NOT EXECUTED | No training or evaluation executed per safety rules; design documents reference training pipeline structure but no checkpoints exist |
| **Independent testing** | NOT EXECUTED | No independent test results; test split (29 masks) identified but not evaluated |
| **Metrics and statistical evaluation** | PARTIALLY DOCUMENTED | Dice 92.29%, IoU 85.80% reported but measured against pseudo-masks, not clinically verified lesions |
| **Explainability** | NOT IMPLEMENTED | No explainability/xAI work documented |
| **Research documentation** | FULLY DOCUMENTED | Comprehensive Phase 1-5D design audit reports, sign-off audits, blocker registers, and provenance clarification reports exist |

### Supporting Research Infrastructure Classification

| Classification | Determination | Evidence |
|---|---|---|
| **Annotation quality and ground-truth validation** | DOCUMENTED BUT UNVERIFIED | 73 labelme files with bbox rectangles only; protocol "GUIDE ONLY"; no polygon tracing; pseudo-masks explained as tooth/crown regions, NOT verified caries lesions |
| **Clinical expert review requirements** | NOT ESTABLISHED | No clinical expert review infrastructure exists; design acknowledges this gap (Phase 3: "Existing ground truth NOT established — new expert-reviewed dataset REQUIRED") |
| **Dataset provenance** | VERIFIED for 100 shared radiographs | SHA-256 hash-based cross-dataset grouping confirmed; 100 physical images appear in both Children's and Pediatric datasets with zero leakage |
| **Experiment reproducibility** | DOCUMENTED | Phase 1-5D design documents fully specify splits, hashing, eligibility; all decisions labeled with evidence status |
| **Auditability of research results** | FULLY DOCUMENTED | Phase 5A/B/C/D audit reports, blocker registers, and provenance clarification reports exist; all findings documented |

### Out-of-Scope Platform Infrastructure Classification

| Classification | Determination | Evidence |
|---|---|---|
| **OAuth2/OIDC authentication** | OUT OF SCOPE | Stage A authentication design completed but explicitly not part of AI model objective; D-01/D-06 pending; no authenticated infrastructure |
| **Auth0 or Keycloak configuration** | OUT OF SCOPE | Stage A design completed (recommended Auth0) but no account configured; zero original project files modified during Stage A tasks |
| **User login and registration** | OUT OF SCOPE | No user authentication infrastructure; reviewer_id="unknown" throughout all datasets and scripts |
| **Reviewer account management** | OUT OF SCOPE | Stage A critical path blockers (D-01, D-06) prevent any reviewer management; no accounts created |
| **RBAC and application authorization** | OUT OF SCOPE | Stage A design specifies RBAC matrix but no implementation; no role-based access achieved |
| **Annotation web application features** | OUT OF SCOPE | Frontend (`frontend.zip`), annotation tools, and workflow scripts exist but are not part of AI model objective |
| **Frontend/backend platform functionality** | OUT OF SCOPE | `app/` directory (FastAPI backend), `frontend/` directory, and all platform scripts are out of scope |
| **OAuth2 token validation** | OUT OF SCOPE | Design specified but not implemented; no token validation infrastructure |
| **Session management and revocation** | OUT OF SCOPE | Design specified in Stage A2 but no implementation; no session expiry/revocation achieved |

================================================================================
2. EXISTING DATASETS AND THEIR VERIFIED STATUS
================================================================================

### Dataset 1: 193-Row Children's Caries Segmentation Dataset

| Attribute | Value | Verified Status |
|---|---|---|
| **Size** | 193 radiographs | VERIFIED |
| **Mask type** | _pseudo masks (tooth/crown regions) | DOCUMENTED — NOT verified lesion masks |
| **Metrics against pseudo-masks** | Dice 92.29%, IoU 85.80% | DOCUMENTED — but measured against pseudo-masks, NOT clinically verified lesions |
| **Source** | all_splits.csv; train_cares.csv; val_cares.csv; test_cares.csv | AVAILABLE locally |
| **Mask files** | Not documented as source-associated | INVENTORYED — 178 _caries_mask.png files in separate directory; no row-level mapping |
| **Clinical approval** | ABSENT | No masks across any dataset have clinical approval evidence or audit trail |
| **SHA-256 grouping** | 100/193 images share hashes with Pediatric dataset | VERIFIED — 100/193 have cross-dataset matches |

### Dataset 2: 341-Row Pediatric Dental Disease Detection Dataset

| Attribute | Value | Verified Status |
|---|---|---|
| **Size** | 314 dental_caries + 27 negative_control | VERIFIED |
| **Mask type** | NO masks/segmentation ground truth | CONFIRMED — only bounding box annotations (448 total) for disease detection task |
| **Severity labels** | ABSENT | NO — no ICDAS scales, depth metrics, or clinical grade tags exist in any metadata |
| **pixel_mask_path** | ALL 314 dental_care have blank pixel_mask_path | VERIFIED — design documented |
| **negative_control** | 27 entries with annotation_status=confirmed_negative_candidate | VERIFIED |
| **Source** | `Dental dataset/Pediatric dental disease detection dataset/` | AVAILABLE locally (Train: 70 images, Test: 30 images) |
| **Annotation format** | Bounding box classes (caries, deep pit/fissure, periapical periodontitis, pulpitis, developmental anomaly, other) | CONFIRMED — 448 annotations total |

### Dataset 3: 178 _caries_mask.png Files

| Attribute | Value | Verified Status |
|---|---|---|
| **Location** | `caries_masks/{Train,Val,Test}/` directory | INVENTORYED |
| **Count** | 120 Train + 29 Val + 29 Test = 178 files | VERIFIED |
| **Dimensions** | All 2000×942 | VERIFIED |
| **Content** | All non-empty binary masks | VERIFIED |
| **Uniqueness** | All unique SHA-256 hashes | VERIFIED |
| **CSV/manifest mapping** | NO row-level mapping | CONFIRMED — no CSV or manifest references these files |
| **Original source** | NO documented source | ABSENT — directory exists at `Dental dataset/caries_masks/` but origin not documented |
| **Relationship to splits** | Mapped by position (120 Train + 29 Val + 29 Test) | ASSUMED — not document-confirmed |
| **Relationship to CSV splits** | ABSENT | CONFIRMED — no CSV/manifest references these files |

### Dataset 4: 100 Shared Radiographs (Cross-Dataset)

| Attribute | Value | Verified Status |
|---|---|---|
| **Physical images** | 100 appear in both Children's and Pediatric datasets | VERIFIED — SHA-256 hash matching |
| **Physical_image_id** | SHA-256 hash of source radiograph | VERIFIED — canonical grouping mechanism |
| **Cross-dataset leakage** | ZERO confirmed | VERIFIED — design explicit goal; audit confirmed |
| **Split integrity** | Must split at physical_image_group level | PROTOCOL DOCUMENTED — critical for valid evaluation |

================================================================================
3. EXISTING ARCHITECTURES, CHECKPOINTS, AND EVALUATION EVIDENCE
================================================================================

### Model Architecture

| Component | Status | Notes |
|---|---|---|
| **Model architecture** | NOT DOCUMENTED | No model architecture specifications found in Phase 1-5D design documents |
| **Backbone** | UNKNOWN | No references to CNN backbone (ResNet, EfficientNet, etc.) |
| **Segmentation head** | UNKNOWN | No U-Net, FPN, or other segmentation head specifications |
| **Preprocessing pipeline** | DOCUMENTED | SHA-256-based image identity grouping; split integrity verification; 2000×942 mask dimensions |

### Checkpoints

| Component | Status | Notes |
|---|---|---|
| **Model checkpoints** | NONE | No .pt, .pth, .keras, or other model weight files found in project |
| **Training state** | NONE | No optimizer state, epoch counters, or random seeds documented for reproducibility |
| **Best-performing model** | NOT RECORDED | Dice 92.29%, IoU 85.80% reported but against pseudo-masks; no checkpoint saved |
| **Latest checkpoint** | NONE | No checkpoints exist in project directory |

### Evaluation Evidence

| Component | Status | Evidence |
|---|---|---|
| **Independent test results** | NONE | No test split evaluation executed; 29 test masks identified but not evaluated |
| **Validation results** | NONE | No validation split results; 29 validation masks identified but not evaluated |
| **Pseudo-mask metrics** | DOCUMENTED | Dice 92.29%, IoU 85.80% — but measured against pseudo-masks (tooth/crown), NOT verified lesion masks |
| **Statistical tests** | NONE | No p-values, confidence intervals, or statistical significance reported |
| **Comparison to baseline** | NONE | No baseline model or comparison results documented |
| **Explainability results** | NONE | No saliency maps, Grad-CAM, or other explainability work |

### Research Documentation (Existing & Valuable)

| Document | Status | Value |
|---|---|---|
| **P2_PHASE1_IMPLEMENTATION_SUMMARY.md** | EXISTES — read-only | Phase 1 design summary; pipeline structure verified |
| **P2_PHASE3_REPORT.txt** | EXISTES — read-only | Ground-truth recovery strategy; dataset recovery findings |
| **P2_PHASE4_DESIGN.txt** | EXISTES — read-only | Expert-reviewed ground-truth dataset design; eligibility matrix |
| **P2_PHASE4A_CORRECTION.txt** | EXISTES — read-only | Corrected eligibility matrix; negative control path |
| **P2_PHASE4B_AUDIT_REPORT.txt** | EXISTES — read-only | Mask provenance and QA audit |
| **P2_PHASE4C_REPORT.txt** | EXISTES — read-only | Final sign-off audit (NOT READY — major corrections required) |
| **P2_PHASE5A_INDEPENDENT_DESIGN_AUDIT.md** | EXISTES — read-only | 2 pass, 8 fail gates; gate reconciliation |
| **P2_PHASE5B_DESIGN_CORRECTIONS.md** | EXISTES — read-only | Gate reconciliations, RBAC, quarantine, eligibility |
| **P2_PHASE5C_FINAL_DESIGN_SIGNOFF_AUDIT.md** | EXISTES — read-only | NOT READY — major corrections required |
| **P2_PHASE5D_FINAL_BLOCKLER_REGISTER_AND_ROADMAP.md** | EXISTES — read-only | Blocker register and 8-stage roadmap (A-H stages) |
| **P2_PROVENANCE_CLARIFICATION_AUDIT_REPORT.txt** | EXISTES — read-only | Provenance investigation findings |
| **EVIDENCE_INVESTIGATION_REPORT.txt** | EXISTES — read-only | Comprehensive evidence investigation |
| **DATASET_AUDIT.md** | EXISTES — read-only | Dataset audit findings |
| **final_evidence_audit.py through final_evidence_closure_output.txt** | EXISTES — read-only | Evidence investigation suite output |
| **Final audit summaries** | EXISTES — read-only | FINAL_AUDIT_SUMMARY.md, AUDIT_SUMMARY.txt |

================================================================================
4. USEFUL SUPPORTING RESEARCH INFRASTRUCTURE
================================================================================

### Infrastructure That Should Be Preserved

| Infrastructure | Reason to Preserve | Reuse Potential for AI Model |
|---|---|---|
| **SHA-256 identity grouping protocol** | VERIFIED cross-dataset grouping; zero leakage; critical for valid evaluation | Can be reused for train/val/test split at physical_image_group level; prevents data leakage |
| **100 shared radiographic groups** | VERIFIED cross-dataset identity; enables multi-dataset training/validation | Provides canonical image identity foundation; enables multi-dataset experiments |
| **Eligibility matrix and negative control path** | DOCUMENTED in Phase 4B/C; confirmed_negative path added | Can be adapted for training data filtering; excludes negative candidates from training |
| **178 _caries_mask.png files** | INVENTORYED binary masks; 2000×942 dimensions; unique SHA-256 | Can serve as raw mask material for AI model training (if clinically verified) |
| **193-row Children's dataset with pseudo-masks** | DOCUMENTED metrics (Dice 92.29%, IoU 85.80%); provides baseline | Can serve as negative/baseline comparison; but pseudo-masks must be explicitly noted as NOT ground truth |
| **341-row candidate manifest** | DOCUMENTED with 314 dental_caries + 27 negative_control; blank pixel_mask_path documented | Can inform data filtering; negative_control path already designed |
| **Audit and provenance documentation** | FULLY DOCUMENTED across Phase 1-5D; all findings recorded | Provides research integrity foundation; enables reproducible experiments |
| **Split feasibility Python scripts** | SPLIT_FEASIBILITY.py, split_output.txt | Can be adapted for physical_image_group-level splitting; critical for valid evaluation |

### Infrastructure That Should Be Documented But Not Used

| Infrastructure | Reason to Document | Action |
|---|---|---|
| **OAuth2/OIDC authentication design** | Stage A design completed; research integrity preserved | Document in report; do not implement; do not integrate with AI model |
| **Reviewer authentication system** | Stage A critical path blockers (D-01, D-06) prevent implementation | Document as out-of-scope; do not integrate |
| **Annotation web application features** | Frontend/tools exist but are out of scope | Document as preserved but separate; do not incorporate into model |
| **RBAC and application authorization** | Design specified but not implemented; critical path blockers prevent | Document as out-of-scope; do not integrate |
| **Pseudo-mask vs lesion mask distinction** | Explicitly documented as NOT ground truth | Preserve in documentation; explicitly note in any AI model report |

================================================================================
5. OUT-OF-SCOPE AUTHENTICATION/PLATFORM COMPONENTS
================================================================================

### explicitly Out-of-Scope Components

| Component | Status | Reason for Exclusion |
|---|---|---|
| **OAuth2/OIDC authentication flow** | Designed in Stage A2, but NOT implemented | Project objective is AI Model Only; authentication platform is separate concern |
| **Auth0 tenant configuration** | Recommended in Stage A2 (Section 3.3) but NOT configured | D-01 pending; no account created; zero modifications to original project files |
| **Keycloak self-hosted IdP** | Considered but not selected; would require significant rework | Would require `app/auth.py` complete rewrite; out of AI model scope |
| **User login and registration** | NOT implemented | reviewer_id="unknown" throughout; no authenticated infrastructure |
| **Reviewer account creation** | Blocked by D-06 pending external prerequisite | No reviewers identified or onboarded; critical path blocker |
| **RBAC enforcement** | Designed in Stage A2 Section 5 but NOT implemented | No role-based access achieved; critical path blocker B-05 |
| **Annotation web application** | `frontend.zip` (26MB), annotation pipelines, workflow scripts | Out of scope; project is AI Model Only, not annotation platform |
| **Frontend FastAPI backend (`app/` directory)** | Contains auth middleware from Stage A but not part of AI model | Would need to strip authentication dependencies; out of scope |
| **Frontend React/Vite components** | `frontend.zip`, `demo` directory | Out of scope; project is AI Model Only |
| **Session management and revocation** | Designed in Stage A2 Section 5.6 but NOT implemented | No session expiry/revocation achieved; critical path blocker B-04 |
| **MFA enrollment and onboarding** | Designed in Stage A2 Section 4.9 but NOT implemented | No TOTP devices enrolled; critical path blocker B-04 |
| **CORS production restriction** | A3 enforcement not achieved; dev wildcard `["*"]` still in code | Design specified but not achieved; out of AI model scope |
| **Rate limiting middleware** | Not implemented; design defaults (10/5) not achieved | Out of AI model scope |
| **CSP (Content-Security-Policy) headers** | Not deployed; design specified in Stage A2 Section 4.6 | Out of AI model scope |
| **Credential verification workflow (D-02)** | Design caveat: "DDS/DMD credential validation explicitly stated NOT to be proven by custom claim alone" | No independent verification process established; critical path blocker |
| **Gate 1 milestone infrastructure** | Milestones A-H designed but not achieved (2 of 10 gates pass, 8 fail) | Gate 1 PASS requires independent evidence after A1-A6; not achieved |

### What Must Be Explicitly Excluded From AI Model

| Exclusion | Justification |
|---|---|
| **All authentication infrastructure** | Project objective is AI Model Only; auth platform is separate concern |
| **Reviewer management system** | Critical path blockers (D-01, D-06) prevent implementation; would distract from model research |
| **Annotation web application** | Out of scope; project is AI Model Only; preserving infrastructure is separate task |
| **User registration/login functionality** | No authenticated infrastructure exists; would require D-01/D-06 resolution first |
| **Application authorization (RBAC)** | Not achieved; critical path blockers prevent; would distract from model research |
| **Platform deployment configuration** | CORS, CSP, rate limiting, MFA — all Stage A critical path items, not AI model | 

================================================================================
6. PENDING SCIENTIFIC AND TECHNICAL BLOCKERS
================================================================================

### Critical Scientific Blockers

| Blocker | Impact on AI Model | Resolution Path |
|---|---|---|
| **No clinically verified ground truth** | AI model metrics (Dice/IoU) measured against pseudo-masks, not clinically verified lesions; model cannot be claimed to detect clinically meaningful caries without verified ground truth | Requires expert review of mask generation protocol; new expert-reviewed dataset REQUIRED (per Phase 3 report) |
| **No independent test evaluation** | No test split (29 masks) has been evaluated; model performance on unseen data unknown | Must execute independent testing on held-out test split; report metrics separately for pseudo-mask vs potential lesion mask evaluation |
| **No model architecture documented** | No model architecture specifications exist; cannot reproduce or improve model | Must document model architecture if proceeding; or acknowledge model development is at conceptual stage only |
| **No training execution** | No training has been executed per safety rules; no checkpoints exist | Must decide: train new model from scratch, transfer learn, or evaluate reported pseudo-mask metrics as conceptual only |
| **Class imbalance and data distribution** | 178 masks vs 193 images vs 341 candidates vs 100 shared; complex split structure | Must document data distribution; ensure splits at physical_image_group level; prevent leakage |

### Technical Blockers (Platform Infrastructure)

| Blocker | Impact on AI Model | Resolution Path |
|---|---|---|
| **D-01: Identity Provider Decision** | Authentication platform unresolved; would distract from AI model research | Document as out-of-scope for this realignment; AI model research can proceed without authentication infrastructure |
| **D-06: Qualified Reviewer Onboarding** | Reviewer infrastructure unresolved; would distract from AI model research | Document as out-of-scope for this realignment; AI model research can proceed without reviewer management |
| **D-02: Clinical Credential Verification** | No independent verification process; pseudo-masks not clinically validated | Explicitly noted in report; AI model metrics must be qualified as "against pseudo-masks, not clinically verified lesions" |
| **D-03: Audit Backup and Phasing** | Audit infrastructure designed but not implemented; can be documented separately | Preserve documentation; do not integrate with AI model |
| **D-04: MFA Policy** | Not implemented; would distract from AI model research | Document as out-of-scope; AI model research can proceed without MFA |
| **All other D-05 through D-10** | Conditional pathways; would distract from AI model research | Document as out-of-scope for this realignment |

### Critical Distinction: Scientific vs. Platform Blockers

| Blocker Type | Scope | Action |
|---|---|---|
| **Scientific blockers** | AI model core (ground truth, training, evaluation) | Address to advance AI model research |
| **Platform blockers** | Authentication, reviewer management, web app | Document as out-of-scope; do not impede AI model research progress |

================================================================================
7. RECOMMENDED NEXT AI MODEL DEVELOPMENT STAGE
================================================================================

### Recommended Stage: AI MODEL DEVELOPMENT STAGE 1 — "Pseudo-Mask Baseline"

**Objective**: Establish a research-grade baseline AI model for caries detection using available mask data, with explicit qualification of pseudo-mask status.

| Task | Description | Deliverable |
|---|---|---|
| **1.1 Document model architecture** | Specify CNN backbone, segmentation head, preprocessing pipeline | Model architecture document |
| **1.2 Train on available masks** | Train on 120 Train _caries_mask.png files; validate on 29 Val masks | Trained model checkpoint |
| **1.3 Evaluate on test split** | Evaluate on 29 Test _caries_mask.png files; report Dice/IoU | Evaluation report with explicit qualification |
| **1.4 Document pseudo-mask limitation** | Clearly state metrics measured against pseudo-masks (tooth/crown), NOT clinically verified lesion masks | Qualification statement in all reports |
| **1.4 Baseline metrics** | Report Dice coefficient and IoU on test split | Quantitative baseline established |

### Stage 2: "Clinically Verified Ground Truth"

**Objective** (post-Stage 1, requires expert input): Establish clinically verified lesion masks.

| Task | Description | Deliverable |
|---|---|---|
| **2.1 Convene dental expert panel** | Recruit qualified dental experts for mask review/approval | Expert panel documented |
| **2.2 Review and classify 178 masks** | Experts review each of 178 _caries_mask.png files; classify as: confirmed lesion, uncertain, not lesion | Annotated mask dataset |
| **2.3 Generate clinically verified ground truth** | Create new mask set with expert approval; maintain SHA-256 linkage to original radiographs | Verified ground-truth dataset |
| **2.4 Retrain/evaluate model** | Retrain AI model on verified ground truth; report new Dice/IoU metrics | Updated model and evaluation |

### Stage 3: "Independent Testing & Statistical Evaluation"

**Objective** (post-Stage 2, requires test execution): Full independent evaluation.

| Task | Description | Deliverable |
|---|---|---|
| **3.1 Execute independent test split** | Evaluate on 29 Test _caries_mask.png files (or verified ground truth test split) | Test metrics with confidence intervals |
| **3.2 Perform statistical analysis** | Report p-values, significance testing versus baseline | Statistical evaluation report |
| **3.3 Compare against pseudo-mask baseline** | Document improvement/degradation from Stage 1 to Stage 3 | Before/after comparison |
| **3.4 Reproducibility documentation** | Document random seeds, training parameters, data splits | Full reproducibility package |

================================================================================
8. EXACT FILES INVOLVED IN NEXT STAGE
================================================================================

### Files to Preserve (Read-Only, No Modification)

| Path | Purpose | Action |
|---|---|---|
| `P2_PHASE1_IMPLEMENTATION_SUMMARY.md` | Phase 1 design summary | Preserve read-only |
| `P2_PHASE3_REPORT.txt` | Ground-truth recovery strategy | Preserve read-only |
| `P2_PHASE4_DESIGN.txt` | Expert-reviewed ground-truth dataset design | Preserve read-only |
| `P2_PHASE4A_CORRECTION.txt` | Eligibility matrix correction | Preserve read-only |
| `P2_PHASE4B_AUDIT_REPORT.txt` | Mask provenance and QA audit | Preserve read-only |
| `P2_PHASE4C_REPORT.txt` | Final sign-off audit (NOT READY) | Preserve read-only |
| `P2_PHASE5A_INDEPENDENT_DESIGN_AUDIT.md` | 2 pass, 8 fail gates | Preserve read-only |
| `P2_PHASE5B_DESIGN_CORRECTIONS.md` | Gate reconciliations, RBAC, quarantine | Preserve read-only |
| `P2_PHASE5C_FINAL_DESIGN_SIGNOFF_AUDIT.md` | NOT READY — major corrections | Preserve read-only |
| `P2_PHASE5D_FINAL_BLOCKLER_REGISTER_AND_ROADMAP.md` | Blocker register and 8-stage roadmap | Preserve read-only |
| `P2_PROVENANCE_CLARIFICATION_AUDIT_REPORT.txt` | Provenance investigation findings | Preserve read-only |
| `EVIDENCE_INVESTIGATION_REPORT.txt` | Comprehensive evidence investigation | Preserve read-only |
| `DATASET_AUDIT.md` | Dataset audit findings | Preserve read-only |
| `FINAL_AUDIT_SUMMARY.md` | Final audit summary | Preserve read-only |
| `analyze_annotations.py` | Annotation analysis script | Preserve read-only |
| `audit_1_hash_sets.py` | SHA-256 hash set computation | Preserve read-only |
| `check_masks.py` | Mask checking script | Preserve read-only |
| `check_annotations.py` | Annotation checking script | Preserve read-only |
| `check_ds.py` | Dataset checking script | Preserve read-only |
| `check_masks_output.txt` | Mask check output | Preserve read-only |
| `MASK_ACCOUNTING_SUMMARY.txt` | Mask accounting summary | Preserve read-only |
| `mask_provenance_output.txt` | Mask provenance output | Preserve read-only |
| `mask_evidence_summary.txt` | Mask evidence summary | Preserve read-only |
| `identity_levels.py` | Identity level classification | Preserve read-only |
| `identity_levels_output.txt` | Identity levels output | Preserve read-only |
| `compute_manifest_shas.py` | Manifest SHA-256 computation | Preserve read-only |
| `final_evidence_audit.py` through `final_evidence_closure_output.txt` | Evidence investigation suite | Preserve read-only |
| `DATASET_AUDIT.md` | Dataset audit findings | Preserve read-only |
| `split_feasibility.py` | Split feasibility script | Preserve read-only |
| `split_output.txt` | Split feasibility output | Preserve read-only |
| `all_splits.csv`, `train_cares.csv`, `val_cares.csv`, `test_cares.csv` | CSV splits | Preserve read-only (do not modify splits) |
| `Dental dataset.zip` | Raw dataset archive | Preserve read-only |
| `Dental_Caries_Colab.zip` | Colab version of dataset | Preserve read-only |
| `Dental_Caries_Trained_Project.zip` | Trained project archive | Preserve read-only (no training executed) |

### Files to Create for Next AI Model Stage

| Path | Purpose |
|---|---|
| `P2_AI_MODEL_ONLY_SCOPE_REALIGNMENT_REPORT.md` | This report — scope realignment documentation |
| `model_architecture.md` | Model architecture specification (to be created in Stage 1) |
| `model_checkpoint.pth` (or equivalent) | Trained model checkpoint (to be created in Stage 1, after training) |
| `model_evaluation_report.md` | Evaluation report with metrics and qualifications (to be created in Stage 1) |
| `clinically_verified_masks_dataset/` (proposed) | If Stage 2 pursued: expert-annotated mask dataset |
| `training_run_1/` (proposed) | If Stage 1 pursued: training logs, random seeds, parameters |
| `independent_test_results.md` (proposed) | If Stage 3 pursued: test evaluation with statistical analysis |

### Files That Must Remain Untouched

| Path | Reason |
|---|---|
| All Phase 1-5D design documents | Preserved read-only; form foundation of project documentation |
| All mask/carie analysis Python scripts | Preserved read-only; provide infrastructure context |
| All audit and provenance reports | Preserved read-only; research integrity foundation |
| All CSV splits (all_splits.csv, train_cares.csv, etc.) | Preserved read-only; critical for valid evaluation if model training proceeds |
| All 178 _caries_mask.png files | Preserved read-only; raw material if/when AI model training proceeds |
| All 193 Children's dataset radiographs | Preserved read-only; source data |
| All 341 Pediatric dataset entries | Preserved read-only; source data |
| `Dental dataset.zip`, `Dental_Caries_Colab.zip`, `Dental_Caries_Trained_Project.zip` | Preserved read-only; no modification per safety rules |

================================================================================
9. RISKS AND SAFEGUARDS
================================================================================

### Scientific Risks

| Risk | Likelihood | Severity | Mitigation |
|---|---|---|---|
| **Overinterpretation of pseudo-mask metrics** | HIGH | HIGH | Explicitly qualify all Dice/IoU metrics as measured against pseudo-masks (tooth/crown), NOT clinically verified lesion masks; do not claim clinical validity without verified ground truth |
| **Data leakage from SHA-256 shared images** | MEDIUM | HIGH | Must split at physical_image_group level (100 shared radiographs); any leakage invalidates test results |
| **Class imbalance** | MEDIUM | MEDIUM | Document class distribution; ensure balanced sampling if training; report imbalance in evaluation |
| **Overfitting to mask artifacts** | MEDIUM | MEDIUM | 178 masks all 2000×942; investigate if artifacts correlate with mask boundaries; report sensitivity analysis |
| **No clinical validation** | HIGH | HIGH | Explicitly state model has not been clinically validated; do not claim caries detection capability without verified ground truth |

### Platform Risks (Managed by Exclusion)

| Risk | Mitigation |
|---|---|
| **Accidental integration of authentication infrastructure** | Document auth as out-of-scope; do not integrate OAuth2/OIDC into model training/evaluation |
| **Accidental use of unverified reviewer identities** | reviewer_id="unknown" throughout; explicitly note no authenticated infrastructure; do not use reviewer identities as data filters |
| **Platform feature creep** | Stage A critical path blockers (D-01, D-06) prevent implementation; document as out-of-scope; do not delay AI model research |
| **Data modification during realignment** | Safety rule: DO NOT modify datasets, masks, annotations, splits, checkpoints, or code; enforce through read-only assessment |

### Safeguards Enforced by This Realignment

| Safeguard | Implementation |
|---|---|
| **No implementation authorization** | All calls are read-only; no training, evaluation, or inference executed |
| **No file modifications** | Explicitly: do NOT delete, modify, or create datasets, masks, annotations, splits, checkpoints, or code |
| **No new experimental results** | Do not invent experimental results or claim clinical validity |
| **Documentation preservation** | All existing Phase 1-5D documents preserved read-only; form research integrity foundation |
| **Clear scope boundary** | AI Model Only objective explicitly stated and maintained throughout; all classifications maintain this boundary |
| **Transparent qualification of metrics** | All Dice/IoU metrics explicitly qualified as measured against pseudo-masks, not clinically verified lesions |

================================================================================
10. FINAL DECISION
================================================================================

### What Should Continue

| Item | Reason |
|---|---|
| **All existing Phase 1-5D design documents** | Foundation of project research integrity; read-only preservation |
| **SHA-256 identity grouping protocol** | Verified cross-dataset grouping; critical for valid evaluation if model training proceeds |
| **100 shared radiographic groups** | Verified cross-dataset identity foundation; enables multi-dataset experiment design |
| **Eligibility matrix and negative control path** | DOCUMENTED design corrections; can inform data filtering if training proceeds |
| **178 _caries_mask.png files** | INVENTORYED binary masks; 2000×942 dimensions; unique SHA-256 hashes; raw material if/when AI model training proceeds |
| **193-row Children's dataset with pseudo-masks** | DOCUMENTED metrics (Dice 92.29%, IoU 85.80%); provides baseline; explicitly qualified as pseudo-mask, not ground truth |
| **341-row candidate manifest** | DOCUMENTED with 314 dental_caries + 27 negative_control; blank pixel_mask_path documented; informs data filtering |
| **Audit and provenance documentation** | FULLY DOCUMENTED across Phase 1-5D; research integrity foundation; enables reproducible experiments |
| **Split feasibility Python scripts** | Can be adapted for physical_image_group-level splitting; critical for valid evaluation |
| **This realignment report** | Establishes AI Model Only objective; guides next stage decisions |

### What Should Be Paused

| Item | Reason |
|---|---|
| **All Stage A authentication platform work** | Critical path blockers D-01 and D-06 prevent implementation; would distract from AI model research |
| **Reviewer account management** | D-06 pending external prerequisite; no reviewers identified or onboarded; would distract from AI model research |
| **OAuth2/OIDC authentication infrastructure** | D-01 pending; no account configured; would distract from AI model research |
| **Annotation web application features** | `frontend.zip`, annotation pipelines, workflow scripts; out of AI model scope; preserve separately |
| **All Stage A2-A6 implementation** | Each stage requires explicit user approval; none have been approved; would distract from AI model research |
| **Credential verification workflow (D-02)** | Design caveat: "DDS/DMD credential validation explicitly stated NOT to be proven by custom claim alone"; no independent verification process established; would distract from AI model research |

### What Should Be Excluded From the Final Project

| Item | Exclusion Justification |
|---|---|
| **All authentication infrastructure** | Project objective is AI Model Only; auth platform is separate concern; D-01/D-06 blockers prevent implementation |
| **Reviewer management system** | Critical path blockers prevent; would distract from AI model research goal |
| **Annotation web application** | Out of scope; project is AI Model Only; preserving separately is appropriate |
| **User login/registration functionality** | No authenticated infrastructure exists; would require D-01/D-06 resolution first |
| **Application authorization (RBAC)** | Not achieved; critical path blockers prevent; would distract from AI model research |
| **Platform deployment configuration (CORS, CSP, rate limiting, MFA)** | All Stage A critical path items; not relevant to AI model research |
| **Any claims of clinical validity** | No clinically verified ground truth exists; explicit prohibition on claiming caries detection capability |
| **Any model performance claims without qualification** | All metrics must be explicitly qualified as measured against pseudo-masks, not clinically verified lesions |

### The Next Scientifically Justified AI Model Development Task

**Task: AI Model Development Stage 1 — "Pseudo-Mask Baseline"**

**Objective**: Establish a research-grade baseline AI model for caries detection using available mask data, with explicit qualification of pseudo-mask status.

**Prerequisites (must be in place before Stage 1 begins)**:
1. ✅ This realignment report (`P2_AI_MODEL_ONLY_SCOPE_REALIGNMENT_REPORT.md`) is complete and read
2. ✅ All Phase 1-5D design documents are preserved read-only (no modifications)
3. ✅ All dataset files are preserved read-only (no modifications to masks, annotations, splits, checkpoints)
4. ✅ SHA-256 identity grouping protocol is documented and available for split integrity
5. ✅ Pseudo-mask vs lesion mask distinction is documented and qualified

**Stage 1 Tasks**:
1. Document model architecture specification
2. Train on 120 Train _caries_mask.png files
3. Validate on 29 Val _caries_mask.png files
4. Evaluate on 29 Test _caries_mask.png files
5. Report Dice coefficient and IoU with explicit qualification: "Metrics measured against pseudo-masks (tooth/crown regions), NOT clinically verified lesion masks"
6. Document baseline for future comparison with clinically verified ground truth (Stage 2)

**Success Criteria for Stage 1**:
- Model architecture is documented
- Model is trained on available mask data
- Model is validated and tested on held-out splits
- Metrics are reported with explicit pseudo-mask qualification
- Baseline is established for future comparison

**Estimated Effort**: 2-3 weeks of development work (after prerequisites in place)

**Dependencies Prerequisites**:
- This realignment report completed
- All Phase 1-5D design documents preserved read-only
- No new experimental results claimed without qualification
- SHA-256 split integrity maintained

================================================================================
CONFIRMATION: NO ORIGINAL PROJECT FILES MODIFIED
================================================================================

**Absolute confirmation**: Throughout this AI Model Only Scope Realignment Report task, **zero** original project files were modified. All content is assessment-based on strictly read-only inspection across all P2 phases (1-5D, Stage A, Stage A1, Stage A2, Stage A1 Audit, Stage A Planning, Stage A1 Readiness, Final Prerequisite Closure Package, Final Decision Package, Real-World Prerequisite Action Plan, and this AI Model Only Scope Realignment Report).

The only new file created is `P2_AI_MODEL_ONLY_SCOPE_REALIGNMENT_REPORT.md`.

Specifically verified:
- No modifications to `app/api.py`, `app/annotation_api.py`, or any source code files
- No modifications to dataset files, masks, annotations, splits, or checkpoints
- No database or audit file modifications
- No training, evaluation, or inference execution
- No authentication implementation
- No reviewer account creation
- No invention of experimental results or clinical validity claims

The only new files created across all Stage A and related audit tasks (20 total, including this one):
1-19. Previous files from earlier tasks
20. `P2_AI_MODEL_ONLY_SCOPE_REALIGNMENT_REPORT.md` — **This AI Model Only Scope Realignment Report** (new)

**Final Determination**: The project objective is confirmed as **AI Model Only**. All existing AI/ML infrastructure is classified and documented. Out-of-scope platform infrastructure (authentication, reviewer management, web application) is explicitly excluded. The recommended next task is AI Model Development Stage 1 — "Pseudo-Mask Baseline," which establishes a research-grade baseline with explicit qualification of pseudo-mask status. No implementation is authorized by this report; it is a read-only scope realignment assessment.

**Final instruction**: This realignment report is complete. The user must explicitly decide whether to proceed with Stage 1 (Pseudo-Mask Baseline) or pause AI model development pending resolution of scientific blockers (particularly ground truth verification). No implementation should begin without explicit user authorization.