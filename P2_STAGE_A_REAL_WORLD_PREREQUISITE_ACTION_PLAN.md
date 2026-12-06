P2 STAGE A — REAL-WORLD PREREQUISITE ACTION PLAN
================================================================================

STRICTLY PLANNING ONLY — NO IMPLEMENTATION

================================================================================
SAFETY AND SCOPE
================================================================================
- Planning-only document; no implementation authorization granted
- No source-code modifications
- No Auth0 account creation or configuration
- No reviewer account creation
- No database or audit-log modification
- No dataset, annotation, mask or checkpoint modification
- No training, evaluation, or inference execution
- No A1–A6 implementation
- No fake identities, credentials, or consent claims
- No changes to protected project data
- Zero original project files modified across all Stage A audit tasks
- All content based on strictly read-only inspection of existing documents
- This document is planning guidance only — does not authorize any stage

================================================================================
TASK 1: D-01 — IDENTITY PROVIDER PRACTICAL SETUP CHECKLIST
================================================================================

### Based on: P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md, P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md, P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md

### Current Status: USER ACTION REQUIRED — Auth0 not configured; decision pending

### Account and Tenant Creation Requirements (User Action)
| Step | Action Required By | Details |
|---|---|---|
| 1.1 | User / Institutional IT | Select Auth0 as identity provider (or institutional alternative). This decision must be explicitly recorded before any technical steps proceed. |
| 1.2 | User / Institutional IT | If Auth0 selected: Create Auth0 tenant/account. Free tier available (up to 7,000 active users). Enterprise tier for HIPAA/BAA compliance if needed. |
| 1.3 | User / Institutional IT | If institutional IdP selected: Configure federation metadata, OIDC discovery document, or SAML settings per institutional policy. |
| 1.4 | **User must explicitly decide** | No technical steps proceed until D-01 decision is recorded. See P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md section 5 for exact authorization conditions. |

### Application Registration (User Action After D-01 Decision)
| Step | Action Required By | Details |
|---|---|---|
| 1.4 | User / Institutional IT | If Auth0: Register new application in Auth0 dashboard. Note: `AUTH0_AUDIENCE` = API identifier (e.g., `https://your-fastapi-app.com`). `AUTH0_DOMAIN` = tenant domain (e.g., `your-auth0-domain.com`). |
| 1.5 | User / Institutional IT | If Auth0: Set application type = "Regular Web Application". Note: Auth0 recommends Authorization Code Flow + PKCE for SPA or native, but design specifies Authorization Code Flow for this FastAPI backend project. |
| 1.6 | User / Institutional IT | If Auth0: Record `AUTH0_CLIENT_ID` (from Auth0 application) and `AUTH0_CLIENT_SECRET` (rotated every 90 days per design Section 6). Client secret must never be in source code — environment variable only, .gitignore protected. |

### Allowed Callback and Logout URLs (User Action After D-01 Decision)
| Step | Action Required By | Details |
|---|---|---|
| 1.7 | User / Institutional IT | If Auth0: Configure `AUTHORIZED REDIRECT URIs`. Must exactly match frontend callback URLs. Design specifies development origins: `http://localhost:3000`, `http://127.0.0.1:3000`. No wildcard origins permitted. |
| 1.8 | User / Institutional IT | If Auth0: Configure `AUTHORIZED LOGOUT URI`. Post-logout redirect URL for A6 frontend. Must match Auth0 configuration exactly. |
| 1.9 | **User must explicitly configure** | After D-01 decision recorded, configure these URLs before A1 commencement. CORS wildcard `["*"]` temporarily acceptable in dev but restricted for A3 enforcement (design Section 8.1). |

### Required Environment Variables (7 New Vars — User Configuration After D-01)
| Variable | Value | Source/Notes |
|---|---|---|
| `AUTH0_DOMAIN` | Auth0 tenant domain (e.g., `your-auth0-domain.com`) | Must match Auth0 account; environment variable; never in source code; .gitignore protected |
| `AUTH0_AUDIENCE` | API identifier (e.g., `https://your-fastapi-app.com`) | Must match Auth0 application settings; environment variable; never in source code |
| `AUTH0_CLIENT_ID` | Auth0 application client ID | Environment variable; never in source code; used at OAuth2 authorization endpoint |
| `AUTH0_CLIENT_SECRET` | Auth0 application client secret | Environment variable; never in source code; rotated every 90 days; must never be committed to source |
| `AUTH_INTEGRITY_KEY` | HMAC-SHA256 key for audit event integrity | A4 design; environment variable; never in source code; rotated every 90 days; generated securely (32-byte random) |
| `AUTH_ACCESS_TOKEN_LT_HOURS` | Access token lifetime in hours | A1 design default: `2`; environment variable; never in source code |
| `AUTH_REFRESH_TOKEN_LT_DAYS` | Refresh token lifetime in days | A1 design default: `30`; environment variable; never in source code |

