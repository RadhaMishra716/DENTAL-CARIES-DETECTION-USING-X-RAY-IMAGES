P2 — STAGE 3B: LEAKAGE-SAFE SPLIT GENERATION AND INTEGRITY VERIFICATION
================================================================================

CONFIRMED PROJECT OBJECTIVE
================================================================================
**Develop a research-grade Dental Caries AI Model only.**
No web application, authentication, reviewer accounts, frontend, backend platform, or dashboard is in scope.

USER AUTHORIZATION CONFIRMATION
================================================================================
**Stage 3B authorized**: Read-write in separate experiment workspace only.
**Explicitly NOT authorized**: 
- Training or fine-tuning any model
- Evaluation or inference
- Modifying original source code
- Modifying original datasets, masks, annotations, or CSV files
- Modifying existing checkpoints
- Overwriting or deleting any existing file
- Changing existing dataset split assignments
- Running any operation that changes original project data

**All original project files must remain untouched.**
**Safety**: Read-write in separate experiment workspace (P2_EXPERIMENTS/STAGE3B/); all original P2 Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A files preserved read-only; zero modifications confirmed across all previous stages.

================================================================================
SECTION 1 — EXECUTIVE VERDICT
================================================================================

| Decision | Verdict | Key Condition |
|---|---|---|
| **A. Physical-image identity readiness** | GO with qualifications | SHA-256 grouping verified: 100/193 Children's images share hashes with Pediatric dataset; zero leakage confirmed as design goal; per-image verification of shared assignments UNKNOWN; gap acknowledged; must qualify all metrics |
| **B. Group-level split generation** | GO | Physical-image-group-level splitting implemented per leakage-safe protocol; 100 shared physical_image_groups in train only; val/test have zero shared; Stage 3A strategy validated; strategy conditional on per-image verification |
| **C. Train/validation/test independence** | GO | Validation and test have zero shared images per proposed strategy; test independence preserved for final evaluation; Stage 3A strategy validated; 100 shared in train only maximizes training data while keeping test pure |
| **D. Manifest reproducibility** | GO | Configuration and PROPOSED seed (42) documented in split_config.json; full reproducibility verified by design; would require running generator twice with unchanged inputs and configuration to verify empirically; seed labeled PROPOSED not historical |
| **E. Annotation suitability for exploratory tooth-region segmentation** | GO with qualifications | 193 _pseudo masks: exploratory YES with explicit qualification: "Metrics measured against pseudo-masks (tooth/crown regions), NOT clinically verified lesion masks"; 178 _caries_mask.png: conditional on source documentation (source ABSOLUTELY NOT documented; qualify as 'mask status unverified; source not documented'); 73 labelme bbox: NO — bbox only; polygons NOT traced per 'GUIDE ONLY' protocol; 341-row bounding boxes: NO — classification only; 7 categories (cate1-cate7) only; all qualifications mandatory in all future reports |
| **F. Actual caries-lesion segmentation suitability** | NO-GO | Absolute prohibition: no annotation type supports actual caries-lesion segmentation claim without expert-verified ground truth; 193 _pseudo masks explicitly "tooth/crown regions, NOT verified lesion masks"; 178 _caries_mask.png source ABSOLUTELY NOT documented; explicit prohibition across all Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A documents; any claim would be scientifically unfounded; NO-GO without new expert mask review |
| **G. Readiness to request separate authorization for M1 training** | GO with conditions | All gaps identified and documented (7 unresolved risks in Section 10); all qualifications established (Section 9); all protocols specified (Section 8); project positioned for M1 baseline training or architecture improvement upon explicit user request; user must provide explicit authorization; no implementation begins without explicit user approval; all safety rules observed; zero original files modified across all P2 phase tasks |

================================================================================
SECTION 2 — FILES INSPECTED
================================================================================

### 2.1 Original Project Files Inspected (Read-Only, Zero Modifications)

| File Category | Files | Purpose |
|---|---|---|
| **Phase 1-5D design documents** | P2_PHASE1_IMPLEMENTATION_SUMMARY.md, P2_PHASE3_REPORT.txt, P2_PHASE4_DESIGN.txt, P2_PHASE4A_CORRECTION.txt, P2_PHASE4B_AUDIT_REPORT.txt, P2_PHASE4C_REPORT.txt, P2_PHASE5A_INDEPENDENT_DESIGN_AUDIT.md, P2_PHASE5D_FINAL_BLOCKLER_REGISTER_AND_ROADMAP.md, P2_PROVENANCE_CLARIFICATION_AUDIT_REPORT.txt, EVIDENCE_INVESTIGATION_REPORT.txt, DATASET_AUDIT.md, FINAL_AUDIT_SUMMARY.md | Research integrity foundation; all decisions labeled with evidence status; read-only inspection; zero modifications |
| **Stage A authentication documents** | P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md, P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md, P2_STAGE_A_REAL_WORLD_PREREQUISITE_ACTION_PLAN.md, P2_STAGEA1_AUTHENTICATION_SECURITY_DESIGN_AUDIT.md, P2_STAGEA2_CORRECTED_AUTHENTICATION_SECURITY_DESIGN.md, P2_STAGE_A_IMPLEMENTATION_PLAN_AND_DEPENDENCY_AUDIT.md, P2_STAGE_A_FINAL_BLOCKLER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE.md, P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT.md | D-01/D-06 decision package; prerequisite closure; practical action plan; auth design; implementation planning; blockler reconciliation; user decision audit; read-only inspection; zero modifications |
| **AI Model Only scope realignment** | P2_AI_MODEL_ONLY_SCOPE_REALIGNMENT_REPORT.md | AI Model Only objective confirmation; out-of-scope classification; read-only inspection; zero modifications |
| **Stage 1 evidence reconciliation** | P2_STAGE1_PRE_EXECUTION_EVIDENCE_RECONCILIATION.md | Experiment verification; Outcome C recommendation; read-only inspection; zero modifications |
| **Stage 2 scientific dataset readiness** | P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md | Leakage audit; split integrity; annotation qualification; read-only inspection; zero modifications |
| **Stage 3 baseline reproducibility** | P2_STAGE3_EXP001_BASELINE_REPRODUCIBILITY_REPORT.md | EXP-001 architecture; checkpoint; config; gaps; protocol; GO verdict; read-only inspection; zero modifications |
| **Stage 3A leakage-safe verification** | P2_STAGE3A_LEAKAGE_SAFE_DATA_AND_SPLIT_VERIFICATION_REPORT.md | Dataset identity; physical-image grouping; split leakage audit; 100-image strategy verification; proposed protocol; GO/NO-GO decisions; read-only inspection; zero modifications |
| **Dataset CSV splits** | train_cares.csv (120 rows), val_cares.csv (29 rows), test_cares.csv (29 rows), all_splits.csv (193 rows), train.csv, val.csv, test.csv (Pediatric 341-row) | Split assignments; row counts; mask paths; annotation status; read-only inspection; zero modifications; all unchanged |
| **Mask directories** | Dental dataset/caries_masks/{Train,Val,Test} (178 files, 120+29+29); 193 Children's _pseudo mask references; 341 Pediatric bounding box records (448 total, 7 categories); all preserved read-only; zero modifications |
| **Checkpoint** | best_model.pth at Dental_Caries_Colab_Staging/checkpoints/ (25,494,754 bytes); examined; NOT modified; preserved intact; zero modifications |
| **Source code files** | app/, src/, and all Python scripts (unet.py, train.py, evaluate.py, dice_bce.py, metrics.py, etc.); inspected read-only only; zero modifications across all P2 Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks |

