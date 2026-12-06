P2 PHASE 5 — EXPERT-REVIEWED GROUND-TRUTH DATASET EXECUTION READINESS DESIGN
================================================================================

DESIGN AND READINESS ASSESSMENT ONLY — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE CONFIRMATION
================================================================================
- Read-only inspection and new design document only
- No modification to existing source code, datasets, CSVs, manifests, or splits
- No creation, editing, or deletion of annotations or masks
- No change to checkpoints or model files
- No training, evaluation, or inference execution
- No clinician contacts or external organizational engagement
- No dependency installation
- No workflow implementation
- No training authorization
- All design decisions labeled: Evidence-backed / Proposed / Requires expert/user approval

================================================================================
1. READ AND RECONCILE EXISTING EVIDENCE
================================================================================

1.1 P2 Phase 1–4C Summary (Evidence Baseline)
--------------------------------------------------------------------------------
| Phase | Key Finding | Status |
|---|---|---|
| Phase 1 | Training pipeline structurally sound; splits integrity-verified (0 SHA-256 overlap 
  between Train/Val/Test); zero masks clinically verified | PARTIALLY VERIFIED |
| Phase 2 | 178 _caries_mask.png files inventoried (120 Train + 29 Val + 29 Test); 0/178 maps 
  to manifest or pseudo masks by SHA-256; no row-level mapping | NOT VERIFIED |
| Phase 3 | Existing ground truth NOT established — new expert-reviewed dataset REQUIRED | CONFIRMED |
| Phase 4A | Corrected eligibility matrix; confirmed_negative path added; exact uncertainty- 
  mask semantics; dual-reviewer QA protocol | DESIGN CORRECTIONS |
| Phase 4B | Same 100 images VERIFIED across Children's↔Pediatric by SHA-256; 341-row manifest 
  also shares the 100 physical radiographs | VERIFIED |
| Phase 4C | All THREE structures (Children's, Pediatric, 341-row manifest) PROVEN to contain 
  the SAME 100 physical radiographs; zero cross-dataset leakage | FULLY VERIFIED |

1.2 CLINICAL_ANNOTATION_PROTOCOL.md Evidence
--------------------------------------------------------------------------------
Key provisions (not yet operationally implemented):
- Lesion polygon tracing: "Trace the visible demineralization/radiolucent cavitation 
  boundary... Draw a polygon with label: `caries_lesion_polygon` inside this region"
- Negative controls: "27 radiographs have confirmed absence of caries. Their ground-truth 
  masks must remain empty (all background pixels = 0)"
- Uncertain margins: "Trace only the high-confidence demineralized cavitation center. 
  Add flag `"uncertain_margin": true` in the polygon properties"
- Dual-reviewer QA: "20% of cases must be independently verified by a second dental reviewer"
- Mask format: "binary `{0, 1}` or uint8 `{0, 255}`"
- Dimensions: "must match the original radiograph exactly (e.g. 2000x942)"
- Area limit: "masks > 5% of total radiograph area will be automatically flagged as 
  suspicious whole-tooth pseudo-masks"
- Important limitation: "Do not use the merged binary mask as fully confirmed ground truth 
  for lesion-segmentation model training. The uncertain region inflates the foreground area 
  and may mislead the model"

1.3 Dataset Audit Evidence (DATASET_AUDIT.md)
--------------------------------------------------------------------------------
- 3,187 total image files across all directories (1,208 PNG, 1,979 JPG)
- 2,400 unique images by MD5 hash (787 files are cross-split or cross-folder duplicates)
- Children's dataset: 193 radiographs (70 Train + 30 Test + 93 Supplemental)
- Pediatric dataset: 100 images (70 Train + 30 Test)
- 100 shared physical radiographs between Children's and Pediatric (100/100 SHA-256 match)
- Children's Test Set Contamination: 28/30 test images are duplicates of train images 
  (93.3% leakage) — but this is within-dataset split leakage
- No severity labels exist anywhere (ICDAS 1–6, D1–D4, C1–C4, mild/moderate/severe)
- Severity: NO — no numerical scales, depth metrics, or clinical grade tags exist

1.4 Current Annotation Workspace Structure
--------------------------------------------------------------------------------
- `annotation_workspace/candidate_caries_manifest.csv`: 341 rows (314 dental_caries + 27 
  negative_control); all 314 dental_cares have blank pixel_mask_path
- `annotation_workspace/labelme_review_workspace/`: 73 images with annotations, but 
  only `caries_candidate_bbox` rectangles; NO `caries_lesion_polygon` shapes actually 
  traced (protocol "GUIDE ONLY" not followed)
- `annotation_workspace/review_audit/test_candidate_001_audit.jsonl`: 1 event with 
  reviewer_id="dentist_01", reviewer_display_name="Dr. Smith", decision="confirmed_lesion" 
  — but STANDALONE TEST EVENT, not from production API; API's get_reviewer_id_from_context() 
  returns "unknown"
- `annotation_workspace/manual_annotation_backups/batch1_20261203_130739/`: 5 JSON files 
  with same format as labelme reviews (only candidate bboxes)
- `annotation_workspace/verified_masks/`: EMPTY directory (no files)
- `annotation_workspace/CLINICAL_ANNOTATION_PROTOCOL.md`: protocol documentation
- `splits/`: train.csv (141 rows), val.csv (86 rows), test.csv (114 rows) — 341-row 
  splits; splits/all_splits.csv (193-row)

1.4 P4 Approach A Design and Verification Report
--------------------------------------------------------------------------------
- Approach A: masked BCE-only loss (masked_bce_with_logits_loss(logits, target, valid))
- Contract: per-image loss = sum(valid * pixelwise_bce) / sum(valid)
- If sum(valid) == 0 for every image in batch: raise ValueError, skip batch
- Enforcement in code: valid_mask computed as (uncertain_mask == 0)
- Dataset loading (get_dataloaders): eligibility filtering only for TRAIN split
- Three checks: pseudo-mask exclusion, uncertain mask existence, valid mask values
- If n_eligible == 0: ValueError raised before DataLoader construction
- Critical gap: 341-row manifest blank pixel_mask_path for all 314 dental_cares; 
  Approach A requires uncertain_mask.png which doesn't exist per manifest spec
- Structural mismatch: pixel_mask_path blank vs uncertain_mask.png requirement

================================================================================
2. GROUND-TRUTH DATASET CREATION WORKFLOW
================================================================================

2.1 Source Radiograph Selection and Canonical Physical-Image Identity
--------------------------------------------------------------------------------
STEP 1: Build canonical physical_image_groups from SHA-256 hashing
- Compute SHA-256 of every raw radiograph file in Dental dataset/
- Group by exact SHA-256 equality → physical_image_id
- Each unique SHA-256 = one physical_image_id
- 100 physical images confirmed shared between Children's and Pediatric datasets
- 341 manifest rows reference these same 100 physical images (with 55 multi-annotation 
  groups = 341 rows / 100 unique images ≈ 3.4 candidates per source image)

STEP 2: Assign each physical_image_group to exactly one partition (Train/Val/Test)
- Physical-image-group-level splitting (NOT CSV-row level)
- 100 shared images kept atomic (same partition across all datasets)
- Split assignments recorded in canonical registry

STEP 3: Eligibility and exclusion criteria applied per partition
- Per Section 5 (Eligibility Rules)

2.2 Image Eligibility and Exclusion Criteria
--------------------------------------------------------------------------------
IMAGE ELIGIBILITY CHECKLIST (applied to each physical_image_group):

| Check | Pass Condition | Fail Action |
|---|---|---|
| Physical image identity | SHA-256 group established; one partition assignment | INELIGIBLE if group cannot be assigned |
| Source-image mapping | Image path → radiograph resolvable (via absolute path) | INELIGIBLE; reason="unresolvable_path" |
| Annotation provenance | Expert lesion polygon documented OR confirmed-negative documented | INELIGIBLE; reason="missing_provenance" |
| Reviewer decision authenticated | reviewer_id ≠ "unknown" (authenticated) | INELIGIBLE; reason="unauthenticated_reviewer" |
| Lesion annotation valid | Lesion polygon (caries_lesion_polygon) drawn OR empty mask for 
  confirmed_negative | INELIGIBLE; reason="missing_lesion_annotation" |
| Uncertainty mask exists | {physical_image_id}_uncertain_mask.png on filesystem | INELIGIBLE; reason="missing_uncertain_mask" |
| Uncertainty mask valid | Pixel values ∈ {0, 255}; n_valid_pixels > 0 | INELIGIBLE; reason="invalid_uncertain_mask" |
| QC and adjudication passed | 20% dual-reviewer QA passed OR adjudication complete | INELIGIBLE; reason="qa_not_passed" |

2.3 Clinically Authenticated Reviewer Onboarding
--------------------------------------------------------------------------------
REQUIRED INFRASTRUCTURE (not yet implemented):
- Qualified dental expert registration with unique, verified reviewer_id
- Reviewer credentials verified via deployed authentication middleware (OUT OF SCOPE 
  for this design — requires user approval and external implementation)
- Reviewer ID format: "dentist_N" where N is unique identifier (replaces "unknown")
- Onboarding steps:
  a) Submit proof of dental credentials (DDS/DMD or equivalent in pediatric dentistry)
  b) Authentication middleware integration (user approval required)
  c) Assigned unique reviewer_id (not "unknown")
  d) Reviewer permissions assigned (positive review, negative review, uncertain, 
     requires_expert_review, adjudicator)