### Development versus Production Configuration
| Aspect | Development Mode | Production Mode |
|---|---|---|
| **CORS** | `allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]`; wildcard `["*"]` temporarily acceptable | `allow_origins` exact frontend origins only; no wildcard ever; HTTPS enforcement; A3 enforces before production |
| **Auth0 Configuration** | May use test/development settings; no MFA required for initial testing | Production Auth0 configuration; MFA enabled (TOTP/SMS/push); client secret rotated every 90 days; no test settings |
| **Token Validation** | May use relaxed validation for development testing | Full validation: signature, issuer (AUTH0_ISSUER), audience (AUTH0_AUDIENCE), expiry (exp), not-before (nbf), token use (access vs ID) |
| **CSP** | Minimal `default-src 'self'` or none | Full CSP: `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'` |
| **MFA** | Optional or stubbed for developer workflow | Recommended TOTP for all reviewers; recovery codes; admin reset procedure; enforced before production |
| **Rate Limiting** | May be disabled or reduced thresholds for development usability | Design defaults: 10 login failures/min/IP → 15min lockout; 5 review submissions/min/reviewer → throttling; enforced at production |
| **Session Expiry** | 2h access / 30d refresh defaults; inactivity timeout may be disabled | 2h access / 30d refresh enforced; optional 15-min inactivity timeout in A6; re-authentication required after expiry |

### Secret Storage Requirements (User Responsibility)
| Secret | Storage Method | Protection |
|---|---|---|
| `AUTH0_CLIENT_SECRET` | Environment variable only; never in source code | .gitignore patterns enforce non-commit; pre-commit hooks; CI/CD secret scan |
| `AUTH_INTEGRITY_KEY` | Environment variable only; never in source code | Same as above; generated via `openssl rand -hex 32`; rotated every 90 days per A4 design |
| `AUTH0_DOMAIN`, `AUTH0_AUDIENCE`, `AUTH0_CLIENT_ID` | Environment variables only; never in source code | Same protection as above |
| **Never commit** | `.env` file, any source code file, configuration files | .gitignore must protect `*.env`; add `.env*` to global gitignore; use environment variable injection at deployment |

### Token Validation Requirements (Design Specification)
| Validation | How Validated | Design Reference |
|---|---|---|
| **Signature** | Automatic via httpx userinfo endpoint call to `https://{AUTH0_DOMAIN}/userinfo` | P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md Section 3.4 (get_current_user()) |
| **Issuer (iss)** | Must match `AUTH0_ISSUER` = `https://{AUTH0_DOMAIN}/` or configured value | Explicitly checked in `get_current_user()` (Section 4.7) |
| **Audience (aud)** | Must match `AUTH0_AUDIENCE` environment variable | Explicitly checked in `get_current_user()` |
| **Expiry (exp)** | Must be future timestamp; past expiry rejected | Automatic via httpx; 'exp' claim standard |
| **Not-before (nbf)** | Must not be in future; past nbf rejected | Automatic via httpx |
| **Token use** | Must be "access_token" (not "id_token") | Manually checked in `get_current_user()` (critical distinction, Section 233-244) |

### Security Configuration (Design-Specified)
| Configuration | Requirement | Enforced By |
|---|---|---|
| **PKCE** | Authorization Code Flow + PKCE highly recommended | Design Section 3.4; `oauth2_scheme` in `app/auth.py` |
| **CORS restriction** | Dev: localhost origins; Prod: exact frontend origins; no wildcard in prod | Design Section 8.1 Table 8.1; A3 enforces production |
| **HTTPS** | Required for production; development may use HTTP | Design Section 8.2; reverse proxy configuration |
| **MFA** | Recommended for production; A2 E implements onboarding | Design Section 4.9; A2 E stage |
| **Token rotation** | Client secret every 90 days; integrity key every 90 days | Design Section 4.7 Table 4.7; A4 design |
| **Audit integrity** | event_integrity HMAC hash; external backup A4/A5 | Design Sections 6-8; A4/A5 stages |