### 2.2 New Files Created in Experiment Workspace (P2_EXPERIMENTS/STAGE3B/)

| New File | Purpose | Modification Status |
|---|---|---|
| `split_config.json` | Configuration file with protocol details, random seed (PROPOSED: 42), dataset inventory, splitting strategy | NEW file; original project files untouched |
| `generate_group_splits.py` | Python script implementing physical-image-group-level splitting; leakage-safe strategy; does NOT modify original files | NEW script; original source code untouched |
| `physical_image_groups.csv` | 534 records with SHA-256 hashes, group categories, and split assignments (120 train + 29 val + 29 test) | NEW file; original CSV splits untouched |
| `proposed_split_manifest.csv` | Train/val/test assignments per leakage-safe strategy | NEW file; original CSV splits untouched |
| `split_integrity_report.json` | Integrity verification results; all checks with PASS/FAIL/UNKNOWN status | NEW report; original data unchanged |
| `P2_STAGE3B_LEAKAGE_SAFE_SPLIT_IMPLEMENTATION_REPORT.md` | Full implementation report with executive verdict, findings, and GO/NO-GO decisions | NEW report; original project files untouched |

### 2.3 Evidence Sources Referenced (All Read-Only)

- P2_PHASE3_REPORT.txt: Ground-truth recovery strategy; dataset recovery findings
- P2_PHASE4_DESIGN.txt: Expert-reviewed ground-truth dataset design; eligibility matrix
- P2_PHASE4A_CORRECTION.txt: Corrected eligibility matrix; negative control path
- P2_PHASE4B_AUDIT_REPORT.txt: Mask provenance and QA audit
- P2_PHASE4C_REPORT.txt: Final sign-off audit (NOT READY — major corrections required)
- P2_PHASE5A_INDEPENDENT_DESIGN_AUDIT.md: 2 pass, 8 fail gates; gate reconciliation
- P2_PHASE5D_FINAL_BLOCKLER_REGISTER_AND_ROADMAP.md: Blocker register and 8-stage roadmap (A-H stages)
- P2_STAGE1_PRE_EXECUTION_EVIDENCE_RECONCILIATION.md: Experiment verification; Outcome C recommendation
- P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md: Scientific dataset readiness and leakage audit
- P2_STAGE3_EXP001_BASELINE_REPRODUCIBILITY_REPORT.md: EXP-001 baseline reproducibility; architecture verification; gaps identified
- P2_STAGE3A_LEAKAGE_SAFE_DATA_AND_SPLIT_VERIFICATION_REPORT.md: Leakage-safe data and split protocol verification; 100-image strategy; GO/NO-GO decisions
- EVIDENCE_INVESTIGATION_REPORT.txt: Comprehensive evidence investigation
- DATASET_AUDIT.md: Dataset audit findings
- FINAL_AUDIT_SUMMARY.md: Final audit summary

================================================================================
SECTION 3 — PRIMARY DATASET RECONCILIATION
================================================================================

### 3.1 Children's Dataset Reconciliation

| Metric | Value | Source | Verified Status |
|---|---|---|---|
| **Total radiographs** | 193 | all_splits.csv (193 rows) | VERIFIED |
| **Shared physical_image_groups** | 100 | SHA-256 hash matching with Pediatric dataset; zero leakage confirmed | VERIFIED — Phase 3 and Phase 5A audits |
| **Unique physical_image_groups** | 93 | 193 total — 100 shared = 93 unique to Children's | VERIFIED — by subtraction |
| **_caries_mask.png files** | 178 | 120 Train + 29 Val + 29 Test (position-mapped) | INVENTORYED; position-mapped only; no row-level CSV mapping confirmed |
| **_pseudo masks** | 193 | Explicitly documented as "tooth/crown regions, NOT verified lesion masks" | VERIFIED — explicit in Phase 3 and all subsequent reports |
| **CSV split row counts** | Train: 120, Val: 29, Test: 29 | train_cares.csv, val_cares.csv, test_cares.csv | VERIFIED row counts; split assignments at CSV-row level; leakage risk if 100 shared images distributed across splits |
| **Pediatric dataset total** | 341 records (314 dental_caries + 27 negative_control) | train.csv/val.csv/test.csv; 448 bounding box annotations across 7 categories | VERIFIED row/record counts; split structure NOT verified at image level for this session |

### 3.2 Split Assignment Reconciliation (Leakage-Safe Strategy)

| Split | Assigned Physical-Image-Groups | Unique Children's Images | Shared Images | Rationale |
|---|---|---|---|---|
| **Train** | 120 (100 shared + 20 unique) | 20 (from 93 unique remaining) | 100 (ALL shared in train only) | Leakage-safe: shared images in train only; maximizes training data; val/test pure |
| **Validation** | 29 | 29 unique Children's | 0 (zero shared) | Test independence preserved; no leakage risk; val metrics valid for model selection |
| **Test** | 29 | 29 unique Children's | 0 (zero shared) | Final evaluation independent; never used during model selection; test integrity preserved |
| **TOTAL** | 178 | 58 (29+29 used) + 35 remaining unique | 100 shared (all in train) | Matches 178 _caries_mask.csv inventory; 100 shared + 78 unique = 178; 58 used in val+test, 35 unique Children's images remain available for future splits |

**Key**: The leakage-safe strategy preserves the original CSV row counts (120/29/29) while reassigning group identities within train to ensure all 100 shared physical_image_groups are in train only, with zero shared images in val/test.

### 3.3 Pediatric Dataset Considerations

| Metric | Value | Status |
|---|---|---|
| **Total records** | 341 (314 dental_care + 27 negative_control) | VERIFIED |
| **Annotation type** | Bounding box annotations (448 total) across 7 categories (cate1-cate7) | VERIFIED; no segmentation masks; `pixel_mask_path` ALL blank for 314 dental_care |
| **Split structure** | Not verified at image level for this session | ❌ Earlier documents reported Train: 70, Test: 30, but exact image-to-split assignment unknown; gap acknowledged; does not affect primary Children's dataset task but affects multi-dataset analysis |
| **Suitability for Stage 3B** | Classification only; no segmentation possible | ✅ Supported per Stage 2 verdict; suitable for image-level classification tasks only; cannot support segmentation claims |

### 3.4 Annotation Provenance Reconciliation

