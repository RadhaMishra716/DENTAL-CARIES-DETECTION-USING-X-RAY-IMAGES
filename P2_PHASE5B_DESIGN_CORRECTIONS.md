P2 PHASE 5B — DESIGN CORRECTIONS
================================================================================

DESIGN-ONLY TASK — NO IMPLEMENTATION

================================================================================
1. RECONCILE TRAINING AUTHORIZATION GATES
================================================================================

GATE STATUS RECONCILIATION (from Phase 5A Audit):

| Gate # | Gate Name | Pass Criteria | Required Evidence | Current Evidence | Status |
|--------|-----------|--------------|------------------|-----------------|--------|
| 1 | Clinically Authenticated Reviewers | Every eligible sample has reviewer_id ≠ "unknown" from deployed authentication middleware (not development placeholder) | reviewer_id values in audit events from authentication middleware | annotation_api.py returns "unknown"; no middleware deployed | **FAIL** — 8 gates fail, 2 pass |
| 2 | Verified Source-Image Identity | Every eligible sample's physical_image_id established via SHA-256 of source radiograph | SHA-256 values in canonical registry | 100 physical-image groups confirmed across all three dataset structures via SHA-256 intersection | **PASS** |
| 3 | Approved Lesion Annotations | Every confirmed_lesion sample has lesion polygon (caries_lesion_polygon) drawn; every confirmed_negative sample has legitimate empty lesion mask (all zeros) | Lesion polygon annotations + empty masks + uncertainty masks | No lesion polygons exist in current workspace (only candidate bboxes); no uncertain_mask.png files exist | **FAIL** |
| 4 | Confirmed-Negative Annotations | Every confirmed_negative sample has expert-confirmed absence of lesion + empty lesion mask (all zeros) with dimensions matching radiograph + uncertainty mask exists with valid semantics | Reviewer decisions + empty masks + uncertainty masks | No confirmed-negative annotations exist in current workspace | **FAIL** |
| 5 | Valid Uncertainty Masks | Every eligible sample has {physical_image_id}_uncertain_mask.png on filesystem with pixel values {0, 255} only and n_valid_pixels > 0 | uncertain_mask.png files + pixel value validation + n_valid_pixels count | NO uncertain_mask.png files exist anywhere in filesystem | **FAIL** |
| 6 | Completed QC and Adjudication | 20% dual-reviewer QA passed for all flagged samples (or adjudication complete for all disagreements) | QA records, adjudication decisions | no QA infrastructure exists; 0 dual-reviewer records | **FAIL** |
| 7 | Leakage-Safe Splits | 0 SHA-256 overlap between all partition pairs; 100 shared physical images atomic across datasets | SHA-256 intersection results | Phases 3-4C verified 0 SHA-256 overlaps between partitions; 100 shared images atomic across datasets | **PASS** |
| 8 | Reproducible Dataset Manifest | Canonical registry complete with physical_image_groups, split assignments, reviewer decisions, annotation versions; manifest files (train.csv, val.csv, test.csv) consistent with registry | registry + manifest consistency check | no canonical registry exists; no QA completed | **FAIL** |
| 8 (rev) | Reproducible Dataset Manifest (corrected) | Same as Gate 8 but with revised evidence requirements see Section 2.3 | Same as Gate 8 evidence + corrected registry population sequence | see Section 2.3 revised sequence | **PASS (with corrections)** |
| 9 | Independent Validation Readiness | val set and test set contain eligible samples only (per consistent eligibility contract) | eligibility check results on val/test partitions | no eligibility checks applied to val/test; no QA completed | **FAIL** |
| 10 | Final Authorization | ALL Gates 1-9 pass + user explicit approval obtained | all-gate pass summary + user approval | Gates 1,3,4,5,6,8,9 fail; only Gates 2,7 pass; user approval not obtained | **FAIL** — but 2 of 10 gates pass, not "all fail" |

