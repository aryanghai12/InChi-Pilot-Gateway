# InChi Pilot Gateway v0.1 — Architecture and Technology Stack

| | |
|---|---|
| **Status** | **Implemented; re-verified on `main` at `b1220f8` plus PR #220, 2 Jan 2027.** Four Compose services. The stack, including the Django deviation, is approved by BNCS (D-01, recorded 30 Nov 2026; §10). §6 implements the Baseline v2.2 deterministic rules engine (D-21): rules-only, no AI influence, neutral order, semantic similarity not approved and removed (D-11, D-28). Contract `0.8.0`, rules `v2.2-rules-r8` (PRs #206, #210, #212). Agriculture & Food (`AGRICULTURE_FOOD`) is the only active category, with `CUMIN_SEEDS` and `BLACK_PEPPER`. Match-run storage, the run, retry and disposition APIs and the Reviewer evidence-failure action are on `main` (PRs #148, #151, #153), with their screens (PR #155). The changes BNCS approved on 30 and 31 Dec are built (§9). The dictionary attributes are built and **switched off** (APR-14). Readiness counts leave out archived suppliers and products (APR-49). The build is a partial, supervised, non-production prototype. No LLM in v0.1 (D-20, D-28). |
| **Applies to** | All code in this repository. |
| **Change rule** | Changing anything in §1 (adding a language, framework, database, service or hosted dependency) needs a new entry in §9, reviewed by the affected owners and Ajendra and recorded by Aryan. Routine libraries inside an owner's area follow the dependency rule in AGENTS.md §B. |
| **Section owners** | Abhishek (backend, conventions, §5), Priyanka (§7), Vishal (database and data sections), Alok (§6). Aryan records §9 and §10. Ajendra reviews security-relevant changes. *21 Nov 2026: Aryan corrected factual state in the status line, §1, §4, §6.3 and §8 after the audit; section owners to review.* |

This document fixes **what** the team builds on, **where** each part lives, and records the architectural contracts governing implementation across all components.

**How to read decisions here.** **Selected**: chosen by the team, and still waiting for an approval named in §10. **Resolved**: a team technical decision with no further approval needed. **TBD / Open**: not decided; do not pick a value in code. **Superseded**: replaced by a later entry, kept so that existing references still resolve.

---

## 1. Stack

| Layer | Choice | Version line | Owner | Status |
|---|---|---|---|---|
| Frontend framework | **Next.js with the App Router**, React and TypeScript | Next.js: latest stable major at skeleton. React 19 (as Next.js requires). TypeScript pinned at skeleton. | Priyanka | Selected (D-01) |
| Frontend runtime | Node.js, running the Next.js server (`next start` / standalone output) | Active LTS line at skeleton, pinned in `package.json` `engines` | Priyanka | Selected (D-01) |
| Frontend libraries | TanStack Query (server state: loading, error, retry). Routing comes from the App Router. | pinned at skeleton | Priyanka | Selected |
| API types | `openapi-typescript` generates TS types from the backend schema | dev only | Priyanka | Selected |
| Backend language | Python | 3.12 | Abhishek | Selected (D-01) |
| Backend framework | Django | 5.2 LTS | Abhishek | Selected (D-01) |
| API layer | Django REST Framework, plus drf-spectacular for the OpenAPI schema | pinned at skeleton | Abhishek | Selected (D-01) |
| Auth | Django's built-in auth: session cookie, CSRF protection, PBKDF2 password hashing | (built-in) | Abhishek | Resolved (D-12) |
| Database | **PostgreSQL with the pgvector extension**, accessed through the Django ORM with psycopg 3 | PostgreSQL 17. pgvector version pinned at skeleton through the database image tag. | Vishal | Selected (D-01) |
| Schema management | **Django ORM and Django migrations are authoritative.** The pgvector extension and every vector column are created by Django migrations, using the `pgvector` Python package's Django integration. No hand-written schema outside migrations. | (built-in) | Vishal | Selected (D-01) |
| Matching engine | **Two-component architecture:** Django matching integration layer (`backend/apps/matching/`) coordinating data collection and persistence, communicating with the FastAPI AI Matching Engine (`backend/ai_matching/`) for input validation, preprocessing, the Baseline v2.2 deterministic rules (§9.2 mandatory rules, §9.3 results, preferences as Met X of Y), neutral ordering and deterministic explanations. No embeddings, weights, scores or AI influence. A technical failure fails the run with an error reference and no results (D-26). | — | Alok | Implemented as a separate service (TD-11); re-based on v2.2 in PR #116 (8 Dec 2026). BNCS directions of 11 and 14 Dec applied (PRs #130, #140). Attributes only from the BNCS-approved dictionary (D-29, conditionally approved 31 Dec 2026, not active). |
| Semantic embeddings | **Not approved** (BNCS, 8 Dec 2026; D-28). The module, its requirements file and all related settings are removed (NEW-29 closed). No embedding model is selected (D-11 closed). | — | Alok | **Closed — not approved** |
| LLM | **None in v0.1 (D-20; APR-09, approved 23 Dec 2026).** An LLM is not a prerequisite for the MVP. No LLM SDK, configuration or prompt is added to the codebase. The only proposed AI experiment is draft Mandarin translation (D-28), not scheduled. | — | — | **None** |
| Backend tests | pytest + pytest-django | — | code owners; Harish | Selected |
| Frontend tests | Vitest + React Testing Library | — | Priyanka; Harish | Selected |
| End-to-end tests | Playwright (TypeScript) | — | Harish | Selected |
| Lint and format | Python: Ruff (lint, format, and `S` security rules). TS: ESLint with the Next.js config, Prettier and `tsc`. | — | owners | Selected |
| Security checks | `pip-audit`, `npm audit`, gitleaks, `manage.py check --deploy` (Dependabot removed 23 Nov 2026, TD-12) | — | Ajendra | Selected |
| Packaging | pip with pinned `requirements*.txt`; npm with `package-lock.json` | — | owners | Selected |
| Local environment | Docker Compose: `db` (`pgvector/pgvector:0.8.6-pg17-bookworm`), `matching` (FastAPI under uvicorn), `backend` (Django under gunicorn) and `frontend` (Next.js standalone server) | Compose v2 | Abhishek, Vishal (db), Alok (matching), Priyanka (frontend service) | Implemented |
| CI | GitHub Actions | — | Harish (tests), Ajendra (security) | Selected |
| Tracking | GitHub Issues and Projects in this repository | — | Aryan | Resolved (D-18) |

**Runtime requirements.** To run the full stack you need:

- Docker with Compose v2. For native development, also Python 3.12 and the pinned Node.js LTS.
- The images install **no PyTorch and no model**. The rules engine needs none.
- No GPU is required or assumed.

**Version rule.** "Pinned at skeleton" means:

- When the owner creates the skeleton, they choose the latest stable release that fits the version lines above.
- They pin exact versions in `requirements*.txt`, `package-lock.json` and the database image tag.
- They record those versions in the skeleton PR.

After that, versions change only through an owner PR that runs the full CI (Dependabot removed, TD-12). Major-version upgrades need a §9 entry.

**Explicitly not used in v0.1:**

- Spring Boot or a JVM.
- External hosted AI or embedding APIs (matching executes locally; there are no embeddings).
- Any vector database other than pgvector inside PostgreSQL.
- An external AI, embedding or LLM API. Pilot data never leaves the environment.
- An LLM of any kind (D-20).
- Next.js as a second backend. That rules out Route Handlers, Server Actions and middleware holding business logic, authorisation or secrets (§7).
- Redis, message queues or Celery; Elasticsearch; Kubernetes; cloud-managed services.
- A UI component framework, a global state library or a form library.
- GPU-specific dependencies.

A proposal to add any of these needs a §9 entry.

---

## 2. Why this stack

The build manual (§7) recommends a baseline of Next.js, Spring Boot, PostgreSQL, a separate Python/FastAPI matching service, and pgvector "where approved". The team kept the parts that fit an eight-week internal pilot and removed the parts that add integration risk without user value. §10 lists every difference and the approval each one needs.