- The current `reviewer_id="unknown"` placeholder MUST NOT qualify as clinical 
  authentication. This is a development-mode limitation per annotation_api.py disclaimer.

2.4 Positive Caries-Lesion Annotation
--------------------------------------------------------------------------------
STEP 1: Expert reviews raw radiograph (physical_image_group level)
- Uses LabelMe or CVAT software
- Views source radiograph at original resolution (2000×942 pixels)

STEP 2: Trace lesion polygon
- Label: `caries_lesion_polygon`
- Trace exact visible demineralization/radiolucent cavitation boundary
- Do NOT trace entire anatomical tooth crown
- Do NOT include normal pulp chambers, healthy enamel, or alveolar bone
- Do NOT label restored margins unless secondary recurrent caries is clearly visible
- Do NOT use pseudo-masks or tooth-crown masks as lesion masks

STEP 3: Optional uncertain margin flag
- For ambiguous boundaries: trace high-confidence center, add 
  `"uncertain_margin": true` in polygon properties
- Does NOT establish uncertain pixels as clinically confirmed lesions
- Uncertain pixels excluded from supervision (valid_mask = uncertain_mask == 0)

STEP 4: Record reviewer decision
- decision: "confirmed_lesion"
- reviewer_id: authenticated expert identifier (not "unknown")
- reviewer_display_name: expert's name
- timestamp_utc: UTC timestamp
- evidence_reference: optional (study ID, clinical findings, etc.)
- annotation_version: incremental (v1, v2, ...) for corrections

STEP 5: Generate uncertainty mask (if Approach A training planned)
- File name: {physical_image_id}_uncertain_mask.png
- Dimensions: must match source radiograph exactly (2000×942)
- Pixel values: {0, 255} only
- Pixel value 0 = "certain/valid" — may supervise lesion training
- Pixel value 255 = "uncertain/ignored" — excluded from supervision
- valid_mask = (uncertain_mask == 0) — exactly 1 where certain, 0 where uncertain
- n_valid_pixels = count(uncertain_mask == 0)
- If n_valid_pixels == 0: entire batch skipped (per train_one_epoch design)
- File stored alongside source radiograph or in dedicated uncertainty mask directory

2.5 Confirmed-Negative Review and Documentation
--------------------------------------------------------------------------------
STEP 1: Expert reviews raw radiograph for absence of caries
- Examines radiograph for any demineralization/cavitation evidence
- Particularly checks: interproximal areas, cervical regions, restorative margins

STEP 2: Record negative decision
- decision: "confirmed_negative"
- reviewer_id: authenticated expert identifier (not "unknown")
- reviewer_display_name: expert's name
- timestamp_utc: UTC timestamp
- evidence_reference: optional
- annotation_version: v1

