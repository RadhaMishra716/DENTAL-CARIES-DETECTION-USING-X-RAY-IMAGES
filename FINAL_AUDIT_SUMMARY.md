# P2 Phase 1B — Training Safety Gate Design: Critical Gap Closure
## Final Audit Summary

## Verification Completed

### 1. Real training pipeline traced
- **`src/train.py`**: Approach A masked BCE-only loss; `masked_bce_with_logits_loss()` with `valid` mask gating; zero-valid-batch skip; optimizer-step tracking; scheduler behavior; evaluation valid-pixel filtering
- **`src/data/dataset.py`**: `DentalCariesDataset.__getitem__()` loads image + verified mask + uncertain mask; computes `valid_mask = (uncertain_mask == 0)`; `is_eligible()` checks pseudo-mask (`_pseudo` in filename) and uncertain mask existence/validity; `get_dataloaders()` filters training samples via dataframe-level eligibility check, raises `ValueError` if zero eligible samples remain
- **`src/evaluate.py`**: Uncertainty-aware metrics; `valid_eval = (uncertain_mask == 0)`; per-category breakdown; threshold sweep on validation only

**Exact pipeline path**: Split CSV → `DentalCariesDataset` → `__getitem__()` (loads image mask uncertain mask) → `get_dataloaders()` eligibility filter → `train_one_epoch()` → `masked_bce_with_logits_loss(logits, target, valid)` with `target = confirmed_mask, valid = (uncertain_mask == 0)`.

### 2. Four critical gaps resolved in design

#### Gap 1 — Reviewer identity
**Current weakness**: `reviewer_id != "unknown"` accepts any non-empty string, including client-supplied values.

**Strict requirement** (designed):
- **1a**: `reviewer_id` derived from `get_reviewer_id_from_context()` — the ONLY backend-determined source
- **1b**: Review event must be traceable to authenticated backend context (not client input)
- **1c**: `reviewer_id == "unknown"` → sample **ineligible** for clinical training (development-mode exclusion)
- **1d**: If genuine authentication unavailable → sample rejected (fail-closed)

**Design principle**: The gate must never accept a non-empty string as proof of authentication. Client-supplied `reviewer_id="dr_smith"` must never qualify. The value must come from the single authorized backend function.

**Status**: ✅ Designed — requires auth integration before implementation.

#### Gap 2 — Authoritative review-state data contract
**Current state**: Data fragmented across manifest CSV (no P2 states), split CSVs (no review state), P2 audit JSONL (5 P2 states), P2 API endpoints.

**Authoritative source recommended**: **P2 audit JSONL files** are the authoritative source for review state, with these components:

- **UID mapping**: Project-specific mapping from split CSV `UniqueId` → P2 audit `uid`. No direct mapping currently exists; must be defined.
- **Latest event**: `events[-1]` (highest `revision_number`) provides current `new_decision` and `reviewer_id`
- **Revision validation**: Sequential revision numbers (1, 2, 3, ...); gaps or → data inconsistency error
- **Failure modes**: Missing/malformed/empty audit file → sample ineligible with clear reason
- **Why JSONL is authoritative**: Single writable source; append-only with atomic revision tracking; immutable history; separation of concerns

**Alternative rejected**: Adding `review_state` CSV column — no mechanism to prevent staleness/corruption; manifest serves other purposes too.

**Status**: ✅ Designed — UID mapping convention needs definition before implementation.

#### Gap 3 — Mask version binding
**Design**: Review event binds to specific mask version via two fields added to audit event `event_data`:

- `lesion_mask_path`: relative path to the verified lesion mask file
- `mask_content_hash`: SHA-256 hash of the mask file contents at time of review

**Binding check** at eligibility time:
1. Retrieve latest audit event for sample's UID
2. Compute `current_mask_hash = sha256(mask_file.read_bytes())`
3. Compare with `latest_event["mask_content_hash"]`
4. **Hash match**: Review approval applies to current mask → eligible (subject to other gates)
5. **Hash mismatch**: Mask changed since last review → previous approval invalidated → sample returns to review-required state

**Effect**: Historical audit events preserved (append-only); no events overwritten; new review required after mask change.

**Status**: ✅ Designed — audit event fields need addition before implementation.

#### Gap 4 — All splits eligibility policy
**Policy defined per split**:

| Split | Required review state | Reviewer ID requirement | Mask hash binding |
|---|---|---|---|
| **Training** | `confirmed_lesion` | `reviewer_id != "unknown"` (auth required) | Yes |
| **Validation** | `confirmed_lesion` preferred; `confirmed_negative` allowed | `"unknown"` allowed with disclaimer | Yes (if review exists) |
| **Test** | `confirmed_lesion` preferred; `confirmed_negative` allowed | Same as validation | Yes (if review exists) |