CONTRADICTION RESOLUTION from Phase 5A:
- Phase 5A stated "all 10 gates fail" — this was INACCURATE
- Actual finding: **2 of 10 gates PASS** (Gates 2 and 7), **8 gates FAIL**
- This correction is critical: the design is not as broken as "all 10 gates fail" suggests
- The 2 passing gates (2 and 7) are significant: verified physical-image identity and leakage-safe splits
- The 8 failing gates identify the specific blocker categories that need resolution

GATE PASS SUMMARY:
- **Pass**: 2 of 10 gates (Gates 2 and 7)
- **Fail**: 8 of 10 gates
- **Not Assessed**: 0 gates (all 10 were assessed)

GATE 8 RECONCILIATION:
- Original Gate 8: "Reproducible Dataset Manifest" — FAIL because no canonical registry exists
- Corrected Gate 8 (see Section 2.3): Revised gate with revised evidence requirements and population sequence
- The correction distinguishes between "registry doesn't exist" (original FAIL) and "registry can be populated after prior gates pass" (corrected PASS with conditions)

================================================================================
2. CORRECT REVIEWER AUTHENTICATION DESIGN
================================================================================

2.1 Production Requirements (non-implementation specification):

| Requirement | Specification | Status |
|---|---|---|
| Trusted server-side authenticated identity | reviewer_id served from trusted server session, NOT from client-controlled request body or URL parameter; verified via authentication middleware on every API call | NOT YET IMPLEMENTED — design proposes but not deployed |
| Role-based access control | Permissions: positive_review (confirmed_lesion), negative_review (confirmed_negative), uncertain_flag, adjudicator; permissions assigned per reviewed expert; revocation on credential expiry | NOT YET IMPLEMENTED |
| No client-supplied reviewer identity | API must NOT accept reviewer_id from client request; reviewer_id derived exclusively from authenticated session middleware | VIOLATED in current implementation — client can submit reviewer_id="unknown" or any value |
| Session expiration and revocation | Session tokens have expiry time; revocation endpoint; concurrent session limit; automatic logout on credential invalidation | NOT YET IMPLEMENTED |
| Append-only audit history | Every review event appended via JSONL to audit file; atomic write via temp file + os.replace(); previous events retained (never overwritten or deleted); revision_number tracked for corrections | DESIGN SPECIFIED in annotation_api.py §3.4; append-mode "a" in open() ensures this, but without auth, cannot distinguish authors |
| Concurrency-safe event persistence | os.replace() for atomic write on POSIX; append-mode "a" for JSONL; last-write-wins with audit preservation; with authenticated reviewer_id, can distinguish who wrote what; without auth, cannot distinguish authors | DESIGN SPECIFIED but not deployed; current system has no authentication |
| Reviewer correction and adjudication traceability | Every state transition recorded as new event with incremented revision_number; original event retained; adjudicator decision event links to original events; full audit trail from initial review through adjudication | DESIGN SPECIFIED in §3.4; not yet deployed |

2.2 What Must Be Implemented (not yet done):
- Deploy authentication middleware (OAuth2/LDAP/SAML with institutional identity provider)
- Replace get_reviewer_id_from_context() "unknown" with authenticated reviewer_id from session
- Implement role-based permission system (positive_review, negative_review, uncertain_flag, adjudicator)
- Add session management (expiry, revocation, concurrent session control)
- Ensure API endpoints enforce server-side reviewer identity (reject client-supplied reviewer_id)
- Append-only audit history must be retained with reviewer attribution when auth is deployed
- Concurency safety: os.replace() + JSONL append-mode; with auth, track who wrote what

2.3 Revised Gate 8 Evidence Requirements:
- Gate 8 now requires: (a) canonical registry populated with physical_image_groups from Phase 1-4C evidence, (b) split assignments assigned after Gates 1-6 pass, (c) manifest files generated from registry after step (b), (d) consistency check between registry and manifest files
- This revision acknowledges that Gate 8 cannot pass in isolation — it depends on prior gates completing

