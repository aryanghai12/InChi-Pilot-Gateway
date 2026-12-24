# Security Remediation Register — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author & Maintainer** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | Week 8 Handover Ledger (re-verified 16 Dec 2026 on `main` `379b814`, after PRs `#130`, `#133`, `#134`, `#136`, `#137`; Week 7 ledger retested 14 Dec 2026). Week 8 scan and retest evidence: §4. |
| **Severity Taxonomy** | Build Manual §9; [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §15; [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §15.3 |
| **Review Cadence** | Weekly at Friday Sprint Review |

---

## 1. Severity Definitions & Action Rules

Per **Build Manual §9**, **MVP_FEATURES §15**, and **Baseline v2.2 §15.3**:

* **Critical**: Exposes unauthorized data or actions, risks data loss, breaks the priority journey, or makes the pilot unsafe to demonstrate. **Must be resolved before final acceptance. At Gate 4, no critical unresolved access-control defect may remain.**
* **High**: Blocks a major MVP function or produces materially incorrect decisions. **Must be closed or have an approved, documented workaround before final review.**
* **Medium / Low**: Does not block the priority journey but must remain visible in the defect or limitation register with a recommended next action.

---

## 2. Active Vulnerability & Remediation Ledger

| Finding ID | Audit / Issue Ref | Severity | Component | Owner | Finding Summary | Status | Retest / Verification Evidence |
|---|---|---|---|---|---|---|---|
| **SEC-01** | — | High | Repository Root | Ajendra | Lack of root `.gitignore` risking credential or local environment leaks. | **Resolved** | Root `.gitignore` excludes `.env*` except `.env.example`; verified in CI `repo-hygiene`. |
| **SEC-02** | TD-12 | High | CI / Automation | Ajendra | Automated secret scanning and multi-manifest dependency vulnerability checks in CI. | **Resolved** | `.github/workflows/security.yml` runs Gitleaks, `pip-audit`, `npm audit`, and Bandit. **TD-12 (23 Nov 2026):** `.github/dependabot.yml` removed by coordinator decision (`64f34e2`); CI audits cover dependency checks. |
| **SEC-03** | TD-05, QA-005 | High | Backend Auth | Abhishek | Anonymous DRF login endpoint CSRF protection and standardized JSON CSRF denial envelope. | **Resolved & Verified** | `@method_decorator(csrf_protect)` on `LoginView`, `@ensure_csrf_cookie` on `CsrfCookieView`, `csrf_failure` handler verified via `test_sec_01` and `e2e/backend/test_controls.py::test_m1_ac3_real_csrf_rejects_anonymous_login`. *(See `ISSUE-011` for authenticated CSRF error-code mapping.)* |
| **SEC-04** | D-22, NEW-05, ISSUE-010 | High | Backend RBAC | Abhishek | Policy centralization and alignment to Baseline v2.2 five-role matrix. | **In Progress (Blocked on D-22)** | Centralized in `backend/apps/accounts/policy.py` (including `start-review` restriction from `1d0bbe8`). `user.activate` missing entry (`ISSUE-010`) and 5-role migration (`NEW-05`) tracked. |
| **SEC-05** | TD-03, M10-AC2 | Critical | Database / Audit | Vishal / Abhishek | Audit logs must be immutable at the database level and atomic with writes. | **Resolved (Trigger) / Partial (Atomicity)** | PostgreSQL trigger blocking `UPDATE`/`DELETE` implemented in `audit/0002_enforce_audit_immutability.py` and verified (`test_sec_09`, `test_m10_ac2`). `raise_on_error=True` added in `da011e7` & `d427a9f`; remaining callers tracked in `ISSUE-006`. |
| **SEC-06** | D-21, AUD-02 | Critical | AI Matching | Alok | Risk of semantic similarity overriding mandatory eligibility failures or scoring. | **Resolved Design (D-21)** | **BNCS Decision D-21 (30 Nov 2026):** MVP engine is deterministic rules-only (Baseline v2.2 §9); semantic similarity removed from Must scope. Engine refactor tracked as `NEW-01` / `AUD-02`. |
| **SEC-07** | TD-04, NEW-06 | Low / Medium | Backend Auth | Ajendra / Abhishek | Lack of login attempt throttling on `/api/v1/auth/login/` allowing brute-force credential guessing. | **Backend Merged (PR #108, 9 Dec); Follow-ups Tracked** | PR #108 merged on `main`: `FailedLoginRateThrottle` (`LoginView`-only at `5/minute`) keys on hashed normalised attempted email with `REMOTE_ADDR` fallback + `NUM_PROXIES = 0` (`test_sec_17`, `test_sec_20`, `test_sec_20b` pass). Shared `DatabaseCache` merged in PR #150 and retested 21 Dec (§5). Remaining (`NEW-06`): the per-worker limitation text in the `TD-04` ARCHITECTURE §9 record (Aryan), and frontend 429 countdown UI (Priyanka). |
| **SEC-08** | — | High | Backend Dependencies | Abhishek / Ajendra | Known DoS vulnerabilities in DRF 3.15.2 (CVE-2026-114138, PYSEC-2026-3827). | **Resolved** | Upgraded `djangorestframework>=3.18.2,<4.0.0` in `backend/requirements.txt`. **Week 7 dependency review (14 Dec 2026, `pip-audit` 2.10.1 on `fda1e99`):** all six Python manifests (`backend/requirements*.txt`, `database/requirements.txt`, `backend/ai_matching/requirements*.txt`) → *No known vulnerabilities found*. |
| **SEC-09** | — | Medium | Frontend Dev Tooling | Priyanka / Ajendra | Vulnerable development-only packages in `frontend/` (test runner, lint and build tooling). Originally `tinypool` (GHSA-85c8-ppgw-ccpr). **Week 7 review (14 Dec 2026, `npm audit`, npm 11.6.2):** 11 dev-only advisories — Critical `cross-spawn` (GHSA-ghv9-86vm-4v8m, Windows command injection), High `ws` (GHSA-37g9-w4hg-h9qr, DoS), Moderate `vitest`/`@vitest/mocker` (GHSA-82fw-gwwq-j7x9, path traversal in the test server), `minimatch`, `@typescript-eslint/*`. | **Mitigated for runtime; Open for dev tooling (Priyanka)** | Runtime gate clean: `npm audit --omit=dev --audit-level=high` (frontend) and `npm audit --audit-level=high` (e2e) → 0 vulnerabilities. None of the 11 ships in the production bundle, but they run on developer and CI machines. Recommended fix for Priyanka: `npm audit fix` (non-breaking for all except Vitest), then a separate PR upgrading `vitest` 3 → 5 (major) with the test suite re-run. Ajendra retests after merge. **Week 8 retest (16 Dec, `main` `379b814`):** not yet fixed; now 12 advisories. New: **Moderate `semver` 7.0.0–7.8.5** (GHSA-rfgr-cjwv-66j6, ReDoS in range parsing) under `sharp/node_modules/semver`, which is in the **production** tree (`npm audit --omit=dev` → 1 moderate). It is below the CI `high` gate and parses only fixed version ranges from installed packages, not user input, so exploitability is low; the same `npm audit fix` resolves it. |
| **SEC-10** | **AUD-01**, QA-004 | **Critical** | Backend Auth / M1 | Abhishek | Anonymous self-registration with arbitrary role assignment allowed attacker to become `platform_admin` and enumerate accounts. | **Resolved & Retested (PR #83 / #109)** | Fixed in PR #83 (`f20ca31`, merged 29 Nov): `RegisterView`, `VerifyAccountView`, and `verify/status/` routes removed; unverified login rejected. **Retested 1 Dec 2026 by Ajendra:** `test_sec_16_aud01_self_registration_blocked_verified_closed` and `test_issue_83_*` pass (`404` on onboarding routes, `400` on unverified login). |
| **SEC-11** | **AUD-15** | **High** | Backend Admin / M1 | Abhishek | Django Admin `UserAdmin` saved plaintext passwords and allowed granting `is_superuser` / self-deactivation. | **Resolved & Retested (PR #84 / #109)** | Fixed in PR #84 (`312eecf`) & `084eff8` (merged 29 Nov): inherits `django.contrib.auth.admin.UserAdmin`, uses `CustomUserCreationForm` (PBKDF2), blocks `is_superuser` escalation & self role-change/deactivation, audits password changes without secrets. **Retested 1 Dec 2026 by Ajendra:** `test_sec_15`, `test_issue_84_*`, and `PR109ReviewFollowUpTests` pass. |
| **SEC-12** | **AUD-03**, AUD-04, **NEW-02** | **High** | Frontend UI / M2, M9 | Priyanka | Documents UI showed forbidden "Verified" badges (AC-09); Dashboard showed readiness % and `% Match` bars; Products showed forbidden translation label. | **Resolved & Retested (PR #113 / #126 / #132)** | PRs #113, #126 (11 Dec), and #132 (13 Dec) merged on `main`. Retested 14 Dec by Ajendra (`test_sec_35`, `safeguards.test.ts`): zero `Verified Manufacturer`, `Mandarin Translation Verified`, or `average_readiness` strings; PR #132 also removes empty-state masking on Audit/Opportunities API errors. |
| **SEC-13** | **AUD-05**, NEW-10, ISSUE-045 | **High** | Quality / CI | Abhishek / Harish | Readiness (M4) and Demand (M5) lacked backend tests; CI omits full backend/engine/lint/OpenAPI checks. | **Partly Resolved** | 16 readiness and demand tests added in PRs #101 & #104 (`2827ffd`, `939d501`, `1d0bbe8`), but live in `tests.py` files not collected by default `pytest apps` or CI (`NEW-10`, `ISSUE-045`). |
| **SEC-14** | **AUD-07**, ISSUE-048, NEW-29 | **Medium** | AI Matching Runtime | Alok / Ajendra | `.env.example` named an unapproved embedding model default without D-11 closure; unused semantic files remain; no engine service auth. | **Config & CI Closed (PR #108/#116); Service Auth & Semantic Cleanup Open (`ISSUE-048`, `NEW-29`)** | Root `.env.example` on `main` sets `EMBEDDING_PROVIDER=none`, empty `EMBEDDING_MODEL_NAME=` (`test_sec_21` passes); `D-11` closed as not approved (BNCS 8 Dec). Remaining: (1) engine service-auth decision `O-3` (`ISSUE-048`, Ajendra recommends `X-Engine-Token` header via `MATCHING_INTERNAL_TOKEN`); (2) removal of unreachable semantic modules (`NEW-29`, Alok + Ajendra review). **Week 8 retest (16 Dec):** both still open; `/match` imports no semantic code (only `/health` reads `semantic_library_available`) and `trust_remote_code=False` is set. |
| **SEC-15** | **ISSUE-019** | **Medium** | CI / Security (`security.yml`) | Ajendra | `security.yml` only audited `backend/requirements.txt`, missed `e2e/package-lock.json` and 5 Python manifests, and lacked `manage.py check --deploy`. | **Resolved & Retested (PR #108, Merged 9 Dec)** | `security.yml` audits all 6 Python manifests, `frontend` + `e2e` `npm audit`, and runs `manage.py check --deploy`. Retested on `upstream/main` (`339a6b4`) 14 Dec 2026 (`test_sec_32` + `check --deploy`): zero `W009`/`W012`/`W016`/`W018`; only expected local HTTP `W004`/`W008` remain (tracked in `SEC-17` / `STAGING_CHECKLIST.md`). |
| **SEC-16** | **ISSUE-011** | **Medium** | Backend Auth / Config | Abhishek | Authenticated requests without `X-CSRFToken` return `code: "permission_denied"` instead of `"csrf_failed"`, bypassing frontend CSRF retry. | **Resolved & Retested (PR #118, Merged 8 Dec)** | `CsrfAwareSessionAuthentication` raises `CsrfFailed` → 403 `csrf_failed`. Retested on `main` (`test_week6_fixes.py::CsrfErrorCodeTests` pass). |
| **SEC-17** | **ISSUE-041** | **Medium** | Backend Config (`settings.py`, `.env.example`) | Abhishek / Ajendra | Insecure fallback defaults (`DEBUG=True`, hardcoded fallback `SECRET_KEY`, silent SQLite fallback without audit triggers). | **Resolved & Retested (PR #118, Merged 8 Dec); W004/W008 Tracked** | `settings.py` enforces explicit `SECRET_KEY`, `DEBUG=False` default, and `USE_SQLITE=True` guard. `SecureSettingsDefaultsTests` and `check --deploy` pass. `W004` (HSTS) and `W008` (SSL redirect) remain by design for the local HTTP Compose stack and are escalated in [`RESIDUAL_RISK_STATEMENT.md`](RESIDUAL_RISK_STATEMENT.md) for any hosted `D-16` deployment. |
| **SEC-18** | **ISSUE-044** | **Medium** | Documentation / Secrets | Abhishek / Ajendra | Hardcoded example passwords (`AdminPass123!`, `AnalystPass123!`) published in `backend/README.md`. | **Resolved & Retested (PR #118 + PR #108 Merged)** | `backend/README.md` uses placeholders (PR #118). `.gitleaks.toml` enforces `inchi-published-demo-password` (commits `114dee7`, `71b7eb1` baselined); `test_sec_32` passes. |
| **SEC-19** | **ISSUE-022/023**, ISSUE-024 | **Medium** | Frontend Auth (`src/`) | Priyanka | `(workspace)/layout.tsx` kept `FALLBACK_DEMO_USER` on failed `/auth/me/`; `login/page.tsx` used unvalidated `next` query param. | **Resolved & Retested (PR #126, Merged 11 Dec)** | Retested 14 Dec on `upstream/main` (`339a6b4`) via `test_sec_35`, `safeguards.test.ts`, and `redirect.test.ts`: `FALLBACK_DEMO_USER`, `demo-session`, and `NEXT_PUBLIC_DEMO_MODE` are removed (`(workspace)/layout.tsx` redirects failed `/auth/me/` to `/login?next=`), and `sanitizeNextUrl()` rejects `//`, `/\`, control chars, and external origins. |
| **SEC-20** | **ISSUE-015**, ISSUE-017 | **Low** | Backend API / Config | Abhishek | `/api/schema/` and `/api/docs/` lacked `IsAuthenticated` serve permissions; `django-cors-headers` installed contrary to `TD-09`. | **Resolved & Retested (PR #118, Merged 8 Dec); Minor Compose Hygiene Open** | `SERVE_PERMISSIONS=[IsAuthenticated]` and `django-cors-headers` removed (`SchemaAccessTests`, `NoCorsTests` pass on `main`). Remaining minor hygiene (`ISSUE-017`): unused `CORS_ALLOWED_ORIGINS: ""` key at `docker-compose.yml:78` and Playwright proxy smoke test (requires Compose). **Week 8 (16 Dec):** still present; Security asked Abhishek on 15 Dec to remove it and change `test_sec_22` to `assertNotIn` in the same PR. |
| **SEC-21** | **ISSUE-028**, NEW-07 | **Low** | Frontend Headers / Middleware | Priyanka | `next.config.ts` lacked `Content-Security-Policy`; `middleware.ts` cookie-presence check vs `TD-10` needed removal. | **NEW-07 Closed (PR #113); ISSUE-028 Security Review Complete (21 Dec)** | Retested 14 Dec on `main` (`test_sec_35`): `frontend/src/middleware.ts` is absent (`NEW-07` closed). `next.config.ts` sets CSP (`default-src 'self'`, `script-src 'self' 'unsafe-inline'` with dev-only `'unsafe-eval'`, `connect-src 'self'`, `frame-ancestors 'none'`, `base-uri 'self'`, `form-action 'self'`), `COOP: same-origin`, and `X-DNS-Prefetch-Control: off`. The live browser check on 21 Dec found no CSP violations (§5). `object-src 'none'` is an optional addition (`default-src 'self'` already applies); `script-src 'unsafe-inline'` (Next.js without nonces) is R3, Phase 2 hardening. |
| **SEC-22** | **ISSUE-032** | **Low** | Database Backup Protection | Vishal / Ajendra | Local `pg_dump` artifacts lacked `.gitignore` block; `backup-recovery.md` omitted post-restore trigger proof & used stale refs. | **Partly Resolved (`.gitignore` Locked; PR #123 Merged 9 Dec)** | `.gitignore` blocks `*.dump`/`*.sql`/`backups/` (`test_sec_21`). **PR #123** added Week 6 `pg_restore --exit-on-error` restore proof into temporary DB verifying row counts and 2 non-internal triggers on `readiness_audit_event` and `buyer_requirement_version` (`test_sec_36`). Remaining (`ISSUE-032` / §4.2): update `backend-integration-notes.md` (`5433`/`database_backup_temp/`), align Compose `db` (`5432`/`inchi_pilot`) & `umask 077` in `backup-recovery.md`, verify `audit_auditevent` post-restore, and complete `F2` PostgreSQL rollback proof. |
| **SEC-23** | **NEW-25**, `v2.2 §7.1` | **Medium** | Readiness Evidence Audit | Abhishek | Changing an assessment `evidence_condition` lacked mandatory `change_reason` / audit diff and allowed `DELETE`. | **Resolved & Retested (PR #118, Merged 8 Dec)** | Retested 14 Dec on `upstream/main` (`339a6b4`): `test_sec_34` confirms `PATCH /api/v1/assessment-evidence/{id}/` without `change_reason` returns `400`, with `change_reason` writes atomic `AuditEvent` (`before`/`after` + reason), and `DELETE` returns `405`. |
| **SEC-24** | **NEW-27**, `PR #110` | **Medium** | Access Policy (`policy.py` & Audit Read API) | Abhishek / Ajendra | `EvidenceItem.verify` reconciliation (`NEW-27`); security confirmation of `AUDIT_FULL_VISIBILITY_ROLES` (`PR #110`). | **Retested & Security-Confirmed (Policy Flagged `UNAPPROVED D-09/D-22`)** | Retested 14 Dec on `main`: `test_sec_25` and `test_issue_86_*` confirm `commercial_analyst` & `platform_admin` can verify evidence with mandatory reason + audit while `reviewer` returns `403`. `test_sec_31` and `test_sec_37` confirm `AUDIT_FULL_VISIBILITY_ROLES = [Role.PLATFORM_ADMIN]` hides `login`, `user`, and `access_control` events (`404`) from non-admins while keeping business history accessible; Ajendra formally confirms this least-privilege scoping under `D-09`/`D-22`. |
| **F1** | **AI Review F1**, `NEW-30`/`NEW-31` | **High** | AI Matching Preprocessing | Alok | On pre-PR #116 `main`, `prepare_candidate()` ignored `expiry_date`, `presence_status`, and `review_status`. | **Resolved & Retested (PR #116 Merged 8 Dec); v1.3 Updates Open (PR #130)** | `PreparedEvidence` + `effective_condition()` enforce expiry (`ai_matching/tests` passing on `main`). **Note (14 Dec):** Open PR #130 / `NEW-30` / `NEW-31` still need BNCS v1.3 fixes (`v1.3-C1` product-linked assessment, `v1.3-C3` missing assurance → `Unknown`, `v1.3-C4` inactive category exclusion, `v1.3-C5` versioned Complete→Active mapping). |
| **F2** | **AI Review F2**, `ISSUE-006` | **High** | Matching Audit Persistence (`result_handler.py`) | Abhishek / Alok / Vishal (DB) | `persist_outcome()` called `record_event()` without `raise_on_error=True` (`AC-23`). | **Resolved in Code (PR #116/#118 Merged); PostgreSQL Proof Pending** | `result_handler.py` wraps save + audit in `transaction.atomic()` with `raise_on_error=True`; `test_audit_failure_is_not_silent` passes (SQLite). PostgreSQL rollback proof pending Vishal. |
| **F3** | **AI Review F3**, `ISSUE-048`, `O-3` | **Medium** | Django ↔ Engine Bridge (`dependencies.py`, `ai_engine_client.py`) | Alok / Ajendra / Abhishek | No service-to-service authentication header enforced between Django and FastAPI (`THREAT_MODEL` Boundary 3; `MATCHING_CONTRACT.md` O-3). | **Open — Security Recommendation Recorded (`O-3`)** | Port `8001` uses Compose `expose`-only (`test_sec_22`), zero published ports. **Ajendra Security Recommendation (`14 Dec`):** Adopt Option A (`X-Engine-Token` header via `MATCHING_INTERNAL_TOKEN` env var compared with `hmac.compare_digest` in `ai_matching/api/dependencies.py` and injected by `AIEngineClient`), mandatory before any `D-16` hosted staging; local-only Compose isolation remains a documented Medium residual until Abhishek co-decides and Aryan records `O-3` in `ARCHITECTURE.md §9`. **15 Dec:** Security conditions sent to Abhishek (env var with no default, `:?` in Compose, fail-closed 401, `hmac.compare_digest`, never logged; engine side coordinated with Alok). **16 Dec retest:** not implemented on `main`. **21 Dec:** Security position recorded in §5; still not implemented. |
| **F4** | **TD-04**, `NEW-06` | **Low** | Auth & Matching Throttling | Abhishek / Ajendra | Login throttling merged (PR #108); the M6 `match_run` `POST` endpoints merged in PR #148 have no throttle. | **Login Merged (PR #108, #150) · M6 Throttle Open (Low)** | `LoginView` throttle verified (`test_sec_17/20/20b`); apply `ScopedRateThrottle` to M6 `match_run` create and retry (`Abhishek`); only signed-in Analysts and Reviewers can call them. |
| **F5** | **AUD-07**, `ISSUE-048`, `D-05`/`D-21` | **Medium** | Rules-Only Config & Semantic Removal (`NEW-29`) | Alok / Abhishek / Ajendra | Semantic similarity not approved (`D-05`/`D-21`/`D-28`); unreachable semantic modules still present on `main` (`NEW-29`). | **Partly Resolved (`main` rules-only; `NEW-29` Open)** | `scoring_config.py` & `criteria/` removed (`test_sec_28` passes); `.env.example` locked (`test_sec_21`). Removal/relocation of unused `services/semantic_matcher.py`, `services/similarity.py`, `providers/`, and `requirements-semantic.txt` tracked as `NEW-29` (Alok + Ajendra review). |

---

## 3. Closed & Active Detailed Finding Records

### Finding SEC-10 / AUD-01: Anonymous Self-Registration with Arbitrary Role Assignment — **RESOLVED & RETESTED**
* **Severity**: **Critical** (Closed)
* **Affected Component**: `backend/apps/accounts/views.py`, `backend/apps/accounts/urls.py`, `backend/apps/accounts/serializers.py`
* **Discovered**: Week 4 Audit (21 Nov 2026, Check 13)
* **Lead Owner**: Abhishek Kumar (Backend) · **Verified by**: Ajendra Nath Tripathi (Security)
* **Resolution**: Fixed in **PR #83** (`f20ca31`, merged via PR #109 on 29 Nov 2026):
  - Removed `/api/v1/auth/register/`, `/api/v1/auth/verify/`, and `/api/v1/auth/verify/status/` routes along with `RegisterView`, `VerifyAccountView`, `RegisterSerializer`, and `VerifyAccountSerializer`.
  - Enforced `is_verified` check on both DRF login (`LoginSerializer`) and Django Admin login (`084eff8`).
  - Added administrator user provisioning (`POST /api/v1/auth/users/`) restricted to `IsPlatformAdmin` with atomic `AuditEvent` logging.
* **Formal Retest Evidence (1 Dec 2026)**:
  - Executed `backend/apps/accounts/tests/test_security_posture.py` (`test_sec_16_aud01_self_registration_blocked_verified_closed`, `test_issue_83_anonymous_onboarding_routes_return_404`, `test_issue_83_unverified_account_login_rejected`, `test_unverified_staff_admin_cannot_log_in_to_admin_site`). All assertions passed.

---

### Finding SEC-11 / AUD-15: Plaintext Password Storage & Privilege Guards in Django Admin — **RESOLVED & RETESTED**
* **Severity**: **High** (Closed)
* **Affected Component**: `backend/apps/accounts/admin.py` (`UserAdmin`, `CustomUserCreationForm`)
* **Discovered**: Week 4 Audit (21 Nov 2026, Check 15)
* **Lead Owner**: Abhishek Kumar (Backend) · **Verified by**: Ajendra Nath Tripathi (Security)
* **Resolution**: Fixed in **PR #84** (`312eecf`) and follow-up `084eff8` (merged via PR #109 on 29 Nov 2026):
  - `UserAdmin` inherits from `django.contrib.auth.admin.UserAdmin` with `CustomUserCreationForm` enforcing PBKDF2 cryptographic hashing.
  - Prevents granting `is_superuser` via admin forms/saves, blocks admin self role-change and self-deactivation, and records `admin_update` / `admin_password_change` audit events without logging plaintext passwords or hashes.
* **Formal Retest Evidence (1 Dec 2026)**:
  - Executed `test_sec_15_password_hashing_enforced_on_user_creation`, `test_issue_84_admin_user_creation_hashes_password_and_superuser_guarded`, and `PR109ReviewFollowUpTests` (`test_admin_password_change_creates_audit_event_without_secrets`, `test_save_model_*`). All assertions passed.

---

### Finding SEC-12 / AUD-03 / NEW-02: Prohibited "Verified" Badges & Percentage Scores in UI — **RESOLVED & RETESTED (PR #113 / #126 / #132)**
* **Severity**: **High** (Closed)
* **Affected Component**: `frontend/src/app/(workspace)/dashboard/page.tsx`, `products/page.tsx`, `matching/page.tsx`
* **Lead Owner**: Priyanka Singh (Frontend) · **Verified by**: Adrika T Kumar (Product), Ajendra Nath Tripathi (Security)
* **Resolution & Retest Evidence (14 Dec 2026)**: Fixed in **PR #113**, **PR #126** (11 Dec), and **PR #132** (13 Dec): prohibited `"Verified Manufacturer"`, `"Mandarin Translation Verified"`, and `"average_readiness"` % strings are removed (`safeguards.test.ts` + `test_sec_35` pass).

---

### Finding SEC-13 / AUD-05 / NEW-10: Readiness & Demand Test Collection and CI Coverage Gaps
* **Severity**: **High** (Partly Resolved — fixes proposed in open PR #121)
* **Affected Component**: `backend/apps/readiness/tests.py`, `backend/apps/demand/tests.py`, `.github/workflows/ci.yml`
* **Lead Owner**: Abhishek Kumar (Backend), Harish Pal (QA) · **Reviewer**: Ajendra Nath Tripathi (DevSecOps)
* **Status Update**: Open CI enhancements (`ISSUE-045`, `NEW-10`) are proposed in **PR #121** (`harish05-q`); CI runs `accounts`, `registry`, `dashboard`, `audit`, plus `readiness/tests.py` and `demand/tests.py` explicitly on `main`.

---

### Finding SEC-14 / AUD-07 / ISSUE-048: Unapproved Embedding Model Default & Missing Engine Service Auth (`O-3`)
* **Severity**: **Medium** (Config Fixed — Service Auth & Semantic Cleanup Open)
* **Affected Component**: `.env.example`, `backend/ai_matching/api/dependencies.py`, `backend/apps/matching/integrations/ai_engine_client.py`
* **Lead Owner**: Alok Tiwari (AI) · **Reviewers**: Ajendra Nath Tripathi (Security), Abhishek Kumar (Backend), Aryan Ghai (Coordination)
* **Status Update (14 Dec 2026)**: Root `.env.example` sets `EMBEDDING_PROVIDER=none` and empty `EMBEDDING_MODEL_NAME=` (`D-11` closed as not approved on 8 Dec; `test_sec_21` passes). Unused semantic modules (`services/semantic_matcher.py`, `services/similarity.py`, `providers/`, `requirements-semantic.txt`) remain tracked under `NEW-29`. For `O-3` (`ISSUE-048` / `F3`), **Ajendra recommends adopting Option A (`X-Engine-Token` shared-secret header via `MATCHING_INTERNAL_TOKEN` checked in constant time in `dependencies.py`)**, required before any `D-16` staging deployment.

---

## 4. Week 8 Scan & Retest Evidence (16 Dec 2026, `main` `379b814`)

Run by Ajendra from a repository checkout on Windows. Python scanners ran in a separate tools virtual environment (`pip-audit` 2.10.1, `bandit` 1.9.4); `gitleaks` 8.24.3 used the repository `.gitleaks.toml`. Django checks and tests used SQLite (`USE_SQLITE=True`) unless stated.

| Check | Command | Result |
|---|---|---|
| Python dependencies | `pip-audit -r <manifest>` on all six manifests (`backend/requirements*.txt`, `database/requirements.txt`, `backend/ai_matching/requirements*.txt`) | No known vulnerabilities found (all six) |
| Python SAST | `bandit -r backend/ -ll -ii -x <tests>,backend/.venv` (CI flags) | No Medium or High findings |
| Secrets, working tree | `gitleaks dir . --config .gitleaks.toml --redact` | No leaks found |
| Secrets, git history | `gitleaks git . --config .gitleaks.toml --redact` | 219 commits scanned, no leaks found |
| Frontend runtime dependencies | `npm audit --omit=dev --audit-level=high` (`frontend/`) | Passes the CI gate (exit 0); 1 Moderate: `semver` via `sharp` (`SEC-09`) |
| Frontend all dependencies | `npm audit` (`frontend/`) | 12: 1 Critical, 1 High, 10 Moderate, all dev tooling except `semver` (`SEC-09`) |
| E2E dependencies | `npm audit` (`e2e/`) | 0 vulnerabilities |
| Django deploy check | `manage.py check --deploy` with `DEBUG=False`, secure cookies, PostgreSQL `DATABASE_URL`, test `ALLOWED_HOSTS` | Only `security.W004` and `security.W008` (expected for local HTTP; R2 in `RESIDUAL_RISK_STATEMENT.md`); the other 4 warnings are `drf_spectacular` schema hints |
| Migrations | `manage.py makemigrations --check --dry-run` | No changes detected |
| Security tests | `pytest --ds=config.settings apps/accounts/tests/test_security_posture.py` | 62 passed, 5 subtests passed |
| Backend suite | `pytest --ds=config.settings apps` | 283 passed, 12 skipped (matching contract tests; `fastapi` is not in the backend venv), 261 subtests passed |
| CI backend list | the `ci.yml` backend `pytest` command (accounts, registry, readiness, demand, dashboard, audit, `e2e/backend/test_controls.py`, `test_week4_workflows.py`) | 270 passed, 10 skipped, 108 subtests passed |

**Retest of open items on `main`:**

| Item | Owner | 16 Dec result |
|---|---|---|
| `ISSUE-017` / `SEC-20`: `CORS_ALLOWED_ORIGINS: ""` at `docker-compose.yml:78` | Abhishek | Still present |
| `NEW-06` / `SEC-07`: shared `DatabaseCache` | Abhishek | Not configured (`settings.py` has no `CACHES`) |
| `ISSUE-048` / `F3` / `O-3`: `X-Engine-Token` | Abhishek, Alok | Not implemented; `MATCHING_CONTRACT.md` still says no service authentication |
| `NEW-29` / `F5`: semantic module | Alok | Still on disk (`services/semantic_matcher.py`, `services/similarity.py`, `providers/`, `requirements-semantic.txt`); not imported by `/match`; `trust_remote_code=False` |
| `SEC-09`: frontend advisories | Priyanka | Not fixed; one new production Moderate (`semver`) |
| `F2` / `ISSUE-032`: PostgreSQL rollback and post-restore trigger proof | Vishal | Not yet provided |
| `NEW-28`: Reviewer evidence-failure action | Abhishek, Vishal, Priyanka | Engine part merged (PR #130); Django action, storage and UI not built |

**Reviewed, not merged:** PR #138 (`NEW-33`, Abhishek). Security review posted 15 Dec: the denied `mark_ready` audit event survives the rolled-back transition, and there is no bypass path. Two Low notes: audit noise from repeated blocked calls, and the stale category value in the denied event. To be retested after merge.

**Not run:** Docker Compose, PostgreSQL, Playwright, and a live browser CSP check (Docker daemon not running). No Critical access-control defect is open.

---

## 5. Follow-Up Retest (21 Dec 2026, `main` `a794399`)

Run by Ajendra on Windows with SQLite and synthetic `seed_demo` data. The frontend was the PR #155 head (`eca2ca9`) merged locally with `main`, built for production and served by the standalone Next.js server in front of Django.

| Item | Owner | Check | Result |
|---|---|---|---|
| `ISSUE-028` / `SEC-21`: CSP review and console check | Priyanka | Playwright, Chromium and Firefox, signed in as each of the three roles: `/login`, `/dashboard`, `/suppliers`, `/products`, `/documents`, `/readiness`, `/requirements`, `/matching`, `/opportunities`, `/reports`, `/audit`, the not-found page, and the Django admin through the proxy (Platform Administrator) | No CSP violations and no requests to other origins. A deliberate violation was detected, so the check works. The production header has no `'unsafe-eval'`. Security review complete; `script-src 'unsafe-inline'` stays as R3 for BNCS |
| `NEW-06` / `SEC-07` / R5: shared login throttle (PR #150) | Abhishek | Two Django processes on one database, wrong passwords sent alternately | Attempts 1 to 5: `400`; 6 to 8: `429` from both processes. Per-worker limit closed |
| `ISSUE-017` / `SEC-20`: unused `CORS_ALLOWED_ORIGINS` in `docker-compose.yml` | Abhishek | `test_sec_22` now accepts the variable as empty or absent, and still fails on any origin | The line can be removed; retest after removal |
| `ISSUE-048` / `F3` / `O-3`: engine service authentication | Abhishek, Alok | Security position, for Abhishek's agreement and Aryan's `ARCHITECTURE.md` §9 record | Header `X-Engine-Token`, value from `MATCHING_INTERNAL_TOKEN`; no default (`:?` in Compose); the engine answers `401` when the token is missing, wrong or not configured; compared with `hmac.compare_digest`; never logged. Not implemented |
| PR #148, #153: match-run retry, evidence-failure and disposition permissions | Abhishek | Live requests through the proxy: anonymous and each role; missing CSRF token; blank reason; Accept on a non-eligible result; `PUT`/`PATCH`/`DELETE` | `401` / `403` / `403 csrf_failed` / `400` / `400` / `405` as specified. Only the Reviewer can confirm an evidence failure or record a disposition; the actor comes from the session. `policy.py` stays `UNAPPROVED` (`D-09`) |

**Not run:** Docker Compose, Gunicorn and PostgreSQL.

---

## 6. Closure-Condition Verification (24 Dec 2026, `main` `c54f264`)

Run by Ajendra for the closure sequence in the BNCS response of 23 Dec 2026 (§5 of that record, recorded by Aryan in PR #143). SQLite and read-only checks; Docker Compose and PostgreSQL were not run.

| Item | Owner | Check | Result |
|---|---|---|---|
| Condition 7 / R7: unused embedding, Hugging Face and CORS settings (PR #164) | Abhishek | `git grep` for `EMBEDDING`, `HF_HUB`, `TRANSFORMERS`, `TOKENIZERS`, `CORS` in `docker-compose.yml`, both `.env.example` files, `settings.py` and the requirements files; `test_sec_19`, `test_sec_22`, `test_sec_33` | **Verified.** Only comments saying no CORS is used remain. `ai_matching/providers/` deleted (PR #157). `test_sec_19` is now strict: it fails if any `.py` file returns to `providers/` (checked with a planted file) |
| `ISSUE-017` / `SEC-20`: unused `CORS_ALLOWED_ORIGINS` | Abhishek | As above | **Closed** (PR #164) |
| Condition 8 / R8 / `SEC-09`: frontend packages | Priyanka | `npm audit --omit=dev --audit-level=high` and `npm audit` (`frontend/`); `npm audit` (`e2e/`); `frontend/Dockerfile` final stage | **Reassessed: Low.** Production: 0. Development only: `jsdom` and `parse5` (High, denial of service when parsing hostile HTML) and `vitest` and `@vitest/mocker` (Moderate, file read or code injection through the Vitest server). The fixes need major upgrades (`jsdom` 29, `vitest` 5). They run only in local and CI unit tests on the team's own code and fixtures; the runtime image copies only the Next.js standalone output. E2E: 0. Recommendation for Priyanka: upgrade when the tests pass on the new majors; until then this needs no further action for the pilot |
| `NEW-41`: `main` ruleset | Aryan | GitHub API `rules/branches/main` and `branches/main` | **Not enforced yet.** Active rules: pull request required (`required_approving_review_count: 0`) and no force push. No required status checks and no up-to-date requirement. Retest after Aryan changes the ruleset |
| `ISSUE-028` / `SEC-21`: CSP | Priyanka | `frontend/next.config.ts` on `main` after PR #155 | Header as checked in the browser on 21 Dec, plus `object-src 'none'`. No further action |
| TD-13 / `ISSUE-048` / `O-3`: engine token | Abhishek, Alok | ARCHITECTURE §9 on PR #143 | Recorded as decided (21 Dec), matching the conditions in §5. **Not built**; required before any hosted environment (R6) |
| D-22 / R9: roles | BNCS, Abhishek | `policy.py` on `main` | Three roles approved as built; `ACCESS_CONTROL_MATRIX.md` §4 updated with the retry, evidence-failure and disposition rows. `UNAPPROVED` marker still in `policy.py` (NEW-05, Abhishek) |
| `NEW-39`: scope of a confirmed evidence failure | Abhishek, Alok | `policy.py`, `apps/matching/services/supplier_selector.py` | Permission unchanged and correct (Reviewer only, reason mandatory, audited). The scope fix is not built; until it is, a confirmed failure must not be used on evidence shared between requirements (RSK-16). Retest when built |