**Cross-split leakage prevention**:
- Splits read from fixed CSV; gate operates per-split data
- No sample reassignment between splits
- Pseudo-mask evaluation prevented by both `_pseudo` check and review state gate

**Status**: ✅ Designed — split-specific policies need stakeholder approval.

### 3. P4 Approach A preservation
All P4 rules preserved (confirmed):
- Masked BCE-only objective ✓
- `target = confirmed_mask` ✓
- `valid = (uncertain_mask == 0)` ✓
- Zero-valid-pixel sample exclusion ✓
- Zero-valid-batch skip behavior ✓
- Optimizer-step tracking ✓
- Scheduler behavior ✓
- Evaluation valid-pixel filtering ✓

**Gate location**: Upstream of loss computation — filters sample pool before any BCE calculation, metrics, or optimizer steps.

**Status**: ✅ Confirmed — no P4 rule changes required.

### 4. Empty-dataset behavior
If no samples pass every required gate (training split):

1. `get_dataloaders()` raises `ValueError` with message including:
   - Total training samples examined
   - Number excluded by each reason (pseudo-mask, missing/invalid uncertain mask, **review state not confirmed_lesion**, **reviewer_id unknown**, **no audit file**, **mask hash mismatch**)
   - Up to 5 specific reasons listed
   - Remaining count summarized

2. Training aborted — no backward pass, no optimizer step, no scheduler advance

3. System does NOT fall back to pseudo-masks, source labels, or unreviewed samples

4. Recovery: Complete P2 review workflow for sufficient samples with authenticated reviewer identities and `confirmed_lesion` state, then re-run `get_dataloaders()`

**Status**: ✅ Designed — error messaging and recovery behavior specified.

### 5. No code or data modifications
**Statement**: During this design-only audit, **no project files or data were modified**.

- `app/annotation_api.py` — Read-only inspection; P2 review system structure documented
- `src/data/dataset.py` — Read-only inspection; training pipeline structure documented
- `src/train.py` — Read-only inspection; loss computation documented
- `annotation_workspace/candidate_caries_manifest.csv` — Read-only; 341 rows, 10 columns, unchanged (all 27 negative records preserved with `annotation_status=confirmed_negative_candidate`, `reviewer_status=verified_non_caries`)
- `annotation_workspace/review_audit/` — Read-only; 1 test event file present, unchanged
- No manifests, annotations, masks, checkpoints, or test files modified
- No training executed
- No frontend work begun

### 6. Final deliverable status

**DESIGN NOT READY — remaining gaps to resolve before implementation**

The design is comprehensive and complete as a design document, but **NOT READY FOR APPROVAL** for implementation because four critical gaps remain unresolved:

| Gap | Issue | Resolution needed |
|---|---|---|
| **1. UID mapping convention** | No established mapping between split CSV `UniqueId` and P2 audit `uid` | Define project-specific mapping convention (e.g., prefix extraction, lookup table, or naming pattern) |
| **2. Authentication integration status** | `get_reviewer_id_from_context()` returns `"unknown"` (development-mode) | Decide: (a) implement gate knowing it will block training until auth integrated, or (b) defer auth check to later phase. Currently, gate will cause `ValueError` with clear explanation that no authenticated reviews exist. |
| **3. Mask content hash computation** | Audit events lack `lesion_mask_path` and `mask_content_hash` fields | Add fields to `record_review()` `event_data` dict; define SHA-256 hash computation; ensure backward compatibility with existing events (new fields optional, ignored if absent) |
| **4. Split-specific policy decisions** | Validation/test eligibility criteria need project-level approval | Stakeholder sign-off on: (a) whether val/test use same gate as training or relaxed policy, (b) what happens when no audit event exists for val/test samples |

**Next steps to reach DESIGN READY FOR APPROVAL**:

1. **Define UID mapping convention** between split CSV `UniqueId` and P2 audit `uid`
2. **Decide on auth integration timeline**: Implement gate knowing it will block training until `get_reviewer_id_from_context()` returns non-"unknown" identities, OR defer the reviewer_id check to a later P2 Phase 1C
3. **Add mask hash fields** to audit event in `record_review()` — `lesion_mask_path` and `mask_content_hash` (optional fields; existing events without these fields are still valid)
4. **Obtain stakeholder approval** on split-specific eligibility policies (training full gate vs. validation/test relaxed gate)

**Once all four gaps are resolved, the design will be READY FOR APPROVAL** and implementation can proceed with the exact code modifications documented in the design (primarily in `src/data/dataset.py:get_dataloaders()` and `app/annotation_api.py:record_review()`).

**STOP — No code or data modifications have been made. This is a design-only audit.**