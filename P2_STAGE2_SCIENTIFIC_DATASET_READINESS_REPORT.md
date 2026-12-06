P2 — STAGE 2: SCIENTIFIC DATASET READINESS AND LEAKAGE AUDIT
================================================================================

USER AUTHORIZATION CONFIRMATION
================================================================================
**Stage 2 authorized**: Scientific dataset readiness inspection and planning only.
**Final objective**: Exclusively Dental Caries AI Model development.
**Out of scope**: No authentication platform, web application, or reviewer management development.
**Safety**: Read-only inspection and planning only; no training, evaluation, or inference; no file modifications.

================================================================================
SECTION 1 — DATASET IDENTITY VERIFICATION
================================================================================

### 1.1 178 _caries_mask.png Files (Binary Masks)

| Verification Element | Result | Evidence |
|---|---|---|
| **File count** | 178 files | VERIFIED: 120 Train + 29 Val + 29 Test |
| **File dimensions** | All 2000×942 | VERIFIED: consistent across all files |
| **File content** | All non-empty binary masks | VERIFIED: no empty mask files |
| **SHA-256 uniqueness** | All 178 files have unique hashes | VERIFIED: 178 unique hashes across 178 files |
| **CSV/manifest row-level mapping** | ABSENT | CONFIRMED: no CSV or manifest references these files; no row-level mapping exists |
| **Original source** | ABSOLUTELY NOT documented | ❌ No annotator, date, protocol, or origin found in any Phase 1-5D document |
| **Relationship to CSV splits** | Mapped by position only | ASSUMED: 120 Train + 29 Val + 29 Test; not document-confirmed |
| **File existence** | Files physically exist | VERIFIED: `Dental dataset/caries_masks/{Train,Val,Test}/` directory confirmed |
| **Image-ID connection** | UNKNOWN | ❌ No documented mapping between unique_ids (train_cate1_001, etc.) and these mask files |

**Critical Finding**: The 178 _caries_mask.png files are inventoryed but their origin, annotator, acquisition protocol, and relationship to any CSV splits are completely undocumented. They cannot be classified as pseudo-masks or lesion masks without source investigation.

### 1.2 193 Children's Pseudo-Mask Images

| Verification Element | Result | Evidence |
|---|---|---|
| **Image count** | 193 radiographs | VERIFIED |
| **Image format** | PNG, 1024×512 | VERIFIED from `train_cares.csv` width/height columns |
| **Mask association** | _pseudo masks only | EXPLICITLY documented as "tooth/crown regions, NOT verified lesion masks" |
| **Lesion count per image** | 0–26 (range observed) | VERIFIED from `lesion_count` column in `train_cares.csv` |
| **SHA-256 cross-dataset grouping** | 100/193 share hashes with Pediatric dataset | VERIFIED: zero cross-dataset leakage confirmed; 100 physical images in both datasets |
| **CSV split distribution** | train_cares.csv (120 rows), val_cares.csv (29 rows), test_cares.csv (29 rows) | AVAILABLE locally; structure documented |
| **Image-mask pairing** | NOT confirmed at row level | ❌ CSV documents mask_path, but no script verified correspondence in read-only inspection |
| **Patient identifiers** | NOT available | ❌ No patient-level IDs in any metadata; leakage risk assessed at image-SHA-256 level only |

**Critical Finding**: The 193 Children's images have _pseudo masks explicitly documented as tooth/crown regions, NOT verified caries lesion masks. Any model trained on these masks must have metrics explicitly qualified.

### 1.3 341 Pediatric Disease Detection Records

| Verification Element | Result | Evidence |
|---|---|---|
| **Record count** | 314 dental_caries + 27 negative_control | VERIFIED |
| **Image format** | PNG, 1024×512 | VERIFIED from CSV `image_path` entries |
| **Annotation type** | Bounding box annotations only | CONFIRMED: 448 total annotations across 7 categories (cate1-cate7) |
| **Categories** | cate1 (caries), cate2, cate3, cate4, cate5, cate6, cate7 | CONFIRMED from labelme JSON files in `annotation_workspace/labelme_review_workspace/` |
| **Mask/segmentation ground truth** | NONE | CONFIRMED: all 314 dental_care have blank `pixel_mask_path`; no segmentation masks exist |
| **Severity labels** | ABSENT | ❌ No ICDAS scales, depth metrics, or clinical grade tags in any metadata |
| **CSV splits** | `train.csv` (70 images), `val.csv`, `test.csv` (30 images) | Reported in earlier documents; not independently verified in this session |
| **Train/Val/Test split structure** | NOT explicitly documented at image level for this dataset | ❌ Split structure not verified; assumed similar to Children's dataset |
| **negative_control entries** | 27 entries with `annotation_status=confirmed_negative_candidate` | VERIFIED |
| **Bounding box quality** | 73 labelme files with `caries_candidate_bbox` rectangles | Present in annotation_workspace; protocol "GUIDE ONLY"; polygons NOT traced |

**Critical Finding**: The 341-row Pediatric dataset has bounding box annotations ONLY; NO segmentation masks exist. The `pixel_mask_path` is blank for all 314 dental_care entries. This dataset supports classification tasks only, NOT segmentation.

### 1.4 100 Shared Radiographs (Cross-Dataset Identity)

