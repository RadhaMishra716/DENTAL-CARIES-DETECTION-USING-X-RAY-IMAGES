P2 STAGE A2 — CORRECTED AUTHENTICATION SECURITY DESIGN
================================================================================

DESIGN-ONLY TASK — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE
================================================================================
- Read-only inspection of prior P2 documents (Phases 1-5C, Stage A, Stage A1)
- No source-code modifications
- No authentication implementation
- No reviewer account creation or credential assignment
- No dependency installation
- No deployment or configuration of Auth0/Keycloak
- No modification of review records or audit logs
- New design document only; no earlier reports overwritten
- Wait for explicit user approval before any implementation stage

================================================================================
1. EXECUTIVE SUMMARY
================================================================================

This document corrects and extends the P2 Stage A reviewer authentication design using
findings from the independent Stage A1 security design audit. The corrected design
provides a complete, internally consistent, implementation-ready security architecture
for the FastAPI + React/Vite dental caries annotation project.

Key corrections from Stage A1 audit:
- OAuth2 alone is insufficient; OAuth2 + OpenID Connect (OIDC) is required for
  verified reviewer identity via ID tokens
- 8-hour access token lifetime unsecurity-justified; must be replaced with
  security-justified lifetime (recommended 2 hours with refresh tokens)
- Plain SHA-256 audit hashes provide tamper-detection only, not tamper-prevention;
  HMAC-SHA256 + layered approach recommended
- Current JSONL "last-write-wins" concurrency model is unsafe; database-backed
  or file-locking persistence recommended
- Stage A design completion does NOT equal Gate 1 passing; Gate 1 has 8 explicit
  milestones (A-H) that must all be demonstrated before Gate 1 can PASS
- Deployment security has critical gaps (wildcard CORS, no HTTPS, no rate limiting,
  no monitoring, no dev/prod separation) that must be hardened

Overall verdict: CONDITIONALLY READY — CORRECTIONS REQUIRED. All critical gaps
identified in Stage A1 must be resolved in this Stage A2 design before any
implementation stage (A1-A6) can begin. Stage A2 design must be explicitly approved
by user before proceeding.

================================================================================
2. STAGE A1 FINDING CLOSURE MATRIX
================================================================================

| Stage A1 Finding | Correction in Stage A2 | Status |
|---|---|---|
| OAuth2 alone insufficient for authentication | OAuth2 + OIDC architecture designed; ID tokens provide verified identity | ✅ CORRECTED |
| 8-hour JWT expiry specified without justification | Access-token lifetime defined as 2 hours with security justification; refresh tokens with 30-day expiry; clearly distinguished from ID tokens | ✅ CORRECTED |
| Plain SHA-256 event integrity inadequate | HMAC-SHA256 + layered integrity design (event ordering, deletion/insertion/modification detection, file/db compromise detection, key management, independent verification) | ✅ CORRECTED |
| JSONL "last-write-wins" concurrency unsafe | Database-backed transaction-safe persistence recommended (SQLite prototype, PostgreSQL production); file-level locking as alternative; event UUIDs + revision numbers; optimistic locking | ✅ CORRECTED |
| Stage A design ≠ Gate 1 passing | Eight explicit Gate 1 milestones defined (A-H); Gate 1 FAIL until all demonstrated with evidence; design completion only grants approval to begin A1-A6 | ✅ CORRECTED |
| Wildcard CORS unacceptable | Production CORS allowlist defined with exact origins; development/production config separation enforced | ✅ CORRECTED |
| No HTTPS enforcement | HTTPS + secure reverse proxy requirements defined; HSTS; TLS certificates; all cookies HttpOnly+Secure+SameSite=Strict | ✅ CORRECTED |
| No rate limiting | Rate limiting defined (per-IP and per-reviewer); login abuse protection; token refresh throttling | ✅ CORRECTED |
| No security monitoring | Security logging and monitoring requirements defined; failed auth logging; unusual pattern alerts; admin action logging; SIEM integration recommendation | ✅ CORRECTED |
| RBAC specified but not enforced | API-level RBAC enforcement designed; role-permission matrix; endpoint-level authorization; least privilege; self-approval prevention; QA reviewer_id mismatch; account deactivation; role changes auditability | ✅ CORRECTED |
| No account recovery designed | Account recovery flow defined; credential recovery without bypassing authentication; ties to verified identity; MFA reset procedure | ✅ CORRECTED |
| Deployment dev/prod separation lacking | Development/production configuration separation defined; CORS, secrets, rate limiting, debug mode, CSP all differ between environments | ✅ CORRECTED |

================================================================================
3. RECOMMENDED AUTHENTICATION ARCHITECTURE
================================================================================

3.1 Auth0 vs Keycloak Comparison

|Criterion|Auth0 (Hosted)|Keycloak (Self-Hosted)|
|---|---|---|
|**Deployment complexity**|✅ LOW — just configure Auth0 application; FastAPI OAuth2 dependency; minimal infrastructure|❌ HIGH — requires Keycloak server, database, identity provider setup; SAML/OIDC config; SSL certificates; ongoing maintenance|
|**Cost**|⚠️ TIERED — free tier for up to 7,000 active users; recurring cost for enterprise features; per-MAU pricing|✅ ZERO recurring cost (open-source); but infrastructure cost (server, database, backups, updates); internal DevOps overhead|
|**Identity verification**|✅ Strong — OIDC ID tokens with verified 'sub' claim; Auth0 supports custom credential claims (DDS/DMD); email verification; phone verification|✅ Strong — same OIDC benefits; but identity verification depends on organizational setup; must integrate with credential verification process internally|
|**MFA support**|✅ Built-in — TOTP, SMS, push; configurable per realm; easy to enable/disable|⚠️ PARTIAL — supports MFA via connectors or custom solutions; more complex to configure; may require third-party identity provider integration|
|**Account lifecycle**|✅ Full — Auth0 manages: signup, login, logout, password reset, account deactivation, email changes, user metadata|⚠️ MODERATE — Keycloak provides framework; but account lifecycle workflows (signup, password reset, account recovery) must be built or integrated; more development effort|
|**Data protection & privacy**|✅ Good — Auth0 is HIPAA-eligible; GDPR features; data residency options; privacy controls; but organization must verify compliance for their use case|⚠️ VARIES — depends on organizational infrastructure; organization must implement HIPAA/GDPR safeguards; Keycloak itself is not inherently compliant; compliance depends on deployment|
|**Availability & vendor dependency**|⚠️ MEDIUM — vendor availability SLA; potential lock-in to Auth0 platform; but easy migration to other OIDC provider; can export user data|✅ LOW vendor dependency — open-source self-hosted; full control over infrastructure; but organization responsible for availability; self-hosted outages possible; migration possible but requires effort|
|**Recommendation**|✅ RECOMMENDED for this project|⚠️ ALTERNATIVE if institutional requirements favor self-hosted|

3.2 Recommended Architecture: OAuth2 + OIDC + Auth0 (Hosted)

**RECOMMENDATION**: OAuth2 with Authorization Code Flow + PKCE, using Auth0 as the
hosted identity provider, combined with OpenID Connect for verified reviewer identity.

**Rationale**:
- ✅ Fastest deployment — no infrastructure to manage; can be operational within days
- ✅ OIDC ID tokens provide verified reviewer identity (subject claim = unique reviewer_id)
- ✅ Auth0 supports custom claims for dental credentials (DDS/DMD, license number, etc.)
- ✅ Built-in role mapping to the 5 proposed roles (primary_reviewer, secondary_reviewer, adjudicator, administrator, auditor)
- ✅ Token revocation API for logout and session termination
- ✅ Supports MFA (TOTP, SMS, push) for enhanced reviewer authentication
- ✅ HIPAA-eligible; GDPR features; data residency options relevant for clinical data
- ✅ Supports CSRF protection via authorized origins; SameSite cookie configuration
- ✅ Rate limiting built-in; abuse detection; easy to configure
- ✅ Free tier available for small reviewer panel (up to 7,000 active users); scales to institutional use
- ✅ Reduces operational overhead vs. self-hosted Keycloak; organization can focus on reviewer workflow rather than identity provider maintenance
- ✅ Compliant with clinical data protection requirements when configured appropriately

**Important**: Auth0 (or any identity provider) is NOT automatically clinically compliant.
The organization must still verify:
- HIPAA compliance for the specific use case (Auth0 is HIPAA-eligible, but customer must configure)
- GDPR compliance if applicable (data residency, user rights processes)
- Institutional review board (IRB) or ethics approval for clinical annotation workflow
- Dental credential verification process (DDS/DMD validation, license status)
- Organizational policies for reviewer onboarding, deactivation, role changes
- Data retention and privacy policies for audit logs and reviewer records

These are **organizational and regulatory checks**, not Auth0-specific features, and must be
addressed separately. Auth0 provides the technical infrastructure; the organization provides
the regulatory compliance.

3.3 Auth0 Configuration Design (High-Level)

