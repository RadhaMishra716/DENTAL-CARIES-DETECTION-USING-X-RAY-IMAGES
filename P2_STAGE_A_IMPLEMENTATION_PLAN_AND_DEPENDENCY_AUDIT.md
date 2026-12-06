P2 STAGE A — IMPLEMENTATION PLAN AND DEPENDENCY AUDIT
================================================================================

STRICT READ-ONLY PLANNING AUDIT — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE
================================================================================
- Read-only inspection of P2 Phase 1-5C documents, Stage A1 audit, Stage A2 design
- No source-code modifications
- No authentication implementation
- No reviewer account creation or credential assignment
- No dependency installation
- No deployment or configuration of Auth0/Keycloak
- No modification of review records or audit logs
- No database schema changes
- No deployment or running migrations
- No training, evaluation, inference, or annotation workflows
- New planning audit document only; no earlier reports overwritten
- Wait for explicit user approval before any implementation stage

================================================================================
1. EXISTING ARCHITECTURE FINDINGS
================================================================================

### A. Existing Project Architecture

| Component | File | Current State |
|---|---|---|
| **FastAPI application** | `app/api.py` | Single FastAPI instance; provides `/health`, `/predict`, `/v1/models`; includes CORS with `allow_origins=["*"]`; includes annotation API router at `/annotation` prefix |
| **Annotation API router** | `app/annotation_api.py` | 25+ endpoints under `/annotation` prefix; review submission, status, history, queue; 5-state model (pending_review, confirmed_lesion, confirmed_negative, uncertain, requires_expert_review) with transition validation; `get_reviewer_id_from_context()` returns "unknown" (development placeholder, explicitly disclaimed); append-only JSONL audit log with `os.replace()` atomic write; `ReviewRequest` model excludes reviewer_id (always backend-determined) |
| **Authentication** | `app/annotation_api.py` lines 99-124 | `get_reviewer_id_from_context()` returns "unknown" with explicit TODO: "Replace with real auth dependency, e.g.: Depends(authentication.get_current_user)"; no authentication middleware deployed; disclaimer in every API response|
| **RBAC** | None implemented | Five review states with transition rules (`TRANSITION_RULES`) enforced via `validate_state_transition()` on every API call; no reviewer roles or permissions|
| **Audit log** | `app/annotation_api.py` lines 137-178 | `_append_audit_event()`: temp file + `os.replace()` for atomic write; append-mode "a"; "last-write-wins with audit preservation"; `_read_audit_history()`: reads JSONL events chronologically; `_get_latest_decision()`: returns latest event or None; no event integrity hashes; reviewer_id="unknown" for all events|
| **Persistence** | File-based | JSONL audit files in `annotation_workspace/review_audit/`; manifest CSV in `annotation_workspace/candidate_caries_manifest.csv`; LabelMe JSON annotations in `labelme_review_workspace/annotations_to_edit/`; verified masks in `verified_masks/` (EMPTY); QC previews in `qc_previews/`|
| **Tests** | `tests/test_backend.py`, `tests/test_annotation_pipeline.py` | Health, predict, invalid file, corrupted image, invalid threshold tests; LabelMe parser, manifest ground truth, QC boundary conditions; no reviewer authentication tests|
| **Configuration** | `.env` or environment | No `.env` file found in inspection; CORS `allow_origins=["*"]` hardcoded in `app/api.py:45`; no secret management visible; development/production config not separated|
| **Reviewer identity** | Throughout | `reviewer_id="unknown"` — development-mode placeholder, explicitly disclaimed in `annotation_api.py:112-113` and disclaimer section §8; no session management; no role-based access control|

### B. Occurrences of "unknown" Reviewer Identity

| File | Line(s) | Context |
|---|---|---|
| `app/annotation_api.py:99-124` | `get_reviewer_id_from_context()` returns "unknown"| Development-mode placeholder; TODO for real auth dependency|
| `app/annotation_api.py:121-124` | TODO comment | "Replace with real auth dependency, e.g.: Depends(authentication.get_current_user)"|
| `app/annotation_api.py:215` | `record_review()` calls `get_reviewer_id_from_context()` | reviewer_id always from this function, never from client|
| `app/annotation_api.py:260-264` | Response disclaimer | "reviewer_id='unknown' is a development-mode limitation..."|
| `app/annotation_api.py:335-336` | `submit_review()` response | Includes `reviewer_id` and disclaimer|
| `app/annotation_api.py:373` | `get_review_status()` response | `"current_reviewer": latest.get("reviewer_id", "unknown")`|
| `app/annotation_api.py:377-382` | `get_review_status()` disclaimer | reviewer_id disclaimer|
| `app/annotation_api.py:428-432` | `get_review_history()` disclaimer | reviewer_id disclaimer|

### C. Existing API Routers and Endpoints

| Router | Prefix | Key Endpoints |
|---|---|---|
| `app.api.router` | `/` (main FastAPI app) | `/health`, `/predict`, `/v1/models`|
| `app.annotation_router` | `/annotation` | `POST /{uid}/review`, `GET /{uid}/review`, `GET /{uid}/review/history`, `GET /review-queue`, `/batch`, `/item/{uid}`, `/image/{uid}`, `/qc-preview/{uid}`, `/verified-mask/{uid}`, `/save/{uid}`, `/ingest/{uid}`|

### D. Existing State-Transition Enforcement

| Mechanism | Implementation |
|---|---|
| `REVIEW_STATES` | `{"pending_review", "confirmed_lesion", "confirmed_negative", "uncertain", "requires_expert_review"}`|
| `TRANSITION_RULES` | Dict mapping from-state -> set of allowed to-states; includes corrections-only paths|
| `validate_state_transition(previous, new)` | Raises HTTP 400 for invalid transitions; called on every API review submission|

================================================================================
2. PROPOSED A1-A6 EXECUTION SEQUENCE
================================================================================

The following sequence is designed to implement the Stage A2 corrected authentication
security architecture. Each stage requires explicit user approval before starting.

### Stage A1: Authentication Foundation
**Objective**: Deploy OAuth2 + OIDC middleware into FastAPI; replace `get_reviewer_id_from_context() "unknown"` with `get_current_user()` from authenticated session.

- **Prerequisites**: User approval for Stage A1; identity provider selection (Auth0 recommended)
- **Expected scope**: 
  - Create `app/auth.py` module with OAuth2 scheme (Authorization Code Flow + PKCE)
  - `get_current_user()` dependency injecting authenticated reviewer context
  - Reviewer_id extracted from Auth0 JWT 'sub' claim, never "unknown"
  - Role and credentials extracted from Auth0 custom claims
  - Updated annotation endpoints to use `Depends(get_current_user)` instead of ignoring auth
  - Health endpoint reflects auth status