### User Action Items for D-01 (Prioritized)
| Priority | Action | Responsible | Dependency | Evidence Required |
|---|---|---|---|---|
| 1 | Explicitly select Auth0 or alternative IdP | User | None — decision gate | User sign-off recorded |
| 2 | If Auth0: Create tenant/application | User / IT | Decision 1 | Auth0 dashboard confirmation |
| 3 | If Auth0: Configure redirect/Logout URLs | User / IT | Decision 1 | URL configuration in Auth0 |
| 4 | Set 7 environment variables | User / DevOps | Decisions 1-2 | `.env` file (protected by .gitignore) with all 7 vars |
| 5 | Verify token validation logic | Dev | All above | Unit tests A1-TEST-001 through A1-TEST-005 pass |
| 6 | Configure dev CORS `["http://localhost:3000", "http://127.0.0.1:3000"]` | Dev | Decision 1, 4 | FastAPI startup with CORS middleware |
| 7 | Document security configuration | User / SecOps | All above | Configuration checklist completed |

---

================================================================================
TASK 2: D-06 — QUALIFIED REVIEWER RECRUITMENT AND ONBOARDING PLAN
================================================================================

### Based on: P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md, P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md, P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md

### Current Status: PENDING EXTERNAL PREREQUISITE — No reviewer identified

### Suitable Institutions or Departments to Approach
| Institution Type | Specific Departments/People | Rationale |
|---|---|---|
| **Dental Schools** | Department of Operative Dentistry, Department of Pediatric Dentistry, Department of Dental Public Health | Faculties have DDS/DMD-qualified staff; academic appointment possible; willingness to participate in QA activities |
| **Private Dental Practices** | Practice owners, associate dentists, office managers | Practicing dentists with clinical QA experience; may seek professional development opportunities; established patient base |
| **Dental Associations** | State dental association members, section on dental quality assurance | Professional network; established credibility; group participation possible |
| **Hospital Dental Departments** | Hospital-based dental staff, maxillofacial surgery associates | Clinical experience; institutional review board (IRB) familiarity; potential for broader impact |
| **Academia (Non-Dental)** | Medical schools, public health programs with clinical components | Interdisciplinary QA experience; research methodology familiarity; potential crossover interest |

### Professional Invitation Message
```
Subject: Invitation to Participate in Dental Caries Quality Assurance System

Dear Dr. [Name],

I am writing to invite you to participate in a pilot quality assurance system for dental caries assessment being developed by [institution/organization name]. 

The system aims to standardize dental caries evaluation through a digital platform that supports reviewer authentication, credential verification, and blinded evaluation workflows. Your expertise as a [DDS/DMD] professional would be invaluable to the development and testing of this system.

**Participation would involve:**
- Completing a brief onboarding process (approximately 30 minutes)
- Authenticating via secure OAuth2/OIDC identity provider
- Reviewing and evaluating de-identified dental case images (estimated 2-3 hours total over the pilot period)
- Providing feedback on the review workflow and credential verification process
- Possibly serving as a reference reviewer for future evaluations

**Time commitment:** Approximately 4-6 hours total over the 3-month pilot period.

**Your participation would be:**
- Completely voluntary
- Confidential (de-identified cases only)
- Recognized in system documentation (with your permission)
- Compensated with [honorarium/stipend if applicable, or "recognition contribution"]

**Credential verification:** We will verify your DDS/DMD qualifications through [institutional process], and your credentials will be securely recorded in the system with your consent.

**Next steps:** If you are interested, please reply to this email or contact [name/email] to schedule a brief 15-minute introductory call to discuss the opportunity further.

We believe your participation would significantly contribute to improving dental caries assessment quality, and we would be honored to have you as part of our pilot reviewer panel.

Respectfully,
[Your Name]
[Your Title]
[Contact Information]
```

### Qualification Verification Checklist
| Verification Element | Required Evidence | Recording Method |
|---|---|---|
| **DDS Degree** | Copy of dental diploma/degree certificate; degree number; issuing university; graduation year | Scanned copy retained per institutional retention policy (7-year clinical record standard); mapped to Auth0 `"credentials"` custom claim |
| **DMD Degree** | Copy of dental diploma/degree certificate; degree number; issuing university; graduation year | Same as DDS; same recording method |
| **State License** | Current state dental license number; issuing authority; license status (active/expired/suspended) | License verification through state dental board website; status recorded per reviewer |
| **Board Certification** (if applicable) | Board certification number; certifying board; expiration date (if applicable) | Certification body verification; status recorded; mapped to Auth0 `"credentials"` if applicable |
| **Good Standing** | Letter from state dental board confirming good standing; or confirmation from employer/school | Documented per reviewer; retained per retention policy |