STEP 2: Lesion mask documentation
- Lesion mask: ALL ZEROS (empty mask) — dimensions match radiograph (2000×942)
- This is a LEGITIMATE EMPTY MASK, NOT a missing mask
- Critical: "A missing mask must never be interpreted as a confirmed-negative empty mask"
- If uncertain mask exists: must have valid semantics (pixel values {0, 255})
- If uncertain mask missing: sample INELIGIBLE for training (not interpretable as 
  confirmed-negative); flag "missing_uncertain_mask"

STEP 3: Training contribution
- Negative class sample; lesion mask = all zeros
- Model learns to output background for negative cases
- valid_mask for negative samples: all ones (all pixels may supervise, target = 0)
- Or: valid_mask = (uncertain_mask == 0) if uncertain mask exists

2.6 Uncertain-Region Annotation and Uncertainty-Mask Creation
--------------------------------------------------------------------------------
STEP 1: Expert annotates uncertain boundaries
- For interproximal overlap or cervical burnout where boundary is ambiguous:
  - Trace only the high-confidence demineralized cavitation center
  - Add flag `"uncertain_margin": true` in polygon properties
  - Do NOT label the entire ambiguous region

STEP 2: Generate uncertainty mask from annotation
- uncertainty_mask.png generated from the annotation process
- Pixel values: {0, 255} only
- Pixel value 0 = "certain/valid" — supervisable region
- Pixel value 255 = "uncertain/ignored" — excluded from supervision
- valid_mask = (uncertain_mask == 0) — 1 where certain, 0 where uncertain
- n_valid_pixels = count(uncertain_mask == 0)
- Dimensions: must match source radiograph (2000×942)

STEP 2 Alternative: If no uncertain regions exist
- uncertainty_mask.png still required for Approach A eligibility
- Can be generated as all-0 mask (all pixels certain) or all-255 mask (all pixels uncertain)
- But: all-255 → n_valid_pixels = 0 → batch skipped; not useful for training
- Recommended: all-0 mask if no uncertain regions exist (n_valid_pixels = total_pixels)

STEP 3: Validation
- Verify dimensions match source radiograph exactly
- Verify pixel values ∈ {0, 255} only
- Verify alignment with lesion polygon and source radiograph

2.7 Annotation QC and Validation
--------------------------------------------------------------------------------
QC CHECKLIST per annotated sample:

| Check | Requirement | Action if Fail |
|---|---|---|
| Lesion polygon valid | Non-zero area; within radiograph boundaries | Re-trace polygon |
| Uncertainty mask dimensions | Matches radiograph (2000×942) | Re-generate mask |
| Uncertainty mask values | Only 0 and 255 per pixel | Re-generate mask |
| n_valid_pixels > 0 | At least some supervisable pixels | Track; if 0, batch skipped |
| Reviewer ID authenticated | ≠ "unknown" | Re-submit with authenticated ID |
| Decision recorded | Not pending_review/requires_expert_review | Complete review decision |
| Annotation version | Incremented for corrections | Update registry |

QC AUTOMATION (software):
- Dimension check: automatic via file metadata
- Pixel value check: automatic via script (verify ∉ {0, 255})
- n_valid_pixels calculation: automatic
- Dimension mismatch flag: automatic

QC HUMAN VERIFICATION (required):
- Visual inspection of lesion polygon alignment
- Review of uncertain margin flags
- Confirmation that decision matches observed radiograph features

2.8 Independent Dual-Review QA for 20% Sample
--------------------------------------------------------------------------------
PROTOCOL (per CLINICAL_ANNOTATION_PROTOCOL.md §4):

2.8.1 Sample Selection
- After initial expert review, flag 20% of physical_image_groups for second-reviewer QA
- STRATIFIED sampling by:
  a) Class: confirmed_lesion / confirmed_negative / uncertain proportions
  b) Source dataset: Children's / Pediatric proportions
  c) Lesion area: small / medium / large (by polygon area)
  d) Boundary ambiguity: flagged by initial reviewer
- SEED: deterministic pseudorandom with seed = physical_image_id (reproducible)
- NOT simple random sample — ensures class representation

2.8.2 Reviewer Blindness
- Reviewer 2 is blind to Reviewer 1's decision during evaluation
- After both decisions recorded, comparisons made in adjudication phase
- Reviewer 2 provides: decision, lesion polygon (if applicable), uncertain_mask 
  (if applicable), review_reason

2.8.3 Agreement Measures
- Segmentation agreement: Dice coefficient between the two lesion masks/polygons
  (computed by software after polygon rasterization)
- Decision agreement: exact match (both confirmed_lesion, both confirmed_negative, 
  both uncertain, etc.) OR partial agreement (e.g., one confirmed_lesion, one uncertain)
- Pre-defined thresholds: REQUIRES qualified dental expert approval (not invented in design)
  - Dice ≥ 0.70 OR exact decision match → sample accepted with both reviewer_ids
  - Dice < 0.70 AND no exact decision → escalate to adjudication

2.8.4 Adjudication Process
- Step 1: Second reviewer evaluates same physical_image_group independently
- Step 2: Compare decisions and masks
- Step 3: If agreement (Dice ≥ threshold OR exact decision match): 
  sample accepted with both reviewer_ids recorded
- Step 4: If disagreement: third expert reviewer (adjudicator) evaluates same 
  physical_image_group
- Step 5: Adjudicator's decision is final; all three reviewer_ids recorded
- Step 6: If even adjudicator cannot resolve: sample flagged 
  "requires_expert_review" indefinitely; tracked in audit; not included in 
  training until resolved

2.8.5 Below-Threshold Outcome
- Sample may NOT be included in training or evaluation until QA passed or 
  adjudication complete
- Sample enters "pending_QA" state; eligible for second-reviewer QA but not for 
  training until QA passed
- Tracked: n_samples_pending_QA, n_samples_adjudicated, n_adjudication_failures

2.9 Final Dataset Approval
--------------------------------------------------------------------------------
FINAL APPROVAL GATE: All of the following must be true:
- Every sample has authenticated reviewer_id (≠ "unknown")
- Every eligible sample has lesion polygon (confirmed_lesion) or confirmed-negative 
  empty mask (confirmed_negative)
