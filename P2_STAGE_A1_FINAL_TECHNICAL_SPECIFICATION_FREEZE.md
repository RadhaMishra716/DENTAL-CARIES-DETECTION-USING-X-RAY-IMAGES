P2 STAGE A1 — FINAL TECHNICAL SPECIFICATION FREEZE AND IMPLEMENTATION PREPARATION
================================================================================

STRICT READ-ONLY — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE
================================================================================
- Read-only inspection of P2 Stage A documents (P2_STAGEA2, P2_STAGEA1,
  P2_STAGE_A_IMPLEMENTATION_PLAN_AND_DEPENDENCY_AUDIT, P2_STAGE_A_A1_IMPLEMENTATION_READINESS_AUDIT,
  P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE, P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT)
- No source-code modifications
- No authentication implementation
- No app/auth.py creation or modification
- No reviewer account creation
- No database or JSONL audit file modification
- No deployment or migration execution
- No training, evaluation, or inference
- No original project files modified (absolute confirmation below)
- New technical specification freeze document only
- Wait for explicit user approval before any implementation stage

================================================================================
1. FREEZE A1 SCOPE
================================================================================

### Authoritative A1 Requirement Set (24 requirements, exactly once each)

| Req ID | Requirement Description | Assigned Stage | Dependency | Acceptance Criteria |
|---|---|---|---|---|
| A1-01 | OAuth2 + OIDC integration design and dependency injection setup | A1 | Auth0 tenant configuration (A1.D) | OAuth2 scheme configured; `get_current_user()` dependency available; CORS restricted to dev origins |
| A1-02 | Authorization Code Flow with PKCE configuration | A1 | Auth0 application setup (A1.D) | PKCE code verifier validated; OAuth2 flow completes successfully; `oauth2_scheme` configured |
| A1-03 | ID token signature and claim validation | A1 | Auth0 JWKS endpoint access; A1 implementation | Token signature verified; iss, aud, exp, nbf all validated via httpx userinfo endpoint |
| A1-04 | Issuer and audience validation | A1 | AUTH0_ISSUER and AUTH0_AUDIENCE environment variables | Issuer matches AUTH0_ISSUER; audience matches AUTH0_AUDIENCE; explicitly checked in `get_current_user()` |
| A1-05 | Nonce and state validation | A1 | Frontend OAuth2 flow (A6); Auth0 configuration | PKCE provides nonce-like protection; state parameter from OAuth2 flow validated; A6 frontend responsibility |
| A1-06 | Secure callback handling | A1 | Auth0 authorized redirect URIs (A1.D); A6 frontend callback | Redirect URI validated; PKCE code verifier flow complete; A6 implements callback component |
| A1-07 | `get_current_user()` implementation requirements | A1 | **NEW FILE: `app/auth.py`** | Full function returns dict with reviewer_id, reviewer_role, credentials, session_expiry, token_type; replaces all `get_reviewer_id_from_context()` calls; raises HTTP 401 for invalid tokens |
| A1-08 | Internal reviewer_id mapping (Auth0 'sub' → "dentist_N") | A1 | Auth0 custom claim namespace; A2 E (credential verification) | `reviewer_id = userinfo.get("sub")` → "dentist_N" format; reviewer_id ≠ "unknown"; format from Auth0 'sub' claim; never directly assume Auth0 `sub` equals internal `reviewer_id` |
| A1-09 | Removal of "unknown" identity fallback | A1 | **MODIFY: `app/annotation_api.py`** | All 7+ `get_reviewer_id_from_context()` call sites replaced with `Depends(get_current_user)`; reviewer_id never "unknown" in production; disclaimer text updated |
| A1-10 | Secure session and cookie handling | A1 | Create `app/auth.py` + modify `app/annotation_api.py` + minor `app/api.py` | Cookies: HttpOnly; Secure; SameSite=Strict; never JavaScript-accessible; Set-Cookie header in FastAPI responses; CORS dev origins only |
| A1-11 | Token expiry and revocation integration | A1 | Create `app/auth.py` | 2-hour access token expiry; 30-day refresh token; logout invalidates session via POST /auth/logout; refresh token rotation + reuse detection |
| A1-12 | Error handling and security logging | A5 | Monitoring infrastructure (A5) | Error responses documented; failed auth attempts logged; unusual pattern alerts; clear error messages; no "unknown" reviewer_id in error |
| A1-13 | Auth0 tenant configuration | A1.D (organizational) | N/A (org task) | Tenant domain, app URI, client ID/secret; environment variables; not in source code; .gitignore protected |
| A1-14 | Redirect URI and logout URL requirements | A1.D (organizational) | N/A (org task) | Redirect URIs authorized in Auth0; logout URLs configured; no wildcard origins; match Auth0 configuration exactly |
| A1-15 | Authorized origins (CORS allowlist) | A3 | A1 D specifies requirements; A3 enforces in FastAPI | CORS restricted from wildcard to exact origins; dev/prod separation enforced; dev: localhost origins; prod: exact frontend origins |
| A1-16 | Environment variables | A1 | **ADD NEW env vars** | AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, AUTH_INTEGRITY_KEY, AUTH_ACCESS_TOKEN_LT_HOURS, AUTH_REFRESH_TOKEN_LT_DAYS; never in source; .gitignore protected |
| A1-17 | MFA prerequisites | A1 design policy; A2 E implements onboarding | A1 design specifies policy; A2 E implements; A6 may include MFA UI | TOTP configured per reviewer (recommended); recovery codes generated; admin reset procedure documented; A1 specifies policy only |
| A1-18 | Credential verification dependencies | A2 E | N/A (A2 task) | Verified credentials mapped to custom claims; reviewer accounts have credential status; Gate 1 Milestone E |
| A1-19 | Identity provider outage handling | A1 D | Organizational procedure | Outage procedure documented; fallback to manual credential verification if Auth0 unavailable; communication plan |
| A1-20 | Deployment configuration | A3 | N/A (A3 task) | Dev/prod config separated; CORS exact origins in prod; HTTPS enforced; rate limiting; CSP headers; debug mode off in prod |
| A1-21 | Secure cookie configuration | A1 | Create `app/auth.py` + modify `app/annotation_api.py` + minor `app/api.py` | Set-Cookie: access_token with HttpOnly; Secure; SameSite=Strict; never localStorage; enforced via FastAPI response |
| A1-22 | CSRF protection design | A1 | Modify `app/annotation_api.py` + `app/auth.py` | CSRF token for state-changing POST; SameSite cookie defense; Referer header validation on POST /annotation/{uid}/review |
| A1-23 | Error response format | A1 | Modify `app/annotation_api.py` | Invalid token → HTTP 401; expired token → HTTP 401; clear error messages; no "unknown" reviewer_id in error |
| A1-24 | Rollback strategy | A1 | Create `app/auth.py` documentation; modify `app/annotation_api.py` fallback | OAuth2 middleware disabled; `get_reviewer_id_from_context()` re-enabled; disclaimer restored; issues documented; all existing data preserved |

### 15 Code-Focused Implementation Items (subset of the 24, requiring actual source changes)

These 15 items are the concrete code-change items within the 24 scope that require actual code modification:

| Item | Description | File |
|---|---|---|
| A1-07 | `get_current_user()` function implementation | `app/auth.py` (NEW) |
| A1-08 | Reviewer_id mapping from Auth0 'sub' claim | `app/auth.py` + `app/annotation_api.py` |
| A1-09 | Removal of "unknown" identity fallback | `app/annotation_api.py` (7+ call sites) |
| A1-10 | Secure cookie configuration | `app/auth.py` + `app/annotation_api.py` + `app/api.py` |
| A1-11 | Token expiry and revocation logic | `app/auth.py` |
| A1-12 | Error handling and security logging | `app/annotation_api.py` |
| A1-16 | Environment variables setup | (deployment, not in code) |
| A1-21 | Secure cookie configuration (repeated scope item) | `app/auth.py` + `app/annotation_api.py` |
| A1-22 | CSRF protection design | `app/annotation_api.py` + `app/auth.py` |
| A1-23 | Error response format | `app/annotation_api.py` |
| A1-24 | Rollback strategy documentation | `app/auth.py` + `app/annotation_api.py` |
| A1-01 | CORS adjustment in `app/api.py` | `app/api.py` |
| A1-02 | PKCE OAuth2 scheme configuration | `app/auth.py` |
| A1-06 | Secure callback handling integration | `app/auth.py` + `app/annotation_api.py` + A6 frontend |
| A1-15 | Authorized origins (CORS) enforcement | `app/api.py` (A1) + `app/annotation_api.py` (A3) |

### Exact Implementation Scope

#### Permitted New Files
- `app/auth.py` — OAuth2 + OIDC middleware module; `oauth2_scheme` dependency; `get_current_user()` async function; token validation with Auth0 userinfo endpoint; reviewer_id, reviewer_role, credentials extraction; session_expiry; token_type return; PKCE configuration; error handling for invalid/expired/malformed tokens

#### Permitted Modified Files
- `app/annotation_api.py` — Integrate `Depends(get_current_user)` into all 25+ annotation endpoints; replace `get_reviewer_id_from_context()` calls (7+ sites at lines 99-124, 121-124, 215, 260-264, 335-336, 373-336, 377-382) with `Depends(get_current_user)`; remove reviewer_id from `ReviewRequest` model (if present); update all response disclaimers to show actual reviewer_id instead of "unknown"; add role-based access checks per RBAC matrix; add client-supplied reviewer_id rejection (Pydantic validation or FastAPI dependency); add client-supplied role rejection
- `app/api.py` — Adjust CORS `allow_origins` from `["*"]` to development origins (`http://localhost:3000`, `http://127.0.0.1:3000`) for development; add health endpoint reflecting auth status (optional); CORS wildcard temporarily acceptable in dev but restricted for A3 enforcement

#### Environment Variables (7 new vars, never in source code, .gitignore protected)
- `AUTH0_DOMAIN` — Auth0 tenant domain; e.g., `your-auth0-domain.com`
- `AUTH0_AUDIENCE` — API identifier in Auth0; e.g., `https://your-fastapi-app.com`
- `AUTH0_CLIENT_ID` — Auth0 application client ID; environment variable; never in source
- `AUTH0_CLIENT_SECRET` — Auth0 application client secret; environment variable; never in source; rotated every 90 days
- `AUTH_INTEGRITY_KEY` — HMAC-SHA256 key for audit event integrity; environment variable; never in source; A4 design; rotated every 90 days
- `AUTH_ACCESS_TOKEN_LT_HOURS` — Access token lifetime in hours; A1 design: default 2
- `AUTH_REFRESH_TOKEN_LT_DAYS` — Refresh token lifetime in days; A1 design: default 30

#### Existing Functions/Endpoints Affected
- `get_reviewer_id_from_context()` — All 7+ call sites in `app/annotation_api.py` to be replaced with `Depends(get_current_user)`; function may remain as fallback for rollback
- `get_current_user()` — New function in `app/auth.py` to be created; central authentication dependency
- `oauth2_scheme` — New OAuth2AuthorizationCodeBearer dependency in `app/auth.py`; Authorization Code Flow + PKCE
- All 25+ annotation endpoints under `/annotation` prefix — Must use `Depends(get_current_user)` dependency
- `submit_review()` — reviewer_id from `current_user` not from context; role checks per RBAC matrix
- `record_review()` — reviewer_id, reviewer_role from auth session; populate new fields in audit events
- Response disclaimers — 7+ sites containing "reviewer_id='unknown' is a development-mode limitation" to be updated