### Consent and Participation Requirements
| Requirement | Detail | Documentation |
|---|---|---|
| **Informed Consent** | Reviewer acknowledges participation is voluntary; de-identified cases only; right to withdraw at any time | Signed consent form or email acknowledgment; retained per institutional policy |
| **Data Processing Consent** | Reviewer consents to data processing per institutional privacy policy; scope of review activity acknowledged | Consent form; mapped to authentication event recording |
| **Conflict-of-Interest Declaration** | Reviewer declares any conflicts related to evaluated cases or institutions | Declaration form; stored with reviewer record |
| **Photography/Recording Consent** (if applicable) | If any case photography/recording involved | Separate consent form; stored with case records |
| **Credentials Consent** | Reviewer consents to credentials being recorded in Auth0 `"credentials"` custom claim and associated audit events | Consent form; reviewer can request status update at any time |

### Reviewer Identity Mapping
| Scenario | Reviewer_id Format | Source |
|---|---|---|
| **Provisional A1 mapping** | `{role_prefix}{counter}` e.g., `"dentist_01"`, `"dentist_02"` | `_map_external_to_internal()` function: role_prefix + hash-based counter |
| **Role-based prefix** | `primary_reviewer` → `"dentist_"`<br>`secondary_reviewer` → `"dentist_"`<br>`adjudicator` → `"adjudicator_"`<br>`auditor` → `"auditor_"`<br>`administrator` → `"admin_"` | Design Section 3.4 pseudocode |
| **Definitive A2 E mapping** | Stored in reviewer account database; authoritative source | A2 E establishes reviewer account store; overrides provisional A1 mapping |
| **`dentist_01` format** | Proposed identifier only; actual N generated by admin system counter | Design documentation; not tied to any actual person until identified |

### Evidence Needed for Gate 1 Milestones
| Milestone | Required Evidence | Status in A1 |
|---|---|---|
| **Milestone E** (verified credentials) | At least 1 qualified reviewer account with verified DDS/DMD credentials. Design caveat: `"credentials": "DDS"` custom claim alone does NOT prove qualification — independent verification process required. | ❌ Not satisfiable during A1 alone; requires D-02 resolution before Gate 1 demonstration |
| **Milestone F** (reviewer authentication) | At least 1 real reviewer must authenticate and submit a review via implemented system. Evidence: reviewer authenticates via OAuth2 + PKCE, receives JWT, calls POST /annotation/{uid}/review, response includes `reviewer_id` ≠ "unknown" (e.g., "dentist_01"), audit event records reviewer identity from auth session. | ✅ satisfiable during A1 once D-06 resolved (1 reviewer authenticates) |

### D-06 Action Items (Prioritized)
| Priority | Action | Responsible | Dependency | Evidence Required |
|---|---|---|---|---|
| 1 | Identify at least 1 qualified DDS/DMD reviewer | User / Recruiter | None — external process | Reviewer identification confirmation; DDS/DMD credentials |
| 2 | Send professional invitation message | User / Recruiter | Decision 1 | Email sent; response received |
| 3 | Conduct qualification verification | User / Verifier | Decision 2, reviewer availability | Verification checklist completed; evidence collected |
| 4 | Obtain informed consent | User / Reviewer | Decisions 2-3 | Signed consent form or email acknowledgment |
| 5 | Create reviewer account via admin API | User / Dev | Decisions 2-4 | API POST /admin/reviewers/ execution; reviewer_id "dentist_N" generated |
| 6 | Send activation email | User / System | Decision 5 | Email sent to reviewer with onboarding instructions |
| 7 | Record first login | System | Decision 6 | Auth0 OAuth2 + PKCE token exchange; reviewer identity extracted from JWT `sub` claim |
| 8 | Map reviewer to `"dentist_N"` format | System | Decision 5 | Reviewer_id recorded in system; format matches `"dentist_N"` |
| 9 | Document for Gate 1 F evidence | User / QA | Decisions 5-8 | Test client authentication; API call; response includes `reviewer_id` ≠ "unknown"; audit event verified |

