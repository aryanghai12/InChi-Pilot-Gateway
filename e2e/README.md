# QA automation

Owner: Harish Pal. Uses the project's fixed test stack: pytest + pytest-django, Vitest + React Testing Library and Playwright (ARCHITECTURE.md §1). Refreshed 3 December 2026 against `main` `0432d31` (ISSUE-038). Every statement below was re-checked on that date.

Current reports: [Week 5 matching](../docs/qa/execution-2026-12-03-week5-matching.md), [Week 6 regression](../docs/qa/execution-2026-12-03-week6-regression.md) and the [feature-freeze baseline](../docs/qa/feature-freeze-baseline-2026-12-03.md). Earlier reports remain as history: [Week 4](../docs/qa/execution-2026-11-23-week4.md) and [Week 1–3 integrated](../docs/qa/execution-2026-11-16-integrated.md).

## What is here

| Path | Contents |
|---|---|
| `backend/test_controls.py` | Session expiry, deactivation, session-key rotation, audit-trigger raw SQL (PostgreSQL only) |
| `backend/test_week4_workflows.py` | M4/M5 boundaries, workflow transitions, role denials |
| `backend/test_week5_matching.py` | Matching: false, missed, missing, manipulated, tampered, failure (D-26), explainability, human decision |
| `backend/test_week6_regression.py` | Priority-journey regression, permissions, audit, dashboard, validation, defect retests, ISSUE-043/029 checks |
| `tests/*.spec.ts` | Playwright browser and API cases (52) |
| `seeded/*.spec.ts` | Browser tests for a stack loaded with `seed_demo`: list, dashboard and audit checks, and `journey.spec.ts`, the full journey through the screens. Run `npx playwright test -c seeded.config.ts` with `E2E_BASE_URL`, `E2E_BACKEND=1` and the three demo accounts. They create records, so use a throwaway stack |
| `scripts/week5-6-qa.py` | Backend, engine and QA suites on SQLite or a disposable PostgreSQL (`--postgres`) |
| `scripts/local-qa.py` | Full disposable stack: PostgreSQL 17 + pgvector, Django and Next.js on loopback, then Playwright |
| `scripts/week4-qa.py` | Week 4 runner (historical) |

Frontend QA tests sit beside the pages they test: `frontend/src/app/(workspace)/*.qa.test.tsx`.

## Backend and engine suites (no live stack)

Create a Python 3.12 virtual environment and install the repository's own pins: `backend/requirements-dev.txt`, `database/requirements.txt` and `backend/ai_matching/requirements-dev.txt`. From the repository root:

```powershell
<venv>/Scripts/python.exe e2e/scripts/week5-6-qa.py
$env:DATABASE_URL = "<disposable synthetic PostgreSQL URL with CREATEDB>"; <venv>/Scripts/python.exe e2e/scripts/week5-6-qa.py --postgres
```

The runner disables dotenv, generates the signing key in memory, and explicitly selects SQLite or an isolated PostgreSQL server. It runs `pytest apps` with `backend/pytest.ini` collecting Django-style `tests.py` files (NEW-10). See the [current retest](../docs/qa/retest-2026-12-11.md). Raw logs and JUnit go to the ignored `.cache/qa-week5-6/<timestamp>/`.

Genuine product failures give a nonzero exit. They stay ordinary failing assertions, linked to a defect in [defects.md](../docs/qa/defects.md); none are skipped or marked xfail. "Blocked" cases name the missing contract or decision.

## Full stack and Playwright

```powershell
cd e2e; npm ci; npm run test:config; npm run test:list
$env:PLAYWRIGHT_BROWSERS_PATH = "<repo>/.cache/qa-browsers"; node node_modules/playwright/cli.js install chromium
cd ..; <venv>/Scripts/python.exe e2e/scripts/local-qa.py --evidence-dir .cache/qa-evidence/<new folder>
```

Frontend `npm ci` works from the committed lockfile (re-checked 3 Dec; the earlier tinypool lock blocker QA-B04 no longer reproduces). `local-qa.py` needs Docker Desktop's `desktop-linux` context. It runs only on the assigned QA branches listed in the script and needs loopback ports 55439, 58001 and 53001 free. It refuses to reuse an existing QA Compose project or evidence folder.

It starts `docker-compose.qa.yml` with tmpfs data and generates role credentials in memory, never in files. It then runs the backend, database and frontend checks, builds and starts the production frontend, and runs Playwright through the Next.js proxy. Finally it stops only its own services. Use `--phase browser-retest` for auth and workspace specs against an already built frontend.

To run against an already running isolated synthetic stack instead, set these through the shell or CI secrets, never tracked files:

| Variable | Value |
|---|---|
| `E2E_BASE_URL` | Next.js origin, e.g. `http://127.0.0.1:3000` |
| `E2E_BACKEND` | `1` enables API tests |
| `E2E_API_ONLY` | `1` runs API specs without frontend startup or browsers (requires backend mode) |
| `E2E_ANALYST_EMAIL` / `_PASSWORD`, `E2E_REVIEWER_…`, `E2E_ADMIN_…` | Active, verified synthetic role accounts |

Then run `npm run preflight` and `npm test`. Without `E2E_BASE_URL`, Playwright builds and starts `../frontend` itself. Discovery (`npm run test:list`) needs neither the application nor browsers, and is not pass evidence.

Each role signs in with CSRF in its own request context. Tests use unique names and archive their own suppliers. Products under archived suppliers remain, so dispose of the test database afterwards. Role assertions check the current **UNAPPROVED** three-role policy (D-09, D-22), not business approval. API traces are off so no credentials or cookies are retained. Reports go to the ignored `playwright-report/` and `test-results/`.

## Latest results (3 December 2026)

- Playwright through the Next.js proxy on the disposable stack: **52 passed / 0 failed**. This includes QA-001 (all eight workspace routes redirect anonymous users) and QA-006 (unknown `/api/` path returns JSON 404).
- Backend, engine and frontend numbers: see the [Week 6 report](../docs/qa/execution-2026-12-03-week6-regression.md#execution).

One restricted security case and its evidence are kept privately and are not part of the public suite.