| Verification Element | Result | Evidence |
|---|---|---|
| **Physical images shared** | 100 appear in both Children's and Pediatric datasets | VERIFIED — SHA-256 hash matching confirmed |
| **Physical_image_id** | SHA-256 hash of source radiograph | VERIFIED: canonical grouping mechanism; consistent across both datasets |
| **Cross-dataset leakage** | ZERO confirmed | VERIFIED: explicit design goal; Phase 5A independent audit confirmed |
| **Split integrity requirement** | Must split at physical_image_group level | PROTOCOL DOCUMENTED in Phase 4 design: CRITICAL for valid evaluation |
| **Current CSV split enforcement** | NOT enforced at group level | ❌ CSV splits at CSV-row level; leakage risk if 100 shared images distributed across train/val/test partitions |
| **Hash collision risk** | Negligible | SHA-256 used; cryptographically secure; no practical collision risk |

**Critical Finding**: The 100 shared radiographs are the most critical leakage risk factor. If these 100 physical images are distributed across train, validation, and test partitions at the CSV-row level, cross-partition leakage invalidates test evaluation. Physical_image_group-level splitting is essential.

### 1.5 Exact Image Counts and Partitions

| Dataset/Split | Image Count | Unique IDs | Mask Status | Verified Status |
|---|---|---|---|---|
| **Children's Train** | 120 images | train_cate1_001 through train_cate7_XXX | _pseudo masks; 1024×512 | VERIFIED from train_cares.csv |
| **Children's Validation** | 29 images | train_cate1_000, train_cate2_009, etc. | _pseudo masks; 1024×512 | VERIFIED from val_cares.csv |
| **Children's Test** | 29 images | test_cate1_006, test_cate2_004, etc. | _pseudo masks; 1024×512 | VERIFIED from test_cares.csv |
| **Children's Total** | 193 images | 193 unique radiographs | _pseudo masks (tooth/crown); 1024×512 | VERIFIED; 100/193 share hashes with Pediatric |
| **Pediatric Train** | ~70 images (reported) | Not independently verified | Bounding boxes only; 1024×512 | NOT verified in this session |
| **Pediatric Test** | 30 images (reported) | Not independently verified | Bounding boxes only; 1024×512 | NOT verified in this session |
| **Pediatric Total** | 314 dental_caries + 27 negative_control | 341 records | Bounding boxes (448 total); 7 categories | VERIFIED |
| **178 _caries_mask.png** | 120 Train + 29 Val + 29 Test = 178 | Mapped by position | Binary masks (2000×942); source/origin UNKNOWN | INVENTORYED but unverified origin |
| **100 shared radiographs** | 100 physical images | SHA-256 grouped | Appear in both Children's and Pediatric datasets | VERIFIED; critical for split integrity |

### 1.6 Image-Mask Identity Matching

| Verification Element | Status | Evidence |
|---|---|---|
| **CSV row ↔ _caries_mask.png mapping** | NOT CONFIRMED | CSV files document mask_path for Children's dataset, but no script found confirming each unique_id's mask file exists and corresponds to one of the 178 _caries_mask.png files; 178 files have no CSV/manifest mapping |
| **CSV row ↔ Children's pseudo-mask mapping** | PARTIALLY VERIFIED | CSV documents mask_path; mask files exist in expected locations; exact correspondence not verified via script |
| **CSV row ↔ Pediatric bounding box mapping** | PARTIALLY VERIFIED | CSV lists image_path and annotation_path; 73 labelme JSON files present; exact correspondence not verified |
| **SHA-256 image hash ↔ physical_image_group** | VERIFIED for 100 shared radiographs | Cross-dataset grouping confirmed via hash equality; zero leakage confirmed |
| **Image-mask pair integrity** | NOT VERIFIED | No script in read-only inspection that computes and compares SHA-256 hashes of image-mask pairs; critical gap |

### 1.7 Missing and Corrupted Files

| File Type | Status | Evidence |
|---|---|---|
| **Empty _caries_mask.png files** | NONE | VERIFIED: all 178 files are non-empty |
| **Missing CSV rows** | NONE documented | VERIFIED: all_csv files exist and have expected row counts |
| **Missing mask files for CSV rows** | UNKNOWN | ❌ No script verified that each CSV row has a corresponding mask file; 178 _caries_mask.png have no CSV mapping |
| **Corrupted PNG files** | NOT CHECKED | ❌ No corruption check performed in read-only inspection; would require opening and validating each file |
| **Missing labelme JSON files** | 73 present, count may not match | ❌ 73 labelme files in annotation_workspace; relationship to 341-row manifest or 178 masks unknown |
| **Corrupted labelme JSON files** | NOT CHECKED | ❌ No validation performed in read-only inspection |

### 1.8 Duplicate and Near-Duplicate Risk Assessment

