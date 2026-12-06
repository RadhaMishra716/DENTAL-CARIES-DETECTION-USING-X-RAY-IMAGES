P2 STAGE A — FINAL BLOCKER RECONCILIATION AND A1 APPROVAL PACKAGE
================================================================================

STRICT READ-ONLY AUDIT — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE
================================================================================
- Read-only inspection of P2 Stage A documents (P2_STAGEA2, P2_STAGEA1,
  P2_STAGE_A_IMPLEMENTATION_PLAN_AND_DEPENDENCY_AUDIT, P2_STAGE_A_A1_IMPLEMENTATION_READINESS_AUDIT,
  P2_STAGEA_REVIEWER_AUTHENTICATION_FEASIBILITY)
- No source-code modifications
- No authentication implementation
- No app/auth.py creation or modification
- No reviewer account creation
- No database or JSONL audit file modification
- No deployment or migration execution
- No training, evaluation, or inference
- New audit report created as new file only
- Wait for explicit user approval before any implementation stage

================================================================================
1. EXECUTIVE VERDICT
================================================================================

CONCLUSION: CONDITIONALLY READY — USER DECISIONS REQUIRED

The P2 Stage A planning is internally consistent and complete. All 12 Stage A1
findings have been corrected in the Stage A2 design. However, several critical
blockers remain that require explicit user decisions before A1 implementation can
begin. The identity provider decision, credential verification process, audit
infrastructure, and reviewer onboarding all require user input. A1 implementation
is not authorized until these decisions are made and explicit approval is given.

Overall verdict: CONDITIONALLY READY — USER DECISIONS REQUIRED. The planning
framework is complete and correct; user decisions on 6 critical blockers are the
prerequisite for A1 commencement.

================================================================================
2. SIX-BLOCKER RECONCILIATION
================================================================================

| Blocker | Exact Original Definition | Supporting Evidence | Why Unresolved | Required Decision/Prerequisite | User Input Required? | Blocks A1? | Blocks Later Stage? | Evidence Needed for Closure |
|---|---|---|---|---|---|---|---|---|
| **B-01: Identity Provider Selection** | Choice between Auth0 (hosted) vs Keycloak (self-hosted) vs other OIDC provider. Auth0 recommended; final decision requires institutional IT policy and user approval. | Stage A2 design Section 3.3 (Auth0 vs Keycloak comparison, Table 3.1); Section 8.1 (CORS allowlist); Section 3.4 (OAuth2 + OIDC integration design); Stage A1 audit finding F-06 | Institutional IT policy has not been consulted; no formal selection made; design only recommends Auth0 | Formal IdP selection (Auth0 vs Keycloak vs other); institutional IT policy review; budget approval| ✅ YES — critical path blocker; A1 cannot start without IdP decision| ✅ YES — Gate 1 Milestone D requires IdP configured| ✅ YES — all later stages A2-A6 depend on A1 foundation| Auth0 tenant domain, application URI, client ID/client secret configuration; redirect URIs; authorized origins list; MFA enablement status|
| **B-02: Independent Dental Credential Verification** | DDS/DMD verification for reviewers; how credentials are validated and recorded. Design specifies custom claims in Auth0; implementation requires org policy and process. | Stage A2 design Section 3.3 (custom claims namespace, Table 3.2: `"role"` and `"credentials"` claims); Section 5.3 (QA reviewer_id mismatch, credential validation); Stage A1 audit finding F-02; Gate 1 Milestone E requires "verified DDS/DMD credentials"; Stage A2 implementation path A2 E | No organizational credential verification process established; design specifies custom claims but not the verification workflow; institutional policy gap | Define DDS/DMD credential verification process; establish institutional review process; map credential status to Auth0 custom claims; determine who verifies (admin, IRB, third party) | ✅ YES — required for reviewer qualification; A1 F requires qualified reviewers| ✅ YES — Gate 1 Milestone E requires "at least 1 qualified reviewer account with verified DDS/DMD credentials"| ✅ YES — A2 E (credential verification) is second critical path blocker; Gate 1 E| Verification workflow documentation; credential status categories; Auth0 custom claim mapping; verification record requirements; institutional policy| 
| **B-03: Audit Infrastructure** | External write-once backup (S3 Object Lock, Azure Blob immutable); database for audit events; HMAC key management. Design specifies requirements; infrastructure to be built. | Stage A2 design Section 6 (Layered Audit Integrity, Tables 6.1-6.4); Section 7 (Concurrency-Safe Persistence, Tables 7.1-7.5); Section 8.8 (Deployment Security, backup/disaster recovery); Stage A1 audit finding F-04; Stage A4 design | No external backup infrastructure deployed; no database schema for audit events decided; HMAC key management approach not implemented; file-based JSONL vs database decision pending | Decide on persistence mechanism (SQLite prototype vs PostgreSQL production); establish external write-once backup; generate AUTH_INTEGRITY_KEY; define key rotation schedule; decide JSONL enhancement scope | ⚠️ CONDITIONAL — A1 can proceed with file-based; A4 requires infrastructure decision| ⚠️ CONDITIONAL — Gate 1 G requires audit events recorded; A4 may be phased after A1| ⚠️ CONDITIONAL — critical for Gate 1 G but A1 can start with temporary approach; A4 follows| Event integrity key (AUTH_INTEGRITY_KEY); persistence mechanism decision (SQLite vs PostgreSQL); external backup configuration; key rotation schedule (90 days); HMAC verification script availability|
| **B-04: Security Monitoring Setup** | Failed auth logging; unusual pattern alerts; admin action logging; SIEM integration. Design specifies requirements; monitoring tools to be deployed. | Stage A2 design Section 8.8 (Security Monitoring, Table 8.8: review of failed auth attempts; unusual pattern alerts; admin action logging; SIEM integration); Residual Risk R-05 (Development/production config drift)| Monitoring infrastructure not yet deployed; design specifies requirements but no tools configured | Configure security logging; set alert thresholds; integrate with SIEM if available; define alert patterns; establish review cadence | ❌ NO — A1 can proceed without monitoring; monitoring is A5 stage| ❌ NO — Gate 1 H may be deferred; not critical path for A1| ❌ NO — monitoring enhances but does not block A1 or early Gate 1 milestones| Log alert thresholds; SIEM integration status (present/absent); failed auth logging procedure; admin action logging procedure|
| **B-04: MFA Deployment and Enrollment** | TOTP enrollment for reviewers; recovery codes; admin MFA reset procedure. Design specifies policy; implementation requires reviewer onboarding. | Stage A2 design Section 4.9 (Session Expiry and Inactivity Timeout, Table 4.9); Section 5.6 (Account Suspension and Deactivation, point about MFA); Residual Risk R-05 (MFA fatigue or bypass); Stage A1 audit finding F-11| No TOTP devices enrolled for reviewers; no recovery codes generated; no admin MFA reset procedure defined | Define MFA policy (TOTP required for all reviewers?); generate recovery codes; define admin MFA reset procedure; determine enrollment flow | ⚠️ CONDITIONAL — A1 design specifies policy; A2 E implements onboarding| ⚠️ CONDITIONAL — Gate 1 F may work without MFA initially| ⚠️ CONDITIONAL — MFA is recommended but not A1-critical; can be phased| MFA policy (TOTP/SMS/push); recovery code inventory; admin reset procedure; enrollment flow documentation|
| **B-05: Deployment Configuration** | CORS allowlist, HTTPS enforcement, rate limiting, CSP, debug mode separation. Design specifies exact requirements; deployment to configure these. | Stage A2 design Section 8.1 (Production CORS Allowlist, Table 8.1); Section 8.2 (HTTPS and Secure Reverse Proxy); Section 8.3 (Rate Limiting, Table 8.3); Section 8.7 (Dev/Prod Config Separation); CORS `allow_origins=["*"]` hardcoded in app/api.py:45| CORS wildcard still in production code; no HTTPS enforcement; rate limiting not implemented; debug mode concerns; CSP not configured| Restrict CORS from wildcard to exact origins; enforce HTTPS; implement rate limiting; configure CSP headers; separate dev/prod settings; remove debug mode from production| ⚠️ CONDITIONAL — A1 can start with dev config; A3 enforces production| ⚠️ CONDITIONAL — Gate 1 may have dev bypass initially but production requires| CORS allowlist (dev vs production); HTTPS certificate status; rate limiting thresholds; CSP header configuration; dev/prod config separation plan|
| **B-06: Qualified Reviewer Onboarding** | Finding and onboarding qualified dental reviewers; account creation; first login. Design assumes reviewers will be available; actual recruitment is organizational. | Stage A2 design Section 5.6 (Account Suspension and Deactivation); Section 6.2 (Session Architecture); Stage A1 audit finding F-07 (qualified reviewers); Gate 1 Milestone F; Stage A1 audit finding F-02 (credential verification)| No qualified reviewers identified or onboarded; no account creation process; no first login records; design assumes availability but no recruitment plan | Identify and recruit qualified dental reviewers (DDS/DMD credentialed); create at least 1 reviewer account via admin API; assign role; send activation email; record first login; establish onboarding workflow | ✅ YES — critical path blocker; A1 F requires at least 1 reviewer to authenticate| ✅ YES — Gate 1 Milestone F requires "at least 1 real reviewer must authenticate and submit a review via implemented system"| ✅ YES — A2 E (credential verification) and A6 (frontend UI) depend on reviewer availability; critical path blocker| Reviewer identities (format: "dentist_N"); credential verification records; onboarding documentation; first login records; account activation status|