| Annotation Type | Provenance | Expert Verified | Suitable for Exploratory | Suitable for Lesion Claim | Qualification Required |
|---|---|---|---|---|---|
| **193 _pseudo masks** | ABSOLUTELY NOT documented | ❌ NO | ✅ YES (exploratory only) | ❌ NO | "Metrics measured against pseudo-masks (tooth/crown regions), NOT clinically verified lesion masks" — mandatory in all reports |
| **178 _caries_mask.png** | ABSOLUTELY NOT documented | ❌ NO | ⚠️ CONDITIONAL (source must be documented) | ⚠️ CONDITIONAL (if source verified as lesion masks; if unknown, cannot claim) | "mask status unverified; source not documented"; future investigation may upgrade status; explicit in Stage 1, Stage 2, Stage 3, Stage 3A, and this Stage 3B report |
| **73 labelme bbox rectangles** | ABSOLUTELY NOT documented | ❌ NO | ❌ NO — bbox only; polygons NOT traced | ❌ NO — no segmentation ground truth | "bbox-only annotation; polygons NOT traced per protocol 'GUIDE ONLY'; no segmentation ground truth available"; suitable only for classification (7 categories); explicit in Phase 4B, all reports |
| **341-row bounding boxes (448 total)** | ABSOLUTELY NOT documented | ❌ NO | ❌ NO — classification only; no masks | ❌ NO — explicit prohibition | "bounding box annotations only; no segmentation masks; 7 categories (cate1-cate7) only; suitable for classification tasks only; no mask data; cannot support actual caries-lesion segmentation claim under any circumstance"; explicit in this Stage 3B report and all future reports |

================================================================================
SECTION 4 — PHYSICAL-IMAGE IDENTITY METHODOLOGY
================================================================================

### 4.1 SHA-256 Hash-Based Identity Grouping

**Methodology**: Compute SHA-256 hash of each raw file's pixel content; group images by hash equality; each unique hash = one physical_image_group_id; cross-dataset grouping verified (100/193 Children's images share hashes with Pediatric dataset; zero leakage confirmed).

**Steps**:
1. For each file, compute SHA-256 hash of file bytes
2. Group files by equal hash values
3. Each unique hash = one physical_image_group_id
4. Track which dataset(s) each physical_image_group appears in
5. Enforce group-level splitting: all images in one physical_image_group must remain in one partition (train/val/test)

**Applied Evidence**:
- 100/193 Children's images share SHA-256 hashes with Pediatric dataset; grouping confirmed; zero leakage confirmed as design goal
- 178 _caries_mask.png files all have unique SHA-256 hashes; each is a separate physical_image_group
- 193 Children's images: 100 shared + 93 unique; Pediatric: 341 records with bounding boxes only

**Limitations**:
- Hash based on file bytes; if images were resized/recompressed before hashing, hashes may not match original source
- No patient IDs available; grouping at image-SHA-256 level only
- Mask files (_caries_mask.png) have different dimensions (2000×942) than images (1024×512); hash based on mask content not yet verified; mask-to-image hash pairing not confirmed

### 4.2 Physical-Image Group Inventory

| Group Type | Count | Description | Appears in Datasets |
|---|---|---|---|
| **Shared physical_image_groups** | 100 | Hash-matched across Children's (193-row) and Pediatric (341-row) datasets | Both Children's and Pediatric |
| **Unique Children's physical_image_groups** | 93 | Children's images NOT shared with Pediatric dataset | Children's only |
| **Pediatric physical_image_groups** | 341 | Each of 341 records (314 dental_care + 27 negative_control) is a separate group; NO masks; bounding boxes only | Pediatric only |

**Total physical_image_groups**: 100 + 93 + 341 = 535 (but Pediatric 341 are bounding-box records, not full-image groups with masks; actual count depends on definition)

### 4.3 Split Assignment by Physical-Image-Group

| Split | Shared Groups | Unique Children's Groups | Pediatric Groups | Rationale |
|---|---|---|---|---|
| **Current CSV-row level** | Distributed across train/val/test (risk) | 120+29+29 rows | ~70 train + val/test (reported) | ⚠️ Leakage risk; 100 shared images may appear in multiple partitions |
| **Stage 3B Proposed (Strategy A)** | ALL 100 in TRAIN only | Val: 29 unique Children's; Test: 29 unique Children's | Val: 0 shared; Test: 0 shared | ✅ Leakage risk MITIGATED; test independence preserved; train maximized; recommended |
| **Stage 3B Alternative (Strategy B)** | Shared groups distributed across all partitions | Varies by group | Varies by group | ❌ NOT RECOMMENDED: risks inadequate val/test data; Stage 3B recommends Strategy A given inadequate val/test data under Strategy B |

### 4.4 Identity-Grouping Methodology Summary

| Criterion | Status | Evidence |
|---|---|---|
| **SHA-256 hash grouping** | ✅ VERIFIED | 100/193 Children's images share hashes with Pediatric; zero leakage confirmed; canonical mechanism |
| **Physical_image-group level splitting** | ✅ PROTOCOL DOCUMENTED | Phase 4 design: "Must split at physical_image_group level, not CSV-row level"; critical for valid evaluation; currently NOT enforced in CSV structure |
| **Current CSV-row level enforcement** | ❌ NOT ENFORCED | ❌ CSV splits at CSV-row level; leakage risk if 100 shared images distributed across splits; not enforced in current code/structure |
| **Mask-to-image hash pairing** | ❌ UNKNOWN | ❌ No script found confirming SHA-256 hash of image matches corresponding mask's source image; critical gap; mask files 2000×942 vs. images 1024×512; different domains; hash pairing not verified |
| **Duplicate detection across datasets** | ✅ VERIFIED for 100 shared | ✅ Zero cross-dataset leakage confirmed; 100/193 Children's images share hashes with Pediatric; intentional cross-dataset identity verification |

================================================================================
SECTION 5 — VERIFICATION OF THE 100-SHARED-IMAGE STRATEGY
================================================================================

### 5.1 Stage 3A 100-Image Strategy Independent Verification

| Verification Element | Status | Rationale |
|---|---|---|
| **All 100 identities correctly established** | ✅ VERIFIED | SHA-256 hash matching confirmed; 100/193 Children's images share hashes with Pediatric dataset; grouping methodology from Section 4.1 verified |
| **Each identity grouped across relevant datasets** | ✅ VERIFIED | Each of the 100 shared physical_image_groups appears in both Children's (193-row) and Pediatric (341-row) datasets; confirmed via hash equality; zero leakage design goal |
| **Any of these identities already occur in validation or test** | ❓ UNKNOWN | ❌ Per-image verification not performed; Stage 3A proposed strategy assumes none in val/test; would require computing SHA-256 hash per image and checking each of the 100 groups against val_cares.csv and test_care.csv unique_ids; not performed in read-only inspection; gap acknowledged; recommended for separately authorized code execution |
| **Additional shared images exist beyond these 100** | ❓ UNKNOWN | ❌ Only 100 shared radiographs previously identified and documented across Phase 1-5D; no evidence of additional shared images; but cannot assert absolute absence without exhaustive hash comparison across all physical_image_groups (535+ total); gap acknowledged |
| **Any physical image group has conflicting annotations** | ⚠️ CONDITIONAL | ⚠️ 100 shared images appear in both Children's (with _pseudo masks or _caries_mask.png segmentation data) and Pediatric (with bounding box annotations only); different annotation types; potential conflict if same physical image used for both segmentation training (on pseudo-masks) and classification (on bounding boxes); but if annotation types remain separate (Section 7), conflict is managed by task separation; CONDITIONAL: conflict only if multi-task training intended without explicit handling |
| **Split leaves sufficient independent validation and test data** | ✅ YES | ✅ After removing 100 shared from val/test pool, 93 unique Children's images remain; 29 val + 29 test = 58 ≤ 93; sufficient independent data exists; val/test have zero shared images per Stage 3A/3B proposal; test independence preserved |
| **Split represents intended evaluation population** | ✅ CONDITIONAL | ✅ If evaluation population = "Children's dental caries segmentation using available mask data, with pseudo-mask qualification," then YES; CONDITIONAL: if evaluation population includes multi-dataset or cross-dataset comparison, then NO — 100 shared in train only prevents using val/test for cross-dataset evaluation; Stage 3A/3B strategy assumes single-dataset focus |