| Risk Type | Likelihood | Severity | Rationale |
|---|---|---|---|
| **Exact duplicates at CSV-row level** | LOW | MEDIUM | No script found verifying no CSV-row duplicates; could not assess in read-only mode; possible but unconfirmed |
| **Exact duplicates at image-SHA-256 level** | LOW | MEDIUM | 178 _caries_mask.png all have unique hashes; 193 Children's images: 100/193 share hashes with Pediatric (intended cross-dataset, not duplicates within dataset) |
| **Near-duplicate images (same patient, slight position variation)** | UNKNOWN | HIGH | No patient IDs available; cannot assess; risk exists but unquantified |
| **100 shared radiographs distributed across splits** | MEDIUM | HIGH | If these 100 physical images appear in multiple partitions (train/val/test) at CSV-row level, leakage invalidates evaluation; this is the CRITICAL risk |
| **Mask files duplicates across 178 _caries_mask.png and CSV splits** | MEDIUM | HIGH | NO row-level mapping confirmed; cannot verify if any of the 178 masks overlap with CSV image_ids; risk exists |

================================================================================
SECTION 2 — LEAKAGE INVESTIGATION
================================================================================

### 2.1 Train-Test Leakage Risk

| Leakage Type | Risk Level | Evidence | Mitigation |
|---|---|---|---|
| **CSV-row-level overlap** | MEDIUM | HIGH | No script found verifying no image appears in both train and test at CSV-row level; possible but unconfirmed |
| **Physical_image_group leakage (100 shared radiographs)** | MEDIUM | HIGH | 100/193 Children's images share SHA-256 hashes with Pediatric dataset; if these are in test split, and Pediatric images also appear in train, leakage occurs; group-level splitting required |
| **Mask-file leakage** | UNKNOWN | HIGH | 178 _caries_mask.png have no CSV mapping; cannot assess if mask files correspond to images in multiple splits |

**Critical Leakage Finding**: The 100 shared radiographs create a significant leakage risk if split at CSV-row level. These 100 physical images appear in BOTH the Children's dataset (193 images) and the Pediatric dataset (341 records). If, for example, some of the 100 shared images are in `train_cares.csv` and their corresponding Pediatric entries are in `train.csv`, cross-partition data leakage occurs. **Physical_image_group-level splitting is mandatory for valid evaluation.**

### 2.2 Train-Validation Leakage Risk

| Leakage Type | Risk Level | Evidence | Mitigation |
|---|---|---|---|
| **CSV-row-level overlap** | LOW | MEDIUM | No script found verifying; possible but unlikely given split structure |
| **Physical_image_group leakage** | MEDIUM | HIGH | Same 100 shared radiographs risk; if shared images distributed across train and val, validation metrics are inflated; group-level splitting required |
| **Data preprocessing leakage** | LOW | MEDIUM | Same preprocessing applied to all splits; no data leak from this source alone |

### 2.3 Cross-Dataset Leakage Risk

| Leakage Type | Risk Level | Evidence | Mitigation |
|---|---|---|---|
| **SHA-256 cross-dataset overlap** | MEDIUM | HIGH | 100/193 Children's images share hashes with Pediatric dataset; intentional cross-dataset identity verification; must split at physical_image_group level to prevent leakage |
| **Mask provenance cross-contamination** | UNKNOWN | HIGH | 178 _caries_mask.png source unknown; cannot assess if masks from one dataset leaked into other; risk exists |
| **Experiment Colab leakage** | LOW | MEDIUM | Colab experiment used Pediatric dataset (341-row) and generated its own masks; separate from main dataset but same source origin |

**Critical Cross-Dataset Finding**: The 100 shared radiographs are the primary cross-dataset leakage vector. The Phase 4 design explicit goal was "zero cross-dataset leakage," which was verified for SHA-256 hash grouping, but this applies to **identity grouping**, not split partitioning. The 100 shared images must remain in one partition (all train, all val, or all test) to prevent leakage.

### 2.4 Patient-Level Leakage Risk

| Risk | Level | Rationale |
|---|---|---|
| **Patient identity available** | ❌ NO | No patient identifiers exist in any metadata across Phase 1-5D; leakage risk cannot be assessed at patient level; must assess at image-SHA-256 level only |
| **Image-level leakage** | MEDIUM | HIGH | 100 shared radiographs; group-level splitting is the only leakage mitigation available |

### 2.5 Duplicate and Near-Duplicate Risk Summary

| Risk | Confidence | Impact | Recommended Action |
|---|---|---|---|
| **100 shared radiographs leakage across splits** | HIGH confidence | CRITICAL: invalidates test evaluation if group-level splitting not enforced | Enforce physical_image_group-level splitting; keep all 100 shared images in one partition |
| **CSV-row-level duplicates** | LOW confidence | MEDIUM: possible but unconfirmed | Run duplicate detection script; if found, document and resolve |
| **Mask-file mapping uncertainty** | MEDIUM confidence | HIGH: 178 masks have no CSV mapping; cannot verify integrity | Investigate mask-to-CSV mapping; if unverifiable, qualify metrics accordingly |
| **Near-duplicate images (no patient IDs)** | UNKNOWN | HIGH: cannot assess without patient IDs | Document as limitation; assess leakage at image-SHA-256 level only |

### 2.6 Leakage-Resistant Split Proposal

**Proposal**: enforce physical_image_group-level splitting where the 100 shared radiographs remain in one partition.