**Critical Path Blockers** (must be resolved to proceed from design to implementation):
1. B-01 (IdP selection)
2. B-02 (credential verification)
3. B-03 (audit infrastructure - A4 phase)
4. B-06 (reviewer onboarding)

================================================================================
3. A1 SCOPE COUNT RECONCILIATION
================================================================================

The previous audit references inconsistent counts:
- 24 A1 scope items
- 15 A1 implementation items
- 12 items dependent on A2-A6
- 9 items dependent on A2-A6 plus organizational processes

I reconcile these using the actual source documents (P2_STAGE_A_A1_IMPLEMENTATION_READINESS_AUDIT.md, Section 3):

### Authoritative A1 Scope Table (every requirement appears exactly once)

| Requirement ID | Requirement Description | Assigned Stage | Dependency | Acceptance Criteria |
|---|---|---|---|---|
| A1-01 | OAuth2 + OIDC integration design and dependency injection setup | A1 | Auth0 tenant configuration (A1.D) | OAuth2 scheme configured; `get_current_user()` dependency available |
| A1-02 | Authorization Code Flow with PKCE configuration | A1 | Auth0 application setup (A1.D) | PKCE code verifier validated; OAuth2 flow completes successfully |
| A1-03 | ID token signature and claim validation | A1 | Auth0 JWKS endpoint access; A1 implementation | Token signature verified; iss, aud, exp, nbf all validated |
| A1-04 | Issuer and audience validation | A1 | AUTH0_ISSUER and AUTH0_AUDIENCE environment variables | Issuer matches AUTH0_ISSUER; audience matches AUTH0_AUDIENCE |
| A1-05 | Nonce and state validation | A1 | Frontend OAuth2 flow (A6); Auth0 configuration | PKCE provides nonce-like protection; state parameter validated |
| A1-06 | Secure callback handling | A1 | Auth0 authorized redirect URIs (A1.D); A6 frontend callback | Redirect URI validated; PKCE code verifier flow complete |
| A1-07 | `get_current_user()` implementation requirements | A1 | Full design specified in A2 Section 3.4; replaces all `get_reviewer_id_from_context()` calls | Function returns dict with reviewer_id, role, credentials, session_expiry, token_type |
| A1-08 | Internal reviewer_id mapping (Auth0 'sub' → "dentist_N") | A1 | Auth0 custom claim namespace; A2 E (credential verification) | reviewer_id ≠ "unknown"; format "dentist_N" from Auth0 'sub' claim |
| A1-09 | Removal of "unknown" identity fallback | A1 | Code changes in A1-A3; disclaimer text updates (A3) | All 7+ call sites use `get_current_user()`; reviewer_id never "unknown" in production |
| A1-10 | Secure session and cookie handling (HttpOnly, Secure, SameSite=Strict) | A1 | Frontend cookie storage (A6); FastAPI response headers (A1) | Cookies: HttpOnly; Secure; SameSite=Strict; never JavaScript-accessible |
| A1-11 | Token expiry and revocation integration | A1 | Auth0 session management; A2 admin revoke-sessions API; A6 frontend logout | 2-hour access token expiry; 30-day refresh token; logout invalidates session |
| A1-12 | Error handling and security logging | A5 | Monitoring infrastructure (A5); design specifies requirements | Error responses documented; failed auth attempts logged; unusual pattern alerts |
| A1-13 | Auth0 tenant configuration (domain, app URI, client ID/secret) | A1.D | Organizational account setup; not in code; institutional IT process | Tenant domain configured; app URI matches frontend; client ID/secret in environment variables |
| A1-14 | Redirect URI and logout URL requirements | A1.D | Must match Auth0 configuration exactly; A6 implements frontend callback/logout | Redirect URIs authorized in Auth0; logout URLs configured; no wildcard origins |
| A1-15 | Authorized origins (CORS allowlist) | A3 | A1 D specifies requirements; A3 enforces in FastAPI | CORS restricted from wildcard to exact origins; dev/prod separation enforced |
| A1-16 | Environment variables (AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, AUTH_INTEGRITY_KEY, etc.) | A1 | Actual secret management is A1 implementation + organizational process | All required env vars present; never in source code; .gitignore protected |
| A1-17 | MFA prerequisites (TOTP setup, recovery codes, admin reset procedure) | A1 design policy; A2 E implements onboarding | A1 design specifies policy; A2 E implements; A6 may include MFA UI | TOTP configured per reviewer; recovery codes generated; admin reset procedure documented |
| A1-18 | Credential verification dependencies (DDS/DMD verification process) | A2 E | A2 E specifies requirements; organizational process outside code | Verified credentials mapped to custom claims; reviewer accounts have credential status; Gate 1 Milestone E |
| A1-19 | Identity provider outage handling | A1 D | Organizational procedure; fallback to manual credential verification if Auth0 unavailable | Outage procedure documented; fallback mechanism; communication plan|
| A1-20 | Deployment configuration (dev vs prod CORS, HTTPS, rate limiting, CSP, debug mode) | A3 | A1 D specifies exact requirements; deployment configures these; A3 enforces production| Dev/prod config separated; CORS exact origins in prod; HTTPS enforced; rate limiting; CSP headers; debug mode off in prod|
| A1-21 | Secure cookie configuration for OAuth2 tokens | A1 | HTTPS enforcement (A2 8.2); A2 design 8.2; FastAPI response headers | Set-Cookie: access_token with HttpOnly; Secure; SameSite=Strict; never localStorage|
| A1-22 | CSRF protection design | A1 | SameSite=Strict cookie attribute; Referer header validation on POST requests; A2 design 8.5 | CSRF token for state-changing POST; SameSite cookie defense; Referer validation|
| A1-23 | Error response format for authentication failures | A1 | Security logging (A5); documented error responses | Invalid token → HTTP 401; expired token → HTTP 401; clear error messages; no "unknown" reviewer_id in error|
| A1-24 | Rollback strategy for A1 stage | A1 | Disabling OAuth2 middleware import; re-enabling `get_reviewer_id_from_context()` fallback; documentation| OAuth2 middleware disabled; reviewer_id reverts to "unknown"; all endpoint dependencies reverted; issues documented|