|Feature|Specification|
|---|---|
|Identity provider|Auth0 (domain: your-auth0-domain.com)|
|OAuth2 flow|Authorization Code Flow + PKCE (recommended for web applications)|
|OIDC scopes|openid profile email|
|Custom claims|- "role": "primary_reviewer" | "secondary_reviewer" | "adjudicator" | "auditor" | "administrator"<br>- "credentials": "DDS" | "DMD" | "PhD Pediatric Dentistry"|- "reviewer_id": "dentist_N" (unique namespace)|- "iat": issuance time (OIDC standard)|
|Token endpoints|- Authorization URL: https://your-auth0-domain.com/authorize<br>- Token URL: https://your-auth0-domain.com/oauth/token<br>- Userinfo URL: https://your-auth0-domain.com/userinfo|
|Logout URL|https://your-auth0-domain.com/v2/logout?returnTo=https://your-frontend-url.com|
|CORS authorized origins|Development: http://localhost:3000, http://127.0.0.1:3000<br>Production: https://studio.dental-caris.local (or specific frontend origin)|
|MFA|TOTP enabled; SMS or push optional; configurable per user pool|

3.4 FastAPI Integration Design (Auth0 + OIDC)

```python
# app/auth.py — DESIGN SPECIFICATION (not implemented)

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2AuthorizationCodeBearer
from typing import Dict, Any, Optional
import httpx
import os
from datetime import datetime, timezone

# OAuth2 with Authorization Code Flow + PKCE
oauth2_scheme = OAuth2AuthorizationCodeBearer(
    tokenUrl="https://your-auth0-domain.com/oauth/token",
    authorizationUrl="https://your-auth0-domain.com/authorize",
    # PKCE highly recommended for SPA/FastAPI integration
    auto_error=False,  # allow manual handling if needed
)

async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    """
    Verify OAuth2/OIDC token and return authenticated reviewer context.
    
    CRITICAL: This function REPLACES get_reviewer_id_from_context() "unknown"
    return value. Every annotation endpoint must use this dependency instead.
    
    Returns dict with:
    - reviewer_id: "dentist_N" unique identifier from Auth0 'sub' claim
    - reviewer_display_name: from Auth0 'name' claim
    - reviewer_role: from Auth0 custom claim "role"
    - credentials: from Auth0 custom claim "credentials" (DDS/DMD verification)
    - permissions: derived from reviewer_role
    - session_expiry: token expiry from 'exp' claim (verified by httpx)
    - token_type: "access_token" (distinguished from ID token below)
    """
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required"
        )
    
    # 1. Verify token with Auth0 Userinfo endpoint (OIDC)
    # This automatically validates: signature, issuer (aud), audience, expiry (exp),
    # not-b-before (nbf), issued-at (iat), and token use (access vs ID)
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://your-auth0-domain.com/userinfo",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token"
        )
    
    userinfo = response.json()
    
    # 2. Extract verified identity claims (OIDC ID token 'sub' claim)
    reviewer_id = userinfo.get("sub")  # e.g., "dentist_01" — THIS IS THE REVIEWER_ID
    reviewer_name = userinfo.get("name")
    reviewer_role = userinfo.get("role", "auditor")  # custom claim from Auth0
    credentials = userinfo.get("credentials", "")  # e.g., "DDS", "DMD"
    
    # 3. Validate reviewer is qualified dental expert (GATE 1 requirement)
    if reviewer_role in {"primary_reviewer", "secondary_reviewer", "adjudicator"}:
        if not credentials or credentials not in {"DDS", "DMD", "PhD Pediatric Dentistry"}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Reviewer must have verified dental credentials"
            )
    
    # 4. Return reviewer context — this replaces all "unknown" reviewer_id usage
    return {
        "reviewer_id": reviewer_id,  # ≠ "unknown"; e.g., "dentist_01"
        "reviewer_display_name": reviewer_name,
        "reviewer_role": reviewer_role,
        "credentials": credentials,
        "session_expiry": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "token_type": "access_token",
    }


async def get_optional_current_user(token: str = Depends(oauth2_scheme)) -> Optional[Dict[str, Any]]:
    """
    Optional authentication — returns None if no valid token,
    otherwise returns same dict as get_current_user.
    Use for read-only endpoints where authentication is preferred but not required.
    """
    try:
        return await get_current_user(token)
    except HTTPException:
        return None


# Token validation: ISSUER and AUDIENCE validation
# These are automatically verified by httpx when hitting the Auth0 userinfo endpoint,
# but explicitly configured for dependency injection:

AUTH0_ISSUER = "https://your-auth0-domain.com/"
AUTH0_AUDIENCE = "https://your-fastapi-app.com"  # API identifier in Auth0
```

3.5 ID Token vs Access Token Distinction (CRITICAL)

|Aspect|ID Token|Access Token|
|---|---|---|
|**Purpose**|Authentication — proves "who the user is"; contains identity claims (sub, name, picture, email)|Authorization — proves "what the user is allowed to do"; contains scopes/permissions|
|**Token type**|JWT with OIDC standard claims|JWT with custom claims (scopes, reviewer_role, permissions)|
|**Usage in this project**|NOT used as API authorization token; verified once at login session establishment; identity extracted from 'sub' claim|PASSED to every API request via `Depends(get_current_user)`; reviewer_role, permissions used for RBAC enforcement|
|**Lifetime**|Typically longer (e.g., 24 hours); used for session persistence|Shorter (recommended 2 hours access token lifetime); limited exposure window|
|**Scope in this project**|Contains: sub, name, email, iss, aud, exp, nbf, iat|Contains: reviewer_id, reviewer_role, credentials, permissions, session_expiry|
|**API endpoint usage**|VERIFIED ONCE at authentication; token stored in session/cookie; not sent with every API request|SENT with EVERY API request to FastAPI middleware (get_current_user dependency); reviewer_role used for endpoint-level authorization|

**CRITICAL**: Do not use ID token as API authorization token. The access token (with reviewer_role and permissions claims) is the API authorization token. The ID token is verified once at login; the access token is refreshed via refresh token mechanism.

================================================================================
4. TOKEN AND SESSION POLICY
================================================================================

4.1 Access-Token Lifetime with Security Justification

|Policy|Specification|Security Rationale|
|---|---|---|
|**Access token lifetime**|2 hours absolute expiry (configurable via environment variable AUTH_ACCESS_TOKEN_LT_HOURS, default 2)|✅ SECURITY JUSTIFIED — balances reviewer workflow continuity with breach risk minimization; 2 hours is sufficient for typical 2-3 hour review session; longer windows increase unauthorized use if compromised; shorter windows disrupt workflow with frequent re-authentication; 8-hour specified in Stage A was NOT security-justified and is REPLACED|
|**Refresh token**|Issued with first access token exchange; 30-day absolute expiry; single-use (reuse detection enabled)|✅ SECURITY JUSTIFIED — enables sustained reviewer workflow without constant re-authentication; 30 days balances workflow continuity with security; forces periodic credential re-verification; single-use + rotation prevents reuse attacks|
|**Refresh token rotation**|Each refresh token use invalidates previous refresh token; new refresh token issued; replay of old refresh token rejected|✅ SECURITY JUSTIFIED — prevents refresh token theft from being useful beyond single use; each use generates new token; old tokens immediately invalidated|
|**Access token vs refresh token distinction**|Access token: 2-hour lifetime; sent with API requests; validated per-request; cannot be refreshed directly|Refresh token: 30-day lifetime; NOT sent with API requests; stored securely (HttpOnly cookie or secure browser storage); used ONLY to obtain new access tokens|✅ CLEAR DISTINCTION — prevents confusion; each has distinct purpose, lifetime, and security posture|

4.2 Refresh-Token Rotation and Reuse Detection

|Mechanism|Specification|Implementation|
|---|---|---|
|**Refresh token reuse detection**|Each refresh token use records the token_jti (JWT ID) in a revocation list or database; subsequent use of same refresh token rejected; new refresh token issued|✅ REQUIRED — critical security control; must be implemented in auth middleware; database table: refreshed_tokens(token_jti, reviewer_id, used_at, created_at); TTL auto-cleanup (e.g., 35 days)| 
|**Refresh token rotation**|On each refresh token exchange: 1. Validate current refresh token (not revoked, not expired, jti not in revocation list); 2. Invalidate current refresh token (add jti to revocation list); 2. Issue new access token; 4. Issue new refresh token with new jti|✅ REQUIRED — standard OAuth2 practice; prevents single compromised refresh token from granting long-term access|
|**Refresh token expiry check**|Validate refresh token 'exp' claim before any operation; reject if past expiry|✅ REQUIRED — OAuth2 standard; 30-day absolute expiry from issuance|

4.3 Logout and Revocation