- Every eligible sample has valid uncertainty mask ({physical_image_id}_uncertain_mask.png 
  with pixel values {0, 255})
- 20% dual-reviewer QA passed (or adjudication complete for all flagged samples)
- Leakage-safe splits verified (0 SHA-256 overlap between partitions)
- Canonical registry complete with physical_image_groups, split assignments, 
  reviewer decisions, annotation versions
- Missing/unresolvable samples documented and excluded (not silently treated)
- Final approval recorded in audit event with approved_by (authenticated reviewer_id), 
  approved_at (timestamp), and decision_summary

================================================================================
3. REVIEWER AUTHENTICATION AND AUDIT REQUIREMENTS
================================================================================

3.1 Reviewer Identity Authentication
--------------------------------------------------------------------------------
CURRENT STATUS: `reviewer_id="unknown"` — development-mode placeholder, NOT clinical 
authentication (annotation_api.py disclaimer: "In this project there is no deployed 
authentication infrastructure")

REQUIRED INFRASTRUCTURE FOR CLINICAL AUTHENTICATION:
- Deployed authentication middleware (e.g., OAuth2, LDAP, SAML integration with 
  institutional identity provider)
- Each qualified dental expert assigned unique reviewer_id (format: "dentist_N" where 
  N is system-generated or expert-chosen within namespace)
- reviewer_id tied to verified credentials (DDS/DMD or equivalent in pediatric dentistry)
- Session-based authentication for API calls (POST /annotation/{uid}/review)
- Audit events include: reviewer_id, reviewer_display_name, timestamp_utc, 
  previous_decision, new_decision, evidence_reference, revision_number

3.2 Reviewer Credentials and Permissions Management
--------------------------------------------------------------------------------
- CRUD operations on reviewer records: managed by authentication middleware, NOT by 
  this design
- Reviewer permissions: 
  * positive_review: can assign confirmed_lesion
  * negative_review: can assign confirmed_negative
  * uncertain_flag: can assign uncertain
  * adjudicator: can override/resolve disagreements
- Permission revocation: if credentials expire or are invalidated
- Concurrent review handling: authentication middleware prevents identity spoofing

3.3 Reviewer Identity, Timestamp, Decision, and Annotation Version Recording
--------------------------------------------------------------------------------
Each review event records:
- event_id: UUID (e.g., "6479134a-1192-4298-b89f-f2eb6ab512c5")
- uid: physical_image_id or manifest image_id
- reviewer_id: authenticated identifier (not "unknown")
- reviewer_display_name: expert's name
- timestamp_utc: ISO 8601 UTC timestamp
- previous_decision: prior state, or null if initial review
- new_decision: one of {pending_review, confirmed_lesion, confirmed_negative, 
  uncertain, requires_expert_review}
- review_reason: free-text rationale from reviewer
- evidence_reference: optional (study ID, clinical findings, radiographic findings)
- revision_number: incremented for corrections (starts at 1)
- annotation_version: incremental (v1, v2, ...) for annotation corrections

3.4 Audit Event Workflow
--------------------------------------------------------------------------------
- Initial review (pending_review → confirmed_lesion/confirmed_negative/uncertain/ 
  requires_expert_review): JSONL event appended via atomic write (temp file + os.replace)
- Correction/state transition: new event with incremented revision_number; previous 
  events retained (append-only history)
- Adjudication: new event with adjudicator's decision; all prior events retained
- Query: _read_audit_history(uid) → reads all events for physical_image_id in 
  chronological order
- _get_latest_decision(uid) → returns latest event or None
- Disclaimer: events retained even when reviewer_id="unknown"; but clinical 
  authentication not established

3.5 Concurrent Review Submissions Safely
--------------------------------------------------------------------------------
- _append_audit_event() design: "Write to temp file first, then rename (atomic on 
  most filesystems) via os.replace()"
- os.replace() is atomic on POSIX systems; less guaranteed on Windows
- Append-mode "a" in open() means multiple writes append to same file (JSONL)
- Design note: "Protects against concurrent writes by design (append-only, last-write- 
  wins with audit preservation)"
- However: without authenticated reviewer identity, cannot distinguish who wrote what
- With authenticated reviewer_id: can distinguish reviewers; last-write-wins with 
  audit trail preserving all versions

================================================================================
4. ANNOTATION AND UNCERTAINTY-MASK SPECIFICATIONS
================================================================================

4.1 Annotation Labels and Polygon Format
--------------------------------------------------------------------------------
ANNOTATION SOFTWARE: LabelMe (v5.2.1) or CVAT

REQUIRED LABELS per physical_image_group:
1. `caries_lesion_polygon`: 
   - Label name: "caries_lesion_polygon"
   - Shape type: "polygon"
   - Points: list of [x, y] coordinates (pixel space, 0-2000 x 0-942)
   - Description: "GUIDE ONLY: Trace the visible radiolucent cavitation polygon 
     within the caries_candidate_bbox as 'caries_lesion_polygon'."
   - Polygon must be closed (first point = last point)
   - Must have non-zero area
   - Must be within radiograph boundaries

2. Optional: `uncertain_margin` flag
   - Boolean flag attached to lesion polygon
   - `"uncertain_margin": true` if boundary was ambiguous
   - Does NOT establish uncertain pixels as clinically confirmed

3. NOT ALLOWED:
   - `caries_candidate_bbox` as lesion ground truth (only as annotation guide)
   - Pseudo-mask masks as lesion masks
   - Whole-tooth crown masks as lesion masks (area > 5% radiograph → flagged as suspicious)

4.2 Binary Lesion-Mask Encoding
--------------------------------------------------------------------------------
- Format: uint8 PNG (2000×942 pixels, matching source radiograph dimensions)
- Pixel values: {0, 255} only
- Lesion mask: 1 where lesion present, 0 where background
- Encoding: cv2.imwrite() with PNG format (lossless)
- Storage: alongside source radiograph or in dedicated annotations directory