| Decision | Reason |
|---|---|
| **Next.js App Router + React + TypeScript** | Follows the manual's frontend baseline, and the App Router is the current Next.js routing model. The cost is a Node.js server at runtime. The team limits that cost with one rule: **Next.js renders and proxies, Django decides.** All business logic, validation and authorisation live in Django (§7). |
| **One backend in Python (Django), not Spring Boot plus FastAPI** | Matching must be Python because of the embedding ecosystem. Putting the application backend in Python too gives one backend language, one dependency tool, one test runner, one backend deployable and one set of backend security checks. |
| **Django rather than FastAPI** | Django ships the parts this pilot most needs to get right, already reviewed and secure by default: users, password hashing, sessions, CSRF, ORM, migrations, transactions and an admin. Auth is where the pilot can least afford mistakes. |
| **DRF** | Mature serializers (validation with field-specific errors), permission classes (deny-by-default plus object checks), pagination, and OpenAPI generation through drf-spectacular. |
| **Two-component matching architecture (Django layer + FastAPI AI engine)** | Aligns with the Build Manual §7 baseline recommendation ("Python and FastAPI for the isolated matching service"). Keeps a clean boundary between Django business orchestration and rule evaluation. The FastAPI engine (`backend/ai_matching/`) handles validation, the deterministic rules, neutral ordering and explanations, while Django (`backend/apps/matching/`) retains business data authority, persistence, and workflow integration. The engine runs as a separate Compose service (TD-11). |
| **PostgreSQL 17 + pgvector, managed by Django migrations** | Keeps vectors in the same transactional database as the records they describe, inside the existing backup and access controls. The pgvector extension and vector columns are created by Django migrations, so the ORM stays the single authority for schema. Cosine distance is computed in SQL. At pilot volume (≥30 products, at most hundreds), an exact scan is enough and no approximate index is needed. |
| **No embeddings** | BNCS did not approve semantic similarity (8 Dec 2026, D-28), so the earlier `sentence-transformers` choice is withdrawn and the module is removed (NEW-29). |
| **No LLM in the MVP** | The MVP needs deterministic, explainable output. Explanations are templates built from criterion results. Any LLM use is a later decision (D-20) with security, data-handling and BNCS review. |
| **Single browser origin through Next.js rewrites** | The browser talks only to the Next.js server. Next.js forwards `/api/`, the admin path and Django's static prefix to Django. Session cookies and CSRF work without CORS or tokens. No JWTs exist to leak, and none are stored in the browser (TD-09). |
| **Docker Compose for the reference environment** | `docker compose up` gives every member and BNCS the same demo environment (M11-AC3). Developers may run Python and Node natively against the Compose database. |

---

## 3. System shape

```
Browser
   │  one origin (http://localhost:3000 locally; HTTPS in any hosted staging)
   ▼
Next.js server (App Router)  ── renders pages; holds no secrets and no business logic
   │  rewrites: /api/v1/...      → Django
   │            <ADMIN_URL_PATH> → Django admin
   │            Django static    → Django (admin assets only)
   ▼
Django + DRF (gunicorn)
   ├─ accounts      users, roles, login/logout, session, policy.py
   ├─ registry      suppliers, products, evidence metadata
   ├─ readiness     question sets, assessments, reviews
   ├─ demand        buyer requirements, criteria, Ready gate
   ├─ apps/matching (Django layer: selectors, services, persistence) ── HTTP / API ──► ai_matching (FastAPI engine: v2.2 rules, preferences, neutral order, explanations)
   ├─ opportunities empty shell (M8: Phase 2, D-24)
   ├─ audit         append-only audit events
   └─ dashboard     read-only aggregate queries
   ▼
PostgreSQL 17 + pgvector   (schema owned by Django migrations)
```

---

## 4. Repository layout and ownership

This section is the **single source of truth** for where code and documents live and who owns them. AGENTS.md (role definitions) and README.md (overview) link here and do not repeat it.

Create a directory when your work starts. Do not create empty placeholder folders. The tree below shows the layout **as built on 23 Dec 2026**. Items marked *(planned)* are agreed but do not exist yet.

### 4.1 Layout

```
.
├── README.md, AGENTS.md, CLAUDE.md     project overview; team and AI-agent instructions
├── .env.example                        every environment variable, placeholder values only
├── .gitignore                          .env, .env.*, !.env.example, venvs, node_modules, .next, caches
├── docker-compose.yml                  db (PostgreSQL 17 + pgvector), matching, backend, frontend
├── .github/
│   ├── workflows/ci.yml                test jobs (Harish)
│   ├── workflows/security.yml          gitleaks, npm audit, pip-audit, bandit (Ajendra)
│
├── backend/                            Django project + FastAPI engine: the only API and the only authority
│   ├── manage.py, Dockerfile           Dockerfile targets: `django` (gunicorn) and `matching` (uvicorn)
│   ├── docker-entrypoint.sh            wait for DB, migrate, createcachetable, collectstatic, optional admin bootstrap
│   ├── requirements.txt                runtime dependencies (Django, DRF, drf-spectacular, psycopg, gunicorn, whitenoise)
│   ├── requirements-dev.txt            pytest, pytest-django, ruff
│   ├── .env.example                    native-run variables (unprefixed names read by config/settings.py)
│   ├── config/                         settings (from env vars), urls, exception handler, middleware
│   ├── apps/
│   │   ├── accounts/                   custom User + role, auth endpoints, policy.py, permissions.py, create_platform_admin (M1)
│   │   ├── registry/                   suppliers, products, evidence metadata               (M2, M3)
│   │   ├── readiness/                  assessments, criteria, evidence conditions, review   (M4)
│   │   ├── demand/                     buyer requirements, mark-ready gate                  (M5)
│   │   ├── audit/                      AuditEvent model, record_event(), immutability trigger (M10)
│   │   ├── matching/                   Django matching integration layer                    (M6, M7)
│   │   │   ├── services/               matching_service.py, request_builder.py, supplier_selector.py,
│   │   │   │                           result_handler.py, persister.py, weekly_summary.py (Alok; queries designed with Vishal)
│   │   │   ├── integrations/           ai_engine_client.py: HTTP client for the engine (Alok)
│   │   │   ├── schemas/, exceptions/   request/response dataclasses and errors (Alok)
│   │   │   ├── tests/                  integration and workflow tests (Alok)
│   │   │   ├── management/commands/    seed_demo.py: synthetic demo dataset (Vishal)
│   │   │   └── models.py, migrations/ (Vishal); views.py, serializers.py, urls.py (Abhishek)
│   │   ├── dashboard/                  SCR-01 summary API: views.py, serializers.py (M9)
│   │   └── opportunities/              empty app shell (M8: Phase 2, D-24)
│   │   (each app grows: models.py, migrations/, serializers.py, views.py, urls.py, tests/)
│   └── ai_matching/                    FastAPI AI matching engine (separate Compose service, TD-11; Alok)
│       ├── main.py                     app, middleware, error handlers
│       ├── api/                        dependencies.py, routes/health.py (GET /health), routes/matching.py (POST /match)
│       ├── core/                       config.py, constants.py (contract and rules versions), exceptions.py, logging.py
│       ├── schemas/                    buyer.py, supplier.py, matching.py, result.py, common.py
│       ├── services/                   preprocessing, eligibility (v2.2 §9.2 rules 2–9), preferences (rule 10, Met X of Y),
│       │                               explainability (§9.4), matching_pipeline (§9.3, neutral order, D-26)
│       ├── requirements.txt, requirements-dev.txt
│       └── tests/                      eligibility, preprocessing, pipeline (worked examples A–C), API, evaluation pack
│
├── database/                           early data prototype, kept as a project record (Vishal, TD-14): demand models,
│                                       buyer-requirement seed_demo, docs/. Not part of the running stack.
├── frontend/                           Next.js App Router app (React + TypeScript)
│   ├── package.json, package-lock.json
│   ├── next.config.ts                  rewrites to Django, security headers, standalone output
│   ├── tsconfig.json, eslint.config.mjs, vitest.config.ts
│   ├── Dockerfile                      frontend image (Next.js standalone server)
│   └── src/
│       ├── app/                        routes: layout.tsx, not-found.tsx, login/, and an authenticated
│       │                               (workspace)/ group with dashboard/, suppliers/, readiness/,
│       │                               requirements/, matching/, opportunities/, audit/
│       ├── components/                 shared form, table, status and empty-state components
│       └── lib/api/                    apiFetch(), generated OpenAPI types, TanStack Query hooks
│       (unit tests sit beside the code as *.test.ts(x))
│
├── e2e/                                Playwright end-to-end and regression suite
│
└── docs/
    ├── IMPLEMENTATION.md               setup and implementation guide (Aryan)
    ├── MVP_FEATURES.md                 what to build: modules, acceptance criteria, business decisions
    ├── ARCHITECTURE.md                 how to build it: this file
    ├── source-documents/               original program and specification PDFs (read-only reference)
    ├── daily-reports/                  weekly progress log: process README + one file per member (legacy path retained)
    ├── governance/                     registers, integration plan, audit reports, gate records
    ├── product/                        user guide, workflow states, field dictionary (drafts, for Adrika to confirm)
    ├── security/                       threat model, data classification, access matrix, remediation register
    ├── api/openapi.yaml                generated by drf-spectacular; CI checks drift
    ├── data/                           data dictionary, migration notes, backup and restore guide with evidence
    ├── ai/                             engine interface, criteria notes, model decision, evaluation pack, limitations
    └── qa/                             test strategy, traceability, defect process, QA and UAT reports, demo script
```

**Where tests go.**

