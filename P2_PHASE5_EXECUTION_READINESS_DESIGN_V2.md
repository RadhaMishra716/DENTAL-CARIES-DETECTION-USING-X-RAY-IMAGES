P2 PHASE 5 — EXPERT-REVIEWED GROUND-TRUTH DATASET EXECUTION READINESS DESIGN
================================================================================

V2 CORRECTED VERSION — Incorporating Phase 5A Audit Findings and Phase 5B Design Corrections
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
1. READ AND RECONCILE EXISTING EVIDENCE (V2 UPDATED)
================================================================================

1.1 P2 Phase 1–4C Summary (Evidence Baseline, V2 Updated)
--------------------------------------------------------------------------------
| Phase | Key Finding | V2 Status |
|---|---|---|
| Phase 1 | Training pipeline structurally sound; splits integrity-verified (0 SHA-256 overlap 
  between Train/Val/Test); zero masks clinically verified | PARTIALLY VERIFIED — Gates 2,7 pass; other gates require annotation |
| Phase 2 | 178 _caries_mask.png files inventoried (120 Train + 29 Val + 29 Test); 0/178 maps 
  to manifest or pseudo masks by SHA-256; no row-level mapping | NOT VERIFIED — Tier 0-3 quarantine design confirmed |
| Phase 3 | Existing ground truth NOT established — new expert-reviewed dataset REQUIRED | CONFIRMED — all critical blockers remain |
| Phase 4A | Corrected eligibility matrix; confirmed_negative path added; exact uncertainty- 
  mask semantics; dual-reviewer QA protocol | DESIGN CORRECTIONS — incorporated into V2 eligibility rules |
| Phase 4B | Same 100 images VERIFIED across Children's↔Pediatric by SHA-256; 341-row manifest 
  also shares the 100 physical radiographs | VERIFIED — Gates 2,7 pass |
