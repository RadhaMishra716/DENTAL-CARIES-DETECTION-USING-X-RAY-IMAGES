P2 STAGE A — D-01 AND D-06 FINAL DECISION PACKAGE
================================================================================

STRICTLY DECISION PREPARATION ONLY — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE
================================================================================
- Decision preparation only; no implementation authorization granted
- No source-code modifications
- No authentication implementation
- No Auth0 configuration or account creation
- No Keycloak deployment
- No reviewer account creation
- No reviewer credential invention or consent claims
- No database or audit-log modification
- No dataset, annotation, mask or checkpoint modification
- No dependency installation
- No A1 or A2-A6 implementation started
- No user approval implied by this document
- Zero original project files modified across all Stage A audit tasks
- All inspections were strictly read-only throughout

================================================================================
1. D-01 — IDENTITY PROVIDER SELECTION
================================================================================

### Current Status: USER APPROVAL PENDING

Auth0 is recommended in the Stage A2 design but has not been formally selected. No
Auth0 account, tenant domain, client ID/secret, or redirect URIs are configured. The
decision remains open for explicit user input.

### Option Evaluation

| Consideration | Auth0 Hosted OIDC | Institutional IT-Approved IdP | Self-Hosted Keycloak |
|---|---|---|---|
| **Security implications** | ✅ Hosted provider with built-in HIPAA-eligible configuration (with proper org settings). Auth0 manages token signing, JWKS rotation, MFA, brute-force protection. ✅ Fewer.secrets in org infrastructure. ⚠� Trusts third-party token issuance; must verify provider SLA and audit capabilities. | ✅ Full organizational control over trust boundaries and compliance posture. ✅ Token issuance under org's own governance; no third-party trust for authentication. ⚠� Org responsible for all security hardening, patching, and compliance validation. ⚠� May lack out-of-the-box HIPAA/BAA coverage without enterprise agreement. | ✅ Full control over token signing keys, claims, and audit trails. ✅ No third-party trust for authentication; entirely org-managed. ⚠️ Org must implement and maintain all security controls (token validation, session management, brute-force protection, audit logging). ⚠️ Xorg responsibility for JWKS availability, key rotation, vulnerability patching. |
| **Maintenance implications** | ✅ Minimal: Auth0 handles platform upgrades, JWKS rotation, token signing key rotation (every 90 days per design), MFA infrastructure. ✅ Org focuses on client configuration and reviewer onboarding only. ⚠️ Vendor lock-in risk if switching providers later; migration requires re-configuring all redirect URIs, client IDs, and token validation parameters. | ✅ Org controls entire stack; no external dependencies for token issuance. ⚠️ Significant ops overhead: server provisioning, OS patching, database maintenance, backup management, security monitoring. ⚠️ Org must build or integrate custom MFA, session management, and audit infrastructure. | ⚠️ Significant: Org must manage server fleet, database, backups, TLS certificates, OS updates. ⚠️ Org must implement JWKS endpoint, token validation logic, MFA enrollment, session management from scratch or via custom libraries. ⚠️ Org responsible for all vulnerability monitoring and patching. ⚠️ Higher on-call burden for token service availability. |
| **Configuration requirements** | - `AUTH0_DOMAIN`: tenant domain (e.g., your-auth0-domain.com)<br>- `AUTH0_AUDIENCE`: API identifier (e.g., https://your-fastapi-app.com)<br>- `AUTH0_CLIENT_ID`: application client ID<br>- `AUTH0_CLIENT_SECRET`: application client secret (rotated every 90 days)<br>- Authorized redirect URIs (no wildcards)<br>- Authorized logout URIs<br>- MFA configuration (optional at A1) | - Full IdP metadata or federation configuration<br>- Organizational certificate management<br>- Custom token validation logic<br>- Session management infrastructure<br>- Audit logging deployment<br>- Compliance attestation (HIPAA, etc. if applicable)<br>- May require IT security review and approval process | - Server provisioning (VM/containers)<br>- PostgreSQL/SQL database for client accounts and sessions<br>- JWKS endpoint configuration and key rotation<br>- TLS certificate management<br>- Custom OAuth2 server implementation or Keycloak customization<br>- Session management and revocation API<br>- Audit logging infrastructure<br>- MFA enrollment system (TOTP, SMS, or push)<br>- Dev/prod environment separation<br>- Monitoring and alerting for auth service |
| **Cost / licensing (verifiable)** | ✅ Free tier available for up to 7,000 active users (Auth0 free tier). ✅ Paid tiers start ~$23/month for additional MAU; enterprise pricing for HIPAA/BAA. ✅ Recurring operational cost, but predictable per-MAU pricing. | ❌ Cost varies entirely by institutional arrangement. ❌ May require new procurement process, budget approval, IT staff allocation. ❌ Hard to quantify without specific institutional context; may involve existing infrastructure costs or new capital expenditure. | ❌ Cost varies by infrastructure choice (cloud VM, on-prem hardware). ❌ Cloud VM: ~$20-100/month plus storage and data transfer. ❌ On-prem: hardware, staff, and operational overhead. ❌ Development effort: 2-6 weeks for basic OAuth2 server; 1-3 months for production features (MFA, audit, HA). ❌ No per-user licensing, but significant org resource commitment. |
| **Development suitability** | ✅ Fast: tenant created in minutes; OAuth2/OIDC configuration in seconds. ✅ Design frozen specification (P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md) has Auth0-specific code patterns (Section 3.4: `get_current_user()` with Auth0 userinfo endpoint, JWKS retrieval, `https://{AUTH0_DOMAIN}/oauth/token` tokenUrl). ✅ PKCE highly recommended and supported. ✅ Development CORS: `allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]` works immediately. ✅ Environment variables specified (AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET) map directly. | ⚠️ Slower: requires IdP selection, federation configuration, custom integration. ✅ If institution already has approved IdP with OIDC support, integration may be similar to Auth0 (same env vars pattern). ⚠️ Development workflow must accommodate org's IdP-specific configuration (may differ in client ID format, redirect URI patterns, token claims). ⚠️ May require adapting `app/auth.py` code patterns to match IdP's token validation endpoint and claim structure. | ⚠️ Slowest: requires server setup, database configuration, custom OAuth2 implementation. ⚠️ `app/auth.py` has Auth0-specific patterns (userinfo at `https://{AUTH0_DOMAIN}/userinfo`, token at `https://{AUTH0_DOMAIN}/oauth/token`); Keycloak would require adapter or custom validation logic. ⚠️ Development environment must include Keycloak server; docker compose or manual setup adds complexity. ⚠️ PKCE support available but requires custom configuration. |
| **Production suitability** | ✅ Ready: hosted, scalable, HA built-in. ✅ MFA enabled via Auth0 (TOTP/SMS/push) if needed for A2/E. ✅ CORS restriction from wildcard to exact origins enforced in A3. ✅ Token rotation every 90 days handled by provider. ✅ Audit logs and event integration (A4) compatible via userinfo endpoint. ✅ Design specifies Auth0 recommended for faster deployment. | ✅ Ready if institution has existing OIDC-compliant IdP with production SLA. ✅ Full org control over compliance posture and data residency. ⚠️ Must verify OIDC compliance (token signature validation, claim structures, session management). ⚠️ Production CORS restriction (A3) must work with org's IdP redirect URIs and authorized origins. ⚠️ Must integrate org's session revocation and audit logging with FastAPI endpoints. | ⚠️ Conditional: production-ready only if org has infrastructure expertise and compliance requirements that mandate self-hosted solutions. ⚠️ Must implement all security controls (token validation, session revocation, audit logging) that Auth0 provides out-of-box. ⚠️ Production CORS restriction (A3) requires exact frontend origins; must ensure dev/prod config separation is maintained. ⚠️ MFA enrollment (A2/E) must be built from scratch or integrated. ⚠️ Higher risk of misconfiguration in production without hosted provider guardrails. |
| **Integration impact on frozen A1 specification** | ✅ Minimal: `app/auth.py` has Auth0-specific patterns (userinfo at `https://{AUTH0_DOMAIN}/userinfo`, token at `https://{AUTH0_DOMAIN}/oauth/token`). ✅ Environment variables match exactly: `AUTH0_DOMAIN`, `AUTH0_AUDIENCE`, `AUTH0_CLIENT_ID`, `AUTH0_CLIENT_SECRET`. ✅ PKCE configuration compatible. ✅ `get_current_user()` function maps Auth0 `sub` → `"dentist_N"` via `_map_external_to_internal()`. ✅ Acceptance criteria (A1-TEST-001 through A1-TEST-016) designed with Auth0 token validation in mind. | ⚠️ Moderate: may require adapting `app/auth.py` token validation logic to match org's IdP token endpoint and userinfo endpoint structures. ✅ If org's IdP uses standard OIDC, adaptation minimal (same environment variable patterns). ⚠️ May need to modify `_map_external_to_internal()` if `sub` claim format differs from Auth0 convention. ⚠️ CORS authorized origins may need adjustment per org's redirect URI patterns. | ⚠️ Significant: `app/auth.py` would require substantial rework. ⚠﬏ `_map_external_to_internal()` function (provisional A1 mapping via hash of `external_sub + reviewer_role`) assumes Auth0 `sub` claim format; Keycloak `sub` may have different format, requiring mapping function revision. ⚠️ PKCE configuration would need custom implementation. ⚠️ Environment variable names may differ (not `AUTH0_DOMAIN`, `AUTH0_CLIENT_ID` pattern). ⚠️ `get_current_user()` design (userinfo at `https://{AUTH0_DOMAIN}/userinfo`) would need complete rewrite. ⚠️ A1 acceptance criteria (16 security tests) designed for Auth0; would need redesign. |
| **Risks and limitations** | - Auth0 service outage blocks all reviewer authentication (design R-01: LOW likelihood, HIGH impact)<br>- Recurring cost for MAU beyond free tier<br>- Less control over compliance boundary; must verify HIPAA eligibility with proper config<br>- Vendor lock-in if switching providers later | - Org responsible for all security hardening and compliance validation<br>- May require significant IT staff time for evaluation and deployment<br>- Hidden costs in staff time, infrastructure, and compliance validation<br>- Longer time to A1 commencement due to evaluation/deployment process | - Org must implement all auth security controls from scratch<br>- Higher risk of misconfiguration in production<br>- Responsibility for availability, scalability, and disaster recovery<br>- Significant dev time to build and test OAuth2 server<br>- Responsibility for all future security upgrades and patches<br>- A1 commencement delayed by infrastructure setup time |

### Technical Recommendation

**Recommendation: Select Auth0 as the identity provider for A1 implementation.**

**Justification:**

1. **Design alignment**: The frozen A1 technical specification (P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md) has Auth0-specific code patterns in Section 3.4 (`get_current_user()` with Auth0 userinfo endpoint at `https://{AUTH0_DOMAIN}/userinfo`, token endpoint at `https://{AUTH0_DOMAIN}/oauth/token`, JWKS retrieval). Swapping to a different IdP would require reworking `app/auth.py` fundamentally.

2. **Fastest path to A1 commencement**: Auth0 can be configured and operational in days, whereas Keycloak or institutional IT-approved IdP would require weeks to months of evaluation, configuration, and deployment. A1 cannot commence without an IdP decision (critical path blocker B-01).

3. **Specification compatibility**: The 16 security acceptance tests (A1-TEST-001 through A1-TEST-016) are designed with Auth0 token validation in mind (signature, issuer, audience, expiry validation via Auth0 userinfo endpoint). Changing IdP would require test redesign.

4. **Development productivity**: Development CORS (`allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]`), environment variables (`AUTH0_DOMAIN`, `AUTH0_AUDIENCE`, `AUTH0_CLIENT_ID`, `AUTH0_CLIENT_SECRET`), and PKCE configuration all map directly to Auth0 without adaptation.

5. **Production readiness**: Auth0 is production-ready out-of-the-box with built-in HIPAA-eligible configuration (with proper org settings), MFA, token rotation, and audit logging compatibility. The design explicitly recommends Auth0 for "faster deployment" (Section 3.1).

6. **Conditional deferral option**: If institutional policy mandates a specific IdP, the user may formally defer D-01 to IT policy evaluation. In this case, A1 commencement is blocked until resolution, but all technical specification and documentation can proceed in parallel. The design is architected to be provider-agnostic in many respects, but the core `app/auth.py` implementation is Auth0-specific.

**Record**: D-01 as USER APPROVAL PENDING until the user explicitly selects an option (Auth0, institutional IT-approved IdP, or Keycloak with full rework acceptance).

================================================================================
2. D-06 — QUALIFIED REVIEWER ONBOARDING
================================================================================

### Current Status: PENDING EXTERNAL PREREQUISITE

No qualified dental reviewers have been identified or onboarded. No reviewer accounts exist.
The prerequisite remains pending until at least 1 qualified reviewer is identified and onboarding is authorized.

### Onboarding Requirements for at Least One Genuine DDS/DMD-Qualified Reviewer

| Requirement | Detail | Status |
|---|---|---|
| **Professional qualification** | DDS (Doctor of Dental Surgery) or DMD (Doctor of Dental Medicine) degree from accredited dental program. Must be currently active and in good standing with state dental board. | ❌ PENDING — No reviewer identified yet |
| **Independent credential verification** | Verification of dental degree, license status, and board certification (if applicable) by institutional authority or designated verifier. Not confirmed by Auth0 `"credentials"` custom claim alone. Design explicitly states: "DDS/DMD credential validation explicitly stated NOT to be proven by custom claim alone; independent credential-verification process required." | ❌ PENDING — No verification process established |
| **Evidence requirements** | - Copy of dental diploma/degree certificate<br>- State dental license number and issuing authority<br>- Current license status verification (active/expired/suspended)<br>- Board certification documentation (if applicable)<br>- Evidence retained per institutional retention policy (7-year clinical record standard) | ❌ PENDING — No evidence collected |
| **Consent requirements** | Reviewer informed consent for:<br>- Data processing per institutional privacy policy<br>- Review activity scope and UID mapping<br>- Conflict-of-interest declarations<br>- Authentication and audit event recording<br>- Right to request credential status update | ❌ PENDING — No consent obtained |
| **Reviewer identity mapping** | Provisional A1 mapping via `_map_external_to_internal(external_sub, reviewer_role, credentials)` → format `"dentist_N"` (e.g., "dentist_01", "dentist_02"). Role-based prefix: primary_reviewer → "dentist_", secondary_reviewer → "dentist_", adjudicator → "adjudicator_", auditor → "auditor_", administrator → "admin_". **Definitive mapping** established in A2 E via reviewer account store. **Never return "unknown"** from this function for authenticated operations. | ⚠️ TEMPLATED — Format specified; actual mapping requires onboarded reviewer |
| **Internal reviewer_id naming convention** | `"dentist_N"` where N is uniquely generated counter. Example: "dentist_01", "dentist_02", etc. Format from Auth0 `sub` claim mapping. **`dentist_01` is a proposed identifier format only** — does not represent an actual qualified person until verified and onboarded. | ⚠️ SPECIFIED — Format defined; actual counter requires onboarded reviewer |
| **Account provisioning prerequisites** | 1. Admin creates reviewer account via API POST /admin/reviewers/:<br>   - `name`: full reviewer name (e.g., "Dr. John Smith")<br>   - `email`: reviewer email address<br>   - `role`: primary_reviewer, secondary_reviewer, adjudicator, or auditor<br>   - `credentials`: "DDS", "DMD", "PhD Pediatric Dentistry", or "" (empty if unverified)<br>2. Activation email sent to reviewer with onboarding instructions<br>3. First login recorded via Auth0 OAuth2 Authorization Code Flow + PKCE<br>4. Reviewer identity extracted from JWT `sub` claim<br>5. Reviewer role and credentials validated against account record<br>6. Audit event recorded with reviewer_id, reviewer_role, credentials | ❌ PENDING — No account creation executed |
| **Authentication evidence for Gate 1 Milestone F** | Required evidence after A1 completion:<br>1. Reviewer can authenticate via frontend or test client: completes OAuth2 Authorization Code Flow + PKCE with Auth0, receives JWT access token, calls POST /annotation/{uid}/review with Bearer token, response includes `reviewer_id` ≠ "unknown" (e.g., "dentist_01")<br>2. Audit event records reviewer identity: `_append_audit_event()` includes `reviewer_id` and `reviewer_role` fields; JSONL event with reviewer identity from auth session (not client-supplied)<br>3. RBAC enforcement works per role: primary_reviewer accessible all decision types; secondary_reviewer QA-flagged samples only (blind evaluation); adjudicator override controls; auditor read-only audit history<br>4. Client-supplied reviewer_id rejected: POST with reviewer_id in request body → HTTP 400 rejection; reviewer_id derived exclusively from `get_current_user()` dependency<br>5. Disclaimer updated: response no longer contains "reviewer_id='unknown' is a development-mode limitation"; shows actual reviewer_id and role from authentication session | ❌ PENDING — No reviewer authenticated |

### Critical Constraints (Must Not Violate)

1. **Do not invent a real reviewer** — `dentist_01` is a proposed identifier format only. Until a genuine DDS/DMD-qualified person is identified and verified, no reviewer identity claim should be made.

2. **Do not claim reviewer availability or consent has been confirmed** — If no reviewer has been identified, explicitly mark the prerequisite as PENDING EXTERNAL PREREQUISITE. Do not imply that reviewer onboarding is in progress unless explicitly authorized.

3. **Do not treat an unverified reviewer as clinically qualified** — Auth0 `"credentials": "DDS"` or `"credentials": "DMD"` custom claim, by itself, does not prove qualification. Independent credential verification process (D-02) is required. Design caveat (Section 3.3, lines 102-113): "DDS/DMD credential validation explicitly stated NOT to be proven by custom claim alone; independent credential-verification process required."

4. **D-06 and D-02 relationship** — D-06 (onboarding a reviewer) and D-02 (defining credential verification process) are related but distinct:
   - D-06: Identifying and creating the reviewer account (format `"dentist_N"`, role assignment, activation)
   - D-02: Defining who verifies qualifications, what evidence accepted, how status recorded, how Gate 1 Milestone E is demonstrated
   - A1 can begin with conditional progression on D-02 (credential verification process in progress), but D-06 (at least 1 reviewer onboarded) is a critical path blocker that must be resolved for A1 commencement

### Explicit Status

**If no reviewer has been identified: Mark prerequisite as PENDING EXTERNAL PREREQUISITE.**

No reviewer identification, credential verification, or account creation has occurred. The prerequisite remains open until:
1. At least 1 qualified DDS/DMD reviewer is identified through authorized institutional process, OR
2. User formally defers with plan for reviewer recruitment

================================================================================
3. D-02 — CLINICAL CREDENTIAL VERIFICATION RELATIONSHIP TO D-06
================================================================================

### Clarifying the Distinction

| Action | Scope | Relationship to D-06 | Can Happen During A1? | Must Complete Before Gate 1? |
|---|---|---|---|---|
| **Identifying a reviewer** | D-06: Onboarding prerequisite | D-06 identifies and creates the reviewer account. D-02 defines verification. | ✅ Can begin once at least 1 reviewer identified (D-06); conditional on D-06 | ❌ Not required for A1 commencement; D-06 blocks A1 if unresolved |
| **Verifying professional credentials** | D-02: Organizational decision | D-02 defines who verifies, what evidence accepted, how status recorded. D-06 creates the account. | ⚠️ Conditional: A1 can begin with verification process documented in progress (risk acknowledgment required), but unverified reviewers risk clinical validity. | ✅ Must complete before Gate 1 Milestone E demonstration; D-02 blocks Gate 1 E if unresolved |
| **Creating an authenticated reviewer account** | D-06: Account provisioning | D-06 executes account creation via admin API; D-02 maps credential status to Auth0 `"credentials"` claim. | ✅ Can happen during A1 once D-06 approved (at least 1 reviewer onboarded with verified or unverified status) | ⚠️ Account can be created with unverified status during A1; verified status requires D-02 resolution before Gate 1 E |
| **Demonstrating Gate 1 milestone E** | Gate 1 requirement | "at least 1 qualified reviewer account with verified DDS/DMD credentials." D-02 defines how verification is demonstrated. | ❌ A1 completion does not satisfy Gate 1 E; A1 provides conditional process in progress. | ✅ Must complete before Gate 1 can pass; D-02 explicitly blocks Gate 1 E without verified credentials |
| **Demonstrating Gate 1 milestone F** | Gate 1 requirement | "at least 1 real reviewer must authenticate and submit a review via implemented system." D-06 enables this. | ✅ A1 can demonstrate F once at least 1 reviewer is onboarded and can authenticate (even with unverified credential status, per conditional progression). | ✅ A1 completion supports F; but verified credentials recommended for full passage |

### Which Actions Can Happen During A1

| Action | Status During A1 |
|---|---|
| Identify at least 1 qualified reviewer and onboard account (D-06) | ✅ Can proceed once user approves D-06 (critical path blocker) |
| Define DDS/DMD credential verification process (D-02) | ✅ Can proceed conditionally with risk acknowledgment; A1 begins with verification process in progress |
| Create reviewer account with credential status recorded | ✅ Can create account with `"credentials": ""` (unverified) or `"credentials": "DDS"/"DMD"` if verification completed |
| Map reviewer to `"dentist_N"` format (D-06) | ✅ Provisional A1 mapping via `_map_external_to_internal()` functional |
| Authenticate reviewer via OAuth2 + obtain `reviewer_id` ≠ "unknown" | ✅ Core A1 deliverable; requires D-06 (at least 1 reviewer) + Auth0 configured (D-01) |
| Submit review via authenticated session | ✅ Possible with 1 onboarded reviewer; RBAC per role |
| Demonstrate Gate 1 Milestone E (verified credentials) | ❌ Not satisfiable during A1 alone; requires D-02 resolution before Gate 1 demonstration |
| Demonstrate Gate 1 Milestone F (reviewer authentication) | ✅ satisfiable during A1 once D-06 resolved (1 reviewer authenticates) |

### Which Actions Must Complete Before Gate 1 Passes

| Action | Requirement |
|---|---|
| Verified DDS/DMD credentials for at least 1 reviewer (D-02) | Design explicitly states custom claims alone don't prove qualification; independent verification process required. Gate 1 Milestone E: "at least 1 qualified reviewer account with verified DDS/DMD credentials." |
| Full reviewer onboarding and authentication evidence (D-06) | Gate 1 Milestone F: "at least 1 real reviewer must authenticate and submit a review via implemented system." |
| Audit infrastructure with event_integrity (A4) | Gate 1 Milestone G: audit events recorded with integrity verification. |
| Revocation and access-control tests (A2, A5) | Gate 1 Milestone H: deactivated reviewer cannot authenticate; RBAC matrix enforcement. |

### Summary of D-02 Relationship to D-06

- **D-06 is a critical path blocker for A1 commencement**: A1 cannot begin without at least 1 reviewer identified and onboarded (reviewer account created, reviewer_id "dentist_N" format, authentication capable).
- **D-02 is conditional for A1**: A1 can begin with credential verification process documented in progress, provided user acknowledges Gate 1 E risk. Unverified reviewers may be onboarded with plan to verify before Gate 1 E demonstration.
- **D-02 must complete before Gate 1 E passes**: Even if A1 is complete, Gate 1 cannot pass Milestone E without verified DDS/DMD credentials for at least 1 reviewer.
- **D-06 must complete before Gate 1 F passes**: Gate 1 cannot pass Milestone F without at least 1 reviewer authenticating and submitting a review.

**Key takeaway**: A1 implementation can commence with D-06 resolved (at least 1 reviewer onboarded) and D-02 in progress (verification process documented, risk acknowledged). Gate 1 Milestone F can be demonstrated during A1; Gate 1 Milestone E must wait for D-02 resolution before Gate 1 demonstration.

================================================================================
4. FINAL DECISION REGISTER
================================================================================

| Decision | Recommendation | User decision required | External evidence required | Blocks A1? |
|---|---|---|---|---|
| **D-01: Identity Provider** | Auth0 hosted OIDC (recommended for fastest A1 deployment). Institutional IT-approved IdP acceptable if mandated by policy. Keycloak viable if institutionally required but requires significant rework of `app/auth.py`. | ✅ MUST SELECT ONE BEFORE A1 COMMENCEMENT. Auth0 recommended; user may defer to IT policy evaluation (blocks A1 until resolution). | - Auth0: tenant domain, app URI, client ID/secret, redirect URIs, MFA status, CORS origins set.<br>- Institutional: IdP metadata, federation config, token validation adapters.<br>- Keycloak: server config, database, JWKS, adapter logic for `app/auth.py`. | ✅ YES — Critical path Blocker B-01. A1 cannot commence without IdP decision. Without configured IdP, no authentication flow possible. |
| **D-02: Clinical Credential Verification** | Define DDS/DMD verification process: who verifies, what evidence accepted, how status recorded, categories (verified/unverified/pending), process for upgrading status. A1 can begin with process documented in progress (risk acknowledgment required). | ✅ DEFINE VERIFICATION PROCESS. User must document workflow and acknowledge Gate 1 E risk. A1 can commence conditionally; Gate 1 E blocks without verified credentials. | - Verification workflow documentation (who verifies, what evidence, categories, upgrade process)<br>- Credential status categories per reviewer<br>- Mapping of status to Auth0 `"credentials"` custom claim<br>- Plan for verification before Gate 1 E demonstration | ⚠️ CONDITIONAL — A1 can begin with conditional progression and risk acknowledgment. Blocks A1 if user requires fully verified credentials before ANY reviewer can authenticate. Does not block A1 if conditional pathway accepted. |
| **D-06: Qualified Reviewer Onboarding** | Onboard at least 1 qualified DDS/DMD reviewer with reviewer_id "dentist_01" format. Reviewer account created via admin API; role assigned; activation email sent; first login recorded. `dentist_01` is placeholder format; actual reviewer must be verified and qualified. | ✅ APPROVE ONBOARDING OF AT LEAST 1 QUALIFIED REVIEWER. Critical path blocker; A1 F blocks without; Gate 1 FAIL if no reviewers. | - Reviewer identity in format "dentist_N" (N uniquely generated)<br>- DDS/DMD credential verification records<br>- Admin API POST /admin/reviewers/ execution<br>- Role assignment (primary_reviewer, secondary_reviewer, adjudicator, or auditor)<br>- Activation email records<br>- First login analytics<br>- Credential verification records (per D-02) | ✅ YES — Critical path Blocker B-06. A1 cannot satisfy Milestone F evidence requirement without at least 1 reviewer authenticating. No reviewers = Gate 1 FAIL. |

================================================================================
5. A1 AUTHORIZATION CONDITIONS
================================================================================

A1 may receive separate user implementation approval ONLY if ALL the following conditions are met:

| Condition | Requirement | Status |
|---|---|---|
| **1. Identity provider decision is explicit** | User has explicitly selected one of: (a) Auth0 as hosted OIDC provider, (b) institutional IT-approved identity provider, or (c) Keycloak self-hosted (with acceptance of significant `app/auth.py` rework). User sign-off documented. | ❌ PENDING — D-01 USER APPROVAL PENDING (see Decision Register) |
| **2. Reviewer onboarding feasibility is established** | At least 1 qualified DDS/DMD reviewer has been identified and onboarding authorized. Reviewer account created via admin API POST /admin/reviewers/; reviewer_id "dentist_N" format; role assigned; activation recorded. | ❌ PENDING — D-06 PENDING EXTERNAL PREREQUISITE (no reviewer identified) |
| **3. Identity mapping is technically specified** | `_map_external_to_internal()` function documented and implemented in `app/auth.py`. Mapping: Auth0 `sub` claim → `"dentist_N"` format (role-based prefix + counter). Never return "unknown" for authenticated operations. | ✅ SPECIFIED — In frozen A1 specification (P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md, Section 3.4 pseudocode) |
| **4. Frozen A1 file scope remains unchanged** | No modifications to: `app/auth.py` creation, `app/annotation_api.py` 7+ call site replacements, `app/api.py` CORS adjustment, 7 environment variables added. Scope exactly as documented in specification freeze. | ✅ PRESERVED — Specification freeze explicitly protects scope; no unwarranted expansions |
| **5. Backup and rollback requirements are ready** | Pre-implementation backup: git commit/branch before A1 deployment. Rollback script documented (4 conditions: OAuth2 critical failures, `get_current_user()` errors, env var misconfiguration, CORS wildcard in production). JSONL audit integrity verification procedure. | ✅ READY — Documented in P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md, Section 5 |
| **6. No A2-A6 work is authorized by A1 approval** | A1 approval authorizes A1-stage only (OAuth2 + OIDC middleware + `get_current_user()` + `Depends(get_current_user)` integration + CORS dev wildcard + 7 env vars). Does not authorize: reviewer account creation, database migrations, frontend React components, production CORS restriction (A3), rate limiting (A3), CSP (A3), MFA enrollment (A2/E/A6), credential verification workflow (A2/E), revocation tests (A2, A5). | ✅ CONFIRMED — Approval rules preserved (see P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE.md, Section 9) |

### If a Prerequisite Remains Unresolved

If D-01 (Identity Provider) remains unresolved:
- **A1 cannot commence**. The IdP is the foundational dependency for the entire authentication architecture. All technical preparation can proceed in parallel (documentation, rollback procedures, environment variable specifications), but actual A1 implementation wait until IdP decision resolution.

If D-06 (Reviewer Onboarding) remains unresolved:
- **A1 cannot commence**. The system will have authentication capability but no authenticated users, and Gate 1 Milestone F cannot be demonstrated. No reviewers = Gate 1 FAIL.

If D-02 (Clinical Credential Verification) remains unresolved:
- **A1 can commence with conditional progression**. User must acknowledge Gate 1 E risk (unverified reviewers risk clinical validity) and document verification plan in progress. A1 begins with verification process in progress; unverified reviewers may be onboarded with plan to verify before Gate 1 E demonstration.

### Exact A1 Authorization Conditions (Conjunctive)

**A1 may receive separate user implementation approval IF AND ONLY IF**:

1. **D-01 is resolved**: User explicitly approves Auth0 as identity provider (or defers to IT policy with documented timeline), AND
2. **D-06 is resolved**: User approves onboarding of at least 1 qualified DDS/DMD reviewer with reviewer_id "dentist_01" format (or documents recruitment plan with timeline), AND
3. **All other conditional prerequisites are acknowledged**: D-03 through D-10 recognized as conditional; A1 can begin with temporary approaches while resolved in parallel stages (D-03: audit backup deferred to A4; D-04: MFA phased in A2-A6; D-05: CORS wildcard in dev only, restricted for A3 production; D-07: .env + .gitignore for dev; D-08: no rate limiting in A1; D-09: no CSP in A1; D-10: 2h/30d session expiry already implemented).

**If the user provides explicit approval for Prerequisites 1 and 2 only**, A1 implementation may commence immediately with the conditional progression pathway for D-02 through D-10.

================================================================================
6. DELIVERABLE
================================================================================

**New File Created**: `P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md`

### Document Control

| Property | Value |
|---|---|
| **Author** | P2 Stage A audit team |
| **Based on** | P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md, P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md, P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT.md, P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE.md |
| **Date** | Sat Dec 05 2026 |
| **Version** | 1.0 |
| **Security Classification** | STRICTLY DECISION PREPARATION ONLY — NO IMPLEMENTATION AUTHORIZATION |
| **Approved by** | Explicit user sign-off required before A1 implementation commencement |
| **Dependencies** | D-01 (IdP) and D-06 (Reviewer Onboarding) must be resolved via explicit user approval before A1 begins; all other D-02 through D-10 have conditional pathways |

### Confirmation: No Original Project Files Modified

**Absolute confirmation**: Throughout this D-01 and D-06 Final Decision Resolution task, **zero** original project files were modified. All content is decision preparation based on strictly read-only inspection across all P2 phases (1-5D, Stage A, Stage A1, Stage A2, Stage A1 Audit, Stage A Planning, Stage A1 Readiness, Final Prerequisite Closure Package, and this Final Decision Package).

The only new file created is `P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md`.

Specifically verified:
- No modifications to `app/api.py`, `app/annotation_api.py`, or any source code files
- No modifications to environment files, .env, or configuration files
- No database or JSONL audit file modifications
- No dataset, mask, annotation, or checkpoint modifications
- No training, evaluation, or inference execution
- No Auth0 tenant creation or configuration
- No reviewer account creation
- No invention of reviewer identities (D-06 documents onboarding requirements only; no actual reviewer identities created)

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
15. `P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md` — Final prerequisite closure
16. `P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md` — **This final decision package** (new)

**Final Instruction**: This D-01 and D-06 final decision package is complete. Wait for explicit user approval before beginning any implementation stage (A1-A6). The user must particularly approve D-01 (Identity Provider) and D-06 (Qualified Reviewer Onboarding) before A1 can begin. All other decisions have conditional pathways that allow A1 to commence while being resolved in parallel stages. No original project files have been modified. All inspections were read-only across all P2 phases.

**A1 is PENDING USER APPROVAL for D-01 and D-06. Without these, A1 cannot commence.**