- **Expected files affected**: `app/auth.py` (NEW); `app/annotation_api.py` (modified endpoints); `app/api.py` (CORS, health)
- **Dependencies**: None (first stage)
- **Tests required**: Unit test `test_auth_tokent_validation()`; integration test that POST /annotation/{uid}/review with valid OAuth2 token returns reviewer_id ≠ "unknown"; unit test that invalid token raises HTTP 401
- **Acceptance criteria**: 
  - OAuth2 middleware successfully validates tokens
  - Every annotation endpoint returns `reviewer_id` ≠ "unknown" when valid session present
  - Invalid/missing token returns HTTP 401
  - Reviewer ID and role available in endpoint logic via `request.state.reviewer_id` and `request.state.reviewer_role`
- **Rollback plan**: Disable OAuth2 middleware (revert `app/auth.py` import and dependency); reviewer_id reverts to "unknown" via `get_reviewer_id_from_context()`
- **Gate 1 milestone supported**: B. Authentication implementation completed; F. Qualified reviewers successfully authenticate

### Stage A2: Reviewer Account and Role Management
**Objective**: Implement reviewer account creation, role assignment, and deactivation workflow.

- **Prerequisites**: A1 completed (authentication foundation); user approval
- **Expected scope**: 
  - Admin API endpoints: `POST /admin/reviewers/`, `PUT /admin/reviewers/{reviewer_id}`, `DELETE /admin/reviewers/{reviewer_id}`
  - Reviewer account store (SQLite prototype, PostgreSQL production) with fields: reviewer_id, full_name, credentials, role, permissions, date_created, last_login, token_revoked
  - Role assignment logic: positive_review, negative_review, uncertain_flag, adjudicator permissions per reviewer
  - Deactivation behavior: tokens invalidated; in-progress reviews flagged "requires_expert_review" or reverted to "pending_review"; existing audit events retained with reviewer_id; sample transferred to admin for re-assignment
  - Role change audit events (see Stage A4)
- **Expected files affected**: `app/auth.py` (enhanced); new `app/admin.py` (NEW, admin API router); database schema migration; `app/annotation_api.py` (role checks)
- **Dependencies**: A1 must be complete (authentication foundation)
- **Tests required**: Unit test that creating reviewer account assigns unique reviewer_id; unit test that assigning role "primary_reviewer" grants positive_review permission; integration test that new reviewer can authenticate and call annotation endpoints; unit test that deactivating reviewer invalidates active sessions
- **Acceptance criteria**: 
  - Admin can create new reviewer account with verified credentials
  - Reviewer assigned unique reviewer_id (format: "dentist_N")
  - Role assigned; permissions enforced per endpoint
  - Admin can deactivate reviewer; associated tokens invalidated
  - New reviewer can authenticate and submit reviews
- **Rollback plan**: Disable admin API endpoints; revert reviewer account store to previous state; deactivated reviewer can be reactivated
- **Gate 1 milestone supported**: A. Security design approved (design already approved); E. Real reviewer accounts provisioned through approved process; H. Account revocation and access-control tests pass

### Stage A3: Protected Annotation and Review APIs
**Objective**: Secure all annotation and review endpoints so reviewer_id is derived from authentication middleware, never from client-supplied request data.

- **Prerequisites**: A1 and A2 completed; user approval
- **Expected scope**: 
  - Modified endpoint signatures: all annotation endpoints require valid session dependency, e.g., `def submit_review(uid: str, req: ReviewRequest, current_user: dict = Depends(get_current_user))`
  - reviewer_id extracted from `current_user`; never from req body or URL params
  - Role-based access checks per endpoint per RBAC matrix (Section 5 of Stage A2 design)
  - Client-supplied reviewer_id explicitly rejected (Pydantic validation or FastAPI dependency rejection)
  - All response disclaimers updated: reviewer_id shows actual authenticated value; disclaimer text modified to reflect production status
- **Expected files affected**: `app/annotation_api.py` (modified endpoints, models); `app/auth.py` (get_current_user dependency); `app/api.py` (CORS if needed)
- **Dependencies**: A1 and A2 must be complete
- **Tests required**: Integration test that POST /annotation/{uid}/review with valid OAuth2 token and valid review decision → 200 response with reviewer_id ≠ "unknown"; integration test that same request without token → 401; integration test that POST with reviewer_id in request body → 400 rejection; integration test that secondary_reviewer role cannot submit confirmed_lesion for non-QA samples (403)
- **Acceptance criteria**: 
  - POST /annotation/{uid}/review with valid session → 200 response with reviewer_id ≠ "unknown"
  - POST /annotation/{uid}/review without session → HTTP 401
  - POST /annotation/{uid}/review with reviewer_id in request body → HTTP 400 rejection
  - GET /annotation/{uid}/review → returns current reviewer_id from session
  - Role-based access enforced (primary_reviewer can submit all decision types; secondary_reviewer restricted to QA samples; adjudicator can override any decision)
  - All response disclaimers reflect actual reviewer identity (not "unknown")
- **Rollback plan**: Remove dependency injection from endpoints; restore reviewer_id from `get_reviewer_id_from_context()` ("unknown"); remove role checks; restore disclaimer text
- **Gate 1 milestone supported**: B. Authentication implementation completed; C. Security and integration tests passed; F. Qualified reviewers successfully authenticate; G. API audit events record verified reviewer identity and role

### Stage A4: Secure Audit-Event Persistence
**Objective**: Enhance audit event persistence with reviewer attribution, HMAC integrity hashes, and concurrency safety.

- **Prerequisites**: A1, A2, A3 completed; user approval; decision on database vs. file-backed persistence
- **Expected scope**: 
  - Enhanced `_append_audit_event()` that includes: reviewer_id (from auth), reviewer_role, event_integrity (HMAC-SHA256 hash of payload excluding integrity field), session_id (optional)
  - Enhanced `_read_audit_history()` that validates event_integrity on each event; reports any tampering
  - Enhanced `_get_latest_decision()` that includes reviewer_role in return
  - Updated `record_review()` to populate all new fields from authenticated session
  - Append-only preservation maintained (events never overwritten)
  - Revision number still incremented correctly for corrections
  - If database-backed: audit_events table schema (see Stage A2 design code block)
  - If file-backed: event_integrity added to each JSONL line; HMAC verification script