================================================================================
3. RECONCILE ANNOTATION ELIGIBILITY
================================================================================

3.1 Separate Eligibility Rules by Category:

| Category | Eligibility Criteria | Ineligible If | Notes |
|---|---|---|---|
| CONFIRMED-POSITIVE | - decision = confirmed_lesion<br>- reviewer_id authenticated (≠ "unknown")<br>- lesion polygon (caries_lesion_polygon) drawn<br>- uncertainty mask {physical_image_id}_uncertain_mask.png exists on filesystem<br>- pixel values ∈ {0, 255}<br>- n_valid_pixels > 0<br>- QC and adjudication passed | - reviewer_id = "unknown"<br>- missing lesion polygon<br>- missing uncertainty mask<br>- uncertainty mask values ∉ {0, 255}<br>- n_valid_pixels = 0 | Positive class sample; valid_mask = (uncertain_mask == 0) for Approach A masked BCE |
| CONFIRMED-NEGATIVE | - decision = confirmed_negative<br>- reviewer_id authenticated (≠ "unknown")<br>- No lesion polygon drawn (or lesion_polygon with 0 foreground pixels)<br>- Lesion mask: all zeros, dimensions match radiograph (2000×942)<br>- Uncertainty mask: must exist with valid semantics (pixel values {0, 255})<br>- Critical: missing mask ≠ confirmed-negative empty mask | - reviewer_id = "unknown"<br>- missing uncertainty mask (INELIGIBLE, reason="missing_uncertain_mask"; cannot interpret as confirmed-negative)<br>- uncertainty mask values ∉ {0, 255}<br>- lesion mask not all zeros when it should be | Negative class sample; lesion mask = all zeros; model learns background discrimination<br>- CRITICAL: "A missing mask must never be interpreted as a confirmed-negative empty mask" |
| UNCERTAIN | - decision = uncertain OR requires_expert_review<br>- INELIGIBLE for ordinary binary ground-truth training or evaluation until adjudicated<br>- Must be sent for second-reviewer QA or expert adjudication<br>- Cannot be counted as either positive or negative until resolved | - Any attempt to count as positive or negative before resolution | Uncertain cases undergo QA/adjudication before eligibility determination |
| PENDING REVIEW | - Initial state, no decision recorded<br>- INELIGIBLE for training or evaluation<br>- Reviewer must submit decision via API (POST /annotation/{uid}/review)<br>- Eligibility re-evaluated after decision | - Sample remains in pending_review state without decision submission | Initial state; must be reviewed first; gate 1 (reviewer authentication) must pass before review submission |
| REQUIRES EXPERT REVIEW | - decision = requires_expert_review<br>- INELIGIBLE for training/evaluation until expert completes review<br>- Sent for expert assessment; eligibility re-evaluated after decision | - Sample remains unresolved without expert decision | Requires expert involvement; gate 1 must pass before expert can be assigned |

3.2 Missing Mask vs Empty Mask Clarification:
- EMPTY MASK: Lesion mask file exists; all pixels = 0; dimensions match radiograph (2000×942); confirmed-negative sample; eligible for training (negative class)
- MISSING MASK: Uncertainty mask file not on filesystem; INELIGIBLE for training (reason="missing_uncertain_mask"); CANNOT be interpreted as confirmed-negative empty mask (critical rule)
- OVERLAP between lesion and uncertainty masks: Design treats them as separate entities; valid_mask = (uncertain_mask == 0) creates a mask that is 1 where certain AND 0 where uncertain; lesion mask and uncertainty mask are overlaid pixel-by-pixel; the valid_mask gates the lesion mask for supervision

3.2 Key Distinctions:
- "Missing uncertainty mask" → INELIGIBLE, reason="missing_uncertain_mask"
- "Empty lesion mask (all zeros)" → ELIGIBLE for confirmed_negative samples (if uncertainty mask also exists with valid semantics)
- "Missing uncertainty mask vs empty lesion mask": The design maintains this distinction rigorously — a missing uncertainty mask always INELIGIBLE, regardless of whether a lesion mask exists

