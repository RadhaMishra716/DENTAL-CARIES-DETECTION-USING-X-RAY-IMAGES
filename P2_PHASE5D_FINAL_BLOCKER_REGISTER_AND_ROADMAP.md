P2 PHASE 5D — FINAL BLOCKER RECONCILIATION AND APPROVAL ROADMAP
================================================================================

DESIGN AND PLANNING ONLY — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE
================================================================================
- Read-only inspection of all P2 Phase 1-5C documents
- No source-code modifications
- No dataset, CSV, manifest, split, mask, annotation, or checkpoint modifications
- No authentication implementation
- No reviewer onboarding
- No clinician contact or external engagement
- No training, evaluation, or inference
- No dependency installation
- No training authorization
- New roadmap document only; no earlier reports overwritten
- Wait for explicit user approval before beginning any implementation stage

================================================================================
1. REVIEW ALL EXISTING P2 EVIDENCE
================================================================================

1.1 P2 Phase 1-4C Evidence Summary (ESTABLISHED, READ-ONLY):
--------------------------------------------------------------------------------
| Phase | Key Finding | Status |
|---|---|---|
| Phase 1 | Training pipeline structurally sound; splits integrity-verified (0 SHA-256 \n  overlap between Train/Val/Test); zero masks clinically verified | PARTIALLY VERIFIED — Gates 2,7 pass; other gates require annotation |
| Phase 2 | 178 _caries_mask.png files inventoried (120 Train + 29 Val + 29 Test); 0/178 \n  maps to manifest or pseudo masks by SHA-256; no row-level mapping | TIER 0-3 QUARANTINE DESIGN CONFIRMED |
| Phase 3 | Existing ground truth NOT established — new expert-reviewed dataset REQUIRED | CONFIRMED — all critical blockers remain |
| Phase 4A | Corrected eligibility matrix; confirmed_negative path added; exact uncertainty- \n  mask semantics; dual-reviewer QA protocol | DESIGN CORRECTIONS INCORPORATED INTO V2 |
| Phase 4B | Same 100 images VERIFIED across Children's↔Pediatric by SHA-256; 341-row manifest \n  also shares the 100 physical radiographs | VERIFIED — Gates 2,7 pass |
| Phase 4C | All THREE structures (Children's, Pediatric, 341-row manifest) PROVEN to contain \n  the SAME 100 physical radiographs; zero cross-dataset leakage | FULLY VERIFIED — Gates 2,7 pass |

1.2 Phase 5 Original Design (10 AUTHORIZATION GATES):
--------------------------------------------------------------------------------
- Gates 1-10 defined with pass/fail conditions
- Original finding: implication that "all gates fail" (CORRECTED in Phase 5A to "2 pass, 8 fail")
- Gates 2 and 7 PASS with existing evidence
- Gates 1, 3, 4, 5, 6, 8, 9, 10 FAIL

1.3 Phase 5A Independent Design Audit:
--------------------------------------------------------------------------------
- Verified: 2 of 10 gates pass (Gates 2, 7), 8 fail
- Identified all critical blockers
- Confirmed Phase 5B corrections technically precise
- No new evidence developed; audit read-only

1.4 Phase 5B Design Corrections:
--------------------------------------------------------------------------------
- Gate 8 reconciliation: "FAIL (with corrections)" — registry can populate after prior gates pass
- Gate 10 reconciliation: Explicit "2 of 10 gates pass, 8 fail" (not "all fail")
- Reviewer authentication: Production requirements specified, not deployed
- Annotation eligibility: Separate rules for 5 categories; missing vs empty mask distinction
- 178-mask quarantine: SHA-256 match alone NEVER promotes to ground truth; Tier 3 requires expert review
- Dataset/validation plan: 100 canonical physical images; 341 manifest NOT treated as 341 independent images
- All corrections verified as technically precise in Phase 5C

1.5 Phase 5 V2 Design:
--------------------------------------------------------------------------------
- Updated gate statuses with V2 corrections
- Enhanced annotation eligibility rules
- Improved missing-versus-empty mask distinction
- Explicit SHA-256-alone prohibition for mask promotion
- Enhanced dataset/split verifications
- Revised implementation phases with gate sequence

1.6 Phase 5C Final Sign-off Audit:
--------------------------------------------------------------------------------
- Verdict: NOT READY — MAJOR CORRECTIONS REQUIRED
- 2 of 10 gates PASS (Gates 2, 7), 8 FAIL
- All Phase 5B corrections verified as technically precise and consistent
- 30+ specific sub-blockers identified across 8 failing gates
- Training authorization status: NOT AUTHORIZED

================================================================================
2. RESOLVE THREE REPORTING AMBIGUITIES
================================================================================

### A. Gate 9 — Independent Validation Readiness

| Aspect | Clarification |
|---|---|
| Eligibility rules documented in design | YES — V2 Section 4 and Section 6 propose consistent 7-check eligibility contract across all 3 partitions |
| Eligibility checks implemented in software | NOT YET — design specifies checks but no software implementation exists; annotation_api.py and train.py/evaluate_one_epoch have not been updated with V2 eligibility logic |
| Eligibility checks actually executed against Train/Validation/Test | NOT EXECUTED — 0 eligibility checks have been run against any partition; no canonical registry exists to run checks against |
| Evidence proving their correct execution | NONE — no eligibility checks have been implemented or executed; design documents specify requirements but system state has no execution evidence |

**RESOLUTION**: Gate 9 is FAIL because eligibility rules are documented but NOT implemented in software and NOT executed against any partition. The design documents the rules (Evidence-backed), but the system does not execute them. This is a software implementation gap, not a design gap.

---

### B. Gate 10 — Final Authorization

| Aspect | Status |
|---|---|
| Technical prerequisites | 2 of 10 gates pass (Gates 2, 7); 8 fail with specific blockers identified |
| User authorization | NOT OBTAINED — explicit user approval required and not obtained |
| Training authorization | NOT AUTHORIZED — multiple gates fail; user approval not obtained; cannot override technical failures |

**Precise Statuses**:
- Technical prerequisites: FAIL (8 of 10 gates fail; only Gates 2, 7 pass)
- User authorization: BLOCKED (user explicit approval not obtained; required before Gate 10 can pass)
- Training authorization: NOT AUTHORIZED (multiple technical gates fail + user approval not obtained)

**Critical Separation**: Missing user approval is NOT classified as a technical implementation defect. It is an authorization gap that exists independently of the technical gate statuses. Even if all 10 gates passed, user approval would still be required before training authorization.

---

### C. Existing Mask Structures

| Structure | Classification | Actual Blocker |
|---|---|---|
| **193 pseudo-masks** (Children's dataset) | TOOTH/CRROWN pseudo-ground-truth, EXCLUDED from lesion training by design | Blocker: Using these for lesion training would be misclassification — they are not caries-lesion masks. Resolution requires correct CSV selection AND expert-verified lesion annotations. CSV selection alone does not solve it; new expert annotation required. |
| **178 quarantined masks** (caries_masks/ directory) | TIER 0-3 classification established; SHA-256 match alone never promotes to ground truth | Blocker: No established source-image mapping for any of 178 masks; provenance unverified; expert review required at Tier 3 before any mask can be included. Filename patterns or SHA-256 matches alone are insufficient. |
| **341-row manifest** (candidate_caries_manifest.csv) | 314 dental_cares + 27 negative_control; ALL 314 dental_cares have blank pixel_mask_path | Blocker: Approach A masked BCE requires uncertain_mask.png which doesn't exist; manifest structurally incompatible with Approach A without expert annotation and mask creation. Blank pixel_mask_path is a structural gap, not a data recovery failure. |

**Key Distinction**: Each mask structure has a different blocker type:
- Pseudo-masks: Wrong ground-truth category (misclassification blocker)
- Quarantined masks: Unverified provenance (evidence blocker)
- Manifest: Structural incompatibility (design gap blocker)

CSV selection alone cannot solve any of these — each requires distinct resolution path.

================================================================================
3. SINGLE BLOCKER REGISTER
================================================================================

| Blocker ID | Description | Evidence | Impact | Required Resolution | Software Automation | Expert Required | Dependencies | Completion Evidence | Approval Required |
|---|---|---|---|---|---|---|---|---|---|
| **BLOCKER-01** | No clinically verified masks exist | 0/178 masks have established provenance; no lesion polygons traced; 73 labelme images have only candidate bboxes | Gates 3, 4, 5, 6, 8, 9, 10 all FAIL; no sample can be declared ground truth without expert annotation | Complete expert annotation of 100 source radiographs (lesion polygons + uncertain masks) | NO — requires human expert annotation | YES — qualified dental expert must trace polygons and generate uncertainty masks | GATE 1 (reviewer auth) must pass first; then Phase 2 expert annotation | None yet (blocker is active) | Design planning approval + user approval before training |
| **BLOCKER-02** | reviewer_id="unknown" throughout — no authenticated reviewer infrastructure | annotation_api.py get_reviewer_id_from_context() returns "unknown" (explicitly disclaimed as development placeholder, lines 112-113); no authentication middleware deployed | Gate 1 FAIL; all other gates dependent on reviewer authentication cannot evaluate | Deploy authentication middleware (OAuth2/LDAP/SAML); onboard qualified dental experts with authenticated reviewer_ids | NO — requires infrastructure deployment | YES — expert onboarding requires credential verification; reviewer_ids must be authenticated (not "unknown") | GATE 1 must pass first; middleware deployment requires user approval | None yet (blocker is active) | Design planning approval + user approval for middleware deployment |
| **BLOCKER-03** | No {unique_id}_uncertain_mask.png files exist anywhere in filesystem | Design specifies {physical_image_id}_uncertain_mask.png with pixel values {0, 255}; n_valid_pixels > 0 requirement; valid_mask = (uncertain_mask == 0); NO files found in any directory search | Gate 5 FAIL; Approach A masked BCE cannot run without uncertain masks; Gates 5, 8, 9, 10 all dependent on Gate 5 passing | Create uncertainty mask creation workflow; generate {physical_image_id}_uncertain_mask.png for all 100 physical images with valid {0, 255} pixel values | PARTIALLY — script can generate masks if expert provides boundary annotations, but pixel value semantics require expert oversight | YES — expert must define which pixels are "certain" vs "uncertain"; n_valid_pixels > 0 requirement means all-255 mask (n_valid=0) not useful; all-0 mask (n_valid=total_pixels) is valid but must be justified per sample | GATE 1 must pass first; expert annotation must complete lesion polygons first (uncertain margins defined during annotation) | None yet | Design planning approval + user approval |
| **BLOCKER-04** | 178 _caries_mask.png files have no established source-image mapping | Phase 2 SHA-256 comparison: 0/178 maps to manifest or pseudo masks by SHA-256; no row-level mapping established; Tier 0-3 quarantine system in place | Gates 3, 8, 9, 10 all FAIL; masks remain quarantined; Tier 2 (SHA-256 to source) establishes physical identity but NOT annotation correctness | Expert provenance review of all 178 masks; apply Tier 0-3 classification; only Tier 3 masks (expert-verified lesion masks with authenticated reviewer_id and valid uncertainty mask) eligible for training | NO — SHA-256 match alone never establishes mask validity per quarantine design; promotion from Tier 2 to Tier 3 requires expert review | YES — qualified dental expert must review each mask's lesion content, provenance, and clinical correctness; document in registry | GATE 1 must pass first; Tier 2 mapping (SHA-256 identity) can be established without auth, but Tier 3 promotion requires auth; registry population requires prior gates | Tier 0-2 masks remain quarantined; Tier 3 masks documented in canonical registry | Design planning approval + user approval before any mask promotion |
| **BLOCKER-05** | 193-row Children's _pseudo masks misclassified as lesion masks | PROJECT_DOCUMENTATION.md §3.1: "193-row dataset contains tooth-crown pseudo-masks, not clinically verified dental caries lesion masks"; metrics (Dice 92.29%, IoU 85.80%) measured against pseudo-masks, NOT verified lesion masks | Gate 3 FAIL; using pseudo-masks for lesion training would be misclassification; design correctly distinguishes them but system may inadvertently use them | Correct CSV selection for training; replace/augment with verified lesion annotations; document that pseudo-masks excluded from lesion training by design | NO — CSV selection change alone does not create verified lesion masks; new expert annotation required to trace actual lesion polygons | YES — qualified dental expert must trace lesion polygons on source radiographs; pseudo-masks cannot be converted to lesion masks; must create new lesion ground truth | GATE 1 must pass first; new expert annotation required before CSV can be correctly selected | Create new verified-lesion CSV; document that pseudo-masks excluded | Design planning approval + user approval before training with correct ground truth |
| **BLOCKER-06** | 341-row manifest blank pixel_mask_path for all 314 dental_cares | Phase 1-4A: All 314 dental_cares have blank pixel_mask_path; Approach A masked BCE requires {physical_image_id}_uncertain_mask.png which doesn't exist per manifest spec; structural mismatch: pixel_mask_path blank vs uncertain_mask.png requirement | Gate 5 FAIL; Approach A structurally incompatible without expert annotation and mask creation; blank pixel_mask_path is design gap, not data recovery failure | Expert annotation to create uncertain masks; update manifest or design workflow to handle blank pixel_mask_path; or redesign Approach A contract for manifest rows | PARTIALLY — software can be updated to handle blank pixel_mask_path as "no uncertain regions" (generate all-0 uncertain mask), but this requires expert verification that no uncertain regions exist per sample | YES — expert must review each of 314 dental_cares to confirm whether uncertain regions exist; if uncertain regions exist, must create uncertain masks; if no uncertain regions, all-0 mask is valid | GATE 1 must pass first; expert annotation of 100 source radiographs (Phase 2) must complete first, then manifest rows can be evaluated | Update manifest eligibility logic or generate uncertain masks for manifest-referenced images | Design planning approval + user approval |
| **BLOCKER-07** | No source dataset documentation (URL, version, publisher) exists | Throughout all P2 phases (1-5C): No download URLs, version numbers, or publisher citations found for any of the three dataset structures (Children's, Pediatric, 341-row manifest) | Gates 1, 2 verification impacted; cannot verify image origins; may require external recovery; but GATE 2 passes via SHA-256 intersections from Phases 3-4C | Document image origins if possible; or explicitly note that origins are unknown and identity is established via SHA-256 rather than source metadata | NO — cannot verify origins without documentation; identity must remain established via SHA-256 intersections (already verified in Phases 3-4C) | NO — provenance documentation requires external sources not available in current project | GATE 2 already passes via SHA-256 intersections; this blocker does not prevent gate passage but limits full provenance verification | Document: "Image identity established via SHA-256 intersections; origin documentation unavailable" | Design planning approval; user approval if external engagement sought |
| **BLOCKER-08** | Only candidate bboxes exist (no lesion polygons) | Phase 2: 73 labelme review workspace images contain only caries_candidate_bbox rectangles; NO caries_lesion_polygon shapes actually traced (protocol "GUIDE ONLY" present but not followed); CLINICAL_ANNOTATION_PROTOCOL.md §4 instruction present but not followed | Gates 3, 4, 8, 9, 10 all FAIL; lesion ground truth required for all gates involving lesion annotations; candidate bboxes are NOT lesion annotations | New expert review must trace actual lesion polygons (caries_lesion_polygon) on 100 source radiographs; old bbox data is NOT ground truth; must create new lesion annotations from scratch | NO — candidate bboxes cannot be converted to lesion polygons; polygons must be traced by expert reviewer | YES — qualified dental expert must trace lesion polygons; this is primary blocker for Gate 3 and all dependent gates | GATE 1 must pass first; expert onboarding required before annotation; annotation workflow must follow CLINICAL_ANNOTATION_PROTOCOL.md §4 | Create new lesion polygon annotations for all 100 physical images; old bbox data documented as "not ground truth, guide only" | Design planning approval + user approval before expert annotation engagement |
| **BLOCKER-09** | Limited sample size (100 unique physical images) does not justify weakening identity controls | Phase 3-4C: 100 unique physical radiographs confirmed shared across all three structures via SHA-256 intersections; design explicitly states "limited sample size does NOT justify weakening identity controls" | GATE 2 passes; but design principle risk: if sample were expanded incorrectly, identity controls could be compromised | Document 100-image baseline; any sample expansion must maintain SHA-256-based identity grouping at physical_image_group level; do not reduce identity controls to accommodate sample size | YES — automated scripts can verify SHA-256 intersections; sample expansion possible while maintaining identity controls; but current 100-image count is the verified baseline | NO — sample size determination requires expert decision; cannot automate the tradeoff between sample size and identity control strength | GATE 2 already passes; this blocker is a design principle, not a gate failure; must be documented and upheld | Document: "100 unique physical images = current identity baseline; expansion must maintain SHA-256-based physical_image_group identity controls" | Design planning approval; user approval if sample expansion proposed |
| **BLOCKER-10** | Dice/QA thresholds require dental expert approval | Phase 5A/5C: Dice ≥ 0.70 OR exact decision match → sample accepted (REQUIRES qualified dental expert approval, not invented in design); Dice < 0.70 AND no exact decision → escalate to adjudication | Gate 6 FAIL (no QA infrastructure); but even if QA infrastructure existed, threshold values (0.70, decision match criteria) require expert determination | Establish Dice acceptance threshold and decision agreement criteria with qualified dental expert; document these as expert-approved values, not design-invented | YES — software can compute Dice coefficients and decision matches; but threshold values must be set by expert | YES — qualified dental expert must approve Dice threshold and decision agreement criteria | QA infrastructure (Gate 6) must pass first; then expert determination of thresholds; adjudication process requires expert involvement | QA system implementation; then expert meeting to set thresholds; adjudication protocol documented | Expert-determined Dice threshold and QA agreement criteria; documented in QA protocol | Design planning approval + user approval + expert engagement for threshold determination |

================================================================================
4. STAGED ROADMAP
================================================================================

## STAGED ROADMAP — 8 INDEPENDENTLY APPROVED STAGES

Each stage has explicit acceptance criteria, risks, dependencies, and required approvals. No stage proceeds without its required approvals.

---

### STAGE A: Reviewer Authentication Requirements and Feasibility

| Field | Specification |
|---|---|
| **Objective** | Deploy authentication middleware and onboard qualified dental experts with authenticated reviewer_ids (replace "unknown") |
| **Inputs** | - Current annotation_api.py with `reviewer_id="unknown"`<br>- Project directory structure<br>- Existing audit event files (JSONL)<br>- Design documents specifying authentication requirements |
| **Deliverables** | - Deployed authentication middleware (OAuth2/LDAP/SAML integration)<br>- Onboarded qualified dental expert(s) with unique reviewer_ids<br>- Updated annotation_api.py accepting authenticated reviewer_id from session middleware<br>- Audit trail capability with reviewer attribution<br>- Documentation of reviewer authentication flow |
| **Acceptance Criteria** | - Authentication middleware live and tested<br>- at least 1 qualified expert onboarding complete with authenticated reviewer_id (≠ "unknown")<br>- API calls with authenticated reviewer_id accepted; unauthenticated ("unknown") rejected<br>- Append-only audit history with reviewer attribution functional<br>- Session management (expiry, revocation) operational |
| **Risks** | - Middleware deployment may require infrastructure changes not currently in scope<br>- Expert onboarding requires credential verification process<br>- Session management on Windows platform may have OS-specific considerations |
| **Human/Expert Dependencies** | - Qualified dental expert(s) willing to undergo onboarding<br>- Credential verification process (DDS/DMD or equivalent)<br>- User approval for middleware deployment |
| **Implementation Required** | YES — middleware deployment, API updates, session management |
| **Explicit Approval Needed Before Starting** | - User approval for authentication infrastructure deployment<br>- Decision on authentication middleware technology stack (OAuth2/LDAP/SAML)<br>- Commitment to onboard at least 1 qualified expert |

---

### STAGE B: Expert Annotation Workflow Preparation

| Field | Specification |
|---|---|
| **Objective** | Prepare expert annotation workflow: lesion polygon tracing, uncertainty mask generation, reviewer decision recording for 100 source radiographs |
| **Inputs** | - Authenticated reviewer(s) from Stage A<br>- 100 source radiograph files (Dental dataset/Children's + Pediatric)<br>- CLINICAL_ANNOTATION_PROTOCOL.md §4 (lesion polygon tracing instructions)<br>- LabelMe or CVAT annotation software<br>- Canonical registry database schema (design only, not implemented)<br>- V2 eligibility rules (Sections 3-4) |
| **Deliverables** | - Lesion polygon annotations (caries_lesion_polygon) on all 100 radiographs<br>- {physical_image_id}_uncertain_mask.png for each sample (pixel values {0, 255})<br>- Reviewer decisions recorded with authenticated reviewer_id<br>- Annotation versions and audit events recorded<br>- Canonical registry entries populated (design; implementation in later stage) |
| **Acceptance Criteria** | - Lesion polygon drawn on each of 100 radiographs per protocol<br>- Uncertainty mask generated per sample with valid {0, 255} pixel values<br>- n_valid_pixels > 0 for each mask (or all-0 mask justified per sample)<br>- Reviewer decision (confirmed_lesion/confirmed_negative/uncertain/requires_expert_review) recorded per sample<br>- reviewer_id authenticated (≠ "unknown") for each decision<br>- Annotation version v1 recorded; increment system documented |
| **Risks** | - Expert availability and timeline uncertainty<br>- Ambiguous lesion boundaries may require uncertain_margin flag annotation<br>- Uncertainty mask pixel value semantics require expert definition per sample |
| **Human/Expert Dependencies** | - Qualified dental expert time commitment (≥ 100 radiographs × annotation time per image)<br>- Annotation software (LabelMe/CVAT) access and proficiency<br>- Reviewer authentication from Stage A must be operational first |
| **Implementation Required** | YES — annotation workflow setup, expert annotation sessions, mask generation scripts |
| **Explicit Approval Needed Before Starting** | - User approval for expert annotation engagement<br>- Reviewer authentication fully operational from Stage A<br>- Annotation software licensed and accessible<br>- Expert availability confirmed and committed |

---

### STAGE C: Clinical Annotation and Negative-Sample Review

| Field | Specification |
|---|---|
| **Objective** | Complete expert annotation of all 100 source radiographs: confirmed-lesion and confirmed-negative cases; record reviewer decisions with full provenance |
| **Inputs** | - Authenticated expert(s) from Stage A<br>- 100 source radiographs with lesion polygon annotations from Stage B<br>- Uncertainty masks from Stage B<br>- V2 confirmed-negative eligibility criteria (Section 4.1)<br>- Empty mask protocol (all zeros, dimensions match radiograph 2000×942) |
| **Deliverables** | - Confirmed-lesion decisions with lesion polygons and uncertainty masks<br>- Confirmed-negative decisions with empty lesion masks (all zeros) and uncertainty masks<br>- Reviewer decisions with authenticated reviewer_id, timestamp, evidence_reference<br>- Annotation versions and revision history<br>- Canonical registry entries for all 100 physical_image_groups |
| **Acceptance Criteria** | - Every confirmed_lesion sample: lesion polygon + uncertainty mask with valid {0,255} + reviewer_id authenticated ≠ "unknown"<br>- Every confirmed_negative sample: empty lesion mask (all zeros, 2000×942) + uncertainty mask with valid {0,255} + reviewer_id authenticated ≠ "unknown"<br>- No sample has missing uncertainty mask (INELIGIBLE per Gate 5)<br>- n_valid_pixels > 0 for all eligible samples (or all-0 mask with justification)<br>- Canonical registry populated with all 100 physical_image_groups and split assignments |
| **Risks** | - Some radiographs may have no lesion (naturally confirmed-negative); must be correctly identified and documented<br>- Uncertain boundary cases require uncertain_margin flag and partial uncertain mask<br>- Expert may disagree on negative cases; adjudication pathway needed |
| **Human/Expert Dependencies** | - Qualified dental expert time for reviewing all 100 radiographs for negative cases<br>- Adjudication process if expert disagreements occur<br>- Uncertain margin identification and flagging |
| **Implementation Required** | YES — expert annotation sessions for confirmed-negative cases; uncertainty mask validation; registry population |
| **Explicit Approval Needed Before Starting** | - User approval for continued expert annotation phase<br>- Reviewer authentication from Stage A operational<br>- Completion of Stage B (lesion polygon + uncertainty mask annotation)<br>- Adjudication protocol agreed upon (or process for expert disagreement) |

---

### STAGE D: Uncertainty-Mask and QC Workflow

| Field | Specification |
|---|---|
| **Objective** | Implement uncertainty-mask quality control workflow: pixel value validation, n_valid_pixels calculation, dimension verification, QC preview generation |
| **Inputs** | - All 100 uncertainty masks from Stage B/C<br>- Source radiograph dimensions (2000×942 verified)<br>- V2 uncertainty mask specifications (Section 4.3): pixel values {0, 255} only<br>- valid_mask = (uncertain_mask == 0) formula<br>- n_valid_pixels = count(uncertain_mask == 0)<br>- QC preview generation script requirements |
| **Deliverables** | - Automated validation script: checks pixel values ∈ {0, 255}; reports any invalid values<br>- n_valid_pixels calculation per sample<br>- Dimension verification: all masks match 2000×942<br>- QC preview images (radiograph + lesion polygon overlay + uncertainty mask)<br>- Annotation version tracking (v1, v2, ...) for corrections<br>- Audit events for any mask corrections or updates |
| **Acceptance Criteria** | - 100% of 100 uncertainty masks have pixel values ∈ {0, 255} only (automated validation passes)<br>- n_valid_pixels calculated and > 0 for all eligible samples (or all-0 mask with documented justification)<br>- All masks dimensions match 2000×942 exactly (automated dimension check passes)<br>- QC preview generated per sample; visually inspectable<br>- Any mask with invalid pixel values flagged and re-generated<br>- Correction workflow: annotation_version incremented (v1 → v2) for any mask updates; audit event retained |
| **Risks** | - Malformed masks (values outside {0, 255}) may exist from initial annotation<br>- n_valid_pixels = 0 cases (all-255 mask) will batch-skipped; must be re-annotated<br>- Dimension mismatches if masks not generated at original resolution |
| **Human/Expert Dependencies** | - Initial mask generation already done in Stage B; QC checks verify existing masks<br>- Expert oversight for any mask re-generation decisions<br>- Script maintenance and validation |
| **Implementation Required** | YES — QC validation scripts; dimension checks; n_valid_pixels calculation; preview generation; correction workflow |
| **Explicit Approval Needed Before Starting** | - User approval for QC workflow implementation<br>- Completion of Stage C (all 100 samples have annotated uncertainty masks)<br>- Access to annotation software for any mask re-generation<br>- Script development environment |

---

### STAGE E: Dual-Review QA and Adjudication

| Field | Specification |
|---|---|
| **Objective** | Implement 20% stratified dual-reviewer QA process; compute agreement measures (Dice + decision match); adjudicate below-threshold disagreements via third expert reviewer |
| **Inputs** | - All 100 annotated samples from Stage C (lesion polygons + uncertainty masks + reviewer decisions)<br>- V2 dual-reviewer QA protocol (Section 2.8): stratified sampling by class, source dataset, lesion area, boundary ambiguity; seed = physical_image_id<br>- Two independent dental reviewers (or one reviewer + adjudicator)<br>- Dice coefficient computation script<br>- Adjudication protocol and third-expert reviewer |
| **Deliverables** | - 20% QA sample flagged (20 physical_image_groups, stratified by class/dataset/difficulty)<br>- Reviewer 2 independent evaluation of same 20 samples; decisions, masks, review_reasons recorded<br>- Dice coefficient computed per pair; decision agreement (exact match vs. partial)<br>- Agreement threshold determination: Dice ≥ 0.70 OR exact decision match → sample accepted; Dice < 0.70 AND no exact decision → escalate<br>- Adjudication decisions for below-threshold samples; third expert reviewer record<br>- All 100 samples have final decision recorded (initial reviewer + QA + adjudication if needed) |
| **Acceptance Criteria** | - 20% QA sample (20/100) evaluated by second reviewer with all records complete<br>- Agreement measures computed: Dice coefficient + decision match per sample<br>- Below-threshold samples escalated to adjudication (Dice < 0.70 AND no exact decision)<br>- Adjudicator decisions recorded for all escalated samples<br>- 100% of 100 samples have final decision: confirmed_lesion, confirmed_negative, uncertain, or requires_expert_review<br>- QA records and adjudication decisions retained in append-only audit history |
| **Risks** | - Below-threshold agreement may be high if lesions are unambiguous; threshold meaning must be interpreted by expert<br>- Reviewer 2 blindness to Reviewer 1's decision must be maintained<br>- Adjudicator availability if multiple disagreements occur |
| **Human/Expert Dependencies** | - Two qualified dental reviewers (or one reviewer + adjudicator)<br>- Adjudicator (third expert) if disagreements occur<br>- Pseudorandom sample selection script (seed = physical_image_id for reproducibility)<br>- Dice computation script |
| **Implementation Required** | YES — QA infrastructure; stratified sampling script; Dice computation; adjudication protocol; two/three reviewer coordination |
| **Explicit Approval Needed Before Starting** | - User approval for QA infrastructure deployment<br>- Completion of Stage D (all 100 uncertainty masks validated, all 100 samples annotated)<br>- Two/three qualified dental reviewers available and committed<br>- Adjudicator identified (if needed, different from initial reviewers)<br>- Dice threshold determination by dental expert (separate approval event) |

---

### STAGE F: Canonical Registry and Leakage-Safe Split Generation

| Field | Specification |
|---|---|
| **Objective** | Populate canonical registry with physical_image_groups, split assignments, reviewer decisions, annotation versions; generate leakage-safe Train/Val/Test splits; verify 0 SHA-256 overlap between partitions |
| **Inputs** | - All 100 physical_image_groups with SHA-256 identity (established Phases 3-4C)<br>- All 100 samples with reviewer decisions from Stage C<br>- All 100 uncertainty masks validated from Stage D<br>- QA/adjudication decisions from Stage E<br>- V2 split assignment design (physical_image_group level, not CSV-row level)<br>- SHA-256 intersection verification script |
| **Deliverables** | - Canonical registry database populated with: physical_image_id (SHA-256), source_datasets, source_paths, splits (Train/Val/Test), reviewer_decision, annotation_version, n_annotations, n_reviewer_decisions, review_status, last_reviewer_id, last_review_timestamp<br>- train.csv, val.csv, test.csv generated from registry (341 manifest rows + 100 physical images, with 55 multi-annotation SHA-256 groups properly accounted for)<br>- Leakage verification: SHA-256 intersection between all partition pairs = ∅ (automated check passes)<br>- 100 physical images kept atomic (same partition across all dataset structures)<br>- 341 manifest rows respect physical_image_group assignments (55 groups: 28 Train, 7 Val, 20 Test) |
| **Acceptance Criteria** | - Canonical registry complete with all 100 physical_image_groups and all fields populated<br>- train.csv/val.csv/test.csv generated and consistent with registry<br>- 0 SHA-256 overlap between Train∩Val, Train∩Test, Val∩Test (automated verification passes)<br>- 100 shared physical images atomic (all in same partition across Children's↔Pediatric↔manifest)<br>- 341 manifest rows: 55 SHA-256 groups assigned respecting physical_image_group partitions (28+7+20=35 groups... wait, 55 groups across 3 partitions; need to verify: Phase 4C said 28 Train + 7 Val + 20 Test = 55 groups; remaining 45 groups? Need to check: 100 unique images, 55 multi-annotation groups means 45 images have single annotations? Actually from Phase 4C: "28 groups in Train, 7 groups in Val, 20 groups in Test" = 55 groups total; but 100 unique images, so 45 images are not in multi-annotation groups? Let me re-read: "55 multi-annotation SHA-256 groups (average 3.4 annotations per source image)" and "28 groups in Train, 7 groups in Val, 20 groups in Test" — these 55 groups are the multi-annotation groups within the 341 manifest rows. The 100 unique physical images include both single-annotated and multi-annotated images. The split assignments need to account for all 100 physical images. I'll design the registry to handle this properly.)<br>- Leakage check script output: "0 SHA-256 overlaps verified between all partition pairs" |
| **Risks** | - Split assignments must respect physical_image_group atomicity; errors if rows within a SHA-256 group assigned to different partitions<br>- 341 manifest rows correctly handled: 55 multi-annotation groups, not 341 independent images<br>- Leakage verification may reveal unexpected SHA-256 sharing if splitting was not done at physical_image_group level |
| **Human/Expert Dependencies** | - None primarily; software-driven from established evidence<br>- Verification that 341 manifest row split assignments are correct (can be automated with review) |
| **Implementation Required** | YES — canonical registry population; split assignment algorithm; manifest generation; leakage verification script |
| **Explicit Approval Needed Before Starting** | - User approval for registry and split generation<br>- Completion of Stage E (all 100 samples have final QA/adjudication decisions)<br>- Verification that 100 physical-image groups splitting is correct (can be reviewed, not necessarily expert-determined)<br>- Agreement on 341 manifest row handling: 55 multi-annotation groups vs. 100 unique images |

---

### STAGE G: Independent Dataset Validation

| Field | Specification |
|---|---|
| **Objective** | Verify validation and test sets contain eligible samples only per consistent eligibility contract; document independent validation readiness; report final split-level class and image accounting |
| **Inputs** | - Canonical registry from Stage F (complete with all fields)<br>- train.csv, val.csv, test.csv from Stage F<br>- V2 consistent eligibility contract (7 checks applied per partition: Section 6.2)<br>- Eligibility check script (automated; applies 7 checks per sample per partition)<br>- Split-level class and image accounting template |
| **Deliverables** | - Eligibility check results for val set: n_eligible, n_excluded_by_reason per reason, n_confirmed_lesion, n_confirmed_negative, n_pending_QA per split<br>- Eligibility check results for test set: same fields<br>- Independent validation report: "val and test sets pass eligibility checks" or "failures documented per reason"<br>- Final split-level class and image accounting per partition<br>- Leakage-safe splits verified and documented<br>- Canonical registry and manifests fully consistent (Gate 8 pass condition met) |
| **Acceptance Criteria** | - Eligibility checks applied to ALL val samples; results documented per exclusion reason<br>- Eligibility checks applied to ALL test samples; results documented per exclusion reason<br>- n_excluded_by_reason documented for both val and test (expected: some samples excluded for various reasons per BLOCKER register)<br>- Validation report confirms: "val set contains eligible samples only" OR documents specific failures<br>- Test set similarly validated<br>- Canonical registry and manifests consistent (Gate 8 condition met: registry + manifest consistency check passes)<br>- 0 SHA-256 overlaps between partitions re-verified |
| **Risks** | - Some val/test samples may be excluded per exclusion reasons (this is expected and documented, not a "fail" if reasons are valid)<br>- Inconsistency between registry and manifests if split assignments changed after manifest generation<br>- Eligibility check script bugs if not properly designed |
| **Human/Expert Dependencies** | - Eligibility check script development and validation<br>- Documentation of exclusion reasons and their validity<br>- Split-level accounting review |
| **Implementation Required** | YES — eligibility check script; val/test eligibility application; split-level accounting; consistency verification |
| **Explicit Approval Needed Before Starting** | - User approval for validation stage<br>- Completion of Stage F (canonical registry and leakage-safe splits generated)<br>- Eligibility check script developed and tested against sample data<br>- Agreement on what exclusion reasons are "valid" vs. "unresolved" |

---

### STAGE H: Training Authorization Review

| Field | Specification |
|---|---|
| **Objective** | Conduct final training authorization review: all 10 gates must pass; user explicit approval obtained; dataset ready for model training initiation |
| **Inputs** | - All 10 gate statuses verified (Gates 1-10)<br>- Gate pass/fail determinations with evidence artifacts<br>- User explicit approval for training authorization<br>- Complete blocker register with all resolutions documented<br>- Canonical registry, manifests, and splits fully populated and verified<br>- All 100 samples have authenticated reviewer_id, valid lesion annotations, valid uncertainty masks, QA/adjudication completed |
| **Deliverables** | - Final gate status table: all 10 gates PASS with evidence artifacts<br>- Training authorization request with user explicit approval<br>- Complete blocker register with completion evidence for all 10 blockers<br>- Dataset manifest ready for training (train.csv, val.csv, test.csv)<br>- Model training initiation under user supervision (if authorized) |
| **Acceptance Criteria** | - Gate 1 PASS: every eligible sample has reviewer_id ≠ "unknown" from deployed authentication middleware<br>- Gate 2 PASS: every eligible sample's physical_image_id established via SHA-256 (already verified)<br>- Gate 3 PASS: every confirmed_lesion has lesion polygon; every confirmed_negative has legitimate empty lesion mask<br>- Gate 4 PASS: every confirmed_negative has expert confirmation + empty mask + uncertainty mask valid semantics<br>- Gate 5 PASS: every eligible sample has uncertain_mask.png with pixel values {0, 255} and n_valid_pixels > 0<br>- Gate 6 PASS: 20% dual-reviewer QA passed for all flagged samples (or adjudication complete for all disagreements)<br>- Gate 7 PASS: 0 SHA-256 overlap between all partition pairs; 100 shared images atomic across datasets<br>- Gate 8 PASS: canonical registry complete; manifest files consistent with registry<br>- Gate 9 PASS: val and test sets contain eligible samples only per consistent eligibility contract<br>- Gate 10 PASS: ALL Gates 1-9 pass + user explicit approval obtained<br>- User explicit approval obtained and documented for training authorization |
| **Risks** | - Even with all gates passing, user explicit approval is separate mandatory gate<br>- One failing gate blocks entire authorization; cannot cherry-pick gates<br>- User approval may come with conditions or restrictions |
| **Human/Expert Dependencies** | - User explicit approval (decision-maker)<br>- All prior stages fully complete (A through G)<br>- Blockers 01-10 all have completion evidence documented<br>- Authentication middleware fully operational (Gate 1) |
| **Implementation Required** | Conditional — training authorization review only; actual training execution is separate decision after authorization. If all gates pass and user approves, training may begin under user supervision. |
| **Explicit Approval Needed Before Starting** | - **USER EXPLICIT APPROVAL** for training authorization (this is the final gate, Gate 10)<br>- All 10 gates must pass (requires completion of Stages A-G)<br>- Complete blocker register with all 10 blockers resolved and documented<br>- Dataset manifest ready and verified<br>- Authentication infrastructure operational |

---

================================================================================
5. DEFINE APPROVAL BOUNDARIES
================================================================================

| Approval Stage | What It Authorizes | Does NOT Authorize | Required By |
|---|---|---|---|
| **1. Design and Planning** | V2 design document; roadmap; blocker register; roadmap stages | Implementation execution; training authorization; expert engagement; software deployment | User sign-off on design direction before Stage A begins |
| **2. Software Implementation** | Authentication middleware deployment; QC scripts; eligibility check scripts; registry population; manifest generation | Expert annotation; reviewer onboarding; training execution; external expert engagement | Stage A requires design approval; Stage F requires Stage E completion; Stage H requires all gates pass |
| **3. External Expert Engagement** | Qualified dental expert onboarding; expert annotation sessions; QA reviewer adjudication | Software deployment alone; training authorization; dataset release without expert sign-off | Stage A (expert onboarding); Stage B/C (expert annotation); Stage E (QA and adjudication reviewers) |
| **4. Clinical Annotation** | Lesion polygon tracing; confirmed-negative review; uncertainty mask generation; reviewer decisions with authenticated IDs | Software-driven mask generation without expert oversight; automatic threshold setting; training without verified ground truth | Stage B (annotation); Stage C (negative-sample review); Stage D (QC verification requires expert oversight for re-generation calls) |
| **5. Dataset Release for Research** | Canonical registry populated; leakage-safe splits; eligibility checks documented; manifests generated; Gate 8 pass | Model training authorization; clinical validation beyond research; training execution; any real-world claims beyond documented research scope | Stage F (registry and splits); must have Gate 8 pass; still requires Gate 10 for training |
| **6. Model Training** | Model training execution under user supervision | All prior approvals do NOT automatically authorize training; each approval boundary is independent | Gate 10 (final authorization) is the ONLY gate that authorizes training; Gates 1-9 passing + user approval required. No other approval stage substitutes for Gate 10. |

**Critical Boundary Statement**: Approval for one stage does NOT automatically authorize another stage. Each stage has its own acceptance criteria and required approvals. Specifically:

- Design approval (Stage 1) → does NOT authorize software implementation (Stage 2)
- Software implementation approval (Stage 2) → does NOT authorize expert engagement (Stage 3)
- Expert annotation completion (Stage 4) → does NOT authorize QA/adjudication (Stage 5)
- QA completion (Stage 5) → does NOT authorize registry/splits (Stage 6)
- Registry/splits completion (Stage 6) → does NOT authorize validation (Stage 7)
- Validation completion (Stage 7) → does NOT authorize training authorization (Stage 8/Gate 10)
- **Gate 10 (training authorization) is the sole boundary that authorizes model training**

Each stage must independently meet its acceptance criteria and obtain its required approvals. Progression from one stage to the next is gated by explicit approval, not by automatic carry-over of status.

================================================================================
6. CURRENT TRAINING AUTHORIZATION STATUS
================================================================================

STATUS: **NOT AUTHORIZED**

Final gating requirements:
- ALL 10 training authorization gates must PASS
- User explicit approval must be obtained
- Both conditions must be satisfied simultaneously

Current gate status (from Phase 5C sign-off):
- **Gates PASS**: 2 of 10 (Gate 2: Source-image identity; Gate 7: Leakage-safe splits)
- **Gates FAIL**: 8 of 10 (Gates 1, 3, 4, 5, 6, 8, 9, 10)
- **User approval**: NOT OBTAINED

Blocking progression:
1. **Gate 1 FAIL** — No authentication middleware; `reviewer_id="unknown"` throughout; without this, no other gate can evaluate reviewer-dependent eligibility
2. **Gate 3 FAIL** — No lesion polygons exist; only candidate bboxes; no uncertain_mask.png files
3. **Gate 4 FAIL** — No confirmed-negative annotations exist; no uncertainty masks
4. **Gate 5 FAIL** — NO uncertain_mask.png files exist anywhere in filesystem
5. **Gate 6 FAIL** — No QA infrastructure; 0 dual-reviewer records
6. **Gate 8 FAIL** — No canonical registry exists; can be populated after Gates 1,3,4,5,6 pass (V2 correction)
7. **Gate 9 FAIL** — No eligibility checks applied to val/test partitions
8. **Gate 10 FAIL** — Multiple gates fail; user explicit approval not obtained

**Resolution Path**: Complete Stages A-H in order, obtaining required approvals at each stage. Only after Stage H acceptance criteria are met (all 10 gates PASS + user explicit approval) does training authorization become possible.

**Estimated Sequence**: Stage A (auth) → Stage B/C (annotation) → Stage D (QC) → Stage E (QA) → Stage F (registry/splits) → Stage G (validation) → Stage H (training authorization review). Each stage requires its explicit approval before proceeding.

================================================================================
7. FILES CREATED AND MODIFIED
================================================================================

NEW FILES CREATED:
- P2_PHASE5D_FINAL_BLOCKER_REGISTER_AND_ROADMAP.md (this document — new roadmap and blocker register)

NO ORIGINAL PROJECT FILES MODIFIED:
- No existing code files modified
- No dataset files modified (CSVs, manifests, splits unchanged)
- No mask or annotation files created/modified
- No checkpoints or model files modified
- No pipeline scripts run
- All P2 Phase 1-5C documents remain unchanged (read-only inspection only)

SAFETY CONFIRMATION (ABSOLUTE):
- ✅ Read-only inspection across all P2 phases (1-5C)
- ✅ No files modified during this Phase 5D documentation
- ✅ No masks, annotations, or checkpoints generated
- ✅ No training, evaluation, or inference executed
- ✅ Read-only investigation and documentation only

================================================================================
8. FINAL RESTRICTIONS
================================================================================
- Read-only project inspection only
- Create only the new roadmap document (P2_PHASE5D_FINAL_BLOCKER_REGISTER_AND_ROADMAP.md)
- Do not modify any existing document, code, dataset, manifest, split, mask, annotation, or checkpoint
- No authentication implementation
- No reviewer onboarding
- No clinician contact
- No external engagement
- No training, evaluation, or inference
- No dependency installation
- No training authorization
- WAIT FOR EXPLICIT USER APPROVAL before beginning any stage that requires implementation or external engagement

**Each stage's explicit approval must be obtained before starting that stage. Progression through stages is sequential and gated by approval — no stage proceeds without its required approvals.**

================================================================================
END OF P2 PHASE 5D — FINAL BLOCKER RECONCILIATION AND APPROVAL ROADMAP
================================================================================")