| Test type | Location | Owner |
|---|---|---|
| Backend unit and API tests | `backend/apps/<app>/tests/` | Owner of the code under test |
| Django matching integration and workflow tests | `backend/apps/matching/tests/` | Alok |
| AI matching algorithm and engine unit tests | `backend/ai_matching/tests/` | Alok |
| Frontend component and hook tests | beside the code in `frontend/src/` | Priyanka |
| Cross-stack end-to-end and regression | `e2e/` | Harish |
| Test strategy, traceability and results | `docs/qa/` | Harish |

**How the parts fit together.**

- **Frontend.** The Next.js app only calls `/api/v1/`, through `apiFetch()`.
- **Backend.** Django is the only component that reads or writes the database. It is also the only place where permission and workflow decisions are made.
- **Matching.** Django's `matching/services.py` calls the engine with plain data, and the engine never touches the database.
- **Database.** Its shape is defined only by Django migrations.
- **Documentation.** The docs record the contracts between these parts:
  - the OpenAPI file (frontend ↔ backend);
  - the data dictionary (API layer ↔ models);
  - the engine interface in `docs/ai/` (orchestration ↔ engine);
  - the field dictionary (product intent ↔ everything).

### 4.2 Ownership

The **owner** does the work and keeps the area consistent. **Reviewers** must review changes that touch the area.