4.3 Uncertainty-Mask Encoding and Meaning
--------------------------------------------------------------------------------
- Format: uint8 PNG (2000×942 pixels, matching source radiograph dimensions)
- Pixel values: {0, 255} ONLY — any other value makes sample INELIGIBLE
- Pixel value 0 = "certain/valid": pixel may supervise lesion training
- Pixel value 255 = "uncertain/ignored": pixel excluded from supervision
- Exact formula: valid_mask = (uncertain_mask == 0)
- n_valid_pixels = count(uncertain_mask == 0)
- Alignment: pixel-for-pixel with source radiograph and lesion polygon
- Required dimensions: must match source radiograph exactly (2000×942)
- Missing mask: INELIGIBLE for training (reason="missing_uncertain_mask")
- Malformed mask (values ∉ {0, 255}): INELIGIBLE (reason="invalid_uncertain_mask")
- All-0 mask: n_valid_pixels = total_pixels (1,880,800 for 2000×942) — valid but 
  may result in batch skipping if all batches have n_valid_pixels == 0 (unlikely)
- All-255 mask: n_valid_pixels = 0 → batch skipped entirely; not useful for training

4.4 Uncertain Region Exclusion from Training and Evaluation
--------------------------------------------------------------------------------
- Pixels where uncertain_mask == 1 (value 255) are EXCLUDED from supervision
- valid_mask = (uncertain_mask == 0) — 1 where certain, 0 where uncertain
- Loss normalization: sum(valid * pixelwise_bce) / sum(valid) 
  (Approach A masked BCE loss)
- If n_valid_pixels == 0 for a batch: batch skipped entirely; no optimizer step
- If n_valid_pixels > 0: loss computed and backpropagated
- Same rule applies to BOTH training and evaluation (per evaluate_one_epoch design)

4.5 Entirely Uncertain Image
--------------------------------------------------------------------------------
- uncertainty_mask has value 255 for every pixel
- n_valid_pixels = 0
- Batch skipped entirely; no optimizer step (per train_one_epoch line 198-216)
- Sample tracked: n_batches_skipped_all_uncertain++
- Does NOT count as a valid training step
- Sample requires re-annotation or adjudication

4.6 Empty Mask vs Missing Mask Distinction
--------------------------------------------------------------------------------
| Distinction | Empty Mask | Missing Mask |
|---|---|---|
| Definition | Lesion mask exists; all pixels = 0 | Uncertainty mask file not on filesystem |
| Confirmed-negative | Valid — expert confirmed absence of caries | INELIGIBLE (cannot interpret as confirmed-negative) |
| Training eligibility | Eligible (negative class sample) | INELIGIBLE (reason="missing_uncertain_mask") |
| Approach A masked BCE | valid_mask = all ones (or mask-dependent) | INELIGIBLE |
| Audit logging | Documented as confirmed_negative with empty mask | Documented as missing_uncertain_mask |
| Critical rule | "A missing mask must never be interpreted as a confirmed-negative empty mask" | Must flag and exclude |

4.7 QC Previews and Annotation Versioning
--------------------------------------------------------------------------------
- QC preview: generated image overlay showing radiograph + lesion polygon + uncertainty mask
- Version storage: annotation_version field in registry (v1, v2, ...)
- Correction workflow: 
  a) Expert modifies annotation → annotation_version incremented (v1 → v2)
  b) New audit event with revision_number incremented
  c) Previous versions retained in audit history (append-only)
  d) Final version approved for dataset inclusion

================================================================================
5. 178-MASK QUARANTINE INVESTIGATION
================================================================================

5.1 Quarantine Protocol (Current Status)
--------------------------------------------------------------------------------
ACTION: Preserve all 178 _caries_mask.png files unchanged.
DIRECTORY: Dental dataset/caries_masks/{Train,Val,Test}/ (120 Train + 29 Val + 29 Test)
RULE: Do NOT associate with radiographs using guessed filenames.

5.2 Investigation Tiers for Each of 178 Masks
--------------------------------------------------------------------------------
TIER 0 (Unmapped — default state):
- Mask file exists in caries_masks/ directory
- No documented mapping to physical_image_id
- No annotation provenance
- Classification: UNMAPPED
- Action: Keep file in quarantine; DO NOT use for training
- Evidence required for upgrade: none (remains unmapped unless expert review provides mapping)

TIER 1 (Filename candidate):
- Mask basename matches pattern (e.g., cate1_0000_caries_mask.png)
- No SHA-256 identity confirmed with source radiograph
- Classification: FILENAME_CANDIDATE (unreliable)
- Action: Keep file in quarantine; DO NOT use for training
- Evidence required for upgrade: SHA-256 identity with source radiograph

TIER 2 (SHA-256 to source radiograph):
- Mask SHA-256 matches raw radiograph SHA-256
- Physical identity established: same file = same radiograph
- BUT: mask provenance NOT established; mask may not be correct lesion annotation
- Classification: SHARED_SOURCE (physical identity established, mask provenance unverified)
- Action: Map to physical_image_id in canonical registry; STILL requires expert 
  annotation review before training use
- Evidence required for upgrade: expert-traced lesion polygon + reviewer decision

TIER 3 (Expert-verified lesion mask):
- Mask documented as expert-traced caries_lesion_polygon
- Reviewer decision = confirmed_lesion with authenticated reviewer_id (≠ "unknown")
- Uncertainty mask exists with valid values (pixel values {0, 255})
- Classification: VERIFIED LESION MASK
- Action: Eligible for training if all other eligibility checks pass (Section 5)
- Evidence required: full annotation record + reviewer decision + uncertainty mask

5.3 Mask Acceptance/Rejection/Unmapped Decisions
--------------------------------------------------------------------------------
| Decision | Condition | Action |
|---|---|---|
| Accept for training | Tier 3 + all eligibility checks pass (lesion polygon, uncertain mask, 
  authenticated reviewer_id ≠ "unknown") | Include in eligible training batch |
| Reject for training | Any eligibility check fails (missing uncertain mask, invalid values, 
  reviewer_id="unknown", missing lesion polygon, invalid uncertain mask values) | Track exclusion reason; sample excluded from batch |
| Remain unmapped | Tier 0 or Tier 1 (no established identity/provenance) | Keep file in quarantine; 
  document as unmapped; DO NOT include in training regardless of filename or existence |