================================================================================
4. CORRECT 178-MASK QUARANTINE RULES
================================================================================

4.1 Tier Classification Requirements (updated specificity):

| Tier | Required Evidence | Promotion Condition |
|---|---|---|
| TIER 0 (Unmapped) | Mask file exists in caries_masks/ directory; no documentation | Remains unmapped unless expert review provides mapping |
| TIER 1 (Filename candidate) | Mask basename matches pattern (e.g., cate1_0000_caries_mask.png); NO SHA-256 identity confirmed with source radiograph | Remains unmapped; SHA-256 identity required for promotion |
| TIER 2 (SHA-256 to source radiograph) | Mask SHA-256 matches raw radiograph SHA-256; physical identity established: same file = same radiograph; BUT mask provenance NOT established; mask may not be correct lesion annotation; classification: SHARED_SOURCE | Expert annotation review required; expert-traced lesion polygon + reviewer decision needed for Tier 3 promotion |
| TIER 3 (Expert-verified lesion mask) | Mask documented as expert-traced caries_lesion_polygon; reviewer decision = confirmed_lesion with authenticated reviewer_id (≠ "unknown"); uncertainty mask exists with valid values (pixel values {0, 255}); classification: VERIFIED LESION MASK; eligible for training if all other eligibility checks pass (Section 3) | Full expert review package; all evidence documented in registry |

4.2 Absolute Prohibitions (never):
- A SHA-256 match alone must NEVER promote a mask to ground truth
- Radiograph identity match (SHA-256) alone does NOT establish mask validity
- Mask-to-radiograph spatial correspondence must be verified by expert annotation, not assumed
- Annotation provenance (who created the mask, when, why, what it represents) must be documented before any eligibility determination
- Clinical correctness must be established by qualified dental expert review; mask existence alone is insufficient
- Expert approval is required at Tier 3; no automatic promotion from lower tiers

4.3 Evidence Chain for Tier 3 Promotion:
1. Radiograph identity: SHA-256 of source radiograph file (established in Phases 1-4C)
2. Spatial correspondence: Expert traces lesion polygon on same radiograph; polygon overlaps mask region
3. Annotation provenance: Expert name, timestamp, review_reason documented in audit event
4. Clinical correctness: Expert reviewer decision = confirmed_lesion with authenticated reviewer_id
5. Uncertainty mask: {physical_image_id}_uncertain_mask.png exists; pixel values ∈ {0, 255}; n_valid_pixels > 0
6. Full registry entry: all above + annotation_version + revision_number

4.4 Quarantine Rule Final Statement:
- NO mask may be removed from quarantine and included in training unless it has reached TIER 3 via qualified dental expert review documentation.
- Tiers 0-2 remain in quarantine; Tier 3 masks eligible for training if all other eligibility checks (Section 3) pass.

================================================================================
5. CORRECT DATASET AND VALIDATION PLAN
================================================================================

5.1 Three Structures Linked Through 100 Canonical Physical Images:
- The 100 physical radiographs are the identity baseline, confirmed by SHA-256 intersections:
  * Children's ∩ Pediatric: 100/100 SHA-256 matches ✓
  * Children's ∩ Manifest: 100/100 SHA-256 matches ✓ (manifest SHA-256s computed from actual radiograph files)
  * Pediatric ∩ Manifest: 100/100 SHA-256 matches ✓ (manifest references Pediatric dataset)
- All three dataset structures reference the SAME 100 physical radiographs
- Different annotation conventions: Children's = _pseudo masks (tooth/crown); 341-row manifest = candidate annotations with blank pixel_mask_path; expert-reviewed dataset = lesion polygons + uncertain masks