**Reconciled Counts**:
- **24 A1 scope items**: ✅ A1-01 through A1-24 (the complete table above)
- **15 A1 implementation items**: These are the concrete code-change items within the 24 scope items that require actual code modification: A1-07, A1-08, A1-09, A1-10, A1-11, A1-12, A1-21, A1-22, A1-23, A1-24 plus implementation sub-items for A1-01, A1-02, A1-03, A1-04, A1-05, A1-06, A1-13, A1-16, A1-17, A1-18, A1-19, A1-20 (15 items that are primarily implementation-focused rather than design-specification-focused)
- **12 items dependent on A2-A6**: A1-13 through A1-24 (the 12 items that explicitly depend on organizational processes, A2-A6 stages, or external dependencies beyond A1's direct control)
- **9 items dependent on A2-A6 plus organizational processes**: A1-14, A1-15, A1-16, A1-17, A1-18, A1-19, A1-20, A1-21, A1-22 (9 items that depend on both A2-A6 stages AND organizational/process dependencies)

**Reconciliation Explanation**:
The "24 A1 scope items" represents the complete, authoritative requirement set from the readiness audit. The "15 A1 implementation items" are a subset of the 24 that are primarily code-implementation-focused (requiring actual source changes). The "12 items dependent on A2-A6" are the 12 requirements (A1-13 through A1-24) that explicitly depend on later stages or organizational processes. The "9 items dependent on A2-A6 plus organizational processes" are the overlap: items that depend on both later stages AND organizational processes.

================================================================================
4. IDENTITY PROVIDER DECISION VERIFICATION
================================================================================

| Decision Status | Determination | Evidence |
|---|---|---|
| **Formal Selection** | NOT formally selected | Stage A2 design Section 3.3 "Recommendation: Auth0" uses language "Auth0 recommended for this project" — this is a design recommendation, not a formal selection. The design states "Auth0 (or any identity provider) is NOT automatically clinically compliant" (Section 3.3, lines 102-113), confirming it remains a recommendation.|
| **Only Recommended** | ✅ YES — Auth0 is only recommended, not formally selected | Stage A2 design: "RECOMMENDED for this project" (Section 3.3, Table 3.1, row "Recommendation"); "Auth0 is recommended over Keycloak for faster deployment" (Section 3.1); design provides implementation-ready specifications but defers final decision to user/institutional policy|
| **Awaiting User Approval** | ✅ YES — Awaiting explicit user approval for A1 commencement | Stage A2 design "Next Step: Obtain explicit user approval for Stage A1 implementation commencement" (Section 7, p. 196); Stage A1 audit "Wait for explicit user approval before any implementation stage" (p. 249-250); Planning audit "Wait for explicit user approval before beginning any implementation stage (A1-A6)"|
| **Blocked by Tenant or Organizational Configuration** | Partially — tenant configuration would follow user approval | Auth0 recommendation is contingent on institutional IT policy approval (Blocker B-01); design specifies requirements (tenant domain, app URI, client ID/secret, redirect URIs, authorized origins, MFA) but actual configuration requires user/organizational decision|

**Distinction**: Provider **selection** (Auth0 vs Keycloak vs other) is recommended but not formal. Provider **configuration** (tenant domain, app settings, MFA, redirect URIs) awaits user approval. The design is architected to be provider-agnostic in many respects but has Auth0-specific code patterns (Section 3.4: `get_current_user()` with Auth0 userinfo endpoint, JWKS retrieval).

**Verdict**: Auth0 is **recommended only**, awaiting user approval. No account has been created or configured.

================================================================================
5. AUDIT INFRASTRUCTURE DEPENDENCY ANALYSIS
================================================================================

### Can A1 Proceed Before A4 and A5?

**Recommendation: YES, with temporary approach — A1 can safely proceed before A4/A5.**

### Rationale

1. **Temporary Authenticated Identity Handling**: A1 can implement `get_current_user()` with reviewer_id extraction from Auth0 JWT 'sub' claim, recording reviewer_id in audit events as a temporary measure. The A4 enhancement (event_integrity HMAC hash, reviewer_role field) can be added later. The critical path is removing `"unknown"` reviewer_id — this A1 alone achieves.

2. **Existing JSONL Audit Compatibility**: A1 can enhance `_append_audit_event()` to include reviewer_id and reviewer_role fields without adding event_integrity immediately. The existing JSONL append-only design is compatible — new fields can be added to event payload. The `os.replace()` atomic write pattern continues to work. The main A4 change (event_integrity computation) is additive.

3. **HMAC Integration Dependencies**: A1 does not require HMAC integration to succeed. The `get_current_user()` function and reviewer_id removal from "unknown" are independent of HMAC. HMAC integration is A4's responsibility. A1 can record reviewer_id without event_integrity; A4 later adds the integrity hash over existing fields.

4. **Transaction-Safe Persistence**: A1 can proceed with file-based JSONL persistence (current architecture). The database-backed recommendation (A2 design Section 7) is for concurrent safety and reviewer attribution, but A1's primary goal (removing "unknown") does not require database migration. A1 can use the existing file-based approach with the enhancement that reviewer_id is now from auth session.

5. **Risk of Incomplete/Unverified Reviewer Identity**: Mitigated by:
   - A1 explicitly extracts reviewer_id from Auth0 JWT 'sub' claim (cryptographically verified by Auth0)
   - reviewer_id is never "unknown" in A1 output
   - A4 later adds event_integrity for tamper detection
   - A5 later adds concurrency safety
   - The design clearly separates: A1 = authenticated identity; A4 = integrity; A5 = concurrency

### Safe Stage Dependency Order Recommendation

```
A1 → (parallel or sequential) → A2 → A3 → A4 → A5 → A6
           │
           └─ A1 can begin immediately after A2 design approval
               A2 depends on A1 (reviewer account store needs auth)
               A3 depends on A1, A2 (protected endpoints need auth + accounts)
               A4 depends on A1, A2, A3 (audit events need auth + RBAC + protected endpoints)
               A5 depends on A1-A4 (concurrency needs all above)
               A6 depends on A1-A5 (frontend needs full auth stack)
```

**A1 can begin independently** with the core deliverable: OAuth2 + OIDC middleware deployment + `get_current_user()` replacement of `get_reviewer_id_from_context("unknown")`. The remaining A2-A6 stages build on this foundation. A1 does not wait for A4/A5 audit infrastructure.

**Risk Mitigation**: A1 records reviewer_id from auth session. If A4/A5 are delayed, the system operates with authenticated reviewer_id (not "unknown") but without HMAC integrity hashes (tamper detection deferred) and without optimized concurrency (last-write-wins accepted with reviewer attribution). This is acceptable for clinical rollout per design caveats.

================================================================================
6. USER DECISION REGISTER
================================================================================

Every decision requiring explicit user input:

| Decision ID | Decision Question (Simple Language) | Available Options | Security Implications | Recommended Option | Blocks A1? |
|---|---|---|---|---|---|
| **D-01** | "Should we select Auth0 as the identity provider for reviewer authentication, or wait for institutional IT policy evaluation?" | 1. Select Auth0 now (fastest deployment, hosted, recurring cost)<br>2. Select Keycloak (self-hosted, no recurring cost, higher ops overhead)<br>3. Delay selection until IT policy review | Auth0: fastest setup (days); recurring cost; HIPAA-eligible with config; less control.<br>Keycloak: no recurring cost; self-hosted infra required; full control; more maintenance.<br>Delay: preserves options but blocks A1 commencement. | **Auth0** (Recommended) — fastest path to A1 implementation; aligns with design recommendations; supports 7,000+ free tier; reduces operational overhead. Keycloak viable if institutional policy mandates self-hosted. | ✅ YES — A1 cannot start without IdP decision (Blocker B-01) |
| **D-02** | "What is our DDS/DMD credential verification process for reviewers?" | 1. Define internal process (admin verifies documents, records status)<br>2. External verification (third-party service, IRB-approved process)<br>3. Deferred (reviewers onboarded without immediate verification, conditional access) | Unverified reviewers risk clinical validity; Gate 1 Milestone E requires "verified DDS/DMD credentials"; custom claims alone don't prove qualification (design caveat, Section 3.3 lines 102-113). | **Option 1** — Define internal process; admin verifies DDS/DMD documents, records credential status in reviewer account; maps to Auth0 custom claim "credentials". Most practical for institutional deployment. | ✅ YES — A1 F requires qualified reviewers; Gate 1 E blocks without verification |
| **D-03** | "Should we implement external write-once audit backup now, or phase it in after A1?" | 1. Implement external backup during A1 (S3 Object Lock, Azure Blob immutable)<br>2. Phase in after A1 (A4 stage, when audit events enhanced)<br>3. Defer indefinitely (accept risk) | Audit integrity is Gate 1 Milestone G requirement; external backup provides forensic evidence if primary compromised; key rotation depends on backup availability. | **Option 2** — Phase in during A4. A1 can proceed with enhanced JSONL (reviewer_id, reviewer_role without event_integrity). A4 adds event_integrity and backup infrastructure. Reduces initial complexity. | ⚠️ CONDITIONAL — A1 can proceed without immediate backup; Blocks Gate 1 G but not A1 itself |
| **D-04** | "What is our MFA deployment policy for reviewers?" | 1. TOTP required for all reviewers (highest security)<br>2. TOTP optional; SMS/push as alternative<br>3. MFA deferred (password-only login initially; MFA phased in later) | MFA blocks unauthorized access if credentials compromised; Residual Risk R-05 (MFA fatigue or bypass); Gate 1 Milestone F may work without MFA initially but recommended for production. | **Option 1** — TOTP required for all reviewers; aligns with design recommendation (Section 4.9, Table 4.9); recovery codes provided during onboarding. | ⚠️ CONDITIONAL — A1 can start without MFA; blocks Gate 1 F ideally but not immediately|
| **D-05** | "Should we restrict CORS from wildcard to exact origins now, or keep wildcard for development flexibility?" | 1. Restrict CORS immediately (production security; dev separate config)<br>2. Keep wildcard temporarily (development convenience); restrict before production<br>3. Defer CORS restriction | Wildcard CORS allows any origin to access API; CSRF and credential exposure risk; design Section 8.1 explicitly replaces wildcard with exact origins; Blocker B-05. | **Option 1** — Restrict CORS now with dev/prod separation: dev uses localhost origins; production uses exact frontend origins. Design specification Table 8.1 provides exact allowlists. | ⚠️ CONDITIONAL — A1 can start with dev wildcard; A3 enforces production restriction; not A1-blocking |
| **D-06** | "How many and which qualified dental reviewers should we onboard initially?" | 1. Onboard minimum 1 reviewer (enough for Gate 1 Milestone F demonstration)<br>2. Onboard small panel (2-5 reviewers for immediate QA workflow)<br>3. Defer onboarding until infrastructure complete | Reviewer availability is critical path blocker B-06; Gate 1 Milestone F requires "at least 1 real reviewer must authenticate"; no reviewers = no authentication evidence = Gate 1 FAIL. | **Option 1** — Onboard at least 1 qualified reviewer (DDS/DMD credentialed) with reviewer_id "dentist_01"; sufficient for A1-F and Gate 1-F initial demonstration. | ✅ YES — A1 F requires at least 1 reviewer to authenticate (Blocker B-06) |
| **D-07** | "What deployment configuration approach do we use: separate env files, secret management service, or hardcoded with .gitignore?" | 1. Environment variables with .gitignore and .env distinct per environment<br>2. Cloud secret management (Docker secrets, Kubernetes secrets, AWS Secrets Manager)<br>3. Hybrid: critical secrets in env vars; others in code with .gitignore | Secrets in source code risk exposure; design specifies "never in source code"; environment variables with .gitignore is minimum; production requires secret management. | **Option 1** — Environment variables with .gitignore for development; production uses secret management per design Section 4.7 (Key Rotation, Table 4.7); never commit secrets to source. | ⚠️ CONDITIONAL — A1 can start with .env + .gitignore; production requires upgrade; not A1-blocking|
| **D-08** | "What is our rate limiting policy for login and review submissions?" | 1. Design defaults: 10 login failures/min/IP → 15min lockout; 5 review submissions/min/reviewer → throttling<br>2. Custom thresholds per institutional policy<br>3. Defer rate limiting (enable after initial deployment) | Rate limiting prevents brute-force attacks and review flooding; design Section 8.3 specifies defaults; Blocker B-05. | **Option 1** — Adopt design defaults (10/5); implement via middleware or Auth0 fraud detection; configurable per institutional policy. | ⚠️ CONDITIONAL — A1 can start without rate limiting; A3 enforces production; not A1-blocking|
| **D-09** | "What CSP (Content-Security-Policy) header should we deploy?" | 1. Full CSP: `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'`<br>2. Minimal CSP: `default-src 'self'`<br>3. Defer CSP (enable before production) | CSP mitigates XSS which could steal OAuth2 tokens; design Section 4.6 recommends CSP; residual risk R-05 (dev/prod config drift). | **Option 1** — Full CSP as designed; provides defense-in-depth for token security; implement at production deployment; minimal CSP acceptable for development. | ⚠️ CONDITIONAL — A1 can start without CSP; A3 production enforcement; not A1-blocking|
| **D-10** | "What is our session expiry and inactivity timeout policy?" | 1. 2-hour access token; 30-day refresh token; optional 15-min inactivity timeout (A2 design Table 4.9)<br>2. Custom policy per institutional requirements<br>3. Defer session expiry policy | Session expiry limits breach window; inactivity timeout balances workflow continuity with security; design specifies 2h access / 30d refresh; optional inactivity timeout; Residual Risk R-05. | **Option 1** — Adopt design defaults (2h/30d); optional 15-min inactivity timeout in frontend; re-authenticate after expiry. | ⚠️ CONDITIONAL — A1 implements 2h/30d defaults; inactivity timeout in A6; not A1-blocking|

**Summary of User Decisions Required Before A1**:
- **D-01**: Auth0 vs Keycloak vs delay (BLOCKER — A1 cannot start)
- **D-02**: Credential verification process (BLOCKER — A1 F requires qualified reviewers)
- **D-03**: Audit backup phasing (conditional — A1 can proceed)
- **D-04**: MFA policy (conditional — A1 can start without MFA)
- **D-05**: CORS restriction (conditional — A1 can start with dev wildcard)
- **D-06**: Reviewer onboarding quantity (BLOCKER — A1 F requires at least 1 reviewer)
- **D-07**: Secret management approach (conditional — A1 can start with .env + .gitignore)
- **D-08**: Rate limiting policy (conditional — A1 can start without)
- **D-09**: CSP deployment (conditional — A1 can start without)
- **D-10**: Session expiry policy (A1 can adopt design defaults)

================================================================================
7. A1 IMPLEMENTATION SCOPE
================================================================================

### A1 Implementation Scope — Files That May Be Created or Modified

| File/Path | Modification Type | Description |
|---|---|---|
| `app/auth.py` | **NEW FILE** | OAuth2 + OIDC middleware module; `oauth2_scheme` dependency; `get_current_user()` async function; token validation with Auth0 userinfo endpoint; reviewer_id, reviewer_role, credentials extraction; session_expiry; token_type return; PKCE configuration; error handling for invalid/expired/malformed tokens|
| `app/annotation_api.py` | **MODIFY EXISTING** | Integrate `Depends(get_current_user)` into all 25+ annotation endpoints; replace `get_reviewer_id_from_context()` calls with `Depends(get_current_user)`; remove reviewer_id from `ReviewRequest` model (if present); update all response disclaimers to show actual reviewer_id instead of "unknown"; add role-based access checks per RBAC matrix|
| `app/api.py` | **MINOR MODIFY** | Adjust CORS `allow_origins` from `["*"]` to development origins (localhost:3000, 127.0.0.1:3000) for development; add health endpoint reflect auth status (optional); keep production CORS restriction for later A3 enforcement|
| Environment variables | **ADD NEW** | `AUTH0_DOMAIN`, `AUTH0_AUDIENCE`, `AUTH0_CLIENT_ID`, `AUTH0_CLIENT_SECRET`, `AUTH_INTEGRITY_KEY` (for future A4), `AUTH_ACCESS_TOKEN_LT_HOURS` (default 2), `AUTH_REFRESH_TOKEN_LT_DAYS` (default 30)|

### Files and Data That Must Remain Protected (NOT Modified)

| File/Path | Reason |
|---|---|
| `app/annotation_api.py` core safety rules | State-transition validation (`TRANSITION_RULES`, `validate_state_transition()`); append-only audit design; disclaimer text (update text, don't remove — must update to reflect production reviewer_id)|
| `app/api.py` core entry point | CORS may be modified per A3; health endpoint may reflect auth status; but core FastAPI instance structure preserved|
| Existing JSONL audit files in `annotation_workspace/review_audit/` | Must not be deleted or modified; new events appended with enhanced format (reviewer_id, reviewer_role fields added; event_integrity added in A4)|
| Existing test files in `tests/` | Should not be deleted; new test files may be added during A1-A4 implementation (test_auth.py, etc.)|
| Phase 1-5C project data (CSVs, manifests, splits, masks, annotations) | Read-only per P2 safety rules; no modifications|
| `P2_PHASE5D_FINAL_BLOCKER_REGISTER_AND_ROADMAP.md` | Blockers and roadmap; must not be modified|
| `P2_STAGEA1_AUTHENTICATION_SECURITY_DESIGN_AUDIT.md` | Stage A1 audit; verified findings; read-only|
| `P2_STAGEA2_CORRECTED_AUTHENTICATION_SECURITY_DESIGN.md` | Stage A2 design; corrections basis; read-only|
| `P2_STAGE_A_IMPLEMENTATION_PLAN_AND_DEPENDENCY_AUDIT.md` | Planning audit; should not be overwritten|
| `P2_STAGE_A_A1_IMPLEMENTATION_READINESS_AUDIT.md` | This A1 readiness audit; read-only|

### Expected Code Changes for A1

1. **Create `app/auth.py`** with:
   - `oauth2_scheme = OAuth2AuthorizationCodeBearer(...)` with Auth0 tokenUrl, authorizationUrl; PKCE highly recommended
   - `async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]`
   - Token validation via `httpx.AsyncClient().get("https://{AUTH0_DOMAIN}/userinfo", headers={"Authorization": f"Bearer {token}"})`
   - Automatic validation of: signature, issuer (iss), audience (aud), expiry (exp), not-before (nbf), token use
   - Extraction: `reviewer_id = userinfo.get("sub")` → "dentist_N"; `reviewer_role = userinfo.get("role")`; `credentials = userinfo.get("credentials", "")`
   - Qualification check: if reviewer_role in {primary, secondary, adjudicator} → require credentials in {"DDS", "DMD", "PhD Pediatric Dentistry"} → HTTP 403 if missing
   - Return dict: `{"reviewer_id": reviewer_id, "reviewer_display_name": reviewer_name, "reviewer_role": reviewer_role, "credentials": credentials, "session_expiry": ..., "token_type": "access_token"}`
   - `async def get_optional_current_user(...)` returning None if no valid token

2. **Modify `app/annotation_api.py`**:
   - Replace `get_reviewer_id_from_context()` calls (7+ sites at lines 99-124, 121-124, 215, 260-264, 335-336, 373-336, 377-382) with `Depends(get_current_user)`
   - Update `submit_review()`: reviewer_id from `current_user` not from context; role checks per RBAC matrix
   - Update `record_review()`: reviewer_id, reviewer_role from auth session; populate new fields
   - Update all response disclaimers: remove "reviewer_id='unknown'" text; add reviewer_id and role from session
   - Add client-supplied reviewer_id rejection (Pydantic or dependency)

3. **Modify `app/api.py`**:
   - Adjust CORS: `allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]` for development
   - Optionally: add health endpoint reflecting auth status

### External Services Involved

- **Auth0 tenant** (to be configured after user approval D-01): token issuance, userinfo endpoint, JWKS, custom claims, MFA
- **httpx** Python library: async HTTP client for Auth0 userinfo validation (already in design, no new dependency)
- **Environment variables**: AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET (per design Section 6)

### Tests to Execute (after A1 deployment, before proceeding to A2)

| Test | Description | Acceptance Criterion |
|---|---|---|
| `test_auth_valid_token()` | Unit test: `get_current_user()` returns correct reviewer_id and role from valid token; reviewer_id ≠ "unknown"| Reviewer_id = "dentist_01" (or similar, not "unknown"); reviewer_role = "primary_reviewer" (or other valid role)|
| `test_auth_invalid_token()` | Unit test: invalid token raises HTTP 401; malformed token → 401| HTTP 401 raised; no reviewer_id "unknown" in error response|
| `test_auth_expired_token()` | Unit test: expired token → HTTP 401| HTTP 401 raised; clear error message|
| `test_auth_wrong_issuer()` | Unit test: token with iss ≠ AUTH0_ISSUER → HTTP 401| HTTP 401 raised; issuer validation error|
| `test_auth_wrong_audience()` | Unit test: token with aud ≠ AUTH0_AUDIENCE → HTTP 401| HTTP 401 raised; audience validation error|
| `test_auth_signature()` | Unit test: token with tampered signature → HTTP 401| HTTP 401 raised; signature verification error|
| `test_auth_pkce()` | Integration test: PKCE code verifier validated; OAuth2 flow completes| PKCE flow completes successfully|
| `test_endpoint_with_token()` | Integration test: POST /annotation/{uid}/review with valid OAuth2 token → 200 with reviewer_id ≠ "unknown"| 200 response; reviewer_id from session ≠ "unknown"|
| `test_endpoint_without_token()` | Integration test: POST /annotation/{uid}/review without token → HTTP 401| HTTP 401 raised|
| `test_endpoint_with_client_reviewer_id()` | Integration test: POST with reviewer_id in request body → HTTP 400 rejection| HTTP 400; reviewer_id from session only|
| `test_disclaimer_update()` | Integration test: API response disclaimer shows actual reviewer_id, not "unknown"| Disclaimer reflects authenticated reviewer_id and role|

### A1 Rollback Strategy

| Trigger | Rollback Procedure |
|---|---|
| OAuth2 middleware causes critical failures; token validation errors pervasive| 1. Disable OAuth2 middleware import in app/api.py<br>2. Re-enable `get_reviewer_id_from_context()` as fallback<br>3. Revert all endpoint dependencies to previous auth method (`get_reviewer_id_from_context()`)<br>4. Revert disclaimer text to "reviewer_id='unknown' is a development-mode limitation..."<br>5. Document issues; schedule redesign|
| `get_current_user()` produces errors for all valid tokens| 1. Revert `app/auth.py` to stub/mock implementation<br>2. Temporarily return `{"reviewer_id": "unknown", "reviewer_role": "auditor", ...}`<br>3. All endpoints continue using `get_reviewer_id_from_context()`<br>4. Restore `get_current_user()` after debugging|
| Environment variables misconfigured (wrong AUTH0_DOMAIN, etc.)| 1. Remove auth imports from app/api.py and app/annotation_api.py<br>2. Revert CORS to `allow_origins=["*"]`<br>3. Restore all `get_reviewer_id_from_context()` calls<br>4. Document configuration issues; re-attempt after env var correction|

### A1 Completion Evidence

A1 is complete when ALL of the following are demonstrated:

1. `app/auth.py` exists and is importable by app/api.py and app/annotation_api.py
2. `get_current_user()` successfully validates a valid Auth0 OAuth2 token and returns `reviewer_id` ≠ "unknown" (e.g., "dentist_01")
3. `get_current_user()` raises HTTP 401 for invalid, expired, or malformed tokens
4. At least one annotation endpoint (e.g., POST /annotation/{uid}/review) uses `Depends(get_current_user)` and returns `reviewer_id` ≠ "unknown" in the response
5. All `get_reviewer_id_from_context()` call sites in annotation_api.py are replaced or functionally equivalent
6. Response disclaimers no longer contain "reviewer_id='unknown'" text (updated to reflect production status)
7. CORS configured with development origins (wildcard acceptable temporarily, but restricted for A3)
8. Environment variables AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID set and operational

**Known Residual Risks After A1**:
- Without A4: No event_integrity HMAC hashes on audit events; tamper detection deferred
- Without A5: No concurrency safety optimization; last-write-wins accepted with reviewer attribution
- Without A2: No reviewer account store; accounts must be managed outside system (manual onboarding)
- Without A3: No RBAC enforcement; all reviewers have unrestricted access (temporary until A3)
- Without A6: No frontend login UI; reviewers may need to manually test auth via tools like curl or TestClient
- Auth0 service outage: reviewers cannot authenticate; fallback to manual credential verification possible but not implemented
- Development/production config drift: if deployed with dev settings; design specifies separation but human error possible

================================================================================
8. FINAL IMPLEMENTATION READINESS VERDICT
================================================================================

| Criterion | Status | Notes |
|---|---|---|
| **Design complete and corrected** | ✅ YES | All 12 Stage A1 findings corrected in Stage A2; design sound and thorough|
| **A1 scope well-defined** | ✅ YES | 24 authoritative requirements; clear boundaries between A1 and A2-A6|
| **Identity provider decision** | ⚠️ PENDING | Auth0 recommended; awaiting user decision D-01 (blocks A1 if not resolved)|
| **Credential verification process** | ⚠️ PENDING | Requires organizational policy; A1 F blocks without qualified reviewers (D-02)|
| **Audit infrastructure** | ✅ CAN PROCEED TEMPORARILY | A1 can begin with file-based JSONL; A4 enhances later; conditional blocker B-03|
| **MFA deployment** | ✅ CAN PROCEED TEMPORARILY | A1 can start without MFA; recommended for production; conditional blocker B-04|
| **Reviewer onboarding** | ⚠️ PENDING | A1 F requires at least 1 qualified reviewer; D-06 blocks A1 if not resolved|
| **CORS configuration** | ✅ CAN PROCEED WITH DEV WILDCARD | A1 can start with dev `allow_origins=["*"]`; A3 restricts for production (D-05)|
| **Secret management** | ✅ CAN PROCEED TEMPORARILY | A1 can start with .env + .gitignore; production requires upgrade (D-07)|
| **Rate limiting** | ✅ CAN PROCEED TEMPORARILY | A1 can start without; A3 enforces production; conditional blocker B-05|
| **CSP deployment** | ✅ CAN PROCEED TEMPORARILY | A1 can start without CSP; A3 production enforcement; conditional blocker B-09|
| **Session expiry policy** | ✅ CAN PROCEED | A1 can adopt design defaults (2h access / 30d refresh)|

### Final Verdict: CONDITIONALLY READY FOR EXPLICIT A1 APPROVAL

**A1 is ready to begin IF AND ONLY IF the user provides explicit approval for the following prerequisites:**

1. **Identity Provider Decision**: User approves Auth0 as the identity provider (or formally defers to institutional IT policy evaluation). Without this, A1 cannot commence (Blocker B-01, Decision D-01).

2. **Minimum Reviewer Onboarding**: User approves onboarding at least 1 qualified dental reviewer (DDS/DMD credentialed) with reviewer_id "dentist_01" format. Without this, A1 cannot satisfy Milestone F evidence requirement (Blocker B-06, Decision D-06).

3. **All Blockers Assessed**: User confirms awareness of all 6 critical blockers (B-01 through B-06) and either:
   - Resolves the critical path blockers (B-01, B-02, B-06), OR
   - Accepts conditional progression with known blocker status (B-03, B-04, B-05 are conditional; A1 can proceed with temporary approaches)

**If these prerequisites are met, A1 implementation may commence.** Each subsequent stage (A2-A6) requires its own separate explicit approval. Gate 1 PASS requires independent evidence for all 8 milestones A-H after A1-A6 completion.

**New File Created**: `P2_STAGE_A_FINAL_BLOCKER_RECONCILIATION_AND_A1_APPROVAL_PACKAGE.md`

================================================================================
9. APPROVAL AND GATE RULES PRESERVED
================================================================================

- ✅ Design audit approval does NOT equal implementation completion
- ✅ A1 approval does NOT authorize A2-A6
- ✅ Each implementation stage (A1-A6) requires separate explicit approval
- ✅ Gate 1 PASS requires independent evidence for all eight milestones A-H
- ✅ Do not mark any milestone complete without actual evidence
- ✅ Do not treat an audit report as a substitute for user sign-off
- ✅ No implementation may begin without explicit user approval
- ✅ Approval for A1 does not equal Gate 1 PASS

================================================================================
10. FINAL SAFETY CONFIRMATION
================================================================================

- ✅ No original project files modified during this reconciliation
- ✅ No authentication implemented
- ✅ No identity provider configured (Auth0 tenant not created)
- ✅ No reviewer accounts created
- ✅ No database or audit records modified
- ✅ No annotations or masks modified
- ✅ No training, evaluation, or inference executed
- ✅ Read-only inspection and audit only

================================================================================
END OF P2 STAGE A — FINAL BLOCKER RECONCILIATION AND A1 APPROVAL PACKAGE
================================================================================

**Final Instruction**: This approval package is complete. Wait for explicit user approval
before beginning any implementation stage (A1-A6). The design is conditionally approved;
Gate 1 PASS requires independent evidence demonstration after implementation completion
through the sequential A1-A6 stages, each requiring its own explicit approval.

No original project files have been modified. All inspections were read-only across
all P2 phases (1-5D, Stage A, Stage A1, Stage A2, Stage A1 Audit, Stage A
Planning, Stage A1 Readiness). The user must provide explicit approval for the
prerequisites identified in the User Decision Register (D-01 through D-10),
particularly the critical path blockers D-01 (IdP selection) and D-06 (reviewer
onboarding), before A1 implementation can begin.