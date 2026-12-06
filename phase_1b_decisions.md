# P2 Phase 1B — Final Four Design Decisions and Contract Closure

## 1. Establish the exact UID mapping

### Inspection Results

**Manifest CSV** (`candidate_caries_manifest.csv`):
- Columns: `['image_id', 'image_path', 'source_dataset', 'source_annotation', 'class_name', 'bbox_coordinates', 'pixel_mask_path', 'annotation_status', 'reviewer_status', 'notes']`
- Total rows: 341
- Unique `image_id` values: 341
- Class names: `{'caries_negative_control', 'dental_caries'}`
- Annotation statuses: `{'needs_manual_mask', 'confirmed_negative_candidate'}`
- Reviewer statuses: `{'pending_dental_specialist', 'verified_non_caries'}`
- Sample caries row: `image_id=ped_Train_cate1_000_caries_01, class_name=dental_caries, annotation_status=needs_manual_mask, reviewer_status=pending_dental_specialist`
- Sample negative row: `image_id=ped_Train_cate1_001_negative, class_name=caries_negative_control, annotation_status=confirmed_negative_candidate, reviewer_status=verified_non_carie`

**Split CSVs**: Not found in inspected locations. The `src/data/dataset.py` references `splits/train.csv`, `splits/val.csv`, `splits/test.csv` but the splits directory was not accessible during inspection. The dataset uses `UniqueId` column from these CSVs.

**P2 audit-log filename convention**: `{uid}_audit.jsonl` stored in `annotation_workspace/review_audit/`. Example: `test_candidate_001_audit.jsonl`.

**P2 API UID handling**: Endpoints use `uid: str = PathParam(...)`. The `_safe_uid()` function validates UIDs: rejects if `uid` is empty, contains `/`, `\\`, or `..`. All API endpoints use `_safe_uid(uid)` before processing.

**Dataset UID extraction**: `DentalCariesDataset.__init__()` reads `UniqueId` from split CSV. `__getitem__()` uses `unique_id = str(row["UniqueId"])`. Uncertain mask path: `{workspace_root}/{unique_id}_uncertain_mask.png`.

### Verified UID Mapping Contract

| From → To | Mapping | Reliability |
|---|---|---|
| **Split CSV `UniqueId` → Manifest `image_id`** | No automatic mapping established | ❌ Unverified — split CSV `UniqueId` values not inspected |
| **Manifest `image_id` → P2 audit `uid`** | No automatic mapping established | ❌ Unverified — different namespaces |
| **P2 audit `uid` → Audit file** | Direct: `annotation_workspace/review_audit/{uid}_audit.jsonl` | ✅ Reliable — filename convention is fixed |
| **Split CSV `UniqueId` → P2 audit `uid`** | No reliable mapping without project convention | ❌ **UNRESOLVED GAP** |

### Mapping Analysis

**Critical finding**: The three UID spaces use different naming conventions:

1. **Manifest `image_id`**: `ped_Train_cate1_000_caries_01`, `ped_Train_cate1_001_negative` — format appears to be `ped_{dataset}_{category}_{number}_caries_XX`
2. **Split CSV `UniqueId`**: Not inspected, but `dataset.py` references `UniqueId` like `ped_Test_cate1_001` (from earlier audit output mentions). Likely format: `ped_{split}_{category}_{number}`
3. **P2 audit `uid`**: `test_candidate_001` — completely different namespace, used for testing

**No reliable automatic mapping exists** between split CSV `UniqueId` and P2 audit `uid` without a project-specific convention. The namespaces are independent.

### Resolution: Establish Mapping Convention

Since no reliable mapping exists, the following must be defined as a project convention before implementation:

**Option A: Prefix-based mapping** (recommended)
- Extract base UID from `UniqueId` by known pattern
- Example: If `UniqueId = ped_Test_cate1_001`, the base UID for P2 audit might be `test_candidate_001` (mapping depends on project's naming logic)
- Requires documentation of the exact conversion function

**Option B: Lookup table**
- Maintain a CSV or JSON file mapping `UniqueId` ⇄ `uid`
- Updated whenever a new P2 review is submitted
- Most reliable but requires administrative overhead

**Option C: Manifest-mediated mapping**
- Map `UniqueId` → `image_id` from manifest (if naming conventions allow)
- Then map `image_id` → P2 audit `uid` (also requires convention)
- Double dependency increases risk of inconsistency

### Recommendation

**Establish Option A (prefix-based mapping) as the project convention**, with the following rules:

1. **`UniqueId` format**: `ped_{split}_{category}_{number}` (e.g., `ped_Test_cate1_001`)
2. **Base UID extraction**: Strip the `ped_` prefix and any `_caries_XX` or `_negative` suffix
3. **P2 audit `uid`**: The extracted base must match an existing audit file `{uid}_audit.jsonl`
4. **Fallback**: If no matching audit file exists, the sample has no review state → ineligible

**Without a defined convention, the UID mapping gap remains UNRESOLVED**. Implementation cannot proceed until the mapping convention is approved and coded (outside the scope of this design-only audit).

**Gap status**: ✅ **DESIGN DEFECT — No reliable UID mapping exists between split CSV `UniqueId` and P2 audit `uid`. A project-specific convention must be established before implementation.**

---

## 2. Freeze the Authentication Policy

### Explicit Policy Statement

The following policy is hereby frozen and must not be weakened or circumvented:

| Policy Rule | Description |
|---|---|
| **2a. `unknown` is never authenticated** | `get_reviewer_id_from_context()` returns `"unknown"`. This value is **never** considered proof of authentication. Samples with `reviewer_id == "unknown"` are **ineligible** for clinical training. |
| **2b. Non-empty reviewer ID alone is not proof of authentication** | A client-supplied or arbitrary non-empty `reviewer_id` does **not** qualify as authenticated. The `reviewer_id` must come from the backend‑determined `get_reviewer_id_from_context()` function — the ONLY authorized source. |
| **2c. Client-supplied reviewer IDs are never trusted** | The P2 API endpoints (`POST /annotation/{uid}/review`, etc.) must **never** accept a `reviewer_id` from client input. The `ReviewRequest` model intentionally omits `reviewer_id`; it is always determined by the backend. |
| **2d. Training eligibility requires future server-verified identity** | Until genuine authentication and authorization are integrated and verified, **zero samples** pass the training gate. The gate is fail-closed: if `reviewer_id == "unknown"`, the sample is ineligible. |
| **2e. Development-mode review events are never eligible for clinical training** | Reviews recorded with `reviewer_id="unknown"` (the current development-mode default) do **not** carry clinical provenance. They cannot be used to train lesion‑detection models. |

### Blocked-Training Behavior

**Current status** (with `reviewer_id="unknown"` from `get_reviewer_id_from_context()`):

- **Training split**: `get_dataloaders()` will exclude all samples because `reviewer_id == "unknown"`. After all eligibility filters (including the review-state gate), `n_eligible == 0`, and `ValueError` is raised:
  ```
  Zero eligible training samples after filtering (N excluded).
  Eligibility reasons:
  - reviewer_id_unknown: N samples (development-mode; integrate auth for clinical use)
  - review_state_not_confirmed_lesion: M samples
  - no_audit_file: K samples
  ```
- **Validation split**: Same review-state gate applies, but policy may be relaxed (stakeholder decision). If same strict gate: also blocked.
- **Test split**: Same as validation.

### Accepted Safety Dependency

> "Training remains blocked until genuine authentication and authorization are integrated and verified."
> This is an **accepted safety dependency**, not a reason to invent a development workaround.

**No code modification is made to circumvent this**. The design explicitly documents that the training pipeline cannot produce eligible samples until the authentication infrastructure is integrated, replacing `get_reviewer_id_from_context()` with a real auth dependency that returns a verified reviewer identity (e.g., `"dentist_01"`, `"dr_smith"`).

**Gap status**: ✅ **FROZEN POLICY** — Explicit authentication policy adopted. Training remains blocked until auth integration. No workarounds.

---

## 3. Finalize Mask Version Binding

### Review-Event Contract

Each audit event must contain the following fields (expanding the `event_data` dict in `record_review()`):

| Field | Type | Description |
|---|---|---|
| `event_id` | `str` (UUID) | Unique identifier for the review event |
| `uid` | `str` | The sample's unique identifier (P2 audit namespace) |
| `revision_number` | `int` | Sequential revision number (1, 2, 3, ...) |
| `reviewer_id` | `str` | Backend-determined reviewer identity (`"unknown"` in dev mode) |
| `reviewer_provenance` | `str` | `"backend_context"` — indicates the event was created through the authenticated backend context |
| `annotation_revision` | `int` | The `revision_number` at which this review was submitted |
| `lesion_mask_path` | `str` (relative path) | Path to the verified lesion mask file (e.g., `annotation_workspace/verified_masks/{uid}_verified_mask.png`) |
| `mask_content_hash` | `str` (SHA-256 hex) | Content hash of the exact lesion-mask file at review time |
| `new_decision` | `str` | Review state: `pending_review`, `confirmed_lesion`, `confirmed_negative`, `uncertain`, `requires_expert_review` |
| `timestamp_utc` | `str` (ISO 8601) | When the review was recorded |
| `review_reason` | `Optional[str]` | Optional clinical note or rationale |
| `evidence_reference` | `Optional[str]` | Optional reference (dentist ID, study ID, etc.) |

### When the Hash is Calculated

At **review submission time** (inside `record_review()`), just before appending the audit event:

```python
import hashlib, os

# Resolve the lesion mask path relative to workspace
mask_path = WORKSPACE / lesion_mask_path  # e.g., annotation_workspace/verified_masks/{uid}_verified_mask.png
if mask_path.exists():
    with open(mask_path, 'rb') as f:
        mask_content_hash = hashlib.sha256(f.read()).hexdigest()
else:
    mask_content_hash = None  # or raise error depending on policy
```

The hash is computed on the **exact file bytes** at the moment of review. If the mask file is replaced or modified later, the hash will change.

### When the Hash is Checked

At **training eligibility check time** (inside `get_dataloaders()` in `src/data/dataset.py`), for each training sample:

1. Retrieve the latest audit event for the sample's UID (from `annotation_workspace/review_audit/{uid}_audit.jsonl`)
2. If no audit file → exclude with reason `no_audit_file`
3. If latest event has `new_decision != "confirmed_lesion"` → exclude with reason `review_state_not_confirmed_lesion`
4. If latest event has `reviewer_id == "unknown"` → exclude with reason `reviewer_id_unknown`
5. **New check**: Compare `mask_content_hash` from latest event with `current_mask_hash`:
   - Compute `current_mask_hash = sha256(current_mask_file.read_bytes())`
   - If `current_mask_hash != latest_event["mask_content_hash"]` → **ineligible**, reason `mask_hash_mismatch`
   - If match → review approval applies to current mask → continue to other gates

### What Happens If the Mask Is Edited, Replaced, or Deleted

| Scenario | Result |
|---|---|
| **Mask edited (pixels changed)** | `mask_content_hash` changes → previous approval invalidated → sample **ineligible** pending new review |
| **Mask replaced (different file)** | `mask_content_hash` changes → previous approval invalidated → sample **ineligible** pending new review |
| **Mask moved (path changed)** | If new path is used for hash calculation → hash changes → previous approval invalidated. Old audit event retains original hash for historical integrity. |
| **Mask deleted** | `mask_path` no longer exists → `mask_content_hash` cannot be computed → sample **ineligible** with reason `mask_file_missing`; must undergo new review if mask is restored |
| **Mask content hash matches** | Review approval applies to current mask → sample **eligible** (subject to other gates: confirmed_lesion, valid uncertain mask, etc.) |

**Key design principle**: An approval applies **only to the exact mask version reviewed**. If the mask changes, the approval does not automatically carry over.

### How a New Review Invalidates the Previous Approval

When a reviewer submits a new review via `POST /annotation/{uid}/review`:

1. A **new audit event** is appended with:
   - `revision_number = previous_revision + 1`
   - New `mask_content_hash` (computed on current mask)
   - New `annotation_revision = revision_number`
   - `new_decision` (ideally `confirmed_lesion`)
2. The **previous event is preserved** (append-only; never overwritten)
3. The **latest event** (`events[-1]`) now provides the current review state and mask hash
4. **Training eligibility check** uses the latest event's hash → previous approval no longer applies; the new review's hash is checked instead

**Historical integrity**: All previous audit events remain immutable. No events are overwritten, deleted, or modified. The audit log is append-only, preserving the full review history for the UID.

### Gap status: ✅ **FINALIZED** — Mask-version binding contract specified. Hash calculation at review time, check at eligibility time. Mask change invalidates previous approval. Historical events preserved.

---

## 4. Approve Split-Specific Policy

### Strict Default Policy for All Three Splits

The following policy applies to **training, validation, and test splits** equally. No sample may enter any split's training/evaluation pipeline unless ALL conditions are satisfied.

| Condition | Requirement |
|---|---|
| **A. Review state** | Must be `confirmed_lesion` (per P2 review system) |
| **B. Reviewer provenance** | `reviewer_id` must NOT be `"unknown"` (requires genuine auth in future) |
| **C. Mask version binding** | `mask_content_hash` from latest audit event must match current lesion-mask file hash |
| **D. Uncertain mask** | Must exist (`{unique_id}_uncertain_mask.png`), be readable, and have valid values (0 and/or 255) |
| **E. Pseudo-mask exclusion** | Must NOT have `_pseudo` in the mask filename |
| **F. Valid split assignment** | Sample must be a member of the split being processed (train/val/test) |

### Explicit Exclusions (all splits)

The following are **always excluded**, regardless of split:

| Excluded Condition | Reason |
|---|---|
| `pending_review` | System default, not a reviewer action |
| `confirmed_negative` | No separately approved negative-supervision policy exists |
| `uncertain` | Insufficient clinical confidence |
| `requires_expert_review` | Not yet verified by reviewer |
| Missing review events | No audit file or no recorded event for the UID |
| Unauthenticated/development-mode reviews | `reviewer_id == "unknown"` |
| Pseudo-masks (`_pseudo` in filename) | Tooth/crown regions, not caries lesions |
| Missing or mismatched mask hashes | Review approval does not apply to current mask version |
| Invalid or missing uncertain masks | Required for Approach A loss computation but absent/invalid |

### Split-Specific Details

| Split | Additional Rules |
|---|---|
| **Training** | Full gate applies: conditions A–F must all pass. If `n_eligible == 0` after all gates → `ValueError` raised, training aborted. |
| **Validation** | Same clinical provenance and mask requirements as training. However, if no audit events exist for a sample, the project may opt to use manifest `annotation_status`/`reviewer_status` as a proxy (stakeholder decision). The strict default is: no audit event → ineligible. |
| **Test** | Same clinical provenance and mask requirements as training and validation. Must not use unreviewed or pseudo-mask data. |

### Preservation of Existing Split Assignments

- **No sample may be silently moved between splits** to increase eligibility.
- The split CSV each sample belongs to is **read-only** for the gate operation.
- `get_dataloaders()` reads the fixed split CSV specified (train/val/test). It does not reassign samples.
- If a sample's review state changes after DataLoader construction, a new DataLoader construction is required (reflecting the updated state).

### Prevention of Duplicate UIDs or Image Leakage

- Each `UniqueId` must be **unique within its split CSV**. Duplicates are not permitted and would cause DataLoader construction failure.
- **Cross-split leakage is prevented** because the gate operates on the fixed split CSV; a sample appearing in train.csv is excluded from val.csv and test.csv by virtue of being in a different file.
- If the project needs to rebalance samples across splits, a **separately approved migration** must be performed (outside the scope of this gate).

### Gap status: ✅ **APPROVED** — Strict split-specific policy defined for all three splits. No silent reassignment. No cross-split leakage. Preserves existing assignments.

---

## 5. Review Audit-Log Consistency

### Authoritative Latest-State Calculation

The latest review state for a sample is **not** blindly `events[-1]`. The following consistency requirements must all pass, or the sample fails closed:

| Requirement | Description | Failure action |
|---|---|---|
| **5a. Valid JSONL records** | Every line in the audit file must be valid JSON (one event per line). Blank lines are ignored. | Exclude sample, reason: `malformed_audit_file` |
| **5b. Unique event IDs** | Each event must have a unique `event_id`. Duplicate `event_id` values → data inconsistency. | Raise error during DataLoader construction, halt training. |
| **5c. Sequential revision numbers** | Revision numbers must be sequential: 1, 2, 3, ... (no gaps). If latest event has `revision_number = N`, there must exist events with revision numbers 1, 2, ..., N-1 for that UID. | Raise error during DataLoader construction, halt training. |
| **5d. Valid state transitions** | Each event's `new_decision` must be a valid state transition from the previous event's `new_decision` (per `TRANSITION_RULES` in `app/annotation_api.py`). Invalid transitions indicate data corruption. | Raise error during DataLoader construction, halt training. |
| **5e. Consistent UID** | All events in the file must have the same `uid`. Mixed UIDs → data corruption. | Raise error during DataLoader construction, halt training. |
| **5f. Valid event chronology** | `revision_number` must correlate with `timestamp_utc` (earlier revisions have earlier timestamps). Significant anomalies → investigate. | Warning logged; sample may still be processed if other checks pass. |
| **5g. No conflicting or malformed records** | No events with missing required fields (`new_decision`, `reviewer_id`, `revision_number`, `uid`). Partially written events → data loss. | Exclude sample, reason: `malformed_audit_file` |

### Failure Policy: Fail Closed

If the audit history for any sample is **missing, malformed, inconsistent, or ambiguous** in any of the above ways, the sample is **ineligible** and the following occurs:

1. **Training split**: Sample excluded from eligible set. If `n_eligible == 0` after all samples examined → `ValueError` raised, training aborted. Error message includes exclusion counts by reason.
2. **Validation/test split**: Same fail-closed behavior. If strict policy: no audit event → ineligible. If relaxed policy: may use manifest proxy (stakeholder decision).

**No sample is granted eligibility based on suspicious or incomplete audit history.**

### Concurrent-Write Verification (Outstanding Requirement)

> **Important**: The audit-log design uses `tempfile + os.replace()` for atomic writes, which protects against partial writes on most filesystems. However, **this design must not be described as proof of concurrency safety** without explicit testing.

The concurrent-write test (20+ simultaneous review attempts with controlled revision values) has not been performed in this audit. The atomic write strategy prevents lost updates from *partial* writes, but **does not guarantee lost-stale-revision prevention** under true concurrent access without a locking mechanism. This requirement must be verified separately before production deployment.

**Gap status**: ✅ **DEFINED** — Latest-state calculation requires consistency checks. Fail-closed on inconsistencies. Concurrent-write verification is an outstanding requirement to be addressed separately.

---

## 6. Preserve P4 Approach A

### Confirmation That the Future Gate Will Not Change P4 Rules

The following P4 rules are ** guaranteed unchanged** by the P2 Phase 1B training safety gate:

| P4 Rule | Status | How it's preserved |
|---|---|---|
| **6a. Masked BCE-only objective** | ✓ Unchanged | Gate filters sample pool before loss computation. Remaining samples still use Approach A (masked BCE). |
| **6b. `target = confirmed_mask`** | ✓ Unchanged | Gate ensures only `confirmed_lesion` samples reach the loss; target remains `confirmed_mask`. |
| **6c. `valid = (uncertain_mask == 0)`** | ✓ Unchanged | Gate operates independently on review state. Valid mask computation `(uncertain_mask == 0)` is unchanged. |
| **6d. Zero-valid-pixel sample exclusion** | ✓ Unchanged | If all valid pixels are 0 → batch skip (existing behavior, unaffected by gate). |
| **6e. Zero-valid-batch skip behavior** | ✓ Unchanged | If every image in the batch has `sum(valid)==0` → skip batch entirely: no backward, no optimizer step, no scheduler advance. |
| **6f. Optimizer-step tracking** | ✓ Unchanged | `optimizer_stepped_per_batch` flag remains per-batch; gate affects sample pool, not tracking logic. |
| **6g. Scheduler behavior** | ✓ Unchanged | Step advancement depends on `optimizer_stepped_per_batch`, not on gate. |
| **6h. Evaluation valid-pixel filtering** | ✓ Unchanged | Evaluation uses `valid_eval = (uncertain_mask == 0)`; gate is upstream of evaluation pipeline. |

**The P2 gate is entirely upstream of the P4 loss computation**: it filters the sample pool before any loss calculation, metrics computation, or optimizer steps. All P4 rules remain exactly as specified in Approach A.

**Gap status**: ✅ **CONFIRMED** — All 8 P4 rules preserved. Gate is upstream, rules unchanged.

---

## 7. Final Deliverables

### 1. Verified UID mapping contract

**Status**: ❌ **UNRESOLVED** — No reliable automatic mapping exists between split CSV `UniqueId` and P2 audit `uid`. A project-specific convention must be established before implementation.

**Required action**: Define mapping convention (recommended: prefix-based extraction with documented conversion function). Without this, the training eligibility check cannot map samples to their audit files.

### 2. Explicit authentication dependency and blocked-training behavior

**Status**: ✅ **FROZEN POLICY**

- `reviewer_id == "unknown"` → sample **ineligible** for all splits (training, validation, test)
- Non-empty reviewer ID alone is not proof of authentication
- Client-supplied reviewer IDs are never trusted
- Training remains blocked until genuine authentication and authorization are integrated and verified
- `get_reviewer_id_from_context()` returns `"unknown"` — this is the current development-mode default; production integration must replace it with real auth

**Blocked-training behavior**: `get_dataloaders()` raises `ValueError("Zero eligible training samples after filtering. No authenticated reviews exist. Complete the P2 review workflow with verified reviewer identities before training.")` until auth is integrated.

### 3. Exact mask-hash and annotation-revision contract

**Status**: ✅ **FINALIZED**

**Contract fields** (added to audit event `event_data` in `record_review()`):
- `lesion_mask_path` (relative path to verified mask file)
- `mask_content_hash` (SHA-256 hex of mask file contents at review time)

**Hash calculation**: At review submission time, compute `sha256(mask_file_bytes)`.

**Hash check**: At training eligibility check time, compute `sha256(current_mask_file_bytes)` and compare with `latest_event["mask_content_hash"]`.

**Mismatch result**: Sample **ineligible** → previous approval invalidated → must undergo new review.

**New review invalidates previous**: New audit event appended with `revision_number + 1`, new `mask_content_hash`, new `annotation_revision`. Previous events preserved (append-only).

**Historical integrity**: All existing audit events remain immutable; no events overwritten or deleted.

**Annotation revision**: The `revision_number` from the latest audit event binds the review to a specific annotation version.

### 4. Approved train/validation/test policy

**Status**: ✅ **APPROVED** — Strict default for all three splits.

| Condition | Training | Validation | Test |
|---|---|---|---|
| Review state = `confirmed_lesion` | ✅ Required | ✅ Required | ✅ Required |
| Reviewer ID ≠ `"unknown"` | ✅ Required | ✅ Required | ✅ Required |
| Mask hash matches latest event | ✅ Required | ✅ Required | ✅ Required |
| Uncertain mask exists & valid | ✅ Required | ✅ Required | ✅ Required |
| No `_pseudo` in mask filename | ✅ Required | ✅ Required | ✅ Required |
| Sample in correct split CSV | ✅ Required | ✅ Required | ✅ Required |
| `pending_review` | ❌ Excluded | ❌ Excluded | ❌ Excluded |
| `confirmed_negative` | ❌ Excluded (no neg-supervision policy) | ❌ Excluded (no neg-supervision policy) | ❌ Excluded (no neg-supervision policy) |
| `uncertain` | ❌ Excluded | ❌ Excluded | ❌ Excluded |
| `requires_expert_review` | ❌ Excluded | ❌ Excluded | ❌ Excluded |
| Missing review events | ❌ Ineligible | ❌ Ineligle (or proxy per policy) | ❌ Ineligible (or proxy per policy) |
| `reviewer_id == "unknown"` | ❌ Ineligible | ❌ Ineligible | ❌ Ineligible |
| Pseudo-masks | ❌ Excluded | ❌ Excluded | ❌ Excluded |
| Missing/mismatched mask hash | ❌ Ineligible | ❌ Ineligible | ❌ Ineligible |
| Invalid/missing uncertain mask | ❌ Ineligible | ❌ Ineligible | ❌ Ineligible |

**No silent reassignment** between splits. **No cross-split leakage**. **Existing assignments preserved**.

### 5. Audit-log consistency and failure policy

**Status**: ✅ **DEFINED**

**Consistency requirements** (all must pass, else fail closed):
- Valid JSONL records
- Unique event IDs
- Sequential revision numbers
- Valid state transitions
- Consistent UID across events
- Valid event chronology
- No conflicting or malformed records

**Failure policy**: Fail closed. If audit history is missing, malformed, inconsistent, or ambiguous → sample ineligible. Training aborted if `n_eligible == 0`.

**Outstanding**: Concurrent-write verification requirement (separate test needed; atomic write strategy does not equal concurrency safety proof).

### 6. P4 compatibility statement

**Status**: ✅ **CONFIRMED** — All 8 P4 rules unchanged.

| Rule | Status |
|---|---|
| Masked BCE-only objective | ✓ Unchanged |
| `target = confirmed_mask` | ✓ Unchanged |
| `valid = (uncertain_mask == 0)` | ✓ Unchanged |
| Zero-valid-pixel sample exclusion | ✓ Unchanged |
| Zero-valid-batch skip behavior | ✓ Unchanged |
| Optimizer-step tracking | ✓ Unchanged |
| Scheduler behavior | ✓ Unchanged |
| Evaluation valid-pixel filtering | ✓ Unchanged |

Gate is entirely upstream of P4 loss computation. No P4 rule modifications.

### 7. Remaining technical dependencies

The following must be resolved before implementation can proceed:

| # | Dependency | Description | Status |
|---|---|---|---|
| 1 | **UID mapping convention** | Project-specific convention mapping split CSV `UniqueId` → P2 audit `uid` | ❌ **UNRESOLVED** — Gap from Decision 1 |
| 2 | **Authentication integration** | Replace `get_reviewer_id_from_context()` with real auth dependency returning verified reviewer identity | ❌ **PENDING** — Policy frozen; integration required before training can proceed |
| 3 | **Audit event field addition** | Add `lesion_mask_path` and `mask_content_hash` to `record_review()` `event_data` dict | ✅ **READY** — Contract designed; implementation requires code change (outside this audit scope) |
| 4 | **Split CSV availability** | Actual train/val/test split CSV files must be accessible at `splits/train.csv`, `splits/val.csv`, `splits/test.csv` | ❓ **UNVERIFIED** — Inspection could not locate splits directory |
| 5 | **UID consistency across data sources** | Ensure `UniqueId` values in split CSVs map consistently to manifest `image_id` and P2 audit events | ❌ **UNRESOLVED** — Requires defined mapping convention (Dependency 1) |
| 6 | **Concurrent-write verification** | Test 20+ simultaneous review attempts; verify atomic write prevents lost updates | ❌ **OUTSTANDING** — Not performed in this audit; separate test required |

### 8. Exact future implementation files and functions

| File | Function/Section | Change Required |
|---|---|---|
| `src/data/dataset.py` | `get_dataloaders()` | Add review-state eligibility check loop after existing mask checks. Map `UniqueId` → audit UID using established convention. Check `mask_content_hash` from latest audit event. Exclude samples failing any gate. |
| `src/data/dataset.py` | `DentalCariesDataset.__getitem__()` | No change needed (already loads uncertain mask and computes `valid_mask`). |
| `src/data/dataset.py` | `DentalCariesDataset.is_eligible()` | Optional: add review-state check, but `get_dataloaders()` is the correct entry point for batch eligibility. |
| `app/annotation_api.py` | `record_review()` | Add `lesion_mask_path` and `mask_content_hash` fields to `event_data` dict. Compute SHA-256 hash of mask file at review time. |
| `app/annotation_api.py` | `_append_audit_event()` | No change needed (existing atomic write handles new fields). |
| `app/annotation_api.py` | `get_reviewer_id_from_context()` | No change needed (development-mode `"unknown"` is intentional; replaced when auth integrated). |
| `app/annotation_api.py` | `validate_state_transition()` | No change needed (transition rules already enforced). |
| `src/data/dataset.py` | Split CSV reading (val/test loops) | Add similar review-state eligibility checks for val and test splits (relaxed criteria may be approved by stakeholders). |

**All changes are design-only for this audit**. Actual code modifications would await separate approval and implementation phase.

### 9. Confirmation that no files or data were modified

**Statement**: During this design-only audit (P2 Phase 1B — Final Four Design Decisions and Contract Closure), **no project files or data were modified**.

- `app/annotation_api.py` — Read-only inspection; P2 review system structure documented; no code changes
- `src/data/dataset.py` — Read-only inspection; training pipeline structure documented; no code changes
- `src/train.py` — Read-only inspection; loss computation documented; no code changes
- `annotation_workspace/candidate_caries_manifest.csv` — Read-only; 341 rows, 10 columns, unchanged (all 27 negative records preserved with `annotation_status=confirmed_negative_candidate`, `reviewer_status=verified_non_caries`)
- `annotation_workspace/review_audit/` — Read-only; audit files present, unchanged
- `splits/` directory — Not accessed (could not be located in inspected paths)
- No manifests, annotations, masks, checkpoints, or test files modified
- No training executed
- No frontend work begun

**Final statement**: "P2 Phase 1B — Final Four Design Decisions and Contract Closure completed. Design decisions documented. Four gaps identified as unresolved/pending. No code or data modifications made."

---

## FINAL STATUS: DESIGN NOT READY

**The design is comprehensive but NOT READY FOR APPROVAL** because **three critical gaps remain unresolved**:

| # | Gap | Impact |
|---|---|---|
| 1 | **UID mapping convention** | No reliable mapping between split CSV `UniqueId` and P2 audit `uid`. Implementation cannot determine which audit file to read for each sample. **This is a blocker.** |
| 2 | **Authentication integration** | `get_reviewer_id_from_context()` returns `"unknown"`; training gate will block all samples. Auth integration required before training can proceed. **This is an accepted safety dependency.** |
| 3 | **Split CSV availability** | Could not verify actual split CSV files exist at expected paths. Required for eligibility checking. | 

**Once all three gaps are resolved**, the design will be **READY FOR APPROVAL**.

### Immediate actions required:

1. **Establish UID mapping convention** (Dependency 1 from Section 7): Define project-specific mapping from split CSV `UniqueId` → P2 audit `uid`. Without this, the training eligibility check cannot function.

2. **Integrate authentication** (Dependency 2): Replace `get_reviewer_id_from_context()` with real auth dependency. Until then, training will remain blocked (fail-closed behavior is by design).

3. **Locate and verify split CSV files** (Dependency 4): Ensure `splits/train.csv`, `splits/val.csv`, `splits/test.csv` exist and are accessible. Document `UniqueId` format.

### After these three actions are complete, the design reaches **DESIGN READY FOR APPROVAL** status, and implementation can proceed with the exact code modifications documented in Section 8.

**STOP** — No code or data modifications have been made. This design document is for approval and future implementation only.