5.4 Preservation During Investigation
--------------------------------------------------------------------------------
- All 178 files preserved with original names, paths, and content
- No mask files renamed, moved, or deleted
- New registry entries reference original paths without modifying files
- Audit log tracks: which masks received which tier classification, by whom, when
- Final determination of mask eligibility requires qualified dental expert review

================================================================================
6. DATASET AND SPLIT STRATEGY
================================================================================

6.1 Canonical Physical-Image Grouping
--------------------------------------------------------------------------------
- Physical_image_id: SHA-256 hash of source radiograph (hex string)
- source_datasets: array of datasets where this image appears 
  (e.g., ["Children's dental caries segmentation", "Pediatric dental disease detection", 
   "341-row manifest"])
- source_paths: array of original file paths in each dataset
- splits: array with EXACTLY ONE element: ["Train"], ["Val"], or ["Test"]
- n_annotations: number of expert annotations recorded (0 until expert review)
- n_reviewer_decisions: number of reviewer decisions recorded (0 until reviewed)
- review_status: latest review state ("pending_review", "confirmed_lesion", etc.)
- last_reviewer_id: authenticated expert identifier (or "unreviewed")
- last_review_timestamp: UTC timestamp of last review

6.2 Leakage-Safe Train/Validation/Test Assignment
--------------------------------------------------------------------------------
ASSIGNMENT PROTOCOL:
1. Build physical_image_groups from SHA-256 hashing of all raw radiograph files
2. Ensure 100 shared groups stay together (assigned to same partition)
3. Assign each group to exactly one partition: Train, Val, or Test
4. All CSV rows, mask files, and annotations referencing images in that group 
   are routed to that partition

SPLIT COUNTS (based on 100 shared physical images + 341 manifest rows + 193 Children's 
structure):
- The 100 shared physical images are distributed across partitions based on the 
  partitioning algorithm (round-robin or optimization to match desired ratios)
- Desired ratios (from original design): Train ≈ 135, Val ≈ 29, Test ≈ 29 (per 193-row 
  structure, but adjusted for 100 unique physical images)
- Actual split assignments depend on the partitioning algorithm; what matters is that:
  a) No physical_image_group appears in >1 partition
  b) The 100 shared images are atomic (all in same partition)
  c) 341 manifest rows respect the physical_image_group assignments

6.3 Eligibility Checks Applied Consistently to All Three Partitions
--------------------------------------------------------------------------------
ELIGIBILITY CHECKLIST (applied to each physical_image_group in EACH partition):

| Check | Applied to Train | Applied to Val | Applied to Test |
|---|---|---|---|
| Physical image identity | YES | YES | YES |
| Source-image mapping | YES | YES | YES |
| Annotation provenance | YES | YES | YES |
| Reviewer decision authenticated | YES | YES | YES |
| Lesion annotation valid | YES | YES | YES |
| Uncertainty mask exists | YES | YES | YES |
| Uncertainty mask valid semantics | YES | YES | YES |
| QC and adjudication passed | YES | YES | YES |

NOTE: Per the original design decision (and user confirmation), eligibility filtering 
is applied to TRAIN split ONLY in the existing pipeline code. However, the CORRECTED 
design (Phase 4A) specifies that ONE CONSISTENT ground-truth eligibility contract 
should apply to TRAIN, VAL, and TEST. This design document proposes the consistent 
contract (all 7 checks apply to all partitions), but acknowledges that the existing 
pipeline code may apply filtering only to Train. The consistent contract is the 
design target.

6.4 Confirmed-Positive and Confirmed-Negative Handling
--------------------------------------------------------------------------------
CONFIRMED POSITIVE SAMPLES (in any partition):
- decision = confirmed_lesion
- reviewer_id authenticated (≠ "unknown")
- lesion polygon (caries_lesion_polygon) exists
- uncertainty mask {physical_image_id}_uncertain_mask.png exists with valid semantics
- valid_mask = (uncertain_mask == 0) for Approach A masked BCE
- Training contribution: positive class; model learns lesion segmentation

CONFIRMED NEGATIVE SAMPLES (in any partition):
- decision = confirmed_negative
- reviewer_id authenticated (≠ "unknown")
- No lesion polygon drawn (or lesion_polygon with 0 foreground pixels)
- Lesion mask: legitimately empty (all pixels 0), dimensions match radiograph
- Uncertainty mask: may exist or may be flagged "missing_uncertain_mask" 
  (but: if missing, INELIGIBLE — cannot interpret as confirmed-negative)
- Training contribution: negative class sample; model learns background discrimination

6.5 Exclusion of Invalid/Unapproved Annotations
--------------------------------------------------------------------------------
EXCLUDED from all partitions (tracked by exclusion reason):
- Missing uncertainty mask: reason="missing_uncertain_mask"
- Invalid uncertainty mask (values ∉ {0, 255}): reason="invalid_uncertain_mask"
- Missing lesion polygon (only candidate bbox): reason="missing_lesion_annotation"
- Unauthenticated reviewer: reason="unauthenticated_reviewer" (reviewer_id="unknown")
- Pending review state: reason="pending_review" (must be reviewed first)
- Requires expert review: reason="requires_expert_review" (pending expert assessment)
- Unresolved physical-image identity: reason="unresolved_identity"
- Missing source-image mapping: reason="unresolvable_path"

6.6 Final Split-Level Class and Image Accounting
--------------------------------------------------------------------------------
For each split (Train/Val/Test), report:
- n_total: total physical_image_groups assigned to this split
- n_eligible: physical_image_groups passing ALL eligibility checks
- n_excluded_by_reason: count per exclusion reason
- n_confirmed_lesion: eligible positive samples
- n_confirmed_negative: eligible negative samples
- n_pending_QA: samples awaiting dual-reviewer QA/adjudication
- Leakage check: SHA-256 intersection with other partitions = ∅ (automated check)

================================================================================
7. TRAINING AUTHORIZATION GATES
================================================================================

GATE 1: Clinically Authenticated Reviewers
- EVIDENCE REQUIRED: 
  * Every eligible sample has reviewer_id ≠ "unknown" from deployed authentication 
    middleware (not development placeholder)
  * Reviewer credentials verified (DDS/DMD or equivalent in pediatric dentistry)
  * GATE STATUS: FAIL if any eligible sample has reviewer_id="unknown"
  * PASS REQUIREMENT: 100% of eligible samples have authenticated reviewer_id