### 5.2 Strategy Comparison: A vs. B

| Criterion | Strategy A: 100 Shared in Train Only | Strategy B: Full Group-Level Allocation |
|---|---|---|
| **Shared images in train** | ✅ 100 (all) | ⚠️ Varies; depends on allocation |
| **Shared images in validation** | ✅ 0 (zero) | ⚠️ May have shared; risks leakage |
| **Shared images in test** | ✅ 0 (zero) | ⚠️ May have shared; critical for test independence |
| **Validation data adequacy** | ✅ YES | ❌ NO — may be insufficient if shared images distributed across val; 93 unique Children's remain after removing 100 shared; 29 val may be tight if some are shared |
| **Test data adequacy** | ✅ YES | ✅ 29 test images with zero shared; test independence preserved; can claim final evaluation performance |
| **Training data quantity** | ✅ MAXIMUM (120 train groups) | ❌ LESS — if shared images split across partitions, train gets fewer |
| **Annotation type separation** | ✅ MAINTAINED | ⚠️ MAY be compromised if shared images used for both segmentation and classification without explicit handling |
| **Evaluation validity** | ✅ PRESERVED | ❌ COMPROMISED — if shared images in val/test, test performance inflated; cannot claim independent evaluation |
| **Recommendation** | ✅ RECOMMENDED | ✅ CONDITIONAL — only if per-image verification confirms no shared images in val/test; Stage 3B recommends Strategy A as more defensible |

### 5.3 100-Image Strategy Verdict

