P2 STAGE A — REVIEWER AUTHENTICATION FEASIBILITY ASSESSMENT
================================================================================

DESIGN-ONLY — FEASIBILITY ASSESSMENT AND DESIGN ONLY

================================================================================
SAFETY AND SCOPE
================================================================================
- Read-only inspection of existing project files (app/api.py, app/annotation_api.py,
  tests/, annotation_pipeline/, etc.)
- No source-code modifications
- No authentication implementation
- No reviewer onboarding
- No deployment
- New design document only; no earlier reports overwritten
- Wait for explicit user approval before any implementation stage

================================================================================
1. INSPECT EXISTING AUTHENTICATION AND BACKEND ARCHITECTURE
================================================================================

1.1 FastAPI Application Structure (app/api.py)
--------------------------------------------------------------------------------
The FastAPI backend (app/api.py) provides:
- GET /health — System health, model parameters, architecture metadata
- POST /predict — Caries segmentation prediction (model-dependent)
- CORS middleware: allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
- Includes annotation_api router at prefix /annotation

No authentication middleware is configured at the FastAPI app level.
The app includes CORSMiddleware with wildcard origins — this is a security
concern for production deployment.

1.2 Annotation API Architecture (app/annotation_api.py)
--------------------------------------------------------------------------------
Key findings from comprehensive review:

AUTHENTICATION STATUS (EXPLICITLY DOCUMENTED):
- Line 99-124: `get_reviewer_id_from_context()` returns "unknown"
- Lines 102-113: Explicit disclaimer: "In this project there is no deployed
  authentication infrastructure. This function returns 'unknown' as a
  development-mode placeholder."
- Lines 112-113: TODO comment: "Replace with real auth dependency, e.g.:"
  `Depends(authentication.get_current_user)`
- Lines 117-119: CRITICAL: "Decisions with reviewer_id='unknown' are NOT
  clinically verified. This is a development-mode limitation, not a production
  security feature."
- Lines 214-215: `record_review()` always calls `get_reviewer_id_from_context()`
  — reviewer_id is NEVER from the client, but also NEVER authenticated
- Lines 248-250: Audit events only appended when `previous_decision is not None`
  (i.e., not the initial pending_review state)
- Lines 260-264: Response includes disclaimer about reviewer_id='unknown' limitation

AUDIT LOG IMPLEMENTATION:
- Lines 137-162: `_append_audit_event()` — temp file + os.replace for atomic write
- Lines 165-178: `_read_audit_history()` — reads JSONL events chronologically
- Lines 181-186: `_get_latest_decision()` — returns latest event or None
- Lines 193-265: `record_review()` — core review recording logic
- Append-mode "a" in open() ensures JSONL events append (not overwrite)
- os.replace() provides atomic write on POSIX; less guaranteed on Windows

REVIEW ENDPOINTS (all under /annotation prefix):
- POST /{uid}/review — Submit review decision
- GET /{uid}/review — Get current review status
- GET /{uid}/review/history — Get all recorded review events
- GET /review-queue — List candidates needing review
- Additional endpoints: /batch, /item/{uid}, /image/{uid}, /qc-preview/{uid},
  /verified-mask/{uid}, /save/{uid}, /ingest/{uid}

MANIFEST AND WORKSPACE:
- Reads from annotation_workspace/candidate_caries_manifest.csv (341 rows)
- Label review workspace: annotation_workspace/labelme_review_workspace/
- Annotations: only caries_candidate_bbox rectangles (NO lesion polygons traced)
- Verified masks: annotation_workspace/verified_masks/ (EMPTY directory)
- QC previews: annotation_workspace/qc_previews/
- Manual backups: annotation_workspace/manual_annotation_backups/

NO AUTHENTICATION INFRASTRUCTURE EXISTS anywhere in the codebase. The
`reviewer_id="unknown"` is a development-mode placeholder with explicit
disclaimers throughout.

1.3 Existing Reviewer Identity Implementation
--------------------------------------------------------------------------------
- `reviewer_id="unknown"` throughout — development-mode placeholder
- No session management
- No role-based access control
- No login/logout endpoints
- No password handling or credential storage
- No trusted server-side identity derivation
- Client can (and does) supply any reviewer_id value (though the code
  explicitly ignores client-supplied values and always uses
  `get_reviewer_id_from_context()`)

1.4 Tests Related to Review States and Audit History
--------------------------------------------------------------------------------
- tests/test_backend.py — Health, predict, invalid file, corrupted image,
  invalid threshold tests (no reviewer authentication tests)
- tests/test_annotation_pipeline.py — LabelMe parser, manifest ground truth,
  QC boundary conditions (no reviewer authentication tests)

================================================================================
2. DESIGN SECURE REVIEWER AUTHENTICATION
================================================================================

2.1 Authentication Approach Evaluation

| Approach | Assessment | Fit for This Project |
|---|---|---|
| **Server-side authenticated sessions** (recommended) | Session tokens issued after credential verification; reviewer_id derived from session middleware on each API call; cannot be spoofed by client | ✅ BEST FIT — aligns with design requirements; compatible with FastAPI dependency injection; existing code structure supports this via `Depends()` |
| **Trusted identity provider (OAuth2/LDAP/SAML)** | External identity provider validates credentials; issued tokens reviewed by middleware | ✅ SUITABLE — recommended for institutional deployment; may require IT coordination |
| **Client-supplied reviewer_id with server validation** | Client submits reviewer_id; server verifies against directory | ❌ INSUFFICIENT — design explicitly prohibits this; current code already rejects client-supplied IDs but without server-side verification, any value including "unknown" passes |
| **API keys per reviewer** | Each reviewer has unique API key; validated per request | ⚠️ PARTIAL — workable for small number of reviewers but doesn't scale to institutional review; no built-in session management or revocation |
| **None / current "unknown" placeholder** | No authentication; every review marked unauthenticated | ❌ UNACCEPTABLE for production — all gates fail without this (Gate 1) |