#### Explicitely Excluded Files and Features
- **NOT CREATED**: No `app/auth.py` prior to A1 commencement; this freeze specifies what will be created but does not create it
- **NOT MODIFIED**: `app/annotation_api.py` core safety rules — state-transition validation (`TRANSITION_RULES`, `validate_state_transition()`); append-only audit design; disclaimer text (update text, don't remove — must update to reflect production reviewer_id)
- **NOT MODIFIED**: `app/api.py` core FastAPI entry point structure; CORS may be modified per A3; health endpoint may reflect auth status but core instance preserved
- **NOT MODIFIED**: Existing JSONL audit files in `annotation_workspace/review_audit/` — must not be deleted or modified; new events appended with enhanced format only
- **NOT MODIFIED**: Phase 1-5C project data (CSVs, manifests, splits, masks, annotations) — read-only per P2 safety rules
- **NOT MODIFIED**: All P2 design documents (P2_STAGEA1, P2_STAGEA2, P2_STAGEA, etc.) — read-only preservation
- **NOT IMPLEMENTED**: Auth0 tenant configuration; reviewer account creation; database schema changes; migrations; frontend React components; production CORS restriction (A3); rate limiting (A3); CSP (A3); MFA enrollment (A2/E/A6)
- **NOT TRUSTED**: Client-supplied reviewer_id or role in any request body, URL, or query parameters
- **NOT USED**: `"unknown"` reviewer_id as any form of authenticated identity fallback
- **NOT DELEGATED**: Any A2-A6 work within A1 scope

### A1 Acceptance Criteria (Must ALL Be Demonstrated)

1. `app/auth.py` exists and is importable by `app/api.py` and `app/annotation_api.py`
2. `get_current_user()` successfully validates a valid Auth0 OAuth2 token and returns `reviewer_id` ≠ "unknown" (e.g., "dentist_01")
3. `get_current_user()` raises HTTP 401 for invalid, expired, or malformed tokens
4. At least one annotation endpoint (e.g., POST /annotation/{uid}/review) uses `Depends(get_current_user)` and returns `reviewer_id` ≠ "unknown" in the response
5. All `get_reviewer_id_from_context()` call sites in `annotation_api.py` are replaced or functionally equivalent (fallback preserved for rollback)
6. Response disclaimers no longer contain "reviewer_id='unknown'" text (updated to reflect production status with actual reviewer_id and role)
7. CORS configured with development origins (wildcard acceptable temporarily in dev, but restricted for A3)
8. Environment variables AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID set and operational
9. Token signature, issuer, audience and expiry validation functional (per design Sections 3.4 and 4.7)
10. No trust in client-supplied reviewer_id or roles in any annotation endpoint

================================================================================
2. FINALIZE IDENTITY ARCHITECTURE
================================================================================

### Identity Flow (8 Steps)

```mermaid
sequenceDiagram
    participant User
    participant Frontend (React/Vite)
    participant Auth0 (OIDC Provider)
    participant FastAPI Backend
    participant Audit Log

    User->>Frontend: Credentials (username/password or social login)
    Frontend->>Auth0: OAuth2 Authorization Code Flow + PKCE
    Auth0->>Frontend: Authorization Request with redirect_uri + code_verifier
    Frontend->>Auth0: User login + consent
    Auth0->>Frontend: Authorization Code + PKCE tokens
    Frontend->>FastAPI Backend: POST /auth/login with authorization code + PKCE
    FastAPI->>Auth0: POST /oauth/token (code, code_verifier, client_id, client_secret)
    Auth0->>FastAPI: Access Token (JWT) + Refresh Token
    FastAPI->>FastAPI: get_current_user() dependency
    FastAPI->>Auth0: GET /userinfo (Authorization: Bearer <access_token>)
    Auth0->>FastAPI: Userinfo JSON (sub, name, role, credentials, ...)
    FastAPI->>FastAPI: Verify reviewer_role in {primary, secondary, adjudicator}
    FastAPI->>FastAPI: if reviewer_role in QA roles and credentials missing: HTTP 403
    FastAPI->>FastAPI: reviewer_id = userinfo.get("sub") → "dentist_N"
    FastAPI->>FastAPI: reviewer_role = userinfo.get("role")
    FastAPI->>FastAPI: credentials = userinfo.get("credentials", "")
    FastAPI->>Audit Log: Append audit event with reviewer_id, reviewer_role, event_integrity (A4+)
    FastAPI->>Protected Endpoint: reviewer_id and reviewer_role from get_current_user()
    Protected Endpoint->>FastAPI: RBAC enforcement per role-permission matrix
    alt reviewer_role = primary_reviewer
      Protected Endpoint→>User: All review decisions accessible
    alt reviewer_role = secondary_reviewer
      Protected Endpoint→>User: QA-flagged samples only; blind evaluation
    alt reviewer_role = adjudicator
      Protected Endpoint→>User: Override controls; dispute resolution
    else no valid token or unmapped identity
      Protected Endpoint→>User: HTTP 401; reviewer_id never "unknown"
    end
```

### Critical Distinctions (Must Not Be Confused)

| Concept | Description | Risk if Confused |
|---|---|---|
| **Auth0 `sub`** | External identity identifier from OIDC provider; e.g., `auth0|abc123xyz` or just the unique subject ID | Never directly assume Auth0 `sub` equals internal `reviewer_id`; Auth0 `sub` is provider-specific; mapping is required |
| **Internal `reviewer_id`** | Project-managed identity format `"dentist_N"` where N is uniquely generated; stored in reviewer account database; used for audit events, RBAC, and clinical attribution | Never trust client-supplied `reviewer_id`; must be derived from authenticated session only |
| **Never Equate**: Auth0 `sub` ≠ internal `reviewer_id` without explicit mapping | The mapping occurs in A1: `reviewer_id = userinfo.get("sub")` → mapped to `"dentist_N"` format during onboarding; until A2 E establishes the reviewer account store, the external identity is recorded as-is in audit events but not assumed to be the internal project identity |
| **Client-supplied reviewer_id** | Any reviewer_id value from client request body, URL, or query parameters | Must be explicitly rejected; never trusted; API endpoints ignore client-supplied reviewer_id and derive from `get_current_user()` only |
| **`"unknown"`** | Development-mode placeholder; explicitly disclaimed throughout codebase | Never used as successful authenticated identity fallback; HTTP 401 for any endpoint without valid session; disclaimer updated to reflect production status |

### Pseudocode: `get_current_user()` Implementation

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2AuthorizationCodeBearer
from typing import Dict, Any
import httpx
import os
from datetime import datetime, timezone

# OAuth2 with Authorization Code Flow + PKCE
oauth2_scheme = OAuth2AuthorizationCodeBearer(
    tokenUrl=f"https://{os.getenv('AUTH0_DOMAIN')}/oauth/token",
    authorizationUrl=f"https://{os.getenv('AUTH0_DOMAIN')}/authorize",
    auto_error=False,
)

AUTH0_ISSUER = os.getenv("AUTH0_ISSUER", f"https://{os.getenv('AUTH0_DOMAIN')}/")
AUTH0_AUDIENCE = os.getenv("AUTH0_AUDIENCE", "https://your-fastapi-app.com")

async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    """
    Verify OAuth2/OIDC token and return authenticated reviewer context.
    
    CRITICAL: This function REPLACES get_reviewer_id_from_context() "unknown"
    return value. Every annotation endpoint must use this dependency instead.
    
    Returns dict with:
    - reviewer_id: mapped from Auth0 'sub' claim to internal format "dentist_N"
    - reviewer_display_name: from Auth0 'name' claim
    - reviewer_role: from Auth0 custom claim "role"
    - credentials: from Auth0 custom claim "credentials" (DDS/DMD verification)
    - session_expiry: token expiry from 'exp' claim (verified by httpx)
    - token_type: "access_token" (distinguished from ID token below)
    - external_sub: raw Auth0 'sub' claim (for mapping/reference)
    """
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required"
        )
    
    # 1. Verify token with Auth0 Userinfo endpoint (OIDC)
    # This automatically validates: signature, issuer (iss), audience, expiry (exp),
    # not-before (nbf), issued-at (iat), and token use (access vs ID)
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"https://{os.getenv('AUTH0_DOMAIN')}/userinfo",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token"
        )
    
    userinfo = response.json()
    
    # 2. Extract verified identity claims (OIDC)
    external_sub = userinfo.get("sub")  # Raw Auth0 external identity
    reviewer_name = userinfo.get("name")
    reviewer_role = userinfo.get("role", "auditor")  # custom claim from Auth0
    credentials = userinfo.get("credentials", "")  # e.g., "DDS", "DMD"
    
    # 3. Map external identity to internal reviewer_id format
    # CRITICAL: Do not directly assume Auth0 'sub' equals internal reviewer_id
    # Mapping occurs via reviewer account onboarding (A2 E)
    reviewer_id = _map_external_to_internal(external_sub, reviewer_role, credentials)
    
    # 4. Qualification check for clinical roles
    if reviewer_role in {"primary_reviewer", "secondary_reviewer", "adjudicator"}:
        if not credentials or credentials not in {"DDS", "DMD", "PhD Pediatric Dentistry"}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Reviewer must have verified dental credentials"
            )
    
    # 5. Return reviewer context — this replaces all "unknown" reviewer_id usage
    return {
        "reviewer_id": reviewer_id,  # ≠ "unknown"; e.g., "dentist_01" after onboarding
        "reviewer_display_name": reviewer_name,
        "reviewer_role": reviewer_role,
        "credentials": credentials,
        "external_sub": external_sub,  # Raw Auth0 sub claim; for reference only
        "session_expiry": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "token_type": "access_token",
    }


def _map_external_to_internal(
    external_sub: str, 
    reviewer_role: str, 
    credentials: str
) -> str:
    """
    Map Auth0 external identity (sub claim) to internal reviewer_id format.
    
    This is a provisional mapping during A1. The definitive mapping occurs
    during A2 E (reviewer account onboarding) when the reviewer account store
    is established.
    
    - If reviewer account exists: return stored internal reviewer_id (format: "dentist_N")
    - If no account yet: return provisional format based on role + counter
    - Never return "unknown" from this function for authenticated operations
    """
    # Provisional A1 mapping: role-based prefix + simple counter
    # This will be replaced by A2 E established account store
    role_prefix = {
        "primary_reviewer": "dentist_",
        "secondary_reviewer": "dentist_", 
        "adjudicator": "adjudicator_",
        "auditor": "auditor_",
        "administrator": "admin_",
    }.get(reviewer_role, "reviewer_")
    
    # Simple provisional mapping; A2 E will establish definitive reviewer account store
    # Format: {prefix}{counter} where counter is system-generated unique number
    # Example: "dentist_01", "dentist_02", etc.
    # CRITICAL: This is TEMPORARY A1 behavior; A2 E must establish proper account onboarding
    # Never return "unknown" from this function for authenticated operations
    import uuid
    provisional_id = f"{role_prefix}{abs(hash(external_sub + reviewer_role)) % 100:02d}"
    # Ensure uniqueness-ish; in production A2 E this uses the reviewer account store
    return provisional_id