- **Expected files affected**: `app/auth.py` (enhanced get_current_user returns reviewer_role); `app/annotation_api.py` (record_review enhanced); new or modified `annotation_workspace/review_audit/{uid}_audit.jsonl` files; database migration (if applicable)
- **Dependencies**: A1, A2, A3 must be complete; decision on persistence mechanism (SQLite prototype vs PostgreSQL production)
- **Tests required**: Unit test that append event includes reviewer_id ≠ "unknown"; unit test that integrity hash recomputation matches stored value; unit test that modifying an event line and re-reading detects tamper; integration test that review submission writes event with all new fields
- **Acceptance criteria**: 
  - Audit event written with reviewer_id ≠ "unknown" (from auth session)
  - Audit event includes reviewer_role field
  - Audit event includes event_integrity = SHA-256 hash (reproducible)
  - Reading back events and recomputing integrity hash matches stored value
  - Tampering (modifying an event line) detected by integrity check
  - Revision number still incremented correctly for corrections
  - All previous events retained (append-only); new correction event appended, not existing event modified
- **Rollback plan**: Revert _append_audit_event() and _read_audit_history() to previous versions; remove event_integrity field; remove reviewer_id/reviewer_role enhancement; if database-backed, revert schema migration
- **Gate 1 milestone supported**: C. Security and integration tests passed; G. API audit events record verified reviewer identity and role

### Stage A5: Concurrency and State-Transition Protection
**Objective**: Implement transaction-safe persistence and enforced state-transition validation under authenticated reviewer identity.

- **Prerequisites**: A1-A4 completed; user approval; persistence mechanism decided (A4)
- **Expected scope**: 
  - Enhanced _append_audit_event() with file-level locking or accept "last-write-wins" with authenticated reviewer attribution
  - Revised record_review() that validates state transition using authenticated reviewer's previous_decision from audit history
  - Concurrency write protection: either file lock (fcntl.flock on POSIX, msvcrt.locking on Windows) or documented "last-write-wins" with reviewer_id attribution
  - State transition enforcement still applies; invalid transitions return HTTP 400 regardless of reviewer identity
  - Revision number correctly incremented for corrections
  - If database-backed: ACID transactions for concurrent INSERTs; revision number managed via database sequence; concurrent review-state updates in same transaction as audit-event INSERT
- **Expected files affected**: `app/auth.py`; `app/annotation_api.py` (record_review); database schema (if applicable); potentially new concurrency-test script
- **Dependencies**: A1-A4 must be complete; persistence mechanism from A4
- **Tests required**: Integration test that two simultaneous POST /annotation/{uid}/review requests with same reviewer_id → both events recorded without corruption; integration test that two simultaneous requests with different reviewer_ids → both events recorded, distinguishable by reviewer_id; integration test that invalid state transition → HTTP 400 regardless of reviewer identity
- **Acceptance criteria**: 
  - Concurrent review submissions from same reviewer_id: events appended without corruption (file locking OR last-write-wins with reviewer_id attribution)
  - Concurrent submissions from different reviewer_ids: events distinguishable via reviewer_id; last-write-wins preserves most recent; audit history readable chronologically
  - State transition validation still enforced; invalid transitions return HTTP 400 regardless of reviewer identity
  - Revision number correctly incremented for corrections
  - No data loss under concurrent load (tested with concurrent API requests)
- **Rollback plan**: Revert concurrency strategy to previous "last-write-wins" os.replace(); if database-backed, revert to file-based; revision numbers may have gaps but events retained
- **Gate 1 milestone supported**: H. Account revocation and access-control tests pass; (also supports B, C, F, G)

### Stage A6: Frontend Login and Permission-Aware UI
**Objective**: Implement React/Vite frontend login/logout UI and permission-aware review workflow.