2.2 Recommended Authentication Architecture

```
FastAPI Application Layer
│
├── Authentication Middleware (dependency injection)
│   • Verifies session token on each request
│   • Extracts authenticated reviewer_id, role, permissions
│   • Rejects requests without valid session
│
├── Session Management
│   • Token issuance after credential verification
│   • Token expiry with refresh mechanism
│   • Revocation endpoint (logout, credential expiry)
│   • Concurrent session control
│
├── Role-Based Access Control (RBAC)
│   • Permissions assigned per reviewer
│   • positive_review, negative_review, uncertain_flag, adjudicator
│   • Permission revocation on credential expiry
│
├── API Endpoints (unchanged signature, auth-enhanced)
│   • All annotation endpoints require valid session
│   • reviewer_id derived from session, NOT client-supplied
│   • Audit events include authenticated reviewer_id
│
└── Production Configuration
    • Session secrets managed via environment variables
    • CORS restricted to trusted origins
    • HTTPS enforcement
```

2.3 Session Authentication Design (FastAPI Dependency Injection)

```python
# Pseudocode for FastAPI dependency injection approach
# This would be placed in a separate auth module

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2AuthorizationCodeBearer
import httpx  # for identity provider validation

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")  # or authorization code flow

async def get_current_user(token: str = Depends(oauth2_scheme)):
    """Verify session token and return authenticated reviewer info."""
    # 1. Validate token with authentication backend/identity provider
    # 2. Extract reviewer_id, role, permissions from token payload
    # 3. Check token not expired, not revoked
    # 4. Return reviewer context object
    #
    # If invalid: raise HTTPException(
    #     status_code=status.HTTP_401_UNAUTHORIZED,
    #     detail="Invalid or expired session token"
    # )
    #
    # If valid: return {"reviewer_id": "...", "role": "...", "permissions": [...]}
```

2.4 Reviewer Account Provisioning

| Feature | Specification |
|---|---|
| Account creation | Admin-mediated; cannot be self-registered in production |
| Credential verification | DDS/DMD or equivalent in pediatric dentistry required |
| Reviewer ID format | "dentist_N" where N is unique system-generated identifier |
| Role assignment | Admin assigns: primary_reviewer, secondary_reviewer, adjudicator, auditor |
| Account deactivation | Admin can revoke; tokens invalidated on deactivation |
| Password handling | Never stored locally; verified via external identity provider |
| Onboarding steps | 1. Submit credentials<br>2. Identity verification<br>3. Reviewer ID assignment<br>4. Role assignment<br>5. Session token issuance |

================================================================================
3. DEFINE REVIEWER ROLES AND PERMISSIONS
================================================================================

3.1 Role Definitions

| Role | Description | Permissions |
|---|---|---|
| **Administrator** | System management; account provisioning | • Create/deactivate reviewer accounts<br>• Assign/revoke roles and permissions<br>• Configure QC thresholds (MAX_LESION_AREA_PCT, SOFT_WARNING_PCT)<br>• View all audit history<br>• Manage annotation workspaces<br>• Approve training authorization |
| **Primary Dental Reviewer** | Lesion annotation and review | • View annotation candidates<br>• Create/edit lesion polygons (caries_lesion_polygon)<br>• Submit review decisions (confirmed_lesion, confirmed_negative, uncertain, requires_expert_review)<br>• Mark uncertain margins (uncertain_caries_margin flag)<br>• Generate uncertainty masks<br>• Approve own negative cases (within scope)<br>• Cannot independently adjudicate QA disagreements |
| **Independent Second Reviewer** | Dual-reviewer QA (20% sample) | • View annotation candidates<br>• Evaluate same physical_image_group independently<br>• Submit review decisions blind to Reviewer 1's decision<br>• Compute agreement measures (Dice coefficient)<br>• Cannot approve own annotations in QA context<br>• Escalate disagreements to adjudicator |
| **Adjudicating Dental Expert** | Third-reviewer dispute resolution | • View all annotated samples and audit history<br>• Resolve QA disagreements (Dice < 0.70 AND no exact decision)<br>• Final decision is binding for sample eligibility<br>• Can override/amend any reviewer decision<br>• Annotate uncertain regions<br>• Reviewer ID "adjudicator_N" with special permissions |
| **Read-Only Auditor** | Audit history observation | • View audit history and event logs<br>• Export audit data<br>• Cannot submit reviews or modify annotations<br>• Cannot change QC thresholds or split assignments |

3.2 Permission Rules (Preventing Self-Adjudication)

| Rule | Specification |
|---|---|
| **No self-approval in QA** | Independent second reviewer MUST be different reviewer_id from initial reviewer for QA flagged samples; system enforces reviewer_id mismatch via audit event comparison |
| **Adjudicator override** | Adjudicator can change any decision; their reviewer_id takes precedence; full audit trail retains original reviewer decisions |
| **Admin neutrality** | Admin cannot directly change a sample's decision to "confirmed_lesion" without going through review API; all changes must follow state transition rules |
| **QA sample blindness** | When Reviewer 2 evaluates a QA sample, Reviewer 1's reviewer_id and decision are hidden during evaluation; comparison happens after both decisions recorded |

