# Backend Handover — InChi Pilot Gateway v0.1

**Workstream:** Application Backend and Access-Control (AGENTS.md §C5)
**Handed over by:** Abhishek Kumar
**State as of:** 30 December 2026, branched from `main` at `812840a`
**For:** whoever maintains the Django application layer next, the reviewers of the handover pack, and the team members whose work depends on the API.

Synthetic data only. Non-production pilot. This document replaces the Week 1 presentation notes (29 Oct 2026) that were kept outside the repository.

---

## 1. Summary

The Django/DRF application layer covers modules M1 to M7, M9 and M10. Every endpoint is authenticated, role-checked against one permission matrix (`apps/accounts/policy.py`; the three roles and the matrix are approved as built, APR-01 and APR-02), validated by serializers, and audited in the same transaction as the change.

| Status | What |
|---|---|
| **Live on `main`** | M1 auth and users; M2–M3 registry with product type, evidence subject and evidence verification (explicit condition, NEW-37); M4 readiness, with assessment evidence linked by evidence ID (NEW-36); M5 buyer requirements with the Ready gate (NEW-33, NEW-34) and append-only version history (TD-14, ISSUE-008); M6 match runs and retry (IF-08, D-26), each linked to the requirement version; M7 dispositions; Reviewer-confirmed evidence failure scoped to one requirement (NEW-28, NEW-39, APR-43); M9 dashboard (current readiness per product, NEW-35); M10 audit history; shared login throttle (NEW-06); engine token (TD-13) |
| **Not built** | M8 opportunities (Phase 2, D-24, APR-10); grade and a list of mandatory documents per product (wait for BNCS). **Built and switched off:** the four dictionary attributes (APR-14, NEW-54) |