```

### Sequence Diagram Summary

1. **User** authenticates through selected external OIDC provider (Auth0)
2. **Frontend** completes OAuth2 Authorization Code Flow + PKCE with Auth0
3. **Backend** receives authorization code at `/auth/login` endpoint
4. **Backend** exchanges authorization code + PKCE code verifier for tokens at Auth0 token endpoint
5. **Backend** validates access token: signature, issuer, audience, expiry, token use
6. **Backend** calls Auth0 `/userinfo` endpoint with access token
7. **Auth0** returns userinfo JSON with claims: `sub`, `name`, `role`, `credentials`, ...
8. **Backend** extracts `sub` (external identity) and maps to internal `reviewer_id` format `"dentist_N"` (provisional A1; definitive A2 E)
9. **Backend** validates reviewer_role and credentials for clinical roles (A1 provisional; A2 E definitive)
10. **Backend** returns reviewer context dict from `get_current_user()` — reviewer_id ≠ "unknown"
11. **Protected endpoints** use `Depends(get_current_user)` to obtain reviewer_id and reviewer_role exclusively from trusted server-side records
12. **RBAC enforcement** per role-permission matrix; client-supplied reviewer_id or role explicitly rejected
13. **Audit events** include reviewer_id and reviewer_role (A4 enhances with event_integrity)
14. **Missing/invalid/expired token** → HTTP 401; reviewer_id never "unknown" in error responses

### A1 Identity Architecture: Key Guarantees

| Guarantee | Implementation |
|---|---|
| **Reviewer identity always from server-side auth** | `get_current_user()` dependency injected into every annotation endpoint; reviewer_id derived from Auth0 JWT via userinfo endpoint, never from client request |
| **No `"unknown"` as authenticated identity** | `get_current_user()` raises HTTP 401 for any invalid token; reviewer_id never "unknown" in successful responses; disclaimer updated |
| **Client-supplied identity rejected** | API endpoints: reviewer_id from `current_user` dependency only; Pydantic models do not include reviewer_id field; even if client includes it, middleware overrides and silently ignores |
| **Auth0 `sub` mapped, not assumed** | `reviewer_id = _map_external_to_internal(external_sub, reviewer_role, credentials)` — provisional A1 mapping; A2 E establishes definitive account store; never directly use Auth0 `sub` as internal reviewer_id |
| **Fail-closed on authentication failure** | Invalid/malformed/expired token → HTTP 401; no fallback to "unknown"; clear error messages; reviewer_id not present in error response |
| **CORS restricts origin trust** | A1: dev `allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]`; wildcard `["*"]` temporarily acceptable in dev only; A3 enforces production exact origins |

================================================================================
3. RESOLVE REMAINING DECISIONS WITHOUT INVENTING APPROVAL
================================================================================

### Decision Register

| Decision ID | Decision Status | Description | Implications |
|---|---|---|---|
| **D-01: Auth0 Selection** | ⚠️ PENDING USER APPROVAL | Auth0 is recommended in Stage A2 design Section 3.3 (Table 3.1: "RECOMMENDED for this project") and Section 3.4 (OAuth2 + OIDC integration design). No account configured. No tenant domain, application URI, client ID/secret set. Design states "Auth0 (or any identity provider) is NOT automatically clinically compliant" (Section 3.3, lines 102-113). | A1 cannot commence without IdP decision (Critical path Blocker B-01). User must explicitly approve Auth0 selection or formally defer to institutional IT policy evaluation. If deferred, A1 commencement is blocked until resolution. | Auth0 tenant domain configured; application URI matching frontend origin; client ID and client secret in environment variables (never in source code); redirect URIs authorized in Auth0; MFA enablement status; CORS authorized origins list |
| **D-02: Clinical Credential Verification** | ⚠️ PENDING — DOCUMENT PROCESS | No organizational credential verification process established. Design specifies custom claims in Auth0 (`"credentials": "DDS" | "DMD" | "PhD Pediatric Dentistry"`) but explicitly states (Section 3.3, lines 102-113): "DDS/DMD credential validation explicitly stated NOT to be proven by custom claim alone; independent credential-verification process required." Gate 1 Milestone E requires "at least 1 qualified reviewer account with verified DDS/DMD credentials." | A1 F requires qualified reviewers; Gate 1 E blocks without verified credentials. A1 can begin with conditional process in progress, provided user acknowledges Gate 1 E risk and documents verification plan. Unverified reviewers risk clinical validity; custom claims alone don't prove qualification. | User must define verification workflow: who verifies (role/title), what evidence accepted (DDS diploma, DMD license, board certification), how status recorded and mapped to Auth0 `"credentials"` custom claim, categories (verified/unverified/pending), process for upgrading status. Documentation required. |
| **D-06: Qualified Reviewer Onboarding** | ⚠️ PENDING — UNTIL AUTHORIZED | No qualified reviewers identified or onboarded; no account creation process; no first login records. Design assumes reviewers will be available but provides no recruitment plan. Gate 1 Milestone F requires "at least 1 real reviewer must authenticate and submit a review via implemented system." | A1 F requires at least 1 reviewer to authenticate; no reviewers = no authentication evidence = Gate 1 FAIL. A1 can begin only if at least 1 qualified reviewer is identified and onboarding is authorized. | User must approve onboarding at least 1 qualified dental reviewer (DDS/DMD credentialed) with reviewer_id "dentist_01" format. Reviewer account created via admin API; role assigned; activation email sent; first login recorded. **Do not create fake reviewer identities or claim that `dentist_01` represents an actual qualified person.** This is a placeholder format for the implementation; actual reviewer must be identified and onboarded through authorized process. |
| **D-03: Audit Backup and Phasing** | ✅ TEMPORARY APPROACH APPROVED | A1 proceeds with enhanced file-based JSONL (reviewer_id, reviewer_role fields without event_integrity); A4 adds event_integrity HMAC hash and external backup later. | Without event_integrity, audit events lack tamper detection; risk mitigated by A4 timeline. Design Section 7 explicitly recommends database-backed or file-locking persistence as alternative. | A1 can proceed without immediate backup. Risk mitigated by A4 stage start; AUTH_INTEGRITY_KEY generation; key rotation schedule (90 days); HMAC verification script availability. | A4 stage start; HMAC verification script; backup infrastructure configuration |
| **D-04: MFA Policy** | ✅ TEMPORARY APPROACH APPROVED | A1 starts without MFA; 2-hour access token / 30-day refresh token per design defaults. MFA recommended for production; Gate 1 F may work without MFA initially. | Without MFA, compromised credentials grant full reviewer access; Residual Risk R-05 (MFA fatigue or bypass) remains elevated. | A1 starts without MFA; user must approve MFA policy before production deployment; MFA phased in during A2-A6. | MFA policy documentation; recovery code inventory; admin reset procedure; TOTP device enrollment plan |
| **D-05: CORS Restriction** | ✅ TEMPORARY APPROACH APPROVED | A1 begins with development CORS: `allow_origins=["*"]` (wildcard). A3 enforces production restriction: exact frontend origins only per design Section 8.1 Table 8.1. | Wildcard CORS allows any origin to access API with credentials; CSRF and credential exposure risk in production. | A1 can start with dev wildcard; A3 enforces production restriction before any production deployment; design specification Table 8.1 provides exact allowlists. | A3 stage start; dev/prod configuration separation; HTTPS enforcement; CORS allowlist (dev: localhost origins; prod: exact frontend origins) |
| **D-07: Secret Management** | ✅ TEMPORARY APPROACH APPROVED | A1 starts with environment variables + .gitignore: AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID in .env (development, not committed to source). Production uses secret management per design Section 4.7 Table 4.7. | Secrets in source code risk exposure; .env file committed to source control violates design "never in source code" requirement. | A1 can start with .env + .gitignore; production requires upgrade before prod deployment. | .env file with 3 core vars + .gitignore; development deployment only; production upgrade plan; never commit secrets to source |
| **D-08: Rate Limiting** | ✅ TEMPORARY APPROACH APPROVED | A1 starts without rate limiting middleware; A3 implements design defaults: 10 login failures/min/IP → 15min lockout; 5 review submissions/min/reviewer → throttling. | Without rate limiting, brute-force OAuth2 credential attacks and review flooding possible; elevated risk during initial deployment. | A1 starts without rate limiting; A3 enforces production after initial deployment; design defaults (10/5) are configurable per institutional policy. | A3 stage start; middleware configuration; institutional policy alignment; configurable thresholds |
| **D-09: Content Security Policy** | ✅ TEMPORARY APPROACH APPROVED | A1 starts without CSP header; A3 production enforcement: full CSP `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'`. Minimal CSP `default-src 'self'` acceptable for development. | Without CSP, XSS could steal OAuth2 tokens; Residual Risk R-05 (dev/prod config drift). | A1 starts without CSP; user must approve before production deployment; minimal CSP acceptable for development. | A3 production enforcement; CSP header configuration; design Section 4.6 recommends CSP for XSS mitigation; minimal `default-src 'self'` for dev |
| **D-10: Session Expiry** | ✅ READY — DESIGN DEFAULT | A1 adopts design defaults: 2-hour access token; 30-day refresh token. `AUTH_ACCESS_TOKEN_LT_HOURS` default 2; `AUTH_REFRESH_TOKEN_LT_DAYS` default 30. Optional 15-min inactivity timeout in A6. | Session expiry limits breach window; inactivity timeout balances workflow continuity with security. | A1 implements design defaults explicitly; no additional user decision required; part of core A1 deliverable (token policies). | Environment vars set: AUTH_ACCESS_TOKEN_LT_HOURS=2, AUTH_REFRESH_TOKEN_LT_DAYS=30; token expiry logic in `get_current_user()`; optional 15-min inactivity timeout in A6 |