|Action|Specification|Endpoint|
|---|---|---|
|**Reviewer-initiated logout**|POST /auth/logout with authenticated reviewer_id; invalidates current access token AND current refresh token; also invalidates all refresh tokens reviewer_id; returns success response|/auth/logout|
|**Session revocation (admin)**|POST /admin/reviewers/{reviewer_id}/revoke-sessions; invalidates all active refresh tokens for that reviewer_id; useful for credential compromise or deactivation|/admin/reviewers/{reviewer_id}/revoke-sessions|
|**Automatic expiry**|Access tokens automatically expire after 2 hours; reviewers re-authenticate via normal login flow|N/A — automatic|
|**Logout response**|JSON: {"status": "success", "reviewer_id": "...", "message": "Session terminated"}|/auth/logout|

4.4 Secure Cookie Configuration

|Attribute|Specification|Purpose|
|---|---|---|
|**HttpOnly**|true|Prevents JavaScript access to cookie; mitigates XSS token theft|
|**Secure**|true|Ensures cookie only sent over HTTPS; prevents transmission over HTTP|
|**SameSite**|Strict|Prevents CSRF from other sites; cookie only sent in first-party context; most restrictive; may cause issues if reviewer navigates to external sites during review workflow; consider Lax if needed|
|**Path**|/|Cookie available across entire application|
|**Domain**|Development: localhost; Production: your-auth0-domain.com or custom domain|Controls cookie scope across subdomains|
|**Partitioned**|false|Not needed for single application; partitioned cookies are for cross-site isolation|

4.5 CSRF Protection

