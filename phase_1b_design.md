# P2 Phase 1B — Training Safety Gate Design: Critical Gap Closure

## Gap 1: Replace the weak reviewer identity condition

### Current proposal (insufficient):
`reviewer_id != "unknown"` — a non-empty string check that would accept any client-supplied value.

### Required strict requirement:

A sample must have **authored review event provenance** from the authenticated backend context. The eligibility condition is four-part:

| Condition | Description | Rationale |
|---|---|---|
| **1a. Reviewer identity source** | `reviewer_id` derived from `get_reviewer_id_from_context()` — the ONLY backend-determined source | Client-supplied IDs, arbitrary strings, or hardcoded values are never trusted |
| **1b. Authentication provenance** | The review event must be traceable to the authenticated backend context (not client input) | Ensures the decision came through the proper review workflow, not fabricated |
| **1c. Development-mode exclusion** | `reviewer_id == "unknown"` → sample is **ineligible** for clinical training | Development-mode decisions cannot become clinical ground truth |
| **1d. No fallback** | If genuine authentication is unavailable, the sample is rejected | Fail-closed design; no pseudo-mask or source-label fallback |

### Design decision points (for future implementation):

- **When auth is integrated**: Replace `get_reviewer_id_from_context()` with a real auth dependency (e.g., `Depends(authentication.get_current_user)`) that returns the verified reviewer's unique identity. The gate then checks that the reviewer_id is NOT "unknown" AND is a recognized authorized reviewer.

- **When auth is NOT available**: Zero samples pass the gate. `get_dataloaders()` raises `ValueError("Zero eligible training samples after filtering. No authenticated reviews exist. Complete the P2 review workflow with verified reviewer identities before training.")`. This is the intended behavior — the gate prevents development-mode decisions from influencing model weights.

- **Key design principle**: The gate must never accept a non-empty string as proof of authentication. A client could otherwise supply `reviewer_id="dr_smith"` and bypass the safety boundary. The `reviewer_id` value must come from the single authorized backend function.

## Gap 2: Define the authoritative review-state data contract

### Current state — data fragmentation:

| Data source | Contents | Review state |
|---|---|---|
| Manifest CSV (`candidate_caries_manifest.csv`) | `annotation_status`, `reviewer_status`, `notes` | Manifest-level statuses: `needs_manual_mask`, `confirmed_negative_candidate`. NO P2 review states. |
| Split CSVs (train/val/test) | `UniqueId`, `RelativeImagePath`, `RelativeMaskPath` | No review state column |
| P2 audit JSONL files | `uid`, `reviewer_id`, `new_decision`, `previous_decision`, `revision_number`, `timestamp_utc` | 5 P2 states: `pending_review`, `confirmed_lesion`, `confirmed_negative`, `uncertain`, `requires_expert_review` |
| P2 API endpoints | `POST /annotation/{uid}/review` submissions | Creates audit events; reviewer_id = "unknown" (dev mode) |

### Authoritative source recommendation:

**The P2 audit JSONL files are the authoritative source for review state**, with the following mapping contract:

#### 2.1 UID mapping between manifest, split CSV, and audit file

| Entity | Key field | Mapping path |
|---|---|---|
| **Manifest row** | `image_id` (e.g., `ped_Train_cate1_001_caries_01`) | Source identifier; maps to UID via the `image_id` prefix |
| **Split CSV row** | `UniqueId` (e.g., `ped_Test_cate1_001`) | Independent identifier; must be mapped to manifest `image_id` |
| **P2 audit file** | `uid` (e.g., `test_candidate_001`) | Separate namespace; events keyed by UID |

**Critical mapping insight**: The P2 audit UID format (`test_candidate_001`) differs from both the manifest `image_id` format and the split CSV `UniqueId` format. A mapping layer is required.

#### 2.2 Determining the latest valid event

The authoritative review state for a sample is determined by:

1. **Locate the audit file**: `annotation_workspace/review_audit/{uid}_audit.jsonl`
2. **Read all events** in chronological order (by `revision_number`)
3. **The latest event** (highest `revision_number`) provides the current `new_decision` and `reviewer_id`
4. **Validation rules**:
   - Events are append-only; previous events are never overwritten
   - Revision numbers must be sequential (1, 2, 3, ...)
   - If the audit file is missing → sample has NO recorded review state → ineligible
   - If the audit file is malformed (invalid JSON) → treat as NO recorded review state → ineligible
   - If multiple events have the same revision number → raise inconsistency error (data corruption)