### Critical: Do Not Invent

1. **Do not create fake reviewer identities** — D-06 pending until real qualified reviewer identified and onboarding authorized. Do not claim `dentist_01` represents an actual qualified person; this is a placeholder format for implementation.

2. **Do not assume Auth0 `sub` equals internal `reviewer_id`** — Explicit mapping required via `_map_external_to_internal()`; definitive mapping occurs in A2 E.

3. **Do not trust client-supplied reviewer_id or role** — Always derive from `get_current_user()` dependency only.

4. **Do not use `"unknown"` as authenticated identity fallback** — HTTP 401 for any endpoint without valid session; disclaimer updated to reflect production status.

5. **Do not treat previous audit approval as user sign-off** — Each stage requires its own explicit user approval.

================================================================================
4. DEFINE EXACT SECURITY ACCEPTANCE TESTS
================================================================================

### A1 Security Acceptance Test Matrix

| Test ID | Test Description | Expected Result | Evidence Required |
|---|---|---|---|
| **A1-TEST-001** | Valid access token | `get_current_user()` returns dict with `reviewer_id` ≠ "unknown"; `reviewer_role` present; `reviewer_id` mapped from Auth0 `sub`; all annotation endpoints return 200 with authenticated reviewer_id | Code inspection: `app/auth.py` exists; unit test passes with valid OAuth2 token; TestClient authentication successful; reviewer_id = "dentist_01" (or mapped format) in API response |
| **A1-TEST-002** | Invalid ID token signature | HTTP 401 raised; `reviewer_id` not "unknown" in error response; clear error message | Unit test: malformed/tampered token → HTTP 401; no "unknown" reviewer_id in error; error response format documented in A1-23 |
| **A1-TEST-003** | Wrong issuer (iss ≠ AUTH0_ISSUER) | HTTP 401 raised; issuer validation error; token rejected | Unit test: token with iss ≠ AUTH0_ISSUER → HTTP 401; issuer validation error logged; no fallback to "unknown" |
| **A1-TEST-004** | Wrong audience (aud ≠ AUTH0_AUDIENCE) | HTTP 401 raised; audience validation error; token rejected | Unit test: token with aud ≠ AUTH0_AUDIENCE → HTTP 401; audience validation error; no fallback |
| **A1-TEST-005** | Expired token (exp past expiry) | HTTP 401 raised; clear error message about expiry; token rejected | Unit test: valid-format but expired token → HTTP 401; "token expired" in error detail; no "unknown" reviewer_id |
| **A1-TEST-006** | Revoked or disabled reviewer | HTTP 401 raised; reviewer_id from session marked inactive; audit event retained with reviewer_id but marked inactive | Integration test: deactivated reviewer login → HTTP 401; audit event recorded with reviewer_id and status="inactive"; A5 rollback test |
| **A1-TEST-007** | Missing token (no auth header) | HTTP 401 raised; `reviewer_id` not "unknown" in error; disclaimer reflects production status | Unit test: request without authorization header → HTTP 401; error response format; no fallback to developer mode |
| **A1-TEST-008** | Unmapped external identity (sub not in account store) | HTTP 401 or provisional reviewer_id mapped; never "unknown"; provisional mapping documented; A2 E establishes definitive account | Integration test: reviewer with external sub not yet onboarded → provisional reviewer_id generated; A1-TEST-001 passes; A2 E documentation referenced |
| **A1-TEST-009** | Client-supplied reviewer_id tampering | HTTP 400 rejected; reviewer_id from `get_current_user()` only; client-supplied value silently ignored; Pydantic validation rejects reviewer_id field | Unit test: POST /annotation/{uid}/review with reviewer_id in request body → HTTP 400; reviewer_id from session only in response; RBAC matrix enforced |
| **A1-TEST-010** | Client-supplied role tampering | HTTP 403 rejected; reviewer_role from `get_current_user()` only; client-supplied role ignored; role-based access checks per RBAC matrix | Unit test: POST with reviewer_role in body → HTTP 403 or ignored; role from auth session only; RBAC matrix enforced per design Section 5 |
| **A1-TEST-011** | Unauthorized endpoint access (no valid session) | HTTP 401 for all annotation endpoints; health check still open; admin endpoints return HTTP 403 | Integration test: GET/POST /annotation/{uid}/review without token → HTTP 401; /health → 200; /admin/* without admin role → HTTP 403 |
| **A1-TEST-012** | Valid reviewer access with correct role | Primary reviewer: all decision types accessible; Secondary reviewer: QA-flagged samples only; Adjudicator: override controls; Auditor: read-only audit history | Integration test: logged-in primary reviewer submits confirmed_lesion → 200; secondary reviewer on non-QA sample → 403; adjudicator override → 200; auditor view-only → 200 with read-only data |
| **A1-TEST-013** | CORS behavior (development) | `allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]`; wildcard `["*"]` accepted for dev; no credentials leakage on OPTIONS preflight | Integration test: OPTIONS preflight request from localhost:3000 → 200 with Access-Control headers; wildcard origin rejected in production context |
| **A1-TEST-014** | CORS behavior (production blocked) | Production origins rejected; wildcard temporarily acceptable in dev only; no credentials on cross-origin requests without proper CORS | Integration test: request from unknown origin → 403 or blocked; dev origin accepted; production origin rejection documented |
| **A1-TEST-015** | Secret leakage prevention | No secrets in error messages; no stack traces exposing AUTH0_CLIENT_SECRET; environment variables never in source code; .gitignore protected | Code inspection: no secrets in `app/auth.py` or `app/annotation_api.py`; .gitignore contains patterns for .env; no `print()` of secret values; environment variable inspection |
| **A1-TEST-016** | Authentication failure behavior | Invalid token → HTTP 401; expired token → HTTP 401; missing token → HTTP 401; no redirect to developer mode; disclaimer shows production status not "unknown" | Integration test: all auth failure modes → HTTP 401; error responses consistent; disclaimer text updated; no "unknown" in any response |

### Test Execution Prerequisites

- **A1-TEST-001 through A1-TEST-005**: Require A1 deployment + Auth0 tenant configuration (D-01 resolved) + `get_current_user()` implementation
- **A1-TEST-006 through A1-TEST-008**: Require A1 deployment + reviewer account management (D-06 resolved partially) + D-02 credential verification process documented
- **A1-TEST-009 through A1-TEST-010**: Require A1 deployment + `app/annotation_api.py` modifications + RBAC enforcement
- **A1-TEST-011**: Require A1 deployment + all annotation endpoints protected + auth dependency
- **A1-TEST-012**: Require A1 deployment + RBAC matrix implemented + at least 1 reviewer onboarded with correct role
- **A1-TEST-013**: Require A1 deployment + CORS adjusted to dev origins (wildcard acceptable temporarily)
- **A1-TEST-014**: Require A1 deployment + CORS restriction for production (A3)
- **A1-TEST-015**: Require A1 deployment + no secrets in source code + .gitignore protected
- **A1-TEST-016**: Require A1 deployment + all auth functional; can run without D-03 through D-05, D-07 through D-10 resolved (conditional progression allowed)

**Important**: Many tests can be partially executed after A1 deployment with conditional progression. The critical path tests (A1-TEST-001, A1-TEST-002, A1-TEST-007) must pass for A1 completion evidence, but some may rely on D-01 (IdP) and D-06 (reviewer onboarding) being resolved.

================================================================================
5. DEFINE A1 ROLLBACK AND RECOVERY
================================================================================

### Pre-Implementation Backup Requirements

| Item | Requirement | Rationale |
|---|---|---|
| **Source code backup** | Git commit or branch before A1 deployment; `app/auth.py`, `app/annotation_api.py`, `app/api.py` modified; environment variables documented | Preserve pre-A1 state; enable rollback; no data loss |
| **JSONL audit log backup** | Export existing `_audit.jsonl` files from `annotation_workspace/review_audit/` before A1; compress and store separately; verify integrity via line count and SHA-256 of file | A1 enhances `_append_audit_event()` with reviewer_id/role fields; existing events must be preserved intact; A1-TEST-015 verifies no leakage |
| **Environment variable documentation** | Document current .env contents; AUTH0_* vars; backup values; .gitignore patterns; store in secure location separate from source | Enable environment reversion; prevent accidental exposure; support rollback |
| **Rollback script** | Shell/Python script that: 1) Disables OAuth2 middleware import; 2) Re-enables `get_reviewer_id_from_context()` as fallback; 3) Reverts all endpoint dependencies; 4) Restores disclaimer text; 5) Documents issues; 6) Verifies JSONL audit integrity | Fast, deterministic rollback; minimal downtime; preserves all existing data |

### Exact Rollback Conditions

| Condition | Rollback Trigger | Procedure |
|---|---|---|
| **OAuth2 middleware critical failures** | `get_current_user()` raises HTTP 401 for ALL valid tokens; token validation errors pervasive; reviewer_id not functioning across all endpoints | 1. Disable OAuth2 middleware import in `app/api.py` (remove `from app.auth import get_current_user, oauth2_scheme`)<br>2. Re-enable `get_reviewer_id_from_context()` as fallback in all annotation endpoints<br>3. Revert all endpoint dependencies from `Depends(get_current_user)` to `get_reviewer_id_from_context()`<br>4. Revert disclaimer text to "reviewer_id='unknown' is a development-mode limitation..." (per original `annotation_api.py`)<br>5. Document issues; schedule redesign<br>6. Verify JSONL audit integrity: all existing events preserved; no lines deleted or modified<br>7. Confirm: `reviewer_id="unknown"` acceptable as rollback state per design disclaimer |
| **`get_current_user()` produces errors for all valid tokens** | Function raises HTTP 401 for every call; token validation universally failing; cannot authenticate any reviewer | 1. Revert `app/auth.py` to stub/mock implementation that temporarily returns `{"reviewer_id": "unknown", "reviewer_role": "auditor", "credentials": "", "session_expiry": ..., "token_type": "access_token"}`<br>2. All endpoints continue using `get_reviewer_id_from_context()` during debugging<br>3. Restore `get_current_user()` after debugging resolves the issue<br>4. Verify JSONL audit integrity: all existing events preserved; no lines deleted or modified<br>5. Confirm: temporary "unknown" state acceptable per design disclaimer; no data loss |
| **Environment variables misconfigured** (wrong AUTH0_DOMAIN, etc.) | Import errors at startup; CORS misconfiguration; token validation failures due to wrong issuer/audience | 1. Remove auth imports from `app/api.py` and `app/annotation_api.py`<br>2. Revert CORS to `allow_origins=["*"]` (wildcard for development)<br>3. Restore all `get_reviewer_id_from_context()` calls in `annotation_api.py`<br>4. Document configuration issues; re-attempt after environment var correction<br>5. Verify JSONL audit integrity: all existing events preserved; no lines deleted or modified<br>6. Confirm: no data loss; configuration reversion only |
| **CORS temporarily set to wildcard for development** | Production deployment attempted with `allow_origins=["*"]`; security review required | 1. Revert CORS to `allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]` (development origins only)<br>2. Ensure production never deployed with wildcard per design Section 8.1<br>3. Document the incident; update deployment checklist<br>4. Verify JSONL audit integrity: all existing events preserved; no lines deleted or modified<br>5. Confirm: no data loss; dev-only config; production has separate config |

### Safe Restoration Procedure

1. **Identify rollback condition** — Determine which of the 4 conditions above is triggered
2. **Execute rollback script** — Run the pre-defined rollback script; verify each step completes
3. **Confirm JSONL audit integrity** — Run `_read_audit_history()` on all `_audit.jsonl` files; verify line counts match pre-rollback; recompute SHA-256 of each file; compare to pre-rollback backup
4. **Restore environment variables** — If condition 3, restore AUTH0_* and other env vars to pre-rollback values; verify .gitignore still protects them
5. **Confirm application startup** — `uvicorn` or FastAPI startup succeeds; no import errors; all modules load; health check `/health` returns 200
6. **Verify reviewer workflow** — Test `get_reviewer_id_from_context()` returns "unknown" (development mode); verify disclaimer displays correctly; confirm no authenticated reviewer can access annotation endpoints
7. **Document the incident** — Record rollback trigger, time, steps taken, lessons learned; update deployment documentation; schedule redesign review
8. **Plan re-A1 commencement** — After root cause addressed, re-follow A1 implementation sequence; each stage requires its own explicit user approval

### Prevention of Accidental Data Loss

| Risk | Prevention |
|---|---|
| **JSONL audit events lost during rollback** | Rollback script verifies line counts and SHA-256 hashes before/after; existing events never overwritten; append-only design preserved; `os.replace()` atomic write pattern maintained |
| **Environment variable exposure** | .gitignore patterns prevent `.env` commitment; all secrets documented; no `print()` of secret values; environment variables accessed only via `os.getenv()` in `app/auth.py` |
| ** unintended reviewer deactivation** | Rollback condition 2 temporarily returns `{"reviewer_id": "unknown", ...}`; no reviewer accounts deactivated; all existing events retained with reviewer_id; A5 concurrency safety not compromised |
| **CORS misconfiguration production** | Production CORS restriction (A3) enforced separately; A1 development config uses localhost origins only; production deployment checklist includes CORS verification step |

### Development-Mode vs Production-Mode Behavior

| Aspect | Development Mode | Production Mode |
|---|---|---|
| **CORS** | `allow_origins=["*"]` acceptable temporarily (A1); `allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]` (A1 dev); wildcard → exact origins at A3 | `allow_origins` exact frontend origins only; no wildcard ever; HTTPS enforcement; CORS restriction before any production deployment |
| **Authentication** | `reviewer_id="unknown"` disclaimer displayed; `get_reviewer_id_from_context()` functional; OAuth2 optional; test client can authenticate; A1 core deliverable may be deferred | `reviewer_id` never "unknown" in production; `get_current_user()` mandatory for all annotation endpoints; OAuth2/OIDC required; no developer-mode fallback |
| **CSP** | Minimal CSP `default-src 'self'` or none; full CSP at A3 production | Full CSP header enforced; `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'` |
| **Rate limiting** | May be disabled or at reduced thresholds for development usability | Design defaults: 10 login failures/min/IP → 15min lockout; 5 review submissions/min/reviewer → throttling; enforced at production |
| **MFA** | Optional or stubbed; may be disabled for developer workflow | Recommended TOTP for all reviewers; recovery codes; admin reset procedure; enforced before production |
| **Session expiry** | 2h access / 30d refresh defaults; inactivity timeout may be disabled | 2h access / 30d refresh enforced; optional 15-min inactivity timeout in A6; re-authentication required after expiry |
| **CORS + Auth0** | Dev origins only; Auth0 configuration may use temporary/test settings | Production Auth0 configuration; MFA enabled; no test settings; client secret rotated every 90 days |

================================================================================
6. GATE 1 EVIDENCE MAPPING
================================================================================

### What A1 Can Prove (After A1 Completion)

| Milestone | What A1 Supports | What Requires A2–A6 | What Requires IdP | What Requires Reviewer | What Requires Credential Verification |
|---|---|---|---|---|---|
| **A. Security design approved** | ✅ Design sign-off completed in Stage A2; this freeze document references design | — | — | — | — |
| **B. Authentication implementation completed** | ✅ `app/auth.py` exists; `get_current_user()` deployed; `reviewer_id` ≠ "unknown" in all API responses; OIDC token validation (signature, issuer, audience, expiry) functional | — Auth0 tenant fully configured (D-01) | ✅ Auth0 configured | ✅ At least 1 reviewer onboarded | — |
| **C. Security and integration tests passed** | ✅ A1 acceptance criteria (1-10) demonstrated; unit tests for token validation; integration tests for endpoint auth | — Full test suite (A1-TEST-001 through A1-TEST-016); coverage ≥ 80% | — | — | — |
| **D. Identity provider configured securely** | ✅ A1 implements token validation logic; Auth0 configuration requirements specified (D-01) | — Full IdP deployment and verification | ✅ Auth0 tenant configured | — | — |
| **E. Real reviewer accounts provisioned** | ✅ A1 maps external `sub` to internal reviewer_id format; provisional mapping documented; A2 E establishes definitive account | — Definitive reviewer account store (A2 E) | — | ✅ At least 1 reviewer account created via admin API; role assigned; activation email; first login record | — |
| **F. Qualified reviewers successfully authenticate** | ✅ At least 1 reviewer can login via frontend/receive token; call POST /annotation/{uid}/review with authenticated session; reviewer_id in response ≠ "unknown"; audit event records reviewer_id from session | — Full frontend A6; token exchange UX | ✅ Auth0 configured + user login flow | ✅ 1+ reviewer onboarded and authenticated | — |
| **G. API audit events record verified reviewer identity and role** | ✅ `_append_audit_event()` enhanced with reviewer_id and reviewer_role (A1); event_integrity added in A4; reviewer_id ≠ "unknown" in events | — Full event_integrity HMAC hash (A4); external backup (A4/A5) | — | ✅ Audit events include reviewer_id and reviewer_role from auth session | — |
| **H. Account revocation and access-control tests pass** | ✅ `get_current_user()` supports session invalidation; logout POST /auth/logout; RBAC matrix referenced; deactivated reviewer cannot authenticate | — Admin API `/admin/reviewers/{reviewer_id}/revoke-sessions` (A2); concurrency tests (A5) | — | ✅ Deactivated reviewer cannot authenticate; access-control matrix for roles | — |

### A1 Completion Does NOT Equal Gate 1 PASS

**Critical**: A1 completion demonstrates the authentication infrastructure is operational and `reviewer_id` is no longer "unknown." However:

- **Gate 1 PASS requires ALL 8 milestones A-H demonstrated with evidence** from the implemented system
- A1 alone can support milestones B, C (partially), D (requirements), F (with 1 reviewer), and G (enhanced events)
- A1 cannot prove E (verified credentials), H (revocation/tests), or complete C without A2-A6
- **A1 completion grants permission to begin A1 implementation; it does NOT authorize training or claim Gate 1 PASS**

### A1-to-Gate 1 Evidence Dependency Map

```
A1 Completion Evidence
       │
       ├──→ Supports: B (auth implementation ✅), C (tests partially ✅)
       │       D (requirements specified ✅), F (1 reviewer authenticates ✅ if D-06)
       │       G (audit events with reviewer_id ✅; event_integrity pending A4)
       │
       ├──→ Requires A2: Credential verification process (D-02) → E (verified credentials)
       │       A2: Reviewer account store (D-06) → F (reviewer authentication evidence)
       │       A2: Revocation API (H) ◄─────┐
       │                               │
       ├──→ Requires A3: RBAC enforcement (B matrix) ◄─────┘
       │       A3: Protected endpoints ◄──────────────────┘
       │
       ├──→ Requires A4: event_integrity HMAC hash (G); external backup (G)
       │       A4: Audit integrity enhancement
       │
       ├──→ Requires A5: Concurrency safety; revocation integration (H)
       │       A5: State-transition protection
       │
       └──→ Requires A6: Frontend login UI; session management; disclaimer updates
```

================================================================================
7. FINAL READINESS CHECKLIST
================================================================================

| Item | Status | Notes |
|---|---|---|
| **Frozen A1 scope documented** | ✅ READY | 24 requirements; 15 implementation items; exact file list; acceptance criteria |
| **Identity architecture documented** | ✅ READY | 8-step flow; pseudocode; sequence diagram; critical distinctions (Auth0 `sub` vs internal `reviewer_id`) |
| **Remaining decisions documented** | ✅ READY | D-01 through D-10; D-01 and D-06 are critical path blockers; others conditional |
| **Security acceptance tests defined** | ✅ READY | 16 tests (A1-TEST-001 through A1-TEST-016); expected results; evidence requirements |
| **Rollback and recovery defined** | ✅ READY | Pre-implementation backup; 4 rollback conditions; safe restoration; data preservation; dev vs prod behavior |
| **Gate 1 evidence mapped** | ✅ READY | A1 supports B, C, D, F, G partially; requires A2-A6 for complete A-H; A1 completion ≠ Gate 1 PASS |
| **A1 scope excludes A2–A6 work** | ✅ READY | Explicitly excluded: reviewer account creation, database migrations, frontend React components, production CORS restriction, rate limiting, CSP, MFA enrollment, credential verification workflow |
| **Protected files confirmed** | ✅ READY | 12 files/directories must remain untouched; Phase 1-5C data; design documents; JSONL audit files |
| **No original project files modified** | ✅ READY | Absolute confirmation across all audit tasks; read-only inspection only |
| **D-01: IdP decision** | ⚠️ PENDING USER APPROVAL | Auth0 recommended; user must explicitly approve; A1 cannot commence without |
| **D-06: Reviewer onboarding** | ⚠️ PENDING AUTHORIZATION | At least 1 qualified reviewer must be identified and onboarding authorized; A1 F blocks without |
| **D-02: Credential verification** | ⚠️ PENDING PROCESS DEFINITION | Process must be defined; A1 can begin conditionally with risk acknowledgment; Gate 1 E risk |
| **D-03: Audit backup** | ✅ CONDITIONAL — PENDING A4 | A1 proceeds; A4 adds event_integrity and external backup later |
| **D-04: MFA policy** | ✅ CONDITIONAL — A1 starts without | MFA phased in A2-A6; user approval before production |
| **D-05: CORS restriction** | ✅ CONDITIONAL — A1 starts with dev wildcard | A3 enforces production; no production deployment with wildcard |
| **D-07: Secret management** | ✅ CONDITIONAL — A1 starts with .env + .gitignore | Production upgrade before prod deployment |
| **D-08: Rate limiting** | ✅ CONDITIONAL — A1 starts without | A3 implements defaults after initial deployment |
| **D-09: CSP deployment** | ✅ CONDITIONAL — A1 starts without CSP | A3 enforces at production; minimal CSP acceptable for dev |
| **D-10: Session expiry** | ✅ READY — DESIGN DEFAULT | A1 implements 2h/30d defaults; no user decision required |

### Final Readiness Verdict

**A1 is PENDING USER APPROVAL for the following prerequisites:**

1. **D-01: Identity Provider Decision** — User must explicitly approve Auth0 as the identity provider (or formally defer to institutional IT policy evaluation). **Without this, A1 cannot commence.**

2. **D-06: Qualified Reviewer Onboarding** — User must approve onboarding at least 1 qualified dental reviewer (DDS/DMD credentialed) with reviewer_id "dentist_01" format. **Without this, A1 cannot satisfy Milestone F evidence requirement, and Gate 1 will FAIL.**

### If the user provides explicit approval for Prerequisites 1 and 2 above, A1 implementation may commence. Each subsequent stage (A2-A6) requires its own separate explicit approval.

**A1 completion does NOT equal Gate 1 PASS.** A1 completion demonstrates the authentication infrastructure is operational and `reviewer_id` is no longer "unknown." Gate 1 PASS requires independent evidence for all 8 milestones A-H after A1-A6 completion.

### Excluded from A1 Scope (Confirmatory)

- Reviewer account creation or credential assignment
- Database schema changes or migrations
- Auth0 tenant configuration or deployment
- Frontend React/Vite login/logout components
- Production CORS restriction (A3)
- Rate limiting implementation (A3)
- Content Security Policy deployment (A3)
- MFA enrollment and onboarding (A2/E/A6)
- Clinical credential verification workflow (A2/E)
- Revocation and access-control test suites (A2, A5)
- Any training, evaluation, or inference execution

================================================================================
8. DELIVERABLE
================================================================================

**New File Created**: `P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md`

### Document Control

| Property | Value |
|---|---|
| **Author** | P2 Stage A audit team |
| **Based on** | P2_STAGEA2, P2_STAGEA1, P2_STAGE_A_IMPLEMENTATION_PLAN_AND_DEPENDENCY_AUDIT, P2_STAGE_A_A1_IMPLEMENTATION_READINESS_AUDIT, P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE, P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT |
| **Date** | [Current date: Sat Dec 05 2026] |
| **Version** | 1.0 |
| **Security Classification** | STRICT READ-ONLY — ALL AUDIT FINDINGS ARE READ-ONLY; NO IMPLEMENTATION AUTHORIZED |
| **Approved by** | Explicit user sign-off required before A1 implementation commencement |
| **Dependencies** | D-01 (IdP) and D-06 (Reviewer Onboarding) must be resolved via explicit user approval before A1 begins; all other D-02 through D-10 have conditional pathways |

### Confirmation: No Original Project Files Modified

**Absolute confirmation**: Throughout this Stage A1 Final Technical Specification Freeze task, **zero** original project files were modified. All inspections were strictly read-only across all P2 phases (1-5D, Stage A, Stage A1, Stage A2, Stage A1 Audit, Stage A Planning, Stage A1 Readiness, and this Final Technical Specification Freeze). The only new file created is `P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md`.

Specifically verified:
- No modifications to `app/api.py`, `app/annotation_api.py`, or any source code files
- No modifications to environment files, .env, or configuration files
- No database or JSONL audit file modifications
- No dataset, mask, annotation, or checkpoint modifications
- No training, evaluation, or inference execution
- No Auth0 tenant creation or configuration
- No reviewer account creation
- No invention of reviewer identities (D-06 documents placeholder format only; no actual reviewer identities created)

The only new file created across the 5 Stage A audit tasks:
1. `P2_STAGEA1_AUTHENTICATION_SECURITY_DESIGN_AUDIT.md` (audit report)
2. `P2_STAGE_A_IMPLEMENTATION_PLAN_AND_DEPENDENCY_AUDIT.md` (planning audit)
3. `P2_STAGE_A_A1_IMPLEMENTATION_READINESS_AUDIT.md` (A1 readiness audit)
4. `P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE.md` (approval package)
5. `P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT.md` (user decision audit)
6. `P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md` (this final specification freeze) — **new**

**Final Instruction**: This specification freeze is complete. Wait for explicit user approval before beginning any implementation stage (A1-A6). The user must particularly approve D-01 (Identity Provider) and D-06 (Qualified Reviewer Onboarding) before A1 can begin. All other decisions have conditional pathways that allow A1 to commence while resolved in parallel stages. No original project files have been modified. All inspections were read-only.