| Path | Owner | Reviewers |
|---|---|---|
| `README.md`, `AGENTS.md`, `CLAUDE.md` | Aryan (maintainer) | A role section's member reviews changes to it; the team reviews changes to shared rules |
| `docs/MVP_FEATURES.md` | Adrika (requirement content), Aryan (change record) | BNCS approves material changes |
| `docs/ARCHITECTURE.md` | Abhishek (backend and conventions); Priyanka, Vishal and Alok for their sections; Aryan records §9 and §10 | Ajendra for security-relevant changes |
| `docs/IMPLEMENTATION.md` | Aryan (integration and setup guide) | Abhishek, Priyanka, Alok, Harish |
| `docs/source-documents/` | Original source and specification PDFs (read-only reference). Do not edit, move or delete them. | — |
| `docs/daily-reports/README.md` (weekly-report process) | Aryan | Team |
| `docs/daily-reports/<member>.md` (weekly report) | **That member only** | Any other member (format check only) |
| `docs/governance/` | Aryan | — |
| `docs/product/` | Adrika | Aryan, affected engineers |
| `docs/security/` | Ajendra | Abhishek, Vishal, Aryan |
| `docs/api/openapi.yaml` (generated) | Abhishek | Priyanka, Alok, Harish |
| `docs/data/` | Vishal | Abhishek, Alok |
| `docs/ai/` | Alok | Adrika, Harish, Ajendra |
| `docs/qa/` | Harish | Aryan, Adrika |
| `frontend/` (including `next.config.ts` and `frontend/Dockerfile`) | Priyanka | Abhishek for API usage; Ajendra for rewrites, headers and anything touching cookies or CSRF |
| `backend/config/`; in every app `serializers.py`, `views.py`, `permissions.py`, `services.py`, `urls.py`; `accounts/policy.py`; `audit/services.py`; `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `backend/Dockerfile` | Abhishek | Ajendra for auth, settings and security-sensitive code |
| `backend/apps/<app>/models.py`, `migrations/` (including the pgvector extension migration), `dashboard/queries.py`, candidate queries, `backend/seed/` | Vishal | Abhishek, Alok, Harish, Ajendra |
| `backend/apps/matching/services/`, `selectors/`, `backend/apps/matching/tests/` (matching integration), `backend/ai_matching/` (FastAPI AI engine), `docs/ai/` | Alok | Abhishek (matching API/integration contract), Vishal (database models & vector storage), Ajendra |
| `backend/apps/<app>/tests/` | Owner of the code under test | Harish |
| `e2e/` | Harish | Priyanka |
| `docker-compose.yml` | Abhishek; Vishal for the `db` service; Priyanka for the `frontend` service | Ajendra |
| `.env.example` | Abhishek (Vishal, Alok and Priyanka add their variables) | Ajendra |
| `.github/workflows/` | Harish (test jobs), Ajendra (security and dependency jobs) | Aryan |
| `.gitignore` (secrets baseline) | Ajendra | — |

**Ownership seams inside the backend.** In each Django app, Vishal owns all models, migrations, database schemas, PostgreSQL tables, pgvector extensions/vector columns, and database-level candidate queries and query optimization, while Abhishek owns the API layer. Alok owns the matching workflow services (`matching_client.py`, `request_builder.py`, `result_handler.py`), selector workflow and integration (`supplier_selector.py`), and integration tests in `backend/apps/matching/`, as well as the entire `backend/ai_matching/` engine. Database query design, optimization, and schema implementation remain Vishal's responsibility, coordinated with Vishal. Alok's `result_handler.py` handles FastAPI response processing and persistence coordination; it does not independently own or modify database models, migrations, or schema. A change that crosses a seam, for example a model change plus a serializer change, is reviewed by both owners.

### 4.3 When to coordinate

| If your change… | Coordinate with | Notes |
|---|---|---|
| adds or changes an API endpoint, field or error code | Abhishek + Priyanka; Vishal or Alok if data or matching is affected; Harish for tests | Regenerate `docs/api/openapi.yaml` in the same PR |
| changes a model, migration, constraint or vector column | Vishal prepares the migration-impact note; Abhishek, Alok, Harish and Ajendra review | Never edit an applied migration |
| changes the Django-to-FastAPI matching schema contract, provider interface, or candidate query | Alok + Abhishek (+ Vishal for the query) | Versioned or backward-compatible; recorded in `docs/ai/` |
| changes criteria, weights, the semantic weight, readiness rules, labels or stages | Adrika drafts → Aryan → BNCS approves | Until approved: `UNAPPROVED` placeholder config only |
| touches auth, sessions, CSRF, cookies, `next.config.ts` rewrites or headers, settings or secrets | Abhishek or Priyanka + **Ajendra** | Security review is required |
| chooses or changes the embedding model (D-11) or proposes any LLM (D-20) | Alok + Ajendra; Aryan records in §9; BNCS for D-20 | See §6 and §9 |
| changes CI jobs | Harish or Ajendra; Aryan reviews | — |
| adds a language, framework, service, database or hosted dependency | Affected owners + Ajendra; Aryan records a §9 entry | Approval as in §10 if it deviates from the build manual |

---

## 5. Backend conventions

These are binding. Owners may refine them by updating this section in a PR.

| Topic | Convention |
|---|---|
| API base | `/api/v1/`. Plural resource nouns, e.g. `/api/v1/suppliers/{id}/`. Workflow actions as POST sub-resources, e.g. `/api/v1/assessments/{id}/submit/`. |
| Auth | DRF `SessionAuthentication` only. Endpoints: `GET /api/v1/auth/csrf/`, `POST /api/v1/auth/login/`, `POST /api/v1/auth/logout/`, and `GET /api/v1/auth/me/` (returns the role, used by the UI for navigation). Login calls Django's `login()`, which rotates the session key and the CSRF token. |
| CSRF on login | DRF does **not** CSRF-check anonymous requests, so the login view needs explicit protection. Decorate it with `@method_decorator(csrf_protect)` and use `authentication_classes = []` so DRF does not exempt it. **Bootstrap:** the frontend calls `GET /api/v1/auth/csrf/` (decorated with `ensure_csrf_cookie`) before showing the login form, then sends the `csrftoken` cookie value as `X-CSRFToken`. After login and logout the frontend re-reads the rotated cookie. Logout is a POST with CSRF. |
| Requests through the Next.js proxy | Requests reach Django through the Next.js rewrites (TD-09). Configure these settings from environment variables, and have Ajendra review them: (1) `CSRF_TRUSTED_ORIGINS` lists the public browser origin; (2) `ALLOWED_HOSTS` includes the host Django is reached on; (3) `SECURE_PROXY_SSL_HEADER` is set only where a trusted HTTPS proxy sets `X-Forwarded-Proto`. Never disable CSRF to make the proxy work. |
| 401 vs 403 | DRF returns `NotAuthenticated` as 403 under session auth. The custom exception handler converts `NotAuthenticated` (and expired sessions) to **401** with `code: "not_authenticated"`. Every real permission denial stays **403** with `code: "permission_denied"`. A CSRF failure returns **403** with `code: "csrf_failed"`. The frontend acts on these codes (§7). |
| Cookies | Session cookie `HttpOnly`, `SameSite=Lax`, `Secure` whenever served over HTTPS. CSRF token sent in the `X-CSRFToken` header. Session timeout set by environment variable (default 8 hours). |
| Users and roles | A custom `User` model (created in the first migration) with a single `role` field: `platform_admin`, `commercial_analyst` or `reviewer`. No self-registration. |
| User management | The Django admin, mounted at a path set by `ADMIN_URL_PATH`. Only the `User` model is registered, through a custom `UserAdmin` whose `has_module_permission`, `has_view_permission`, `has_add_permission` and `has_change_permission` return true only for `role == platform_admin`. `has_delete_permission` is always false; deactivate users instead. `is_staff` is derived from the role when the user is saved, and `is_superuser` is never set outside local development. A user cannot deactivate themselves or change their own role. Admin changes write audit events. This replaces a custom admin screen in the frontend. |
| First administrator | The `manage.py create_platform_admin --email <email>` command (Abhishek): (1) creates a `platform_admin` user with `is_superuser=False`; (2) reads the password interactively with `getpass`, or from the `INITIAL_ADMIN_PASSWORD` environment variable when run non-interactively, for example in Compose; (3) runs Django's password validators; (4) refuses if any `platform_admin` already exists, unless `--allow-additional` is passed; (5) writes an audit event with actor `system`. `createsuperuser` and direct database edits are not used for pilot accounts. `seed_demo` creates one synthetic user per role, with passwords taken from `DEMO_USER_PASSWORD`. No password is ever committed. |
| Authorisation | `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]`, plus one explicit role-permission class per view. **Deny-by-default.** Object-level access is enforced in `get_queryset()` and in `has_object_permission()`. The **whole** role-permission matrix lives in one module, `accounts/policy.py`, approved by BNCS on 23 Dec 2026 (D-09, APR-02); its `UNAPPROVED` marker is to be removed (NEW-05). Views reference the policy and never hard-code role checks. See MVP_FEATURES §5. |
| Validation | DRF serializers, using the field dictionary. Model constraints back up serializer checks. |
| Errors | A custom DRF exception handler. Every error is `{"code", "message", "field_errors": {field: [msg]}, "correlation_id"}`. No stack traces. `DEBUG=False` outside local dev. |
| Correlation ID | Middleware reads or generates `X-Correlation-ID`, returns it, and includes it in logs and audit events. |
| Concurrency | Editable records have an integer `version`. PATCH and PUT must send it. A mismatch returns `409 conflict`. |
| Pagination | `PageNumberPagination`, default page size 25. |
| Workflow | State transitions only happen through service functions in `services.py` that check the allowed-transition table. Never set a state by writing a field directly. |
| Audit | `audit.services.record_event(actor, action, obj, outcome, reason=None, changes=None)` is called inside the same `transaction.atomic()` as the change. The `AuditEvent` table has no update or delete path in the app, and a migration adds a PostgreSQL trigger that rejects `UPDATE` and `DELETE`. |
| Search | ORM `icontains` (ILIKE) on indexed columns. Full-text search only if seed-volume tests show a need. |
| Vectors | The `pgvector` Python package provides the Django field, the `VectorExtension` migration operation and the distance functions (Vishal). The extension is enabled by a Django migration. If the database role cannot create extensions, for example in a hosted database, an administrator creates it once before `migrate`. |
| URL routing | Django serves only: (1) `/api/v1/...`, where unmatched `/api/` paths return the JSON error shape with 404; (2) the admin path; (3) Django's own static files for the admin, served by WhiteNoise under a prefix that Next.js forwards; (4) a health endpoint. Django does **not** serve the frontend, so there is no catch-all (TD-07 is superseded by TD-09). |
| OpenAPI | Generated by drf-spectacular. CI runs `manage.py spectacular --file docs/api/openapi.yaml` and fails if the committed file is out of date. The frontend generates types from that file. |
| Configuration | All settings come from environment variables (`os.environ`). `.env.example` lists every variable. There is no settings file holding secrets. |
| Logging | Standard `logging` writing JSON-ish lines to stdout. Never log passwords, session IDs, CSRF tokens or full request bodies. |

---

## 6. Matching implementation

This implements module M6 to **Baseline v2.2 §9** (D-21, 30 Nov 2026). The matching engine **is the v2.2 deterministic rules engine**: mandatory rules, the §9.3 result logic, preferences as "Met X of Y", and deterministic explanations. It uses no embeddings, weights, scores or ranks. **D-26:** if rule evaluation can't be completed, the run fails with an error reference and no results. No alternative or fallback engine exists.

> [!IMPORTANT]
> **Decided by BNCS: D-21 and D-26 (recorded 30 Nov 2026).** The MVP matching engine is the Baseline v2.2 deterministic rules engine (§9.2 sequence, §9.3 result logic), with preferences shown as "Met X of Y", no hidden weights, no confidence percentage, and a journey that works with AI disabled. The requirement "semantic matching is mandatory" is **withdrawn**. Semantic similarity is only an optional v2.2 §3 *Could* that needs explicit human confirmation, and it is never a gate or a substitute engine. If the engine cannot complete deterministic rule evaluation, the run is `Failed`, input and rules versions are preserved, an audit event with an error reference is written, a safe message is shown and an authorised retry is allowed; no eligibility result, rule bypass, alternative engine or disposition (D-26, M6-AC5). §6.1–§6.3 were re-based on v2.2 by Alok in PR #116 (merged 8 Dec 2026; NEW-01 and NEW-21 closed). **BNCS, 8 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)):** rules-only with no AI influence and no simplified-rules fallback; neutral deterministic ordering of eligible results; **semantic similarity is not approved** (the v2.2 §3 *Could* above no longer applies; NEW-29). **BNCS, 11 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)):** the engine may return Fail for structured, comparable contradictions; missing, expired or discrepant mandatory evidence stays Unknown unless an authorised Reviewer confirms a failure (NEW-28); Django sends only Active suppliers, non-archived products and suppliers whose latest Review Complete assessment is `READY_FOR_MATCHING`, and reports the rest as not included (NEW-31). §6.1–§6.3 describe `v2.2-rules-r3`: the CFG-01, 03, 07, 08, 09 and 12 changes (NEW-30), the 14 Dec v1.3 conditions and the product-type gate (APR-42, PR #165). Under v2.2, results are `ELIGIBLE` / `INFORMATION_REQUIRED` / `NOT_ELIGIBLE` with per-criterion Pass / Unknown / Fail, and dispositions are `ACCEPT_FOR_FOLLOW_UP` / `HOLD_FOR_INFORMATION` / `REJECT` (D-06). Section owner: Alok.

### 6.1 Two-component architecture

The matching system has two components in `backend/`, both owned by Alok (C7). DRF endpoints and permissions are Abhishek's; models and migrations are Vishal's.

1. **Component A: Django integration layer (`backend/apps/matching/`)**
   - **`services/matching_service.py`:** `run_matching()`.
     - Applies the requirement gate. A requirement that isn't Ready for Matching, or that has blockers, creates no run (v2.2 AC-12): a blocked precondition, never a failed eligibility result.
     - Blocks a requirement in a Phase 2 category before any run (Configuration v1.3: only Agriculture & Food, `AGRICULTURE_FOOD`, is active).
     - Applies the CFG-05 prefilter: only an Active supplier (Complete counts as Active for the MVP through a versioned mapping), a non-archived product, and a product whose own latest Review Complete assessment is `READY_FOR_MATCHING` enter the run. The others, and candidates the engine reports in a Phase 2 category, are recorded as not included on the run and in its audit event, and get no eligibility result.
     - Builds the request, calls the engine, checks the response answers the request it sent, and returns a completed or failed outcome.
     - Every engine-side failure becomes a failed outcome (D-26): no results, input and rules versions preserved, an error reference, and a safe failure message.
   - **`services/request_builder.py`:** maps `BuyerRequirement` read-only to the contract. Free-text criteria become `manual_review`, which is always Unknown.
   - **`services/supplier_selector.py`:** maps registry products and suppliers to candidates, with their input versions and v2.2 §7 evidence conditions. It defines no query; candidate queries are Vishal's.
   - **`services/result_handler.py`:** builds the run and result records and stores the run and its audit event in **one transaction** (`raise_on_error=True`), through Vishal's `MatchRunPersister`.
   - **`integrations/ai_engine_client.py`:** HTTP client to `http://matching:8001`, with typed errors.
   - **`schemas/`:** the request and response contract. The response parser re-checks v2.2 §9.3 and rejects any other engine or rules version.

2. **Component B: FastAPI matching engine (`backend/ai_matching/`, `matching` Compose service, TD-11)**
   - **`services/matching_pipeline.py`:** rule 1 gate, preparation, requirement validation (§9.1), rules 2–9, the §9.3 result, rule 10 preferences (ELIGIBLE only), and the §9.4 explanation. It returns results for all candidates or for none.
   - **`services/eligibility.py`:** the v2.2 §9.2 rules, the configured-criterion vocabulary, and evidence conditions with expiry dates.
   - **`services/preferences.py`, `services/explainability.py`, `services/preprocessing.py`:** preferences, explanations, and normalisation without conversion.
   - **`schemas/`:** the Pydantic contract. `CandidateResult` enforces §9.3 and rule 10.
   - **`api/`, `main.py`:** `POST /match` and `GET /health`. Every error envelope carries an `error_reference`.
   - **No semantic module.** Semantic similarity is not approved (D-28), so the similarity, provider and embedding code was removed (NEW-29: 16 Dec 2026, and the last `providers/` package on 22 Dec 2026).