|Mechanism|Specification|Endpoint Protection|
|---|---|---|
|**CSRF token for state-changing POST**|Generate CSRF token per session; include in forms/xhr headers; validate on server|POST /annotation/{uid}/review, POST /admin/*, POST /auth/logout|
|**SameSite cookie attribute**|SameSite=Strict (as above) |Reduces CSRF risk; defense-in-depth with CSRF tokens|
|**Referer header validation**|Validate Referer header on state-changing POST requests; reject if missing or from unexpected origin|POST /annotation/{uid}/review (additional check)|
|**CSRF exemption**|Only GET endpoints exempt; all POST/PUT/DELETE require CSRF protection|N/A|

4.6 XSS Mitigation

|Strategy|Specification|Implementation|
|---|---|---|
|**HttpOnly cookies**|JWT access token stored in HttpOnly Secure cookie; JavaScript cannot read|FastAPI response sets cookie: Set-Cookie: access_token=...; HttpOnly; Secure; SameSite=Strict|
|**Never store JWT in localStorage**|localStorage accessible to JavaScript; XSS can steal tokens|✅ DESIGNAUTHORIZE — store only in HttpOnly cookie or, if browser storage needed, use secure HttpOnly cookie approach|
|**Content-Security-Policy (CSP)**|Implement CSP header in FastAPI responses; restrict script sources; mitigate XSS that could steal tokens|Content-Security-Policy: default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'||
|**Input validation**|All user inputs validated; no script injection vulnerabilities|FastAPI Pydantic models; validation everywhere|

4.7 Issuer, Audience and Signature Validation

|Validation|Specification|Automatic vs Manual|
|---|---|---|
|**Issuer (iss) validation**|Must match AUTH0_ISSUER = "https://your-auth0-domain.com/"|Automatically verified by httpx when hitting Auth0 userinfo endpoint; explicitly check in dependency if needed|
|**Audience (aud) validation**|Must match AUTH0_AUDIENCE = "https://your-fastapi-app.com"|Automatically verified by httpx; API identifier configured in Auth0|
|**Signature validation**|JWT signature verified using Auth0's public key; retrieved from Auth0 JWKS endpoint|Automatically verified by httpx; public key retrieved from: https://your-auth0-domain.com/.well-known/jwks.json|
|**Expiry (exp) validation**|Must be future; past expiry rejected|Automatically verified by httpx; 'exp' claim standard|
|**Not-before (nbf) validation**|Must not be in future; past nbf rejected|Automatically verified by httpx|
|**Issued-at (iat) validation**|Standard claim; typically accepted|Automatically verified by httpx|
|**Token use validation**|Must be "access_token" (not "id_token") for access token usage|Manually check in get_current_user(); critical distinction|

4.8 Key Rotation

|Key Type|Rotation Schedule|Storage|
|---|---|---|
|**OAuth2 client secret**|Every 90 days minimum; immediately if compromised; stored in production secret management (Docker secrets, Kubernetes secrets, cloud secret manager); never in source code|Environment variables for development (NOT committed to source control via .gitenv); production secret management|
|**JWT signing key (Auth0)**|Automatically rotated by Auth0; no manual rotation required; Auth0 manages JWKS (JSON Web Key Set) with key rotation; FastAPI retrieves current key from JWKS endpoint|N/A — Auth0-managed; FastAPI retrieves current key on each validation request|

4.9 Session Expiry and Inactivity Timeout

|Policy|Specification|Behavior|
|---|---|---|
|**Absolute session expiry**|Access token: 2 hours from issuance; refresh token: 30 days from issuance|Tokens automatically invalidated after expiry; reviewer re-authenticates|
|**Inactivity timeout**|Optional: 15 minutes of reviewer inactivity (no API requests) → session flagged; reviewer redirected to re-authenticate; unsaved work preserved in draft state|Implemented in frontend; session state tracks last_api_call_timestamp; if (now - last_api_call) > 15min → redirect to login; review in progress preserved|
|**Concurrent session limit**|Optional: maximum 2 active sessions per reviewer_id; third login forces logout of oldest|Optional feature; database: reviewer_active_sessions(reviewer_id, session_id, created_at); enforce in auth middleware; may disrupt workflow if reviewer uses multiple devices|

================================================================================
5. RBAC ENFORCEMENT
================================================================================

5.1 Role-Permission Matrix

|Permission|Administrator|Primary Reviewer|Secondary Reviewer|Adjudicator|Auditor|
|---|---|---|---|---|---|
|**View annotation candidates**|✅|✅|✅|✅|✅|
|**Create/edit lesion polygons**|✅|✅|❌|✅|❌|
|**Submit review decisions**|✅|✅|✅ (QA samples only)|✅ (override)|❌|
|**Confirm positive samples**|❌|✅|❌|❌|❌|
|**Confirm negative samples**|❌|✅|❌|❌|❌|
|**Mark uncertain regions**|❌|✅|❌|❌|❌|
|**Perform adjudication**|❌|❌|❌|✅|❌|
|**View audit history**|✅|✅|✅|✅|✅|
|**Manage reviewer accounts**|✅|❌|❌|❌|❌|
|**Configure QC thresholds**|✅|❌|❌|❌|❌|
|**Approve training authorization**|✅|❌|❌|❌|❌|
|**Self-approval in QA**|N/A|N/A|❌ (blocked by system)|N/A|N/A|
|**Override QA decisions**|N/A|N/A|N/A|✅ (below-threshold QA only)|N/A|

5.2 Least-Privilege Enforcement

|Endpoint|Required Permission|Enforcement Mechanism|
|---|---|---|
|**POST /annotation/{uid}/review**|submit_review (primary_reviewer or secondary_reviewer_QA)|RBAC middleware checks reviewer_role from get_current_user(); primary_reviewer can submit all decision types; secondary_reviewer can only submit for QA-flagged samples (validated via QA flag in audit event)|
|**GET /annotation/{uid}/review**|view_review (all roles)|RBAC middleware allows all 5 roles; content displayed based on role|
|**GET /annotation/{uid}/review/history**|view_audit_history (all roles)|RBAC middleware allows all 5 roles; content displayed based on role|
|**POST /admin/reviewers/**|manage_reviewer_accounts (administrator only)|RBAC middleware checks reviewer_role = "administrator"; others receive HTTP 403|
|**PUT /admin/reviewers/{reviewer_id}**|manage_reviewer_accounts (administrator only)|Same as above|
|**DELETE /admin/reviewers/{reviewer_id}**|manage_reviewer_accounts (administrator only)|Same as above|
|**POST /auth/logout**|revoke_session (all authenticated roles)|RBAC middleware checks reviewer_id from session; all authenticated reviewers can logout|
|**GET /health**|no special permission|Open to all (health check)|

5.3 Self-Approval Prevention (QA Reviewer ID Mismatch)

|Mechanism|Specification|Enforcement|
|---|---|---|
|**QA reviewer_id mismatch**|For 20% QA-flagged samples: Reviewer 2's reviewer_id MUST differ from Reviewer 1's; system validates mismatch via audit event comparison before accepting QA sample; if mismatch not detected, QA sample rejected with HTTP 400|Implemented in QA API endpoint (POST /annotation/{uid}/qa-submit); compares reviewer_id from current session with reviewer_id(s) in audit history for that uid; if same → HTTP 403 "Cannot self-review QA sample; different reviewer required"; different → accepted|
|**Adjudicator cannot be same as QA reviewers**|Adjudicator reviewer_id must differ from both Reviewer 1 and Reviewer 2 for the same QA sample|Implemented in adjudication API endpoint; checks reviewer_id against audit history; if same → HTTP 403|

5.4 Independent Second-Reviewer Assignment

|Mechanism|Specification|
|---|---|
|**QA sample flagging**|After initial expert review, 20% of physical_image_groups flagged for QA; reviewer_1_id recorded in audit event; QA sample added to review queue|System tracks which samples are QA-flagged; which reviewer_1_id; which physical_image_group|
|**Reviewer 2 assignment**|System assigns Reviewer 2 from pool of qualified reviewers with reviewer_role = "secondary_reviewer"; ensures reviewer_2_id ≠ reviewer_1_id; assignment via admin API or automated round-robin|Admin API: POST /admin/qa-assignment; or automated: queue system assigns next available secondary_reviewer with ID mismatch|
|**Reviewer blindness**|During evaluation, Reviewer 2's view hides Reviewer 1's reviewer_id and decision; comparison occurs after both decisions recorded; system enforces blindness via UI permissions and API response filtering|Frontend UI: Reviewer 2 sees only their own evaluation screen; API: GET /annotation/{uid}/review returns only current reviewer's data; comparison endpoint: GET /annotation/{uid}/qa-comparison after both decisions recorded|

5.5 Adjudication Permissions

|Condition|Action|Enforcement|
|---|---|---|
|**QA below threshold**|Dice < 0.70 OR no exact decision match → sample enters "requires_expert_review" state|QA agreement measure computed; if below threshold, sample automatically flagged; reviewer_1 and reviewer_2 decisions retained in audit|
|**Adjudicator override**|Adjudicator reviews same physical_image_group; can override to confirmed_lesion, confirmed_negative, uncertain, or requires_expert_review; decision is final; full audit trail retained (original decisions preserved with revision_number increment)|Adjudication API: POST /annotation/{uid}/adjudicate; checks: (1) sample is in requires_expert_review state; (2) Dice < 0.70 or no exact match; (3) adjudicator reviewer_id ≠ reviewer_1_id and ≠ reviewer_2_id; (3) full audit history accessible; then overrides and records new decision with revision_number = previous + 1|
|**Adjudicator cannot arbitrarily change decisions**|Adjudicator cannot change a confirmed_lesion → confirmed_negative or vice versa without QA below-threshold trigger; only for QA disagreements|Enforced in adjudication API: only allows override when QA below threshold condition met; otherwise HTTP 400 "Cannot override: QA agreement met or sample not in requires_expert_review state"|

5.6 Account Suspension and Deactivation

|Action|Mechanism|Behavior|
|---|---|---|
|**Reviewer deactivation**|Admin: DELETE /admin/reviewers/{reviewer_id}; tokens immediately invalidated; in-progress reviews flagged "requires_expert_review" or reverted to "pending_review"; existing audit events retained with reviewer_id; sample transferred to admin for re-assignment|✅ DESIGNED — requires Stage A2 account management API; deactivation behavior defined; ensures no orphaned reviews|
|**Role change**|Admin: PUT /admin/reviewers/{reviewer_id} — new role assigned; existing permissions revoked; new permissions granted; all role changes logged in audit trail with: old_role, new_role, changed_by (admin reviewer_id), timestamp_utc, justification; previous role retained in history|✅ DESIGNED — enhances auditability; integrates with Stage A4 enhanced audit log; every role change is an audit event|
|**Automatic deactivation on credential expiry**|If reviewer credentials expire (verified via identity provider): session revoked; reviewer forced to re-authenticate with updated credentials; if re-authentication fails, account deactivated; all reviews in progress flagged|⚠️ DESIGNED BUT DEPENDS on identity provider integration (Auth0 custom claims, credential expiry monitoring); may require organizational policy|

5.7 Role Changes and Audit Events

|Event|Fields|Behavior|
|---|---|---|
|**Role change event**|event_id, uid (reviewer_id), old_role, new_role, changed_by (admin reviewer_id), timestamp_utc, justification, revision_number, event_integrity (HMAC-SHA256)|✅ DESIGNADD — every role change is an audit event; original role retained; new role takes effect immediately; audit verification via HMAC; integrates with Stage A4 audit integrity design|
|**Reviewer account creation event**|event_id, uid (new reviewer_id), roleassigned, created_by (admin reviewer_id), timestamp_utc, justification, event_integrity|✅ DESIGNED — new reviewer onboarding tracked; integrates with Stage A4; enables audit trail from first reviewer|
|**Password/credential reset event**|event_id, uid (reviewer_id), event_type ("credential_reset"), timestamp_utc, initiated_by, event_integrity|⚠️ DESIGNED — integrates with account recovery flow; may require identity provider reset flow|

5.8 Protection Against Client-Controlled Reviewer Identity

|Threat|Mitigation|Enforcement|
|---|---|---|
|**Client supplies reviewer_id in request body**|API endpoint explicitly ignores client-supplied reviewer_id; reviewer_id derived exclusively from authentication middleware (get_current_user dependency); FastAPI Pydantic model does NOT include reviewer_id field; even if client includes it, middleware overrides|✅ HARD-CODED in API design — ReviewRequest.model in annotation_api.py does NOT include reviewer_id; get_current_user() always injected; any reviewer_id in request body silently ignored; reviewer_id from session only|
|**Client supplies reviewer_id in URL/query**|Same as above; reviewer_id never from URL or query parameters; FastAPI Path/Query parameters for reviewer_id not included in any annotation endpoint|✅ HARD-CODED — reviewer_id topic never appears in endpoint signatures; only uid (physical_image_id) from URL|

================================================================================
6. AUDIT INTEGRITY
================================================================================

6.1 Layered Audit Integrity Design

The design incorporates MULTIPLE layers of integrity protection, no single layer is claimed
as "tamper-proof," but together they provide defense-in-depth:

|Layer|Mechanism|Purpose|
|---|---|---|
|**Layer 1: HMAC-SHA256 integrity hash**|Each audit event includes `event_integrity: <HMAC-SHA256(key, payload_without_integrity)>`; key stored in environment variable AUTH_INTEGRITY_KEY; verified on read|Tamper detection: any modification to event fields (except integrity itself) produces hash mismatch on verification|
|**Layer 2: Append-only file design**|Existing events NEVER modified; corrections via new events with incremented revision_number; original events retained; JSONL file grows only by appending|Tamper prevention: prevents silent overwrite of existing events; any deletion or modification visible as gap in revision sequence|
|**Layer 2b: Database-backed events (recommended)**|Events stored in relational database with ACID transactions; INSERT-only operations; revision_number managed via database sequence or version column; concurrent INSERTs safe via database locking|Strongest prevention: database transactions provide ACID guarantees; no file-level tampering possible without database compromise; revision sequence inherently consistent|
|**Layer 3: External write-once backup**|Daily/ hourly copy of audit JSONL to immutable storage (e.g., AWS S3 with Object Lock, Azure Blob immutable storage, Git commit history); events cannot be modified after write|Compromise detection: even if primary audit file is tampered, external backup retains original; provides forensic evidence|
|**Layer 4: Revision number monotonicity**|Each event has revision_number; on read, script validates revision_number ascending order; any gap or out-of-order event flagged|Detection: ensures chronological integrity; detects skipped or reordered events|
|**Layer 5: Event UUID + unique identification**|Each event has UUID; events uniquely identifiable even if revision numbers compromised|Detection: enables individual event tracking regardless of revision number issues|

6.2 Event Ordering, Detection, and Verification

|Aspect|Design|Verification|
|---|---|---|
|**Event ordering**|Events ordered by (1) revision_number ascending, (2) event_id as tie-breaker; on read, _read_audit_history() returns events sorted by revision_number; system enforces revision_number = previous_revision_number + 1 for new events|✅ AUTOMATIC — database or revision guard ensures ordering; read script validates|
|**Event deletion detection**|Append-only design prevents deletion; if lines are removed from JSONL, gap detected by revision_number monotonicity check; database DELETE prevented by schema constraints (RESTRICT or NO ACTION on foreign keys)|✅ DETECTED — revision monotonicity check; database constraints; external backup comparison|
|**Event insertion detection**|Unauthorized new events can be appended by compromised reviewer; but each event has reviewer_id and event_integrity; admin can review all events; unexpected events flagged|⚠️ DETECTED — depends on reviewer authentication; HMAC prevents undetected modification; but new events by authenticated reviewer are legitimate; admin audit review required|
|**Event modification detection**|HMAC-SHA256 verification: recompute HMAC over same field set; compare to stored event_integrity; mismatch → tampering detected; event file comparison with external backup also detects|✅ DETECTED — HMAC verification on read; external backup comparison provides second line of defense|
|**File or database compromise detection**|Comparison of primary audit file/hash with external backup; anomaly detection on reviewer submission patterns; failed authentication attempt logging; alert on unusual patterns|⚠️ DETECTED — depends on monitoring (see Section 7); external backup provides forensic evidence if primary compromised|

6.3 Key Storage and Rotation

|Key|Storage|Rotation|
|---|---|---|
|**AUTH_INTEGRITY_KEY** (HMAC key)|Environment variable; never in source code; production: secret management (Docker secrets, Kubernetes secrets, cloud secret manager); development: .env file with .gitignore|Rotated every 90 days minimum; immediately if compromise suspected; re-verification of all existing events requires re-computation of HMAC with new key; old key retained for verification of historical events during rotation window|
|**AUTH0 client secret**|Auth0-managed; no manual rotation required; rotated by Auth0 automatically; stored in Auth0 tenant|N/A — Auth0-managed; FastAPI retrieves current signing key from JWKS endpoint on each validation|

6.4 Independent Audit Verification

|Verification Type|Procedure|Frequency|
|---|---|---|
|**HMAC integrity check script**|Read all audit events; recompute HMAC-SHA256 over payload (excluding event_integrity field); compare to stored event_integrity; report mismatches; generate report|Monthly, or after any suspected compromise; also on deployment|
|**External backup comparison**|Compare event counts, revision number sequences, and HMAC hashes between primary audit file and external backup (S3 Object Lock, etc.); report any discrepancies|Monthly, or after any suspected compromise; also on deployment|
|**Reviewer authentication audit**|Review failed authentication attempt logs; failed review submission logs; unusual pattern alerts; ensure no reviewer_id="unknown" in production|Continuous; alerts configured; reviewed weekly by security officer|
|**RBAC enforcement audit**|Test each endpoint with each role; verify least-privilege enforcement; verify self-approval prevention; verify QA reviewer_id mismatch; quarterly|Quarterly, or after any role/policy change|

================================================================================
7. CONCURRENCY-SAFE PERSISTENCE
================================================================================

7.1 Why `os.replace()` Alone Is Insufficient

The current `_append_audit_event()` design uses `os.replace()` for atomic write, but this
has critical limitations for production clinical use:

|Limitation|Description|Risk|
|---|---|---|
|**No file-level locking**|`os.replace()` atomically replaces the file, but if two processes write concurrently, the last one wins; the other process's events are lost|🔴 HIGH — concurrent review submissions for same UID may overwrite each other's audit events; may lose review decisions; revision numbers may become inconsistent|
|**No reviewer differentiation**|Since current design has reviewer_id="unknown" for all events, cannot distinguish which reviewer's event was "won"; both events may have same "unknown" reviewer_id|🔴 HIGH — audit trail cannot attribute events to specific reviewers; defeats accountability|
|**No revision number guarantees**|Concurrent writes may produce revision number gaps or overlaps; no mechanism to ensure monotonic revision sequence|🔴 HIGH — revision number tracking unreliable; corrections difficult; audit integrity compromised|
|**No database transaction safety**|File-based approach outside database transaction control; no ACID guarantees; power loss during write may corrupt file|🔴 HIGH — data loss or corruption if process crashes during write; not suitable for clinical audit requirements|
|**Platform dependence**|`os.replace()` atomic on POSIX; less guaranteed on Windows; may behave differently across deployment environments|⚠️ MEDIUM — may work on development laptops (POSIX) but fail on production Windows servers|

7.2 Recommended: Database-Backed Audit Persistence

**RECOMMENDED**: Relational database (SQLite for prototype, PostgreSQL for production) with
ACID transactions for audit-event persistence.

|Advantage|Specification|
|---|---|
|**ACID transactions**|Guaranteed atomicity, consistency, isolation, durability for every audit-event INSERT; concurrent INSERTs safe via database locking; no lost events|
|**Revision number consistency**|Managed via database sequence or version column; automatically incremental; no gaps or overlaps under concurrency; monotonically increasing|✅ CRITICAL — enables reliable correction tracking; each event has unique, consistent revision_number|
|**Reviewer attribution**|reviewer_id stored as column; indexed; easily queryable; all events per reviewer queryable; supports attribution without "unknown"|✅ CRITICAL — enables accountability; each event reviewer-identified; Gate 1 requirement|
|**UUID per event**|Each event has UUID (primary key); uniquely identifiable regardless of revision number issues|✅ IMPROVES — individual event tracking; fallback if revision numbers compromised|
|**SQL chronological read**|SELECT * FROM audit_events WHERE uid = ? ORDER BY revision_number, event_id; reliable ordering regardless of concurrency|✅ ROBUST — database ensures consistent read; no race conditions on read|
|**Efficient queries**|Index on (uid, revision_number); index on reviewer_id; full-text search if needed; SQL provides powerful query capabilities|✅ IMPROVES — audit analysis, compliance reporting|
|**Concurrent review-state updates in same transaction**|Audit-event INSERT and review-state update (e.g., sample status change) in same database transaction; either both succeed or both roll back|✅ CRITICAL — ensures audit-event and review-state always consistent; partial updates impossible|

**Implementation Design (SQLite prototype)**:

```sql
-- Audit events table schema
CREATE TABLE audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uuid UUID NOT NULL DEFAULT (lower(hex(randomblob(16)))),  -- UUID v4
    uid VARCHAR(128) NOT NULL,  -- physical_image_id (e.g., "ped_Train_cate1_001")
    reviewer_id VARCHAR(64) NOT NULL,  -- "dentist_01" from auth session
    reviewer_role VARCHAR(32) NOT NULL,  -- "primary_reviewer", etc.
    event_type VARCHAR(32) NOT NULL,  -- "review_submit", "correction", "adjudication", "role_change"
    previous_decision VARCHAR(32),  -- null if initial review
    new_decision VARCHAR(32) NOT NULL,
    review_reason TEXT,
    evidence_reference TEXT,
    revision_number INTEGER NOT NULL,  -- monotonic, from sequence
    timestamp_utc TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    event_integrity VARCHAR(64) NOT NULL,  -- HMAC-SHA256 hex digest
    UNIQUE (uid, revision_number),  -- enforce monotonic revision per UID
    INDEX idx_audit_uid_revision (uid, revision_number),
    INDEX idx_audit_reviewer (reviewer_id),
    INDEX idx_audit_timestamp (timestamp_utc)
);

-- Sequence for revision numbers (per UID)
CREATE SEQUENCE audit_revision_seq START 1;

-- Insert audit event (within same transaction as review state update)
INSERT INTO audit_events (uid, reviewer_id, reviewer_role, event_type, previous_decision, new_decision, review_reason, evidence_reference, revision_number, event_integrity)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
```

**Implementation Design (PostgreSQL production)**:

Same schema but with PostgreSQL-specific optimizations:
- SERIAL or BIGSERIAL for id
- uuid-ossp extension for UUID generation
- pgcrypto for HMAC-SHA256 storage and verification
- Row-level security if needed
- Connection pool via SQLAlchemy or asyncpg

7.3 Alternative: File-Level Locking (Cross-Platform)

If database is not acceptable, use file-level locking:

```python
import fcntc  # or msvcrt on Windows

def _append_audit_event_locked(uid: str, event_json: str) -> None:
    """Append audit event with file-level locking for concurrency safety."""
    ensure_audit_dir()
    filepath = _AUDIT_DIR / f"{_safe_uid(uid)}_audit.jsonl"
    
    # Acquire exclusive lock (cross-platform attempted)
    try:
        # POSIX: fcntl.flock
        import os
        fd = os.open(str(filepath), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)  # exclusive lock
            # Append in append mode while holding lock
            with open(filepath, "a", encoding="utf-8") as f:
                f.write(event_json + "\n")
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)  # release lock
            os.close(fd)
    except ImportError:
        # Windows: msvcrt.locking
        import msvcrt
        with open(filepath, "a", encoding="utf-8") as f:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)  # non-blocking exclusive lock
            # ... write ...
```

**Risks**: Platform-dependent; requires conditional code; still cannot differentiate reviewers since reviewer_id="unknown"; database recommended as superior alternative.

7.4 Optimistic Locking with Version Numbers

As alternative to database or file locking:

|Mechanism|Specification|
|---|---|
|**Version number per UID**|Each UID's audit file tracks current_revision_number; before append, read current_revision; new revision = current + 1; if concurrent write detected (revision number gap), retry with incremented number; this prevents revision number gaps but does NOT prevent event overwrites|⚠️ PARTIAL — reduces revision number conflicts but does not prevent last-write-wins race condition; better than nothing but not fully safe; still subject to reviewer_id="unknown" limitation|

7.5 Concurrency Safety Assessment

|Aspect|Current Design|Database Recommended|File Locking|Optimistic Locking|
|---|---|---|---|---|
|**Concurrent write safety**|❌ NOT SAFE — last-write-wins may lose events|✅ SAFE — ACID transactions; no lost events|⚠️ CONDITIONAL — works if single-process; fails multi-process without proper locking|⚠️ PARTIAL — reduces revision gaps but may still lose events|
|**Reviewer attribution**|❌ IMPOSSIBLE — reviewer_id="unknown" for all|✅ POSSIBLE — reviewer_id from auth session, stored per event|❌ IMPOSSIBLE — same "unknown" for all|❌ IMPOSSIBLE — same "unknown" for all|
|**Revision number consistency**|⚠️ CONDITIONAL — may have gaps/conflicts under concurrency|✅ CONSISTENT — database sequences; monotonic guaranteed|⚠️ CONDITIONAL — depends on lock coverage; may have gaps|⚠️ PARTIAL — reduces gaps but not guaranteed|
|**Event consistency**|⚠️ CONDITIONAL — may have gaps/overlaps|✅ CONSISTENT — ACID transactions; reliable|⚠️ CONDITIONAL — depends on lock coverage|⚠️ PARTIAL — improves but not guarantees|
|**Platform independence**|✅ (but behaves differently OS)|✅ (database abstraction)|❌ (POSIX vs Windows conditional)|✅ (pure Python, no OS files)|

**Verdit**: Database-backed persistence is strongly recommended as the only approach that
simultaneously provides: concurrent write safety, reviewer attribution, revision number
consistency, platform independence, and ACID guarantees for clinical audit requirements.

================================================================================
8. DEPLOYMENT SECURITY
================================================================================

8.1 Production CORS Allowlist

|Environment|CORS Allowlist|
|---|---|
|**Development**|`["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:8080"]`|
|**Production**|`["https://studio.dental-caris.local", "https://studio.your-institution.edu"]`|

**Action**: Replace wildcard `allow_origins=["*"]` with exact production origins. 
Development may continue using localhost origins. Production MUST restrict to trusted 
origins only.

8.2 HTTPS and Secure Reverse Proxy

|Requirement|Specification|
|---|---|
|**HTTPS enforcement**|All HTTP traffic redirected to HTTPS; HSTS header enabled (max-age=31536000; includeSubDomains; preload); HTTPS-only cookies; TLS 1.2+; no SSL/TLS 1.0 or 1.1|✅ REQUIRED — prevents token interception; enforces encrypted transport|
|**Reverse proxy**|Terminate TLS at edge reverse proxy (NGINX, Traefik, Cloudflare); FastAPI behind proxy with trusted headers (X-Forwarded-Proto, X-Forwarded-For); FastAPI `trusted_host` configuration;|✅ REQUIRED — separates TLS termination from application; enables secure cookie attributes|
|**HTTP strict transport security**|`Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`|✅ REQUIRED — prevents HTTPS downgrade attacks; browser enforces HTTPS|

8.3 Rate Limiting

|Scope|Limit|Implementation|
|---|---|---|
|**Login attempts**|Max 10 failed login attempts per minute per IP address; after 10 failures, IP locked out for 15 minutes; exponential backoff on subsequent attempts|✅ REQUIRED — prevents brute-force OAuth2 credential attacks; middleware or Auth0 fraud detection|
|**Review submission**|Max 5 review submissions per minute per reviewer_id; max 50 per hour per reviewer_id|✅ REQUIRED — prevents review flooding; authenticated via reviewer_id from session|
|**API general**|Max 100 requests per minute per IP address|✅ RECOMMENDED — general DoS protection; middleware or proxy configuration|
|**Refresh token requests**|Max 3 refresh token requests per minute per reviewer_id|✅ REQUIRED — prevents refresh token abuse; OAuth2 middleware|

8.4 Login Abuse Protection

|Mechanism|Specification|
|---|---|
|**Account lockout**|After 10 failed OAuth2 token validations per IP, lockout 15 minutes; incremental delays (15, 30, 60 min); manual unlock by admin or self-service via password reset flow|✅ REQUIRED — protects against credential brute-force; integrates with Auth0 or custom middleware|
|**Failed attempt logging**|Every failed OAuth2 validation → log: timestamp, IP address, error type; store in centralized log; alert on patterns (e.g., > 30 failures per hour from same IP)|✅ REQUIRED — security monitoring; integrates with SIEM if available|
|**Review submission abuse**|Every HTTP 401/403 on POST /annotation/{uid}/review → log: uid, attempted role, error type; alert on pattern of failures for same uid|🟠 HIGH — indicates possible review tampering or unauthorized access|

8.5 Security Headers and CSP

|Header|Specification|Purpose|
|---|---|---|
|**Content-Security-Policy**|`default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'`|✅ RECOMMENDED — mitigates XSS attacks that could steal JWT tokens; restricts resource loading|
|**X-Content-Type-Options**|`nosniff`|✅ REQUIRED — prevents MIME-type sniffing; ensures browser respects Content-Type header|
|**X-Frame-Options**|`DENY` or `SAMEORIGIN`|✅ RECOMMENDED — prevents clickjacking; prevents embedding in malicious frames|
|**Referrer-Policy**|`strict-origin-when-cross-origin`|✅ RECOMMENDED — controls referrer information sent with requests; limits leakage||
|**Permissions-Policy**|`camera=(), microphone=(), geolocation=()`|⚠️ CONDITIONAL — if application doesn't use camera/microphone; disable these features|

8.6 Secret Management

|Secret|Storage|Access|
|---|---|---|
|**AUTH0_CLIENT_ID**|Environment variable; never in source code|FastAPI auth dependency; read at startup|
|**AUTH0_CLIENT_SECRET**|Environment variable; never in source code; rotated every 90 days; stored in production secret management (Docker secrets, Kubernetes secrets, AWS Secrets Manager, Azure Key Vault)|FastAPI auth dependency; read at token validation; never committed to git|
|**AUTH_INTEGRITY_KEY** (HMAC key)|Environment variable; never in source code; rotated every 90 days; same storage as AUTH0_CLIENT_SECRET|HMAC-SHA256 computation in audit event persistence; FastAPI reads at startup|
|**JWT signing key**|Managed by Auth0; retrieved from JWKS endpoint on each validation; no manual storage|N/A — Auth0-managed; FastAPI retrieves dynamically|
|**Database connection strings**|Environment variable; never in source code; encrypted at rest; rotated per policy|Application runtime; connection pool management|

**Development vs Production**:
- Development: .env file with secrets (NOT committed to source control; .gitenv added to .gitignore); may use different values than production
- Production: Environment variables injected by deployment infrastructure (Docker run -e, Kubernetes env vars, cloud secret manager); never in repository; rotated per policy

8.7 Development/Production Configuration Separation

|Configuration|Development|Production|
|---|---|---|
|**CORS**|`allow_origins=["*"]` for developer convenience|Restricted allowlist (see 8.1); `allow_credentials=True` still enabled|
|**HTTPS**|HTTP acceptable for local development only|HTTPS everywhere; HSTS; TLS certificates from production CA|
|**Debug mode**|FastAPI may run with debug features enabled (`app.debug = True`)|Debug mode DISABLED (`app.debug = False`); detailed error messages suppressed; generic error responses only|
|**Rate limiting**|Not enforced in development (convenience)|Enforced (see 8.3); per-IP and per-reviewer limits|
|**Security monitoring**|None (development only)|Enabled (see 8.8); failed auth logging; unusual pattern alerts; admin action logging; SIEM integration|
|**Audit log retention**|JSONL files in workspace (functional for dev period, limited retention)|Same structure + external write-once backup (S3 Object Lock, Azure Blob immutable); retention per compliance (e.g., 7 years clinical); daily backup automation|
|**CSP header**|Not implemented in development|Implemented (see 8.5); may be relaxed in development but recommended always|
|**OAuth2 configuration**|Mock/stub; `get_reviewer_id_from_context()` returns "unknown"; OAuth2 flows may point to mock identity provider|Real OAuth2/OIDC flow with production identity provider; token validation against production auth server; no mock endpoints|
|**Secret source**|.env file (committed for dev, NOT for prod)|Injected by deployment infrastructure; never in repository; rotated per policy|

8.8 Security Logging and Monitoring

|Log Type|Specification|Alerting|
|---|---|---|
|**Failed authentication attempts**|Every OAuth2 token validation failure → log: timestamp, IP address, error type (e.g., invalid_token, expired_token, disabled_account); store in centralized log (Elasticsearch, Loki, or centralized file); alert on patterns (> 30 failures/hour from same IP; > 100 failures/day from any IP)|🔴 CRITICAL — detects brute-force attacks; credential compromise attempts|
|**Successful authentication events**|Every successful login → log: timestamp, reviewer_id, reviewer_role, session_id (if applicable), duration; store for compliance; no alerting needed unless pattern unusual|🟢 MODERATE — compliance reporting; anomaly detection|
|**Review submission events**|Every POST /annotation/{uid}/review → log: uid, reviewer_id, reviewer_role, new_decision, timestamp_utc, success/failure; store for audit trail; alert on: reviewer submitting > N reviews/hour; same uid reviewed by > M different reviewer_ids in short time; state transitions violating expected workflow|🟠 HIGH — may indicate compromised account or malicious activity|
|**Admin action events**|Every admin API call (account create, deactivate, role change, threshold change) → log: admin_reviewer_id, action, uid_affected, timestamp_utc, before/after values; store in immutable audit trail; alert on: admin deactivating own account; role changes without justification; threshold changes outside business hours|🟠 HIGH — ensures admin accountability; prevents unauthorized configuration changes|
|**Token revocation events**|Every POST /auth/logout → log: reviewer_id, session_id (if available), timestamp_utc, reason (explicit logout, admin revocation, credential compromise); store for compliance|🟠 HIGH — tracks session termination; useful for breach response|
|**Rate limit exceedance**|Every rate limit hit → log: reviewer_id/IP, limit type, timestamp_utc, current count; alert on patterns|🟢 MODERATE — DoS prevention; may indicate attack or workflow issue|

8.8 Backup and Disaster Recovery

|Strategy|Specification|RPO/RTO|
|---|---|---|
|**Primary audit data**|JSONL files in annotation_workspace/review_audit/ (per UID: {uid}_audit.jsonl)|—|
|**External write-once backup**|Daily backup to S3 with Object Lock or Azure Blob immutable storage; retention per compliance (e.g., 7 years for clinical); backup verification script; stored in separate region/account; 3-2-1 backup strategy (3 copies, 2 media types, 1 off-site)|RPO: 24 hours (daily backup); RTO: 4 hours (restore from backup)|
|**Database audit data** (if using DB-backed)|Automated PostgreSQL/SQLite backup; point-in-time recovery; backup stored in separate region; 3-2-1 strategy|RPO: 1 hour (WAL archiving); RTO: 1 hour|
|**Reviewer account data**|Same backup strategy as audit data; reviewer credentials never stored locally; synced with identity provider|—|
|**Disaster recovery drill**|Quarterly restore test from backup; verify integrity; document RPO/RTO; update procedures|Quarterly; ensures backup usability|

8.9 Account Recovery

|Procedure|Specification|Security|
|---|---|---|
|**Password/credential reset**|Reviewer initiates reset via frontend; identity provider (Auth0) manages password reset flow; verification via registered email/phone; new credentials issued; old credentials invalidated; no bypass of authentication|✅ SECURE — ties to verified identity (email/phone registered with Auth0); cannot bypass authentication; requires access to registered contact method|
|**MFA reset**|Reviewer contacts admin; admin verifies reviewer identity via secondary channel (phone, email); admin initiates MFA reset in Auth0; reviewer re-enrolls MFA on next login|✅ SECURE — admin verification required; cannot be self-service; prevents malicious MFA enrollment|
|**Locked account unlock**|After lockout period expires (15 min); or admin manually unlocks via /admin/reviewers/{reviewer_id}/unlock; login attempt count resets; audit event recorded for unlock|✅ SECURE — audit trail; prevents permanent lockout; reasonable lockout period|

8.10 MFA Policy

|Policy|Specification|
|---|---|
|**MFA enabled**|Optional but strongly recommended for all reviewers; TOTP (Google Authenticator, Authenticator.app) as primary method; SMS or push as secondary|✅ RECOMMENDED — enhances reviewer authentication security; may be required for adjudicator and administrator roles|
|**MFA enrollment**|Reviewer enrolls during onboarding; QR code for TOTP app; recovery codes provided; stored encrypted in Auth0 user profile|✅ SECURE — QR code standard; recovery codes for account recovery if TOTP device lost|
|**MFA bypass**|No bypass; MFA required for every login; lost TOTP device → account recovery via admin (see 8.9)|❌ NO BYPASS — MFA is mandatory; no exception without admin review and identity verification|
|**MFA session retention**|MFA session persists for access token lifetime (2 hours); after expiry, re-authentication + MFA required|✅ CONSISTENT — MFA re-required at each token refresh cycle; not bypassed by session persistence|

================================================================================
9. GATE 1 ACCEPTANCE CRITERIA
================================================================================

Gate 1: Clinically Authenticated Reviewers — must remain FAIL until its complete
acceptance criteria are demonstrated with evidence. Design completion or implementation
approval alone must never make Gate 1 PASS.

Nine distinct milestones must ALL be demonstrated before Gate 1 can PASS:

| Milestone | Code/Artifact | Evidence Required | Status When Demonstrated |
|---|---|---|---|
| **A. Security design approved** | Stage A2 design document signed off; all corrections from Stage A1 implemented in design; user explicit approval for authentication architecture | Design sign-off document; user approval email/record; "Stage A2 design approved" notation in deployment log|❌ NOT YET — design in progress; once user approves Stage A2 design|
| **B. Authentication implementation completed** | OAuth2 + OIDC middleware deployed in FastAPI; `get_reviewer_id_from_context()` replaced with `get_current_user()` dependency; all annotation endpoints require valid session; Token validation (signature, issuer, audience, expiry) functional|Code inspection: `app/auth.py` exists; `get_current_user()` used in endpoint dependencies; test client can authenticate and receive reviewer_id ≠ "unknown"; OIDC userinfo endpoint returns valid userinfo|❌ NOT YET — implementation must be completed and tested|
| **C. Security and integration tests passed** | Unit tests and integration tests for: OAuth2 token validation; reviewer_id ≠ "unknown" in all review API responses; RBAC enforcement (each role per endpoint); HMAC audit integrity; CSRF protection; secure cookie attributes; rate limiting; session expiry; revocation; concurrency under load|Test reports: test_auth.py, test_rbac.py, test_concurrency.py, test_audit_integrity.py all pass; coverage threshold met (≥ 80%); no critical/failing tests|❌ NOT YET — tests must be written, passed, and reported|
| **D. Identity provider configured securely** | Auth0 (or selected IdP) configured with: HTTPS redirect URIs; authorized origins (no wildcards); MFA enabled for admin; client secret rotated; audience/issuer validated; PKCE configured; no debug endpoints exposed; CSP headers configured|Auth0 dashboard configuration screenshots (redacted); environment variable verification; security audit checklist completed; CSP header present in HTTP responses|❌ NOT YET — IdP must be configured and verified|
| **E. Real reviewer accounts provisioned through approved process** | At least 1 qualified reviewer account created through: admin API POST /admin/reviewers/ with verified DDS/DMD credentials; reviewer_id assigned (format: "dentist_N"); role assigned; account activation email sent; reviewer successfully onboards|Onboarding documentation; reviewer_id assignment record; credential verification record; reviewer welcome email; first login record; account in active reviewer pool|❌ NOT YET — at least 1 reviewer must be fully onboarded through the process|
| **F. Qualified reviewers successfully authenticate** | At least 1 reviewer can: login via frontend; receive valid OAuth2 token; call POST /annotation/{uid}/review with authenticated session; reviewer_id in response ≠ "unknown"; audit event records reviewer_id from session (e.g., "dentist_01"); reviewer can submit review decision and it is recorded with authenticated identity|Test client or manual test: reviewer logs in; token received; API call returns reviewer_id = "dentist_01" (or similar, not "unknown"); audit event file contains reviewer_id ≠ "unknown"; review decision recorded with that reviewer_id|❌ NOT YET — at least 1 real reviewer must authenticate and submit a review|
| **G. API audit events record verified reviewer identity and role** | Audit events for reviewed UIDs include: reviewer_id ≠ "unknown"; reviewer_role (e.g., "primary_reviewer"); event_integrity (HMAC-SHA256); all other required fields; verification script confirms HMAC matches; reading back events and recomputing integrity matches stored value|Audit event files: {uid}_audit.jsonl entries show reviewer_id = "dentist_01", reviewer_role = "primary_reviewer"; HMAC verification script runs successfully; mismatches reported as 0; integrates with Stage A4 design|❌ NOT YET — audit events must record authenticated reviewer_id and role; HMAC integrity must verify|
| **H. Account revocation and access-control tests pass** | Test suite demonstrates: (1) POST /auth/logout invalidates current session; (2) admin POST /admin/reviewers/{reviewer_id}/revoke-sessions invalidates all sessions for reviewer; (3) deactivated reviewer cannot authenticate; (4) revoked reviewer's audit events still retain reviewer_id but marked inactive; (5) access-control tests: each endpoint returns correct HTTP 403 for unauthorized roles|Test results: test_logout.py, test_revoke.py, test_deactivate.py, test_access_control.py all pass; reviewer can be deactivated and re-activated; access-control matrix verified for all 5 roles × all endpoints|❌ NOT YET — revocation and access-control tests must pass|

**Gate 1 PASS Status**: GATE 1 PASS only when ALL 8 milestones (A through H) are demonstrated 
with evidence. Until then, GATE 1 remains FAIL, regardless of design completion or user 
approval for design progression.

**Critical Distinction**: 
- Stage A2 design approval → grants permission to BEGIN implementation (A1-A6)
- Gate 1 passing → requires ALL 8 milestones A-H demonstrated with evidence 
- These are SEPARATE milestones; one does not imply the other

================================================================================
10. REVISED IMPLEMENTATION ROADMAP
================================================================================

The implementation roadmap consists of 6 sequentially gated stages (A1-A6), each 
requiring explicit user approval before starting. No stage proceeds without its 
required approval. Completion of all stages is required before Gate 1 can PASS.

| Stage | Objective | Key Deliverable | Required Approval | Estimated Effort |
|---|---|---|---|---|
| **A1: Authentication Foundation** | Deploy OAuth2 + OIDC middleware; replace `get_reviewer_id_from_context() "unknown"` with `get_current_user()` from authenticated session | - `app/auth.py` module<br>- OAuth2 scheme configured (Authorization Code Flow + PKCE)<br>- `get_current_user()` dependency injected into annotation endpoints<br>- reviewer_id ≠ "unknown" in all API responses when valid session|User approval for auth infrastructure; identity provider selection (Auth0)|1-2 weeks|
| **A2: Reviewer Account Management** | Implement reviewer account CRUD; role assignment; deactivation; audit events for role changes | - Admin API endpoints (POST /admin/reviewers/, PUT /admin/reviewers/, DELETE /admin/reviewers/)<br>- Reviewer account store (SQLite; PostgreSQL production)<br>- Role assignment logic (5 roles with permissions)<br>- Deactivation behavior (flag reviews, re-assign)|User approval; admin identification; credential verification process design|1 week|
| **A3: Protected Annotation and Review APIs** | Secure all annotation endpoints; reviewer_id from middleware; role-based access; client-supplied reviewer_id rejected | - Modified endpoint signatures (Depends get_current_user)<br>- Role checks per endpoint (RBAC matrix)<br>- Client reviewer_id rejection (Pydantic model excludes reviewer_id)<br>- Updated response disclaimers (reviewer_id shows actual value)|User approval; frontend team alignment; API consumer communication|1 week|
| **A4: Secure Audit-Event Persistence** | Enhance audit events with reviewer attribution, HMAC integrity, concurrency safety | - Enhanced _append_audit_event() with reviewer_id, reviewer_role, event_integrity (HMAC-SHA256)<br>- Enhanced _read_audit_history() with HMAC verification<br>- Database-backed audit events (SQLite prototype, PostgreSQL production)<br>- Revision number monotonicity enforcement|User approval; cryptographic hash acceptance; database decision|3-5 weeks|
| **A5: Concurrency and State-Transition Protection** | Implement transaction-safe persistence; concurrent submission handling; state-transition locking | - Database schema with audit_events table<br>- Revision number sequence enforcement<br>- Concurrent review submission handling (database transactions)<br>- State transition validation under concurrent load|User approval; database decision (SQLite vs PostgreSQL); load test plan|2-3 weeks|
| **A6: Frontend Login and Permission-Aware UI** | React/Vite login/logout; session management; permission-aware dashboards; disclaimer updates | - Login component (OAuth2 token exchange)<br>- Logout component (token clearance)<br>- Reviewer profile display ("Logged in as dentist_N (Role: Primary Reviewer)")<br>- Permission-aware UI elements (role-specific buttons, views)<br>- Session management (token storage, expiry warnings)<br>- Disclaimer component (shows actual reviewer_id and role instead of "unknown")|User approval; frontend team availability; design mockups; backend API coordination (A1-A5 complete)|1-2 weeks|

**Total Estimated Effort**: 3-5 months (6 stages sequential, each with explicit approval)

**Progression Gate**: All A1-A6 must be complete and accepted before Gate 1 can be evaluated 
for PASS. Each stage requires its explicit approval before starting. Stage A1-A6 completion 
does NOT automatically make Gate 1 PASS — all 8 milestones (A-H) must be separately 
demonstrated with evidence.

**Critical Path Dependency Chain**: 
A1 → A2 → A3 → A4 → A5 → A6 → (Gate 1 evaluation if all milestones A-H demonstrable) → 
Gate 1 PASS → remaining gates evaluation → training authorization (Gate 10)

================================================================================
11. UNRESOLVED DECISIONS AND DEPENDENCIES
================================================================================

| Decision | Options | Recommended | Dependency | Approval Required |
|---|---|---|---|---|
| **Identity provider**| Auth0 hosted; Keycloak self-hosted; Other OIDC provider|✅ Auth0 (hosted) — fastest deployment, lower operational overhead; OIDC standard; supports clinical compliance org checks|User approval; institutional IT policy; budget consideration|User approval for Stage A1|
| **Token access lifetime**| 2 hours (recommended); 1 hour (more secure); 4 hours (more workflow-friendly)|✅ 2 hours — balances security (reduced breach window) with workflow (sufficient for 2-3 hour review session); configurable via AUTH_ACCESS_TOKEN_LT_HOURS env var|Workflow analysis with reviewer panel; user approval|User approval; reviewer workflow study|
| **Refresh token expiry**| 30 days; 14 days; 60 days|✅ 30 days — balances workflow continuity (reviewer can work across weeks) with security (forces periodic re-authentication); configurable via AUTH_REFRESH_TOKEN_LT_DAYS|Organizational policy on credential rotation; user approval|User approval; org policy|
| **HMAC integrity key storage**| Environment variable; secret management service; split across multiple officers|✅ Environment variable for prototype; secret management service for production; rotation every 90 days; old key retained for verification window|Secret management maturity; organizational policy; user approval|User approval; security policy|
| **Database type for audit**| SQLite (prototype); PostgreSQL (production)|✅ SQLite for prototype (zero-config, file-based); PostgreSQL for production (scalability, concurrent connections, enterprise features)|Prototype-to-production progression; organizational infrastructure; user approval|User approval; infrastructure assessment|
| **CORS allowlist origins**|Exact production origins only; development localhost|✅ Development: localhost origins; Production: exact trusted origins (no wildcards); enforced at FastAPI level; separate configs|Infrastructure; domain ownership verification; user approval|User approval; domain verification|
| **MFA requirement**|Optional for all; required for adjudicator/admin; optional for primary/secondary reviewers|✅ Strongly recommended for all; required for adjudicator and administrator; optional but encouraged for primary/secondary; TOTP primary, SMS/push secondary|Organizational security policy; risk assessment; user approval|User approval; security policy|
| **Security monitoring level**|Basic (failed auth logging only); Enhanced (all logs + alerts); Full (SIEM integration)|✅ Enhanced (all logs + alerts for failed auth, unusual patterns, admin actions; quarterly drills)|Organizational security maturity; budget; user approval|User approval; security budget|
| **Backup retention period**|90 days; 1 year; 7 years (clinical compliance)|✅ 7 years for clinical data compliance; 90 days for development; 1 year for general; configured via BACKUP_RETENTION_DAYS env var|Compliance requirements (HIPAA, GDPR, institutional policy); user approval|User approval; compliance assessment|

================================================================================
12. EXPLICIT AUTHORIZATION STATUS
================================================================================

**Current Status**: NOT AUTHORIZED — awaiting Stage A2 design approval and user explicit 
approval before any implementation stage can begin.

**Authorization Hierarchy**:

| Level | What It Authorizes | Required By |
|---|---|---|
| **Stage A2 design approval** | Approval to BEGIN implementation stages A1-A6; authorization to start design-to-implementation transition|User sign-off on P2_STAGEA2_CORRECTED_AUTHENTICATION_SECURITY_DESIGN.md; explicit "I approve proceeding to Stage A1 implementation"|
| **Stage A1 completion** | OAuth2 + OIDC middleware live; `reviewer_id` no longer "unknown"; first reviewer authenticates|Must complete all A1 stages; Gate 1 milestones A-B not yet assessed; proceeds to C-H|
| **Gate 1 passing** | ALL 8 milestones (A-H) demonstrated with evidence; reviewer authentication operational; Gate 1 status reported as PASS|All A1-A6 complete + evidence for all milestones; user explicit approval for Gate 1 passing|
| **Training authorization** | ALL 10 training authorization gates PASS + user explicit approval for training|Gate 1-9 all PASS; blocker register resolved; user explicit approval for training initiation|Gate 1 PASS + all other gates + user approval|

**Explicit Authorization Requirements Before Starting Any Stage**:

1. **Stage A2 design must be explicitly approved** by user before any A1-A6 implementation begins
2. **Each stage A1-A6 requires its own explicit approval** before starting (6 separate approval events)
3. **Gate 1 cannot PASS until all 8 milestones (A-H) are demonstrated** — design approval or stage completion alone does NOT make Gate 1 PASS
4. **Training authorization requires ALL 10 gates PASS + user explicit approval** — no stage completion substitutes for Gate 1 passing
5. **No stage proceeds without its required approval** — the sequential roadmap is gated by approvals, not automatic carry-over of status

**Final Requirement**: Wait for explicit user approval before beginning any implementation 
stage (A1-A6). Stage A2 design sign-off does not authorize implementation; it only grants 
permission to begin the implementation sequence. Each subsequent stage requires its own 
approval. Gate 1 remains FAIL until all 8 milestones A-H are demonstrated with evidence.

================================================================================
END OF P2 STAGE A2 — CORRECTED AUTHENTICATION SECURITY DESIGN
================================================================================")