3.3 Role Assignment Workflow

```
Admin creates reviewer account
    ↓
Identity verified (DDS/DMD or equivalent)
    ↓
Reviewer ID assigned (e.g., "dentist_01")
    ↓
Role assigned based on function:
    ├── primary_reviewer → positive_review + negative_review + uncertain_flag
    ├── secondary_reviewer → QA dual-review permission
    ├── adjudicator → override + all review permissions
    └── auditor → read-only audit history permission
    ↓
Session token issued upon login
    ↓
Token included in API request authorization header
    ↓
Backend middleware extracts reviewer_id, role from token
    ↓
API enforces role-appropriate permissions
```

================================================================================
4. DESIGN SECURE AUDIT HISTORY
================================================================================

4.1 Existing JSONL Audit Implementation Assessment

| Aspect | Current Design | Production Readiness |
|---|---|---|
| **Format** | JSONL (one JSON object per line) appended to UID-specific file | ✅ Adequate for append-only history |
| **Atomic write** | temp file + os.replace() | ⚠️ PARTIAL — os.replace() atomic on POSIX, less guaranteed on Windows; adequate for single-server deployments |
| **Append-mode** | "a" in open() ensures events append (not overwrite) | ✅ Correct for JSONL history |
| **Event fields** | event_id, uid, reviewer_id, reviewer_display_name, timestamp_utc, previous_decision, new_decision, review_reason, evidence_reference, revision_number | ✅ Comprehensive; covers all required audit dimensions |
| **Concurrency safety** | "last-write-wins with audit preservation" design note | ⚠️ RISK — without authenticated reviewer_id, cannot distinguish who wrote what; with auth, can attribute events correctly |
| **Tamper detection** | None built-in; append-only prevents silent overwrite but does not detect modification | ❌ MISSING — no integrity verification (hash, signature) for production clinical use |
| **Reviewer attribution** | reviewer_id from `get_reviewer_id_from_context()` returns "unknown" | ❌ INSUFFICIENT — without auth, audit documents "who" as "unknown" |

4.2 Enhanced Audit Event Specification

Each audit event must include these fields:

| Field | Type | Description |
|---|---|---|
| event_id | UUID (e.g., "6479134a-1192-4298-b89f-f2eb6ab512c5") | Unique identifier for this audit event |
| uid | string | Candidate physical-image ID (e.g., "ped_Train_cate1_001") |
| reviewer_id | string | Authenticated identifier (e.g., "dentist_01"; NOT "unknown") |
| reviewer_display_name | string | Expert's full name (from verified credentials) |
| reviewer_role | string | Role: "primary_reviewer", "secondary_reviewer", "adjudicator", "administrator" |
| timestamp_utc | ISO 8601 UTC timestamp | When the review decision was made |
| previous_decision | string or null | Prior state; null if initial review |
| new_decision | string | One of: pending_review, confirmed_lesion, confirmed_negative, uncertain, requires_expert_review |
| review_reason | string or free text | Clinical rationale from reviewer |
| evidence_reference | string or null | Study ID, dentist ID, radiographic findings, etc. |
| revision_number | integer | Starts at 1; incremented for corrections |
| event_integrity | string (SHA-256 hash) | Hash of event payload for tamper detection; computed over all fields EXCEPT this field |
| session_id | string | Optional: ties event to login session for revocation tracking |

4.3 Append-Only Audit Persistence Strategy

| Strategy | Specification |
|---|---|
| **File structure** | `_AUDIT_DIR / f"{uid}_audit.jsonl"` — one event per line |
| **Write mechanism** | 1. Write to temp file: `filepath.with_suffix(".tmp")`<br>2. `open(tmp_path, "a", encoding="utf-8")` — append mode<br>3. `os.replace(tmp_path, filepath)` — atomic replace |
| **Concurrency protection** | os.replace() is atomic on most filesystems; last-write-wins<br>With authenticated reviewer_id: can distinguish reviewers via reviewer_id field<br>Without auth: cannot distinguish; last-write-wins may overwrite another reviewer's event |
| **Tamper detection** | Each event includes `event_integrity` field = SHA-256 hash of all other fields<br>Verification script can recompute hash and detect modifications<br>Append-only prevents silent overwrite but hash integrity must be checked separately |
| **Retention** | All events retained indefinitely; never overwritten or deleted<br>Previous events retained when corrections occur (revision_number incremented, new event appended)<br>Adjudication events link to original events via uid and revision history |
| **Query capability** | `_read_audit_history(uid)` → reads all events in chronological order<br>_get_latest_decision(uid) → returns latest event or None<br>Events sorted by revision_number for chronological order |

4.4 Concurrency Safety Assessment

The existing `_append_audit_event()` design has these properties:

✅ **Correct**:
- temp file + os.replace() prevents partial writes
- append-mode "a" ensures events are not overwritten
- JSONL format is human-readable and machine-parseable
- revision_number tracking enables correction history

⚠️ **Conditional** (requires authenticated reviewer_id):
- Without auth: "last-write-wins" cannot distinguish reviewers; event_integrity hash needed for tamper detection
- With auth: reviewer_id field in each event enables reviewer attribution; concurrency safety improved but still needs file-locking for simultaneous writes from same reviewer

❌ **Insufficient** (current state):
- reviewer_id="unknown" for all events → cannot attribute events to specific reviewers
- No event_integrity/hash field → no tamper detection
- No session management → no revocation or expiry tracking
- No concurrent write locking → potential race conditions under load

