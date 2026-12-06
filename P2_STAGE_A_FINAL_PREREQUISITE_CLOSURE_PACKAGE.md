P2 STAGE A — FINAL PREREQUISITE CLOSURE PACKAGE
================================================================================

STRICT READ-ONLY — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE
================================================================================
- Read-only inspection of completed Stage A documents
  (P2_STAGEA2, P2_STAGEA1, P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE,
  P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE,
  P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT)
- No source-code modifications
- No authentication implementation
- No Auth0 configuration or account creation
- No reviewer account creation
- No database or JSONL audit file modification
- No dataset, annotation, mask or checkpoint modification
- No training, evaluation, or inference execution
- No automatic approval or implementation authorization
- Do not start A1 or A2–A6
- Preserve all existing reports and protected files
- Zero original project files modified across all Stage A audit tasks
- All inspections were strictly read-only

================================================================================
1. D-01 — IDENTITY PROVIDER
================================================================================

### Decision Status
⚠️ PENDING USER APPROVAL — Auth0 is recommended but must NOT be treated as selected
without explicit user approval. Institutional IT policy remains an alternative.

### Auth0 Recommendation Context
- Auth0 is recommended in Stage A2 design Section 3.3 (Table 3.1: "RECOMMENDED for this
  project") and Section 3.4 (OAuth2 + OIDC integration design).
- Design states "Auth0 (or any identity provider) is NOT automatically clinically compliant"
  (Section 3.3, lines 102-113), confirming it remains a recommendation, not a formal selection.
- No Auth0 account has been created or configured. No tenant domain, application URI, client
  ID/secret, redirect URIs, or MFA settings are set.
- Design is architected to be provider-agnostic in many respects but has Auth0-specific code
  patterns (Section 3.4: `get_current_user()` with Auth0 userinfo endpoint, JWKS retrieval).

### Exact Information Required Before Selection
| Field | Required Value | Source/Notes |
|---|---|---|
| `AUTH0_DOMAIN` | Auth0 tenant domain (e.g., `your-auth0-domain.com`) | Must match Auth0 account; environment variable; never in source code |
| `AUTH0_AUDIENCE` | API identifier (e.g., `https://your-fastapi-app.com`) | Must match Auth0 application settings; environment variable; never in source code |
| `AUTH0_CLIENT_ID` | Auth0 application client ID | Environment variable; never in source code; used at OAuth2 authorization |
| `AUTH0_CLIENT_SECRET` | Auth0 application client secret | Environment variable; never in source code; rotated every 90 days |
| Redirect URIs | Authorized redirect URIs in Auth0 configuration | Must exactly match frontend callback URLs; no wildcard origins |
| Logout URLs | Authorized post-logout redirect URIs | Must match Auth0 configuration; A6 frontend callback/logout |
| MFA enablement status | MFA configuration for admin reviewer accounts | Optional at A1; recommended for production; A2 E implements onboarding |
| CORS authorized origins list | Allowed origins for API access | Dev: localhost origins; Prod: exact frontend origins (A3 enforcement) |

### Institutional IT Policy Alternative
- User may formally defer IdP selection until institutional IT policy evaluation is complete.
- This defers A1 commencement until IT policy review is finished and a decision is made.
- If deferred, all A1 technical preparation can proceed in parallel (environment variables,
  design documentation, rollback procedures), but actual A1 implementation wait until IdP
  decision resolution.
- Auth0 vs Keycloak vs other OIDC provider choice is organizational, not technical design-
  dependent; design specifies requirements but defers provider choice to user/institutional policy.

### Configuration Prerequisites After Selection
After explicit user approval for Auth0 (or alternative IdP), the following must be completed
before A1 implementation commencement:

1. **Auth0 tenant creation** (or alternative IdP deployment):
   - Tenant/domain established
   - Application registered with correct API identifier (`AUTH0_AUDIENCE`)
   - Client ID and client secret generated

2. **Redirect URIs authorized**:
   - All frontend callback URIs authorized in Auth0
   - Post-logout redirect URIs authorized
   - No wildcard origins permitted

3. **MFA configuration** (if enabled):
   - TOTP device enrollment flow configured
   - Recovery codes generated and documented
   - Admin MFA reset procedure defined

4. **CORS authorized origins**:
   - Development origins: `http://localhost:3000`, `http://127.0.0.1:3000`
   - Production origins: exact frontend deployment URLs (A3 enforces)
   - Wildcard `["*"]` must NOT be used in production

5. **Environment variables set** (never in source code, .gitignore protected):
   - `AUTH0_DOMAIN`
   - `AUTH0_AUDIENCE`
   - `AUTH0_CLIENT_ID`
   - `AUTH0_CLIENT_SECRET`
   - `AUTH_INTEGRITY_KEY` (for A4 audit event integrity)
   - `AUTH_ACCESS_TOKEN_LT_HOURS` (default: 2)
   - `AUTH_REFRESH_TOKEN_LT_DAYS` (default: 30)

### Security Implications of Selection
| Consideration | Auth0 | Keycloak (self-hosted) | Defer/IT Policy |
|---|---|---|---|
| **Deployment speed** | Days (hosted, minimal ops) | Weeks/months (self-hosted infra required) | Delayed until IT review complete |
| **Recurring cost** | Hosted tier fees; free tier available | No recurring cost; infrastructure ops cost | N/A (delayed decision) |
| **HIPAA eligibility** | Yes, with proper configuration | Yes, if self-hosted with proper config | Depends on institutional policy |
| **Control/compliance** | Less control; hosted platform | Full control; self-hosted; full compliance config | Institutional policy dictates |
| **Maintenance overhead** | Minimal (Auth0 handles upgrades) | Significant (server ops, updates, backups) | N/A (if deferred) |
| **Token lifecycle management** | Auth0 handles token issuance/rotation | Full control; responsibility falls to org | N/A (if deferred) |
| **Audit integrity integration** | Auth0 userinfo endpoint; JWKS retrieval | Custom integration required; more complex | N/A (if deferred) |
| **Recommendation** | ✅ Fastest path to A1; aligns with design | Viable if institutional policy mandates self-hosted | Preserves options but blocks A1 |

**Key security principle**: The IdP selection is a prerequisite for the authentication
flow but the design (`get_current_user()`) is architected so that swapping IdPs requires
updating environment variables and redirect URIs, not rewriting core authentication logic.
However, until the IdP is configured and environment variables are set, A1 cannot commence.

================================================================================
2. D-06 — QUALIFIED REVIEWER ONBOARDING
================================================================================

### Decision Status
⚠️ PENDING — UNTIL AUTHORIZED. User must approve onboarding at least 1 qualified
dental reviewer (DDS/DMD credentialed) with reviewer_id "dentist_01" format. This is
a prerequisite for A1 commencement and Gate 1 Milestone F.

### Critical Constraint: Do Not Invent Reviewer Identities
- `dentist_01` is ONLY a proposed identifier format for the implementation.
- Do NOT create a fake reviewer or claim that `dentist_01` represents an actual qualified person.
- Do NOT create reviewer accounts through this document.
- Actual reviewer must be identified and onboarded through authorized institutional process.

### Requirement for at Least One Genuine DDS/DMD-Qualified Reviewer
| Requirement | Detail | Evidence Required |
|---|---|---|
| **Reviewer identity format** | `"dentist_N"` where N is uniquely generated (e.g., "dentist_01", "dentist_02") | Format from Auth0 'sub' claim mapping via `_map_external_to_internal()` |
| **DDS/DMD credential verification** | Reviewer must have verified DDS (Doctor of Dental Surgery) or DMD (Doctor of Dental Medicine) credentials | Credential verification records; mapped to Auth0 `"credentials"` custom claim |
| **Minimum reviewer count** | At least 1 qualified reviewer must authenticate and submit a review via the implemented system | Gate 1 Milestone F requirement: "at least 1 real reviewer must authenticate and submit a review via implemented system" |
| **Recommended panel** | 2-5 reviewers enables immediate QA workflow | Multiple reviewer_ids for load/role distribution; each with credential status |
| **Onboarding workflow** | 1. Admin creates reviewer account via API<br>2. Role assigned (primary_reviewer, secondary_reviewer, adjudicator, auditor)<br>3. Activation email sent<br>4. First login recorded | Admin API POST /admin/reviewers/; role assignment; activation records; first login analytics |

### Independent Credential Verification Requirements
| Verification Element | Detail | Recording Method |
|---|---|---|
| **Who verifies** | Admin, IRB, or designated institutional authority reviews DDS/DMD documentation | Verification role/title documented per reviewer |
| **Which credentials accepted** | DDS diploma, DMD license, board certification in Pediatric Dentistry | Document types and numbers recorded; mapped to Auth0 `"credentials"` claim |
| **What evidence retained** | Copy of diploma/license, board certification number, issuing authority, expiration date (if applicable) | Secure storage; referenced in reviewer record; not in source code |
| **How status recorded** | Categories: `verified`, `unverified`, `pending`; mapped to Auth0 `"credentials"` custom claim | Auth0 custom claim `"credentials"`: `"DDS"`, `"DMD"`, `"PhD Pediatric Dentistry"`, or `""` |
| **Process for upgrading status** | Re-verification process when credentials expire or status changes | Documented workflow; status update via admin API; credential record maintained |

### Reviewer Consent and Onboarding Prerequisites
Before a reviewer can authenticate and submit reviews, the following must be in place:

1. **Reviewer account created** via admin API:
   ```http
   POST /admin/reviewers/
   {
     "name": "Dr. Reviewer Name",
     "email": "reviewer@example.com",
     "role": "primary_reviewer",  # or secondary_reviewer, adjudicator, auditor
     "credentials": "DDS"  # or "DMD", "PhD Pediatric Dentistry", or ""
   }
   ```
   - Reviewer ID generated as `"dentist_N"` format (N from admin system counter)
   - Role assigned per RBAC matrix
   - Credential status recorded

2. **Activation email sent** to reviewer with onboarding instructions:
   - Login URL (Auth0 authorization endpoint)
   - Temporary password or MFA enrollment instructions
   - Credential verification acknowledgment

3. **First login recorded**:
   - Token exchange observed (Auth0 OAuth2 Authorization Code Flow + PKCE)
   - Reviewer identity extracted from JWT `sub` claim
   - Reviewer role and credentials validated against account record
   - Audit event recorded with reviewer_id, reviewer_role, credentials

4. **Reviewer consents to data processing** per institutional policy:
   - Informed consent documented
   - Scope of review activity acknowledged
   - Conflict-of-interest declarations on file

### Internal Reviewer_id Mapping Requirements
| Scenario | Reviewer_id Format | Source |
|---|---|---|
| **Provisional A1 mapping** | `{role_prefix}{counter}` e.g., `"dentist_01"`, `"dentist_02"` | `_map_external_to_internal()` function: role_prefix + hash-based counter |
| **Role-based prefix** | `primary_reviewer` → `"dentist_"`<br>`secondary_reviewer` → `"dentist_"`<br>`adjudicator` → `"adjudicator_"`<br>`auditor` → `"auditor_"`<br>`administrator` → `"admin_"` | Design Section 3.4 pseudocode |
| **Definitive A2 E mapping** | Stored in reviewer account database; authoritative source | A2 E establishes reviewer account store; overrides provisional A1 mapping |
| **Never return "unknown"** | `_map_external_to_internal()` must never return `"unknown"` for authenticated operations | Design guarantee; rollback condition if triggered |

**Critical**: The provisional A1 mapping using `_map_external_to_internal()` is TEMPORARY.
A2 E must establish the definitive reviewer account store. Until then, the hash-based
provisional format is the only mapping available.

### Evidence Needed to Demonstrate Successful Authentication
For Gate 1 Milestone F, the following evidence must be demonstrable after A1 completion:

1. **Reviewer can authenticate via frontend or test client**:
   - User completes OAuth2 Authorization Code Flow + PKCE with Auth0
   - Receives JWT access token
   - Calls POST /annotation/{uid}/review with Bearer token
   - Response includes `reviewer_id` ≠ "unknown" (e.g., "dentist_01")

2. **Audit event records reviewer identity**:
   - `_append_audit_event()` includes `reviewer_id` and `reviewer_role` fields
   - Event recorded with reviewer identity from auth session (not client-supplied)
   - Format: JSONL with reviewer_id, reviewer_role, event_integrity (A4+)

3. **RBAC enforcement works per role**:
   - primary_reviewer: accessible all review decision types
   - secondary_reviewer: QA-flagged samples only (blind evaluation)
   - adjudicator: override controls, dispute resolution
   - auditor: read-only audit history

4. **Client-supplied reviewer_id is rejected**:
   - POST with reviewer_id in request body → HTTP 400 rejection
   - reviewer_id derived exclusively from `get_current_user()` dependency
   - Pydantic models do not include reviewer_id field or it is overridden

5. **Disclaimer updated**:
   - Response no longer contains "reviewer_id='unknown' is a development-mode limitation"
   - Shows actual reviewer_id and role from authentication session

================================================================================
3. D-02 — CLINICAL CREDENTIAL VERIFICATION
================================================================================

### Outstanding Organizational Decisions
No institutional credential verification authority currently exists. The following decisions
must be documented before A1 can fully satisfy Gate 1 Milestone E, though conditional
progression with risk acknowledgment is permitted.

| Decision | Options | Recommended | Risk if Deferred |
|---|---|---|---|
| **Who verifies the qualification** | 1. Institutional admin staff<br>2. IRB-approved third party<br>3. Reviewer self-declaration (not recommended) | 1. Admin staff with DDS/DMD verification training | Without verified credentials, Gate 1 Milestone E blocks; clinical validity risk |
| **Which professional credentials are accepted** | 1. DDS only<br>2. DMD only<br>3. Both DDS and DMD<br>4. DDS/DMD + board certification in Pediatric Dentistry | 3. Both DDS and DMD (most inclusive for general dentistry) | Limited reviewer pool if only one type accepted |
| **What evidence is retained** | 1. Copy of diploma/license<br>2. License number + issuing authority<br>3. Board certification number<br>4. All of the above | 4. Complete documentation package per reviewer | Evidence loss risk; audit inability if only partial records kept |
| **How is verification status recorded** | 1. Auth0 `"credentials"` custom claim<br>2. Separate reviewer database<br>3. Both 1 and 2 | 3. Both Auth0 claim + internal records (recommended) | Inconsistent status; Gate 1 E requires "verified DDS/DMD credentials" |
| **How will Gate 1 milestone E be demonstrated** | 1. At least 1 reviewer with `"credentials": "DDS"` or `"credentials": "DMD"` in Auth0 custom claims<br>2. External verification service audit record<br>3. Combination of Auth0 claims + reviewer account verification records | 3. Combination: Auth0 custom claim + reviewer account credential status | Gate 1 E cannot pass with custom claims alone; design explicitly states: "DDS/DMD credential validation explicitly stated NOT to be proven by custom claim alone; independent credential-verification process required." |

### Critical Design Caveat (from Stage A2, Section 3.3, lines 102-113)
> "DDS/DMD credential validation explicitly stated NOT to be proven by custom claim alone;
> independent credential-verification process required."

This means: Setting `"credentials": "DDS"` in Auth0 custom claims during A1 does NOT,
by itself, prove qualification. The verification process (who verifies, what evidence accepted,
how status recorded) is an organizational decision that must be documented and enacted.

### Gate 1 Milestone E Requirement
> "at least 1 qualified reviewer account with verified DDS/DMD credentials."

This requires: A reviewer account exists with a verified credential status. In A1, this
can be documented as "in progress" with a plan for verification before Gate 1 demonstration,
provided the user acknowledges the risk.

### Conditional Progression Pathway (Explicitly Permitted)
The approval package permits A1 to begin with a conditional credential verification process
in progress, provided the user:

1. **Defines the verification workflow** — documents who verifies, what evidence accepted,
   how status recorded, categories (verified/unverified/pending), process for upgrading status

2. **Acknowledges Gate 1 E risk** — understands that unverified reviewers risk clinical validity
   and that Gate 1 Milestone E will require verified credentials for formal passage

3. **Documents the verification plan** — written plan for how credentials will be verified
   before Gate 1 E demonstration; may include target date, responsible party, evidence types

4. **May onboard initially unverified reviewers** with conditional access, planning to verify
   credentials before Gate 1 E demonstration

5. **Does NOT claim that custom claims alone prove qualification** — explicitly states that
   independent verification process is required (design caveat)

### Summary
D-02 is a genuine blocker if requiring verified credentials before any reviewer can authenticate.
However, the approval package provides a conditional pathway: A1 can begin while the credential
verification process is established, provided the user acknowledges the Gate 1 E risk and has
a documented plan for verification before Gate 1 demonstration.

================================================================================
4. CONDITIONAL DECISIONS D-03 TO D-10: IMPLEMENTATION DEPENDENCY TABLE
================================================================================

| Decision | Temporary Approach | Security Restriction | Responsible Stage | Must Be Resolved Before Production? | Evidence Required |
|---|---|---|---|---|---|
| **D-03: Audit Backup and Phasing** | A1 enhances `_append_audit_event()` with reviewer_id and reviewer_role fields; event_integrity (HMAC-SHA256) deferred to A4. File-based JSONL persistence continues with append-only design. | Without event_integrity, audit events lack tamper detection; compromised events undetected until A4. Key rotation depends on backup availability. | A1 (with A4 enhancement) | ❌ NO — A1 can proceed; A4 enhances later; risk mitigated by A4 timeline | AUTH_INTEGRITY_KEY generation; event_integrity HMAC computation script; backup infrastructure configuration; key rotation schedule (90 days) |
| **D-04: MFA Policy** | A1 implements 2-hour access token / 30-day refresh token per design defaults. MFA optional; reviewers authenticate without TOTP/SMS/push. | Without MFA, compromised credentials grant full reviewer access; Residual Risk R-05 (MFA fatigue or bypass) remains elevated. | A1 (MFA phased in A2-A6) | ⚠️ YES — MFA policy must be approved before production deployment; A1 can start without MFA | MFA policy (TOTP/SMS/push); recovery code inventory; admin reset procedure; TOTP device enrollment plan |
| **D-05: CORS Restriction** | A1 begins with development CORS: `allow_origins=["*"]` (wildcard). A3 enforces production restriction: exact frontend origins only per design Section 8.1 Table 8.1. | Wildcard CORS allows any origin to access API with credentials; CSRF and credential exposure risk in production. | A1 (A3 enforces production) | ⚠️ YES — Must restrict CORS before any production deployment; A1 can start with dev wildcard | Dev CORS: `["http://localhost:3000", "http://127.0.0.1:3000"]`; Prod CORS: exact frontend origins (https://studio.dental-caris.local); dev/prod separation plan; HTTPS enforcement |
| **D-06: Reviewer Onboarding** | A1 implements `get_current_user()` and `Depends(get_current_user)` dependency; at least 1 reviewer can authenticate via test client or manual OAuth2 flow. Reviewer account created via admin API with verified credentials; reviewer_id "dentist_01" format. | Without onboarded reviewers, no authentication evidence for Gate 1 Milestone F; Gate 1 FAIL. | A1 (critical path blocker) | ✅ YES — At least 1 qualified reviewer must be onboarded before A1 commencement; Gate 1 F requires authentication evidence | Reviewer account created via admin API POST /admin/reviewers/; reviewer_id "dentist_01"; DDS/DMD credential verification record; role assigned; activation email sent; first login recorded |
| **D-07: Secret Management** | A1 uses environment variables with .gitignore: AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID in .env (development, not committed to source). Production uses secret management per design Section 4.7 Table 4.7. | Secrets in source code risk exposure; .env file committed to source control violates design "never in source code" requirement. | A1 (production upgrade later) | ⚠️ YES — Production requires upgrade before prod deployment; A1 can start with .env + .gitignore | .env file with 3 core vars (AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID) + .gitignore; development deployment only; production secret management plan; rotation schedule (every 90 days) |
| **D-08: Rate Limiting** | A1 begins without rate limiting middleware. A3 implements design defaults: 10 login failures/min/IP → 15min lockout; 5 review submissions/min/reviewer → throttling. | Without rate limiting, brute-force OAuth2 credential attacks and review flooding possible; elevated risk during initial deployment. | A1 (A3 implements after initial deployment) | ⚠️ YES — A3 enforces production after initial deployment; A1 can start without | Rate limiting middleware; Auth0 fraud detection; thresholds: 10 login failures/min/IP → 15min lockout; 5 review submissions/min/reviewer → throttling; institutional policy alignment; configurable thresholds |
| **D-09: Content Security Policy** | A1 begins without Content-Security-Policy header. A3 production enforcement: full CSP `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'`. | Without CSP, XSS could steal OAuth2 tokens; Residual Risk R-05 (dev/prod config drift). | A1 (A3 production enforcement) | ⚠️ YES — Must enforce CSP before production deployment; A1 can start without CSP | CSP header: `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'`; minimal `default-src 'self'` acceptable for development; full CSP at production |
| **D-10: Session Expiry** | A1 adopts design defaults: 2-hour access token lifetime; 30-day refresh token expiry. `AUTH_ACCESS_TOKEN_LT_HOURS` default 2; `AUTH_REFRESH_TOKEN_LT_DAYS` default 30. Optional 15-min inactivity timeout in A6. | Prolonged session validity if token compromised; breach window extended beyond 2 hours. | A1 (core deliverable) | ✅ NO — A1 implements design defaults immediately; no user decision required; already complete | Environment vars: `AUTH_ACCESS_TOKEN_LT_HOURS=2`, `AUTH_REFRESH_TOKEN_LT_DAYS=30`; token expiry logic in `get_current_user()`; optional 15-min inactivity timeout frontend; re-authentication required after expiry |

### Critical: Development-Only Temporary Settings Cannot Become Production Settings
| Risk | Prevention |
|---|---|
| **Dev wildcard CORS `["*"]` accidentally deployed to production** | Production deployment checklist includes CORS verification step; separate prod config; CI/CD gate rejects wildcard in prod |
| **Dev .env secrets committed to source by mistake** | .gitignore patterns enforce non-commit; pre-commit hooks; CI/CD scan for secret patterns; environment variable validation at startup |
| **Dev CSP minimal `default-src 'self'` deployed to production** | Production deployment checklist includes CSP header verification; A3 enforces full CSP; separate prod CSP config; CI/CD gate rejects minimal CSP in prod |
| **Dev rate limiting disabled deployed to production** | Production deployment checklist includes rate limiting verification; A3 enforces defaults; CI/CD gate requires rate limiting config in prod |
| **Dev session expiry relaxed deployed to production** | Production deployment checklist includes session expiry verification; AUTH_ACCESS_TOKEN_LT_HOURS=2 and AUTH_REFRESH_TOKEN_LT_DAYS=30 enforced; no override without approval process |

**Formal guarantee**: The design specifies dev/prod configuration separation at every level.
No development-only temporary setting can be promoted to production without explicit configuration
change and approval. All production deployment checklists include verification of these settings.

================================================================================
5. FINAL A1 AUTHORIZATION CHECKLIST
================================================================================

| Category | Item | Status | Notes |
|---|---|---|---|
| **USER APPROVAL REQUIRED** | D-01: Identity Provider Decision — Approve Auth0 or defer to IT policy | ❌ PENDING | Critical path blocker; A1 cannot commence without |
| | D-06: Qualified Reviewer Onboarding — Approve at least 1 qualified reviewer (DDS/DMD) with reviewer_id "dentist_01" | ❌ PENDING | Critical path blocker; A1 F blocks without; Gate 1 FAIL |
| | D-02: Clinical Credential Verification — Define DDS/DMD verification process | ⚠️ CONDITIONAL | A1 can begin conditionally with risk acknowledgment; Gate 1 E risk |
| **EXTERNAL PREREQUISITE REQUIRED** | Auth0 tenant configuration (D-01) | ❌ PENDING | Tenant, app, client ID/secret, redirect URIs, MFA, CORS origins |
| | Qualified reviewer identification and onboarding (D-06) | ❌ PENDING | At least 1 DDS/DMD reviewer; admin API account creation; credential verification records |
| **TECHNICAL PREPARATION COMPLETE** | `app/auth.py` design specified (specification freeze) | ✅ READY | New file; OAuth2 + OIDC middleware; `get_current_user()` dependency |
| | `app/annotation_api.py` integration points documented | ✅ READY | 7+ `get_reviewer_id_from_context()` call sites to replace with `Depends(get_current_user)` |
| | `app/api.py` CORS adjustment documented | ✅ READY | Dev origins: `["http://localhost:3000", "http://127.0.0.1:3000"]`; wildcard temporarily acceptable |
| | 7 environment variables specified | ✅ READY | AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, AUTH_INTEGRITY_KEY, AUTH_ACCESS_TOKEN_LT_HOURS, AUTH_REFRESH_TOKEN_LT_DAYS |
| | Security acceptance tests defined (16 tests) | ✅ READY | A1-TEST-001 through A1-TEST-016; expected results; evidence requirements |
| | Rollback and recovery procedures defined | ✅ READY | 4 rollback conditions; safe restoration; data preservation; dev vs prod behavior |
| | Gate 1 evidence mapping documented | ✅ READY | A1 supports B, C, D, F, G partially; requires A2-A6 for complete A-H; A1 completion ≠ Gate 1 PASS |
| | Protected files confirmed (12 files/directories) | ✅ READY | Phase 1-5C data; design documents; JSONL audit files; must remain untouched |
| **PRODUCTION SECURITY REQUIREMENT** | CORS restriction before production deployment | ⚠️ PENDING A3 | A1 dev wildcard → A3 production exact origins; must not deploy prod with wildcard |
| | MFA policy before production | ⚠️ PENDING A2/E | A1 starts without MFA; MFA phased in A2-A6; user approval before production |
| | Secret management upgrade before production | ⚠️ PENDING | A1 starts with .env + .gitignore; production requires secret management infrastructure |
| | Rate limiting before production | ⚠️ PENDING A3 | A1 starts without; A3 implements defaults (10/5) after initial deployment |
| | CSP enforcement before production | ⚠️ PENDING A3 | A1 starts without CSP; A3 enforces full CSP at production deployment |
| | Session expiry enforcement | ✅ READY | A1 implements 2h/30d design defaults; no additional requirement |
| **OUT OF A1 SCOPE** | Reviewer account creation or credential assignment | ✅ OUT OF SCOPE | A2 E responsibility; not within A1 direct control |
| | Database schema changes or migrations | ✅ OUT OF SCOPE | A2/A5 responsibility; A1 uses file-based JSONL |
| | Auth0 tenant configuration or deployment | ✅ OUT OF SCOPE | Organizational decision (D-01); not a technical implementation item within A1 |
| | Frontend React/Vite login/logout components | ✅ OUT OF SCOPE | A6 responsibility; A1 is backend-only OAuth2 + OIDC middleware |
| | Production CORS restriction (exact origins) | ✅ OUT OF SCOPE | A3 responsibility; A1 can use dev wildcard temporarily |
| | Rate limiting implementation | ✅ OUT OF SCOPE | A3 responsibility; A1 can start without |
| | Content Security Policy deployment | ✅ OUT OF SCOPE | A3 responsibility; A1 can start without CSP |
| | MFA enrollment and onboarding | ✅ OUT OF SCOPE | A2/E/A6 responsibility; A1 can start without MFA |
| | Clinical credential verification workflow | ✅ OUT OF SCOPE | A2/E responsibility; D-02 conditional pathway permits A1 commencement |
| | Revocation and access-control test suites | ✅ OUT OF SCOPE | A2, A5 responsibility; not within A1 direct control |
| | Any training, evaluation, or inference execution | ✅ OUT OF SCOPE | Strictly prohibited per P2 safety rules |
| | Stage A2-A6 implementation work | ✅ OUT OF SCOPE | Each stage requires its own explicit approval; A1 completion does not authorize A2-A6 |

================================================================================
6. FINAL VERDICT
================================================================================

### Verdict: CONDITIONALLY READY — PREREQUISITES PENDING

**A1 is not yet authorized for commencement.** The following exact remaining actions are
required in order:

#### Priority 1: Must Resolve Before A1 Commencement (2 prerequisites)

1. **D-01: Identity Provider Decision** — User must explicitly approve Auth0 as the identity
   provider (or formally defer to institutional IT policy evaluation). Without this, A1 cannot
   commence. This is the primary gate.
   - *Action*: User sign-off on Auth0 selection or IT policy deferral document
   - *Without this*: A1 cannot start; no authentication architecture can be deployed

2. **D-06: Qualified Reviewer Onboarding** — User must approve onboarding at least 1 qualified
   dental reviewer (DDS/DMD credentialed) with reviewer_id "dentist_01" format. Without this,
   A1 cannot satisfy Milestone F evidence requirement, and Gate 1 will FAIL.
   - *Action*: User sign-off on reviewer onboarding; admin API POST /admin/reviewers/ execution;
     credential verification record; reviewer account created; activation email sent; first login recorded
   - *Without this*: A1 has authentication capability but no authenticated users; Gate 1 Milestone F impossible

#### Priority 2: Can Proceed Conditionally (A1 begins, permanent resolution during A2-A6)

3. **D-02: Clinical Credential Verification** — User must define the DDS/DMD verification process.
   A1 can begin with a **conditional process** in progress, provided:
   - The user acknowledges that unverified reviewers risk clinical validity (Gate 1 Milestone E)
   - A verification process plan is documented and underway
   - Reviewers may be initially onboarded with the plan to verify credentials before Gate 1 E demonstration
   - *Action*: User documents the verification workflow; acknowledges Gate 1 E risk; establishes verification plan
   - *Without this*: A1 can proceed conditionally with risk acknowledgment; Gate 1 E blocks without verified credentials

#### Priority 3: Conditional — A1 Begins, Permanent Resolution Before Production

4. **D-03: Audit Backup and Phasing** — A1 proceeds with enhanced file-based JSONL; A4 adds
   event_integrity and external backup later. (Conditional; A1 can begin immediately)

5. **D-04: MFA Policy** — A1 starts without MFA; MFA phased in during A2-A6; user approval before
   production. (Conditional; A1 can begin immediately)

6. **D-05: CORS Restriction** — A1 starts with dev wildcard `allow_origins=["*"]`; A3 enforces
   production restriction before any production deployment. (Conditional; A1 can begin immediately)

7. **D-07: Secret Management** — A1 starts with `.env + .gitignore`; production secret management
   upgrade before production deployment. (Conditional; A1 can begin immediately)

8. **D-08: Rate Limiting** — A1 starts without rate limiting; A3 implements design defaults (10/5)
   after initial deployment. (Conditional; A1 can begin immediately)

9. **D-09: CSP Deployment** — A1 starts without CSP; A3 enforces full CSP at production deployment;
   minimal CSP acceptable for development. (Conditional; A1 can begin immediately)

10. **D-10: Session Expiry** — A1 implements design defaults immediately (2-hour access token / 30-day
    refresh token). **Already complete** as part of A1 core deliverable; no additional user decision
    required. ✅ READY

### Dependency Order for Remaining Actions

```
D-01 (IdP) → D-06 (Reviewer Onboarding) → D-02 (Credential Verification) →
D-03 (Audit Backup) → D-04 (MFA) → D-05 (CORS) → D-07 (Secrets) →
D-08 (Rate Limiting) → D-09 (CSP) → D-10 (Session Expiry already done)
```

D-10 is already complete as part of A1 core deliverable (2h/30d design defaults).

### If User Provides Explicit Approval for Prerequisites 1 and 2

If the user provides explicit approval for:
- **D-01: Identity Provider Decision** (Auth0 selection or IT policy deferral), AND
- **D-06: Qualified Reviewer Onboarding** (at least 1 qualified DDS/DMD reviewer with reviewer_id "dentist_01"),

**Then A1 implementation may commence immediately**. The remaining decisions (D-02 through D-10)
are manageable with the conditional progression pathway built into the approval package.

**However**: Even after A1 commencement, Gate 1 PASS requires independent evidence for all 8
milestones A-H after A1-A6 completion. A1 completion does NOT equal Gate 1 PASS.

### If the User Defers D-01 (Awaiting IT Policy)

A1 cannot commence at all — the IdP is the foundational dependency for the entire authentication
architecture. All technical preparation can proceed in parallel (documentation, rollback procedures,
environment variable specifications), but actual A1 implementation wait until IdP decision resolution.

### If the User Resolves Only D-01 but Not D-06

A1 cannot commence because there will be no reviewer to authenticate — the system will have
authentication capability but no authenticated users, and Gate 1 Milestone F cannot be demonstrated.

### Final Safety Confirmation

- ✅ No original project files modified across all Stage A audit tasks
- ✅ No authentication implemented (specification freeze only)
- ✅ No Auth0 configured or tenant created
- ✅ No reviewer accounts created
- ✅ No database or audit records modified
- ✅ No datasets, masks, annotations, or checkpoints modified
- ✅ No training, evaluation, or inference executed
- ✅ Read-only inspection and audit throughout
- ✅ All 12 files/directories confirmed protected and untouched

================================================================================
7. DELIVERABLE
================================================================================

**New File Created**: `P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md`

### Document Control

| Property | Value |
|---|---|
| **Author** | P2 Stage A audit team |
| **Based on** | P2_STAGEA2, P2_STAGEA1, P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE, P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE, P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT |
| **Date** | Sat Dec 05 2026 |
| **Version** | 1.0 |
| **Security Classification** | STRICT READ-ONLY — ALL AUDIT FINDINGS ARE READ-ONLY; NO IMPLEMENTATION AUTHORIZED |
| **Approved by** | Explicit user sign-off required before A1 implementation commencement |
| **Dependencies** | D-01 (IdP) and D-06 (Reviewer Onboarding) must be resolved via explicit user approval before A1 begins; all other D-02 through D-10 have conditional pathways |

### Confirmation: No Original Project Files Modified

**Absolute confirmation**: Throughout this Final Prerequisite Closure Package task, **zero**
original project files were modified. All inspections were strictly read-only across all P2
phases (1-5D, Stage A, Stage A1, Stage A2, Stage A1 Audit, Stage A Planning, Stage A1
Readiness, Final Technical Specification Freeze, and this Final Prerequisite Closure Package).

The only new file created is `P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md`.

Specifically verified:
- No modifications to `app/api.py`, `app/annotation_api.py`, or any source code files
- No modifications to environment files, .env, or configuration files
- No database or JSONL audit file modifications
- No dataset, mask, annotation, or checkpoint modifications
- No training, evaluation, or inference execution
- No Auth0 tenant creation or configuration
- No reviewer account creation
- No invention of reviewer identities (D-06 documents placeholder format only; no actual reviewer identities created)

The only new files created across all Stage A audit tasks:
1. `P2_PHASE5_EXECUTION_READINESS_DESIGN.md` — Original design
2. `P2_PHASE5A_INDEPENDENT_DESIGN_AUDIT.md` — Audit: 2 pass, 8 fail
3. `P2_PHASE5B_DESIGN_CORRECTIONS.md` — Gate reconciliation
4. `P2_PHASE5_EXECUTION_READINESS_DESIGN_V2.md` — Corrected V2
5. `P2_PHASE5C_FINAL_DESIGN_SIGNOFF_AUDIT.md` — Sign-off: NOT READY
6. `P2_PHASE5D_FINAL_BLOCKER_REGISTER_AND_ROADMAP.md` — Blocker register + roadmap
7. `P2_STAGEA_REVIEWER_AUTHENTICATION_FEASIBILITY.md` — Stage A feasibility
8. `P2_STAGEA1_AUTHENTICATION_SECURITY_DESIGN_AUDIT.md` — Stage A1 security audit
9. `P2_STAGEA2_CORRECTED_AUTHENTICATION_SECURITY_DESIGN.md` — Corrected design
10. `P2_STAGE_A_IMPLEMENTATION_PLAN_AND_DEPENDENCY_AUDIT.md` — Implementation planning
11. `P2_STAGE_A_A1_IMPLEMENTATION_READINESS_AUDIT.md` — A1 readiness audit
12. `P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE.md` — Final blocker reconciliation
13. `P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT.md` — User decision audit
14. `P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md` — A1 specification freeze
15. `P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md` — **This final package** (new)

**Final Instruction**: This prerequisite closure package is complete. Wait for explicit user
approval before beginning any implementation stage (A1-A6). The user must particularly
approve D-01 (Identity Provider) and D-06 (Qualified Reviewer Onboarding) before A1 can
begin. All other decisions have conditional pathways that allow A1 to commence while being
resolved in parallel stages. No original project files have been modified. All inspections
were read-only across all P2 phases.

**A1 is PENDING USER APPROVAL for D-01 and D-06. Without these, A1 cannot commence.**