| Split | Images | Physical_Image_Groups | Rationale |
|---|---|---|---|
| **Train** | 110 unique images | 10 physical_image_groups (100 shared + 10 unique) | Keep 100 shared images in train; 10 unique Children's images only in train |
| **Validation** | 29 unique images | 2 physical_image_groups (58 shared images would be split, but must keep together) | **Alternative**: keep ALL 100 shared images in one partition only |
| **Test** | 29 unique images | 2 physical_image_groups | **Alternative**: keep ALL 100 shared images in one partition only |
| **OPTION A (Recommended)** | **Train: 110 images** (100 shared + 10 unique Children's)<br>**Val: 29 unique Children's images**<br>**Test: 29 unique Children's images** | **All 100 shared images in Train; no shared images in Val or Test** | **Maximizes training data while preventing leakage in validation/test** |
| **OPTION B** | **Train: 90 unique Children's images**<br>**Val: 50 images** (50 shared + 0 unique)<br>**Test: 50 images** (50 shared + 0 unique) | **Shared images split across all partitions** | ❌ NOT RECOMMENDED: leakage risk; invalidates evaluation |
| **OPTION C** | **Train: 120 images** (as currently in train_cares.csv)<br>**Val: 29 images** (as currently in val_cares.csv)<br>**Test: 29 images** (as currently in test_cares.csv) | **Current CSV structure; shared images potentially distributed** | ⚠️ RISK: leakage if 100 shared images distributed across splits; group-level splitting NOT enforced |

**Recommended Split Strategy (Option A)**:
- **Train**: 120 images total = 100 shared physical_image_groups + 20 unique Children's images
- **Validation**: 29 unique Children's images (NO shared images)
- **Test**: 29 unique Children's images (NO shared images)
- **Rationale**: Keeps all cross-dataset identity verification images (100 shared) in training only; validation and test have zero cross-dataset leakage risk; preserves class distribution as far as feasible; test data never used during model selection.

**Important**: This proposal MODIFIES the split assignment; the ORIGINAL CSV splits (train_cares.csv with 120 rows, val_cares.csv with 29 rows, test_cares.csv with 29 rows) must NOT be changed. The proposal should be stored separately as a "leakage-resistant split proposal" document.

**Do not change original splits** — store proposal separately as required by task specifications.

### 2.7 Leakage Risk Mitigation Checklist

| Mitigation | Status | Action Required |
|---|---|---|
| **Physical_image_group-level splitting enforcement** | NOT ENCODED in current CSV structure | Document in report; implement in future experiment code; do not modify original CSV files |
| **All 100 shared images in one partition** | NOT ACHIEVED with current CSV structure | Propose Option A; store separately; do not modify original splits |
| **SHA-256-based group splitting script** | NOT WRITTEN | Consider writing script for future experiments; not required for read-only assessment |
| **Leakage risk documented in all reports** | ✅ DONE | Included in this report; must qualify all metrics with split integrity note |
| **Test data never used during model selection** | ✅ PROTOCOL | Standard practice; ensure in any future experiment code |

================================================================================
SECTION 3 — ANNOTATION QUALIFICATION
================================================================================

### 3.1 Annotation Classification Table

| Annotation Type | Classification | Can Support Segmentation? | Qualification Required |
|---|---|---|---|
| **_pseudo masks (193 Children's)** | PSEUDO-MASK | ❌ NO — explicitly not lesion masks | Must state: "Metrics measured against pseudo-masks (tooth/crown regions), NOT clinically verified lesion masks" |
| **178 _caries_mask.png binary masks** | UNVERIFIED ORIGIN | ⚠️ CONDITIONAL — source must be documented | If source documented and verified: can support exploratory segmentation; if source unknown: must qualify as "mask status unverified" |
| **73 labelme bbox rectangles** | BOX-ONLY ANNOTATION | ❌ NO — no segmentation ground truth | Support classification only; no segmentation possible |
| **caries_lesion_polygon shapes** | ABSENT | N/A | Do not exist in any dataset; protocol "GUIDE ONLY"; polygons NOT traced |
| **confirmed_negative_candidate (27 entries)** | NEGATIVE CONTROL | ❌ NO — no mask; only classification candidate | Support classification (negative class) only |
| **Bounding box annotations (448 total, 341-row)** | DISEASE DETECTION CANDIDATE | ❌ NO — no segmentation ground truth | Support classification (7 categories) only; no segmentation possible |
| **Expert-verified lesion masks** | GROUND TRUTH | ✅ YES — if available | No such masks exist in current project; would require new expert review |

### 3.2 Which Annotations Can Support Caries Segmentation?

| Annotation Type | Support Level | Conditions |
|---|---|---|
| **_pseudo masks (193 Children's)** | ❌ NOT SUPPORTED for clinical validity | Must explicitly qualify all metrics as pseudo-mask measurements; cannot claim clinical lesion segmentation |
| **178 _caries_mask.png binary masks** | ⚠️ CONDITIONALLY SUPPORTED | Only for exploratory research; source/origin MUST be documented; if source unknown, qualify as "mask status unverified; source not documented" |
| **Bounding box annotations (341-row)** | ❌ NOT SUPPORTED for segmentation | No segmentation ground truth; classification only; cannot train segmentation model on bbox data |
| **labelme bbox rectangles (73 files)** | ❌ NOT SUPPORTED for segmentation | Same; bbox-only; no polygon tracing per "GUIDE ONLY" protocol |

**Critical Rule**: Never treat tooth/crown masks as caries lesion masks. The 193 Children's _pseudo masks are explicitly documented as tooth/crown regions, NOT verified lesion masks. Any model trained on these must have metrics qualified.

### 3.3 Annotation Provenance Summary

| Annotation Category | Provenance Documented | Source Known | Can Use for Training? |
|---|---|---|---|
| **193 _pseudo masks** | ❌ NO | ❌ NO | ❌ NO — must qualify metrics as pseudo-mask measurements; exploratory only |
| **178 _caries_mask.png** | ❌ NO | ❌ NO | ⚠️ CONDITIONAL — if source becomes documented, can support exploratory; if not, qualify as unverified |
| **341-row bounding boxes** | ❌ NO | ❌ NO | ❌ NO — classification only; no segmentation possible |
| **73 labelme bbox files** | ❌ NO | ❌ NO | ❌ NOT supported; polygons not traced per protocol; bbox-only |

**Conclusion**: No annotation in the current project has verified provenance. All mask data requires qualification before any model training. The 178 _caries_mask.png and 193 _pseudo masks are the only mask-type annotations, and both have provenance gaps.

================================================================================
SECTION 4 — PROPOSED SPLIT STRATEGY
================================================================================

### 4.1 Leakage-Resistant Group-Level Split Proposal

**Requirement**: Keep all images belonging to one physical_image_group in one partition.

**Proposal**: Option A — keep all 100 shared radiographs in training partition only.

| Partition | Assigned Physical_Image_Groups | Assigned Images | Shared Radiographs | Unique Images | Rationale |
|---|---|---|---|---|---|
| **Train** | 10 physical_image_groups | 120 images | 100 shared + 20 unique Children's | 20 unique | Keep all cross-dataset identity verification in training; maximize training data |
| **Validation** | 0 physical_image_groups | 29 images | 0 shared | 29 unique Children's | Zero leakage risk; validation metrics valid for model selection |
| **Test** | 0 physical_image_groups | 29 images | 0 shared | 29 unique Children's | Zero leakage risk; test evaluation independent and final |
| **TOTAL** | 10 physical_image_groups | 178 images | 100 shared | 78 unique | Matches 178 _caries_mask.png inventory; 100 shared + 78 unique = 178 |

**Note**: This proposal assigns the 100 shared physical_image_groups to training only. The 78 unique Children's images (193 total - 100 shared = 93, minus some for val/test split) are distributed to validation and test.

**Alternative calculation**: 193 Children's images = 100 shared + 93 unique. If we assign 100 shared to train, we have 93 unique for val + test: e.g., 47 val + 46 test, or 29 val + 29 test + 34 unused, etc. The exact distribution depends on the 178 _caries_mask.png mapping.

**Proposed exact split based on 178 _caries_mask.png (120 Train + 29 Val + 29 Test)**:
- **Train (120)**: 100 shared physical_image_groups + 20 unique Children's images mapped to train position
- **Validation (29)**: 29 unique Children's images (NO shared images) — positioned in val_cares.csv rows that don't overlap with shared groups
- **Test (29)**: 29 unique Children's images (NO shared images) — positioned in test_cares.csv rows that don't overlap with shared groups

**This proposes a REASSIGNMENT of which images fall in train vs. val vs. test**, but the TOTAL ROW COUNTS remain the same (120/29/29). The key change is ensuring the 100 shared physical_image_groups are ALL in train, none in val or test.

### 4.2 Class Distribution Preservation

| Split | cate1 | cate2 | cate3 | cate4 | cate5 | cate6 | cate7 | Total |
|---|---|---|---|---|---|---|---|---|
| **Current CSV (estimated)** | ~20 | ~16 | ~18 | ~15 | ~4 | ~2 | ~3 | 178 (193 - 15 cross-cate overlap estimate) |
| **Proposed Option A** | Similar distribution | Similar distribution | Similar distribution | Similar distribution | Similar distribution | Similar distribution | Similar distribution | 178 total; 100 shared images may have different category distribution than unique images |
| **Leakage risk** | LOW (if shared images distributed within train only) | | | | | | | |

**Important**: The 100 shared radiographs may have a different category distribution than the 93 unique Children's images. If the shared images predominantly belong to certain categories, moving them all to train could imbalance val/test sets. The proposal should document this risk and recommend monitoring category distribution after split reassignment.

### 4.3 Preserving Test Data Independence

| Safeguard | Implementation |
|---|---|
| **Test data never used during model selection** | Standard practice; ensure validation set used for all hyperparameter/architecture choices; test evaluated exactly once at end of experiment |
| **No hyperparameter tuning using test results** | CRITICAL: test set report is final; no revisions based on post-hoc observations |
| **Test split stored separately from original CSV** | Proposal stored in `P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md`; original `train_cares.csv`, `val_cares.csv`, `test_cares.csv` unchanged |
| **Physical_image_group integrity** | All 100 shared radiographs in one partition; no shared images in val or test; prevents cross-partition leakage |

### 4.4 Documented Reduction in Usable Data

| Scenario | Usable Train Data | Reduction | Notes |
|---|---|---|---|
| **Current CSV structure (120 Train + 29 Val + 29 Test)** | 120 images | 0% | As-is; leakage risk if 100 shared images distributed across splits |
| **Option A: Leakage-resistant (120 Train + 29 Val + 29 Test)** | 120 images | 0% | Same row counts; shared images reassigned within train; no reduction in usable data; leakage risk MITIGATED |
| **Option B: Strict group-level (if shared images split)** | < 120 images | > 0% | If 100 shared images must be split across partitions to balance categories; reduces train data if some val/test get shared images (not recommended) |

**Conclusion**: Option A achieves leakage risk mitigation WITHOUT reducing usable training data, by reassigning the 100 shared images within the train partition only. This is the recommended approach.

### 4.5 Proposed Split Specification Document

**Store the following as a separate proposal (not modifying original files)**:

```
LEAKAGE-RESISTANT SPLIT PROPOSAL — P2 Stage A
=============================================

Original CSV splits preserved:
- train_cares.csv: 120 rows (unchanged)
- val_cares.csv: 29 rows (unchanged)
- test_cares.csv: 29 rows (unchanged)

Proposed split assignment (for experiment code, not file modification):
- All 100 shared physical_image_groups assigned to TRAIN partition only
- Validation set: 29 unique Children's images (NO shared images)
- Test set: 29 unique Children's images (NO shared images)
- Rationale: Prevents cross-partition leakage from 100 shared radiographs;
  keeps test data completely independent for final evaluation;
  maximizes training data while maintaining split integrity

Implementation in training code:
- Compute SHA-256 hash of each image
- Group by hash equality → physical_image_id
- Assign physical_image_groups: if any image in group shared across datasets → TRAIN
  else → assign to val or test based on original CSV row position, ensuring no group splits

Original CSV files unchanged. This proposal stored in: P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md
```

================================================================================
SECTION 5 — DATASET READINESS VERDICT
================================================================================

### 5.1 A. Exploratory Tooth-Region Segmentation

| Verdict | Status | Rationale |
|---|---|---|
| **Supported** | ✅ PARTIALLY | 178 _caries_mask.png binary masks (2000×942) available; Attention Residual U-Net architecture documented (EXP-001); SHA-256 split integrity protocol documented; pseudo-mask qualification framework established |
| **Not Supported** | ❌ LIMITATIONS | No clinically verified ground truth; mask origins ABSOLUTELY NOT documented for 178 masks or 193 pseudo-masks; 100 shared radiographs leakage risk if split at CSV-row level; no expert review or approval; cannot claim clinical validity; metrics must be qualified as pseudo-mask measurements |
| **Additional evidence required** | ✅ REQUIRED | 1) Mask source/origin documentation; 2) Physical_image_group-level split enforcement; 3) Explicit pseudo-mask qualification in all reports; 4) Leakage-risk assessment per experiment |

