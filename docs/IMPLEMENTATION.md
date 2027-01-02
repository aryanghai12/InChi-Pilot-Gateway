# InChi Pilot Gateway — Implementation and Setup Guide

This guide takes you from an empty machine to a running InChi Pilot Gateway, then explains how the code is organised, how to run every test, and how to fix the problems people usually hit. It assumes no prior knowledge of Docker, Django or Next.js.

| | |
|---|---|
| **Applies to** | Repository state of 21 November 2026 (end of Week 4). **Updated 8 December 2026** for PR #118 (backend settings: `SECRET_KEY` required, SQLite only with `USE_SQLITE=True`, CORS removed, schema and Swagger need a login) and PR #116 (no embedding model). **Updated 23 December 2026** for `main` at `d3f38d5`: matching and disposition APIs, `seed_demo`, shared login limit, removed embedding settings. **Updated 24 December 2026** for `main` at `c54f264`: product-type gate (PR #165) and the Record Condition screen (PR #166). **Updated 25 December 2026** for `main` at `14980b1`: the engine token `MATCHING_INTERNAL_TOKEN` (TD-13, PRs #180 and #181), rules `v2.2-rules-r5` and new test results. **Updated 26 December 2026** for `main` at `6a9f4a4`: backend Ruff in CI (PR #197) and new test results. **Updated 30 December 2026** for `main` at `296d2a2`: list of what is not built (§7). **Updated 2 January 2027** for `main` at `b1220f8` and PR #220: contract `0.8.0`, dictionary switch and new test results. |
| **Verified** | Every command in §3 and the smoke checks in §3.6 were run on 21 November. The Compose stack was not re-run by Aryan in December. In November the full stack built and all four services became healthy. Test results are in §6. |
| **Owner** | Aryan Ghai (integration and setup guide). Reviewers: Abhishek, Priyanka, Alok, Harish. |
| **Status of the product** | Supervised, non-production pilot. Synthetic data only. See [README](../README.md#current-status) for what works today and what does not. |

> [!WARNING]
> **Local use only.** The Critical anonymous sign-up defect (AUD-01) was fixed on 29 Nov 2026 (PR #83). Settings defaults, CORS and the public schema were fixed in PR #118 (8 Dec 2026). Failed logins are throttled since PR #108 (9 Dec 2026): five a minute per email, then 429 `throttled`. The limit is shared by all workers through the database cache (TD-04, PR #150). The matching engine accepts only calls that carry the shared token `MATCHING_INTERNAL_TOKEN` (TD-13, PRs #180 and #181, merged 25 Dec 2026). Keep the frontend bound to `127.0.0.1` (the default) and do not expose this environment on a shared network.

**Contents**

1. [What you are setting up](#1-what-you-are-setting-up)
2. [Install the prerequisites](#2-install-the-prerequisites)
3. [Option A: run everything with Docker (recommended)](#3-option-a-run-everything-with-docker-recommended)
4. [Option B: native development](#4-option-b-native-development)
5. [How the code is organised](#5-how-the-code-is-organised)
6. [Running tests and quality checks](#6-running-tests-and-quality-checks)
7. [The matching engine today](#7-the-matching-engine-today)
8. [Everyday tasks](#8-everyday-tasks)
9. [Environment variable reference](#9-environment-variable-reference)
10. [Troubleshooting](#10-troubleshooting)
11. [Glossary](#11-glossary)

---

## 1. What you are setting up

The application has four parts. Each runs as its own Docker container (a "service"):

```
            Your browser
                 │  http://localhost:3000   (the only address you ever open)
                 ▼
   ┌───────────────────────────────┐
   │ frontend  · Next.js (port 3000)│  Draws the pages. Forwards /api/*, /admin/*
   │                               │  and /static/* to the backend ("proxy").
   └───────────────┬───────────────┘
                   ▼
   ┌───────────────────────────────┐        ┌───────────────────────────────┐
   │ backend · Django + DRF (8000) │──HTTP─►│ matching · FastAPI (8001)     │
   │ Login, permissions, records,  │        │ AI matching engine. Never     │
   │ workflows, audit trail        │        │ touches the database.         │
   └───────────────┬───────────────┘        └───────────────────────────────┘
                   ▼
   ┌───────────────────────────────┐
   │ db · PostgreSQL 17 + pgvector │  Stores everything. Data survives restarts
   │ (port 5432, local machine only)│  in a Docker "volume" called postgres_data.
   └───────────────────────────────┘
```

Only the frontend is published to your machine (plus the database on `127.0.0.1` for developers). The backend and the engine are reachable only inside Docker's private network. This "single origin" design is why login cookies and CSRF protection work without extra configuration (decision TD-09).

---

## 2. Install the prerequisites

### 2.1 For Option A (Docker) — everyone

| Tool | Version | How to check | Where to get it |
|---|---|---|---|
| Git | any recent | `git --version` | https://git-scm.com/downloads |
| Docker with Compose v2 | Docker Engine 24+ / Docker Desktop 4.x | `docker --version` and `docker compose version` (note: **space**, not hyphen) | Windows and macOS: Docker Desktop. Linux: Docker Engine plus the `docker-compose-plugin` package. |
| Free disk space | about 5 GB | — | Images for Python, Node and PostgreSQL |

**Windows users, read this before cloning.** The backend container runs a shell script (`backend/docker-entrypoint.sh`). If Git converts it to Windows line endings, the container fails with `exec /app/docker-entrypoint.sh: no such file or directory`. Run this once **before** you clone:

```powershell
git config --global core.autocrlf input
```

Use Docker Desktop with the WSL 2 backend. Run the commands below in PowerShell or in a WSL terminal.

**Linux users.** If `docker` needs `sudo`, add yourself to the `docker` group (`sudo usermod -aG docker $USER`, then log out and in).

### 2.2 For Option B (native) — developers only

Everything in 2.1, plus:

| Tool | Version | How to check |
|---|---|---|
| Python | **3.12** | `python3 --version` (Windows: `py -3.12 --version`) |
| Node.js | **20 or newer** (CI uses 22) | `node --version` |
| npm | 10 or newer | `npm --version` |

---

## 3. Option A: run everything with Docker (recommended)

This is the reference environment used for demos, UAT and handover.

### 3.1 Get the code

```bash
git clone https://github.com/aryanghai12/InChi-Pilot-Gateway.git
cd InChi-Pilot-Gateway
```

### 3.2 Create your `.env` file

The `.env` file holds your local settings and secrets. It is git-ignored and must never be committed.

```bash
# macOS / Linux / WSL
cp .env.example .env
```
```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

Open `.env` in any text editor and change these values:

| Variable | What to put | Why |
|---|---|---|
| `POSTGRES_PASSWORD` | A new password using **only letters, digits, `-` and `_`** | It is inserted into a database URL; other characters break it. |
| `DJANGO_SECRET_KEY` | A long random string. Generate one with `python3 -c "import secrets; print(secrets.token_urlsafe(50))"` | Signs sessions and CSRF tokens. |
| `MATCHING_INTERNAL_TOKEN` | A different long random string. Generate one with `python3 -c "import secrets; print(secrets.token_urlsafe(48))"` | Django sends it to the matching engine, which refuses calls without it. The value in `.env.example` is public, so do not keep it. |
| `INITIAL_ADMIN_EMAIL` | A synthetic address, e.g. `admin@inchi.local` | If this and the next value are set, the first administrator is created automatically on first start. |
| `INITIAL_ADMIN_PASSWORD` | At least 8 characters, not all digits, not a common password, not similar to the email | Must pass Django's password validators or the account is not created. |

Leave everything else as it is. Notes:

- **If your `.env` is from before 25 December 2026**, it has no `MATCHING_INTERNAL_TOKEN`, and Docker Compose stops with `Set MATCHING_INTERNAL_TOKEN in .env`. Add the line `MATCHING_INTERNAL_TOKEN=<your random value>`, then run `docker compose up --build -d`. Compose gives the same value to the backend and the engine.
- The `DATABASE_URL` line in the root `.env` is **not used** by Docker Compose. Compose builds the database URL itself from `POSTGRES_*`.
- Do not use real personal data or real passwords anywhere. This pilot runs on synthetic data only.

### 3.3 Build and start

```bash
docker compose up --build -d
```

- `--build` builds the images (the first time takes several minutes; later starts take seconds).
- `-d` runs in the background. Leave it off if you want to watch the logs in this terminal (stop with `Ctrl+C`).

What happens, in order: `db` and `matching` start → once both are healthy, `backend` waits for the database, applies migrations, collects admin static files, creates the first administrator if `INITIAL_ADMIN_*` is set, and starts gunicorn → once `backend` is healthy, `frontend` starts.

### 3.4 Check it is running

```bash
docker compose ps
```

All four services should show `Up … (healthy)`. On first start the backend can take 30–60 seconds. If one is not healthy after two minutes, see [§10](#10-troubleshooting) and `docker compose logs backend`.

### 3.5 Open the application

| What | Address |
|---|---|
| Workspace (login) | http://localhost:3000 (redirects to `/dashboard`, then to `/login` if you are not signed in) |
| Django admin (user management) | http://localhost:3000/admin/ |
| API documentation (Swagger UI) | http://localhost:3000/api/docs/ (sign in first: anonymous requests get 401 since PR #118) |
| OpenAPI schema (YAML) | http://localhost:3000/api/schema/ (sign in first; the committed contract is `docs/api/openapi.yaml`) |
| Backend health check | http://localhost:3000/api/v1/health/ |

Sign in with the `INITIAL_ADMIN_EMAIL` and `INITIAL_ADMIN_PASSWORD` you set.

**If you did not set `INITIAL_ADMIN_*`**, create the administrator now. You will be asked for the password twice:

```bash
docker compose exec backend python manage.py create_platform_admin --email admin@inchi.local
```

The command refuses to create a second administrator unless you add `--allow-additional`.

### 3.6 Smoke-test it (optional, 1 minute)

These are the checks run when this guide was verified:

```bash
curl -s http://localhost:3000/api/v1/health/          # {"status": "ok", ...}
curl -s http://localhost:3000/api/v1/auth/me/         # 401 {"code":"not_authenticated",...}
curl -s http://localhost:3000/api/v1/does-not-exist/  # 404 {"code":"not_found",...}
docker compose exec backend python -c "import urllib.request;print(urllib.request.urlopen('http://matching:8001/health').read().decode())"
```

### 3.7 Create more users (one per role)

There is no self-service sign-up in the pilot. A platform administrator creates accounts.

> [!CAUTION]
> **Do not use "Add user" in the Django admin for now (finding AUD-15).** The admin form saves the password as plain text, and the new user cannot log in. Use the shell command below until the owner (Abhishek) fixes the admin. Editing role or active status of an existing user in the admin is fine; do not type into its password field.

Create one synthetic user per role (passwords must pass Django's validators):

```bash
docker compose exec backend python manage.py shell -c "
from apps.accounts.models import User, Role
User.objects.create_user(email='analyst@inchi.local', password='Analyst-Synthetic-2026', role=Role.COMMERCIAL_ANALYST, is_verified=True)
User.objects.create_user(email='reviewer@inchi.local', password='Reviewer-Synthetic-2026', role=Role.REVIEWER, is_verified=True)
print('created')
"
```

Natively, run the same `python manage.py shell -c "..."` from `backend/`.

The three roles implemented today are `platform_admin`, `commercial_analyst` and `reviewer`. Baseline v2.2 defines five roles; BNCS approved keeping three on 23 Dec 2026 (D-22, APR-01, CRQ-002).

### 3.8 Seed the synthetic ISSUE-029 demo dataset

The backend provides an idempotent `seed_demo` command for the synthetic dataset. It creates three suppliers with six Agriculture & Food products, three buyer requirements, seven stored match runs, evidence examples, and one account for each of the three roles currently implemented. One product has no Review Complete assessment while another product from the same supplier does. The seed contains no inactive-category products; matching tests cover the `category_not_active` exclusion separately. One requirement intentionally has a mandatory evidence criterion without an assurance level and remains Draft.

For Docker Compose, set `DEMO_USER_PASSWORD` in the ignored repository-root `.env` before starting/recreating the backend. Do not commit the password or use a real credential. If it is omitted, the command still seeds the fixture but creates the role accounts with unusable passwords and prints a warning; set the variable and rerun to enable login.

```powershell
docker compose exec backend python manage.py seed_demo
```

For native development, set `DEMO_USER_PASSWORD` in the current PowerShell session and run from `backend/`:

```powershell
$env:DEMO_USER_PASSWORD = Read-Host -Prompt "Choose a synthetic demo password"
python manage.py seed_demo
Remove-Item Env:DEMO_USER_PASSWORD
```

The demo accounts are `demo-platform-admin@bncs.local`, `demo-commercial-analyst@bncs.local` and `demo-reviewer@bncs.local`. All records and stored match outcomes are synthetic fixtures, not real supplier assessments or live matching evaluations. Seeded runs use the fixture-only engine `issue_029_synthetic_fixture` and rules version `issue-029-fixture-v1`; their outcomes, including the required Eligible example, are illustrative only. The command does not create the two unresolved roles from Baseline v2.2 or implement unapproved product attributes. To get real results, start a run from the `/matching` screen or `POST /api/v1/matching/runs/` (see §7).

### 3.9 Stop, restart, reset

```bash
docker compose stop            # stop containers, keep everything
docker compose start           # start them again
docker compose down            # remove containers, KEEP the database volume
docker compose down -v         # remove containers AND DELETE ALL DATA (fresh start)
docker compose up --build -d   # rebuild after pulling new code
docker compose logs -f backend # follow logs (also: frontend, matching, db)
```

---

## 4. Option B: native development

Use this when you are changing code and want fast reloads. You run the database in Docker and the three applications directly on your machine, in three terminals.

### 4.1 Start only the database

From the repository root, with `.env` created as in §3.2:

```bash
docker compose up -d db
```

PostgreSQL is now on `127.0.0.1:5432` (change `DB_HOST_PORT` in `.env` if that port is taken).

### 4.2 Terminal 1 — Django backend

```bash
cd backend
python3.12 -m venv .venv                 # Windows: py -3.12 -m venv .venv
source .venv/bin/activate                # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt      # runtime + pytest, pytest-django, ruff
cp .env.example .env                     # Windows: Copy-Item .env.example .env
```

**Important: the backend's own `.env` uses different variable names from the root `.env`.** `backend/config/settings.py` reads `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL` and so on, without the `DJANGO_` prefix. Docker Compose translates the names for you; natively you set them directly. Edit `backend/.env`:

```dotenv
SECRET_KEY=<any random string for local use>   # required: Django refuses to start without it (PR #118)
DEBUG=True                                     # defaults to False when unset
# Use the Compose database (password = POSTGRES_PASSWORD from the root .env):
DATABASE_URL=postgres://inchi_user:<POSTGRES_PASSWORD>@127.0.0.1:5432/inchi_pilot
# Needed to run a match:
FASTAPI_MATCHING_URL=http://127.0.0.1:8001
# Shared with the engine: use exactly the same value in §4.3
MATCHING_INTERNAL_TOKEN=<a long random value>
```

Generate the token with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. `backend/.env.example` lists both lines since PR #188. Replace its token placeholder, which is public. If your `backend/.env` is older, add both lines.

Since PR #118 there is **no silent SQLite fallback**: with `DATABASE_URL` empty Django stops with `ImproperlyConfigured` unless you set `USE_SQLITE=True`, which uses a local file (`backend/db.sqlite3`). SQLite is fine for quick experiments and unit tests, but it is not the reference database and has no audit-immutability trigger (TD-03).

Then:

```bash
python manage.py migrate
python manage.py create_platform_admin --email admin@inchi.local   # prompts for a password
python manage.py runserver 8000
```

### 4.3 Terminal 2 — matching engine

Run from the `backend/` directory (the engine is imported as the `ai_matching` package). **The engine does not read `backend/.env`**, so set the token in this terminal before you start it, with the same value as in `backend/.env`:

```bash
# macOS / Linux / WSL / Git Bash
cd backend
source .venv/bin/activate                # Git Bash on Windows: source .venv/Scripts/activate
pip install -r ai_matching/requirements-dev.txt
export MATCHING_INTERNAL_TOKEN='<the value from backend/.env>'
uvicorn ai_matching.main:app --host 127.0.0.1 --port 8001 --reload
```
```powershell
# Windows PowerShell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r ai_matching/requirements-dev.txt
$env:MATCHING_INTERNAL_TOKEN = '<the value from backend/.env>'
uvicorn ai_matching.main:app --host 127.0.0.1 --port 8001 --reload
```

The variable lasts only as long as the terminal, so set it again in each new one. If you change the token, restart both Django and the engine.

Check http://127.0.0.1:8001/health. This page works without the token, so it does not show whether the token is right. Running a match needs this terminal; without the engine, or with a missing or different token, a run is stored as `Failed` (D-26). The rest of the workspace works without it.

### 4.4 Terminal 3 — Next.js frontend

```bash
cd frontend
npm ci              # installs exactly what package-lock.json specifies
npm run dev         # http://localhost:3000
```

`next.config.ts` forwards `/api/*` to `http://localhost:8000` by default. To point elsewhere, create `frontend/.env.local` with `BACKEND_ORIGIN=http://127.0.0.1:8000`. Always open **http://localhost:3000**, not port 8000, so the session cookie and CSRF token stay on one origin.

---

## 5. How the code is organised

Ownership of each path is defined in [ARCHITECTURE.md §4](ARCHITECTURE.md#4-repository-layout-and-ownership). Change files outside your area only with the owner's review (AGENTS.md §B rule 3).

### 5.1 Backend — `backend/`

| Path | What it does | Module | Status |
|---|---|---|---|
| `config/` | Settings from environment variables, URL routes, structured error handler (`{code, message, field_errors, correlation_id}`), JSON 404 for unknown `/api/` paths | — | Live |
| `apps/accounts/` | Custom `User` (UUID, email login, `role`), session login/logout, CSRF bootstrap, `/me`, `policy.py` (whole role matrix, approved 23 Dec), `create_platform_admin`, restricted Django admin | M1 | Live. AUD-01 fixed (anonymous `register/` and `verify/` routes removed, PR #83) |
| `apps/registry/` | Suppliers (draft → complete → archived), products linked to suppliers, evidence metadata; `version` field for 409-on-conflict edits | M2, M3 | Live. Also product type, price unit, `verify/` and `confirm-failure/` |
| `apps/readiness/` | China-readiness assessments: 18 questions (CR-01–CR-18), submission gate, six workflow states, three outcomes, nine evidence conditions, reviewer cannot review own submission | M4 | Live; v2.2 §6 question text (PR #118) |
| `apps/demand/` | Buyer requirements: draft → ready_for_matching → closed, `mark-ready` completeness gate, mandatory vs preferred criteria | M5 | Live; the gate also checks category, product type and evidence setting (PRs #138, #160) |
| `apps/audit/` | Append-only `AuditEvent`, `record_event()`; migration `0002` adds a PostgreSQL trigger that rejects UPDATE/DELETE; read-only, role-scoped history API | M10 | Live (write and read, PR #110); tests in `tests/` |
| `apps/dashboard/` | SCR-01 summary: supplier, product, assessments-needing-review and open-requirement counts, plus the work queue | M9 | API live (PR #110); tests in `tests/` |
| `apps/matching/` | Django side of matching: `supplier_selector.py`, `request_builder.py`, `integrations/ai_engine_client.py`, `result_handler.py`, `persister.py`, `weekly_summary.py`; models, views and URLs for runs, results and dispositions; `seed_demo` | M6, M7 | Live (PRs #141, #148, #151, #153); 170 tests |
| `apps/opportunities/` | Empty app shell | M8 | Not started (Phase 2, D-24) |
| `ai_matching/` | FastAPI engine: `services/` (preprocessing, eligibility, preferences, explainability, pipeline), `schemas/`, `core/`, `tests/` | M6 | Live; v2.2 rules `v2.2-rules-r8`, contract `0.8.0`; 221 tests |
| `Dockerfile` | Two targets: `django` (gunicorn) and `matching` (uvicorn) | — | Live |
| `docker-entrypoint.sh` | Waits for DB, migrates, collects static, bootstraps admin | — | Live |

**API routes served today** (all under the Next.js origin; full list in Swagger at `/api/docs/`):

| Area | Routes |
|---|---|
| Auth | `GET /api/v1/auth/csrf/`, `POST /api/v1/auth/login/`, `POST /api/v1/auth/logout/`, `GET /api/v1/auth/me/`, `/api/v1/auth/users/` |
| Registry | `GET /api/v1/dictionary-attributes/`, `/api/v1/suppliers/` (+ `{id}/complete/`, `{id}/archive/`), `/api/v1/products/`, `/api/v1/evidence/` (+ `{id}/verify/`, `{id}/confirm-failure/`, `{id}/confirmed-failures/`) |
| Readiness | `/api/v1/assessments/` (+ `criteria/`, `{id}/submission-gate/`, `{id}/submit/`, `{id}/start-review/`, `{id}/request-information/`, `{id}/complete-review/`), `/api/v1/assessment-evidence/` |
| Demand | `/api/v1/requirements/` (+ `{id}/mark-ready/`, `{id}/close/`) |
| Matching | `/api/v1/matching/runs/` (+ `{id}/`, `{id}/retry/`), `/api/v1/matching/dispositions/` (+ `{id}/`) |
| Dashboard | `GET /api/v1/dashboard/summary/` |
| Audit | `GET /api/v1/audit/events/`, `GET /api/v1/audit/events/{id}/` |
| Ops | `GET /api/v1/health/`, `GET /api/schema/`, `GET /api/docs/` |

### 5.2 Frontend — `frontend/src/`

| Path | What it does |
|---|---|
| `app/login/` | Login page (fetches the CSRF cookie first) |
| `app/(workspace)/` | Signed-in area: `dashboard`, `suppliers`, `products`, `readiness`, `requirements`, `documents`, `reports`, `matching`, `opportunities`, `audit` |
| `lib/api/client.ts` | `apiFetch()`: same-origin cookies, `X-CSRFToken`, standard error parsing, 401 → login |
| `lib/api/schema.d.ts` | Types generated from `docs/api/openapi.yaml` (regenerate with `npm run generate-types` after an API change) |
| `lib/readiness/`, `lib/requirements/` | Client-side display helpers (with tests). The server remains the authority. |
| `components/` | Shared form, table, feedback and navigation components |

Every page except `opportunities` calls a live endpoint. `opportunities` has no API (M8, Phase 2).

### 5.3 Other top-level folders

| Path | What it is |
|---|---|
| `e2e/` | Playwright suite (Harish). See [`e2e/README.md`](../e2e/README.md). |
| `database/` | The early data prototype (Vishal), kept as a project record (TD-14). It is **not** part of the running stack; CI still runs its buyer-requirement tests. Its [README](../database/README.md) links to the live database documents. |
| `.github/workflows/` | `ci.yml` (tests) and `security.yml` (gitleaks, npm audit, pip-audit, bandit) |
| `docs/` | All documentation. Start at the [README documentation map](../README.md#documentation-map). |

---

## 6. Running tests and quality checks

Results recorded on 26 Dec 2026 (`main` at `6a9f4a4`, SQLite) are shown, unless a line gives another date, so you can tell whether your run matches.

### 6.1 Backend (Django apps)

From `backend/` with the virtual environment active. To use SQLite, set `USE_SQLITE=True` (required since PR #118):

```bash
SECRET_KEY=local-test USE_SQLITE=True python -m pytest --ds=config.settings apps
# 26 Dec: 521 passed, 14 skipped, with REQUIRE_ENGINE_TESTS=1 set (without it, tests that need the engine package may be skipped)
```

PowerShell: `$env:SECRET_KEY="local-test"; $env:USE_SQLITE="True"; python -m pytest --ds=config.settings apps`

Other checks:

```bash
python manage.py check                                # no issues
python manage.py makemigrations --check --dry-run     # "No changes detected"
ruff check .                                          # 2 Jan: clean
ruff format --check .                                 # 2 Jan: clean; CI runs both (PR #197)
```

### 6.2 Matching engine

```bash
python -m pytest ai_matching/tests
# 2 Jan: 221 passed
```

### 6.3 Frontend

From `frontend/`:

```bash
npm run lint        # 2 Jan: clean
npm run typecheck   # 2 Jan: clean
npm test            # 2 Jan: 123 passed
npm run build       # production build
```

### 6.4 End-to-end (Playwright)

Owned by Harish. Follow [`e2e/README.md`](../e2e/README.md): `cd e2e && npm ci && npm run preflight && npx playwright install chromium && npm test`. API tests need a running stack and synthetic users per role passed as environment variables (`E2E_BASE_URL`, `E2E_BACKEND=1`, `E2E_*_EMAIL`/`PASSWORD`). CI runs the smoke set. The seeded suite (`npm run test:seeded`) passed on the Compose stack on 25 Dec (Harish, [QA record](qa/closure-2026-12-25.md)).

### 6.5 Security checks

```bash
pip install pip-audit && pip-audit -r backend/requirements.txt
cd frontend && npm audit --audit-level=high
gitleaks detect --source . --verbose        # needs gitleaks installed
```

### 6.6 What CI runs

On every pull request, `ci.yml` runs frontend lint, typecheck, Vitest and build; backend `check`, `makemigrations --check`, all of `pytest apps`, the engine suite and the QA suites in `e2e/backend/` on PostgreSQL; an OpenAPI drift check; the `database/` demand tests; Ruff on `e2e/`; Ruff lint and format on `backend/` (PR #197); and Playwright smoke (PR #121). `security.yml` runs gitleaks, npm audit, pip-audit, bandit and `check --deploy`. Since 26 Dec GitHub blocks a merge when a required check fails (NEW-41).

---

## 7. The matching engine today

Be clear about what is and is not working, so nobody demos something that cannot run:

- **Working on `main`:** a user starts a run for a requirement that is Ready for Matching. Django selects the candidates, stores the ones left out with a reason, calls the engine and stores the results. A Reviewer records a disposition with a reason. All of it is audited.
- **Rules:** Baseline v2.2, deterministic (contract `0.8.0`, rules `v2.2-rules-r8`). Product type is an exact-match gate: a different or missing product type gives *Not Eligible*. No AI influence, weights, scores or semantic similarity. Eligible results are in a neutral order.
- **Failure (D-26):** the run is stored as `Failed` with its versions and an error reference, an audit event is written, and an authorised user can retry. There is no fallback engine.
- **Scope:** Agriculture & Food (`AGRICULTURE_FOOD`) only, with cumin seeds (`CUMIN_SEEDS`) and black pepper (`BLACK_PEPPER`).
- **Limitation:** no product attribute is active yet (D-29, APR-14: conditionally approved 31 Dec 2026; built and switched off), so every specification comes out as Unknown, and live results are *Information Required* or *Not Eligible*. The *Eligible* example in `seed_demo` is a stored fixture, not a live result.
- **Evidence:** a Reviewer-confirmed failure applies to the one requirement the Reviewer names. A document with a confirmed failure never satisfies a criterion; another document of that type is judged on its own (APR-43, [25 Dec record](governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)).
- **Since 31 December:** a laboratory report counts for 90 days and for its tested lot; Ready for Matching needs an answer to CR-05 and no open problem with the evidence of CR-14; every change of a supplier or product keeps the earlier version; findings have reason codes; Accept needs a run that is still current.
- **Not shown yet:** a live demonstration of the full journey on the Compose stack.

---

## 8. Everyday tasks

### Pull new code and rebuild

```bash
git pull
docker compose up --build -d     # migrations run automatically on backend start
```

If Compose stops with `Set … in .env`, a new required variable was added: see [§3.2](#32-create-your-env-file).

### Regenerate the API schema and frontend types

Do this in the same PR as any API change (owner: Abhishek; types: Priyanka). Run natively from `backend/`:

```bash
python manage.py spectacular --file ../docs/api/openapi.yaml
cd ../frontend && npm run generate-types
```

(The container cannot write to `docs/`, because only `backend/` is copied into the image.)

### Open a Django shell or database prompt

```bash
docker compose exec backend python manage.py shell
docker compose exec db psql -U inchi_user -d inchi_pilot
```

### Back up and restore the database

Follow [`docs/data/backup-and-restore.md`](data/backup-and-restore.md). It restores into a new database, checks it, and then switches the application to it, so the original is kept if something goes wrong. Do not restore over the database in use.

### Change the admin URL

Set `ADMIN_URL_PATH` in `.env`, then rebuild **both** images (`docker compose up --build -d`). The Next.js rewrites are fixed at build time.

---

## 9. Environment variable reference

Root `.env` (used by Docker Compose). Compose passes each service only the variables it needs.

| Variable | Default in `.env.example` | Used by | Notes |
|---|---|---|---|
| `POSTGRES_DB`, `POSTGRES_USER` | `inchi_pilot`, `inchi_user` | db, backend | |
| `POSTGRES_PASSWORD` | placeholder | db, backend | **Required.** Letters, digits, `-`, `_` only. Changing it after the first start needs `docker compose down -v` (deletes data). |
| `DJANGO_SECRET_KEY` | placeholder | backend (`SECRET_KEY`) | **Required.** |
| `DJANGO_DEBUG` | `False` | backend (`DEBUG`) | Compose falls back to `False` if unset. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,frontend,backend` | backend | |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | backend | Add your origin if you change the port or host. |
| `DJANGO_SESSION_COOKIE_SECURE`, `DJANGO_CSRF_COOKIE_SECURE` | `False` | backend | `True` only behind HTTPS. |
| `DJANGO_SESSION_COOKIE_AGE` | `28800` (8 h) | backend | |
| `ADMIN_URL_PATH`, `DJANGO_STATIC_PREFIX` | `admin`, `static` | backend, frontend build | Rebuild after changing. |
| `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD` | empty | backend entrypoint | Both set and no admin exists → admin created on start. |
| `MATCHING_INTERNAL_TOKEN` | public placeholder | backend, matching | **Required; replace the placeholder.** Shared secret that Django sends to the engine (TD-13). Generate it as in §3.2. After changing it, run `docker compose up -d`. |
| `MATCHING_ENGINE_TIMEOUT_SECONDS` | `30` | backend | |
| `MATCHING_DICTIONARY_ENABLED` | `false` | backend, matching | Product attributes of dictionary v0.9.2. **Leave it `false`.** Only BNCS activation (APR-14) may change it. Both services must have the same value |
| `DEMO_USER_PASSWORD` | empty | backend (`seed_demo`) | Password for the three demo accounts. If empty, they cannot sign in. |
| `FRONTEND_HOST_PORT`, `FRONTEND_BIND` | `3000`, `127.0.0.1` | frontend | `FRONTEND_BIND=0.0.0.0` exposes it on your network. Do not do this while the security items in ISSUES.md are open. |
| `DB_HOST_PORT` | `5432` | db | Always bound to `127.0.0.1`. |
| `GUNICORN_WORKERS` | `3` | backend | |

Native backend (`backend/.env`, read by `config/settings.py`): `SECRET_KEY` (required), `DEBUG` (default False), `ALLOWED_HOSTS`, `DATABASE_URL` (required unless `USE_SQLITE=True`), `USE_SQLITE`, `CSRF_TRUSTED_ORIGINS`, `SESSION_COOKIE_AGE`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `ADMIN_URL_PATH`, `FASTAPI_MATCHING_URL`, `MATCHING_INTERNAL_TOKEN` (needed to run a match), `MATCHING_ENGINE_TIMEOUT_SECONDS`, `MATCHING_DICTIONARY_ENABLED` (default false).

Native matching engine (set in its terminal; it reads no `.env` file): `MATCHING_INTERNAL_TOKEN`, the same value as in `backend/.env` (§4.3).

Native frontend (`frontend/.env.local`, optional): `BACKEND_ORIGIN` (default `http://localhost:8000`), `ADMIN_URL_PATH`, `DJANGO_STATIC_PREFIX`.

---

## 10. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `Set POSTGRES_PASSWORD in .env`, `Set DJANGO_SECRET_KEY in .env` or `Set MATCHING_INTERNAL_TOKEN in .env` | No `.env`, the value is empty, or your `.env` is older than the variable | §3.2 |
| `docker: 'compose' is not a docker command` | Compose v1 or no plugin | Install Docker Desktop, or the `docker-compose-plugin` package on Linux. Use `docker compose` (space). |
| `bind: address already in use` on 3000 or 5432 | Another app uses the port | Set `FRONTEND_HOST_PORT=3001` or `DB_HOST_PORT=5433` in `.env`, then `docker compose up -d`. Add the new origin (e.g. `http://localhost:3001`) to `DJANGO_CSRF_TRUSTED_ORIGINS`. |
| Backend restarts with `exec /app/docker-entrypoint.sh: no such file or directory` | Windows line endings | `git config --global core.autocrlf input`, delete the clone, clone again, rebuild. |
| Backend log: `password authentication failed for user "inchi_user"` | You changed `POSTGRES_PASSWORD` after the database volume was created | `docker compose down -v` (deletes data), then `docker compose up --build -d`. |
| Backend log: database URL / port parse error | Special characters in `POSTGRES_PASSWORD` | Use letters, digits, `-`, `_` only; then `down -v` and start again. |
| Login says "Invalid email or password" for the bootstrap admin | `INITIAL_ADMIN_PASSWORD` failed the validators, so no admin was created; or an admin already existed | `docker compose logs backend \| grep -i admin`; create one with `create_platform_admin` (§3.5). |
| Saving a form returns 403 `csrf_failed` | You opened the site on a different host or port from the trusted origins | Use `http://localhost:3000` (or add your origin to `DJANGO_CSRF_TRUSTED_ORIGINS`), clear cookies, sign in again. |
| Redirect loop to `/login` | Stale `sessionid` cookie | Clear cookies for `localhost` and sign in again. |
| Admin page has no styling | Static prefix mismatch after changing `DJANGO_STATIC_PREFIX` | Rebuild both images. |
| `/opportunities` is empty | It has no API (M8, Phase 2) | Expected (§5.2). |
| A match run shows `Failed` | The engine is not running or not reachable, or `MATCHING_INTERNAL_TOKEN` is missing or different on the two sides | Docker: `docker compose ps matching`; if you changed the token, `docker compose up -d`. Natively: start §4.3 and set the same token in `backend/.env` and in the engine's terminal, then restart both. A token problem shows as `engine_token_rejected` in the engine log. Then retry the run. |
| Swagger at `/api/schema/swagger-ui/` is 404 | Wrong path | Use `/api/docs/`. |
| `npm ci` fails with an engine error | Node older than 20 | Install Node 20 or 22. |
| Native backend: `ModuleNotFoundError: django` | Virtual environment not active | `source .venv/bin/activate` (Windows: `.\.venv\Scripts\Activate.ps1`). If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope Process Bypass`. |
| Native engine: `ModuleNotFoundError: ai_matching` | Started from the wrong folder | Run `uvicorn ai_matching.main:app` from `backend/`, not from `backend/ai_matching/`. |

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **Baseline v2.2** | BNCS's China Readiness Implementation Baseline (16 Nov 2026). Governs readiness, evidence, buyer requirements, matching and disposition. In `docs/source-documents/`. |
| **Readiness outcome** | Reviewer's categorical result: Ready for Matching, Information Required, or Not Currently Eligible. Never a score. |
| **Evidence condition** | One of nine named, non-ordinal states (e.g. Self Declared, Document Received Unverified, Expired). Receipt of a file is not verification. |
| **Eligibility result** | Matching outcome per supplier-product: Eligible, Information Required, Not Eligible. |
| **Disposition** | The human decision on a match: Accept for Follow-up, Hold for Information, or Reject, always with a reason. |
| **CSRF** | Cross-Site Request Forgery protection. The browser sends a token cookie back as the `X-CSRFToken` header. |
| **Single origin** | The browser only talks to `localhost:3000`; Next.js forwards API calls to Django. |
| **UNAPPROVED** | Label on any business rule, weight or permission that BNCS has not approved. |
| **D-xx / TD-xx / DS-xx / AUD-xx / CRQ-xxx** | Business decision / technical decision / source discrepancy / audit finding / change request. See [governance/REGISTERS.md](governance/REGISTERS.md). |