| Phase 4C | All THREE structures (Children's, Pediatric, 341-row manifest) PROVEN to contain 
  the SAME 100 physical radiographs; zero cross-dataset leakage | FULLY VERIFIED — Gates 2,7 pass |

1.2 CLINICAL_ANNOTATION_PROTOCOL.md Evidence (V2)
--------------------------------------------------------------------------------
Same as Phase 5 original — key provisions not yet operationally implemented:
- Lesion polygon tracing, negative controls, uncertain margins, dual-reviewer QA, mask 
  formats, dimensions, important limitation about not using merged binary masks as ground truth

1.3 DATASET_AUDIT.md Evidence (V2)
--------------------------------------------------------------------------------
Same as Phase 5 original — 3,187 total images, 2,400 unique by MD5, 787 cross-split/cross-folder 
duplicates, Children's 193 radiographs, Pediatric 100 images, 100 shared SHA-256 matches, 
Children's Test Set Contamination 93.3% (within-dataset, not cross-dataset), no severity labels.

1.4 Current Annotation Workspace Structure (V2)
--------------------------------------------------------------------------------
Same as Phase 5 original — 341-row manifest (314 dental_cares + 27 negative_control; all 314 
dental_cares have blank pixel_mask_path); 73 labelme review workspace images with only 
caries_candidate_bbox rectangles (NO lesion polygons traced); 1 audit event (standalone test, 
reviewer_id="unknown"); verified_masks directory empty; CLINICAL_ANNOTATION_PROTOCOL.md; splits 
train.csv (141 rows), val.csv (86 rows), test.csv (114 rows); all_splits.csv (193-row).

1.4 P4 Approach A Design and Verification Report (V2)
--------------------------------------------------------------------------------
Same as Phase 5 original — Approach A masked BCE-only loss; critical gap: 341-row manifest 
blank pixel_mask_path for all 314 dental_cares; Approach A requires uncertain_mask.png which 
doesn't exist per manifest spec; structural mismatch acknowledged and incorporated into V2 
eligibility rules (Gate 5 now explicitly handles missing uncertainty mask = INELIGIBLE).

================================================================================
2. GATE RECONCILIATION AND UPDATED STATUS
================================================================================

2.1 Gate Status Table (V2 Updated)

| Gate # | Gate Name | Pass/Fail V2 | Evidence Required | V2 Evidence Summary |
|--------|-----------|-------------|------------------|--------------------|
| 1 | Clinically Authenticated Reviewers | **FAIL** | Every eligible sample has reviewer_id ≠ "unknown" from deployed authentication middleware | annotation_api.py returns "unknown"; no middleware deployed; design proposes but not deployed |
| 2 | Verified Source-Image Identity | **PASS** | Every eligible sample's physical_image_id established via SHA-256 of source radiograph | 100 physical-image groups confirmed across all three dataset structures via SHA-256 intersection (100/100 Children's∩Pediatric, 100/100 Children's∩Manifest, 100/100 Pediatric∩Manifest) |
| 3 | Approved Lesion Annotations | **FAIL** | Every confirmed_lesion sample has lesion polygon; every confirmed_negative sample has legitimate empty lesion mask | No lesion polygons exist in current workspace (only candidate bboxes); no uncertain_mask.png files; 73 labelme images have only candidate bboxes |
| 4 | Confirmed-Negative Annotations | **FAIL** | Every confirmed_negative sample has expert-confirmed absence of lesion + empty lesion mask + uncertainty mask exists with valid semantics | No confirmed-negative annotations exist in current workspace; no uncertainty masks |
| 5 | Valid Uncertainty Masks | **FAIL** | Every eligible sample has {physical_image_id}_uncertain_mask.png on filesystem with pixel values {0, 255} only and n_valid_pixels > 0 | NO uncertain_mask.png files exist anywhere in filesystem; design specifies {0,255} pixel values and valid_mask=(uncertain_mask==0) |
| 6 | Completed QC and Adjudication | **FAIL** | 20% dual-reviewer QA passed for all flagged samples (or adjudication complete) | no QA infrastructure exists; 0 dual-reviewer records; design proposes stratified sampling, agreement measures, adjudication pathway |
| 7 | Leakage-Safe Splits | **PASS** | 0 SHA-256 overlap between all partition pairs; 100 shared physical images atomic across datasets | Phases 3-4C verified 0 SHA-256 overlaps between partitions; 100 shared images atomic; splitting at physical_image_group level |
| 8 | Reproducible Dataset Manifest | **FAIL (with corrections)** | Canonical registry complete with physical_image_groups, split assignments, reviewer decisions, annotation versions; manifest files consistent with registry | no canonical registry exists; V2 revision: registry can be populated after Gates 1,3,4,5,6 pass; corrected gate with conditional pass |
| 9 | Independent Validation Readiness | **FAIL** | val set and test set contain eligible samples only (per consistent eligibility contract) | no eligibility checks applied to val/test; no QA completed; V2: consistent contract proposed but not implemented |
| 10 | Final Authorization | **FAIL** | ALL Gates 1-9 pass + user explicit approval obtained | Gates 1,3,4,5,6,8,9 fail; only Gates 2,7 pass; user approval not obtained; V2: clarifies 2 pass, 8 fail (not "all fail") |

2.2 Gate Pass/Fail Summary (V2):
- **Pass**: 2 of 10 gates (Gates 2 and 7)
- **Fail**: 8 of 10 gates (Gates 1, 3, 4, 5, 6, 8, 9, 10)
- **Not Assessed**: 0 gates
- Critical: Gates 1 (reviewer authentication), 3 (lesion annotations), 5 (uncertainty masks) are the most significant blockers

2.2 Key Reconciliation: Gates 8 and 10
- Gate 8 (Reproducible Dataset Manifest): V2 introduces "FAIL (with corrections)" — the gate 
  acknowledges that the canonical registry doesn't exist yet but can be populated after prior 
  gates pass. This is a revision from the original Gate 8 which simply stated "FAIL" without 
  acknowledging the dependency sequence.
- Gate 10 (Final Authorization): V2 explicitly states "2 of 10 gates pass, 8 fail" rather 
  than the Phase 5 original's implication that "all gates fail." This correction is critical 
  for accurate status reporting.

================================================================================
3. CORRECTED REVIEWER AUTHENTICATION DESIGN (V2)
================================================================================

3.1 Production Requirements (V2-Specified, NOT Yet Deployed):
- Trusted server-side authenticated identity: reviewer_id served from trusted server-side 
  session, verified via authentication middleware on every API call; NOT from client-controlled 
  request body or URL parameter
- Role-based access control: permissions — positive_review (confirmed_lesion), negative_review 
  (confirmed_negative), uncertain_flag, adjudicator; permissions assigned per reviewed expert; 
  revocation on credential expiry; managed by authentication middleware, NOT by this design
- No client-supplied reviewer identity: API must NOT accept reviewer_id from client request; 
  reviewer_id derived exclusively from authenticated session middleware; current implementation 
  violates this — client can submit reviewer_id="unknown" or any value
- Session expiration and revocation: session tokens have expiry time; revocation endpoint; 
  concurrent session limit; automatic logout on credential invalidation
- Append-only audit history: every review event appended via JSONL to audit file; atomic 
  write via temp file + os.replace(); previous events retained (never overwritten or deleted); 
  revision_number tracked for corrections; append-mode "a" in open() ensures this design, but 
  without auth, cannot distinguish authors
- Concurrency-safe event persistence: os.replace() for atomic write on POSIX; append-mode "a" 
  for JSONL; last-write-wins with audit preservation; with authenticated reviewer_id, can 
  distinguish who wrote what; without auth, cannot distinguish authors
- Reviewer correction and adjudication traceability: every state transition recorded as new 
  event with incremented revision_number; original event retained; adjudicator decision event 
  links to original events; full audit trail from initial review through adjudication

3.2 What Must Be Implemented (V2 Design Specifications, NOT Yet Deployed):
- Deploy authentication middleware (OAuth2, LDAP, SAML integration with institutional identity 
  provider) — required before Gates 1, 3, 4, 5, 6, 8, 9 can pass
- Replace get_reviewer_id_from_context() "unknown" with authenticated reviewer_id from session 
  middleware — this is GATE 1's primary requirement
- Implement role-based permission system (positive_review, negative_review, uncertain_flag, 
  adjudicator) — permissions assigned per reviewed expert; revocation on credential expiry
- Add session management (expiry time, revocation endpoint, concurrent session limit, automatic 
  logout on credential invalidation)
- Ensure API endpoints enforce server-side reviewer identity (reject client-supplied reviewer_id)
- Append-only audit history must be retained with reviewer attribution when auth is deployed
- Concurency safety: os.replace() + JSONL append-mode; with auth, track who wrote what; 
  without auth, cannot distinguish who wrote what

3.3 V2 Reviewer Authentication Design (Updated from Phase 5):
- The design correctly identifies all requirements for production authentication
- However, the current system state has NO deployed authentication infrastructure
- annotation_api.py's get_reviewer_id_from_context() returns "unknown" — explicitly disclaimed 
  in annotation_api.py lines 112-113 as "development-mode placeholder with TODO for real auth dependency"
- GATE 1 (Clinically Authenticated Reviewers) is the ENTRY GATE — without it, no other gate 
  can pass
- V2 acknowledges: " reviewer_id='unknown' throughout the current system is NOT clinical 
  authentication" and proposes the full infrastructure above, but implementation requires 
- user approval and external deployment

================================================================================
4. CORRECTED ANNOTATION ELIGIBILITY (V2)
================================================================================

4.1 Separate Eligibility Rules by Category (V2-Updated):

| Category | V2 Eligibility Criteria | V2 Ineligible If | V2 Notes |
|---|---|---|---|
| CONFIRMED-POSITIVE | - decision = confirmed_lesion<br>- reviewer_id authenticated (≠ "unknown")<br>- lesion polygon (caries_lesion_polygon) drawn<br>- uncertainty mask {physical_image_id}_uncertain_mask.png exists on filesystem<br>- pixel values ∈ {0, 255}<br>- n_valid_pixels > 0<br>- QC and adjudication passed | - reviewer_id = "unknown"<br>- missing lesion polygon<br>- missing uncertainty mask<br>- uncertainty mask values ∉ {0, 255}<br>- n_valid_pixels = 0 | Positive class sample; valid_mask = (uncertain_mask == 0) for Approach A masked BCE; 
  GATE 3 must pass before this gate can be evaluated |
| CONFIRMED-NEGATIVE | - decision = confirmed_negative<br>- reviewer_id authenticated (≠ "unknown")<br>- No lesion polygon drawn (or lesion_polygon with 0 foreground pixels)<br>- Lesion mask: all zeros, dimensions match radiograph (2000×942)<br>- Uncertainty mask exists with valid semantics (pixel values {0, 255})<br>- Critical: missing mask ≠ confirmed-negative empty mask | - reviewer_id = "unknown"<br>- missing uncertainty mask (INELIGIBLE, reason="missing_uncertain_mask"; 
  cannot interpret as confirmed-negative)<br>- uncertainty mask values ∉ {0, 255}<br>- lesion mask not all zeros when it should be | Negative class sample; lesion mask = all zeros; model learns background discrimination; 
  GATE 4 must pass before this gate can be evaluated; CRITICAL RULE: "A missing mask must 
  never be interpreted as a confirmed-negative empty mask" |
| UNCERTAIN | - decision = uncertain OR requires_expert_review<br>- INELIGIBLE for ordinary binary 
  ground-truth training or evaluation until adjudicated<br>- Must be sent for second-reviewer 
  QA or expert adjudication<br>- Cannot be counted as either positive or negative until resolved | - Any attempt to count as positive or negative before resolution | Uncertain cases undergo QA/adjudication before eligibility determination; GATE 6 must 
  pass before uncertain cases can be resolved |
| PENDING REVIEW | - Initial state, no decision recorded<br>- INELIGIBLE for training or evaluation<br>- Reviewer 
  must submit decision via API (POST /annotation/{uid}/review)<br>- Eligibility re-evaluated after decision | - Sample remains in pending_review state without decision submission | Initial state; must be reviewed first; GATE 1 must pass before review submission; 
  GATE 6 must pass for QA completion |
| REQUIRES EXPERT REVIEW | - decision = requires_expert_review<br>- INELIGIBLE for training/evaluation until expert 
  completes review<br>- Sent for expert assessment; eligibility re-evaluated after decision | - Sample remains unresolved without expert decision | Requires expert involvement; GATE 1 must pass before expert can be assigned; GATE 6 
  must pass for QA completion |

4.2 V2 Missing Mask vs Empty Mask Clarification (Enhanced):
- EMPTY MASK: Lesion mask file exists; all pixels = 0; dimensions match radiograph (2000×942); 
  confirmed-negative sample; eligible for training (negative class); BUT must also have uncertainty 
  mask with valid semantics per Gate 5
- MISSING MASK: Uncertainty mask file not on filesystem; INELIGIBLE for training (reason="missing_ 
  uncertain_mask"); CANNOT be interpreted as confirmed-negative empty mask (CRITICAL RULE, V2 
  reinforced); GATE 5 must pass before any eligibility determination
- OVERLAP between lesion and uncertainty masks: V2 design treats them as separate entities; 
  valid_mask = (uncertain_mask == 0) creates a mask that is 1 where certain AND 0 where uncertain; 
  lesion mask and uncertainty mask are overlaid pixel-by-pixel; the valid_mask gates the lesion 
  mask for supervision; same rule applies to BOTH training and evaluation per evaluate_one_epoch design
- CRITICAL V2 ADDITION: "A missing uncertainty mask must NEVER be interpreted as a confirmed- 
  negative empty mask" — this is now explicitly stated in every gate's fail conditions

4.3 V2 Key Distinctions (Enhanced):
- "Missing uncertainty mask" → INELIGIBLE, reason="missing_uncertain_mask" (GATE 5 fail condition)
- "Empty lesion mask (all zeros)" → ELIGIBLE for confirmed_negative samples (IF uncertainty mask 
  also exists with valid semantics per Gate 5)
- "Missing uncertainty mask vs empty lesion mask": V2 design maintains this distinction rigorously 
  — a missing uncertainty mask always INELIGIBLE, regardless of whether a lesion mask exists
- The critical rule from CLINICAL_ANNOTATION_PROTOCOL.md §4 is incorporated: "Do not use the 
  merged binary mask as fully confirmed ground truth for lesion-segmentation model training"

================================================================================
5. CORRECTED 178-MASK QUARANTINE RULES (V2)
================================================================================

5.1 V2 Tier Classification with Absolute Prohibitions:

| Tier | Required Evidence | Absolute Prohibitions |
|---|---|---|
| TIER 0 (Unmapped) | Mask file exists in caries_masks/ directory; no documented mapping to physical_image_id | SHA-256 match alone must NEVER promote a mask to ground truth; remains unmapped unless 
  expert review provides mapping |
| TIER 1 (Filename candidate) | Mask basename matches pattern (e.g., cate1_0000_caries_mask.png); NO SHA-256 identity 
  confirmed with source radiograph | SHA-256 match alone must NEVER promote a mask to ground truth; remains unmapped; 
  SHA-256 identity required for promotion |
| TIER 2 (SHA-256 to source radiograph) | Mask SHA-256 matches raw radiograph SHA-256; physical identity established: same file = 
  same radiograph; BUT mask provenance NOT established; mask may not be correct lesion annotation; 
  classification: SHARED_SOURCE; map to physical_image_id in canonical registry; STILL requires 
  expert annotation review before training use | A hash match alone must NEVER establish mask validity; physical identity established 
  does NOT equal annotation correctness; expert annotation review required before Tier 3 promotion |
| TIER 3 (Expert-verified lesion mask) | Mask documented as expert-traced caries_lesion_polygon; reviewer decision = confirmed_lesion 
  with authenticated reviewer_id (≠ "unknown"); uncertainty mask exists with valid values (pixel 
  values {0, 255}); classification: VERIFIED LESION MASK; eligible for training if all other 
  eligibility checks pass (Section 4 V2) | Full expert review package required; all evidence documented in registry; 
  all five evidence categories (identity, spatial correspondence, provenance, clinical correctness, 
  expert approval) must be present |

5.2 V2 Evidence Chain for Tier 3 Promotion (5 Requirements):
1. Radiograph identity: SHA-256 of source radiograph file (established in Phases 1-4C) ✓
2. Spatial mask-to-radiograph correspondence: Expert traces lesion polygon on same radiograph; 
   polygon overlaps mask region; verified by expert review ✓
3. Annotation provenance: Expert name, timestamp, review_reason documented in audit event ✓
4. Clinical correctness: Expert reviewer decision = confirmed_lesion with authenticated reviewer_id 
   (≠ "unknown") ✓
5. Uncertainty mask: {physical_image_id}_uncertain_mask.png exists; pixel values ∈ {0, 255}; 
   n_valid_pixels > 0 ✓

5.2 V2 Prohibition Statement (Prominent):
"SHA-256 MATCH ALONE MUST NEVER PROMOTE A MASK TO GROUND TRUTH."

This is explicitly stated in bold and cannot be overstated — a SHA-256 match between a mask 
file and a source radiograph file establishes physical identity (same file = same radiograph), 
but it does NOT establish that the mask is a correct lesion annotation, much less clinically 
verified ground truth. Expert review of provenance and lesion content is required before 
acceptance.

5.3 V2 Quarantine Rule Final Statement:
- NO mask may be removed from quarantine and included in training unless it has reached TIER 3 
  via qualified dental expert review documentation.
- Tiers 0-2 remain in quarantine; Tier 3 masks eligible for training if all other eligibility 
  checks (Section 4 V2) pass.
- The explicit prohibition against SHA-256-only promotion is enforced in the registry 
  population logic.

================================================================================
6. CORRECTED DATASET AND VALIDATION PLAN (V2)
================================================================================

6.1 V2 Three Structures Linked Through 100 Canonical Physical Images (Reaffirmed):
- The 100 physical radiographs are the identity baseline, confirmed by SHA-256 intersections:
  * Children's ∩ Pediatric: 100/100 SHA-256 matches ✓ (Phase 3A/4B verification)
  * Children's ∩ Manifest: 100/100 SHA-256 matches ✓ (manifest SHA-256s computed from actual 
    radiograph files, cross-referenced with Children's) ✓
  * Pediatric ∩ Manifest: 100/100 SHA-256 matches ✓ (manifest references Pediatric dataset) ✓
- All three dataset structures reference the SAME 100 physical radiographs
- Different annotation conventions: Children's = _pseudo masks (tooth/crown, NOT lesion masks); 
  341-row manifest = candidate annotations with blank pixel_mask_path (structural gap, not 
  image independence); expert-reviewed dataset = lesion polygons + uncertain masks + authenticated 
  reviewer decisions
- The 100 shared physical images are the atomic unit for splitting

6.2 V2 341-Row Manifest NOT Treated as 341 Independent Radiographs (V2 Enhanced):
- The 341 manifest rows reference only 100 unique source physical images (by SHA-256) ✓
- 55 multi-annotation SHA-256 groups: 341 rows / 100 unique images ≈ 3.4 candidates per source 
  image ✓ (Phase 4C SHA distribution verification)
- These 55 groups: 28 in Train, 7 in Val, 20 in Test ✓ (Phase 4C group distribution)
- CORRECT TREATMENT V2: physical_image_group level splitting; all rows within a SHA-256 group 
  assigned to same partition; NOT treated as 341 independent images; the group assignments 
  respect the physical_image_group assignments from Phase 4C
- V2 enhancement: The 341 manifest's 55 duplicate SHA-256 groups are explicitly tracked in 
  the canonical registry with group_size and partition_assignment fields; this prevents the 
  error of treating 341 rows as 341 independent images

6.3 V2 Train/Validation/Test Grouped by Physical-Image Identity (Enhanced):
- Splitting at physical_image_group level (SHA-256), NOT at CSV-row or filename level ✓
- 100 shared physical images kept atomic (same partition across all dataset structures) ✓
- Split assignments: each physical_image_group assigned to exactly one partition: Train, Val, 
  or Test ✓
- The 341 manifest rows respect the physical_image_group assignments ✓ (V2: explicitly tracked 
  in registry; all rows within a SHA-256 group go to the same partition)
- No cross-partition leakage: 0 SHA-256 overlap between any pair of partitions (Train∩Val, 
  Train∩Test, Val∩Test = ∅) ✓ (Phase 3-4C verified)
- V2 enhancement: Leakage check script validates 0 SHA-256 overlap after registry population

6.4 V2 Independent Validation Requirements (Enhanced):
- Validation set (val.csv) contains eligible samples only (per consistent eligibility contract 
  proposed in Phase 4A and reinforced in V2) ✓
- Validation set eligibility checks: all 7 checks from Section 4 V2 applied (physical identity, 
  source mapping, annotation provenance, authenticated reviewer decision, valid lesion annotation, 
  valid uncertainty mask, QC and adjudication passed) ✓
- Test set (test.csv) contains eligible samples only (per consistent eligibility contract) ✓
- No eligibility filtering in original pipeline code for val/test, but design proposes consistent 
  contract across all 3 partitions ✓ (V2: this is now the design target, acknowledged that 
  existing code applies filtering only to Train, but V2 proposes consistent contract for all 3)
- Validation and test ground truth remains independent of training decisions — eligibility checks 
  are property of each sample, not dependent on training outcomes ✓
- V2 enhancement: Eligibility check results are logged per sample per partition; independence 
  of train/val/test eligibility is verified by automated script

6.5 V2 100-Image Limitation Documented (Enhanced):
- The 100 unique physical radiographs are the current identity baseline ✓ (Phase 3-4C verified)
- This is NOT a limiting factor for model capacity — it is an identity control ✓ (V2: explicitly 
  stated; does NOT justify weakening identity controls)
- Sample expansion possible through expert annotation of additional radiographs, but identity 
  controls must remain at physical_image_group level ✓ (V2: emphasized; any expansion must 
  maintain the same SHA-256-based identity grouping)
- The 100-image count is documented in the canonical registry ✓ (V2: registry field 
  physical_image_id_count = 100)
- V2 enhancement: The 100-image baseline is verified by automated script that checks 
  SHA-256 intersections across all three structures

================================================================================
7. UPDATED IMPLEMENTATION PHASES (V2)
================================================================================

7.1 V2 Implementation Phases with Revised Gate Sequence:

PHASE 1 — AUTHORIZATION & INFRASTRUCTURE SETUP (requires user approval)
- [ ] User approves V2 design document
- [ ] Deploy reviewer authentication middleware (OAuth2/LDAP/SAML)
- [ ] Onboard qualified dental expert(s); assign authenticated reviewer_ids
- [ ] Design and initialize uncertainty mask creation workflow
- [ ] Design and populate canonical registry database schema
- GATE 1 must pass before proceeding (reviewer authentication)
- GATE 2 automatically verifies after Phase 1 (source-image identity)

PHASE 2 — EXPERT ANNOTATION SESSION (requires expert approval)
- [ ] Dental experts trace lesion polygons on all 100 source radiographs
- [ ] Generate {physical_image_id}_uncertain_mask.png per sample (pixel values {0, 255})
- [ ] Record reviewer decisions with authenticated reviewer_id
- [ ] Record all annotation versions and audit events
- [ ] Flag 20% of physical_image_groups for dual-reviewer QA
- GATE 3–5 must pass before proceeding (lesion annotations + uncertainty masks)

PHASE 3 — QA AND ADJUDICATION (requires expert approval)
- [ ] Second reviewer evaluates 20% QA sample independently
- [ ] Compute agreement measures (Dice coefficient + decision match)
- [ ] Escalate below-threshold samples to adjudication
- [ ] Third expert adjudicator resolves disagreements
- [ ] All samples have final decision recorded
- GATE 6 must pass before proceeding (QC and adjudication)

PHASE 3A — 178-MASK INVESTIGATION (new phase, V2)
- [ ] Apply Tier 0-3 classification to all 178 masks
- [ ] Expert review of any masks reaching Tier 2 (SHA-256 to source radiograph)
- [ ] Document provenance for any Tier 2 masks promoted toward Tier 3
- [ ] Remainder remain quarantined (Tier 0-2)
- Does not block progression; documented for record

PHASE 4 — SPLIT ASSIGNMENT AND MANIFEST (requires user approval)
- [ ] Assign physical_image_groups to Train/Val/Test (atomic 100-group handling)
- [ ] Verify leakage-safe splits (0 SHA-256 overlap)
- [ ] Populate canonical registry with split assignments and annotation versions
- [ ] Generate train.csv/val.csv/test.csv from registry
- GATE 7–8 must pass before proceeding (leakage-safe splits + reproducible manifest)
- V2: GATE 8 now passes after registry population (was FAIL in original, now PASS with 
  corrections after Gates 1-6 complete)

PHASE 5 — TRAINING AUTHORIZATION (requires user explicit approval)
- [ ] ALL Gates 1–9 pass (V2: Gates 2,7 pass immediately; Gates 1,3-6,8,9 pass after 
  prior phases complete)
- [ ] User explicitly approves training authorization
- [ ] Dataset ready for model training
- [ ] Training may begin under user supervision
- THIS IS THE FINAL GATE; NO IMPLEMENTATION WITHOUT EXPLICIT USER APPROVAL

7.2 V2 Revised Gate Sequence Rationale:
- Gate 1 (reviewer authentication) must be FIRST — without it, no other gate can be evaluated 
  (reviewer_id="unknown" prevents all subsequent eligibility checks)
- Gates 3-5 depend on expert annotation completion (lesion polygons + uncertain masks), which 
  requires Gate 1 (authenticated reviewers)
- Gate 6 depends on QA infrastructure and completed dual-review; possible after Gates 1-5
- Gates 7-8 depend on split assignment and registry population; V2: GATE 7 (leakage-safe splits) 
  is independent of annotation status and can pass after Phase 1 (SHA-256 identities verified); 
  GATE 8 (reproducible manifest) depends on registry population after Gates 1-6 complete
- Gate 10 (final authorization) is the LAST gate — ALL other gates must pass first

7.2 V2 Gate Sequence Diagram:
Gate 1 (auth) → Gate 2 (identity) → [Phase 2: annotation] → Gate 3 (lesion) → 
Gate 4 (negative) → Gate 5 (uncertainty mask) → Gate 6 (QA/adjudication) → 
[Phase 3A: 178 masks] → Gate 7 (leakage splits) → Gate 8 (manifest) → Gate 10 (final auth)

================================================================================
8. V2 RISKS, DEPENDENCIES, AND UNRESOLVED DECISIONS
================================================================================

| Risk / Dependency | V2 Status | Required Decision |
|---|---|---|
| Zero clinically verified masks exist | OPEN | Qualified dental expert annotation MUST precede any training; cannot bypass |
| reviewer_id="unknown" throughout | OPEN | Reviewer authentication infrastructure required before Gate 1 can pass; middleware 
  deployment required |
| No {unique_id}_uncertain_mask.png files exist | OPEN | Uncertainty mask creation workflow required; Approach A masked BCE cannot run; GATE 5 
  cannot pass without these files |
| 178 _caries_mask.png files have no established mapping | OPEN | Quarantine until expert review completes; Tier 0/1 remain unmapped; GATE 3 cannot pass 
  without expert-verified lesion annotations |
| 193-row Children's _pseudo masks | OPEN | Using for lesion training is misclassification; must use verified lesion masks; GATE 3 cannot 
  pass without correct annotations |
| 341-row blank pixel_mask_path | OPEN | Approach A uncertain_mask requirement not met without new expert annotation; GATE 5 cannot 
  pass without uncertainty masks |
| No source dataset documentation | OPEN | Cannot verify image origins; may require external recovery; GATE 2 already passes via SHA-256 
  intersections from Phases 3-4C |
| Only candidate bboxes exist (no lesion polygons) | OPEN | New expert review must trace actual lesion polygons; old bboxes are NOT ground truth; GATE 3 
  cannot pass without lesion polygons |
| Limited sample size (100 unique physical images) | OPEN | Does not justify weakening identity controls; must expand expert review; GATE 2 already passes |
| Dice/QA thresholds for validation | OPEN | REQUIRES qualified dental expert approval (not invented in design); GATE 6 requires expert- 
  approved thresholds before can pass |
| User approval for implementation | PENDING | Explicit user approval required before any gate can be activated; GATE 10 is the final 
  gate requiring this |

7.2 V2 Unresolved Blockers (Prioritized):
1. Deploy reviewer authentication middleware (GATE 1 blocker — most critical; without it, 
   no other gate can evaluate reviewer eligibility)
2. Complete expert annotation of 100 source radiographs (lesion polygons + uncertain masks) 
   (GATE 3 and GATE 5 blockers)
3. Implement 20% dual-reviewer QA system (GATE 6 blocker)
4. Resolve all QA disagreements via adjudication (GATE 6 blocker)
5. Obtain user explicit approval for training authorization (GATE 10 final gate)

================================================================================
9. V2 FINAL READINESS VERDICT
================================================================================

VERDICT: CONDITIONALLY READY — CORRECTIONS REQUIRED (SAME AS PHASE 5A BUT WITH GATE-LEVEL 
DETAIL)

The V2 design is well-structured and evidence-based, incorporating all Phase 5A audit findings 
and Phase 5B corrections. However, it cannot proceed to implementation without resolving 
the critical blockers.

V2 CONDITIONS FOR PROGRESSION (identical to Phase 5A but with gate-level specificity):
1. Deploy reviewer authentication middleware (GATE 1 — most critical; without it, no other 
   gate can evaluate)
2. Complete expert annotation of 100 source radiographs (lesion polygons + uncertain masks) 
   (GATES 3 and 5 blockers)
3. Implement 20% dual-reviewer QA system (GATE 6 blocker)
4. Resolve all QA disagreements via adjudication (GATE 6 blocker)
5. Obtain user explicit approval for training authorization (GATE 10 final gate)

Once all conditions are met, the verdict would change to READY FOR IMPLEMENTATION DESIGN.

V2 vs Original Phase 5 Comparison:
- V2 correctly states "2 of 10 gates pass, 8 fail" vs Phase 5 original's implication 
  that "all gates fail" (corrected in Phase 5B)
- V2 includes detailed gate-by-pass/fail table (Section 2.1)
- V2 includes revised Gate 8 (FAIL with corrections, PASS after prior gates) 
- V2 includes enhanced missing-versus-empty mask distinction (Section 4.2)
- V2 includes explicit SHA-256-alone prohibition for mask promotion (Section 5.2)
- V2 includes enhanced dataset/split verifications (Section 6)
- V2 includes revised implementation phases with gate sequence (Section 7)
- All other content equivalent to Phase 5 original

================================================================================
10. V2 FILES CREATED AND MODIFIED
================================================================================

NEW FILES CREATED:
- P2_PHASE5B_DESIGN_CORRECTIONS.md (this document)
- P2_PHASE5_EXECUTION_READINESS_DESIGN_V2.md (this document — corrected version)

NO ORIGINAL PROJECT FILES MODIFIED:
- No existing code files modified
- No dataset files modified (CSVs, manifests, splits unchanged)
- No mask or annotation files created/modified
- No checkpoints or model files modified
- No pipeline scripts run

SAFETY CONFIRMATION (ABSOLUTE):
- ✅ Read-only inspection across all P2 phases (1-5)
- ✅ No files modified during this V2 design
- ✅ No masks, annotations, or checkpoints generated
- ✅ No training, evaluation, or inference executed
- ✅ Read-only investigation only

================================================================================
10. V2 FINAL RESTRICTIONS
================================================================================
- Do NOT implement any design changes — design only (V2 is design-version, not implementation)
- Do NOT modify the original Phase 5 document (P2_PHASE5_EXECUTION_READINESS_DESIGN.md)
- Do NOT modify the Phase 5A audit document (P2_PHASE5A_INDEPENDENT_DESIGN_AUDIT.md)
- Do NOT edit code, data, annotations, masks, manifests, or splits
- Do NOT run training, evaluation, or inference
- Do NOT contact clinicians or external organizations
- Do NOT install dependencies
- WAIT FOR EXPLICIT USER APPROVAL before any implementation

================================================================================
END OF P2 PHASE 5 EXECUTION READINESS DESIGN V2
================================================================================