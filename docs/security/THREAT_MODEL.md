# Threat Model — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | Close-out Handover Version (re-verified 2 Jan 2027 on `main` `e9d42ac`: includes PRs #143–#216: engine token `TD-13`, `DatabaseCache` `PR #150`, semantic removal `NEW-29`, `APR-47` readiness controls, `NEW-46` Ready→Draft demotion, `NEW-50` immutable version tables & triggers, `NEW-52` stale-Accept block, `NEW-40` 90-day lab validity & lot scoping, and `NEW-54` disabled-by-default dictionary toggle) |
| **Methodology** | STRIDE Framework + OWASP Top 10:2021 + Baseline v2.2 §14.3 Threat-Focused Architecture |
| **Governing Baseline** | [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §14; [`../ARCHITECTURE.md`](../ARCHITECTURE.md) §3, §6, §7 |

---

## 1. Scope & System Architecture

InChi Pilot Gateway is a private, internal decision-support web application for authorised BNCS users. This threat model evaluates the software architecture, inter-service communication, data flows, and trust boundaries defined in [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md) and governed by Baseline v2.2.

```
[ Browser (Untrusted Client) ]
       │  Single Origin (http://localhost:3000)
───────┼─────────────────────────────────────────────────────────────
       ▼  TRUST BOUNDARY 1 (Edge / Single-Origin Reverse Proxy)
[ Next.js Server (Node.js) ]
  • Client Component rendering (demo fallback & unvalidated next redirect removed #126)
  • Proxies /api/v1/ to Django (TD-09); middleware.ts removed (NEW-07, #113)
  • Injects security headers + CSP + COOP + X-DNS-Prefetch-Control (ISSUE-028, #113)
  • NO Route Handlers, NO Server Actions, NO Secrets (TD-10)
───────┼─────────────────────────────────────────────────────────────
       ▼  TRUST BOUNDARY 2 (Application & Authorization Authority)
[ Django 5.2 LTS + DRF Application Layer ]
  • SessionAuthentication + CSRF Validation (TD-05, TD-06, ISSUE-011 #118)
  • Failed Login Rate Limiting (`LoginView`-only, `5/min` per worker, merged #108)
  • RBAC & Object-Level Checks (accounts/policy.py; audit scoping PR #110 confirmed)
  • Transactional & Automatic 403 Audit Logging (M10, TD-03, PR #87/#109/#118)
  • NO self-registration: anonymous register/verify routes removed (PR #83, D-12)
───────┼─────────────────────────────────────────────────────────────
       ├──────────────────────────────────────────┐
       ▼ TRUST BOUNDARY 3                         ▼ TRUST BOUNDARY 4
[ FastAPI Matching Engine (TD-11) ]        [ PostgreSQL 17 + pgvector ]
  • Stateless, NO DB access (TD-02)          • Persistent relational store
  • X-Engine-Token auth (TD-13, #180/#181)    • PBKDF2 passwords enforced in Admin
  • Deterministic rules-only MVP (v2.2 §9,      and API provisioning (PR #84/#109)
    D-21; contract 0.8.0 / rules r8; #212)    • DB triggers block UPDATE/DELETE on
  • Dictionary attributes OFF by default        AuditEvent, BuyerRequirementVersion,
    (NEW-54 / APR-14)                           SupplierVersion & ProductVersion (TD-03, NEW-50)
  • Fail-closed on error: Failed run +
    audit error ref, NO fallback (D-26)
```

---

## 2. Trust Boundaries & Attack Surfaces

| Boundary | Interface | Primary Attack Surfaces & Residual Risks |
|---|---|---|
| **Boundary 1** | Browser $\rightarrow$ Next.js | XSS residual (`script-src 'unsafe-inline'`, `R3` accepted 23 Dec; `object-src 'none'` set in `PR #155`; browser CSP console check clean 21 Dec → `ISSUE-028` closed 26 Dec), CSRF/session hygiene. *(PR #126 closed `ISSUE-022/023`, `ISSUE-024`, `NEW-02`.)* |
| **Boundary 2** | Next.js Proxy $\rightarrow$ Django | Header spoofing (`X-Forwarded-For`), host poisoning (`ALLOWED_HOSTS`), brute-force login (mitigated by `TD-04` in PR #108 & shared `DatabaseCache` in PR #150; `R5` closed). `APR-47` (`NEW-44`/`NEW-49`) & `NEW-46` Ready checks enforced server-side (`PR #202`); stale Accept blocked (`NEW-52`, `PR #211`). |
| **Boundary 3** | Django $\rightarrow$ FastAPI Matching Engine (`TD-11`) | Adversarial payloads (`extra="forbid"`, caps), service auth enforced via constant-time `X-Engine-Token` (`TD-13`, PRs #180–#181; `ISSUE-048` closed), semantic module deleted (`NEW-29`, PRs #157/#164), dictionary v0.9.2 gated OFF by default (`NEW-54`, PR #212). *(F1, F2, F3 resolved; F4 low M6 throttle `R11` accepted.)* |
| **Boundary 4** | Django $\rightarrow$ PostgreSQL 17 | SQL injection, immutable history triggers across `AuditEvent`, `BuyerRequirementVersion`, `SupplierVersion`, and `ProductVersion` (`TD-03`, `NEW-50`, PR #204), `F2` PostgreSQL rollback verified (`PR #190`/`#195`). Restore proof submitted (`PR #176`, #190, #216); `R10` under Albert's review. |

---

## 3. STRIDE Threat Analysis

### 3.1 Spoofing (Identity & Authentication)

* **T-SP-01: Session Fixation & Cookie Hijacking**
  * *Threat*: An attacker intercepts or fixes an active session ID to impersonate an authorized BNCS internal user.
  * *Impact*: High (Unauthorized access to supplier registry and commercial requirements).
  * *Mitigation*: Django's `login()` rotates session keys automatically (`TD-08`; verified in `test_sec_03` and `test_m1_ac1`). Cookies enforce `HttpOnly=True`, `SameSite='Lax'`, and `Secure=True` in staging. Absolute session timeout enforced via `SESSION_COOKIE_AGE=28800`. Unverified accounts are blocked from both DRF API and Django Admin logins (`PR #83`, `084eff8`).
* **T-SP-02: Proxy Header & Host Spoofing**
  * *Threat*: An attacker sends fabricated `X-Forwarded-Host` or `X-Forwarded-Proto` headers to bypass origin restrictions.
  * *Impact*: High (CSRF bypass, cache poisoning).
  * *Mitigation*: Django configures `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`. `USE_X_FORWARDED_HOST = False` by default.

---

### 3.2 Tampering (Data Integrity & Insecure Direct Object References)

* **T-TM-01: Insecure Direct Object Reference (IDOR) on Commercial Records (SEC-03)**
  * *Threat*: An authenticated user modifies or deletes supplier/product/requirement records owned by another user or in a finalized/locked state.
  * *Impact*: High (Unauthorized record alteration, data corruption).
  * *Mitigation*: Backend enforces object-level permissions in DRF `check_object_permissions()` and `get_queryset()`. State transitions strictly restricted via transition services with optimistic concurrency locking (`version` column checking; returns 409 Conflict on mismatch). User hard deletion (`DELETE /auth/users/{id}/`) blocked with HTTP 405 (`PR #85`).
* **T-TM-02: Audit Log Tampering or Deletion (SEC-06)**
  * *Threat*: A malicious insider attempts to delete or alter historical audit logs to conceal unauthorized activities.
  * *Impact*: Critical (Breakdown of pilot accountability and compliance).
  * *Mitigation*: `AuditEvent` exposes no `UPDATE` or `DELETE` endpoints; `audit/0002_enforce_audit_immutability.py` enforces an immutable PostgreSQL trigger rejecting all `UPDATE` and `DELETE` SQL queries (`TD-03`). All 403 denials and login outcomes are audited automatically (`PR #87`, `da011e7`). Remaining non-atomic callers tracked in `ISSUE-006`.
* **T-TM-03: Matching Input Manipulation (Criteria & Payload Tampering)**
  * *Threat*: An operator or contributor crafts adversarial technical specifications or tampers with requirement criteria to force an ineligible supplier to be recommended.
  * *Impact*: Critical (Loss of decision integrity, biased recommendations).
  * *Mitigation*: Under **D-21 (30 Nov 2026)**, MVP matching uses strictly Baseline v2.2 §9 deterministic rules (no weights, no semantic overrides). Failing a mandatory filter excludes the candidate (`NOT_ELIGIBLE`); missing mandatory fields produce `INFORMATION_REQUIRED`. Strict requirement-criteria vocabulary validation tracked in `ISSUE-046`.
* **T-TM-04: Workflow & Verification State Tampering (Registry, Readiness & Demand)**
  * *Threat*: A Contributor attempts to mark evidence as verified via PATCH, alter `workflow_state`/`readiness_outcome` directly, or reopen a closed buyer requirement.
  * *Impact*: High (Circumvention of quality and verification gates).
  * *Mitigation*: `EvidenceItem.review_status` (`PR #86`, `d427a9f`) and assessment `workflow_state`/`readiness_outcome`/`reviewed_by` (`PR #101`, `1d0bbe8`) are read-only on serializers and mutated strictly via gated action endpoints (`verify/`, `submit/`, `start-review/`, `request-information/`, `complete-review/`) with `submitted_by != reviewed_by`. Closing `requirement_status` PATCH bypass (`ISSUE-007`) remains tracked for Abhishek.

---

### 3.3 Repudiation

* **T-RP-01: Unattributable Commercial Decisions, Auth & Denials**
  * *Threat*: An internal user performs logins, failed attempts, unauthorized requests, evidence verification, or match dispositions without attribution.
  * *Impact*: Medium (Loss of traceability).
  * *Mitigation*: M10 audit architecture records actor, UTC timestamp, correlation ID, target object metadata, non-empty `before`/`after` field diffs (`da011e7`), and justification reasons (`PR #86`, `#87`, `#109`). Automated 403 auditing captures denied access attempts in `config/exceptions.py`.

---

### 3.4 Information Disclosure

* **T-ID-01: Accidental Secret / Credential Leakage in Source Control (SEC-05)**
  * *Threat*: Committing real API keys, database credentials, or example passwords into git.
  * *Impact*: Critical (Unauthorized environment compromise).
  * *Mitigation*: Root `.gitignore` excludes `.env*` except `.env.example`. CI `gitleaks` blocks secret commits. Example passwords in `backend/README.md` are tracked for removal in `ISSUE-044`.
* **T-ID-02: Verbose Error & Stack Trace Leakage**
  * *Threat*: Internal application exceptions return raw stack traces or echoed commercial values.
  * *Impact*: Low/Medium (Reconnaissance or data leakage).
  * *Mitigation*: Django `custom_exception_handler` enforces `{"code", "message", "field_errors", "correlation_id"}`; FastAPI validation handler masks submitted values; `D-26` requires sanitized error messages + opaque error references on match-run failures. Setting `DEBUG=False` as default is tracked in `ISSUE-041`.
* **T-ID-03: Pilot Data Exfiltration via External AI APIs (`D-20`)**
  * *Threat*: Sending supplier capabilities or buyer requirements to public LLMs or hosted cloud APIs.
  * *Impact*: Critical (Breach of BNCS confidentiality).
  * *Mitigation*: **Zero external AI/LLM APIs in v0.1 (`D-20`, Baseline v2.2 §14.2)**. Verified programmatically in `test_sec_19`.
* **T-ID-04: Plaintext Password Storage in Administrative Provisioning (`AUD-15` — RESOLVED)**
  * *Threat*: Django admin `UserAdmin` saving plaintext passwords or allowing `is_superuser` escalation.
  * *Mitigation*: **Resolved in PR #84 & `084eff8` (29 Nov 2026)**: `UserAdmin` subclasses Django's `UserAdmin`, enforces PBKDF2 hashing via `CustomUserCreationForm`, strips `is_superuser` tampering, and audits password changes without secrets. Retested in `test_sec_15`, `test_issue_84_*`, `PR109ReviewFollowUpTests`.

---

### 3.5 Denial of Service

* **T-DS-01: AI Matching Processing Exhaustion**
  * *Threat*: Flooding computationally expensive matching payloads into FastAPI.
  * *Impact*: Medium (Service unavailability for internal analysts).
  * *Mitigation*: Under `D-21`, MVP matching is lightweight deterministic rules evaluation; strict Pydantic schema bounds and Docker Compose resource limits (`SECURITY_HEADERS_AND_CONTAINER_REVIEW.md` CIS 5.10) bound consumption.
* **T-DS-02: Authentication Brute Force (`TD-04` — In Remediation / PR #108 XFF Fix)**
  * *Threat*: High-rate credential guessing against `POST /api/v1/auth/login/` causing account compromise or PBKDF2 CPU exhaustion, including via spoofed `X-Forwarded-For` headers behind Next.js (`TD-09`).
  * *Impact*: Medium.
  * *Mitigation*: `FailedLoginRateThrottle` (scoped strictly to `LoginView` at `5/minute` — no global `DEFAULT_THROTTLE_CLASSES` across `/auth/csrf/`) keys on hashed normalised attempted email with `REMOTE_ADDR` fallback, paired with `NUM_PROXIES = 0` in `settings.py` to enforce HTTP 429 `throttled` + `Retry-After` across rotated `X-Forwarded-For` headers (`test_sec_17`, `test_sec_20`, `test_sec_20b`; shared across workers by `DatabaseCache`, PR #150).

---

### 3.6 Elevation of Privilege

* **T-EP-01: Privilege Escalation across Internal Roles (SEC-01, SEC-02)**
  * *Threat*: An Analyst or Contributor performs Reviewer actions (evidence verification, readiness outcome, match disposition) or Admin user provisioning.
  * *Impact*: High (Circumvention of two-person workflow integrity).
  * *Mitigation*: Deny-by-default DRF permission classes backed by `backend/apps/accounts/policy.py`. Note `NEW-05` (`D-22`): transition from interim 3 roles to Baseline v2.2 5 roles pending BNCS approval.
* **T-EP-02: Administrator Interference in Commercial Operations / Self-Privilege Guard**
  * *Threat*: Platform Admin alters commercial records outside interim policy, escalates to `is_superuser`, or deactivates/re-roles self.
  * *Impact*: Medium (Violation of least-privilege).
  * *Mitigation*: Under the active interim 3-role policy (`policy.py` / `MVP_FEATURES §5`, pending `D-22` reconciliation with v2.2 §4.2), `platform_admin` is blocked from supplier/product/requirement/disposition creation (`test_sec_06`, `test_sec_13`, `test_sec_18`, `test_sec_25`), blocked from granting `is_superuser` (`test_sec_15`), and blocked from self-deactivation or self-role-change (`test_sec_07`, `PR109ReviewFollowUpTests`). Under Target Baseline v2.2 §4, Administrators remain blocked from altering historical match results or self-approving configuration changes.
* **T-EP-03: Anonymous Self-Registration Privilege Escalation (`AUD-01` — RESOLVED)**
  * *Threat*: Anonymous visitor calling `POST /api/v1/auth/register/` with `role: platform_admin` and verifying via `/verify/`.
  * *Impact*: **Critical** (Closed).
  * *Mitigation*: **Resolved in PR #83 (`f20ca31`, merged 29 Nov 2026)**: anonymous registration and verification routes removed (`404 Not Found`); unverified accounts blocked at login. Retested by Ajendra (`test_sec_16`, `test_issue_83_*`).

---

## 4. Threat Summary & Security Verification Matrix (Baseline v2.2 §14.3)

| Test ID | Baseline Threat Description | Severity | Target Component | Verified Status (1 Dec 2026) | Lead Owner |
|---|---|---|---|---|---|
| **SEC-01** | A Viewer cannot call create or update endpoints directly | High | All write endpoints | Partial: Unauthenticated 401 & Admin/Analyst isolation tested (`test_sec_06`, `10`, `12`, `13`); `Viewer` role blocked on `D-22` (`NEW-05`). | Abhishek / Ajendra |
| **SEC-02** | A Contributor cannot mark evidence as Official Source Checked | High | `EvidenceViewSet`, `AssessmentEvidenceViewSet` | Verified for Analyst vs Reviewer (`test_issue_86_analyst_cannot_mark_evidence_verified_via_patch`); Contributor role pending `D-22`. | Abhishek / Ajendra |
| **SEC-03** | A user cannot alter another record via IDOR or workflow bypass | High | `Supplier`, `Product`, `Readiness`, `Requirement` | Verified for Registry/Readiness transitions & two-person rule (`test_sec_11`); Demand status changes only through `mark-ready/` and `close/` (`ISSUE-007` closed in PR #118, `RequirementTransitionTests`). | Abhishek / Harish |
| **SEC-04** | Unsupported uploads rejected if upload implemented | Medium | Evidence upload (`D-10`) | Verified: File upload excluded from v0.1 (metadata only per `D-10`). | Abhishek / Ajendra |
| **SEC-05** | Sensitive values do not appear in console logs, errors, or git | Critical | Git repo, API responses, Audit logs | **Verified:** Gitleaks + `inchi-published-demo-password` rule active in CI; serializer/audit redaction verified (`test_sec_14`, `PR109ReviewFollowUpTests`, `ISSUE-044` closed PR #108/#118). | Ajendra / Harish |
| **SEC-06** | Audit records cannot be edited through normal application functions | Critical | `AuditEvent` PostgreSQL table | **Verified:** Model & DB trigger block `UPDATE`/`DELETE` (`test_sec_09`, `test_m10_ac2`); `PR #123` verified restore triggers. | Vishal / Ajendra |
| **AUD-01** | Anonymous self-registration privilege escalation exploit | Critical | `accounts/urls.py`, `views.py` | **Closed & Retested (PR #83 / #109):** Routes return `404` (`test_sec_16`, `test_issue_83_*`). | Abhishek / Ajendra |
| **AUD-15** | Plaintext password persistence & superuser grant in Django Admin | High | `accounts/admin.py` | **Closed & Retested (PR #84 / #109):** PBKDF2 hashing & guards verified (`test_sec_15`, `test_issue_84_*`, `PR109ReviewFollowUpTests`). | Abhishek / Ajendra |
| **TD-04** | Authentication brute-force throttling (`NEW-06`, XFF fix) | Low | `LoginView`, `FailedLoginRateThrottle`, `settings.py` | **Backend Merged (PR #108, 9 Dec):** `LoginView`-only (`NUM_PROXIES = 0` + hashed email key) passes `test_sec_17/20/20b`; shared `DatabaseCache` merged in PR #150 and retested 21 Dec; `TD-04` §9 limitation text (`Aryan`), & 429 UI (`Priyanka`) open. | Ajendra / Abhishek |