**Recommendation**: Enhance _append_audit_event() to include event_integrity (SHA-256 hash of event payload excluding the integrity field itself) and reviewer_role fields. Implement session-based reviewer_id derivation from authentication middleware. Add file-level locking or accept "last-write-wins" with the understanding that authenticated reviewer_id enables attribution.

================================================================================
5. SECURITY THREAT ASSESSMENT
================================================================================

5.1 Threat Matrix

| Threat | Likelihood | Impact | Mitigation | Residual Risk |
|---|---|---|---|---|
| **Client-side reviewer ID spoofing** | HIGH (current state) | CRITICAL — unauthorized reviews attributed to falsified identity | Require server-side authenticated session; reject ALL client-supplied reviewer_id values; derive reviewer_id from authentication middleware session | ✅ ELIMINATED with auth middleware |
| **Unauthorized review submissions** | HIGH (current state) | CRITICAL — false lesion/negative decisions recorded | Every API endpoint requires valid session token; reviewer_id from middleware only; no endpoint accepts reviewer_id from client request body | ✅ ELIMINATED with auth middleware + session req. |
| **Session theft** | MEDIUM | HIGH — attacker uses stolen token to submit reviews | HTTPS-only cookies; token binding; short session expiry (e.g., 8 hours); refresh token mechanism; secure flag on cookies; HttpOnly flag | ⚠️ REDUCED BUT NOT ELIMINATED |
| **CSRF (Cross-Site Request Forgery)** | MEDIUM | HIGH — attacker forces user to submit review without consent | CSRF tokens for state-changing requests; SameSite cookie attribute; Referer header validation; anti-CSRF tokens in forms | ⚠️ REDUCED BUT NOT ELIMINATED |
| **Privilege escalation** | LOW (with auth) | CRITICAL — reviewer gains higher-role permissions | RBAC enforcement; reviewer_id and role verified per request; admin assigns roles; permission checks per endpoint; cannot self-promote | ✅ ELIMINATED with proper RBAC |
| **Audit-log modification** | MEDIUM | HIGH — erased or altered audit trail compromises accountability | event_integrity SHA-256 hash per event; append-only file operations; immutable storage or write-once media; separate audit log backup; integrity verification scripts | ⚠️ REDUCED BUT NOT ELIMINATED |
| **Concurrent review conflicts** | MEDIUM | MEDIUM — overlapping reviews, race conditions in audit writes | File-level locking or atomic write strategy (os.replace()); revision_number tracking; event_integrity for detection; accept "last-write-wins" with authenticated attribution | ⚠️ MANAGED BUT NOT ELIMINATED |
| **Duplicate or out-of-order events** | LOW | MEDIUM — incorrect sample state tracking | revision_number incremented per change; events sorted by revision_number; state transition validation (validate_state_transition) enforces allowed transitions; below-threshold disagreements handled via adjudication | ✅ MANAGED via transition rules |
| **Accidental exposure of reviewer credentials** | LOW | HIGH — credentials compromised if stored insecurely | Never store plaintext passwords; verify via external identity provider (OAuth2, LDAP, SAML); environment variables for session secrets; no password fields in API requests | ✅ ELIMINATED with proper credential handling |

5.2 Threat Summary

| Category | Status |
|---|---|
| **Client-side reviewer ID spoofing** | Critical — requires immediate auth middleware deployment |
| **Unauthorized review submissions** | Critical — same as above; gate 1 blocker |
| **Session theft** | High — mitigated by HTTPS, token expiry, secure cookies |
| **CSRF** | High — mitigated by anti-CSRF tokens, SameSite cookies |
| **Privilege escalation** | Critical — requires RBAC enforcement with auth |
| **Audit-log modification** | High — requires event_integrity hashes + append-only |
| **Concurrent review conflicts** | Medium — manageable with file locking + auth |
| **Duplicate/out-of-order events** | Low — managed via revision_number + transition validation |
| **Credential exposure** | Low — eliminated with external identity provider |

================================================================================
6. TECHNOLOGY AND DEPLOYMENT FEASIBILITY
================================================================================

6.1 Recommended Authentication Technology Stack

| Component | Recommendation | Rationale |
|---|---|---|
| **Authentication approach** | OAuth2 with institutional identity provider (e.g., Keycloak, Auth0, Azure AD, Google Workspace for Education) | Industry-standard; supports federated identity; supports session management, token revocation, RBAC; compatible with FastAPI via OAuth2PasswordBearer or OAuth2AuthorizationCodeBearer |
| **Session management** | OAuth2 session tokens with JWT payload; short expiry (8h), refresh via refresh_token grant | Stateless enough for distributed deployment; FastAPI dependency injection supports OAuth2 scheme; refresh tokens handle prolonged sessions without re-authentication |
| **Database/persistent storage** | User account store: reviewer_id, full name, DDS/DMD credentials, role, permissions, token revocation list, session expiry | Can use existing FastAPI-compatible databases: PostgreSQL, MongoDB, or even a simple JSON file for prototype; must integrate with authentication middleware |
| **Secret management** | Environment variables for session secrets; never hardcode; use secrets management in deployment (Docker secrets, Kubernetes secrets, .env files with restricted access) | Compatible with current FastAPI setup; no code changes to expose secrets; production deployment should use proper secret management |
| **CORS configuration** | Restrict from wildcard `["*"]` to trusted frontend origins only | Current `allow_origins=["*"]` is development-friendly but insecure for production; change to specific origins (e.g., `["https://studio.dental-caries.local"]`) |
| **HTTPS enforcement** | Required for production; HTTP-only in development | Essential for credential security in transit; prevents session theft via network interception |
| **Identity provider options** | - **Keycloak**: open-source, self-hosted, supports OAuth2/OIDC, LDAP integration<br>- **Auth0**: hosted service, easy setup, supports enterprise IdPs<br>- **Azure AD / Google Workspace**: if institution already has license | All compatible with FastAPI; Keycloak recommended for no-recurring-cost + full control; Auth0 for fastest setup |

