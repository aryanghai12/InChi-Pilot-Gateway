# Security Remediation Register — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author & Maintainer** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | Active Ledger (Synced with `upstream/main` PRs #83–#87, #101, #104, #107, #109 — 1 Dec 2026) |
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
| **SEC-07** | TD-04, NEW-06 | Low / Medium | Backend Auth | Ajendra / Abhishek | Lack of login attempt throttling on `/api/v1/auth/login/` allowing brute-force credential guessing. | **In Remediation (Login-Only XFF Fix in PR #108; Per-Worker Limitation Documented; Pending @Abhishekkumar071 Sign-Off)** | `FailedLoginRateThrottle` (`LoginView`-only at `5/minute` per worker, i.e. up to `15/minute` across 3 Gunicorn workers under default `LocMemCache` until `@Abhishekkumar071` adds shared `DatabaseCache`) keys on hashed normalised attempted email with `REMOTE_ADDR` fallback + `NUM_PROXIES = 0` (no global `DEFAULT_THROTTLE_CLASSES` on `/auth/csrf/`). HTTP `429` (`throttled`) in `exceptions.py` & `openapi.yaml`. Single-process tests `test_sec_17`, `test_sec_20`, `test_sec_20b` pass. |
| **SEC-08** | — | High | Backend Dependencies | Abhishek / Ajendra | Known DoS vulnerabilities in DRF 3.15.2 (CVE-2026-114138, PYSEC-2026-3827). | **Resolved** | Upgraded `djangorestframework>=3.18.2,<4.0.0` in `backend/requirements.txt`. |
| **SEC-09** | — | Medium | Frontend Dev Tooling | Priyanka / Ajendra | Prototype pollution in offline test runner devDependency `tinypool` (GHSA-85c8-ppgw-ccpr). | **Mitigated** | Production frontend CI gate scoped strictly to runtime dependencies (`npm audit --omit=dev`). |
| **SEC-10** | **AUD-01**, QA-004 | **Critical** | Backend Auth / M1 | Abhishek | Anonymous self-registration with arbitrary role assignment allowed attacker to become `platform_admin` and enumerate accounts. | **Resolved & Retested (PR #83 / #109)** | Fixed in PR #83 (`f20ca31`, merged 29 Nov): `RegisterView`, `VerifyAccountView`, and `verify/status/` routes removed; unverified login rejected. **Retested 1 Dec 2026 by Ajendra:** `test_sec_16_aud01_self_registration_blocked_verified_closed` and `test_issue_83_*` pass (`404` on onboarding routes, `400` on unverified login). |
| **SEC-11** | **AUD-15** | **High** | Backend Admin / M1 | Abhishek | Django Admin `UserAdmin` saved plaintext passwords and allowed granting `is_superuser` / self-deactivation. | **Resolved & Retested (PR #84 / #109)** | Fixed in PR #84 (`312eecf`) & `084eff8` (merged 29 Nov): inherits `django.contrib.auth.admin.UserAdmin`, uses `CustomUserCreationForm` (PBKDF2), blocks `is_superuser` escalation & self role-change/deactivation, audits password changes without secrets. **Retested 1 Dec 2026 by Ajendra:** `test_sec_15`, `test_issue_84_*`, and `PR109ReviewFollowUpTests` pass. |
| **SEC-12** | **AUD-03**, AUD-04, **NEW-02** | **High** | Frontend UI / M2, M9 | Priyanka | Documents UI shows forbidden "Verified" badges (AC-09); Dashboard shows readiness % and `% Match` bars; Products shows forbidden translation card. | **Open** | Login demo button removed in PR #78 (`2214651`), but forbidden "Verified" / percentage labels remain on `documents`, `dashboard`, and `products` pages (`NEW-02`). |
| **SEC-13** | **AUD-05**, NEW-10, ISSUE-045 | **High** | Quality / CI | Abhishek / Harish | Readiness (M4) and Demand (M5) lacked backend tests; CI omits full backend/engine/lint/OpenAPI checks. | **Partly Resolved** | 16 readiness and demand tests added in PRs #101 & #104 (`2827ffd`, `939d501`, `1d0bbe8`), but live in `tests.py` files not collected by default `pytest apps` or CI (`NEW-10`, `ISSUE-045`). |
| **SEC-14** | **AUD-07**, ISSUE-048 | **Medium** | AI Matching Runtime | Alok / Ajendra | `.env.example` named an unapproved embedding model default without D-11 closure; library absent from base image. | **Partly Resolved (.env.example fixed)** | Under D-21 (30 Nov), no embedding model is required for MVP. Root `.env.example` updated to `EMBEDDING_PROVIDER=none` and empty `EMBEDDING_MODEL_NAME=` (`test_sec_21`). Compose resource limits & internal matching auth remain open (`ISSUE-048`). |
| **SEC-15** | **ISSUE-019** | **Medium** | CI / Security (`security.yml`) | Ajendra | `security.yml` only audited `backend/requirements.txt`, missed `e2e/package-lock.json` and 5 Python manifests, and lacked `manage.py check --deploy`. | **Resolved (This PR)** | Updated `.github/workflows/security.yml` to audit all 6 Python requirements manifests, `frontend` + `e2e` `npm audit`, and execute `manage.py check --deploy` with production-like env checks. |
| **SEC-16** | **ISSUE-011** | **Medium** | Backend Auth / Config | Abhishek | Authenticated requests without `X-CSRFToken` return `code: "permission_denied"` instead of `"csrf_failed"`, bypassing frontend CSRF retry. | **Open** | Tracked in `ISSUES.md` (`ISSUE-011`). Ajendra designated Reviewer. |
| **SEC-17** | **ISSUE-041** | **Medium** | Backend Config (`settings.py`, `.env.example`) | Abhishek / Ajendra | Insecure fallback defaults (`DEBUG=True`, hardcoded fallback `SECRET_KEY`, silent SQLite fallback without audit triggers). | **Partly Resolved (Root `.env.example` + CI)** | Root `.env.example` set to `DJANGO_DEBUG=False` (`test_sec_21`) and `security.yml` validates `check --deploy` under prod env vars. `backend/config/settings.py` & `backend/.env.example` defaults remain open for Abhishek (`ISSUE-041`). |
| **SEC-18** | **ISSUE-044** | **Medium** | Documentation / Secrets | Abhishek / Ajendra | Hardcoded example passwords (`AdminPass123!`, `AnalystPass123!`) published in `backend/README.md`. | **Open** | Frontend demo credentials removed (`2214651`). Pending Abhishek's `backend/README.md` cleanup before adding hard-fail Gitleaks rule in `.gitleaks.toml`. |
| **SEC-19** | **ISSUE-022/023**, ISSUE-024 | **Medium** | Frontend Auth (`src/`) | Priyanka | `(workspace)/layout.tsx` keeps `FALLBACK_DEMO_USER` on failed `/auth/me/`; `login/page.tsx` uses unvalidated `next` query param. | **Open** | Login page demo button removed (`2214651`). Layout fallback and `next` URL sanitizer (`^/(?!/)`) open; Ajendra designated Reviewer. |
| **SEC-20** | **ISSUE-015**, ISSUE-017 | **Low** | Backend API / Config | Abhishek | `/api/schema/` and `/api/docs/` lack `IsAuthenticated` serve permissions; `django-cors-headers` still installed contrary to `TD-09`. | **Open** | Tracked in `ISSUES.md` (`ISSUE-015`, `ISSUE-017`). Ajendra designated Reviewer. |
| **SEC-21** | **ISSUE-028**, NEW-07 | **Low** | Frontend Headers / Middleware | Priyanka | `next.config.ts` lacks `Content-Security-Policy` header; `middleware.ts` cookie-presence check vs `TD-10` needs decision record or removal. | **Open** | Reviewed in `WEEK6_CONFIG_LOCK_AND_BACKUP_REVIEW.md` §2; CSP baseline provided (`ISSUE-028`, `NEW-07`). Ajendra designated Reviewer. |
| **SEC-22** | **ISSUE-032** | **Low** | Database Backup Protection | Vishal / Ajendra | Local `pg_dump` artifacts lacked `.gitignore` block; `backup-recovery.md` omits `umask 077` / post-restore `TD-03` trigger verification & uses stale port/name. | **Partly Resolved (`.gitignore` locked)** | Added `*.dump`, `*.sql`, `*.sql.gz`, `*.bak`, `backups/` to `.gitignore` (`test_sec_21`). Backup doc updates open for Vishal (`WEEK6_CONFIG_LOCK_AND_BACKUP_REVIEW.md` §4). |
| **F1** | **AI Review F1** | **High** | AI Matching Preprocessing (`ai_matching/services/preprocessing.py:355`) | Alok | On `main`, `prepare_candidate()` builds `evidence_types` ignoring `expiry_date`, `presence_status`, and `review_status` (violates `D-04`, v2.2 §9.2 rule 7 & §7). Fix proposed in **PR #116** (`PreparedEvidence` + `effective_condition()`). | **Fix in PR #116 (Open)** | Merge PR #116; Ajendra formal retest & Harish regression test queued for Week 7 Phase 4. |
| **F2** | **AI Review F2**, `ISSUE-006` | **High** | Matching Audit Persistence (`apps/matching/services/result_handler.py:172`) | Abhishek / Alok / Vishal (DB) | On `main`, `persist_outcome()` calls `record_event()` inside `transaction.atomic()` without `raise_on_error=True` (`AC-23`). Fix proposed in **PR #118** (`ISSUE-006` default raise inside atomic block) and **PR #116**. | **Fix in PR #118 / #116 (Open)** | Verify audit-failure propagation and Vishal's PostgreSQL rollback proof in Week 7 Phase 4 after merge. |
| **F3** | **AI Review F3**, `ISSUE-048` | **Medium** | Django ↔ Engine Bridge (`ai_matching/api/dependencies.py`, `ai_engine_client.py`) | Alok / Ajendra / Abhishek | No service-to-service authentication header enforced between Django and FastAPI (`THREAT_MODEL` Boundary 3; still open in PR #116). | **Open** | Port `8001` is `expose`-only (`test_sec_22`). Enforce shared `X-Internal-Service-Token` or formally record local Compose isolation acceptance in `ARCHITECTURE.md §9`. |
| **F4** | **TD-04**, `NEW-06` | **Low** | Auth & Matching Throttling | Abhishek / Ajendra | On `main`, `NEW-06` remains open. XFF-safe login throttling (`5/min`, `NUM_PROXIES=0`, hashed email key) implemented in **PR #108 (`b584533`)**; upcoming `match_run` API (`M6`) must also enforce throttling. | **Login: PR #108 (Pending Abhishek Sign-Off) · Match API: Pending M6** | Verified in PR #108 (`test_sec_17`, `test_sec_20`, `test_sec_20b`); apply M6 throttle upon integration. |
| **F5** | **AUD-07**, `ISSUE-048`, `D-05` HTTP 503 | **Medium** | Rules-Only Config & `503` Gate (`D-05` / `D-21`) | Alok / Abhishek / Ajendra | Semantic similarity is not approved (`D-05`/`D-21`). Root `.env.example` locked in PR #108; on `main`, `scoring_config.py::require_usable()` raises HTTP `503` on `hybrid_weights` (**removed in PR #116**). Category attributes/inclusion rules must come strictly from BNCS config. | **Partly Resolved (PR #108 + PR #116 Open)** | Merge PR #108 & PR #116; coordinate `D-25` / Product Authority with Aryan. |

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

### Finding SEC-12 / AUD-03 / NEW-02: Prohibited "Verified" Badges & Percentage Scores in UI
* **Severity**: **High** (False compliance claims in UI, direct acceptance criteria failure)
* **Affected Component**: `frontend/src/app/(workspace)/documents/page.tsx`, `dashboard/page.tsx`, `products/page.tsx`
* **Lead Owner**: Priyanka Singh (Frontend) · **Reviewers**: Adrika T Kumar (Product), Ajendra Nath Tripathi (Security)
* **Violation**: Direct violation of Acceptance Criterion **AC-09** and Baseline v2.2 §3.1, §7.1, §9.4, §10.1, CR-16.
* **Remediation Guidance**: Replace "Verified" labels with Baseline v2.2 §7 evidence conditions; remove readiness percentages and `% Match` bars; use CR-16 values (`Not Available` / `Draft` / `Human Reviewed`).

---

### Finding SEC-13 / AUD-05 / NEW-10: Readiness & Demand Test Collection and CI Coverage Gaps
* **Severity**: **High** (Partly Resolved — tests authored, collection/CI gap open)
* **Affected Component**: `backend/apps/readiness/tests.py`, `backend/apps/demand/tests.py`, `.github/workflows/ci.yml`
* **Lead Owner**: Abhishek Kumar (Backend), Harish Pal (QA) · **Reviewer**: Ajendra Nath Tripathi (DevSecOps)
* **Status Update**: 16 tests were added in PRs #101 & #104 (`2827ffd`, `1d0bbe8`, `939d501`), but pytest's default discovery (`test_*.py`) does not collect `tests.py`, and `ci.yml` only targets `accounts` and `registry`. Rename/reorganize into `tests/test_*.py` packages and enable full suite + matching tests + Ruff + OpenAPI drift check in `ci.yml`.

---

### Finding SEC-14 / AUD-07: Unapproved Embedding Model Default in `.env.example`
* **Severity**: **Medium** (Governance violation under AGENTS.md §A & Decision D-21)
* **Affected Component**: `.env.example`, `backend/ai_matching/`
* **Lead Owner**: Alok Tiwari (AI) · **Reviewers**: Ajendra Nath Tripathi (Security), Aryan Ghai (Coordination)
* **Status Update (Post D-21, 30 Nov 2026)**: Because BNCS decided under **D-21** that MVP matching is deterministic rules-only (no semantic embeddings in Must scope), no embedding library installation is required in the runtime image. Remove the unrecorded model default from `.env.example` so code/config remain clean until a post-MVP *Could* phase is approved.