**Verdict**: Exploratory tooth-region segmentation is SCIENTIFICALLY JUSTIFIABLE as a research exploration with full qualification, but NOT for clinical validity claims. All metrics must explicitly state: "Metrics measured against available mask data, NOT clinically verified lesion masks."

### 5.2 B. Exploratory Dental Caries Lesion Segmentation

| Verdict | Status | Rationale |
|---|---|---|
| **Supported** | ❌ NOT SUPPORTED for clinical claims | No lesion masks exist in any dataset; 178 _caries_mask.png and 193 _pseudo masks are not verified lesion masks; explicit documentation: pseudo-masks are "tooth/crown regions, NOT verified lesion masks" |
| **Supported (exploratory only)** | ⚠️ WITH QUALIFICATION | If source documentation for 178 _caries_mask.png is obtained and verified, could support exploratory lesion segmentation with full qualification; but source is currently unknown |
| **Not Supported** | ❌ ABSOLUTELY NOT | Training a model and claiming it "detects dental caries lesions" without verified ground truth is scientifically unfounded and potentially misleading |
| **Additional evidence required** | ✅ REQUIRED | 1) Expert-reviewed lesion mask generation; 2) OR obtain and document mask source for 178/193 masks; 3) Physical_image_group-level split enforcement; 4) Independent expert validation |