---

================================================================================
TASK 3: D-02 — CREDENTIAL VERIFICATION PRACTICAL WORKFLOW
================================================================================

### Based on: P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md, P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md, P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md, P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT.md

### Current Status: CONDITIONAL — A1 can begin with risk acknowledgment; Gate 1 E blocks without verified credentials

### Who Should Verify Credentials
| Verifier Type | Qualifications | Scope | Rationale |
|---|---|---|---|
| **Institutional Admin Staff** | Trained in DDS/DMD credential verification; familiar with state dental board requirements | All reviewer credentials for the institution | Consistent process; institutional accountability; scalable to multiple reviewers |
| **IRB-Approved Third Party** | Independent verification service with HIPAA/BAA compliance; experienced in clinical credential verification | Independent validation; reduces institutional bias; suitable for multi-institution projects | Higher cost; slower turnaround; suitable for central verification role |
| **Combined Approach** | Admin staff for initial verification; third party for periodic re-verification | Balance of institutional control and independent validation | Recommended for sustained operation; admin handles onboarding, third party handles re-verification every 2-3 years |

### Required Evidence
| Evidence Type | Format | Retention | Recording Method |
|---|---|---|---|
| **DDS/DMD Diploma** | Scanned copy of degree certificate; degree number; issuing institution; graduation year | 7-year clinical record standard (per design) | Stored in reviewer record; mapped to Auth0 `"credentials"` custom claim |
| **State License** | License number; issuing authority; current status (active/expired/suspended) | Per state requirements (typically 7-10 years); verified via state dental board website | License status recorded per reviewer; mapped to Auth0 `"credentials"` claim |
| **Board Certification** (optional) | Certification number; certifying body; expiration date | Per certifying body requirements; if applicable | Recorded per reviewer; optional mapping to Auth0 `"credentials"` |
| **Good Standing Confirmation** | Letter from state dental board or employer confirming good standing | Per institutional policy; typically 1-3 years | Documented per reviewer; supports credential status |

### How Verification Status Is Recorded
| Status Category | Auth0 `"credentials"` Value | Meaning | When Used |
|---|---|---|---|
| **Verified** | `"DDS"` or `"DMD"` or `"PhD Pediatric Dentistry"` | Credentials independently verified per process above | A1 conditional commencement (risk acknowledged); Gate 1 E requirement |
| **Unverified** | `""` (empty string) | Reviewer onboarded; credential verification process in progress; not yet completed | A1 conditional commencement (risk acknowledged); reviewer may participate with acknowledgment |
| **Pending** | `""` (empty string) with noted timeline | Verification initiated; not yet complete; target date documented | A1 commencement with plan for verification before Gate 1 E demonstration |

### What Must Be Completed Before Gate 1 PASS
| Requirement | Detail | Status |
|---|---|---|
| **Verified DDS/DMD credentials** | At least 1 reviewer account with independently verified DDS/DMD credentials; not just Auth0 custom claim | ❌ Required before Gate 1 E passes; design caveat explicit: "DDS/DMD credential validation explicitly stated NOT to be proven by custom claim alone; independent credential-verification process required." |
| **Verification workflow documented** | Written process for who verifies, what evidence accepted, how status recorded, categories (verified/unverified/pending), process for upgrading status | ✅ Required before A1 commencement if conditional pathway accepted; documented in D-02 decision |
| **Upgrade process defined** | How reviewer credential status moves from unverified → verified (re-verification, expiration, etc.) | ✅ Required before A1 commencement if conditional pathway accepted; part of D-02 decision |
| **Gate 1 E evidence package** | At least 1 qualified reviewer account with verified DDS/DMD credentials; documentation of verification process; audit records | ❌ Not achievable during A1 alone; required before Gate 1 demonstration |
| **All D-02 through D-10 conditional prerequisites acknowledged** | User acknowledges risk; documents verification plan; accepts conditional progression | ✅ Required before A1 commencement with conditional progression |