#### 2.3 Revision number validation

Each audit event carries `revision_number`. The contract is:

- **First review** (initial `pending_review` state): No audit event created (by design — system default, not reviewer action)
- **Subsequent reviews**: Each change appends a new event with `revision_number = previous_revision + 1`
- **Revision integrity**: If a sample's latest event has `revision_number = N`, there must exist events with revision numbers 1, 2, ..., N-1 for that UID (no gaps)
- **Stale cached states**: Prevented by always reading the audit file fresh at DataLoader construction time; no caching of review state across training runs

#### 2.4 Audit file failure modes

| Failure mode | Resolution |
|---|---|
| **Audit file missing** | Sample has no recorded review state → exclude from training, reason: `no_audit_file` |
| **Audit file malformed (invalid JSON)** | Treat as no recorded review state → exclude, reason: `malformed_audit_file` |
| **Audit file empty (no events)** | Sample has no recorded review state → exclude, reason: `empty_audit_file` |
| **Events with non-sequential revision numbers** | Data inconsistency → raise error during DataLoader construction, halt training |
| **Duplicate revision numbers** | Data inconsistency → raise error during DataLoader construction, halt training |
| **Latest event has `new_decision = "pending_review"`** | Sample is in initial state, not a reviewer action → exclude, reason: `initial_state_not_reviewed` |
| **Latest event has `new_decision = "confirmed_lesion"` AND `reviewer_id != "unknown"`** | Sample is eligible (subject to other gates) |

#### 2.5 Why the audit JSONL is the authoritative source

- **Single writer**: The P2 API is the only endpoint that creates review events; events are append-only with atomic writes
- **Revision tracking**: Each event carries `revision_number` enabling precise state tracking
- **Immutable history**: Corrections append new events; previous events are preserved (never overwritten)
- **Temporal correctness**: The latest event (`events[-1]`) represents the current state at any point in time
- **Separation of concerns**: Review state is managed by the P2 backend; the training pipeline consumes it without managing review logic

**Alternative considered and rejected**: Adding a `review_state` column to the manifest CSV. Rejected because:
- It would need manual synchronization with audit events
- No mechanism to prevent staleness or corruption
- The manifest is also used for non-review purposes (annotation status, reviewer status)
- Adding a column "automatically solves nothing" without a rigorous data contract

## Gap 3: Bind review approval to the exact mask version

### Design requirement:

A review decision must bind to a specific annotation revision, not indefinitely to a UID. If the lesion mask changes after approval, the previous approval must no longer authorize training.

### Mechanism design:

#### 3.1 Review event binding fields

Each audit event already contains immutable identity fields that can serve as the binding mechanism:

| Field | Purpose | Value example |
|---|---|---|
| `event_id` | Unique identifier for the review event | `uuid.uuid4()` |
| `revision_number` | Sequence number for the sample's review history | `1`, `2`, `3`, ... |
| `uid` | The sample's unique identifier | `test_candidate_001` |
| `timestamp_utc` | When the review was recorded | ISO 8601 UTC timestamp |
| `new_decision` | The review state at the time | `confirmed_lesion` |
| `reviewer_id` | Backend-determined reviewer identity | `dentist_01` (or `"unknown"`) |

#### 3.2 Mask version binding

Add two new fields to the audit event `event_data` dict in `record_review()`:

```python
event_data = {
    # ... existing fields ...
    "lesion_mask_path": relative_mask_path,  # e.g., "annotation_workspace/verified_masks/{uid}_verified_mask.png"
    "mask_content_hash": hash_of_mask_file,  # SHA-256 or equivalent immutable fingerprint
    "annotation_revision": revision_number,  # The review event's revision number
}
```

Where `hash_of_mask_file` is computed as:
```python
import hashlib
with open(mask_path, 'rb') as f:
    mask_content_hash = hashlib.sha256(f.read()).hexdigest()
```

#### 3.3 Eligibility check when mask changes

At training eligibility check time (in `get_dataloaders()`):

1. Retrieve the latest audit event for the sample's UID
2. Compute the current mask's content hash: `current_mask_hash = sha256(current_mask_file.read_bytes())`
3. Compare with the stored `mask_content_hash` from the latest audit event
4. **If hashes match**: The review approval applies to the current mask → eligible (subject to other gates)
5. **If hashes don't match**: The mask has changed since the last review → the previous approval no longer applies → sample returns to a review-required state