Engine contract `0.8.0`, rules `v2.2-rules-r8` (Alok, PRs #206, #210 and #212).

---

## 2. Ownership boundaries

| Area | Owner | Notes |
|---|---|---|
| `backend/config/`; serializers, views, permissions, services and URLs in each app; `docs/api/openapi.yaml`; `requirements*.txt`; `.env.example` (root and `backend/`); `docker-compose.yml` (backend parts); backend guides | **Backend (C5)** | This handover |
| `models.py`, `migrations/`, `seed_demo`, dashboard queries | Vishal Chauhan (C6) | Describe schema needs to him; never edit models or migrations |
| `backend/ai_matching/` and `backend/apps/matching/services/`, `schemas/`, `integrations/` | Alok Tiwari (C7) | Backend calls `run_matching()`; changes there need his review |
| `frontend/` | Priyanka Singh (C4) | Consumes `openapi.yaml` |
| `e2e/`, CI test jobs | Harish Pal (C8) | |
| Security review, `.github/` security jobs | Ajendra Nath Tripathi (C2) | Reviews any auth, policy or settings change |
| `ISSUES.md`, governance registers | Aryan Ghai (C1) | |

The authoritative list is [ARCHITECTURE.md §4](../docs/ARCHITECTURE.md#4-repository-layout-and-ownership).

---

## 3. How a request flows

```
Browser → Next.js (port 3000, single origin, TD-09; no CORS)
        → /api/ rewrite → Django under gunicorn (port 8000, internal)
            SecurityMiddleware → WhiteNoise → CorrelationIdMiddleware (X-Correlation-ID)
            → Session + CSRF middleware
            → DRF: CsrfAwareSessionAuthentication, IsAuthenticated (deny by default)
            → view: RolePermission + policy_resource → accounts/policy.py
            → serializer validation → service / transaction.atomic()
                → model change + audit.services.record_event() (same transaction)
            → config/exceptions.py error envelope on any failure
        → PostgreSQL 17 (audit table append-only by trigger, TD-03)
Match runs: Django → apps/matching/services (Alok) → FastAPI engine (port 8001, internal),
            with the shared secret in the X-Engine-Token header (TD-13)
```

---

## 4. Module and endpoint status

All paths are under `/api/v1/`. The full contract with request and response shapes is [`docs/api/openapi.yaml`](../docs/api/openapi.yaml).

| Module | Endpoints | Key rules | Guide |
|---|---|---|---|
| M1 Auth and users | `auth/csrf/`, `auth/login/`, `auth/logout/`, `auth/me/`; `auth/users/` with `activate/`, `deactivate/` | No self-registration (D-12). Login uses `csrf_protect` (TD-05). 401 `not_authenticated` vs 403 `permission_denied` (TD-06). Failed logins: 5 per minute per hashed email, shared by all workers through `DatabaseCache` (TD-04, NEW-06). No self-deactivation | README |
| M2–M3 Registry | `suppliers/` with `complete/`, `archive/`; `products/`; `evidence/` with `verify/` | `version` check (409). Supplier and product create/update/`complete/`/`archive/` record append-only versions (`SupplierVersion`, `ProductVersion`; NEW-50, APR-46). Supplier country is a two-letter ISO code, never converted (CFG-12). Products require `product_type_code` (`CUMIN_SEEDS` / `BLACK_PEPPER`, CFG-04). Evidence links by `subject_type` + `subject_id` and accepts `test_date` (never future, NEW-40) and `lot_number`. `verify/` needs an explicit condition, with no default (NEW-37, APR-19); Analyst or Admin only (NEW-27) | [Product type and evidence subject guide](FRONTEND_INTEGRATION_PRODUCT_TYPE_EVIDENCE_SUBJECT.md) |
| M4 Readiness | `assessments/` with `submit/`, `submission-gate/`, `start-review/`, `request-information/`, `complete-review/`; `assessments/criteria/`; `assessment-evidence/` | v2.2 §6 questions served verbatim; edit lock after submission; no self-review; `start-review` is a Reviewer action (APR-02); assessment evidence points to an evidence record by ID (NEW-36); `complete-review/` blocks `ready_for_matching` when `CR-05` is blank (NEW-44) or responsible `CR-14` evidence is missing, expired (including a laboratory report whose `test_date` is > 90 days before the check date or a future `test_date`, `NEW-40`), or unresolved discrepant regardless of `"Yes"`/`"No"`/`"Unknown"` answer, while resolving via `assessment-evidence` PATCH or `evidence/{id}/verify/` clears `CR-14` (NEW-49, APR-47); optional vs unmapped evidence warnings are surfaced non-blockingly in `evidence_warnings` | [M4 guide](FRONTEND_INTEGRATION_M4_CHINA_READINESS.md) |
| M5 Buyer requirements | `requirements/` with `mark-ready/`, `close/` | Status changes only through actions. Ready gate: only Agriculture & Food, blocked with the approved text "Category is not active for the MVP demonstration (Phase 2)." (v1.3-C4, APR-16); a product type (CFG-04); every mandatory evidence entry states `verification` and a boolean `declaration_permitted` (NEW-34, APR-15). Every create, edit and status change saves an append-only version; a material edit to a Ready requirement (including one that breaks the Ready gate) saves and returns it to Draft (TD-14, NEW-46). No endpoint reads the version history yet | [M5 guide](FRONTEND_INTEGRATION_M5_DEMAND.md) |
| M6 Match runs | `matching/runs/` (list, create, retrieve), `matching/runs/{id}/retry/` | Rules engine only (D-21). Blocked precondition = 400, no run. Engine failure, including a rejected engine token, = stored `failed` run with safe message and error reference, no fallback (D-26). Returns `contract_version`, `dictionary_version`, immutable `requirement_snapshot`, per-result `supplier_snapshot`/`product_snapshot`/`evidence_snapshot` (`NEW-50`), and `mandatory_findings[].reason_code` (`NEW-51`). Retry = new run. PUT, PATCH and DELETE give 405 | [M6 guide](FRONTEND_INTEGRATION_M6_MATCHING.md) |
| M7 Dispositions | `matching/dispositions/` (list, create, retrieve) | Reviewer only (M7-AC1, APR-03). Accept only for `ELIGIBLE` from a current evaluation: requirement, supplier, product, assessment, supporting evidence and matching rules must match the run (`APR-20`, `NEW-52`). `HOLD_FOR_INFORMATION` and `REJECT` stay open; none on a failed run (D-26). Append-only versions with `supersedes` | [M7/NEW-28 guide](FRONTEND_INTEGRATION_M7_DISPOSITIONS_NEW28.md) |
| Confirmed evidence failure | `evidence/{id}/confirm-failure/`, `evidence/{id}/confirmed-failures/` | Reviewer only. `requirement_id` is required, and optional `lot_number` defaults to the evidence item's tested lot (`NEW-40`); applies only to that requirement and tested lot (`APR-43`, `NEW-39`). It stays with the evidence record, whatever its dates or condition; a renewed document is a new record. FAIL only when every document of that type has a failure in scope (rules r4 and later) | [M7/NEW-28 guide](FRONTEND_INTEGRATION_M7_DISPOSITIONS_NEW28.md) |
| M8 Opportunities | — | **Not built.** Phase 2 (D-24, APR-10); the `opportunity` policy entries are marked INACTIVE | — |
| M9 Dashboard | `dashboard/summary/` | Built from stored records. Readiness outcomes count each product once, by its latest Review Complete assessment, with earlier reviews counted apart as history and archived suppliers/products excluded (`APR-17`, `APR-49`, `NEW-35`); work queue of 20 rows, newest first (D-08) | [M9/M10 guide](FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md) |
| M10 Audit history | `audit/events/` (read only) | Admin sees all; other roles see business-record events only | [M9/M10 guide](FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md) |
| Health | `health/` | No login; used by the container healthcheck | — |

The live schema and Swagger UI (`/api/schema/`, `/api/docs/`) need a signed-in session.

---

## 5. Access control

- **Roles:** `platform_admin`, `commercial_analyst`, `reviewer`. BNCS approved keeping three roles (D-22, APR-01, CRQ-002).
- **One matrix:** `apps/accounts/policy.py` lists every `resource → action → roles`, approved as built (D-09, APR-02; Reviewer-only disposition, APR-03; NEW-05). Never write role checks anywhere else. A new or changed entry needs BNCS approval and is marked `UNAPPROVED` until then.
- **Wiring:** each view sets `permission_classes = (RolePermission,)` and `policy_resource = "<resource>"`. DRF's action name (`list`, `create`, `retrieve`, `update`, or a custom action such as `mark_ready`) is looked up in the matrix. Anything not listed is refused. A method the view does not support returns 405.
- **Object rules** (`OBJECT_RULES`): no self-review of an assessment; no self-deactivation.
- **Denials are audited:** every 403 writes an `access_control` audit event (exception handler).
- **Summary of who may write** (reads are open to all three roles unless stated):

| Action | Roles |
|---|---|
| User management | Platform Admin only (reads too) |
| Create and edit suppliers, products, evidence, assessments, requirements; submit; mark Ready; close | Commercial Analyst |
| Record an evidence condition (`verify/`) | Commercial Analyst, Platform Admin |
| Start a review, review assessments, request information | Reviewer |
| Start or retry a match run | Commercial Analyst, Reviewer |
| Record a disposition; confirm an evidence failure | Reviewer |

Any change to `policy.py`, authentication or settings needs Ajendra's review, and every changed entry is listed in the PR.

---

## 6. Conventions to keep

- **Error envelope** (`config/exceptions.py`): `{code, message, field_errors, correlation_id}`. Codes: `validation_error`, `invalid_transition`, `not_authenticated`, `permission_denied`, `csrf_failed`, `not_found`, `method_not_allowed`, `conflict`, `throttled`, `internal_error`. No stack traces are returned.
- **Audit with the change:** call `record_event(..., raise_on_error=True)` inside the same `transaction.atomic()` as the write, so a failed audit rolls the change back (ISSUE-006). `AtomicMutationMixin` covers the standard create, update and destroy; custom actions open their own transaction.
- **Optimistic concurrency:** editable records carry `version`; a stale one returns 409 (`ensure_version_current`, `ConflictError`).
- **Immutable records:** match runs, dispositions, confirmed failures, requirement versions and audit events are never updated or deleted through the API.
- **Pagination:** 25 per page, `?page=N`.
- **Unknown `/api/` paths** return a JSON 404, never an HTML page.
- **Business rules are not invented** (AGENTS §B rule 9): only unapproved labels, roles and wording are marked `UNAPPROVED` in code and in PRs. Today that is only the assurance-level message wording (DEP-13).

---

## 7. Matching integration (M6, M7, confirmed failures)

1. `POST matching/runs/` checks the version, loads every candidate product with one prefetch (supplier, evidence, confirmed failures, readiness assessments and their linked products), and picks each product's latest Review Complete assessment (v1.3-C1).
2. `apps/matching/services/matching_service.run_matching()` (Alok) applies the CFG-05 prefilter, builds the request, calls the engine with the `X-Engine-Token` header (TD-13) and stores the run through `DjangoMatchRunPersister`, linked to the requirement version. Excluded candidates are listed with a reason code and get no result.
3. On an engine error (including a rejected token, `engine_token_rejected`) the run is stored as `failed` with `SAFE_FAILURE_MESSAGE` and an error reference. There is no fallback engine (D-26). `retry/` starts a new run.
4. A Reviewer records dispositions on results of completed runs.
5. Confirmed failures: a Reviewer confirms a failure for one requirement (`requirement_id`) and optional `lot_number` (defaults to the evidence item's tested lot, `NEW-40`). Django sends it only to runs of that requirement, for evidence still linked to the same supplier or product and tested lot; dates do not end it. The engine treats that document as unable to satisfy the criterion, and gives FAIL only when every document of that type has a failure in scope (APR-43; rules r4 and later).

---

## 8. Run, test and regenerate

Setup, environment variables and Compose are in [README.md](README.md) and [docs/IMPLEMENTATION.md](../docs/IMPLEMENTATION.md). For a native run, copy `backend/.env.example` to `backend/.env`: it lists `FASTAPI_MATCHING_URL` (`http://127.0.0.1:8001` natively; Compose uses `http://matching:8001`) and `MATCHING_INTERNAL_TOKEN`, which must be the same value in the engine's terminal. From `backend/`:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pytest --ds=config.settings apps          # all backend app tests
python -m pytest ai_matching/tests                  # engine (Alok)
python -m pytest --ds=config.settings -rs ../e2e/backend/test_controls.py ../e2e/backend/test_week4_workflows.py ../e2e/backend/test_week5_matching.py ../e2e/backend/test_week6_regression.py
```

Test results for each change are recorded in its PR description; the PR for this update lists the latest full run.

**OpenAPI:** regenerate in the same PR as any API change, **with the PostgreSQL backend, never SQLite** ([docs/api/README.md](../docs/api/README.md)):

```bash
DATABASE_URL=postgresql://postgres@localhost:5432/inchi_ci python manage.py spectacular --file ../docs/api/openapi.yaml
```

CI fails if the committed file differs. Frontend types are then regenerated by Priyanka (`npm run generate-types`).

---

## 9. Open items and owners

| Item | What is left | Owner | Blocked on |
|---|---|---|---|
| NEW-46 | Resolved in PR #202: gate-breaking material edits on a Ready requirement save and return to Draft (TD-14) | Backend (C5) | — |
| NEW-44 | Resolved in PR #202: `complete-review/` blocks `ready_for_matching` when `CR-05` is blank (`submit/` stays open per APR-07) | Backend (C5) | — |
| NEW-49 | CR-14 evidence block (missing, expired or open discrepancy, whatever the answer; "Yes" also needs an audited resolution; the answer may name only evidence linked to CR-14 on the same assessment) and `evidence_warnings` (`optional` vs `undetermined_pending_apr14`) implemented in PR #202 (`APR-47`); per-commodity mandatory evidence mappings deferred | Backend (C5), Data (C6) | APR-14 (commodity evidence mappings) |
| NEW-50 | Storage and persister built (PRs #204, #207); API `record()` calls on supplier/product create, edit, complete and archive, and snapshots on runs and results, built in PR #214 (`APR-46`) | Vishal, Backend, Alok | Alok demo, Albert verification |
| NEW-52 | Resolved on `fix/c5-new52-apr49`: `MatchDispositionCreateSerializer` refuses `ACCEPT_FOR_FOLLOW_UP` if requirement, supplier, product, assessment, supporting evidence or rules changed since the run (`APR-20`); Hold and Reject stay available | Backend (C5) | — |
| NEW-35 | BNCS approved `APR-49` on 31 Dec 2026: latest Review Complete once per product, earlier results as separate history, archived suppliers/products excluded, no backfill. `dashboard/views.py` excludes archived products and clears `UNAPPROVED` wording (`dashboard/queries.py` remains for Vishal C6) | Backend (C5), Data (C6) | Vishal (`queries.py`), Harish (QA live check) |
| NEW-40 | Storage (PR #204), engine 90-day and lot rules (PR #210, rules r7), C5 API fields (`test_date` rejecting future dates, `lot_number` on evidence and `confirm-failure/`, PR #214), and the readiness 90-day lab report limit are built (`APR-45`, `APR-48`) | Vishal, Alok, Backend | — (use per attribute waits for `APR-14`) |
| NEW-51 | Engine reason codes (PR #206) and `mandatory_findings[].reason_code` in the API response (PR #214) are built | Alok, Backend, Priyanka | — |
| NEW-54 | Engine attributes guarded by `MATCHING_DICTIONARY_ENABLED` (PR #212; passed through Compose defaulting to `false` in `.env.example` / `docker-compose.yml`); form, API and storage in PR #220, also switched off | Alok, Abhishek, Vishal, Priyanka | BNCS verification & activation (`APR-14`) |
| APR-14 | Attribute dictionary items | Alok, Adrika | BNCS approval |
| M8 | Opportunities API | — | Phase 2 (D-24) |

The full, current list is the Abhishek Kumar section of [ISSUES.md](../ISSUES.md).

---

## 10. Known limitations

- The assurance-level message wording is UNAPPROVED (DEP-13); the `verification` / `declaration_permitted` keys stay until dictionary v0.9.2 is approved.
- The disposition `Superseded` state from D-06 is not built.
- Only Agriculture & Food is active (CFG-04); other categories cannot be marked Ready or matched.
- `select_for_update` locking for dispositions and confirmed failures has not been exercised on PostgreSQL under real concurrency; the unique constraint and the 409 path are tested.
- A confirmed evidence failure cannot be withdrawn through the API (append-only); add the renewed document as a new evidence record.
- The requirement version history has no read endpoint.
- `ruff check` and `ruff format --check` pass across `backend/` and `e2e/` (verified after `NEW-19` cleanup).
- Not a production system: no hosted staging (D-16, APR-08), no production secrets, synthetic data only.

---

## 11. Where to start

1. Read AGENTS.md §B and §C5, then this document.
2. Run the checks in section 8 on a fresh clone.
3. Read `apps/accounts/policy.py`, `config/exceptions.py`, `apps/audit/services.py` and one complete module (for example `apps/demand/`: `services.py`, `serializers.py`, `views.py`, `test_api.py`) to see the patterns.
4. Pick up the open items in section 9 that are not blocked.