### D-02 Action Items (Prioritized)
| Priority | Action | Responsible | Dependency | Evidence Required |
|---|---|---|---|---|
| 1 | Define verification workflow | User / QA Lead | None — decision document | Workflow document: who verifies, what evidence, categories, upgrade process |
| 2 | Acknowledge Gate 1 E risk | User | Decision 1 | Written risk acknowledgment; understanding that unverified reviewers risk clinical validity |
| 3 | Document verification plan | User / QA Lead | Decision 1 | Plan for how credentials will be verified before Gate 1 E demonstration; may include target date, responsible party, evidence types |
| 4 | May onboard initially unverified reviewers | User / Recruiter | Decisions 1-3 | Reviewers onboarded with `"credentials": ""`; plan to verify before Gate 1 E demonstration |
| 5 | Establish upgrade process | User / QA Lead | Decision 1 | How reviewer moves from unverified → verified; re-verification schedule; expiration handling |
| 6 | Document for Gate 1 evidence | User / QA Lead | Decisions 1-5 | Verification records per reviewer; process documentation; ready for Gate 1 demonstration |

---

================================================================================
TASK 4: EXECUTION ROADMAP
================================================================================

### Action Table

| Step | Action | Responsible Person | Dependency | Completion Evidence |
|---|---|---|---|---|
| **User Actions** (must happen before A1 commencement) | | | | |
| 1 | Explicitly approve D-01: Identity Provider selection | User | None — gate decision | User sign-off recorded; D-01 decision documented |
| 2 | Explicitly approve D-06: Reviewer onboarding | User | None — gate decision | User sign-off recorded; at least 1 qualified reviewer identified |
| 3 | Define D-02 credential verification workflow | User / QA Lead | Decisions 1-2 | Workflow document; risk acknowledgment |
| 4 | Acknowledge Gate 1 E risk (D-02) | User | Decisions 1-3 | Written risk acknowledgment |
| 5 | Document verification plan (D-02) | User / QA Lead | Decisions 1-4 | Plan document; target date for verification before Gate 1 E |
| 6 | Document D-03 through D-10 conditional status | User / PM | Decisions 1-5 | Checklist with status (READY/CONDITIONAL/PENDING) for each |
| **External Reviewer Actions** (identified during A1 planning) | | | | |
| 7 | Identify qualified DDS/DMD reviewer | User / Recruiter | Decision 2 | Reviewer identification confirmation; DDS/DMD credentials |
| 8 | Send professional invitation | User / Recruiter | Decision 2 | Email sent; reviewer response received |
| 9 | Conduct qualification verification | User / Verifier | Decisions 7-8 | Verification checklist completed; evidence collected |
| 10 | Obtain informed consent | User / Reviewer | Decisions 8-9 | Signed consent form or email acknowledgment |
| **Future Developer Implementation Tasks** (A1 stage, after approvals) | | | | |
| 11 | Create `app/auth.py` with OAuth2 + OIDC middleware | Dev | All user approvals (1-6) | `app/auth.py` importable; `get_current_user()` functional; A1 acceptance criteria 1-2 pass |
| 12 | Integrate `Depends(get_current_user)` into annotation endpoints | Dev | Decision 11 | 7+ `get_reviewer_id_from_context()` call sites replaced; disclaimers updated; A1 acceptance criteria 3-5 pass |
| 13 | Adjust CORS from `["*"]` to dev origins in `app/api.py` | Dev | Decision 1 | `allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]` in FastAPI |
| 14 | Add 7 environment variables to deployment | Dev / DevOps | Decisions 1-2 | `.env` file with AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, AUTH_INTEGRITY_KEY, AUTH_ACCESS_TOKEN_LT_HOURS, AUTH_REFRESH_TOKEN_LT_DAYS; .gitignore protected |
| 15 | Implement rollback procedures | Dev | All above | Rollback script documented; 4 rollback conditions; JSONL audit integrity verified |
| 16 | Implement security acceptance tests | Dev | All above | A1-TEST-001 through A1-TEST-016; coverage ≥ 80% (or as specified) |
| 17 | Deploy A1 with conditional progression | Dev / DevOps | All user approvals + external reviewer onboarding | A1 deployment; `reviewer_id` ≠ "unknown" in API responses; at least 1 reviewer authenticates |

### Dependency Chain Summary
```
User Approvals (1-5)
    ↓
External Reviewer Onboarding (7-10)
    ↓
Developer Implementation (11-17)
    ↓
A1 Commencement + Gate 1 F Evidence
    ↓
D-02 Verification Process Complete → Gate 1 E Evidence
    ↓
Gate 1 PASS (all 8 milestones A-H after A1-A6 completion)
```