**Result**: 
- Previous approval is invalidated for the changed mask
- The sample must undergo a new review before entering training
- Historical audit events are preserved (append-only); no events are overwritten
- `previous_decision` in the latest event records what the prior review decided, for audit integrity

#### 3.4 Effect on training eligibility

| Scenario | Eligibility |
|---|---|
| Mask unchanged since last review | Eligible (if other gates pass) |
| Mask modified after last review | Ineligible → must undergo new review |
| No audit file for UID | Ineligible → `no_audit_file` |
| Mask hash mismatch after correction | Ineligible until new review event created |

## Gap 4: Apply eligibility and provenance rules to all splits

### Policy definition per split:

| Split | Eligibility policy | Rationale |
|---|---|---|
| **Training** | Full P2 review gate applies: `confirmed_lesion` review state, authenticated reviewer, valid mask, valid uncertain mask | Training uses clinically reviewed lesion ground truth; model weights are learned here |
| **Validation** | Relaxed but still provenance-gated: `confirmed_lesion` OR `confirmed_negative` with separate policy; authenticated reviewer where possible | Validation evaluates model performance; should use reviewed data but fewer samples may be reviewed initially |
| **Test** | Same as validation, or `confirmed_lesion` only if explicitly reviewed for evaluation | Test assesses final model performance; must not use unreviewed or pseudo-mask data |

### Preventing cross-split leakage:

| Prohibited behavior | Prevention |
|---|---|
| Using training-eligible samples in validation/test | Splits are fixed per CSV; the gate operates per-split on each CSV's data |
| Assigning samples to different splits to make eligibility pass | Split CSVs are read-only; `get_dataloaders()` reads the fixed split CSV specified (train/val/test) |
| Silent reassignment of samples | The gate raises clear errors; no automatic reassignment |

### Split-specific eligibility implementation:

In `get_dataloaders()`, the existing loop iterates over the **train CSV only** (lines 298-383). For val and test, similar filtering would be applied, but with potentially relaxed criteria.

**Proposed implementation**:

```python
def _check_review_eligibility(unique_id, split_type="train"):
    """Check P2 review state eligibility for a sample.
    
    Args:
        unique_id: The sample's UniqueId from the split CSV
        split_type: "train", "val", or "test"
    
    Returns:
        (eligible: bool, reason: str)
    """
    # Look up the UID's review state from the audit file
    # Map unique_id to P2 audit UID (mapping logic depends on project conventions)
    audit_uid = _map_split_uid_to_audit_uid(unique_id)
    
    # Read latest audit event
    events = _read_audit_history(audit_uid)
    if not events:
        if split_type == "train":
            return False, "no_audit_file_training"
        else:
            # Val/test: sample has no review → may be ineligible or use manifest status
            return True, "no_review_but_allowed_val_test"  # or False depending on policy
    
    latest = events[-1]
    new_decision = latest.get("new_decision")
    reviewer_id = latest.get("reviewer_id")
    
    # Training gate: must be confirmed_lesion with authenticated reviewer
    if split_type == "train":
        if new_decision != "confirmed_lesion":
            return False, f"review_state_{new_decision}_not_confirmed_lesion_training"
        if reviewer_id == "unknown":
            return False, "reviewer_id_unknown_not_clinically_verified_training"
    
    # Validation/test: relaxed — confirmed_lesion preferred, but other states allowed
    # if split_type in ("val", "test"):
    #     if new_decision not in ("confirmed_lesion", "confirmed_negative"):
    #         return False, f"review_state_{new_decision}_not_approved_val_test"
    
    return True, ""
```

**Key design decision**: For the initial P2 Phase 1B implementation, the **full training gate applies only to the training split**. Validation and test splits initially use the manifest `annotation_status`/`reviewer_status` fields as a proxy, with the P2 review gate being applied once authenticated reviews are available.

### Preventing pseudo-mask evaluation in validation/test:

The existing pseudo-mask check in `is_eligible()` and `get_dataloaders()` (filename contains `_pseudo`) already prevents pseudo-masks from being used. The P2 gate adds an additional layer: even if a pseudo-mask passes the filename check, the review state gate would exclude it if the review state is not `confirmed_lesion` (for training) or if reviewer_id is "unknown".

### Existing split preservation:

The existing split assignments are preserved unless a separately reviewed migration is approved. The gate reads the fixed split CSV and does not reassign samples between splits.

---

## Complete Design Summary