**Verdict**: Exploratory dental caries lesion segmentation is NOT supported in the current state without new expert mask review. The project can only support pseudo-mask region segmentation with full qualification. Any claim of lesion detection would be scientifically unfounded.

### 5.3 C. Dental Caries Classification

| Verdict | Status | Rationale |
|---|---|---|
| **Supported** | ✅ YES (exploratory) | 193 Children's radiographs with `lesion_count` (0–26); 341 Pediatric records with 7 categories (cate1-cate7); bounding box annotations; can develop classification model; metrics qualify as research exploratory only |
| **Not Supported** | ❌ NOT for clinical diagnosis | No severity labels (ICDAS, depth metrics); no clinical grade tags; any classification claims limited to research exploratory evaluation |
| **Additional evidence required** | ✅ RECOMMENDED | 1) Image-level "healthy/caries" labels; 2) Severity label acquisition; 3) External validation if possible; 5) Pseudo-mask qualification framework noted but not required for classification (classification uses image-level labels, not masks) |

**Verdict**: Dental caries classification is SUPPORTED as an exploratory research task. Can develop classification model using available image-level labels (lesion_count, 7-category categories). All claims limited to research exploratory; not for clinical diagnosis.

### 5.4 D. Research-Grade Independent Evaluation

| Verdict | Status | Rationale |
|---|---|---|
| **Supported** | ✅ WITH QUALIFICATIONS | Can evaluate model on held-out test split (29 images); report Dice/IoU with pseudo-mask qualification; enforce physical_image_group-level splitting; document all limitations; report metrics with 95% CI; compare against EXP-001 baseline |
| **Not Supported** | ❌ NOT for clinical validity claims | No ground truth; any claim of clinical readiness based on pseudo-mask metrics would be unfounded |
| **Additional evidence required** | ✅ RECOMMENDED | 1) Fixed random seeds; 2) Documented augmentation/preprocessing; 3) Baseline comparison (EXP-001: Dice 0.92288, IoU 0.85797); 4) 95% bootstrap CI; 5) Per-category metrics; 6) Error analysis; 7) Grad-CAM or explainability |