GATE 2: Verified Source-Image Identity
- EVIDENCE REQUIRED:
  * Every eligible sample's physical_image_id established via SHA-256 of source radiograph
  * 100 physical-image groups confirmed across all three dataset structures
  * GATE STATUS: FAIL if any eligible sample's source image cannot be resolved
  * PASS REQUIREMENT: 100% of eligible samples have resolvable source-image identity

GATE 3: Approved Lesion Annotations
- EVIDENCE REQUIRED:
  * Every confirmed_lesion sample has lesion polygon (caries_lesion_polygon) drawn
  * Every confirmed_negative sample has legitimate empty lesion mask (all zeros)
  * Missing lesion polygon → INELIGIBLE (reason="missing_lesion_annotation")
  * Missing mask ≠ confirmed-negative (critical rule)
  * GATE STATUS: FAIL if any eligible sample lacks valid lesion annotation
  * PASS REQUIREMENT: 100% of eligible samples have valid lesion annotations

GATE 4: Confirmed-Negative Annotations
- EVIDENCE REQUIRED:
  * Every confirmed_negative sample has expert-confirmed absence of lesion
  * Empty lesion mask (all zeros) with dimensions matching radiograph
  * Uncertainty mask exists with valid semantics (or: if missing, sample INELIGIBLE, 
    not interpretable as confirmed-negative)
  * GATE STATUS: FAIL if any confirmed_negative sample lacks proper documentation
  * PASS REQUIREMENT: 100% of confirmed_negative samples properly documented

GATE 5: Valid Uncertainty Masks
- EVIDENCE REQUIRED:
  * Every eligible sample has {physical_image_id}_uncertain_mask.png on filesystem
  * Pixel values ∈ {0, 255} only (automated validation)
  * n_valid_pixels > 0 (at least some supervisable pixels; if n_valid_pixels == 0, 
    batch will be skipped but sample may still be eligible for tracking)
  * valid_mask = (uncertain_mask == 0) formula verified
  * GATE STATUS: FAIL if any eligible sample lacks valid uncertainty mask
  * PASS REQUIREMENT: 100% of eligible samples have valid uncertainty masks

GATE 6: Completed QC and Adjudication
- EVIDENCE REQUIRED:
  * 20% dual-reviewer QA passed for all flagged samples (or adjudication complete)
  * Agreement thresholds met (Dice ≥ expert-approved threshold OR exact decision match)
  * Adjudication complete for all disagreements
  * GATE STATUS: FAIL if any flagged sample lacks QA/adjudication completion
  * PASS REQUIREMENT: 100% of 20% QA sample completed and passed

GATE 7: Leakage-Safe Splits
- EVIDENCE REQUIRED:
  * SHA-256 intersection between Train/Val: ∅
  * SHA-256 intersection between Train/Test: ∅
  * SHA-256 intersection between Val/Test: ∅
  * 100 shared physical images atomic (same partition across datasets)
  * GATE STATUS: FAIL if any SHA-256 overlap detected
  * PASS REQUIREMENT: 0 SHA-256 overlaps between all partition pairs

GATE 8: Reproducible Dataset Manifest
- EVIDENCE REQUIRED:
  * Canonical registry complete with physical_image_groups, split assignments, 
    reviewer decisions, annotation versions
  * Manifest files (train.csv, val.csv, test.csv) consistent with registry
  * GATE STATUS: FAIL if registry and manifests are inconsistent
  * PASS REQUIREMENT: Registry and manifests fully consistent

GATE 9: Independent Validation Readiness
- EVIDENCE REQUIRED:
  * Validation set (val.csv) contains eligible samples only (per consistent eligibility 
    contract)
  * Test set (test.csv) contains eligible samples only (per consistent eligibility 
    contract, no eligibility filtering per original design but consistent standards)
  * GATE STATUS: FAIL if validation or test sets contain ineligible samples
  * PASS REQUIREMENT: val and test sets pass eligibility checks