### Revised end-to-end eligibility flow:

```
For each sample in the training split CSV:
  1. Load image + verified lesion mask + uncertain mask (existing pipeline)
  2. Check mask is NOT a pseudo-mask (existing: _pseudo in filename) → exclude if fails
  3. Check uncertain mask exists and is readable (existing) → exclude if fails
  4. Check uncertain mask has valid values (existing: 0 and/or 255) → exclude if fails
  5. ⭐ NEW: Map sample UniqueId → P2 audit UID → read latest audit event
  6. ⭐ NEW: If no audit file → exclude, reason: no_audit_file
  7. ⭐ NEW: If latest event new_decision != "confirmed_lesion" → exclude, 
           reason: review_state_{decision}_not_confirmed_lesion
  8. ⭐ NEW: If latest event reviewer_id == "unknown" → exclude, 
           reason: reviewer_id_unknown_not_clinically_verified
  9. ⭐ NEW: If mask_content_hash doesn't match latest event → exclude, 
           reason: mask_changed_since_last_review
  10. If all checks pass → sample is eligible for lesion training
  11. If n_eligible == 0 after all gates → raise ValueError with exclusion counts
```

### Authoritative review-state storage contract:

- **Source**: P2 audit JSONL files at `annotation_workspace/review_audit/{uid}_audit.jsonl`
- **Mapping**: Sample UniqueId → P2 audit UID (project-specific mapping; see Section 2.1)
- **Latest event**: `events[-1]` (highest `revision_number`) provides current `new_decision` and `reviewer_id`
- **Revision validation**: Sequential revision numbers; gaps or duplicates indicate data inconsistency
- **Authoritative yes**: Audit JSONL is the single writable source; manifest columns are separate
- **Stale state prevention**: Always read audit file fresh at DataLoader construction; no caching
- **Correction/revocation**: New audit events appended; previous events preserved; mask hash binding ensures old approvals don't persist

### UID and audit-log mapping strategy:

| From → To | Key field | Mapping approach |
|---|---|---|
| Split CSV `UniqueId` → P2 audit `uid` | Project-specific | Define convention: e.g., `UniqueId` prefix maps to audit UID via known pattern. Currently no direct mapping; must be established. |
| Manifest `image_id` → P2 audit `uid` | `image_id` basename | The manifest `image_id` (e.g., `ped_Train_cate1_001_caries_01`) can be mapped by stripping the `_caries_XX` suffix to get the base UID. |
| P2 audit `uid` → audit file | `uid` directly | `annotation_workspace/review_audit/{uid}_audit.jsonl` — direct filename mapping. |

**Recommended mapping**: Establish a convention where the `UniqueId` in split CSVs (e.g., `ped_Test_cate1_001`) maps to the P2 audit UID by extracting the base identifier. The exact mapping depends on the project's naming conventions and should be defined before implementation.

### Authenticated reviewer provenance requirements:

- **Source**: `get_reviewer_id_from_context()` in `app/annotation_api.py`
- **Current value**: `"unknown"` (development-mode placeholder)
- **Requirement for eligibility**: `reviewer_id != "unknown"` AND the review event must be created through the authenticated backend context
- **When auth is integrated**: Replace `get_reviewer_id_from_context()` with a real auth dependency that returns the verified reviewer's unique identity (e.g., `"dentist_01"`, `"dr_smith"`)
- **When auth is NOT available**: Zero samples pass the training gate; `get_dataloaders()` raises `ValueError` with clear explanation
- **Never trust**: Client-supplied reviewer IDs, arbitrary non-empty strings, hardcoded values

### Mask-hash and annotation-revision binding design:

| Component | Design |
|---|---|
| **Mask content hash** | SHA-256 of the verified lesion mask file (`{uid}_verified_mask.png` or path from split CSV) |
| **Annotation revision** | The `revision_number` from the latest audit event |
| **Binding check** | At eligibility check: compute `current_mask_hash = sha256(mask_file.read_bytes())`; compare with `latest_event["mask_content_hash"]` |
| **Hash mismatch** | Previous approval invalidated; sample must undergo new review |
| **Event fields added** | `lesion_mask_path` and `mask_content_hash` added to the `event_data` dict in `record_review()` |
| **Historical preservation** | All existing audit events preserved (append-only); no events overwritten; new events added with updated hash |

### Train/validation/test eligibility policy:

| Split | Review state required | Reviewer ID requirement | Mask hash binding | Rationale |
|---|---|---|---|---|
| **Training** | `confirmed_lesion` | `reviewer_id != "unknown"` (auth required) | Yes — mask hash must match latest event | Only clinically verified lesions with authenticated review enter training weight updates |
| **Validation** | `confirmed_lesion` preferred; `confirmed_negative` allowed | `reviewer_id != "unknown"` preferred; `"unknown"` allowed with clear disclaimer | Yes — mask hash must match latest event (if review exists) | Validation uses reviewed data; if no review exists, manifest status is proxy |
| **Test** | `confirmed_lesion` preferred; `confirmed_negative` allowed | Same as validation | Yes — mask hash must match latest event (if review exists) | Test assesses final model performance; must not use unreviewed data |

**Key point**: For all splits, if no audit event exists for a sample, the behavior is split-dependent:
- **Training**: Ineligible (fail-closed)
- **Validation/Test**: May be allowed with manifest-status proxy, or ineligible depending on project policy

### P4 compatibility confirmation:

| P4 Rule | Status | How it's preserved |
|---|---|---|
| Masked BCE-only objective | ✓ Unchanged | Gate filters samples before loss computation; remaining samples still use Approach A |
| `target = confirmed_mask` | ✓ Unchanged | Gate ensures only confirmed_lesion samples reach loss; target remains confirmed_mask |
| `valid = (uncertain_mask == 0)` | ✓ Unchanged | Gate operates independently; valid mask computation unchanged |
| Zero-valid-pixel sample exclusion | ✓ Unchanged | If all valid pixels are 0 → batch skip (existing behavior, unchanged) |
| Zero-valid-batch skip behavior | ✓ Unchanged | If every image in batch has sum(valid)==0 → skip batch entirely (existing behavior) |
| Optimizer-step tracking | ✓ Unchanged | optimizer_stepped_per_batch flag unchanged; gate affects sample pool, not tracking |
| Scheduler behavior | ✓ Unchanged | Step advancement depends on optimizer_stepped_per_batch, not on gate |
| Evaluation valid-pixel filtering | ✓ Unchanged | Evaluation uses valid_eval mask; gate is upstream of evaluation pipeline |

**The P2 gate is entirely upstream of the P4 loss computation**: it filters the sample pool before any loss calculation, metrics computation, or optimizer steps. All P4 rules remain untouched.

### Failure and recovery behavior:

#### If no samples pass every required gate (training split):

1. `get_dataloaders()` raises `ValueError` with message including:
   - Total training samples examined
   - Number excluded by each reason (pseudo-mask, missing uncertain mask, invalid uncertain mask, **review state not confirmed_lesion**, **reviewer_id unknown**, **mask hash mismatch**, **no audit file**)
   - Up to 5 specific reasons listed
   - Remaining count summarized

2. **Training is aborted** — no backward pass, no optimizer step, no scheduler advance

3. **Clear explanation provided**: e.g., 
   ```
   Zero eligible training samples after filtering (X excluded). Eligibility reasons:
   - review_state_not_confirmed_lesion: ... samples
   - reviewer_id_unknown: ... samples (development-mode; integrate auth for clinical use)
   - no_audit_file: ... samples (no P2 review recorded)
   - mask_hash_mismatch: ... samples (mask changed since last review)
   ```

4. **System does NOT fall back** to pseudo-masks, source labels, or unreviewed samples

5. **Recovery path**: Complete the P2 review workflow for sufficient samples with authenticated reviewer identities and confirmed_lesion state, then re-run `get_dataloaders()`

#### Mask hash mismatch recovery:

1. Sample becomes ineligible for training
2. Reviewer must submit a new review via `POST /annotation/{uid}/review` with `new_decision = "confirmed_lesion"`
3. New audit event created with updated `mask_content_hash` and `revision_number`
4. Sample is re-eligible after new review event is created
5. Historical events preserved; no overwriting

### Exact future files/functions that would need modification:

| File | Function/Section | Change Required |
|---|---|---|
| `src/data/dataset.py` | `get_dataloaders()` | Add review-state eligibility check loop after existing mask checks (before DataLoader construction). Map UniqueId → audit UID. |
| `src/data/dataset.py` | `DentalCariesDataset.__getitem__()` | No change needed (already loads uncertain mask and computes valid_mask) |
| `src/data/dataset.py` | `DentalCariesDataset.is_eligible()` | Optional: add review-state check, but `get_dataloaders()` is the correct entry point |
| `app/annotation_api.py` | `record_review()` | Add `lesion_mask_path` and `mask_content_hash` fields to audit event `event_data` |
| `app/annotation_api.py` | `_append_audit_event()` | No change needed; existing atomic write handles new fields |
| `app/annotation_api.py` | `get_reviewer_id_from_context()` | No change needed (development-mode "unknown" is intentional; replaced when auth integrated) |
| `src/data/dataset.py` | Split CSV reading (val/test loops) | Add similar review-state eligibility checks for val and test splits (relaxed criteria initially) |

### Test cases for all identified gaps:

| # | Scenario | Expected result |
|---|---|---|
| 1 | Sample with `review_state == confirmed_lesion` AND `reviewer_id != "unknown"` AND mask hash matches → **ELIGIBLE** (training) |
| 2 | Sample with `review_state == confirmed_lesion` AND `reviewer_id == "unknown"` → **INELIGIBLE** (reviewer_id_unknown) |
| 3 | Sample with `review_state == pending_review` → **INELIGIBLE** (review_state_not_confirmed_lesion) |
| 4 | Sample with `review_state == uncertain` → **INELIGIBLE** (review_state_not_confirmed_lesion) |
| 5 | Sample with `review_state == confirmed_negative` → **INELIGIBLE** (review_state_not_confirmed_lesion, training) |
| 6 | Sample with no audit file for UID → **INELIGIBLE** (no_audit_file, training) |
| 7 | Sample with pseudo-mask `_pseudo` in filename → **INELIGIBLE** (pseudo_mask, existing check) |
| 8 | Sample with missing uncertain mask → **INELIGIBLE** (missing_uncertain_mask, existing check) |
| 9 | Sample with invalid uncertain mask values → **INELIGIBLE** (invalid_uncertain_mask, existing check) |
| 10 | Sample with mask hash mismatch after modification → **INELIGIBLE** until new review |
| 11 | Sample with `review_state == confirmed_lesion` AND `reviewer_id == "unknown"` in validation split → **MAY BE ALLOWED** (relaxed gate, depends on policy) |
| 12 | All 27 source-labeled negatives → **INELIGIBLE** (review_state=pending_review, not confirmed_lesion) |
| 13 | Zero eligible samples after all gates → **ValueError raised** with exclusion counts by reason and split |
| 14 | Mask modified after review → **Previous approval invalidated**; sample ineligible until new review |
| 15 | Audit file malformed → **Data inconsistency error** during DataLoader construction; training halted |

### Confirmation that no code or data was modified:

**Statement**: During this design-only audit, **no project files or data were modified**.

- `app/annotation_api.py` — Read-only inspection; P2 review system structure documented
- `src/data/dataset.py` — Read-only inspection; training pipeline structure documented; no code changes
- `src/train.py` — Read-only inspection; loss computation documented; no code changes
- `annotation_workspace/candidate_caries_manifest.csv` — Read-only; 341 rows, 10 columns, unchanged
- `annotation_workspace/review_audit/` — Read-only; 1 test event file present, unchanged
- No manifests, annotations, masks, checkpoints, or test files were modified
- No training was executed
- No frontend work was begun

### Final deliverable status:

**DESIGN NOT READY — remaining gaps to resolve before implementation:**

The design identifies four critical gaps that must be closed before the P2 Phase 1B training safety gate can be implemented:

1. **UID mapping convention**: No established mapping between split CSV `UniqueId` and P2 audit UID. Must be defined before code modification.

2. **Authentication integration status**: `get_reviewer_id_from_context()` currently returns `"unknown"`. The gate's `reviewer_id != "unknown"` condition will cause zero samples to pass until auth is integrated. Must decide: (a) implement gate knowing it will block training until auth, or (b) defer the auth check to a later phase.

3. **Mask content hash computation**: The audit event `event_data` currently does not include `lesion_mask_path` or `mask_content_hash`. Must decide on hash algorithm, field addition to `record_review()`, and backward compatibility with existing events.

4. **Split-specific policy decisions**: Validation and test split eligibility criteria need project-level approval. The design proposes relaxed gates for val/test initially, but the final policy requires stakeholder sign-off.

**Next step**: Resolve the four gaps above, then the design will be **READY FOR APPROVAL**. Once approved, the implementation can proceed with the exact code modifications documented in Section "Exact future files/functions that would need modification."

**STOP**: No code or data modifications have been made. This design document is for approval and future implementation only.