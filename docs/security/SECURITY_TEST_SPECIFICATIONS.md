# Security & Negative Test Specifications — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Co-Author & Automation Lead** | Harish Pal (QA and Test Automation Engineer) |
| **Enforcement & Implementation** | Abhishek Kumar (Backend), Vishal Chauhan (Database), Alok Tiwari (AI) |
| **Governing Baseline** | [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §12, §14.3; [`../../AGENTS.md`](../../AGENTS.md) §C2, §C8 |
| **Status** | Close-out Handover Baseline (Covers `test_sec_01`–`test_sec_42`, `PR109ReviewFollowUpTests`, `Week7RetestAndHardeningTests`, and `ClosureVerificationSecurityTests`; updated 2 Jan 2027 on `main` `d560d90`) |

---

## 1. Objectives & Testing Principles

As mandated by **AGENTS.md §B rule 10 & §C2**:
> *"The backend is the single authority. Technical owners implement fixes; Security defines negative test cases and verifies remediation."*

This specification aligns the automated negative test suite with:
1. **Baseline v2.2 §14.3 Threat-Focused Security Tests** (`SEC-01` through `SEC-06`).
2. **Baseline v2.2 §12 Acceptance Criteria** (`AC-06`, `AC-19`, `AC-22`, `AC-23`).
3. **Closed & Retested Audit Defects** (`AUD-01` anonymous onboarding removal & `AUD-15` admin PBKDF2 hashing/privilege guards via PRs #83, #84, #109) plus **TD-04 / NEW-06** login brute-force throttling.

---

## 2. Test Suite Matrix & Traceability

| Test ID | Baseline Ref | Category | Target Component | Threat ID | Expected Result | Lead Executor |
|---|---|---|---|---|---|---|
| **SEC-TEST-01** | §14.1 | Authentication | `GET /api/v1/auth/csrf/`, `POST /login/` | T-SP-01 | CSRF cookie bootstrapped; rejection without CSRF token (`403 csrf_failed`) | Abhishek / Ajendra |
| **SEC-TEST-02** | §14.1 | Authentication | `POST /api/v1/auth/login/` | T-SP-01 | Session key rotates upon successful authentication (TD-08) | Abhishek / Ajendra |
| **SEC-TEST-03** | §14.1, SEC-01 | Authentication | `GET /api/v1/auth/me/` | T-SP-01 | Unauthenticated access yields `401 not_authenticated` | Abhishek / Ajendra |
| **SEC-TEST-04** | §4.2, SEC-01 | RBAC | User Management API | T-EP-01 | Commercial Analyst gets `403 permission_denied` on user admin (logged to `AuditEvent`) | Abhishek / Ajendra |
| **SEC-TEST-05** | §4, §4.2 | RBAC | `POST /api/v1/suppliers/` | T-EP-02 | Platform Admin gets `403 permission_denied` on commercial edit | Abhishek / Ajendra |
| **SEC-TEST-06** | AC-06, §8.1 | Workflow RBAC | `POST /api/v1/assessments/{id}/complete-review/` | T-TM-04 | Reviewer blocked from approving own assessment (`submitted_by != reviewer`) | Abhishek / Ajendra |
| **SEC-TEST-07** | §4, §14.1 | Admin Safety | `POST /api/v1/auth/users/{id}/deactivate/` | T-EP-02 | Platform Admin cannot deactivate own account (`403 permission_denied`) | Abhishek / Ajendra |
| **SEC-TEST-08** | §14.1 | Session Hygiene | `POST /api/v1/auth/logout/` | T-SP-01 | Session terminated and cookies invalidated | Abhishek / Ajendra |
| **SEC-TEST-09** | SEC-06, AC-23 | Audit Integrity | `AuditEvent` PostgreSQL table | T-TM-02 | SQL `UPDATE` or `DELETE` aborts via database trigger (TD-03) | Vishal / Ajendra |
| **SEC-TEST-10** | SEC-01, AC-22 | Authentication | Core Write APIs (`/suppliers`, `/assessments`, `/requirements`) | T-EP-01 | Unauthenticated write attempts rejected with `401 not_authenticated` | Abhishek / Ajendra |
| **SEC-TEST-11** | §4.2, SEC-01 | Workflow RBAC | `POST /api/v1/assessments/{id}/complete-review/` | T-EP-01 | Commercial Analyst forbidden from completing readiness reviews (`403`) | Abhishek / Ajendra |
| **SEC-TEST-12** | §4, §4.2 | RBAC | `POST /api/v1/requirements/` | T-EP-02 | Platform Admin forbidden from creating demand records (`403`) | Abhishek / Ajendra |
| **SEC-TEST-13** | SEC-05 | Info Disclosure | User Serializers & Audit Logs | T-ID-02 | Zero password hashes or verification tokens exposed in user/audit payloads | Abhishek / Ajendra |
| **SEC-TEST-14** | §14.1, AUD-15 | Password Security | Django Admin Add-User HTTP View (`admin:accounts_user_add`) | T-ID-04 | Actual Django Admin creation enforces PBKDF2 (`pbkdf2_sha256$`), blocks `is_superuser`, audits safely, & supports login | Abhishek / Ajendra |
| **SEC-TEST-15** | §14.1, AUD-01 | Elevation Threat | `/api/v1/auth/register/`, `/verify/`, `/verify/status/`, `/auth/users/` | T-EP-03 | **Closed (PR #83):** Onboarding routes strictly return `404`; unauthenticated (`401`) & non-admin (`403`) provisioning blocked | Abhishek / Ajendra |
| **SEC-TEST-16** | SEC-05, T-ID-01 | Secret Leakage | Repository Root & CI | T-ID-01 | Automated Gitleaks scan blocks plaintext secret commits | Ajendra |
| **SEC-TEST-17** | TD-04, NEW-06 | Rate Limiting | `POST /api/v1/auth/login/` | T-DS-02 | `LoginView`-only (`NUM_PROXIES = 0`, no global `/auth/csrf/` throttle) + hashed email bucket blocks 6th single-process failure (`429 throttled` + `Retry-After`) across rotated `XFF`, isolating users; shared across workers by `DatabaseCache` (`test_throttle_cache.py`, PR #150) | Ajendra / Abhishek |
| **SEC-TEST-18** | §4.2, AC-19 | Workflow RBAC | `policy.py` (`disposition.create`) | T-EP-01 | Match dispositions strictly restricted to `Reviewer`; Analyst & Admin denied | Ajendra / Abhishek |
| **SEC-TEST-19** | D-20, §14.2, NEW-29 | AI Governance | `backend/ai_matching/` | T-ID-03 | No LLM SDK and no embedding stack (`sentence-transformers`, `torch`, `transformers`) in any engine `requirements*.txt`; the semantic module (`requirements-semantic.txt`, `semantic_matcher.py`, `similarity.py`) stays removed; no engine module imports `ai_matching.providers` or uses `trust_remote_code=True`. The test no longer imports `providers/`, so Alok can delete it; until then it may hold only the old loader (`test_sec_19`, updated 17 Dec 2026 after PR #140) | Ajendra / Alok |
| **SEC-TEST-20** | D-21, AUD-07, ISSUE-041 | Config & Backup Lock | `.env.example`, `.gitignore` | T-ID-01 | Root `.env.example` keeps `DJANGO_DEBUG=False`, empty embedding model; `.gitignore` blocks `*.dump`/`*.sql`/`backups/` | Ajendra |
| **SEC-TEST-21** | CIS 5.7/5.13, TD-09 | Container Isolation | `docker-compose.yml` | T-EP-02 | Loopback-only host ports, internal `expose` for backend/matching, `CORS_ALLOWED_ORIGINS=""`, fail-fast secrets | Ajendra |
| **SEC-TEST-22** | AC-06, `1d0bbe8` | Readiness RBAC | `/assessments/{id}/start-review/`, `/request-information/` | T-TM-04 | Commercial Analyst denied (`403`); Reviewer blocked from self-starting review (`403`) | Ajendra / Abhishek |
| **SEC-TEST-23** | #101, §8.1 | Assessment Integrity | `PATCH /api/v1/assessments/{id}/` | T-TM-04 | Direct PATCH cannot alter `workflow_state` or `readiness_outcome` | Ajendra / Abhishek |
| **SEC-TEST-24** | §4.2, §14.1 | Full RBAC Matrix | Users, Registry, Readiness, Demand endpoints | T-EP-01/02 | End-to-end validation of Admin commercial-write isolation, Analyst & Reviewer restrictions | Ajendra / Abhishek |
| **SEC-TEST-25** | AC-06, §8.1 | Two-Person Rule | `start-review/`, `complete-review/` | T-TM-04 | Independent Reviewer completes Analyst-submitted review (`200`), self-review blocked (`403`) | Ajendra / Abhishek |
| **SEC-TEST-26** | AI Proposal T-MCH-06 | Safe Rendering | `frontend/src/` components | T-MCH-06 | Zero `dangerouslySetInnerHTML` usage across frontend TypeScript/React source | Ajendra / Priyanka |
| **SEC-TEST-27** | AI Proposal §4, T-DS-01 | Engine Bounds | `ai_matching/core/constants.py`, `common.py`, `scoring_config.py` | T-MCH-01 | Caps (`1000`/`4000`/depth `4`), `extra="forbid"`, disabled CORS/docs, and `criteria_version` traversal guard enforced | Ajendra / Alok |
| **SEC-TEST-28** | SEC-TEST-10, D-26 | Client Fail-Closed | `apps/matching/integrations/ai_engine_client.py` | T-MCH-03 | Rejects credentials in engine URL, enforces 10 MB response cap, and fails explicitly when engine unreachable | Ajendra / Alok |
| **SEC-TEST-29** | v2.2 §9.4, AC-09 | Explanation Claims | `ai_matching/services/explainability.py` | T-MCH-05 | Explanations contain zero `%` certainty claims and enforce human decision-support notice | Ajendra / Alok |
| **SEC-TEST-30** | M10-AC2/3/4, PR #110 | Audit Role Scoping | `/api/v1/audit/events/` (`AUDIT_FULL_VISIBILITY_ROLES`) | T-EP-02 | Admin sees all events; Analyst & Reviewer see business records only (`404` on auth events) and `405` on mutations | Ajendra / Abhishek |
| **SEC-TEST-31** | ISSUE-019, TD-12 | CI & Secret Hygiene | `.github/workflows/security.yml`, `.gitleaks.toml`, `login/page.tsx` | T-ID-01 | CI scans all 6 Python manifests + `e2e` + `check --deploy`; Dependabot removed; login UI has zero hardcoded passwords | Ajendra |
| **SEC-TEST-32** | D-11, D-20 | Telemetry & AI Isolation | `docker-compose.yml` | T-ID-03 | Matching & frontend containers enforce offline/no-telemetry flags and empty default embedding model | Ajendra / Alok |
| **SEC-TEST-33** | `NEW-25`, v2.2 §7.1 | Readiness Evidence Audit | `PATCH`/`DELETE /api/v1/assessment-evidence/{id}/` | T-TM-04 | Condition edits without `change_reason` return `400`; valid edits create atomic `AuditEvent` diff; `DELETE` returns `405` (`test_sec_34`) | Ajendra / Abhishek |
| **SEC-TEST-34** | `ISSUE-022/023`, `024`, `028`, `NEW-02/07` | Frontend Security Closures | `next.config.ts`, `login/`, `(workspace)/layout.tsx` | T-SP-01 | Zero `FALLBACK_DEMO_USER` / `middleware.ts` / forbidden `"Verified"` strings; `sanitizeNextUrl` and CSP + COOP active (`test_sec_35`) | Ajendra / Priyanka |
| **SEC-TEST-35** | `ISSUE-032`, `TD-03` | Backup & Restore Proof | `database/docs/backup-recovery.md`, `test-evidence.md` | T-TM-02 | Isolated `pg_restore --exit-on-error` and trigger checks documented cleanly (`test_sec_36`) | Vishal / Ajendra |
| **SEC-TEST-36** | PR #110, `ISSUE-048`, `O-3` | Audit & Engine Policy | `accounts/policy.py`, `docs/ai/MATCHING_CONTRACT.md` | T-EP-02 | Confirms `AUDIT_FULL_VISIBILITY_ROLES` hides `user`/`access_control`/`login` (`404`) from non-admins & `O-3` (`X-Engine-Token`) tracked (`test_sec_37`) | Ajendra / Abhishek |
| **SEC-TEST-37** | `NEW-44`, `NEW-49`, `APR-47` | Readiness Complete-Review Controls | `POST /api/v1/assessments/{id}/complete-review/` | T-TM-04 | Separately tests and asserts `field_errors` when refusing `ready_for_matching`: blank `CR-05` alone (`"CR-05" in field_errors`, `"CR-14" not in field_errors`), out-of-scope/wrong-criterion `CR-14` document (`"CR-14" in field_errors`, `"CR-05" not in field_errors`), and unresolved `CR-14` `DISCREPANCY`; allows after audited resolution (`test_sec_38`) | Ajendra / Abhishek |
| **SEC-TEST-38** | `NEW-46`, `TD-14` | Ready-Edit Demotion | `PATCH /api/v1/requirements/{id}/` | T-TM-04 | Gate-breaking edit saves as Draft, bumps version, logs `AuditEvent`, blocks PATCH status injection and blocks match runs until `mark-ready/` (`test_sec_39`) | Ajendra / Abhishek |
| **SEC-TEST-39** | `NEW-50`, `APR-46` | Immutable Registry Versions & Policy | `SupplierVersion`, `ProductVersion`, `accounts/policy.py` | T-TM-02 | Create/update writes append-only snapshots; `.save()` updates & `.delete()` rejected (ORM on SQLite/Postgres + SQL `UPDATE`/`DELETE` `DatabaseError` trigger checks on `registry_supplierversion`/`registry_productversion` when `connection.vendor == "postgresql"`); audit allowlist excludes `user`/`login`/`access_control` (`test_sec_40`) | Vishal / Ajendra |
| **SEC-TEST-40** | `NEW-52`, `NEW-54`, `APR-14` | Stale-Accept Block & Dictionary Switch | `POST /api/v1/matching/dispositions/`, `ai_matching/core/config.py` | T-TM-03 | `ACCEPT_FOR_FOLLOW_UP` refused (`400`) after candidate mutation while `HOLD` allowed (`201`); `MATCHING_DICTIONARY_ENABLED` stays `False` by default (`test_sec_41`) | Abhishek / Alok / Ajendra |
| **SEC-TEST-41** | `NEW-40`, `APR-43`, `APR-48` | Lab Date & Confirmed Lot Lock | `POST`/`PATCH /api/v1/evidence/`, `/confirm-failure/` | T-TM-04 | Future `test_date` rejected (`400`); non-Reviewer `confirm-failure/` refused (`403`); confirmed `lot_number` locked against mutation (`400`) (`test_sec_42`) | Abhishek / Vishal / Ajendra |

*(In addition, `test_security_posture.py` includes upstream PR #83–#87 and `PR109ReviewFollowUpTests` coverage for HTTP `405` user deletion prevention, evidence `review_status` PATCH isolation and atomic `/verify/` auditing, failed/successful login auditing, 403 denial auditing, and Django Admin verification/password-change auditing.)*

---

## 3. Detailed Specifications for Core Security Invariants

### 3.1 Two-Person Rule on Assessment Review (SEC-TEST-06 / AC-06)
* **Threat**: A rogue reviewer creates a fraudulent China-readiness assessment for a supplier and approves it without independent verification.
* **Preconditions**: User R possesses `role="reviewer"`.
* **Execution**:
  1. User R creates or submits assessment record `A` for Supplier `S` (`A.submitted_by = User R`).
  2. User R sends `POST /api/v1/assessments/{A.id}/complete-review/` with outcome `READY_FOR_MATCHING`.
* **Pass Criteria**:
  * HTTP status: `403 Forbidden`, `code: "permission_denied"`.
  * Assessment workflow state remains unchanged in database.

### 3.2 Audit Log Database Immutability (SEC-TEST-09 / SEC-06 / TD-03)
* **Threat**: A compromised administrative account attempts to erase records of unauthorized actions.
* **Pass Criteria**: Both ORM `.save()` / `.delete()` and raw SQL `UPDATE` / `DELETE` abort (`PermissionDenied` / `DatabaseError`).

### 3.3 Anonymous Registration Removal Retest (SEC-TEST-15 / AUD-01 — Closed in PR #83)
* **Verification**:
  * `POST /api/v1/auth/register/`, `POST /api/v1/auth/verify/`, and `GET /api/v1/auth/verify/status/` all return `404 Not Found`.
  * Unverified user login returns `400 Bad Request` across both DRF `/api/v1/auth/login/` and Django Admin.

### 3.4 Failed Login Throttling & XFF Bypass Prevention (SEC-TEST-17 / TD-04 / NEW-06)
* **Scope Note**: Pytest runs via single-process `APIClient`. The cross-worker limit relies on the shared `DatabaseCache` (PR #150) and was retested across two processes on 21 Dec (`REMEDIATION_REGISTER.md` §5).
* **Execution**:
  1. Verify `DEFAULT_THROTTLE_CLASSES` is unset globally so `/api/v1/auth/csrf/` stays unthrottled behind the shared Next.js IP, and `NUM_PROXIES == 0` forces `ScopedRateThrottle.get_ident()` to ignore `HTTP_X_FORWARDED_FOR`.
  2. Submit 6 consecutive valid logins -> all return `200 OK` (no false positive against E2E multi-session flows).
  3. Submit 5 consecutive failed logins (including across rotated `HTTP_X_FORWARDED_FOR` headers) -> return `400 validation_error`.
  4. Submit 6th consecutive failed login (and valid credentials during cooldown, even with rotated `X-Forwarded-For`) -> returns **`429 Too Many Requests`**, `code: "throttled"`, and `Retry-After` header.
  5. Verify `/api/v1/auth/csrf/` and a separate legitimate user behind the same `REMOTE_ADDR` still return `200 OK`, malformed JSON fails safely with `400`, and requests lacking a valid email string fall back strictly to `REMOTE_ADDR`.

---

## 4. Automated Pytest Verification Suite

The authoritative implementation is located in:
[`backend/apps/accounts/tests/test_security_posture.py`](../../backend/apps/accounts/tests/test_security_posture.py)

**Execution Command**:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest apps\accounts\tests\test_security_posture.py --ds=config.settings -v
```

**Observed Execution Evidence (14 Dec 2026 — after `Week7RetestAndHardeningTests` expansion)**:
```text
apps/accounts/tests/test_security_posture.py::SecurityPostureTests::test_issue_83_anonymous_onboarding_routes_return_404 PASSED
apps/accounts/tests/test_security_posture.py::SecurityPostureTests::test_issue_83_unverified_account_login_rejected PASSED
apps/accounts/tests/test_security_posture.py::SecurityPostureTests::test_issue_84_admin_user_creation_hashes_password_and_superuser_guarded PASSED
apps/accounts/tests/test_security_posture.py::SecurityPostureTests::test_issue_85_delete_user_returns_405_and_preserves_row PASSED
apps/accounts/tests/test_security_posture.py::SecurityPostureTests::test_issue_86_analyst_cannot_mark_evidence_verified_via_patch PASSED
apps/accounts/tests/test_security_posture.py::SecurityPostureTests::test_issue_86_analyst_can_verify_evidence_with_audit PASSED
apps/accounts/tests/test_security_posture.py::SecurityPostureTests::test_issue_87_logins_and_diffs_are_audited PASSED
apps/accounts/tests/test_security_posture.py::SecurityPostureTests::test_sec_01..test_sec_33 + test_sec_20b (34 tests) PASSED
apps/accounts/tests/test_security_posture.py::PR109ReviewFollowUpTests::* (16 tests, 5 subtests) PASSED
apps/accounts/tests/test_security_posture.py::Week7RetestAndHardeningTests::test_sec_34..test_sec_37b (5 tests) PASSED
apps/accounts/tests/test_security_posture.py::ClosureVerificationSecurityTests::test_sec_38..test_sec_42 (5 tests) PASSED
67 passed, 5 subtests passed (repository checkout, SQLite; re-run 2 Jan 2027 on `main` `d560d90`)
```

**Week 8 re-run (16 Dec 2026, `main` `379b814`):** `62 passed, 5 subtests passed`. **Final close-out re-run (2 Jan 2027, `main` `d560d90`):** `67 passed, 5 subtests passed` locally on SQLite (PostgreSQL raw-SQL trigger checks execute in CI, which passed on `d560d90`).

### 4.1 Checks that run only from a repository checkout

The backend image is built from `backend/` only (`backend/Dockerfile`, `COPY . /app/`), so files outside `backend/` do not exist inside the container. Eight checks read such files and carry the `requires_repo_checkout` marker in `test_security_posture.py`: they run in CI and from any local checkout, and are **skipped** (not passed) inside the backend container, for example with `docker compose exec backend python -m pytest apps/accounts/tests` (`docs/qa/README.md`).

| Test | Reads (outside `backend/`) |
|---|---|
| `test_sec_21` | `.env.example`, `.gitignore` |
| `test_sec_22`, `test_sec_33` | `docker-compose.yml` |
| `test_sec_27` | `frontend/src/` |
| `test_sec_32` | `.github/workflows/security.yml`, `.gitleaks.toml`, `frontend/src/app/login/page.tsx` |
| `test_sec_35` | `frontend/next.config.ts`, `frontend/src/` |
| `test_sec_36` | `database/docs/` |
| `test_sec_37b` | `docs/ai/MATCHING_CONTRACT.md` |

The backend behaviour checks of `test_sec_37` (audit-history role scoping, PR #110) stay unmarked and run everywhere.

**Evidence (14 Dec 2026).** Docker was not running, so the container was simulated by copying `backend/` alone into an empty directory (as the image does) and running `python -m pytest --ds=config.settings apps/accounts/tests` there: before the marker, 8 failed (`FileNotFoundError` / missing directories); after it, 67 passed, 8 skipped, 0 failed. Not run: the real `docker compose exec backend` command.