6.2 Session Architecture Compatible with Current FastAPI + React/Vite

```
Current Architecture:
-------------------
Frontend (React/Vite) → FastAPI Backend → annotation_workspace/
                                           → annotation_api.py endpoints
                                           → FastAPI app (api.py)
                                           → Model inference (train.py, evaluate.py)

Enhanced Architecture:
--------------------
Frontend (React/Vite) → Auth Provider → Token Exchange → FastAPI Backend
                                   │                              │
                                   └── Session token included in Authorization: Bearer <token> header
                                                                        │
                                                                        ▼
   FastAPI middleware: verify_token() → extract reviewer_id, role → inject into request state
                                                                        │
                                                                        ▼
   All annotation endpoints: reviewer_id from middleware, NOT from client request body
                                                                        │
                                                                        ▼
   Audit events: reviewer_id authenticated; role included; event_integrity hash
                                                                        │
                                                                        ▼
   RBAC: role checks per endpoint; permission enforcement

6.3 Technology Comparison (Without Installation)

| Approach | Pros | Cons | Deployment Complexity |
|---|---|---|---|
| **OAuth2 + Keycloak (self-hosted)** | Full control; no recurring cost; standard protocol; supports SSO; RBAC built-in; token revocation | Requires server setup; Keycloak installation/maintenance; user account provisioning workflow | HIGH — requires dedicated server, database, identity provider setup |
| **OAuth2 + Auth0 (hosted)** | Fastest setup; no server maintenance; enterprise features; supports SSO; good documentation | Recurring cost; less control over identity provider configuration; free tier limitations | LOW-MEDIUM — just configure Auth0 application, add FastAPI dependency |
| **Simple API keys per reviewer** | Minimal setup; no identity provider; each reviewer has unique key | No built-in session management; no expiry/revocation easily; no standard RBAC; hard to audit which key submitted which review | LOW — just generate keys, embed in API requests (but insecure for clinical use) |
| **No authentication (current)** | Zero setup; immediate operation | All gates fail; reviewer_id="unknown"; not clinically viable; cannot proceed to training | N/A — explicitly blocked by Phase 5 design sign-off |

6.4 Local Development vs Production Configuration

| Feature | Local Development | Production |
|---|---|---|
| **Auth middleware** | Optional stub; `reviewer_id="unknown"` with disclaimer; for development only | Mandatory; every request requires valid session token |
| **CORS** | `allow_origins=["*"]` for development convenience | Restrict to trusted frontend origins (e.g., `["https://studio.localhost"]`) |
| **HTTPS** | HTTP acceptable for local dev only | HTTPS required; TLS certificate from Let's Encrypt or institutional CA |
| **Session secrets** | Generated randomly for dev; stored in .env (committed for dev, not prod) | Environment variables only; never committed to source control; managed via deployment secrets |
| **Identity provider** | Mock/stub for development; `get_reviewer_id_from_context()` returns "unknown" | Real OAuth2/OIDC flow with institutional identity provider |
| **HTTPS-only cookies** | Not enforced in dev | `secure` flag on all cookies; `HttpOnly`; `SameSite=Strict` |
| **Audit log** | JSONL files in workspace (functional for dev) | Same structure + integrity verification (event_integrity hashes); possibly separate backup storage |
| **QC thresholds** | Default values (MAX_LESION_AREA_PCT=5.0, SOFT_WARNING_PCT=3.0) | Configurable via env vars; possibly UI-controlled for expert panel |
| **Database** | Not required for prototype; in-memory suffices | Required for reviewer account store, token revocation list, production deployment |

6.5 Feasibility Assessment Summary

| Capability | Feasibility | Effort | Dependencies |
|---|---|---|---|
| OAuth2 middleware integration | ✅ FEASIBLE | 1-2 weeks | Identity provider setup; FastAPI OAuth2 dependency |
| Session management (expiry, revocation) | ✅ FEASIBLE | 1 week | OAuth2 token lifecycle; token storage in HTTP-only cookies |
| Role-based access control | ✅ FEASIBLE | 1 week | RBAC logic per endpoint; role assignment admin UI |
| Audit history with reviewer attribution | ✅ FEASIBLE | 3-5 days | event_integrity hashes; enhanced _append_audit_event(); reviewer_role field |
| Frontend login/logout UI | ✅ FEASIBLE | 1 week | React components; auth state management; token storage |
| Production deployment readiness | ⚠️ CONDITIONAL | — | Identity provider selection; SSL/TLS certification; infrastructure setup |
| **Overall**: All major authentication components are FEASIBLE with 
  moderate effort (approximately 3-5 weeks total). The critical path 
  is identity provider selection and configuration. No technological 
  barriers prevent implementation; the main blocker is user approval 
  and institutional coordination for identity provider deployment. |

================================================================================
7. IMPLEMENTATION PLAN
================================================================================

The implementation plan consists of 6 independently testable stages (A1 through A6).
Each stage has defined acceptance criteria and required approvals before proceeding.

---

### A1. Authentication Foundation

| **Objective** | Deploy OAuth2 authentication middleware into FastAPI application; replace `get_reviewer_id_from_context() "unknown"` with authenticated reviewer identity from session |
|---|---|
| **Inputs** | - FastAPI app (api.py) with annotation_router included<br>- Existing annotation_api.py review endpoints<br>- Phase 5D blocker register (BLOCKER-02: reviewer_id="unknown")<br>- Test client (test_backend.py) |
| **Deliverables** | - Authentication middleware module (e.g., `app/auth.py`)<br>- OAuth2 password flow or authorization code flow configured<br>- `get_current_user()` dependency injected into annotation endpoints<br>- Middleware extracts reviewer_id, reviewer_role, permissions from validated token<br>- Updated `submit_review()`, `get_review_status()`, `get_review_history()` to use authenticated reviewer_id<br>- Disclaimer text updated in API responses (still present but reviewer_id no longer "unknown")<br>- Health endpoint reflects auth status |
| **Acceptance Criteria** | - OAuth2 middleware successfully validates tokens<br>- Every annotation endpoint POST/GET returns `reviewer_id` ≠ "unknown" when valid session present<br>- Invalid/missing token returns HTTP 401<br>- Reviewer ID and role available in endpoint logic via `request.state.reviewer_id` and `request.state.reviewer_role`<br>- Existing test suite still passes (backward compat for dev mode)<br>- Disclaimer still present in responses but with actual reviewer_id value |
| **Risks** | - OAuth2 configuration complexity; token flow selection<br>- Backward compatibility with existing development workflow<br>- Test client may need updated fixtures |
| **Human/Expert Dependencies** | - Identity provider selection and configuration<br>- Institutional IT approval for OAuth2 deployment |
| **Implementation Required** | YES — OAuth2 middleware, dependency injection, token validation |
| **Explicit Approval Needed Before Starting** | - User approval for authentication infrastructure deployment<br>- Decision on OAuth2 flow type (password vs. authorization code)<br>- Identity provider selection (Keycloak self-hosted vs. Auth0 hosted)<br>- Institutional IT approval if required |

**Testable Step A1.1**: Unit test that `get_current_user()` returns correct reviewer_id and role from valid token; unit test that invalid token raises HTTP 401; integration test that POST /annotation/{uid}/review with valid session records review with authenticated reviewer_id.

---

### A2. Reviewer Account and Role Management

| **Objective** | Implement reviewer account creation, role assignment, and deactivation workflow |
|---|---|
| **Inputs** | - A1 completed (authentication foundation)<br>- User management module (can be lightweight for prototype)<br>- Admin user (already exists or created separately) |
| **Deliverables** | - Admin API endpoints for reviewer account management<br>  * POST /admin/reviewers/ — Create new reviewer account<br>  * PUT /admin/reviewers/{reviewer_id} — Update role/permissions<br>  * DELETE /admin/reviewers/{reviewer_id} — Deactivate account<br>- Reviewer account store (database or JSON file)<br>  * reviewer_id, full_name, credentials, role, permissions, date_created, last_login, token_revoked<br>- Role assignment logic<br>  * positive_review, negative_review, uncertain_flag, adjudicator permissions<br>  * per-reviewer per-role assignment |
| **Acceptance Criteria** | - Admin can create new reviewer account with verified credentials<br>- Reviewer assigned unique reviewer_id (format: "dentist_N")<br>- Role assigned; permissions enforced per endpoint<br>- Admin can deactivate reviewer; associated tokens invalidated<br>- Account store persists across restarts (or: re-onboarding required each session)<br>- New reviewer can authenticate and submit reviews |
| **Risks** | - Account store design may need scalability consideration<br>- Admin abuse (unauthorized account creation/deletion)<br>- Reviewer ID namespace collision prevention |
| **Human/Expert Dependencies** | - Qualified administrator for account provisioning<br>- Credential verification process (DDS/DMD verification) |
| **Implementation Required** | YES — account management API, reviewer store, role assignment logic |
| **Explicit Approval Needed Before Starting** | - User approval for reviewer account management system<br>- Decision on storage type (database vs. JSON file)<br>- Administrator identification and approval<br>- Credential verification process design |

**Testable Step A2.1**: Unit test that creating a reviewer account assigns unique reviewer_id; unit test that assigning role "primary_reviewer" grants positive_review permission; unit test that deactivating reviewer invalidates active sessions; integration test that new reviewer can authenticate and call annotation endpoints.

---

### A3. Protected Annotation and Review APIs

| **Objective** | Secure all annotation and review endpoints so reviewer_id is derived from authentication middleware, never from client-supplied request data |
|---|---|
| **Inputs** | - A1 completed (authentication foundation)<br>- A2 completed (reviewer account management)<br>- All existing annotation_api.py endpoints |
| **Deliverables** | - Modified endpoint signatures: all annotation endpoints require valid session dependency<br>  * e.g., `def submit_review(uid: str, req: ReviewRequest, current_user: dict = Depends(get_current_user))`<br>- reviewer_id extracted from `current_user`; never from req body or URL params<br>- Role-based access checks per endpoint<br>  * e.g., primary_reviewer can submit confirmed_lesion; secondary_reviewer can only evaluate QA samples;<br>  * adjudicator can override any decision<br>- Client-supplied reviewer_id explicitly rejected (Pydantic validation or FastAPI dependency rejection)<br>- All response disclaimers updated: reviewer_id shows actual authenticated value;<br>  disclaimer text modified to reflect production status |
| **Acceptance Criteria** | - POST /annotation/{uid}/review with valid session → review recorded with authenticated reviewer_id ≠ "unknown"<br>- POST /annotation/{uid}/review without session → HTTP 401<br>- POST /annotation/{uid}/review with client-supplied reviewer_id in body → HTTP 400 (rejected)<br>- GET /annotation/{uid}/review → returns current reviewer_id from session<br>- GET /annotation/{uid}/review/history → events include authenticated reviewer_id<br>- Role-based access: primary_reviewer can submit all decision types; secondary_reviewer restricted to QA-flagged samples only;<br>  adjudicator can override any decision<br>- All response disclaimers reflect actual reviewer identity (not "unknown") |
| **Risks** | - Breaking changes to existing endpoint signatures; careful backward compat needed<br>- Frontend React components may need auth state updates<br>- Test client fixtures need updating for authenticated sessions |
| **Human/Expert Dependencies** | - Frontend team to update React/Vite components for auth state<br>- API consumer documentation updates |
| **Implementation Required** | YES — endpoint modifications; dependency injection; role checks; client input validation |
| **Explicit Approval Needed Before Starting** | - User approval for protected API endpoints<br>- Frontend team alignment on auth state management<br>- API consumer communication plan |

**Testable Step A3.1**: Integration test that POST /annotation/{uid}/review with valid OAuth2 token and valid review decision → 200 response with reviewer_id ≠ "unknown"; integration test that same request without token → 401; integration test that POST with reviewer_id in request body → 400 rejection; integration test that secondary_reviewer role cannot submit confirmed_lesion for non-QA samples (403).

---

### A4. Secure Audit-Event Persistence

| **Objective** | Enhance audit event persistence with reviewer attribution, event integrity hashes, and concurrency safety |
|---|---|
| **Inputs** | - A1 completed (authentication foundation)<br>- Existing _append_audit_event() and _read_audit_history() functions<br>- Phase 5D blocker register (BLOCKER-01 through BLOCKER-10, especially BLOCKER-02) |
| **Deliverables** | - Enhanced _append_audit_event() that includes: reviewer_id (from auth), reviewer_role, event_integrity (SHA-256 hash of payload excluding integrity field), session_id (optional)<br>- Enhanced _read_audit_history() that validates event_integrity on each event; reports any tampering<br>- Enhanced _get_latest_decision() that includes reviewer_role in return<br>- Updated record_review() to populate all new fields from authenticated session<br>- Append-only preservation maintained (events never overwritten)<br>- Tamper detection script (optional standalone) |
| **Acceptance Criteria** | - Audit event written with reviewer_id ≠ "unknown" (from auth session)<br>- Audit event includes reviewer_role field<br>- Audit event includes event_integrity = SHA-256 hash (reproducible)<br>- Reading back events and recomputing integrity hash matches stored value<br>- Tampering (modifying an event line) detected by integrity check<br>- Revision number still incremented correctly for corrections<br>- All previous events retained (append-only); new correction event appended, not existing event modified<br>- Compatible with existing _read_audit_history() and _get_latest_decision() return signatures (backward compat) |
| **Risks** | - SHA-256 hash computation overhead negligible but must be verified<br>- Hash must be computed over correct field set (excluding the integrity field itself)<br>- Must ensure backward compatibility with existing event reading |
| **Human/Expert Dependencies** | - Cryptographic hash function knowledge (SHA-256 standard)<br>- Audit script development |
| **Implementation Required** | YES — enhance _append_audit_event(), _read_audit_history(), record_review() |
| **Explicit Approval Needed Before Starting** | - User approval for enhanced audit event persistence<br>- Acceptance of SHA-256 hash computation in audit events<br>- Decision on whether tamper detection script is required (likely yes for clinical use) |

**Testable Step A4.1**: Unit test that append event includes reviewer_id ≠ "unknown"; unit test that integrity hash recomputation matches stored value; unit test that modifying an event line and re-reading detects tamper; integration test that review submission writes event with all new fields.

---

### A5. Concurrency and State-Transition Protection

| **Objective** | Implement concurrency-safe audit writes and enforced state-transition validation under authenticated reviewer identity |
|---|---|
| **Inputs** | - A4 completed (secure audit-event persistence)<br>- Existing validate_state_transition() function<br>- Phase 5 design gate criteria (Gate 1: reviewer authentication) |
| **Deliverables** | - Enhanced _append_audit_event() with file-level locking or accept "last-write-wins" with authenticated reviewer attribution<br>- Revised record_review() that validates state transition using authenticated reviewer's previous_decision from audit history<br>- Concurrenct write protection: either file lock (fcntl.flock on POSIX) or documented "last-write-wins" with reviewer_id attribution<br>- State transition enforcement still applies; invalid transitions return HTTP 400<br>- Revision number tracking for corrections still functional |
| **Acceptance Criteria** | - Concurrent review submissions from same reviewer_id: events appended without corruption (file locking OR last-write-wins with reviewer_id attribution)<br>- Concurrent submissions from different reviewer_ids: events distinguishable via reviewer_id; last-write-wins preserves most recent; audit history readable chronologically<br>- State transition validation still enforced; invalid transitions return HTTP 400 regardless of reviewer identity<br>- Revision number correctly incremented for corrections<br>- No data loss under concurrent load (tested with concurrent API requests) |
| **Risks** | - File locking platform-specific (fcntl on POSIX, msvcrit on Windows)<br>- "last-write-wins" may lose earlier reviewer intent if not documented<br>- Concurrent load testing required to validate chosen approach |
| **Human/Expert Dependencies** | - Platform compatibility testing (POSIX vs. Windows)<br>- QA test for concurrent API request load |
| **Implementation Required** | YES — concurrency strategy decision and implementation; enhanced _append_audit_event() |
| **Explicit Approval Needed Before Starting** | - User approval for concurrency strategy (file locking vs. last-write-wins)<br>- Decision on platform support (POSIX-only or cross-platform)<br>- Concurrent load test plan |

**Testable Step A5.1**: Integration test that two simultaneous POST /annotation/{uid}/review requests with same reviewer_id → both events recorded without corruption; integration test that two simultaneous requests with different reviewer_ids → both events recorded, distinguishable by reviewer_id; integration test that invalid state transition → HTTP 400 regardless of reviewer identity.

---

### A6. Frontend Login and Permission-Aware UI

| **Objective** | Implement React/Vite frontend login/logout UI and permission-aware review workflow |
|---|---|
| **Inputs** | - A1-A5 completed (full authentication stack)<br>- React/Vite frontend application<br>- FastAPI auth endpoints (A2: account management)<br>- Reviewer session state management |
| **Deliverables** | - Login component: credentials → OAuth2 token exchange → store token in HTTP-only, Secure, SameSite cookie (or browser storage with proper security)<br>- Logout component: clear token; invalidate server-side session<br>- Reviewer profile display: "Logged in as dentist_N (Role: Primary Reviewer)"<br>- Permission-aware UI:<br>  * Primary reviewer sees: all review decisions, annotation tools, uncertainty mask generation<br>  * Secondary reviewer sees: QA flagged samples only; blind evaluation mode; Dice computation UI<br>  * Adjudicator sees: all samples; override controls; dispute resolution UI<br>  * Read-only auditor sees: audit history export; read-only views<br>- Session management UI: "Logout" button; session expiry warning;<br>- Protected routes: unauthenticated access to /annotation/* redirects to login<br>- Token refresh UI (if using refresh token grant)<br>- Disclaimer component: still displayed but with actual reviewer_id and role |
| **Acceptance Criteria** | - Login form submits credentials → OAuth2 token received → reviewer_id and role displayed<br>- Logout clears token; subsequent API calls return HTTP 401<br>- Reviewer dashboard shows correct role-appropriate UI elements<br>- Primary reviewer can access all annotation endpoints; secondary reviewer restricted to QA samples;<br>  adjudicator sees override controls<br>- Unauthenticated access to /annotation/* redirects to login page<br>- Session persists across page refreshes (token stored securely)<br>- Token expiry warning displayed before expiration<br>- Disclaimer component shows "Logged in as dentist_N (Primary Reviewer)" instead of "unknown" |
| **Risks** | - Frontend-auth backend coordination; token exchange protocol<br>- Browser storage security (HTTP-only cookies recommended)<br>- Token expiry UX design; forced re-login disrupts workflow |
| **Human/Expert Dependencies** | - Frontend development team for React/Vite components<br>- UI/UX design for permission-aware workflow<br>- Design of reviewer role-specific dashboards |
| **Implementation Required** | YES — React/Vite login/logout components; permission-aware UI; session management; disclaimer updates |
| **Explicit Approval Needed Before Starting** | - User approval for frontend authentication UI<br>- Frontend team availability and alignment<br>- Design mockups for role-specific dashboards<br>- Coordination between frontend and backend teams on auth token format |

**Testable Step A6.1**: Unit test that login with valid credentials → token stored; unit test that logout → token cleared; unit test that unauthenticated API call → redirect to login; integration test that logged-in primary reviewer sees all annotation tools; integration test that logged-in secondary reviewer sees only QA-flagged samples.

---

### A1-A6 Implementation Sequence Summary

| Stage | Key Deliverable | Approximate Effort | Required Approval |
|---|---|---|---|
| **A1: Authentication Foundation** | OAuth2 middleware; `get_current_user()` dependency | 1-2 weeks | User approval + identity provider selection |
| **A2: Reviewer Account Management** | Admin API; reviewer account store; role assignment | 1 week | User approval + admin identification |
| **A3: Protected Annotation APIs** | All endpoints require valid session; reviewer_id from middleware | 1 week | Frontend team alignment + user approval |
| **A4: Secure Audit Persistence** | event_integrity hashes; reviewer attribution; tamper detection | 3-5 days | User approval + cryptographic hash acceptance |
| **A5: Concurrency Protection** | File locking or last-write-wins with attribution; state transition enforcement | 3-5 days | User approval + platform strategy |
| **A6: Frontend Login/UI** | React login/logout; permission-aware dashboards; disclaimer updates | 1 week | Frontend team availability + user approval |

**Total Estimated Effort**: 3-4 weeks for full implementation

**Progression Gate**: All A1-A6 must be complete and accepted before Stage B (Expert Annotation Workflow Preparation, Stage B of Phase 5D roadmap) can begin. Each stage requires its explicit approval before starting.

**Critical Path**: A1 → A2 → A3 → A4 → A5 → A6. Cannot skip stages; A3 depends on A1; A4 depends on A1; A5 depends on A4; A6 depends on A1-A5.

================================================================================
8. FINAL RESTRICTIONS (STAGE A ONLY)
================================================================================
- Read-only inspection only — no source-code modifications
- Create only this design document (P2_STAGEA_REVIEWER_AUTHENTICATION_FEASIBILITY.md)
- No authentication implementation — design and feasibility only
- No reviewer onboarding
- No deployment
- Wait for explicit user approval before beginning any implementation stage (A1-A6)
- Stage A findings and design become input to Stage B (Expert Annotation Workflow Preparation)
- Each subsequent stage (A2-A6) requires its own explicit approval before starting
- This stage does NOT authorize training, expert engagement, or any implementation

================================================================================
END OF P2 STAGE A — REVIEWER AUTHENTICATION FEASIBILITY ASSESSMENT
================================================================================")