---

### 6.2 Matching sequence (Baseline v2.2 §9.2–§9.4 with the BNCS CFG directions and the product type gate, rules `v2.2-rules-r8`)

```mermaid
flowchart TD
    A["Django: requirement Ready for Matching, no blockers?"] -->|No| X["No match run is created (AC-12)"]
    A -->|Yes| Q["Category active (v1.3)? then CFG-05 prefilter: Active supplier, product not archived, product's latest Review Complete READY_FOR_MATCHING"]
    Q -->|"Not admitted"| N["Reported as not included; no eligibility result"]
    Q --> B["POST /match with requirement version, admitted candidates + input versions, rules version, evaluation date"]
    B --> C["Rule 1 gate + requirement validation (§9.1)"]
    C -->|"Not ready / incomplete / invalid"| F["Error envelope + error_reference; no results"]
    C --> D["Rules 2–9 per candidate → PASS / UNKNOWN / FAIL"]
    D --> E["§9.3 result: any FAIL → NOT_ELIGIBLE; else any UNKNOWN → INFORMATION_REQUIRED; else ELIGIBLE"]
    E -->|"ELIGIBLE only"| P["Rule 10 preferences: Met / Not Met / Unknown (Met X of Y)"]
    E --> G["§9.4 deterministic explanation (no score, rank or percentage)"]
    P --> G
    D -->|"Evaluation cannot complete"| F
    G --> H["Django: run + results + audit event in one transaction"]
    F --> I["Django: Failed run, versions preserved, audit event with error reference, safe message, authorised retry"]
    H --> R["Reviewer records disposition (M7): Accept for Follow-up / Hold for Information / Reject"]
```