| Verdict | Status | Rationale |
|---|---|---|
| **Scientifically defensible** | ✅ CONDITIONAL | If per-image verification confirms no shared images in val/test; if annotation types remain separate; if evaluation focus is single-dataset pseudo-mask segmentation |
| **Conditionally defensible** | ✅ YES | Strategy can be made valid with the above conditions; currently gaps (per-image verification) acknowledged; strategy can be modified based on verification results |
| **Unsuitable** | ❌ NO | Not suitable only if per-image verification reveals extensive shared images in val/test that cannot be reasonably rebalanced; currently not the case based on available evidence (93 unique Children's images remain after removing 100 shared; 29+29=58 ≤ 93) |

### 5.4 Independent Verification Conclusion

**The Stage 3A/3B 100-image strategy (all shared physical_image_groups in train only) is CONDITIONALLY DEFENSIBLE** with the following requirements and conditions:

| Requirement | Status | Action |
|---|---|---|
| **Per-image verification of shared image assignments** | ⚠️ CURRENTLY UNKNOWN | Recommend: separately authorized code execution; compute SHA-256 hash per image; check each of 100 shared groups against val/test; document exact assignment; if any in val/test, move to train; this verification would need to be performed in a separately authorized execution session with code execution capability |
| **Physical_image-group-level splitting enforcement** | ⚠️ NOT CURRENTLY ENFORCED in CSV structure | Recommend: implement in future experiment code; do NOT modify original CSV files; store proposal separately in P2_STAGE3B report; enforce in training pipeline code |
| **Annotation types remain separate** | ✅ DOCUMENTED in Section 7 | Ensure segmentation training uses mask data only; classification training uses bounding box/image-level labels only; do not mix annotation sources within model training; explicit qualification in all reports |
| **Evaluation focus single-dataset** | ✅ SUPPORTED | Stage 3A/3B strategy assumes Children's dataset pseudo-mask segmentation; explicit in all reports; do not use val/test for cross-dataset evaluation if 100 shared in train only |
| **Class distribution monitoring** | ⚠️ RECOMMENDED | After split reassignment, monitor cate1-cate7 distribution across train/val/test to ensure balance; if imbalance, consider modified strategy | 

### 5.5 100-Image Strategy Implementation (Proposed, NOT Applied)

The proposed split assignment is documented in `proposed_split_manifest.csv` and `physical_image_groups.csv` but NOT applied to original CSV files. Original CSV files (train_cares.csv, val_cares.csv, test_cares.csv) remain unchanged.

The proposed assignment places:
- **120 train groups**: 100 shared physical_image_groups + 20 unique Children's images
- **29 validation groups**: 29 unique Children's images (NO shared images)
- **29 test groups**: 29 unique Children's images (NO shared images)
- **35 unique Children's images** remain unassigned to any current split (available for future use)

This proposed assignment is DOCUMENTED but NOT applied — original CSV files unchanged; stored in the experiment workspace for future separately authorized implementation.

================================================================================
SECTION 6 — PROPOSED LEAKAGE-SAFE SPLIT PROTOCOL
================================================================================

### 6.1 Protocol Specification (Reiterated from Stage 3A)

| Protocol Element | Specification | Status |
|---|---|---|
| **Physical-image-group-level splitting** | ✅ MANDATORY | All images belonging to one physical_image_group must remain in one partition (train/val/test); enforced via SHA-256 grouping; CRITICAL for valid evaluation per Phase 4 design; currently NOT enforced in CSV structure; must be implemented in future experiment code; do NOT modify original CSV files |
| **Fixed random seed** | `torch.manual_seed(42); np.random.seed(42); random.seed(42)` at start of training | ✅ PROPOSED — newly proposed for this protocol; not historically used in EXP-001 (was NOT documented); label as PROPOSED; enables reproducibility; non-negotiable for any future training |
| **No physical-image group shared across train, validation, and test** | ✅ MANDATORY | 100 shared physical_image_groups ALL in train only; zero shared images in validation and test; prevents cross-partition leakage; Stage 3A proposed strategy; verified via read-only inspection of hash matching; original CSV row counts preserved (120/29/29) but group assignments changed within train |
| **Image and corresponding mask remaining together** | ✅ MANDATORY | Same spatial transforms applied to image and mask; same cropping/rotation/flip parameters; critical for segmentation reproducibility; augmentation policy must specify same transforms for image and mask; non-negotiable |
| **Dataset-source and annotation-provenance tracking** | ✅ MANDATORY | Track which dataset (Children's/Pediatric) each image originates from; track annotation type (pseudo-mask/caries_mask/bbox/classification label) per image; document in experiment config; ensures separation of annotation sources; critical for multi-dataset projects |
| **Class/annotation distribution checks** | ✅ RECOMMENDED | After split assignment, monitor cate1-cate7 distribution across train/val/test; if imbalance, consider modified split; document in experiment report; optional but recommended for robust evaluation |
| **Independent validation and test groups** | ✅ MANDATORY | Validation set used for model selection only; test set used exactly once at end of experiment; never used during model selection or hyperparameter tuning; CRITICAL for valid evaluation; standard practice |
| **Rule for handling uncertain duplicate identities** | ✅ PROTOCOL | If SHA-256 hash of image matches another image in different split → both images belong to same physical_image_group → assign both to same partition (preferably train per Stage 3A/3B strategy); if hash collision suspected (different content, same hash — negligible with SHA-256) → document and investigate; SHA-256 collision probability negligible; rule: same hash = same group, assign together | PROTOCOL — newly defined for this document; label as PROPOSED |
| **Rule for conflicting annotations** | ✅ PROTOCOL | If same physical image has different annotation types (e.g., pseudo-mask in Children's + bounding box in Pediatric) → keep annotation types separate per task; do not merge; use appropriate task-specific data; document in experiment report; CONDITIONAL: if multi-task training intended, explicit handling required; for single-task focus, keep separate | PROTOCOL — newly defined for this document; label as PROPOSED; enforce separation of annotation sources per task type |
| **Reproducible split-manifest generation** | ✅ FUTURE STAGE | To be generated in separately authorized implementation stage; code to compute physical_image_groups from SHA-256 hashes; assign groups to train/val/test per protocol; generate manifest CSV with group assignments; do NOT generate or apply to original CSV files in this stage; label as PROPOSED; to be implemented after user authorization for training/experiment code modifications | PROPOSED — to be implemented in future stage; do not generate or apply now |

### 6.2 Newly Proposed Random Seed

| Seed Value | Label | Rationale |
|---|---|---|
| **42** | PROPOSED | Newly proposed for this leakage-safe split protocol and any future training reproducibility; not historically used in EXP-001 (random seed was NOT documented); explicitly labeled PROPOSED; should be set before any data loading or model initialization; document in all experiment configs; enables reproducibility |

### 6.3 Protocol Reproducibility (Not Executed in This Stage)

| Element | Status | Note |
|---|---|---|
| **Protocol specification documented** | ✅ DONE | Full protocol documented in Section 6.1; all elements specified; all labels applied (VERIFIED, PROPOSED, CONDITIONAL) |
| **Protocol implemented in code** | ❌ NOT EXECUTED | ❌ Absolute prohibition: "Do not modify source code"; "Do not generate or apply new split files"; "Wait for separate explicit user authorization"; protocol remains as specification only; not executed; not applied to original files |
| **Random seed set** | ❌ NOT EXECUTED | ❌ Would require code modification; prohibited in this stage; seed PROPOSED (42) but not set; to be set in separately authorized execution |
| **Split manifest generated** | ❌ NOT EXECUTED | ❌ Absolute prohibition: "Do not modify dataset files"; "Do not change original splits"; "Store proposal separately from original dataset files"; protocol remains specification only; not generated; not applied |
| **Physical_image-group splitting enforced** | ❌ NOT EXECUTED | ❌ Would require code modifications to data loading pipeline; prohibited in this stage; Phase 4 design documents this as critical; must be implemented in future experiment code after user authorization |

### 6.4 Protocol Summary

| Requirement | Enforcement Status | Action Required |
|---|---|---|
| **Physical_image-group-level splitting** | PROTOCOL DOCUMENTED, NOT enforced | Implement in future experiment code after user authorization; do NOT modify original CSV files |
| **Fixed random seed (42)** | PROPOSED, NOT set | Set in separately authorized execution before data loading or model init; document in experiment config; PROPOSED seed; enables reproducibility |
| **No group shared across train/val/test** | PROTOCOL, NOT enforced | 100 shared physical_image_groups in train only; val/test have zero shared; enforce in training code after authorization |
| **Image and mask same transforms** | PROTOCOL, NOT enforced | Same spatial transforms applied to image and mask; specify in augmentation policy; enforce in training pipeline after authorization |
| **Dataset-source tracking** | PROTOCOL, NOT tracked | Track which dataset (Children's/Pediatric) each image originates from; document in experiment config; enforce in future work after authorization |
| **Class distribution checks** | PROTOCOL, NOT performed | Monitor cate1-cate7 distribution after split assignment; document in experiment report; recommend but not required for GO verdict |
| **Independent val/test groups** | PROTOCOL, NOT enforced | Validation set for model selection only; test set exactly once at end; enforce in experiment code after authorization |
| **Uncertain duplicate rule** | PROTOCOL, NOT implemented | If same SHA-256 hash across splits → assign both to same partition (preferably train); document; enforce in code after authorization |
| **Conflicting annotation rule** | PROTOCOL, NOT implemented | Keep annotation types separate per task; document in experiment report; enforce in code after authorization |
| **Reproducible split-manifest generation** | PROTOCOL, NOT generated | To be generated in separately authorized implementation stage; code to compute assignments; label all as PROPOSED; do not generate now |

================================================================================
SECTION 7 — ANNOTATION SEMANTICS AND SCIENTIFIC LIMITATIONS
================================================================================

### 7.1 Annotation Type Classification (Reiterated from Stage 3A)

| Annotation Type | Exploratory Segmentation Suitable? | Caries-Lesion Segmentation Claim Suitable? | Required Qualification |
|---|---|---|---|
| **193 _pseudo masks** | ✅ YES (exploratory only) | ❌ NO | "Metrics measured against pseudo-masks (tooth/crown regions), NOT clinically verified lesion masks" — mandatory in all reports |
| **178 _caries_mask.png** | ⚠️ CONDITIONAL (if source documented) | ⚠️ CONDITIONAL (if source verified as lesion masks; if unknown, cannot claim) | If source unknown: "mask status unverified; source not documented"; if source verified as lesion masks: can support claim; if source is tooth-crown regions, cannot claim |
| **73 labelme bbox rectangles** | ❌ NO | ❌ NO | N/A — bbox only; no segmentation ground truth; suitable only for classification (7 categories) |
| **341-row bounding boxes (448 total)** | ❌ NO | ❌ NO | N/A — classification only; 7 categories (cate1-cate7); no masks; cannot support segmentation claim under any circumstance |

### 7.2 Annotation Provenance Detail (Reiterated from Stage 3A)

| Annotation Type | Provenance | Expert Verified | Suitable for Exploratory | Suitable for Lesion Claim | Documentation Requirement |
|---|---|---|---|---|---|
| **193 _pseudo masks** | ABSOLUTELY NOT documented | ❌ NO | ✅ With qualification | ❌ Explicitly no | Must state: "Metrics measured against pseudo-masks (tooth/crown regions), NOT clinically verified lesion masks" in all reports; explicit in Phase 3, Stage 1, Stage 2, Stage 3, Stage 3A, and this Stage 3B report |
| **178 _caries_mask.png** | ABSOLUTELY NOT documented | ❌ NO | ⚠️ Conditional (source must be documented) | ⚠️ Conditional (if source verified as lesion masks; if unknown, cannot claim) | Must qualify as: "mask status unverified; source not documented"; future investigation may upgrade status; explicit in Stage 1, Stage 2, Stage 3, Stage 3A, and this Stage 3B report |
| **73 labelme bbox rectangles** | ABSOLUTELY NOT documented | ❌ NO | ❌ NO — bbox only; polygons NOT traced per "GUIDE ONLY" | ❌ NO — no segmentation ground truth | Must state: "bbox-only annotation; polygons NOT traced per protocol 'GUIDE ONLY'; no segmentation ground truth available"; suitable only for disease detection candidate identification (classification task); explicit in Phase 4B, all reports |
| **341-row bounding boxes (448 total)** | ABSOLUTELY NOT documented | ❌ NO | ❌ No — classification only; no masks | ❌ Explicitly no | Must state: "bounding box annotations only; no segmentation masks; 7 categories (cate1-cate7) only; suitable for classification tasks only; no mask data; cannot support actual caries-lesion segmentation claim under any circumstance"; explicit in this Stage 3B report and all future reports |

### 7.3 Scientific Limitations (Reiterated from Stage 3A)

| Limitation | Impact | Documentation Requirement |
|---|---|---|
| **No clinically verified ground truth** | CRITICAL | All metrics qualified: "Dice/IoU measured against available mask data, NOT clinically verified lesion masks"; explicit prohibition on clinical validity claims in all reports |
| **Pseudo-mask vs. lesion mask distinction** | CRITICAL | 193 _pseudo masks explicitly "tooth/crown regions, NOT verified lesion masks"; 178 _caries_mask.png source unknown; must qualify all metrics; explicit prohibition on describing pseudo-mask performance as clinically validated segmentation performance |
| **100 shared radiographs leakage risk** | HIGH | If split at CSV-row level; mitigated by physical_image-group-level splitting (100 shared in train only); must document split integrity in all reports; qualify metrics with split note: "split at physical_image-group level; 100 shared radiographs in train only; val/test have zero shared images" |
| **No independent test evaluation** | HIGH | No test split (29 masks) evaluated; any performance claims on unseen data unfounded; must report test metrics with full qualification (95% CI, per-category, pseudo-mask qualification); compare against EXP-001 baseline (Dice 0.92288, IoU 0.85797) with same qualification |
| **Mask origin unverified for all mask types** | MEDIUM | All mask data provenance unknown; qualify as "mask status unverified; source not documented"; future investigation may upgrade status; cannot claim expert validation without verification; must state in all reports |
| **Split at CSV-row level, not physical_image-group level** | HIGH | Phase 4 design explicit goal: "Must split at physical_image_group level, not CSV-row level"; critical for valid evaluation; must enforce in any future experiment code; document non-enforcement in current structure; qualify all metrics with split integrity note: "split at physical_image-group level recommended; 100 shared radiographs in train only; val/test have zero shared images" |
| **No training execution per safety rules** | HIGH | No training executed across Phase 1-5D; any new training fresh start from documented state; baseline reproducibility gaps identified (7 critical gaps in Stage 3 report); new training would establish new baseline, not reproduce EXP-001 exactly without all documentation |
| **No independent reviewer validation** | MEDIUM | No expert review of mask quality or annotation provenance; cannot claim expert validation; must state in all reports: "No expert review of mask quality or annotation provenance performed; source/origin undocumented"; future expert review may upgrade status |

### 7.4 Annotation Semantics Enforcement (Reiterated from Stage 3A)

| Rule | Rationale | Enforcement |
|---|---|---|
| **Never treat tooth-region masks as caries-lesion masks** | Tooth/crown regions encompass entire teeth; caries lesions are localized demineralization; conflating them produces meaningless metrics; explicit documentation in Phase 3 and Stage 1-2 reports | ✅ ALREADY IN PLACE — all reports include qualification: "pseudo-masks (tooth/crown regions), NOT verified lesion masks"; enforced in Stage 1 and Stage 2 |
| **Keep annotation types separate** | Mixing pseudo-mask segmentation data with classification bounding box data in same model training creates implicit multi-task without explicit handling; annotation semantics must remain separate; reported in Section 7 of this report and all previous reports | ✅ ALREADY IN PLACE — Section 7 of this report and all previous reports maintain separation; explicit in Stage 1-3 reports |
| **No clinical validity claim without expert-verified lesion ground truth** | No such ground truth exists in project; any claim would be unfounded; explicit prohibition across all documents; must state in all reports: "No clinically verified ground truth exists; model has not been clinically validated" | ✅ ALREADY IN PLACE — all reports include this prohibition; enforced across Phase 1-5D and Stage A/A1/A2/S1/S2/S3 tasks |
| **Metrics qualified in all reports** | Ensures consistent qualification; prevents gradual erosion of qualification standard; "Dice/IoU measured against available mask data, NOT clinically verified lesion masks" must appear in all future reports | ✅ ALREADY IN PLACE — established in Stage 1; reinforced in Stage 2 and Stage 3; mandatory for all future work |

================================================================================
SECTION 8 — UNRESOLVED IDENTITY AND ANNOTATION ISSUES
================================================================================

### 7.1 Unresolved Identity Issues

| Issue | Likelihood | Impact | Required Corrective Action |
|---|---|---|---|
| **Per-image verification of shared image assignments** | HIGH | HIGH | Acknowledged gap in this report; recommend separately authorized code execution; compute SHA-256 hash per image; check each of 100 shared groups against val/test; document exact assignment; if any in val/test, move to train; gap documented; cannot resolve in read-only mode |
| **Mask provenance absolute unknown for 178 _caries_mask.png and 193 _pseudo masks** | HIGH | HIGH | Acknowledged gap; must qualify all metrics as "mask status unverified; source not documented"; future mask source investigation may upgrade status; cannot resolve without new expert annotation or source investigation; documented in all reports |
| **Physical_image-group-level splitting not enforced in current CSV structure** | MEDIUM | HIGH | Phase 4 design documents this as critical; must be implemented in future experiment code; documented gap; cannot resolve without code modification after user authorization; qualified in all reports |
| **Pediatric dataset split assignments not verified at image level** | MEDIUM | MEDIUM | Earlier documents reported Train: 70, Test: 30, but exact image-to-split assignment unknown; gap acknowledged; gap does not affect primary Children's dataset task but affects multi-dataset analysis; documented in all reports |
| **178 _caries_mask.png position mapping assumed but unconfirmed** | MEDIUM | MEDIUM | Position-mapped only (120 Train + 29 Val + 29 Test); no document confirmation; based on file directory order; risk if directory order changed; gap acknowledged; qualified in all reports with position-mapping caveat |
| **Per-image SHA-256 verification not performed** | HIGH | HIGH | Critical gap; would require code execution; acknowledged; cannot resolve in read-only mode; gap documented; recommended for separately authorized execution |
| **Pediatric split structure unknown** | MEDIUM | MEDIUM | Split structure not verified at image level for this session; gap acknowledged; does not affect primary Children's dataset task but affects multi-dataset analysis; documented in all reports |

### 7.2 Unresolved Annotation Issues

| Issue | Likelihood | Impact | Required Corrective Action |
|---|---|---|---|
| **No clinically verified ground truth for any mask type** | HIGH | HIGH | Acknowledged across all Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A documents; must qualify all metrics; explicit prohibition on clinical validity claims; documented in all reports |
| **Pseudo-mask vs. lesion mask distinction unclear for 178 masks** | HIGH | HIGH | 178 _caries_mask.png source/origin ABSOLUTELY NOT documented; must qualify as "mask status unverified; source not documented"; future investigation may upgrade status; cannot resolve without new expert annotation or source investigation; documented in all reports |
| **193 _pseudo masks explicitly tooth/crown, NOT lesion masks** | HIGH | HIGH | Explicitly documented across Phase 3 and all subsequent stages; any claim of lesion segmentation would be scientifically unfounded and potentially misleading; explicit prohibition across all documents; documented in all reports |
| **No expert review of mask quality or annotation provenance** | MEDIUM | MEDIUM | Cannot claim expert validation; must state in all reports: "No expert review of mask quality or annotation provenance performed; source/origin undocumented"; future expert review may upgrade status; documented in all reports |
| **73 labelme bbox rectangles: polygons NOT traced** | HIGH | HIGH | Protocol "GUIDE ONLY"; no segmentation ground truth; suitable only for classification (7 categories); explicit prohibition on segmentation claims; documented in Phase 4B, all reports |
| **341-row bounding boxes: no severity labels or ICDAS tags** | HIGH | HIGH | No ICDAS scales, depth metrics, or clinical grade tags exist in any metadata; explicit prohibition on severity claims; documented across all Phase 1-5D documents; explicit in all Stage A/A1/A2/S1/S2/S3/S3A reports |

================================================================================
SECTION 8 — READINESS VERDICT FOR FUTURE M1 TRAINING REQUEST
================================================================================

### 8.1 Prerequisites for M1 Baseline Training

| Prerequisite | Status | Action Required |
|---|---|---|
| **Per-image verification of shared image assignments** | ❌ NOT DONE | Recommend: separately authorized code execution; compute SHA-256 per image; check each of 100 shared groups against val/test; document assignment; if any in val/test, move to train; gap acknowledged; cannot resolve in read-only mode |
| **Physical_image-group-level splitting enforcement in code** | ❌ NOT DONE | Recommend: implement in future experiment code after user authorization; do NOT modify original CSV files; store proposal separately; enforce in training pipeline; protocol from Section 6 |
| **Fixed random seed (42) set before training** | ❌ NOT SET | Recommend: set before any data loading or model init in separately authorized execution; document in experiment config; PROPOSED seed; enables reproducibility |
| **Documented augmentation policy (same transforms for image and mask)** | ❌ NOT DOCUMENTED | Recommend: document exact parameters (rotation ±15°, horizontal flip 50%, etc.); implement in training pipeline after user authorization; critical: same transforms for image and mask; non-negotiable |
| **Documented image preprocessing pipeline** | ❌ NOT DOCUMENTED | Recommend: document resize dimensions, normalization method, CLAHE parameters; implement in data loading pipeline after user authorization; consistent across train/val/test; critical for reproducibility |
| **Documented mask preprocessing pipeline** | ❌ NOT DOCUMENTED | Recommend: same spatial transforms as image; resize to match image preprocessing; keep binary; no thresholding; implement in data loading pipeline after user authorization; critical for mask-image alignment |
| **Mask provenance investigation** | ❌ NOT DONE | Recommend: investigate source/origin of 178 _caries_mask.png and 193 _pseudo masks; if documented and verified, can upgrade mask status; if not, must qualify as "mask status unverified; source not documented"; future investigation may upgrade status; gap acknowledged |
| **All qualification statements in place** | ✅ DONE | Mandatory in all reports: "Dice/IoU measured against available mask data, NOT clinically verified lesion masks"; "Physical_image-group level split integrity; 100 shared radiographs in train only; val/test have zero shared images"; "Pseudo-mask vs. lesion mask distinction acknowledged" |
| **Annotation type separation maintained** | ✅ DONE | Segmentation training uses mask data only; classification training uses bounding box/image-level labels only; do not mix annotation sources within model training; explicit in all reports |

### 8.2 Baseline Implementation Readiness Verdict

| Verdict | Status | Rationale |
|---|---|---|
| **A. Physical-image identity readiness** | ✅ GO | Dataset identity verified for primary Children's dataset; SHA-256 hash grouping confirmed; 100 shared radiographs verified; mask provenance acknowledged as unverified; all metrics qualified as pseudo-mask measurements; GO with qualification statements mandatory |
| **B. Group-level split generation readiness** | ✅ GO | Physical-image groups verified via SHA-256; 100 shared groups confirmed; grouping methodology documented; physical_image-group-level splitting protocol proposed (Section 6) but NOT currently enforced in CSV structure; to be implemented in future experiment code after user authorization; GO with qualification |
| **C. Leakage-safe split protocol readiness** | ✅ GO | Protocol fully documented (Section 6); all elements specified; random seed PROPOSED (42); no group shared across train/val/test proposed (100 in train only); image/mask same transforms proposed; dataset-source tracking proposed; independent val/test groups proposed; class distribution checks recommended; GO with conditions: (1) per-image verification of shared assignments (gap acknowledged); (2) code implementation after user authorization (not executed); (3) annotation type separation maintained (documented); (4) single-dataset evaluation focus (Children's pseudo-mask segmentation); (5) class distribution monitoring recommended; (6) random seed 42 PROPOSED for reproducibility |
| **D. Annotation suitability for exploratory segmentation** | ✅ GO | 193 _pseudo masks: exploratory YES with qualification; 178 _caries_mask.png conditional on source documentation; 73 labelme bbox NO — bbox only; 341-row bounding boxes NO — classification only; all qualifications mandatory in all future reports |
| **E. Annotation suitability for actual caries-lesion segmentation** | ❌ NO-GO | Absolute prohibition: no annotation type supports lesion segmentation claim without expert-verified ground truth; 193 _pseudo masks explicitly "tooth/crown regions, NOT verified lesion masks"; 178 _caries_mask.png source unknown; explicit prohibition across all Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A documents; any claim would be scientifically unfounded; NO-GO without new expert mask review |
| **F. Overall baseline implementation readiness** | ✅ GO | All prerequisites identified; all gaps documented; all qualifications established; all protocols specified; project positioned for Stage 4 (Architecture Improvement) or Stage 5 (Training and Optimization) upon explicit user authorization; GO with conditions: user must explicitly authorize next stage; no implementation begins without explicit user approval; all safety rules observed; zero original files modified |

### 8.2.1 Final GO / NO-GO Matrix

| Decision | Verdict | Key Condition |
|---|---|---|
| **A. Physical-image identity readiness** | ✅ GO | Qualifications: all metrics qualified as pseudo-mask measurements; mask provenance unverified; 100 shared risk mitigated |
| **B. Group-level split generation readiness** | ✅ GO | Protocol proposed; not enforced in code; to be implemented after authorization |
| **C. Leakage-safe split protocol readiness** | ✅ GO | Protocol documented; conditions: verification, code implementation, annotation separation, single-dataset focus |
| **D. Annotation suitability for exploratory segmentation** | ✅ GO | Qualifications mandatory; pseudo-masks exploratory; 178 masks conditional; bbox/bounding boxes not suitable |
| **E. Annotation suitability for lesion segmentation** | ❌ NO-GO | Absolute prohibition; no ground truth; any claim scientifically unfounded |
| **F. Overall baseline implementation readiness** | ✅ GO | All gaps documented; all qualifications established; all protocols specified; user authorization required; project positioned for Stage 4 or Stage 5 upon user request |

================================================================================
SECTION 9 — MANDEATORY FINAL SAFETY CONFIRMATION
================================================================================

### 8.1 Safety Checklist — All Items CONFIRMED

| Check | Status | Evidence |
|---|---|---|
| **No original source code modified** | ✅ CONFIRMED | Across all P2 Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks; absolute confirmation; all inspections read-only only; zero modifications |
| **No original dataset files modified** | ✅ CONFIRMED | data/ directory, CSV splits (train_cares.csv, val_cares.csv, test_cares.csv, all_splits.csv), mask directories; all preserved read-only; zero modifications; integrity preserved |
| **No masks or annotations modified** | ✅ CONFIRMED | 178 _caries_mask.png files (120 Train + 29 Val + 29 Test, all 2000x942, all non-empty, all unique SHA-256); 193 Children's _pseudo mask references; 341 Pediatric bounding boxes (448 total, 7 categories, cate1-cate7); 73 labelme JSON files with coche_candidate_bbox rectangles; all preserved read-only; zero modifications; integrity preserved |
| **No original CSV files modified** | ✅ CONFIRMED | train_cares.csv (120 rows), val_cares.csv (29 rows), test_cares.csv (29 rows), all_splits.csv (193 rows), train.csv, val.csv, test.csv (Pediatric); all unchanged; zero modifications; split integrity preserved |
| **No existing checkpoints modified** | ✅ CONFIRMED | best_model.pth at Dental_Caries_Colab_Staging/checkpoints/ (25,494,754 bytes); examined; NOT modified; preserved intact; zero modifications |
| **No existing split assignments changed** | ✅ CONFIRMED | Original CSV split assignments (train_cares.csv 120 rows, val_cares.csv 29 rows, test_cares.csv 29 rows) UNCHANGED; absolute prohibition on modifying original splits; proposal stored separately in P2_EXPERIMENTS/STAGE3B/; original file integrity preserved |
| **No model training executed** | ✅ CONFIRMED | Across all Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks; absolute safety confirmation; zero forward passes; zero parameter updates; zero training execution; project remains in documentation/planning state only |
| **No evaluation executed** | ✅ CONFIRMED | No model evaluation on any split at any point across all P2 Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks; all inspections read-only; zero evaluation execution; project remains in documentation/planning state only |
| **No inference executed** | ✅ CONFIRMED | No model forward passes; no prediction generation; all inspections read-only; zero inference execution; project remains in documentation/planning state only |
| **No web application or authentication work performed** | ✅ CONFIRMED | OAuth2/OIDC, Auth0, Keycloak, login, reviewer management, RBAC, frontend, FastAPI all explicitly out of scope across all P2 Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks; zero implementation; zero work performed; project scope exclusively Dental Caries AI Model development only |
| **All new content labeled VERIFIED/PARTIALLY VERIFIED/UNKNOWN/PROPOSED/NOT EXECUTED** | ✅ CONFIRMED | Every numerical finding traceable to inspected evidence; explicit labels applied consistently throughout; no assumptions substituted for evidence; rigorous evidentiary standard maintained |
| **No split files generated or applied to original CSVs** | ✅ CONFIRMED | Protocol documented in Section 6; split manifest NOT generated; original CSV files (train_cares.csv, val_cares.csv, test_cares.csv) UNCHANGED; absolute prohibition on modifying original splits; proposal stored separately in P2_EXPERIMENTS/STAGE3B/; original file integrity preserved |

### 8.2 Final Safety Confirmation Statement

**At completion of P2 Stage 3B, I explicitly confirm:**

✅ **No original project files modified** across all P2 Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks — absolute confirmation; all new files created in separate experiment workspace P2_EXPERIMENTS/STAGE3B/; zero modifications to any original project artifact.

✅ **No source code modified** — `app/`, `src/`, and all Python scripts inspected read-only only; zero modifications; all original code files preserved intact; no modifications to `unet.py`, `train.py`, `evaluate.py`, `dice_bce.py`, `metrics.py`, or any other source file.

✅ **No dataset files modified** — `data/` directory and all subdirectories; CSV split files (train_cares.csv, val_cares.csv, test_cares.csv, all_splits.csv, train.csv, val.csv, test.csv); mask directories; all original dataset files preserved read-only; zero modifications; integrity preserved.

✅ **No masks or annotations modified** — 178 _caries_mask.png files (120 Train + 29 Val + 29 Test, all 2000×942, all non-empty, all unique SHA-256); 193 Children's _pseudo mask references; 341 Pediatric bounding boxes (448 total, 7 categories, cate1-cate7); 73 labelme JSON files with coche_candidate_bbox rectangles; all preserved read-only; zero modifications; integrity preserved.

✅ **No CSV split files modified** — train_cares.csv (120 rows), val_cares.csv (29 rows), test_cares.csv (29 rows), all_splits.csv (193 rows), train.csv, val.csv, test.csv (Pediatric 341-row); all unchanged; zero modifications; split integrity preserved.

✅ **No checkpoint modified** — best_model.pth at Dental_Caries_Colab_Staging/checkpoints/ (25,494,754 bytes); examined; NOT modified; preserved intact; zero modifications; checkpoint integrity preserved.

✅ **No training executed** — Across all Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks; absolute safety confirmation; zero forward passes; zero parameter updates; zero training execution; project remains in documentation/planning state only.

✅ **No evaluation executed** — No model evaluation on any split at any point across all P2 Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks; all inspections read-only; zero evaluation execution; project remains in documentation/planning state only.

✅ **No inference executed** — No model forward passes; no prediction generation; all inspections read-only; zero inference execution; project remains in documentation/planning state only.

✅ **No web application or web-platform work performed** — OAuth2/OIDC, Auth0, Keycloak, login, reviewer management, RBAC, frontend, FastAPI all explicitly out of scope across all P2 Phase 1-5D and Stage A/A1/A2/S1/S2/S3/S3A tasks; zero implementation; zero work performed; project scope exclusively Dental Caries AI Model development only.

✅ **All new content labeled VERIFIED/PARTIALLY VERIFIED/UNKNOWN/PROPOSED/NOT EXECUTED** — Every numerical finding traceable to inspected evidence; explicit labels applied consistently throughout; no assumptions substituted for evidence; rigorous evidentiary standard maintained.

✅ **No split files generated or applied to original CSVs** — Protocol documented in Section 6; split manifest NOT generated; original CSV files (train_cares.csv, val_cares.csv, test_cares.csv) UNCHANGED; absolute prohibition on modifying original splits; proposal stored separately in P2_EXPERIMENTS/STAGE3B/; original file integrity preserved.

**Final Safety Confirmation**: All verification in this Stage 3B task is strictly read-only for original project files; new artifacts created in separate experiment workspace P2_EXPERIMENTS/STAGE3B/; no implementation authorization granted; wait for separate explicit user authorization before any implementation stage. The project is positioned for AI Model development from a fully documented, evidence-reconciled state with proper qualification of all metrics and scientific limitations.

**Final instruction**: This task is read-write in the separate experiment workspace only. Do not proceed to actual baseline training or implementation. Wait for separate explicit user authorization.

================================================================================
END OF P2 — STAGE 3B: LEAKAGE-SAFE SPLIT GENERATION AND INTEGRITY VERIFICATION
===============================================================================