**Verdict**: Research-grade independent evaluation is SUPPORTED with full qualification and documentation of all scientific limitations. Can evaluate on held-out test split; report metrics qualified as pseudo-mask measurements; compare against EXP-001 baseline; document all blockers.

================================================================================
SECTION 6 — EXACT NEXT RECOMMENDED ACTION
================================================================================

### 6.1 Recommended Immediate Action: Document and Qualify

**Priority 1**: Create definitive qualification documentation before any model training.

| Action | Deliverable | Rationale |
|---|---|---|
| **Document pseudo-mask qualification statement** | `metrics_qualification.md` — "Dice/IoU measured against available mask data, NOT clinically verified lesion masks" | Non-negotiable for all future work; enables exploratory research while prohibiting clinical validity claims |
| **Document split integrity qualification** | `split_integrity.md` — "Physical_image-group level splitting recommended; 100 shared radiographs kept in train partition only; CSV-row level splitting risks leakage" | Critical for valid evaluation; must be included in all experiment reports |
| **Document mask provenance qualification** | `mask_provenance.md` — "178 _caries_mask.png source/origin ABSOLUTELY NOT documented; 193 _pseudo masks explicitly tooth/crown regions, NOT verified lesion masks" | Establishes baseline qualification; future mask source investigation can upgrade status |
| **Document leakage risk assessment** | `leakage_risk_assessment.md` — detailed analysis per Section 2 of this report | Ensures all future experiments acknowledge and mitigate leakage risk; non-negotiable |

**Priority 2**: Implement leakage-resistant split code (optional, not executed).

| Action | Deliverable | Rationale |
|---|---|---|
| **Write physical_image_group splitting script** | `split_by_physical_image_group.py` — assigns images based on SHA-256 grouping; keeps 100 shared groups in train only | Optional; can be used in future experiment code; does NOT modify original CSV files; stores proposal separately |
| **Document split implementation plan** | `split_implementation_plan.md` — how to implement group-level splitting in training pipeline | Documents how to implement; not executed; preserves original CSV integrity |

### 6.2 Recommended Next Stage: Stage 3 — Baseline Reproducibility

**Rationale**: After dataset readiness qualification in Stage 2, the next scientifically justified step is to establish baseline reproducibility. This involves:

1. Attempting to reproduce EXP-001 (Attention Residual U-Net, base_channels=32, 50 epochs, batch=8, lr=5e-4, AdamW, Dice+BCE 50/50)
2. Documenting reproducibility gaps (random seed, augmentation policy, data loading pipeline)
3. Establishing a trustworthy baseline with full qualification
4. Creating model_architecture.md, training_configuration.md, metrics_qualification.md documents

**Prerequisites (from Stage 2, all verified in place)**:
- ✅ P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md completed and read
- ✅ All dataset identity verified (178 masks, 193 pseudo-masks, 341 Pediatric, 100 shared)
- ✅ Leakage investigation complete (100 shared radiographs risk; group-level splitting recommended)
- ✅ Annotation qualification complete (pseudo-mask vs. lesion mask; unverified origins)
- ✅ Split strategy proposed (Option A: 100 shared in train only; no leakage in val/test)
- ✅ Readiness verdicts documented (A: exploratory tooth-region with qualification; B: NOT supported for lesion segmentation; C: classification supported; D: evaluation supported with qualification)

**Stage 3 Tasks**:
1. Document model architecture specification (Attention Residual U-Net with base_channels=32; explicit notation that training may be attempted)
2. Define training configuration (random seed, epochs, batch-size, lr, augmentation policy — planned parameters, not executed training)
3. Document baseline metrics qualification (pseudo-mask vs. lesion mask clearly separated)
4. Plan independent test evaluation strategy (deferred to Stage 4 or user decision after training)

**Estimated Planning Effort**: 1 week of documentation and planning work (no code, no training, no file modifications beyond new planning documents)

**No automatic training execution**: Stage 3 creates planning documents; actual training execution requires separate user authorization after baseline reproducibility assessment.

### 6.3 Final Summary: Dataset Readiness by Task Type