| # | Rule | Applied | Outcome |
|---|---|---|---|
| 1 | Requirement gate | Always | Not Ready for Matching: no run (AC-12) |
| 2 | Category fit | **Always** | Same code: Pass. Different code: Fail. Unknown, or a code from another reference list: Unknown (no mapping, D-23). |
| 2a | Product type (BNCS Q5) | **Always**, for a category with approved product types (`AGRICULTURE_FOOD`: `CUMIN_SEEDS`, `BLACK_PEPPER`) | Same `product_type_code`: Pass. Missing, unrecognised or different: **Fail** (`NOT_ELIGIBLE`; BNCS's exception to "missing = Unknown"). Never a criterion or preference. A requirement without a valid product type is refused. |
| 3 | Technical specification | Configured `spec.*` attributes | Compared with declared attributes. Free text only: Unknown. |
| 4 | Quantity and capacity | Always | **Monthly** capacity ≥ the one-month quantity in the same unit (CFG-08). A different unit, a period other than `MONTH`, or a delivery window shorter than a month is Unknown (AC-16). |
| 5 | MOQ | Always | Requested quantity ≥ MOQ in the same unit (CFG-03 canonical units) |
| 6 | Lead time and delivery | When a maximum lead time is set | Declared ≤ maximum, both in whole calendar days (CFG-09); weeks or months are Unknown, never converted |
| 7 | Required evidence | Each mandatory evidence type | CFG-01: a source-checked item, an unverified document for a presence-only criterion, or a permitted self-declaration (not past expiry): Pass. Otherwise Unknown. Fail only from a Reviewer-confirmed failure with a reason and audit event. |
| 8 | Commercial fit | When a maximum target price is set | CFG-07: supplier minimum above the maximum: Fail; supplier maximum within it: Pass; overlap: Unknown. Currency, price unit **and** basis must be identical (AC-17). |
| 9 | Export and language | **Never mandatory in the MVP (CFG-10)** | A mandatory export or language criterion is refused; they may be preferences |
| 10 | Preferences | ELIGIBLE results only | Met / Not Met / Unknown. They never change the result (AC-13, AC-15). |

**Safeguards:**
- No preference can override a mandatory failure.
- Unknown is never a pass. Only a structured, comparable contradiction gives Fail (CFG-02).
- Nothing is converted: units, currencies, price bases, capacity periods, lead-time units, country names and category lists stay as they are.
- There are no hidden weights, scores, ranks or confidence percentages (§9.4).
- Results are listed by result group, then by supplier and product ID. The order has no ranking meaning.
- No LLM is used (D-20).
- Humans make every disposition.

The full contract and rule table are in [`docs/ai/MATCHING_CONTRACT.md`](ai/MATCHING_CONTRACT.md). The BNCS configuration directions, verbatim, with their implementation status, are in [`docs/ai/BNCS_CFG_DIRECTIONS.md`](ai/BNCS_CFG_DIRECTIONS.md). Failure behaviour and evaluation are in [`docs/ai/EVALUATION_AND_FALLBACK_DESIGN.md`](ai/EVALUATION_AND_FALLBACK_DESIGN.md).

---

### 6.3 Technical decisions and open items

- **Matching approach (D-21) and failure behaviour (D-26):** decided 30 Nov 2026. The MVP engine is the v2.2 rules engine. On failure the run fails with an error reference and no results. There is no fallback or alternative engine.
- **Weights and criteria (D-04, D-05, D-06):** decided by Baseline v2.2: a fixed mandatory rule sequence, no weights, and the v2.2 disposition codes. The engine's `v0-UNAPPROVED.json` weights, hybrid scorer and ranking have been removed in the re-base (NEW-01).
- **Semantic similarity:** not approved (BNCS, 8 Dec 2026, D-28). Removed from the engine (NEW-29, closed 22 Dec 2026): no similarity or provider code, no `EMBEDDING_*` settings, no embedding-ready text, and `GET /health` reports only status, versions and the engine mode. `.env.example` and `docker-compose.yml` no longer carry `EMBEDDING_*` settings.
- **Embedding model (D-11) and vector storage (TD-01):** D-11 closed as not approved; vector storage not needed. Committed defaults no longer name a model (AUD-07, ISSUE-048). Pilot data never leaves the environment. Any future vector column would be Vishal's (models and migrations).
- **Runtime (TD-11):** a separate `matching` Compose service on the internal network (`http://matching:8001`, `expose` only). Approved with the stack (D-01, BNCS, 30 Nov 2026). Contracts are in `docs/ai/`.
- **Service authentication (ISSUE-048):** decided by Ajendra and Abhishek on 21 Dec 2026 (TD-13, §9) and built in PRs #180 and #181 (merged 25 Dec 2026). Django sends the shared secret in the `X-Engine-Token` header, and `POST /match` answers 401 without it. Ajendra reviewed it on 25 Dec 2026: it meets every TD-13 condition.
- **BNCS configuration directions:** CFG-01 to CFG-12 confirmed with comments in Configuration Request v1.3 on 14 Dec 2026 (approver of record Mohan Das, D-25; [record](governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)). They are implemented with the v1.3 conditions:
  - Agriculture & Food (`AGRICULTURE_FOOD`) is the only active category. Phase 2 requirements are blocked; Phase 2 candidates are "not included" (C4).
  - Readiness comes from the assessment linked to the exact product (C1).
  - An evidence criterion without an accepted assurance level gives Unknown (C3).
  - Complete = Active through a versioned mapping cited in each run record (C5).

  The CFG-06/CFG-11 dictionary for cumin seeds and black pepper is a proposal, submitted separately (C6). See [`docs/ai/BNCS_CFG_DIRECTIONS.md`](ai/BNCS_CFG_DIRECTIONS.md).
- **Contract:** `0.8.0`, rules `v2.2-rules-r8`. Contract 0.8.0 and rules r8 (PR #212, NEW-54) add the four non-grade dictionary attributes, switched off by `MATCHING_DICTIONARY_ENABLED`, and `dictionary_version`. Contract 0.7.0 and rules r7 (PR #210, NEW-40) add the test date, the tested lot, the 90-day rule and three evidence codes. Contract 0.6.0 and rules r6 (PR #206, NEW-51) add an optional `reason_code` to each mandatory finding. Rules r4 (PR #185) apply APR-43: a document with a confirmed failure never satisfies a criterion, and the result is Fail only when every document of that type has one. Rules r5 (PR #186) apply APR-15: permission for a declaration never sets the assurance level. Both merged on 25 Dec 2026. Rules r3 came with PR #165 (merge commit `50006af`, 23 Dec 2026; post-merge regression in [`docs/ai/TEST_REPORT_v1.3.md`](ai/TEST_REPORT_v1.3.md) §6): the BNCS Q5 product type gate, using the `product_type_code` fields on `main` (Vishal #159, Abhishek #160), and no default evidence condition (APR-19). Before it, `0.4.0`, rules `v2.2-rules-r2` (NEW-30, NEW-31, the engine side of NEW-28), finalised on 16 Dec 2026 after PR #130 merged, as v1.3-C8 requires; the post-merge regression on `main` shows PASS, FAIL, UNKNOWN and D-26 handling ([`docs/ai/TEST_REPORT_v1.3.md`](ai/TEST_REPORT_v1.3.md) §4). Remaining: BNCS's final acceptance. APR-18 (evidence linked by four stable IDs) is built for readiness answers (PRs #182, #178). In matching, evidence is still compared by document type, which needs controlled evidence types and criterion IDs at the source first ([`docs/ai/MATCHING_CONTRACT.md`](ai/MATCHING_CONTRACT.md) O-11).
- **Integrated on `main` (22 Dec 2026, [`docs/ai/TEST_REPORT_v1.3.md`](ai/TEST_REPORT_v1.3.md) §5):** `MatchRun`, `MatchResult`, `MatchDisposition` and `ConfirmedEvidenceFailure` storage and `DjangoMatchRunPersister` (Vishal, DEP-04); `POST /api/v1/matching/runs/`, the authorised retry, the disposition API and the Reviewer confirmed-failure action (Abhishek); `price_unit` and the product archive state; the demand Ready gate for evidence assurance levels (v1.3-C3, NEW-33) and its form inputs (Priyanka).
- **Structured criteria and attributes (ISSUE-046, NEW-54; PR #220).** Django checks buyer criteria on save and at the Ready gate (`criteria_errors()` in `apps/demand/services.py`), with the engine's rules. Products store declared attributes (`declared_attributes`). `apps/registry/dictionary_attributes.py` holds the approved keys and values; a test compares them with the engine. Both services read `MATCHING_DICTIONARY_ENABLED`, and Compose passes the same value to both. While it is off, the API refuses attribute values and sends none to the engine.
- **Still open:**
  - activation of the dictionary, and a list of mandatory documents per product (BNCS, APR-14);
  - controlled evidence types and criterion IDs for APR-18 in matching (O-11);
  - older unit, category and country values are kept and flagged. `target_market` still defaults to the older text `China`.

---

## 7. Frontend conventions

| Topic | Convention |
|---|---|
| Structure | `src/app/` holds App Router routes: `login/`, an authenticated `(workspace)/` route group with one folder per MVP section, and `not-found.tsx`. `src/components/` holds shared form, table, status and empty-state components. `src/lib/api/` holds the fetch wrapper, generated types and query hooks. |
| Rendering boundary (TD-10) | **Next.js renders and proxies; Django decides.** Pages that show pilot data are Client Components (`'use client'`) that fetch through `apiFetch()` and TanStack Query in the browser. Server Components are used for layout and static content only. **No** Route Handlers (there is no `src/app/api/` directory, because `/api/` belongs to Django). **No** Server Actions. **No** Next.js middleware making authorisation decisions. The Next.js server holds no secrets and never calls Django on a user's behalf except through the rewrites. |
| Rewrites (TD-09) | `next.config.ts` forwards `/api/:path*`, the admin path and Django's static prefix to `BACKEND_ORIGIN`. This is a server-side variable, not `NEXT_PUBLIC_`, and it is fixed when the frontend image is built. The browser therefore sees one origin. |
| API calls | One `apiFetch()` wrapper. It sends `credentials: 'same-origin'` and `X-CSRFToken` (read from the `csrftoken` cookie) and parses the standard error shape. All server state goes through TanStack Query. |
| Session expiry | **Only** a 401 with `code: "not_authenticated"` clears the query cache and sends the user to login, with a return URL. A 403 `permission_denied` shows the access-denied state and keeps the session. A 403 `csrf_failed` triggers one silent `GET /api/v1/auth/csrf/` and one retry of the request, then shows an error. |
| Auth in UI | Call `GET /api/v1/auth/csrf/` on app start. The `(workspace)` layout reads the role from `/api/v1/auth/me/` to guard routes and show or hide navigation (a 401 there means show login). Never treat UI hiding as authorisation. No tokens in `localStorage` or `sessionStorage`. |
| Environment variables | Only `NEXT_PUBLIC_*` variables reach the browser bundle, and none may hold a secret. Prefer none at all. |
| Forms | Controlled components with native HTML validation attributes for usability. The server's `field_errors` are shown next to the field. A success message appears only after a 2xx response. |
| Styling | Plain CSS (CSS Modules) and semantic HTML elements (`<table>`, `<dialog>`, `<label>`). No UI framework. Accessibility basics come first. |
| Security headers | Set in `next.config.ts` (`headers()`): at least a Content Security Policy suited to the app, `X-Content-Type-Options`, `Referrer-Policy` and frame protection. Priyanka implements them and Ajendra reviews (Week 6). |
| Dev server | `npm run dev` (Next.js on port 3000), with `BACKEND_ORIGIN=http://localhost:8000`, so cookies stay same-origin. |
| Routing | App Router file-system routing. Deep links and refreshes are served by the Next.js server. `not-found.tsx` handles unknown routes. |
| Tests | Vitest + React Testing Library for Client Components, hooks and `apiFetch()`. Async Server Components are covered by Playwright, not Vitest. |

---

## 8. Environments, CI and operations

| Item | Decision |
|---|---|
| Local dev | `docker compose up db`, then run Django (`manage.py runserver`) and Next.js (`npm run dev`) natively, and open `http://localhost:3000`. Or run `docker compose up` for the full stack. |
| Compose services | **As built:** `db` (`pgvector/pgvector:0.8.6-pg17-bookworm`, named volume `postgres_data`, published on `127.0.0.1` only); `matching` (FastAPI engine, internal port 8001); `backend` (Django under gunicorn, internal port 8000; starts after `db` and `matching` are healthy; entrypoint migrates, creates the shared cache table (`createcachetable`, TD-04), collects static and optionally bootstraps the first admin); `frontend` (Next.js standalone, published on `${FRONTEND_BIND:-127.0.0.1}:3000`). All four have health checks. |
| Reference demo environment | `docker compose up --build` on any machine with Docker; the first admin comes from `INITIAL_ADMIN_*` or `create_platform_admin`. The backend exposes `python manage.py seed_demo` for the synthetic ISSUE-029 dataset; set `DEMO_USER_PASSWORD` to enable the seeded role accounts. This is the environment used for gate demos, UAT and handover. Step by step: [IMPLEMENTATION.md](IMPLEMENTATION.md). |
| Hosted staging (D-16) | **Not required for v0.1** (APR-08, approved 23 Dec 2026). If BNCS provides a non-production host, the same images deploy there behind an HTTPS reverse proxy supplied by the host. Ajendra runs the staging checklist first, and the engine token (TD-13) must be in place. |
| CI (GitHub Actions) | **As built (`ci.yml`, `security.yml`; extended in PR #121, 18 Dec 2026):** frontend `eslint`, `tsc --noEmit`, `vitest run`, `next build`; backend `manage.py check`, `makemigrations --check`, `pytest apps` in full, the engine suite and the QA cross-stack suites on PostgreSQL; OpenAPI drift check; Ruff on `e2e/` and, since PR #197 (26 Dec), Ruff lint and format on `backend/`; `database/` tests; Playwright smoke; gitleaks, `npm audit`, `pip-audit`, bandit, `manage.py check --deploy`. **Not in CI:** a live full-journey run. |
| Branch protection | **As configured (checked 26 Dec 2026; APR-40, NEW-41):** `main` requires a PR with one approval from someone other than the author, nine passing CI and security checks, and a branch that is up to date with `main`. New commits remove earlier approvals. Force pushes and deletion are blocked, and nobody can bypass the rules. Ajendra retested it on 26 Dec: enforced. |
| Backup and recovery | `pg_dump -Fc` and `pg_restore` through `docker compose exec db`. Restore into a database that has the pgvector extension available. Vishal documents and demonstrates the steps in Week 6. |
| Secrets | Only in local `.env` files (git-ignored) or GitHub Actions secrets. The CI database uses throwaway credentials defined in the workflow. |

---

## 9. Technical decision record

Recorded by Aryan; last updated **30 Dec 2026** (BNCS response of 30 Dec, below). Previously 25 Dec 2026 (TD-14 added, then amended to keep `database/`; TD-13 built; APR-43 clarified, [25 Dec record](governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)). Previously 23 Dec 2026 (TD-13 added and TD-04 updated from the [C2/C5 draft of 21 Dec](source-documents/ARCHITECTURE_Security_Decisions_Draft_C2_C5_2026-12-21.pdf); D-16, D-20 and D-22 approved, [23 Dec record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)). Previously 17 Dec 2026 (decision and gate closure, [record](governance/BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md): D-16, D-20 and D-22 as built; contract `0.4.0` and rules `v2.2-rules-r2` final after PR #140). Previously 14 Dec 2026 (BNCS confirmation of v1.3, [record](governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md); no technical decision changed). Previously 11 Dec 2026 (TD-04 after PR #108; D-25 and the matching-configuration directions, [record](governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)). Previously 8 Dec 2026 (BNCS matching decisions: D-11 closed, D-20 narrowed, D-21 reconfirmed, D-28; [record](governance/BNCS_DECISIONS_2026-12-08_MATCHING.md); TD-04 and TD-10 status after PRs #108 and #113). Previously 30 Nov 2026 (BNCS decisions D-19, D-21 and D-26; re-audit in [ISSUES.md](../ISSUES.md)). Business-owned decisions are in [MVP_FEATURES §12](MVP_FEATURES.md#12-open-decisions) and the [decision register](governance/REGISTERS.md#1-decision-register). Where an entry deviates from the build manual, its approval is tracked in §10. **Resolved** means a team technical decision needing no further approval. It does not mean the code is free of defects; open defects are noted.

| ID | Decision | Resolution | Status |
|---|---|---|---|
| **D-01** | Technology stack | §1 and §2: Next.js 16 (App Router) + React 19 + TypeScript; Python 3.12 + Django 5.2 LTS + DRF; PostgreSQL 17 + pgvector, schema by Django migrations; Django matching layer + FastAPI engine; Docker Compose; GitHub Actions. | **Approved** (BNCS, recorded 30 Nov 2026; §10) |
| **D-10** | Evidence file uploads | Metadata only for v0.1. Uploads would add storage, malware scanning and document access control. Baseline v2.2 makes upload a *Should*, only if secure storage is approved. | **Resolved** |
| **D-11** | Embedding library and model | BNCS did not approve semantic similarity (8 Dec 2026, D-28), so no embedding model is selected or recorded. The committed model default was removed in PR #116 (`EMBEDDING_PROVIDER=none`, empty `EMBEDDING_MODEL_NAME`; AUD-07 closed), and the unused `EMBEDDING_*` settings were removed from Compose and `.env.example` in PR #150 (19 Dec) and the Hugging Face ones in PR #164 (23 Dec). The module itself is gone (PRs #140, #157; NEW-29 closed). | **Closed — not approved** (BNCS, recorded 8 Dec 2026) |
| **D-12** | Authentication and provisioning | Django session auth. Admin-provisioned local accounts through a restricted Django admin. No SSO, self-registration or email password reset. | **Resolved.** AUD-01 and AUD-15 fixed in PRs #83 and #84 (merged via #109, 29 Nov 2026); re-verified 30 Nov; Ajendra's retests recorded (SEC-10, SEC-11; PR #108). Three roles as built (D-22, APR-01, approved) |
| **D-16** | Staging | The Compose reference environment is the v0.1 demo and UAT environment. No hosted staging for the pilot (§8). | **Decided** (APR-08, BNCS, 23 Dec 2026; §10) |
| **D-17** | Results after data changes | Runs and results are immutable and store the requirement version, criteria/rules version and embedding model (or "none"). The UI shows "data changed since this run". Consistent with v2.2 AC-18 and AC-21. | **Resolved, implemented** (PRs #148, #151, #153: append-only runs, results and dispositions; a retry is a new run) |
| **D-18** | Tracking tool | GitHub Issues (labels: module `M#`, severity, role, `weekly-report`) and one GitHub Project board. | **Resolved** |
| **D-20** | LLM provider and model | **None in v0.1.** No LLM SDK, configuration, prompts or API keys. Explanations are deterministic. BNCS (8 Dec 2026, D-28): the only proposed AI experiment is **draft Mandarin translation**, with output kept separate from source data, labelled a suggestion and human-confirmed. It is not scheduled; building it needs a provider and model decision (TBD), a new entry here, Ajendra's review and BNCS approval. | **Decided: none in v0.1** (APR-09, BNCS, 23 Dec 2026) |
| **TD-01** | Vector storage | pgvector `vector` column in PostgreSQL 17, exact cosine distance in SQL, created by Django migrations, added only after D-11 fixes the dimension. (Formerly also labelled "D-12" in §6.3; that label is retired.) | **Not needed for the pilot**: D-11 closed as not approved (8 Dec 2026). Not built. The pgvector extension stays part of the approved stack (D-01) |
| **TD-02** | Matching boundary | Django (`apps/matching/`) owns data, persistence and workflow; the FastAPI engine (`ai_matching/`) computes and never touches the database. | **Resolved** |
| **TD-03** | Audit immutability | Append-only `AuditEvent` with no update or delete path in the app; migration `audit/0002_enforce_audit_immutability.py` adds a PostgreSQL trigger rejecting UPDATE and DELETE. | **Resolved, implemented** |
| **TD-04** | Login throttling | `FailedLoginRateThrottle` on `LoginView` only: five failed attempts per minute per hashed, normalised email (`REMOTE_ADDR` when there is none), `NUM_PROXIES=0`, then 429 `throttled` with `Retry-After`. Shared across all Gunicorn workers via PostgreSQL-backed `DatabaseCache` (`django_cache`, created automatically via `post_migrate` and `manage.py createcachetable` in the entrypoint). Decision note: [LOGIN_THROTTLING_DECISION_TD04](security/LOGIN_THROTTLING_DECISION_TD04.md) (Ajendra). | **Resolved, implemented** (policy in PR #108, merged 9 Dec 2026; shared `DatabaseCache` in PR #150, merged 19 Dec 2026) |
| **TD-05** | Login CSRF | `csrf_protect` on the login view plus `GET /api/v1/auth/csrf/` bootstrap. | **Resolved, verified 21 Nov** |
| **TD-06** | 401 vs 403 | 401 `not_authenticated`; 403 `permission_denied`; 403 `csrf_failed`; all in the structured error shape. | **Resolved, verified 21 Nov** |
| **TD-07** | SPA routing fallback | Was: Django served the built SPA through a GET-only catch-all. | **Superseded by TD-09** |
| **TD-08** | First administrator | `manage.py create_platform_admin --email …` (password by prompt or `INITIAL_ADMIN_PASSWORD`); the Compose entrypoint runs it once when `INITIAL_ADMIN_*` is set and no admin exists. | **Resolved, verified 21 Nov** |
| **TD-09** | Single origin through Next.js | The browser talks only to Next.js on port 3000; `next.config.ts` rewrites `/api/*`, the admin path and the static prefix to `BACKEND_ORIGIN` (build time). No CORS, no tokens in the browser. | **Resolved, verified 21 Nov** |
| **TD-10** | Next.js rendering boundary | No business logic, authorisation, secrets, Route Handlers or Server Actions in Next.js; data pages are Client Components using `apiFetch()` and TanStack Query. | **Resolved.** `middleware.ts` removed in PR #113 (merged 8 Dec 2026); AUD-11 closed |
| **TD-11** | FastAPI engine runtime | The engine runs as its own Compose service (`matching`, internal port 8001), built from the `matching` target of `backend/Dockerfile`; Django calls it through `apps/matching/integrations/ai_engine_client.py` (`FASTAPI_MATCHING_URL`). Previously recorded as "D-15", which collided with the business decision D-15. | **Implemented; approved with D-01** (BNCS, 30 Nov 2026). Under D-21 the service hosts the deterministic rules engine |
| **TD-12** | Dependabot | `.github/dependabot.yml` removed on 23 Nov 2026 (commit `64f34e2`). Dependency vulnerabilities are still checked by `pip-audit` and `npm audit` in `security.yml`; upgrades go through owner PRs. | **Decided by Aryan (coordinator), 23 Nov 2026** |
| **TD-13** | Engine service authentication (`ISSUE-048`, `O-3`) | Shared-secret request header `X-Engine-Token` carrying `MATCHING_INTERNAL_TOKEN` (no default; Compose fails fast via `:?`). Verified in FastAPI (`ai_matching/api/dependencies.py`) using `hmac.compare_digest`, returning HTTP `401` if missing, wrong or unconfigured, and never logged. A rejected call fails the run under D-26. Container `/health` stays open for internal Docker health checks. Decided by Ajendra and Abhishek (21 Dec 2026, PR #154); paired implementation with Alok (`C7`). | **Decided (21 Dec 2026); implemented** in PRs #180 (Django, Compose) and #181 (engine), merged 25 Dec 2026. Reviewed by Ajendra, 25 Dec 2026 (ISSUE-048). Required before hosted staging per Residual Risk R6 |
| **TD-14** | Buyer-requirement schema and the `database/` project (`ISSUE-042`, `ISSUE-008`) | Keep the live `backend/apps/demand` requirement model. Add append-only version history: a version is saved on every create, edit and status change, and any edit to a Ready requirement except to `owner` or `requirement_notes` returns it to Draft. **Open point:** an edit that would fail the Ready gate is refused today (400). Adrika confirmed on 25 Dec that it must be saved and returned to Draft; Abhishek builds it (NEW-46). The matching contract stays `0.5.0`. **`database/` is kept as a project record** of the database work. The application does not use it. | **Decided (24 Dec 2026; logged and amended 25 Dec 2026).** Version history is on `main` (PRs #172, #174, #177). The first decision was to remove `database/`; it was changed on 25 Dec (see below) |

**TD-14 confirmations (24 and 25 Dec 2026).** Proposed by Vishal, who owns the schema.

| Member | Position | Condition or open point |
|---|---|---|
| Adrika | Agreed | The Ready-to-Draft rules Adrika defined are included |
| Alok | Agreed | The matching contract does not change because of this decision |
| Harish | Agreed, when the plan was to remove `database/` | Test coverage is kept and regression passes |
| Ajendra | Agreed on the security part | Restore proof comes first, and the version table is append-only |
| Abhishek | Agreed (code reviewed 25 Dec 2026, PR #184) | NEW-46, found in that review, is resolved (PR #202) |

**Amended 25 Dec 2026.** Vishal, who owns the folder, asked to keep `database/` as a project record instead of removing it, and Aryan agreed. The positions above were given before this change. Nothing is deleted, so the conditions for removal no longer apply, and CI keeps running the `database/` buyer-requirement tests. The [folder README](../database/README.md) says that the application does not use it. The [restore evidence](data/application-restore-evidence.md) is a separate check (R10): Harish and Ajendra checked it on 25 Dec.

**BNCS response to approval request v1.2, 23 Dec 2026 ([23 Dec record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)).** "Approved with targeted mandatory corrections"; the corrections are made. Decisions that change the design: product type as an exact-match rule (APR-42), assurance level separate from declaration (APR-15), evidence linked by four stable IDs (APR-18), no default evidence condition (APR-19), a scoped confirmed failure (APR-43), a 90-day report limit counted to the matching evaluation date (APR-45), latest assessment per product on the dashboard (APR-17), and the merge rule (APR-40). Build status: [REGISTERS §1.1c](governance/REGISTERS.md#11c-approval-request-v12-items-apr).

**APR-43 clarified, 25 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)).** Mohan Das approved three points. With several documents of one type, a document with a confirmed failure in scope cannot satisfy the criterion, and the result is FAIL only when all of them have one. A confirmed failure stays with its evidence record and does not end on expiry or when dates are corrected. Each confirmation applies to the one requirement the Reviewer names. Built in PRs #178, #182 and #185, except the tested lot (NEW-39, NEW-40).

**BNCS response of 30 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)).** Decisions that change the design:

- **APR-46, match-run model:** `MatchRun` stays the batch and `MatchResult` the single evaluation that cannot be changed. The full requirement version is kept. References to supplier and product versions are enough only if those versions cannot be overwritten and can still be retrieved. Built: the version tables (PR #204), a version on every change (PR #214) and links on every run (PR #207). Albert's verification is open (NEW-50).
- **APR-47, readiness checks:** enforced in the backend before Ready for Matching. CR-05 must be answered; missing, expired or unresolved disputed mandatory evidence blocks (NEW-44, NEW-49).
- **APR-48, reason codes:** `EVIDENCE_EXPIRED` for a laboratory report older than 90 days, `EVIDENCE_SCOPE_MISMATCH` for another lot (NEW-40).
- **APR-20, acceptance wording:** product type keeps two codes, `PRODUCT_TYPE_MISSING` and `PRODUCT_TYPE_MISMATCH` (NEW-51), and Accept needs a current evaluation when material inputs or rules have changed (NEW-52).

The design of the version tables is Vishal's to propose, with Abhishek and Alok. **BNCS final direction, 31 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md)):** dictionary v0.9.2 (APR-14) is conditionally approved. Its non-grade attributes may be built but stay switched off; every evaluation keeps immutable dictionary, rules and input versions.

**Recorded 17 Dec 2026 as built, approved by BNCS on 23 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md)).** D-22 (three roles; CRQ-002), D-09, D-23 and D-27 (dictionary values; CRQ-003), D-14, D-16, D-20, D-24 (M8 to Phase 2) and D-07. The code follows them.

**Related business decisions recorded 14 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)).** Mohan Das confirmed v1.3 with comments. CFG-04: Agriculture & Food (`AGRICULTURE_FOOD`) only, product types `CUMIN_SEEDS` and `BLACK_PEPPER`. Conditions v1.3-C1 to C8 cover readiness per product, no "Not Ready" status, the evidence assurance level, inactive categories, the versioned Complete→Active mapping, the dictionary, the closure package and implementation acceptance. This supersedes "BNCS still has to name the one or two active categories" below.

**Related business decisions recorded 11 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)).** D-25: Mohan Das is the approver of record and the mentor is advisory. D-04 amended: automatic Fail for comparable contradictions, Reviewer confirmation only for an evidence failure. D-29: candidate inclusion decided, attribute dictionary to be proposed. D-02: the five shortlist categories and their products were approved by BNCS on 19 Nov 2026, and the approved document is on file; BNCS still has to name the one or two active categories. These replace the matching points in the next paragraph.

**Related business decisions recorded 8 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)).** D-04 refined (Reviewer-confirmed failure only); D-05 confirmed (neutral deterministic ordering, no semantic similarity); D-21 and D-26 reconfirmed (no AI influence, no simplified-rules fallback); D-28 AI boundary decided; D-29 (category attributes and candidate-inclusion configuration) open.