GATE 10: Final Authorization
- EVIDENCE REQUIRED:
  * ALL Gates 1-9 pass
  * Final approval recorded in audit event with approved_by (authenticated reviewer_id), 
    approved_at (timestamp), decision_summary
  * User explicit approval obtained (this design's final gate)
  * GATE STATUS: FAIL if any gate fails OR user approval not obtained
  * PASS REQUIREMENT: ALL gates pass AND user explicit approval obtained

================================================================================
5. RISKS, DEPENDENCIES, AND UNRESOLVED DECISIONS
================================================================================

| Risk / Dependency | Status | Required Decision |
|---|---|---|
| Zero clinically verified masks exist | OPEN | Qualified dental expert annotation MUST precede any training; cannot bypass |
| reviewer_id="unknown" throughout | OPEN | Reviewer authentication infrastructure required before training eligibility  |
| No {unique_id}_uncertain_mask.png files exist | OPEN | Uncertainty mask creation workflow required; Approach A masked BCE cannot run |
| 178 _caries_mask.png files have no established mapping | OPEN | Quarantine until expert review completes; Tier 0/1 remain unmapped |
| 193-row Children's _pseudo masks | OPEN | Using for lesion training is misclassification; must use verified lesion masks |
| 341-row blank pixel_mask_path | OPEN | Approach A uncertain_mask requirement not met without new expert annotation |
| No source dataset documentation | OPEN | Cannot verify image origins; may require external recovery |
| Annotation had only candidate bboxes, no lesion polygons | OPEN | New expert review must trace actual lesion polygons; old bboxes NOT ground truth |
| Limited sample size (100 unique physical images) | OPEN | Does not justify weakening identity controls; must expand expert review |
| Dice acceptance threshold for QA | OPEN | REQUIRES qualified dental expert approval (not invented in design) |
| 20% QA sample selection method | OPEN | Stratified by class, source dataset, difficulty; seed based on physical_image_id |
| Adjudication process | OPEN | 3rd expert reviewer process; final decision criteria require expert approval |
| User approval for implementation | PENDING | Explicit user approval required before any gate can be activated |

================================================================================
6. AUTOMATION VS. EXPERT-DEPENDENT TASKS
================================================================================

| Task | Automation | Expert-Dependent |
|---|---|---|
| SHA-256 hash computation | Fully automatic | — |
| Physical-image grouping by SHA-256 | Fully automatic | — |
| Split assignment (physical-group level) | Fully automatic | — |
| Eligibility check execution | Fully automatic (software) | — |
| QC pixel value validation | Fully automatic (script) | — |
| n_valid_pixels calculation | Fully automatic (software) | — |
| Reviewer onboarding/authentication | — | REQUIRES expert + user approval; middleware deployment |
| Lesion polygon tracing | — | REQUIRES qualified dental expert |
| Uncertain margin flag annotation | — | REQUIRES qualified dental expert |
| Uncertainty mask generation | Partially automatic (with expert oversight) | REQUIRES expert oversight |
| Dual-reviewer QA (20% sample) | Partially automatic (sampling selection) | REQUIRES two dental experts + adjudicator if needed |
| Adjudication of disagreements | — | REQUIRES third dental expert |
| Final dataset approval | — | REQUIRES user approval + expert sign-off |
| Training execution authorization | — | REQUIRES user explicit approval |

================================================================================
7. IMPLEMENTATION PHASES WITH APPROVAL GATES
================================================================================

PHASE 1 — AUTHORIZATION & INFRASTRUCTURE SETUP (requires user approval)
- [ ] User approves Phase 5 design document
- [ ] Reviewer authentication middleware deployed and tested
- [ ] Qualified dental expert(s) identified and onboarding begun
- [ ] Uncertainty mask creation workflow designed and initialized
- [ ] Canonical registry database schema designed
- GATE 1–2 must pass before proceeding

PHASE 2 — EXPERT ANNOTATION SESSION (requires expert approval)
- [ ] Dental experts trace lesion polygons on all 100 source radiographs
- [ ] Uncertainty masks {physical_image_id}_uncertain_mask.png generated per sample
- [ ] Reviewer decisions recorded with authenticated reviewer_id
- [ ] All annotation versions and audit events recorded
- [ ] 20% dual-reviewer QA sample flagged and evaluated
- GATE 3–5 must pass before proceeding

PHASE 3 — QA AND ADJUDICATION (requires expert approval)
- [ ] Second reviewer evaluates 20% QA sample independently
- [ ] Agreement measures computed (Dice + decision match)
- [ ] Below-threshold samples escalated to adjudication
- [ ] Third expert adjudicator resolves disagreements
- [ ] All samples have final decision recorded
- GATE 6 must pass before proceeding

PHASE 4 — SPLIT ASSIGNMENT AND MANIFEST (requires user approval)
- [ ] Physical-image groups assigned to Train/Val/Test (atomic 100-group handling)
- [ ] Leakage-safe splits verified (0 SHA-256 overlap)
- [ ] Canonical registry populated with split assignments
- [ ] Manifest files (train.csv, val.csv, test.csv) generated from registry
- GATE 7–8 must pass before proceeding

PHASE 5 — TRAINING AUTHORIZATION (requires user explicit approval)
- [ ] ALL Gates 1–10 pass
- [ ] User explicitly approves training authorization
- [ ] Dataset ready for model training
- [ ] Training may begin under user supervision
- THIS IS THE FINAL GATE; NO IMPLEMENTATION WITHOUT EXPLICIT USER APPROVAL

================================================================================
8. FINAL RESTRICTIONS (ABSOLUTE)
================================================================================

- Do NOT modify existing source code
- Do NOT modify datasets, CSVs, manifests, or split files
- Do NOT create, edit, or delete annotations or masks
- Do NOT change checkpoints or model files
- Do NOT execute training, evaluation, or inference
- Do NOT contact clinicians or external organizations
- Do NOT install dependencies
- Do NOT implement any proposed workflow
- Do NOT authorize training
- WAIT FOR EXPLICIT USER APPROVAL before any implementation, expert engagement, 
  or training authorization

================================================================================
9. FILES CREATED AND MODIFIED
================================================================================

NEW FILES CREATED (design documents and audit reports, read-only):
- P2_PHASE5_EXECUTION_READINESS_DESIGN.md (this document)
- P2_PHASE1_REPORT.txt (if not already existing)
- P2_PHASE2_INVESTIGATION_REPORT.txt (if not already existing)
- P2_PHASE3_REPORT.txt (if not already existing)
- P2_PHASE3A_FINAL_REPORT.txt (if not already existing)
- P2_PHASE4A_CORRECTION.txt (if not already existing)
- P2_PHASE4B_AUDIT_REPORT.txt (if not already existing)
- P2_PHASE4C_REPORT.txt (if not already existing)

NO ORIGINAL PROJECT FILES MODIFIED:
- No existing code files modified
- No dataset files modified (CSVs, manifests, splits unchanged)
- No mask or annotation files created/modified
- No checkpoints or model files modified
- No pipeline scripts run

SAFETY CONFIRMATION (ABSOLUTE):
- ✅ Read-only inspection across all P2 phases (1-4C)
- ✅ No files modified during this Phase 5 design
- ✅ No masks, annotations, or checkpoints generated
- ✅ No training, evaluation, or inference executed
- ✅ Read-only investigation only

================================================================================
10. FINAL RESPONSE REQUIREMENTS
================================================================================

REPORT SECTIONS REQUIRED:
1. Files inspected — list of all read-only investigations
2. Design decisions and supporting evidence — each decision labeled 
   Evidence-backed / Proposed / Requires expert/user approval
3. Automation vs. expert-dependent tasks — clear distinction
4. Unresolved blockers — explicit list of what must be resolved
5. Training authorization status — "AUTHORIZED" or "NOT AUTHORIZED" with 
   conditions
6. Files created and files modified — list only new read-only files

If any evidence is missing or contradictory, explicitly report it instead of guessing.

**Final requirement: P2 Phase 5 must remain DESIGN-ONLY. Wait for explicit user 
approval before implementation or external expert engagement.**

================================================================================
END OF P2 PHASE 5 EXECUTION READINESS DESIGN
================================================================================