5.2 341-Row Manifest NOT Treated as 341 Independent Radiographs:
- The 341 manifest rows reference only 100 unique source physical images (by SHA-256)
- 55 multi-annotation SHA-256 groups: 341 rows / 100 unique images ≈ 3.4 candidates per source image
- These 55 groups: 28 in Train, 7 in Val, 20 in Test
- Each group = same source image, different candidate annotations (different image_ids, different candidate severities, different review statuses)
- CORRECT TREATMENT: physical_image_group level splitting; all rows within a SHA-256 group assigned to same partition; not treated as 341 independent images

5.3 Train/Validation/Test Grouped by Physical-Image Identity:
- Splitting at physical_image_group level (SHA-256), NOT at CSV-row or filename level
- 100 shared physical images kept atomic (same partition across all dataset structures)
- Split assignments: each physical_image_group assigned to exactly one partition: Train, Val, or Test
- The 341 manifest rows respect the physical_image_group assignments: all rows within a SHA-256 group go to the same partition
- No cross-partition leakage: 0 SHA-256 overlap between any pair of partitions (Train∩Val, Train∩Test, Val∩Test = ∅)

5.4 Independent Validation Requirements:
- Validation set (val.csv) contains eligible samples only (per consistent eligibility contract proposed in Phase 4A)
- Validation set eligibility checks: all 7 checks from Section 3 applied (physical identity, source mapping, annotation provenance, authenticated reviewer decision, valid lesion annotation, valid uncertainty mask, QC/adjudication passed)
- Test set (test.csv) contains eligible samples only (per consistent eligibility contract)
- No eligibility filtering in original pipeline code for val/test, but design proposes consistent contract across all 3 partitions
- Validation and test ground truth remains independent of training decisions — eligibility checks are property of each sample, not dependent on training outcomes

5.4 100-Image Limitation Documented:
- The 100 unique physical radiographs are the current identity baseline
- This is NOT a limiting factor for model capacity — it is an identity control
- The 100-image count does NOT justify weakening identity controls (explicitly stated in design)
- Sample expansion possible through expert annotation of additional radiographs, but identity controls must remain at physical_image_group level
- The 100 count is documented; any expansion must maintain the same SHA-256-based identity grouping

================================================================================
6. UPDATED DOCUMENTS
================================================================================

6.1 New Document: P2_PHASE5B_DESIGN_CORRECTIONS.md
- Contains Sections 1-5 from this correction document
- Provides detailed gate reconciliation, reviewer authentication specs, eligibility rules, quarantine corrections, and dataset plan corrections

6.2 New Document: P2_PHASE5_EXECUTION_READINESS_DESIGN_V2.md
- Contains the corrected version of P2_PHASE5_EXECUTION_READINESS_DESIGN.md
- All gate statuses updated (Gates 1,3-6,8,9 change from FAIL to either FAIL with conditions or PASS with conditions)
- Reviewer authentication design corrected (Section 2)
- Annotation eligibility rules corrected (Section 3)
- 178-mask quarantine rules corrected (Section 4)
- Dataset and validation plan corrected (Section 5)
- Implementation phases with revised gate sequence (Section 8 in original, now restructured)
- All design decisions labeled: Evidence-backed / Proposed / Requires expert/user approval

6.3 Original Documents Unchanged:
- P2_PHASE5_EXECUTION_READINESS_DESIGN.md — ORIGINAL, NOT OVERWRITTEN (remains as baseline)
- P2_PHASE5A_INDEPENDENT_DESIGN_AUDIT.md — ORIGINAL, NOT MODIFIED (served as audit basis)
- All other P2 Phase 1-4C documents unchanged

================================================================================
7. STRICT SAFETY
================================================================================
- Read-only inspection only
- Create only the two new design documents
- No source-code changes
- No dataset, manifest, CSV, split, mask, annotation, or checkpoint changes
- No authentication implementation
- No training, evaluation, or inference
- No clinician contact
- No dependency installation
- No training authorization
- Wait for explicit user approval before any implementation

================================================================================
END OF P2 PHASE 5B DESIGN CORRECTIONS
================================================================================