**Related business decisions recorded 30 Nov 2026 (full text in the [decision register](governance/REGISTERS.md#11-business-decisions)).** D-19: revised timeline approved. D-21: the MVP engine is the v2.2 deterministic rules engine; no mandatory semantic stage. D-26: a technical failure marks the run `Failed` with versions, audit event and error reference preserved, a safe message and an authorised retry, and never produces an eligibility result, bypasses a rule, invokes an alternative engine or records a disposition.

**Decision IDs.** `D-15` is reserved for the business question "does a Reviewer approve a requirement before matching?" (decided by Baseline v2.2 §8.2: no). Do not reuse `D-xx` numbers for technical items; add the next `TD-xx`.

---

## 10. Build manual deviations and pending approvals

The build manual (§7) gives a **recommended** baseline and states that "the final stack and material deviations remain subject to BNCS and appointed technical-mentor approval". **BNCS approved the stack (D-01), recorded 30 Nov 2026**, including the Django deviation and the separate FastAPI engine service. D-19 and D-21 are also decided, and D-21 was reconfirmed with the AI boundary (D-28) on 8 Dec 2026. It was due at the Week 1 Sprint Review (30 Oct 2026) and is on the [escalation list](governance/REGISTERS.md#13-pending-decisions--escalation-list). When an outcome is given, Aryan records it here and in the decision register with approver and date. If an item is rejected, Aryan re-plans with the affected owners.

| Area | Build manual §7 baseline | This architecture | Assessment | Approval needed | Status |
|---|---|---|---|---|---|
| Frontend | Next.js, React and TypeScript | Next.js 16 App Router, React 19, TypeScript | Aligned | Part of D-01 | **Approved** (BNCS, 30 Nov 2026) |
| Application backend | Spring Boot | Python 3.12, Django 5.2 LTS, DRF | **Material deviation** | BNCS (D-01) | **Approved** (BNCS, 30 Nov 2026) |
| Matching service | Python and FastAPI, as an isolated service | FastAPI engine as a separate Compose service (TD-11) plus a Django integration layer | Aligned with the manual | Part of D-01 | **Approved** (BNCS, 30 Nov 2026) |
| Matching method | "Bounded semantic comparison" alongside rules | v2.2 deterministic rules engine, no AI influence (built in PR #116, 8 Dec 2026) | **Deviation from the manual, decided by BNCS:** D-21 (30 Nov) and reconfirmed 8 Dec; semantic similarity not approved (D-28) | BNCS (D-21, D-28) | **Decided**; engine aligned (NEW-01, NEW-30, NEW-31 closed) |
| Database | PostgreSQL | PostgreSQL 17, Django ORM and migrations | Aligned | Part of D-01 | **Approved** (BNCS, 30 Nov 2026) |
| Vector capability | pgvector or equivalent, "where approved" | pgvector in the same database (TD-01); not created | Aligned; not used, since semantic similarity is not approved (D-28) | Part of D-01 | **Approved** (BNCS, 30 Nov 2026); unused |
| Embeddings | Not specified | None for the pilot; the module is removed (NEW-29) | Semantic similarity not approved by BNCS (8 Dec 2026) | BNCS (D-28) | **Closed — not approved** (D-11) |
| LLM | Not specified | None in v0.1 (D-20). Only draft Mandarin translation is a proposed experiment (D-28), not scheduled | No deviation | BNCS before any use | — |
| Authentication | Role-based authentication | Django session auth + RBAC (D-12); the build manual's three roles (D-22) | Aligned with the manual; differs from v2.2's five roles (CRQ-002) | BNCS (D-22) | **Approved** (APR-01, APR-12, 23 Dec 2026) |
| Workflow and setup | GitHub pull-request workflow; containerised local setup | GitHub PRs and Actions; Docker Compose (four services) | Aligned | — | — |
| Staging | Non-production staging | Compose reference environment for demo and UAT; no hosted staging (D-16) | **Deviation** | BNCS | **Approved** (APR-08, 23 Dec 2026) |

Business decisions (D-02 to D-09, D-13 to D-15, D-19, D-21 to D-29) are recorded in MVP_FEATURES §12 and the decision register.