- **Prerequisites**: A1-A5 completed; user approval; frontend team availability
- **Expected scope**: 
  - Login component: credentials → OAuth2 token exchange → store token in HTTP-only, Secure, SameSite cookie (or browser storage with proper security)
  - Logout component: clear token; invalidate server-side session
  - Reviewer profile display: "Logged in as dentist_N (Role: Primary Reviewer)"
  - Permission-aware UI:
    * Primary reviewer sees: all review decisions, annotation tools, uncertainty mask generation
    * Secondary reviewer sees: QA flagged samples only; blind evaluation mode; Dice computation UI
    * Adjudicator sees: all samples; override controls; dispute resolution UI
    * Read-only auditor sees: audit history export; read-only views
  - Session management UI: "Logout" button; session expiry warning; token refresh (if using refresh token grant)
  - Protected routes: unauthenticated access to /annotation/* redirects to login
  - Token refresh UI (if using refresh token grant)
  - Disclaimer component: still displayed but with actual reviewer_id and role instead of "unknown"
- **Expected files affected**: React/Vite frontend components (outside current Python project scope; documented for coordination); FastAPI auth endpoints (A2: account management); annotation_api.py (A3: protected APIs)
- **Dependencies**: A1-A5 must be complete; frontend team alignment; design mockups
- **Tests required**: Unit test that login with valid credentials → token stored; unit test that logout → token cleared; unit test that unauthenticated API call → redirect to login; integration test that logged-in primary reviewer sees all annotation tools; integration test that logged-in secondary reviewer sees only QA-flagged samples
- **Acceptance criteria**: 
  - Login form submits credentials → OAuth2 token received → reviewer_id and role displayed
  - Logout clears token; subsequent API calls return HTTP 401
  - Reviewer dashboard shows correct role-appropriate UI elements
  - Primary reviewer can access all annotation endpoints; secondary reviewer restricted to QA samples; adjudicator sees override controls
  - Unauthenticated access to /annotation/* redirects to login page
  - Session persists across page refreshes (token stored securely)
  - Token expiry warning displayed before expiration
  - Disclaimer component shows "Logged in as dentist_N (Primary Reviewer)" instead of "unknown"
- **Rollback plan**: Remove frontend auth components; restore unauthenticated API access; restore disclaimer showing "unknown"; reviewer reverts to development-mode workflow
- **Gate 1 milestone supported**: All milestones A-H (comprehensive); particularly F. Qualified reviewers successfully authenticate and G. API audit events record verified reviewer identity and role

================================================================================
3. DEPENDENCY GRAPH

```mermaid
graph TD
    A1[Stage A1: Auth Foundation] --> A2[Stage A2: Account Management]
    A2 --> A3[Stage A3: Protected APIs]
    A3 --> A4[Stage A4: Audit Integrity]
    A4 --> A5[Stage A5: Concurrency Safety]
    A5 --> A6[Stage A6: Frontend UI]
    
    style A1 fill:#lightblue,stroke:#333,stroke-width:2px
    style A2 fill:#lightblue,stroke:#333,stroke-width:2px
    style A3 fill:#lightblue,stroke:#333,stroke-width:2px
    style A4 fill:#lightblue,stroke:#333,stroke-width:2px
    style A5 fill:#lightblue,stroke:#333,stroke-width:2px
    style A6 fill:#lightblue,stroke:#333,stroke-width:2px
    
    %% Gate 1 milestones
    G1[A. Security design approved] -->|prerequisite| A1
    G1[B. Auth implementation] -->|supported by| A1
    G1[C. Tests passed] -->|supported by| A3
    G1[D. IdP configured] -->|prerequisite| A1
    G1[E. Reviewer accounts] -->|supported by| A2
    G1[F. Reviewers authenticate] -->|supported by| A1, A3, A6
    G1[G. Audit events record] -->|supported by| A4
    G1[H. Revocation/tests] -->|supported by| A2, A5
    
    %% User approval gates
    UA1[User Approval A1] --> A1
    UA2[User Approval A2] --> A2
    UA3[User Approval A3] --> A3
    UA4[User Approval A4] --> A4
    UA5[User Approval A5] --> A5
    UA6[User Approval A6] --> A6
```

================================================================================
4. FILE-IMPACT INVENTORY

| Category | Files | Impact Type | Modification Required |
|---|---|---|---|
| **Authentication** | `app/auth.py` (NEW) | Create new module | Implement OAuth2 + OIDC middleware; `get_current_user()` dependency|
| | `app/annotation_api.py` | Modify existing | Integrate `Depends(get_current_user)` into all annotation endpoints; remove reviewer_id from client models|
| | `app/api.py` | Minor modify | CORS config adjustment if needed; health endpoint reflect auth status|
| **API Authorization** | `app/annotation_api.py` | Modify existing | RBAC per-endpoint checks; role-based response disclaimers; client reviewer_id rejection|
| | `app/api.py` | Minor modify | CORS restrict from wildcard; possibly debug mode control|
| **Audit Integrity** | `app/auth.py` | Enhance | Add reviewer_role to get_current_user return; add session_id| 
| | `app/annotation_api.py` | Enhance | Enhanced record_review() with reviewer_id, reviewer_role, event_integrity; HMAC computation|
| | `annotation_workspace/review_audit/{uid}_audit.jsonl` | Modify existing | Add event_integrity field to each JSONL line; maintain append-only|
| | New/modified DB schema (if applicable) | Create/modify | audit_events table with UUID, reviewer_id, reviewer_role, event_integrity, revision_number|
| **Configuration** | `app/api.py` | Modify existing | CORS allowlist restriction (dev vs production); possibly debug mode flag|
| | Environment variables | Add new | AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, AUTH_INTEGRITY_KEY, AUTH_ACCESS_TOKEN_LT_HOURS, AUTH_REFRESH_TOKEN_LT_DAYS, BACKUP_RETENTION_DAYS, etc.|
| **Tests** | `tests/` directory | Create new | test_auth.py, test_rbac.py, test_concurrency.py, test_audit_integrity.py, test_logout.py, test_revoke.py, test_deactivate.py, test_access_control.py|
| | Existing test files | Modify | Add auth/RBAC/audit test cases to existing suites|
| **Documentation** | Various design docs | Reference | Updated design specifications; implementation roadmap; gate criteria|
| **Protected (must NOT modify)** | `app/annotation_api.py` core safety rules | Do NOT remove | State-transition validation, append-only audit design, disclaimer text (update text, don't remove)|
| | `P2_PHASE1-5C` reports | Do NOT modify | Read-only preservation|
| | Existing JSONL audit files | Do NOT modify/delete | Preserve existing events; new events appended with enhanced format|
| | Database data (if already existing) | Do NOT modify | Preserve existing reviewer/account data during migration|

================================================================================
5. AUTHENTICATION INTEGRATION PLAN

### Integration Points for OAuth2 + OIDC + Auth0

| Component | Integration Point | Code Reference |
|---|---|---|
| **OAuth2 + OIDC middleware** | `app/api.py` line 32: `from app.annotation_api import router as annotation_router` → add `from app.auth import get_current_user, oauth2_scheme`| `app/auth.py` design Section 3.4|
| **`get_current_user()` dependency** | All annotation endpoints: `POST /{uid}/review`, `GET /{uid}/review`, `GET /{uid}/review/history`| `app/auth.py:148-210` design; replaced `get_reviewer_id_from_context()` calls|
| **ID token validation** | `get_current_user()` function: verify token with Auth0 userinfo endpoint; validate signature, iss, aud, exp, nbf| `app/auth.py:171-186` design; httpx client to Auth0 /userinfo|
| **Internal reviewer_id mapping** | `sub` claim from Auth0 userinfo → internal reviewer_id format "dentist_N"; stored in audit events, session state| `app/auth.py:189` design; `reviewer_id = userinfo.get("sub")`|
| **Access-token validation** | Per-request validation in `get_current_user()`; issuer (iss), audience (aud), signature, expiry (exp) all validated| `app/auth.py:309-315` design; automatic by httpx, explicitly checked|
| **Refresh-token rotation and reuse** | Auth0 token lifecycle; stored in HttpOnly Secure cookie; single-use + rotation enforced by Auth0; database table optional for custom tracking| `app/auth.py:259-265` design; Auth0 manages; 30-day expiry|
| **Session revocation** | POST /auth/logout endpoint; invalidates current access token AND current refresh token; also invalidates all refresh tokens for reviewer_id| `app/auth.py:271-274` design; Auth0 logout URL; admin revoke-sessions endpoint|
| **MFA** | Auth0 TOTP/SMS/push configuration; reviewer enrolls during onboarding; MFA required for login; session retention for access token lifetime (2 hours)| `app/auth.py:698-701` design; Auth0 manages; TOTP primary, SMS/push secondary|
| **Secure cookies** | FastAPI response sets: `Set-Cookie: access_token=...; HttpOnly; Secure; SameSite=Strict`; never store JWT in localStorage| `app/auth.py:278-285` design; critical XSS mitigation|
| **CSRF protection** | CSRF token for state-changing POST requests; SameSite=Strict cookie attribute; Referer header validation on POST /annotation/{uid}/review| `app/auth.py:287-294` design; defense-in-depth|

### Conflicts with Existing Project Architecture

| Conflict | Resolution |
|---|---|
| **CORS `allow_origins=["*"]`** | Must restrict to development localhost origins in development; production exact origins only (see Stage A2 design 8.1)| Replace wildcard with exact allowlist; separate dev/prod configs|
| **`get_reviewer_id_from_context() "unknown"`** | Must replace all calls with `get_current_user()` dependency; reviewer_id no longer "unknown"| Phase out function; update all 7+ call sites; update disclaimer text|
| **No RBAC enforcement** | Must add reviewer_role checks per endpoint per RBAC matrix (Stage A2 design Section 5)| Implement RBAC middleware; role-permission matrix; endpoint-level authorization|
| **JSONL audit without integrity** | Must enhance with event_integrity (HMAC-SHA256); reviewer_id and reviewer_role fields| Design Stage A4; add HMAC computation; key management; verification script|
| **No session management** | Must implement OAuth2 session; token storage in HttpOnly Secure cookie; logout/revocation| Design Stage A1; OAuth2 flow; cookie attributes; logout endpoint|

================================================================================
6. RBAC IMPLEMENTATION PLAN

### Role-Permission Matrix Enforcement

| Endpoint | Required Permission | Enforcement Mechanism |
|---|---|---|
| **POST /annotation/{uid}/review** | submit_review (primary_reviewer or secondary_reviewer_QA)| RBAC middleware checks reviewer_role from get_current_user(); primary_reviewer can submit all decision types; secondary_reviewer can only submit for QA-flagged samples (validated via QA flag in audit event history for that uid); others receive HTTP 403|
| **GET /annotation/{uid}/review** | view_review (all roles)| RBAC middleware allows all 5 roles; content displayed based on role (primary sees full info; secondary sees QA-blind view; adjudicator sees override controls; auditor read-only)|
| **GET /annotation/{uid}/review/history** | view_audit_history (all roles)| RBAC middleware allows all 5 roles; content displayed based on role|
| **POST /admin/reviewers/** | manage_reviewer_accounts (administrator only)| RBAC middleware checks reviewer_role = "administrator"; others receive HTTP 403|
| **PUT /admin/reviewers/{reviewer_id}** | manage_reviewer_accounts (administrator only)| Same as above|
| **DELETE /admin/reviewers/{reviewer_id}** | manage_reviewer_accounts (administrator only)| Same as above|
| **POST /auth/logout** | revoke_session (all authenticated roles)| RBAC middleware checks reviewer_id from session; all authenticated reviewers can logout|
| **GET /health** | no special permission| Open to all (health check)|

### Self-Approval Prevention (QA Reviewer ID Mismatch)

| Mechanism | Specification | Enforcement Level |
|---|---|---|
| **QA reviewer_id mismatch**| For 20% QA-flagged samples: Reviewer 2's reviewer_id MUST differ from Reviewer 1's; system validates mismatch via audit event comparison before accepting QA sample; if mismatch not detected, QA sample rejected with HTTP 400| ✅ DESIGNED — implemented in QA API endpoint (POST /annotation/{uid}/qa-submit); compares reviewer_id from current session with reviewer_id(s) in audit history for that uid; if same → HTTP 403 "Cannot self-review QA sample; different reviewer required"; different → accepted|
| **Adjudicator cannot be same as QA reviewers**| Adjudicator reviewer_id must differ from both Reviewer 1 and Reviewer 2 for the same QA sample| ✅ DESIGNED — implemented in adjudication API endpoint; checks reviewer_id against audit history; if same → HTTP 403|

### Default-Deny Behavior

| Situation | Behavior |
|---|---|
| **Reviewer without valid session** | All annotation endpoints return HTTP 401; health check still open; admin endpoints return HTTP 403|
| **Reviewer with valid session but wrong role** | Endpoint returns HTTP 403 with detail "Insufficient permissions: {required_role} required"; reviewer_id from session shown in response|
| **Anonymous access to /annotation/*** | Redirect to login page (frontend); API returns HTTP 401|
| **Admin endpoint without admin role** | HTTP 403 "Insufficient permissions: administrator required"|

### Endpoints Currently Lacking Authorization Enforcement

| Endpoint | Current Behavior | Required Change |
|---|---|---|
| **POST /annotation/{uid}/review** | reviewer_id from `get_reviewer_id_from_context()` ("unknown"); no role checks| Add `Depends(get_current_user)`; RBAC checks per matrix; reviewer_id from session|
| **GET /annotation/{uid}/review** | reviewer_id displayed as "unknown" from audit; no role-based content filtering| Add `Depends(get_current_user)`; role-based content display|
| **GET /annotation/{uid}/review/history** | reviewer_id displayed as "unknown" from audit; no role-based filtering| Add `Depends(get_current_user)`; role-based event display|
| **GET /review-queue** | No reviewer authentication check; any user can view queue| Add authentication dependency; restrict to authenticated reviewers with appropriate roles|
| **POST /save/{uid}** | reviewer_decision from request body; no auth check| Add authentication dependency; reviewer_id from session only (ignore client-supplied)|
| **All admin endpoints** | No admin role check| Add administrator role verification|

================================================================================
7. AUDIT INTEGRITY INTEGRATION PLAN

### HMAC-SHA256 Integration with Existing Audit Events

| Existing Field | Enhanced Field | Change |
|---|---|---|
| `event_id` (UUID) | Remains; added to HMAC computation payload| No change to field; included in hash|
| `uid` (physical_image_id) | Remains; included in HMAC computation payload| No change|
| `reviewer_id` | Enhanced: now from auth session, not "unknown"| Critical change; enables reviewer attribution|
| `reviewer_display_name` | Enhanced: from Auth0 'name' claim| Critical change; enables reviewer name display|
| `reviewer_role` | **NEW** field added| Essential for RBAC enforcement and audit attribution|
| `timestamp_utc` | Remains; included in HMAC computation| No change|
| `previous_decision` | Remains; included in HMAC computation| No change|
| `new_decision` | Remains; included in HMAC computation| No change|
| `review_reason` | Remains; included in HMAC computation| No change|
| `evidence_reference` | Remains; included in HMAC computation| No change|
| `revision_number` | Remains; included in HMAC computation| No change|
| **NEW: `event_integrity`** | **HMAC-SHA256(key, payload_without_integrity)**| **CRITICAL** — new field; computed over all other fields; verified on read|

### Canonical Event Serialization

| Step | Procedure |
|---|---|
| **1. Prepare payload**| Collect all event fields EXCEPT `event_integrity`: event_id, uid, reviewer_id, reviewer_display_name, reviewer_role, timestamp_utc, previous_decision, new_decision, review_reason, evidence_reference, revision_number|
| **2. Sort keys**| Alphabetically sort keys for deterministic serialization| Ensures hash consistency across platforms|
| **3. Serialize to JSON**| `json.dumps(payload, sort_keys=True, ensure_ascii=False)`| Standard Python JSON serialization|
| **4. Compute HMAC**| `hmac.new(key_bytes, payload_bytes, hashlib.sha256).hexdigest()`| Produces 64-character hex digest|
| **5. Append to event**| `event_integrity: <computed_hex_digest>` added to JSON object| New field in JSONL line|
| **6. Write to file**| Append JSON line to UID-specific `_audit.jsonl` file| Maintain append-only; never modify existing lines|

### Verification Procedure

| Step | Procedure |
|---|---|
| **1. Read event**| Read JSON line from `_audit.jsonl` file|
| **2. Extract fields**| Separate `event_integrity` from all other fields|
| **3. Recompute HMAC**| Collect all fields EXCEPT `event_integrity`; sort keys; serialize JSON; compute HMAC-SHA256 with same key|
| **4. Compare**| If computed HMAC matches stored `event_integrity` → event intact; if mismatch → tampering detected|
| **5. Log result**| Record verification outcome; mismatches flagged for security review|

### Event Ordering and Sequence Numbers

| Mechanism | Specification |
|---|---|
| **revision_number**| Each event has revision_number; monotonically increasing per UID; managed via database sequence (SQLite: `CREATE SEQUENCE audit_revision_seq START 1`) or version column (PostgreSQL)|
| **New event increment**| `new_revision = previous_revision + 1` where `previous_revision = max(revision_number for same uid)` before append; if no prior events, starts at 1|
| **Concurrent write safety**| Database: ACID transaction ensures atomic increment; File: revision guard before append (read current max, increment, append if no gap)|
| **Monotonicity check**| On read: validate revision_number ascending order; any gap or out-of-order event flagged|

### Key Storage and Rotation

| Key | Storage | Rotation |
|---|---|---|
| **AUTH_INTEGRITY_KEY** (HMAC key)| Environment variable; never in source code; production: secret management (Docker secrets, Kubernetes secrets, cloud secret manager); development: .env file with .gitignore| Rotated every 90 days minimum; immediately if compromise suspected; old key retained for verification window (e.g., 30 days) to allow re-computation of historical events|
| **AUTH0 client secret**| Auth0-managed; no manual rotation| N/A|

### Backup and Recovery Implications

| Scenario | Procedure |
|---|---|
| **Primary audit file corruption**| Restore from external write-once backup (S3 Object Lock, Azure Blob immutable); verify HMAC integrity of backup vs primary|
| **Key rotation**| 1. Retain old AUTH_INTEGRITY_KEY for verification window; 2. Generate new key; 3. Rotate environment variable; 4. Re-verify historical events with old key during window; 5. After window, old key may be securely destroyed|
| **Database migration**| If switching from JSONL to DB-backed: export all events with event_integrity; import into audit_events table; verify HMAC recomputation matches|

### Protection Against Attacker with Database/File Access

| Attack Scenario | Design Mitigation |
|---|---|
| **Modify event + hash**| If attacker modifies event content AND recomputes HMAC with current key → undetected IF they have current key; MITIGATED: key rotation; old keys retained for verification window; external backup with separate key storage|
| **Delete event**| Append-only design prevents deletion; any line removal creates gap in revision_number sequence; detected by monotonicity check; external backup retains original||
| **Insert event**| New events can be appended by authenticated reviewer (legitimate); unauthorized insertion detectable via admin audit review; each event has reviewer_id and event_integrity||
| **Reorder events**| revision_number monotonicity check detects out-of-order events; external backup comparison provides additional detection|

================================================================================
8. SECURITY TEST MATRIX

| Test Category | Specific Tests | Acceptance Criteria |
|---|---|---|
| **Authentication Success** | Valid OAuth2 token → reviewer_id ≠ "unknown"; token validated (sig, iss, aud, exp)| All review API endpoints return 200 with authenticated reviewer_id|
| **Authentication Failure** | Invalid token → HTTP 401; expired token → HTTP 401; malformed token → HTTP 401| All invalid token cases rejected|
| **OIDC Validation** | Issuer (iss) matches AUTH0_ISSUER; audience (aud) matches AUTH0_AUDIENCE; signature valid (Auth0 JWKS); expiry (exp) in future; not-before (nbf) not in future| All OIDC validations pass; token rejected if any fails|
| **PKCE and Nonce** | PKCE code verifier validated; nonce validated if present| PKCE flow completes successfully; nonce check passes|
| **CSRF Protection** | State-changing POST without CSRF token → HTTP 403; SameSite=Secure cookies; Referer validation| CSRF-protected endpoints succeed; non-protected rejected|
| **Secure Cookie** | Cookie has HttpOnly; Secure; SameSite=Strict; not accessible via JavaScript| Cookie inspection; JavaScript `document.cookie` does not include auth token|
| **RBAC Authorization** | Each role has correct permissions; default-deny for unauthorized roles; self-approval blocked in QA| POST /annotation/{uid}/review with primary_reviewer → 200; with secondary_reviewer on non-QA sample → 403; self-review QA sample → 403|
| **Unauthorized Access** | Anonymous access to /annotation/* → redirect/login; endpoint returns 401/403 as appropriate| All unauthenticated annotation API calls rejected or redirected|
| **HMAC Integrity** | Tamper event → HMAC mismatch on recomputation; clean event → HMAC matches| Integrity verification script: 0 mismatches on clean events; >0 mismatches on tampered events|
| **Event Modification** | Modify event line → mismatch detected on re-verification; original event retained in append-only file| Tamper detection: mismatch reported; original event retained|
| **Event Deletion** | Remove event line → gap in revision_number sequence detected; external backup comparison| Tamper detection: gap reported; external backup retained|
| **Event Insertion** | Unauthorized new event appended → detectable via admin review + reviewer_id attribution| Audit review: new event identified; reviewer_id attribution determines legitimacy|
| **Concurrent Writes** | Two simultaneous POST /annotation/{uid}/review → no event loss; revision numbers consistent| Test with 10 concurrent requests: 0 events lost; revision numbers monotonic|
| **Refresh-Token Reuse** | Replay of old refresh token → rejected; new refresh token issued| Auth0 or implementation: single-use detection; 0 reuse attacks|
| **Logout and Revocation** | POST /auth/logout → session invalidated; cannot reuse token; admin revoke-sessions → all sessions for reviewer invalidated| Test: logout then token rejected; admin revoke then all tokens invalidated|
| **Rate Limiting** | >10 login failures/min/IP → IP lockout 15min; >5 review submissions/min/reviewer → throttled| Test: 11th failure → lockout; 6th submission/min → throttled response|
| **Session Expiry** | Access token 2-hour expiry → auto-invalidated; re-authentication required; refresh token 30-day expiry| Test: token after 2h10min → rejected; refresh after 30d → re-authentication required|
| **Account Deactivation** | Deactivated reviewer cannot authenticate; in-progress reviews flagged; audit events retained| Test: deactivate reviewer; subsequent login → rejected; ongoing review preserved with flag|

================================================================================
9. DATA PROTECTION AND ROLLBACK STRATEGY

### Data Protection Classifications

| Data Type | Classification | Protection Requirements |
|---|---|---|
| **Reviewer credentials** (DDS/DMD, license numbers) | HIGHly sensitive| Encrypted at rest; never in source code; accessed only via auth provider; minimum necessary access; rotation every 90 days|
| **Audit event data** (reviewer_id, reviewer_role, decisions) | MEDIUM sensitivity| Protected by HMAC integrity; access controlled by reviewer role; external write-once backup; retention per compliance (7 years clinical)| 
| **Session tokens** (OAuth2 access/refresh) | HIGHly sensitive| HttpOnly Secure cookies; never in JavaScript/localStorage; transmitted only over HTTPS; short lifetime (2h access, 30d refresh); rotation on each use|
| **Patient/sample UIDs** | LOWMEDIUM sensitivity| Pseudonymized; no PHI in audit events; UIDs map to physical_image_id only; no patient names in design|
| **Configuration secrets** (AUTH0_CLIENT_SECRET, AUTH_INTEGRITY_KEY) | HIGHLY sensitive| Environment variables only; never in source code; gitignent; production secret management; rotation every 90 days|

### Rollback Strategy

| Stage | Rollback Trigger | Rollback Procedure |
|---|---|---|
| **A1: Authentication Foundation** | OAuth2 middleware causes critical failures; token validation errors pervasive; reviewer_id not functioning| 1. Disable OAuth2 middleware import in app/api.py<br>2. Re-enable `get_reviewer_id_from_context()` as fallback<br>3. Revert all endpoint dependencies to previous auth method<br>4. Document issues; schedule redesign|
| **A2: Reviewer Account Management** | Admin API causes data corruption; reviewer account store schema errors; deactivation breaks in-progress reviews| 1. Revert database schema migration<br>2. Restore previous reviewer account store state<br>3. Reactivate deactivated reviewers<br>4. Audit all account changes via existing audit trail|
| **A3: Protected Annotation APIs** | RBAC middleware blocks legitimate reviewers; role checks too restrictive; endpoint errors| 1. Remove dependency injection `Depends(get_current_user)` from endpoints<br>2. Restore `get_reviewer_id_from_context()` as reviewer_id source<br>3. Restore original disclaimer text<br>4. Re-test state transition validation|
| **A4: Secure Audit-Event Persistence** | HMAC key management issues; event integrity verification failures; database migration errors| 1. Revert _append_audit_event() and _read_audit_history() to previous versions<br>2. Remove event_integrity field from JSONL lines<br>3. If DB-backed: revert schema migration; restore JSONL fallback<br>4. Re-generate audit events from backup|
| **A5: Concurrency and State-Transition** | File locking causes deadlocks; revision number gaps; data loss under load| 1. Revert to previous "last-write-wins" os.replace() approach (with awareness of limitations)<br>2. If database-backed: revert to file-based JSONL persistence<br>3. Audit all concurrent test results; document lessons learned|
| **A6: Frontend Login/UI** | Frontend auth components break; cookie settings disrupt workflow; CSP conflicts with application| 1. Remove frontend auth components<br>2. Restore unauthenticated API access<br>3. Restore disclaimer showing "unknown"<br>4. Restore original React routing|

### Backup and Disaster Recovery (from Stage A2 design 8.8)

- **Primary audit data**: JSONL files in `annotation_workspace/review_audit/`
- **External write-once backup**: Daily backup to S3 with Object Lock or Azure Blob immutable storage; retention per compliance (7 years clinical); 3-2-1 backup strategy (3 copies, 2 media types, 1 off-site); RPO: 24 hours; RTO: 4 hours
- **Database audit data** (if backed): Automated PostgreSQL/SQLite backup; point-in-time recovery; backup stored in separate region; 3-2-1 strategy; RPO: 1 hour; RTO: 1 hour
- **Disaster recovery drill**: Quarterly restore test from backup; verify integrity; document RPO/RTO; update procedures; quarterly

================================================================================
10. GATE 1 EVIDENCE MAPPING

| Milestone | Required Implementation Stage | Required Evidence Artifact | Verification Procedure | Independent Acceptance Criteria |
|---|---|---|---|---|
| **A. Security design approved** | Design sign-off (completed in Stage A2) | Stage A2 design document signed off; user explicit approval notation| Design review meeting minutes; user approval email/record; "Stage A2 design approved" notation in deployment log| Design is complete and correct (verified by Stage A1 audit); user explicitly approves proceeding to A1 implementation|
| **B. Authentication implementation completed** | A1: Authentication Foundation | Code inspection: `app/auth.py` exists; `get_current_user()` used in endpoint dependencies; test client can authenticate and receive reviewer_id ≠ "unknown"; OIDC userinfo endpoint returns valid userinfo| Unit test: token validation function; integration test: TestClient with OAuth2 token; OIDC userinfo endpoint test| Code inspection passes; test client successfully authenticates and receives reviewer_id ≠ "unknown" in all API responses|
| **C. Security and integration tests passed** | A3: Protected Annotation APIs; A4: Secure Audit-Event Persistence | Test reports: test_auth.py, test_rbac.py, test_concurrency.py, test_audit_integrity.py all pass; coverage threshold met (≥ 80%); no critical/failing tests| Run full test suite; verify coverage metrics; check for any critical/failing tests| Test suite runs; ≥ 80% coverage; all tests pass; no critical failures|
| **D. Identity provider configured securely** | A1: Authentication Foundation; D: Identity provider secure configuration| Auth0 dashboard configuration (redacted); environment variable verification; security audit checklist completed; CSP header present in HTTP responses| Auth0 tenant settings review; env var check; security checklist completion; HTTP response header check for CSP| Auth0 configured with HTTPS redirect URIs; no wildcard authorized origins; MFA enabled for admin; client secret rotated; audience/issuer validated; PKCE configured; CSP header present|
| **E. Real reviewer accounts provisioned through approved process** | A2: Reviewer Account Management | Onboarding documentation; reviewer_id assignment record; credential verification record; reviewer welcome email; first login record; account in active reviewer pool| Documentation review; reviewer_id format verification ("dentist_N"); credential verification record; login analytics| At least 1 qualified reviewer account fully onboarded: admin API POST with verified DDS/DMD credentials; reviewer_id assigned; role assigned; activation email sent; first login recorded|
| **F. Qualified reviewers successfully authenticate** | A1, A3, A6: Auth Foundation, Protected APIs, Frontend UI | Test client or manual test: reviewer logs in via frontend; receives valid OAuth2 token; calls POST /annotation/{uid}/review with authenticated session; reviewer_id in response ≠ "unknown"; audit event records reviewer_id from session; reviewer can submit review decision and it is recorded with authenticated identity| Manual test or test client: reviewer logs in; token received; API call returns reviewer_id = "dentist_01" (or similar, not "unknown"); audit event file contains reviewer_id ≠ "unknown"; review decision recorded with that reviewer_id| Manual process or test: 1 reviewer successfully completes login→token→API call→audit event chain|
| **G. API audit events record verified reviewer identity and role** | A4: Secure Audit-Event Persistence | Audit event files: {uid}_audit.jsonl entries show reviewer_id = "dentist_01", reviewer_role = "primary_reviewer"; HMAC verification script runs successfully; mismatches reported as 0; integrates with Stage A4 design| Audit event file inspection; HMAC verification script execution; mismatch count reported| Read audit events; verify reviewer_id ≠ "unknown"; verify reviewer_role present; run HMAC verification; 0 mismatches|
| **H. Account revocation and access-control tests pass** | A2, A5: Account Management, Concurrency Safety | Test results: test_logout.py, test_revoke.py, test_deactivate.py, test_access_control.py all pass; reviewer can be deactivated and re-activated; access-control matrix verified for all 5 roles × all endpoints| Run test suite: test_logout.py, test_revoke.py, test_deactivate.py, test_access_control.py; verify each passes; perform manual deactivation/re-activation; verify access-control for all role/endpoint combinations| All 4 test files pass; reviewer can be deactivated and re-activated; for each of 5 roles, verify correct HTTP status (200 for authorized, 403 for unauthorized) on all relevant endpoints|

**Gate 1 PASS Status**: GATE 1 PASS only when ALL 8 milestones A-H are demonstrated with evidence. Until then, GATE 1 remains FAIL, regardless of design completion or user approval for design progression.

================================================================================
11. IMPLEMENTATION BLOCKERS

| Blocker | Description | Resolution Path | Dependencies |
|---|---|---|---|
| **B-01: Identity Provider Selection** | Choice between Auth0 (hosted) vs Keycloak (self-hosted) vs other OIDC provider| Auth0 recommended; final decision requires institutional IT policy and user approval| User approval; institutional IT policy; budget consideration|
| **B-02: Credential Verification Process** | DDS/DMD verification for reviewers; how credentials are validated and recorded| Design specifies custom claims in Auth0; implementation requires org policy and process| User approval; institutional policies; credential verification workflow|
| **B-03: Audit Infrastructure** | External write-once backup (S3 Object Lock, Azure Blob immutable); database for audit events; HMAC key management| Design specifies requirements; infrastructure to be built| User approval; infrastructure assessment; budget|
| **B-04: Security Monitoring Setup** | Failed auth logging; unusual pattern alerts; admin action logging; SIEM integration| Design specifies requirements; monitoring tools to be deployed| User approval; security budget; SOC/organizational needs|
| **B-05: MFA Deployment and Enrollment** | TOTP enrollment for reviewers; recovery codes; admin MFA reset procedure| Design specifies policy; implementation requires reviewer onboarding| User approval; reviewer willingness; TOTP devices|
| **B-05: Deployment Configuration** | CORS allowlist, HTTPS enforcement, rate limiting, CSP, debug mode separation| Design specifies exact requirements; deployment to configure these| User approval; DevOps/infrastructure team|
| **B-06: Reviewer Recruitment and Onboarding** | Finding and onboarding qualified dental reviewers; account creation; first login| Design assumes reviewers will be available; actual recruitment is organizational| User approval; institutional reviewer recruitment; credential verification|

**Critical Path Blockers**: B-01 (IdP selection), B-02 (credential verification), B-03 (audit infra), B-06 (reviewer onboarding). These must be resolved to proceed from design to implementation.

================================================================================
12. EXPLICIT APPROVAL REQUIREMENTS

| Level | What It Authorizes | Required By |
|---|---|---|
| **Stage A2 design approval** | Approval to BEGIN implementation stages A1-A6; authorization to start design-to-implementation transition| User sign-off on P2_STAGEA2_CORRECTED_AUTHENTICATION_SECURITY_DESIGN.md; explicit "I approve proceeding to Stage A1 implementation"|
| **Stage A1 completion** | OAuth2 + OIDC middleware live; `reviewer_id` no longer "unknown"; first reviewer authenticates| Must complete all A1 stage requirements; Gate 1 milestones A-B not yet assessed; proceeds to C-H|
| **Gate 1 passing** | ALL 8 milestones (A-H) demonstrated with evidence; reviewer authentication operational; Gate 1 status reported as PASS| All A1-A6 complete + evidence for all milestones; user explicit approval for Gate 1 passing|
| **Training authorization** | ALL 10 training authorization gates PASS + user explicit approval for training| Gate 1-9 all PASS; blocker register resolved; user explicit approval for training initiation| Gate 1 PASS + all other gates + user approval|

**Explicit Authorization Requirements Before Starting Any Stage**:

1. **Stage A2 design must be explicitly approved** by user before any A1-A6 implementation begins
2. **Each stage A1-A6 requires its own explicit approval** before starting (6 separate approval events)
3. **Gate 1 cannot PASS until all 8 milestones (A-H) are demonstrated** — design approval or stage completion alone does NOT make Gate 1 PASS
4. **Training authorization requires ALL 10 gates PASS + user explicit approval** — no stage completion substitutes for Gate 1 passing
5. **No stage proceeds without its required approval** — the sequential roadmap is gated by approvals, not automatic carry-over of status

**Final Requirement**: Wait for explicit user approval before beginning any implementation stage (A1-A6). Stage A2 design sign-off does not authorize implementation; it only grants permission to begin the implementation sequence. Each subsequent stage requires its own approval. Gate 1 remains FAIL until all 8 milestones A-H are demonstrated with evidence.

================================================================================
SAFETY CONFIRMATION (ABSOLUTE)

- ✅ No original project files modified during this planning audit
- ✅ No authentication implemented
- ✅ No external identity provider configured
- ✅ No reviewer accounts created
- ✅ No database or annotation data modified
- ✅ No training, evaluation, or inference executed
- ✅ Read-only inspection and planning only

================================================================================
END OF P2 STAGE A — IMPLEMENTATION PLAN AND DEPENDENCY AUDIT

================================================================================
**Final Instruction**: This planning audit is complete. Wait for explicit user approval 
before beginning any implementation stage (A1-A6). The design is conditionally approved; 
Gate 1 PASS requires independent evidence demonstration after implementation completion.

**New File Created**: `P2_STAGE_A_IMPLEMENTATION_PLAN_AND_DEPENDENCY_AUDIT.md`