### Unresolved External Dependencies (Clearly Identified)
| Dependency | Who Must Act | By When | Consequence if Unresolved |
|---|---|---|---|
| D-01: Identity Provider selection | User | Before A1 commencement | A1 cannot start; no authentication architecture |
| D-06: Reviewer identification and onboarding | User / Recruiter | Before A1 commencement | A1 has auth capability but no authenticated users; Gate 1 F FAIL |
| D-02: Credential verification workflow | User / QA Lead | Before A1 commencement (conditional) | A1 can begin conditionally; Gate 1 E blocks without verified credentials |
| D-03: Audit backup configuration | Dev / A4 stage | After A1 commencement; A4 enhances later | A1 proceeds with file-based JSONL; risk mitigated by A4 timeline |
| D-04: MFA policy | User / SecOps | Before production deployment | A1 starts without MFA; MFA phased in A2-A6 |
| D-05: CORS production restriction | Dev / A3 stage | Before production deployment | A1 starts with dev wildcard; A3 enforces production |
| D-07: Secret management upgrade | Dev / DevOps | Before production deployment | A1 starts with .env + .gitignore; production upgrade later |
| D-08: Rate limiting implementation | Dev / A3 stage | After initial deployment, before production | A1 starts without; A3 implements defaults (10/5) after |
| D-09: CSP deployment | Dev / A3 stage | Before production deployment | A1 starts without CSP; A3 enforces at production |
| D-10: Session expiry (2h/30d) | Dev | A1 commencement (already complete) | A1 implements design defaults immediately; no additional requirement |

---

================================================================================
TASK 5: DELIVERABLE
================================================================================

### New File Created: `P2_STAGE_A_REAL_WORLD_PREREQUISITE_ACTION_PLAN.md`

### Document Control
| Property | Value |
|---|---|
| **Author** | P2 Stage A audit team |
| **Based on** | P2_STAGE_A_D01_D06_FINAL_DECISION_PACKAGE.md, P2_STAGE_A_FINAL_PREREQUISITE_CLOSURE_PACKAGE.md, P2_STAGE_A1_FINAL_TECHNICAL_SPECIFICATION_FREEZE.md, P2_STAGE_A_FINAL_USER_DECISION_AND_A1_READINESS_AUDIT.md |
| **Date** | Sat Dec 05 2026 |
| **Version** | 1.0 |
| **Security Classification** | STRICTLY PLANNING ONLY — NO IMPLEMENTATION AUTHORIZATION |
| **Approved by** | Explicit user sign-off required before any implementation stage |
| **Dependencies** | D-01 (IdP) and D-06 (Reviewer Onboarding) must be resolved via explicit user approval before A1 begins; all other D-02 through D-10 have conditional pathways |

### Confirmation: No Original Project Files Modified
**Absolute confirmation**: Throughout this Real-World Prerequisite Action Plan task, **zero** original project files were modified. All content is planning guidance based on strictly read-only inspection across all P2 phases (1-5D, Stage A, Stage A1, Stage A2, Stage A1 Audit, Stage A Planning, Stage A1 Readiness, and all preceding Stage A audit tasks).

The only new file created is `P2_STAGE_A_REAL_WORLD_PREREQUISITE_ACTION_PLAN.md`.

Specifically verified:
- No modifications to `app/api.py`, `app/annotation_api.py`, or any source code files
- No modifications to environment files, .env, or configuration files
- No database or JSONL audit file modifications
- No dataset, mask, annotation, or checkpoint modifications
- No training, evaluation, or inference execution
- No Auth0 tenant creation or configuration
- No reviewer account creation
- No invention of reviewer identities or credentials (all requirements documented based on existing design specifications only)
- No authentication implementation

The only new files created across all Stage A audit tasks (17 total, including this one):
1-16. Previous files from earlier tasks
17. `P2_STAGE_A_REAL_WORLD_PREREQUISITE_ACTION_PLAN.md` — This real-world prerequisite action plan

### Final Instruction
This prerequisite action plan is complete. It provides a practical roadmap for resolving the two critical path blockers (D-01 and D-06) and clarifies the D-02 dependency. However, **no implementation authority is granted** — the user must provide explicit approval for D-01 and D-06 before A1 implementation can commence. All other decisions have conditional pathways permitting A1 to commence while resolved in parallel stages.

**A1 is PENDING USER APPROVAL for D-01 and D-06. Without these, A1 cannot commence.**

================================================================================
END OF P2 STAGE A — REAL-WORLD PREREQUISITE ACTION PLAN
================================================================================