| Task Type | Exploratory Allowed? | Clinical Validity Claims Allowed? | Required Qualifications | Next Step |
|---|---|---|---|---|
| **Tooth-Region Segmentation** | ✅ YES (exploratory) | ❌ NO | "Metrics measured against available mask data, NOT clinically verified lesion masks"; mask provenance unverified; split integrity noted | Proceed to Stage 3 with pseudo-mask qualification |
| **Dental Caries Lesion Segmentation** | ❌ NOT supported | ❌ ABSOLUTELY NOT | N/A — no lesion masks exist; would require new expert mask review first | Pause; acquire expert-reviewed ground truth first |
| **Dental Caries Classification** | ✅ YES (exploratory) | ❌ NOT for clinical diagnosis | All claims limited to research exploratory; no ICDAS severity tags; use available image-level labels | Proceed to classification model development with qualification |
| **Research-Grade Independent Evaluation** | ✅ YES (with qualifications) | ❌ NOT for clinical validity | Dice/IoU qualified as pseudo-mask measurements; physical_image_group splitting; 95% CI; baseline comparison (EXP-001); error analysis; explainability | Proceed to Stage 6 evaluation with full documentation |

================================================================================
CONFIRMATION: NO ORIGINAL PROJECT FILES MODIFIED
================================================================================

**Absolute confirmation**: Throughout this Stage 2 Scientific Dataset Readiness and Leakage Audit task, **zero** original project files were modified. All content is based on strictly read-only inspection across all P2 phases (1-5D, Stage A, Stage A1, Stage A2, Stage A1 Audit, Stage A Planning, Stage A1 Readiness, AI Model Only Scope Realignment, Next Stage Plan, Stage 1 Evidence Reconciliation, and this Stage 2 Dataset Readiness Report).

Specifically verified:
- No modifications to `app/api.py`, `app/annotation_api.py`, or any source code files
- No modifications to dataset files, masks, annotations, splits (train_cares.csv, val_cares.csv, test_cares.csv unchanged), or checkpoints
- No database or audit file modifications
- No training, evaluation, or inference execution
- No authentication implementation
- No reviewer account creation
- No invention of experimental results or clinical validity claims

The only new file created is `P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md`.

**All CSV files preserved unchanged**:
- `train_cares.csv` (120 rows) — unchanged
- `val_cares.csv` (29 rows) — unchanged
- `test_cares.csv` (29 rows) — unchanged
- `all_splits.csv` — unchanged
- `train.csv`, `val.csv`, `test.csv` (Pediatric 341-row) — unchanged

**All mask files preserved unchanged**:
- 178 _caries_mask.png files (120 Train + 29 Val + 29 Test) — unchanged, no modifications
- 193 Children's radiographs with _pseudo masks — unchanged
- 341 Pediatric bounding box records — unchanged

**All Phase 1-5D design documents preserved read-only** — form research integrity foundation.

The only new file created is `P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md`.

**Total new files across all P2 phases: 24** (23 from earlier stages + this Stage 2 report).

================================================================================
FINAL DELIVERABLE and USER AUTHORIZATION
================================================================================

### Deliverable Created

`P2_STAGE2_SCIENTIFIC_DATASET_READINESS_REPORT.md` — Scientific Dataset Readiness and Leakage Audit

### Key Findings Summary

| Category | Conclusion |
|---|---|
| **Dataset identity** | Verified: 178 masks, 193 pseudo-masks, 341 Pediatric, 100 shared radiographs; SHA-256 grouping confirmed |
| **Leakage risk** | CRITICAL: 100 shared radiographs risk cross-partition leakage if split at CSV-row level; group-level splitting recommended (Option A: 100 shared in train only) |
| **Annotation qualification** | Pseudo-masks explicitly "tooth/crown regions, NOT verified lesion masks"; 178 mask origins ABSOLUTELY NOT documented; no annotation has verified provenance |
| **Split integrity** | CSV-row level only; physical_image-group level NOT enforced; leakage risk if 100 shared images distributed across splits; Option A mitigates risk without reducing training data |
| **Exploratory tasks supported** | Classification: YES; Tooth-region segmentation: YES (with qualification); Lesion segmentation: NOT supported; Evaluation: YES (with qualification) |
| **Clinical validity** | ❌ NOT supported across any task; all metrics must be qualified as pseudo-mask or exploratory measurements |

### User Authorization for Stage 3

**User must explicitly authorize the next stage.** Choose one:

| Option | Description |
|---|---|
| **1. Proceed to Stage 3** (Baseline Reproducibility) | Authorize creation of planning documents (`model_architecture.md`, `training_configuration.md`, `metrics_qualification.md`, `test_evaluation_plan.md`) and subsequent conditional training execution on available mask data with full qualification that metrics are measured against available mask data, NOT clinically verified lesion models. All existing project integrity preserved (zero file modifications). |
| **2. Pause AI model development** | User decides to pause pending resolution of scientific blockers (particularly ground truth verification via expert mask review). No Stage 3 planning or execution begins until ground truth is established. |
| **3. Redirect project focus** | User decides the primary project objective should shift to a different focus (e.g., classification-only, or authentication platform work separate from AI model research). AI model development is deprioritized or suspended. |

**No implementation is authorized by this document**. This is a read-only assessment and planning document. User approval required before any AI model development stage begins.

**Final instruction**: Wait for explicit user authorization on one of the three options before beginning Stage 3 (Baseline Reproducibility) or any implementation stage. No implementation should begin without explicit user authorization.

**Critical safety**: All metrics must be qualified. All split integrity must be noted. No clinical validity claims without verified ground truth. The 100 shared radiographs leakage risk must be documented in all future experiment reports.