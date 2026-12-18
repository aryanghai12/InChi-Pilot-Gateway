# InChi Pilot Gateway — QA & Test Automation Pack

**Lead Engineer:** Harish Pal (QA and Test Automation Engineer)  
**Authority & Scope:** [`../../AGENTS.md §C8`](../../AGENTS.md#c8-harish-pal--qa-and-test-automation-engineer), [`../MVP_FEATURES.md M11`](../MVP_FEATURES.md#m11--quality-assurance-security-documentation-and-demonstration-setup)  
**Status:** Active QA Baseline & Traceability — Week 6 feature-freeze baseline (3 Dec 2026)

---

## 1. Overview & Objectives

The QA and Test Automation workstream provides independent verification, test coverage design, requirements-to-test traceability, regression testing, and defect lifecycle management across the InChi Pilot Gateway platform.

Testing spans unit, API contract, integration, access control, and browser-based end-to-end automation.

---

## 2. QA Deliverables Index

| Document / Directory | Description | Status |
|---|---|---|
| **[`test-strategy.md`](test-strategy.md)** | Multi-level test strategy: smoke, functional, negative, API, integration, regression, and audit testing. | Active Baseline |
| **[`traceability.md`](traceability.md)** | Requirements-to-Test Traceability Matrix mapping user journey modules (`M1`–`M10`) to test case IDs and evidence. | Updated for Week 4 |
| **[`defects.md`](defects.md)** | Defect lifecycle ledger tracking discovered defects, severity, repro steps, owners, and closure evidence. | Active Register |
| **[`feature-freeze-baseline-2026-12-03.md`](feature-freeze-baseline-2026-12-03.md)** | Gate 3 defect baseline: release-blocking vs non-blocking items, retests, unverified observations. | Current (3 Dec 2026) |
| **[`execution-2026-12-03-week5-matching.md`](execution-2026-12-03-week5-matching.md)** | Week 5 matching test cases, failure-scenario coverage and findings (executed late, on 3 Dec). | Executed |
| **[`execution-2026-12-03-week6-regression.md`](execution-2026-12-03-week6-regression.md)** | Week 6 feature-set regression suite and defect retest. | Executed |
| **[`execution-2026-11-23-week4.md`](execution-2026-11-23-week4.md)** | Week 4 boundary, workflow and permission execution, with the 30 Nov retest. | Historical |
| **[`execution-2026-11-16-integrated.md`](execution-2026-11-16-integrated.md)** | Integrated test execution log for Week 3/4 baseline covering authentication, registry, and readiness gates. | Verified |
| **[`w1.md`](w1.md)** | Week 1 QA deliverables (moved from `docs/` on 3 Dec 2026, NEW-22). | Historical |
| **[`delivery/`](delivery/)** | QA delivery logs, verification reports, commit metadata, and public issue drafts. | Reference |
| **[`evidence/`](evidence/)** | Automated test run logs, Playwright trace outputs, and terminal execution logs. | Test Artifacts |

---

## 3. Automated Test Suites & Commands

### Backend Tests (pytest & Django Test Runner)
```bash
# Run all backend tests
docker compose exec backend python -m pytest

# Run specific app suites
docker compose exec backend python -m pytest apps/accounts/tests
docker compose exec backend python -m pytest apps/registry/tests
docker compose exec backend python -m pytest apps/readiness/tests
```

### AI Matching Engine Tests (FastAPI / pytest)
```bash
docker compose exec backend python -m pytest ai_matching/tests
```

### Week 5-6 QA runner (isolated; SQLite or disposable PostgreSQL)
```bash
# From the repository root, in a Python 3.12 venv with backend, database and ai_matching dev requirements
python e2e/scripts/week5-6-qa.py              # in-memory SQLite
python e2e/scripts/week5-6-qa.py --postgres   # requires PostgreSQL 17 + pgvector and initdb/pg_ctl on PATH
```
PostgreSQL mode starts and removes a fresh loopback-only cluster with random credentials. Run it as a non-root
user on Linux or macOS (WSL on Windows). It ignores inherited database settings.
The runner uses the same four pytest invocations and working directories as CI.
Redacted console logs, sanitized JUnit statuses and a per-suite summary are kept
under the ignored `.cache/qa-week5-6/<timestamp>/`. The console logs include skip
reasons. Uploaded backend JUnit evidence omits captured output and failure text.
See the [December 11 retest](retest-2026-12-11.md) for historical evidence.

### Frontend Tests (Vitest & TypeScript)
```bash
cd frontend
npm test          # Vitest unit & component suites
npm run typecheck # tsc --noEmit
npm run lint      # ESLint analysis
```

### End-to-End Automation (Playwright)
```bash
# Run cross-browser E2E suite
npx playwright test
```

