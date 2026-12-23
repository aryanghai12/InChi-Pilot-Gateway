# Backend Handover — InChi Pilot Gateway v0.1

**Workstream:** Application Backend and Access-Control (AGENTS.md §C5)
**Handed over by:** Abhishek Kumar
**State as of:** 21 December 2026, `main` at `a794399` (M7 and NEW-28 merged through PR #153 on 20 Dec 2026)
**For:** whoever maintains the Django application layer next, the reviewers of the handover pack, and the team members whose work depends on the API.

Synthetic data only. Non-production pilot. This document replaces the Week 1 presentation notes (29 Oct 2026) that were kept outside the repository.

---

## 1. Summary

The Django/DRF application layer covers modules M1 to M7, M9 and M10. Every endpoint is authenticated, role-checked against one permission matrix (`apps/accounts/policy.py`, marked UNAPPROVED until it matches the decided D-09 matrix; see section 5), validated by serializers, and audited in the same transaction as the change.

| Status | What |
|---|---|
| **Live on `main`** | M1 auth and users, M2–M3 registry, M4 readiness, M5 buyer requirements (with the BNCS v1.3 Ready gate, NEW-33), M6 match runs and retry (IF-08, D-26), M7 dispositions (`/api/v1/matching/dispositions/`) with `current_disposition` on match-run results, NEW-28 Reviewer-confirmed evidence failure (`/api/v1/evidence/{id}/confirm-failure/`), M9 dashboard, M10 audit history, shared login throttle (NEW-06), embedding settings removed (NEW-29) |
| **Not built (blocked)** | M8 opportunities API (scope decision D-24), five-role model (D-22, NEW-05) |

---

## 2. Ownership boundaries

| Area | Owner | Notes |
|---|---|---|
| `backend/config/`; serializers, views, permissions, services and URLs in each app; `docs/api/openapi.yaml`; `requirements*.txt`; `.env.example`; `docker-compose.yml` (backend parts); backend guides | **Backend (C5)** | This handover |
| `models.py`, `migrations/`, `seed_demo`, dashboard queries | Vishal Chauhan (C6) | Describe schema needs to him; never edit models or migrations |
| `backend/ai_matching/` and `backend/apps/matching/services/`, `schemas/`, `integrations/` | Alok Tiwari (C7) | Backend calls `run_matching()`; changes in `supplier_selector.py` need his review |
| `frontend/` | Priyanka Singh (C4) | Consumes `openapi.yaml` |
| `e2e/`, CI test jobs | Harish Pal (C8) | |
| Security review, `.github/` security jobs | Ajendra Nath Tripathi (C2) | Reviews any auth, policy or settings change |
| `ISSUES.md`, governance registers | Aryan Ghai (C1) | |

The authoritative list is [ARCHITECTURE.md §4](../docs/ARCHITECTURE.md#4-repository-layout-and-ownership).

---

## 3. How a request flows

```
Browser → Next.js (port 3000, single origin, TD-09)
        → /api/ rewrite → Django under gunicorn (port 8000, internal)
            SecurityMiddleware → WhiteNoise → CorrelationIdMiddleware (X-Correlation-ID)
            → Session + CSRF middleware
            → DRF: CsrfAwareSessionAuthentication, IsAuthenticated (deny by default)
            → view: RolePermission + policy_resource → accounts/policy.py
            → serializer validation → service / transaction.atomic()
                → model change + audit.services.record_event() (same transaction)
            → config/exceptions.py error envelope on any failure
        → PostgreSQL 17 (audit table append-only by trigger, TD-03)
Match runs: Django → apps/matching/services (Alok) → FastAPI engine (port 8001, internal)
```

---

## 4. Module and endpoint status

All paths are under `/api/v1/`. The full contract with request and response shapes is [`docs/api/openapi.yaml`](../docs/api/openapi.yaml).

| Module | Endpoints | Key rules | Guide |
|---|---|---|---|
| M1 Auth and users | `auth/csrf/`, `auth/login/`, `auth/logout/`, `auth/me/`; `auth/users/` with `activate/`, `deactivate/` | No self-registration (D-12). Login uses `csrf_protect` (TD-05). 401 `not_authenticated` vs 403 `permission_denied` (TD-06). Failed logins: 5 per minute per hashed email, shared by all workers through `DatabaseCache` (TD-04, NEW-06). No self-deactivation | README |
| M2–M3 Registry | `suppliers/` with `complete/`, `archive/`; `products/`; `evidence/` with `verify/` | `version` check (409). Products require `product_type_code` (`CUMIN_SEEDS` / `BLACK_PEPPER`, CFG-04). Evidence links by `subject_type` + `subject_id` (legacy `supplier` / `product` inputs kept in sync during the cutover). `verify/` is Analyst or Admin only (NEW-27) | [Product type and evidence subject guide](FRONTEND_INTEGRATION_PRODUCT_TYPE_EVIDENCE_SUBJECT.md) |
| M4 Readiness | `assessments/` with `submit/`, `submission-gate/`, `start-review/`, `request-information/`, `complete-review/`; `assessments/criteria/`; `assessment-evidence/` | v2.2 §6 questions served verbatim; edit lock after submission; no self-review | [M4 guide](FRONTEND_INTEGRATION_M4_CHINA_READINESS.md) |
| M5 Buyer requirements | `requirements/` with `mark-ready/`, `close/` | Status changes only through actions. Ready gate (NEW-33): only Agriculture & Food (v1.3-C4), a product type (`CUMIN_SEEDS` / `BLACK_PEPPER`, CFG-04), and every mandatory evidence criterion states its assurance level (v1.3-C3) | [M5 guide](FRONTEND_INTEGRATION_M5_DEMAND.md) |
| M6 Match runs | `matching/runs/` (list, create, retrieve), `matching/runs/{id}/retry/` | Rules engine only (D-21). Blocked precondition = 400, no run. Engine failure = stored `failed` run with safe message and error reference, no fallback (D-26). Retry = new run. PUT, PATCH and DELETE give 405 | [M6 guide](FRONTEND_INTEGRATION_M6_MATCHING.md) |
| M7 Dispositions | `matching/dispositions/` (list, create, retrieve) | Reviewer only (M7-AC1). Accept only for `ELIGIBLE` (M7-AC5). None on a failed run (D-26). Append-only versions with `supersedes` | [M7/NEW-28 guide](FRONTEND_INTEGRATION_M7_DISPOSITIONS_NEW28.md) |
| NEW-28 Confirmed evidence failure | `evidence/{id}/confirm-failure/`, `evidence/{id}/confirmed-failures/` | Reviewer only. Structured criterion ID; free text and non-evidence criteria refused (CFG-02). The next run gets Fail instead of Unknown for that evidence | [M7/NEW-28 guide](FRONTEND_INTEGRATION_M7_DISPOSITIONS_NEW28.md) |
| M8 Opportunities | — | **Not built.** Waits for D-24 | — |
| M9 Dashboard | `dashboard/summary/` | Built from stored records | [M9/M10 guide](FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md) |
| M10 Audit history | `audit/events/` (read only) | Admin sees all; other roles see business-record events only | [M9/M10 guide](FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md) |
| Health | `health/` | No login; used by the container healthcheck | — |

The live schema and Swagger UI (`/api/schema/`, `/api/docs/`) need a signed-in session.

---

## 5. Access control

- **Roles:** `platform_admin`, `commercial_analyst`, `reviewer`. The v2.2 five-role model waits for D-22 (NEW-05).
- **One matrix:** `apps/accounts/policy.py` lists every `resource → action → roles`. Never write role checks anywhere else. BNCS decided the permission matrix (D-09: five roles and the v2.2 §4.2 matrix; BNCS-PA, 16 Nov 2026), but the code still has three roles, so `policy.py` stays marked **UNAPPROVED** until it matches that matrix or a change request is approved (D-22, NEW-05).
- **Wiring:** each view sets `permission_classes = (RolePermission,)` and `policy_resource = "<resource>"`. DRF's action name (`list`, `create`, `retrieve`, `update`, or a custom action such as `mark_ready`) is looked up in the matrix. Anything not listed is refused. A method the view does not support returns 405.
- **Object rules** (`OBJECT_RULES`): no self-review of an assessment; no self-deactivation.
- **Denials are audited:** every 403 writes an `access_control` audit event (exception handler).
- **Summary of who may write** (reads are open to all three roles unless stated):

| Action | Roles |
|---|---|
| User management | Platform Admin only (reads too) |
| Create and edit suppliers, products, evidence, assessments, requirements; submit; mark Ready; close | Commercial Analyst |
| Record an evidence condition (`verify/`) | Commercial Analyst, Platform Admin |
| Review assessments, request information | Reviewer |
| Start or retry a match run | Commercial Analyst, Reviewer |
| Record a disposition; confirm an evidence failure | Reviewer |

Any change to `policy.py`, authentication or settings needs Ajendra's review, and every changed entry is listed in the PR.

---

## 6. Conventions to keep

- **Error envelope** (`config/exceptions.py`): `{code, message, field_errors, correlation_id}`. Codes: `validation_error`, `invalid_transition`, `not_authenticated`, `permission_denied`, `csrf_failed`, `not_found`, `method_not_allowed`, `conflict`, `throttled`, `internal_error`. No stack traces are returned.
- **Audit with the change:** call `record_event(..., raise_on_error=True)` inside the same `transaction.atomic()` as the write, so a failed audit rolls the change back (ISSUE-006). `AtomicMutationMixin` covers the standard create, update and destroy; custom actions open their own transaction.
- **Optimistic concurrency:** editable records carry `version`; a stale one returns 409 (`ensure_version_current`, `ConflictError`).
- **Immutable records:** match runs, dispositions, confirmed failures and audit events are never updated or deleted through the API.
- **Pagination:** 25 per page, `?page=N`.
- **Unknown `/api/` paths** return a JSON 404, never an HTML page.
- **Business rules are not invented** (AGENTS §B rule 9): unapproved labels, roles and wording are marked UNAPPROVED in code and in PRs.

---

## 7. Matching integration (M6, M7, NEW-28)

1. `POST matching/runs/` checks the version, loads every candidate product with one prefetch (supplier, evidence, confirmed failures, readiness assessments and their linked products), and picks each product's latest Review Complete assessment (v1.3-C1).
2. `apps/matching/services/matching_service.run_matching()` (Alok) applies the CFG-05 prefilter, builds the request, calls the engine and stores the run through `DjangoMatchRunPersister`. Excluded candidates are listed with a reason code and get no result.
3. On an engine error the run is stored as `failed` with `SAFE_FAILURE_MESSAGE` and an error reference. There is no fallback engine (D-26). `retry/` starts a new run.
4. A Reviewer records dispositions on results of completed runs.
5. NEW-28: a Reviewer confirms an evidence failure; `supplier_selector._evidence_payload` sends the latest one as `reviewer_confirmed_failure`, and the engine gives Fail with the reason and audit event ID. Contract 0.4.0 attaches it to the evidence item, so it applies to every later run that needs that document type.

---

## 8. Run, test and regenerate

Setup, environment variables and Compose are in [README.md](README.md). From `backend/`:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pytest --ds=config.settings apps          # all backend app tests
python -m pytest ai_matching/tests                  # engine (Alok)
python -m pytest --ds=config.settings -rs ../e2e/backend/test_controls.py ../e2e/backend/test_week4_workflows.py ../e2e/backend/test_week5_matching.py ../e2e/backend/test_week6_regression.py
```

Last full local run: the PR #153 branch before it merged (20 Dec 2026, SQLite test settings, Windows): `pytest apps` 380 passed; `ai_matching/tests` 158 passed; e2e 268 passed, 20 skipped (blocked features), 1 failed. The failure is `test_w5_failure_becomes_failed_run_with_no_results_and_audit[unreachable]`, which fails only on Windows (a non-listening port times out instead of refusing the connection) and passes in Linux CI. CI on PR #153 passed before it was merged into `main` (`a794399`). On `main` on 21 Dec 2026, `python manage.py check` reported no issues and `makemigrations --check --dry-run` reported no changes; the full suites were not re-run locally after the merge.

**OpenAPI:** regenerate in the same PR as any API change, **with the PostgreSQL backend, never SQLite** ([docs/api/README.md](../docs/api/README.md)):

```bash
DATABASE_URL=postgresql://postgres@localhost:5432/inchi_ci python manage.py spectacular --file ../docs/api/openapi.yaml
```

CI fails if the committed file differs. Frontend types are then regenerated by Priyanka (`npm run generate-types`).

---

## 9. Open items and owners

| Item | What is left | Owner | Blocked on |
|---|---|---|---|
| NEW-19 | Formatting-only PR for the backend files (`ruff format`, `ruff check --fix`, `Django>=5.2,<5.3`), excluding models, migrations and the matching code | **Backend (C5)** | — (unblocked: PR #153 has merged) |
| ISSUE-017 | Remove the unused empty `CORS_ALLOWED_ORIGINS` line in `docker-compose.yml` | Backend (C5) | Ajendra updating `test_sec_22` first |
| NEW-05 | Five-role model; then remove UNAPPROVED from `policy.py` | Backend (C5) with Vishal (migration) | D-22 (BNCS); PR #143 |
| M8 | Opportunities API (create only from an accepted disposition) | Backend (C5) with Vishal (model) | D-24 (BNCS) |
| ISSUE-048 | Service authentication between Django and the engine (shared secret; header `X-Engine-Token` proposed in `docs/ai/MATCHING_CONTRACT.md` O-3, variable `MATCHING_INTERNAL_TOKEN` proposed) | Abhishek and Ajendra decide; Aryan records it in ARCHITECTURE §9; then Alok (engine) and Backend (Django client) wire it | Decision |
| NEW-33 | Assurance-level wording and block reason text (DEP-13) | Adrika | BNCS wording |
| UI | Disposition and confirm-failure screens and regenerated OpenAPI types | Priyanka | — (in her open PR #155) |
| E2E | Remove the stale "no disposition endpoint" skip reasons in `test_week5_matching.py` and `test_week6_regression.py` | Harish | — (unblocked: PR #153 has merged) |
| NEW-04 | Controlled code lists (units, countries, category) in the data layer | Vishal | — |
| ISSUES.md | Mark NEW-28 (backend part), NEW-33 (e2e part done in #145, UI in #135) and ISSUE-016 (constraint added in #151) at the next re-audit | Aryan | — |

---

## 10. Known limitations

- The permission matrix in `policy.py`, the three-role model and the Ready-gate wording are UNAPPROVED placeholders (D-09 / D-22, DEP-13).
- The disposition outcome codes (`ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION`, `REJECT`) and the mandatory reason are **Decided** (D-06; BNCS-PA, 16 Nov 2026, v2.2 §5.1 and §8.3). Who may record a disposition is part of the permission matrix: D-06 names the Reviewer or Administrator, while the code allows the Reviewer only, and `policy.py` stays UNAPPROVED until it matches the decided D-09 matrix (D-22). The `Superseded` state from D-06 is not built.
- Only Agriculture & Food is active (CFG-04); other categories cannot be marked Ready or matched.
- `select_for_update` locking for dispositions and confirmed failures has not been exercised on PostgreSQL under real concurrency; the unique constraint and the 409 path are tested.
- A confirmed evidence failure cannot be withdrawn through the API (append-only); new evidence that satisfies the criterion passes again.
- Ruff is not clean outside the matching code (NEW-19).
- Not a production system: no hosted staging (D-16), no production secrets, synthetic data only.

---

## 11. Where to start

1. Read AGENTS.md §B and §C5, then this document.
2. Run the checks in section 8 on a fresh clone.
3. Read `apps/accounts/policy.py`, `config/exceptions.py`, `apps/audit/services.py` and one complete module (for example `apps/demand/`: `services.py`, `serializers.py`, `views.py`, `test_api.py`) to see the patterns.
4. Pick up the open items in section 9 that are not blocked.
