# InChi Pilot Gateway

A private internal web application for authorised users at **BNCS Biz N Consumer Solutions Pte Ltd**. It helps them register Indian suppliers and products, assess their **China readiness**, capture defined **Chinese buyer requirements**, run **explainable, deterministic matching**, and record a **human decision** with a complete audit history.

> **Supervised, non-production pilot (v0.1).** Built by eight interns; the approved programme ran from 26 Oct to 18 Dec 2026 (D-19). BNCS allows completion and handover until 3 January 2027 (D-30). Synthetic data only. AI only advises; a person makes every material decision. Not a marketplace, certification service, customs system or transaction platform.

> [!WARNING]
> **Local use only.** This is a non-production pilot with synthetic data. Example passwords are published in the setup guide. Keep the stack bound to `127.0.0.1` (the default). Open issues by owner: [ISSUES.md](ISSUES.md).

---

## Quick start

You need **Git** and **Docker with Compose v2**. Full beginner guide, native setup and troubleshooting: **[docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)**.

```bash
git clone https://github.com/aryanghai12/InChi-Pilot-Gateway.git
cd InChi-Pilot-Gateway
cp .env.example .env
#   edit .env: set POSTGRES_PASSWORD (letters, digits, - and _ only), DJANGO_SECRET_KEY,
#   MATCHING_INTERNAL_TOKEN (a long random value),
#   and INITIAL_ADMIN_EMAIL + INITIAL_ADMIN_PASSWORD to create the first administrator
docker compose up --build -d
docker compose ps        # wait until all four services show "healthy"
```

Open **http://localhost:3000** and sign in with the administrator you configured.

| Address (all through port 3000) | What |
|---|---|
| http://localhost:3000 | Workspace |
| http://localhost:3000/admin/ | Django admin (user roles) |
| http://localhost:3000/api/docs/ | Swagger UI for the API |
| http://localhost:3000/api/v1/health/ | Backend health |

Stop with `docker compose down`. Reset all data with `docker compose down -v`.

---

## Current status

Position on **2 January 2027**, `main` at `b1220f8` plus PRs #219, #220 and #222 to #224: the matching journey is built end to end and passes automated tests on the full Compose stack ([audit](docs/governance/AUDIT_2027-01-02.md)), but **no person has demonstrated it yet, UAT has not run, and BNCS has not accepted the MVP**. BNCS classifies it as a partial, supervised, non-production technical prototype.

- **BNCS response, 30 Dec** ([record](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)): the last decision request is answered. BNCS approved the acceptance wording, the match-run model, the readiness checks and the reason codes, and wants one handover by **3 January 2027**. **Final direction, 31 Dec** ([record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md)): the attribute dictionary (APR-14) is conditionally approved, but not active. The earlier approvals are in the [23 December record](docs/governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md).
- **Built since then:** everything BNCS decided on 30 and 31 December: checks before Ready for Matching, version history, laboratory report age and lot, reason codes, and a current evaluation before Accept.
- **Demonstration scope:** Agriculture & Food only (`AGRICULTURE_FOOD`), with cumin seeds and black pepper.
- **Main limitation:** the four approved product attributes are built but switched off until BNCS activates them. Until then every product specification comes out as Unknown, and a live run cannot produce an *Eligible* result.
- **What happens next:** the [closure sequence](docs/governance/INTEGRATION_PLAN.md#8-closure-sequence-after-18-december-2026) and [what each member does next](docs/governance/INTEGRATION_PLAN.md#9-what-each-member-does-next), and the [final status list](docs/governance/handover-index.md#final-status-list) for BNCS. Open issues by owner: [ISSUES.md](ISSUES.md).

| Module | What it covers | State on 2 Jan 2027 |
|---|---|---|
| **M1** Access | Session login, CSRF, 401/403 semantics, three roles, backend permission policy, Django admin for users | **Live.** Five failed logins a minute, counted across all workers, then 429 (TD-04). Three roles and the permission matrix are approved (D-22, D-09). |
| **M2–M3** Registry | Suppliers and products, evidence metadata, optimistic concurrency | **Live.** Product type and price unit stored; evidence needs exactly one parent; a Reviewer can confirm an evidence failure for one requirement. Approved unit, country and category codes; older values are flagged. A certificate is an evidence item linked to its product. Every change keeps the earlier version. Evidence can hold a laboratory test date and lot. |
| **M4** China readiness | Baseline v2.2 questionnaire CR-01–CR-18, submission gate, workflow, three categorical outcomes, nine evidence conditions | **Live.** Questions served verbatim; locked after submission. Evidence is linked by record ID. Ready for Matching is refused while CR-05 is blank or the evidence of CR-14 has an open problem (APR-47). Waits for BNCS: a list of mandatory documents per product (NEW-49). |
| **M5** Buyer requirements | Draft → Ready for Matching → Closed, completeness gate, mandatory vs preferred criteria | **Live.** The Ready gate checks category, product type and evidence setting (PRs #138, #160, #183). Every edit saves a version. An edit that breaks the gate is saved as Draft. Criteria are checked on save. |
| **M6** Matching | Baseline v2.2 deterministic rules engine, candidate prefilter, stored runs, authorised retry | **Live on `main`** (contract `0.8.0`, rules `v2.2-rules-r8`), with product type as an exact-match gate. Django authenticates to the engine with a shared token (TD-13). No AI influence, weights or scores. Each finding has a reason, and a code where BNCS defined one. Waits for BNCS: activation of the attributes (APR-14). |
| **M7** Disposition | ACCEPT_FOR_FOLLOW_UP / HOLD_FOR_INFORMATION / REJECT, with reason | **Live on `main`**, Reviewer only (PRs #151, #153, #155). Accept needs an Eligible result from a run that is still current. Not yet demonstrated. |
| **M8** Opportunities | Opportunity pipeline | **Not built.** Phase 2 (D-24, approved 23 Dec). A screen exists, but it has no API behind it and must not be presented as working. |
| **M9** Dashboard | v2.2 SCR-01 counts and work queue | **Live.** Readiness status counts each product once, by its latest review. Earlier outcomes are in a separate section (PRs #189, #193). Archived suppliers and products are left out (APR-49). |
| **M10** Audit | Append-only audit events, DB trigger blocks UPDATE/DELETE | **Live** (PRs #110, #113). |
| **M11** Quality | CI, security scans, Playwright, Compose reference environment | CI runs every backend, engine and QA suite, the OpenAPI drift check, Playwright smoke (PR #121) and backend Ruff (PR #197). `main` requires passing CI, an up-to-date branch and one approval since 26 Dec (NEW-41). |

**Gates** (BNCS, 23 Dec). Gate 1: **Passed**. Gate 2: **Not Passed**. Gate 3: **Not Declared**. Gate 4: **Not Passed**. Gate 5: **Not accepted as a completed MVP**. See the [gate register](docs/governance/REGISTERS.md#7-gate-register).

**Decisions pending now:** see the [escalation list](docs/governance/REGISTERS.md#13-pending-decisions--escalation-list).

---

## The problem and the journey

BNCS needs one structured, traceable place to answer: *which Indian suppliers and products could credibly meet a defined Chinese buyer requirement, why, and what is still missing?* The pilot tests whether a controlled internal tool makes that assessment consistent, explainable and auditable.

The journey the pilot must demonstrate ([Baseline v2.2 §2.1](docs/source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf)):

1. **Sign in** to a role-aware workspace.
2. **Create a supplier** (Indian business identity, contact, export identifiers).
3. **Add a product** with technical and commercial attributes.
4. **Assess readiness**: answer the 18-question questionnaire and record evidence conditions. A reviewer records *Ready for Matching*, *Information Required* or *Not Currently Eligible*. No numeric score.
5. **Capture buyer demand**: one versioned Chinese buyer requirement, with mandatory criteria kept apart from preferences.
6. **Run matching**: mandatory rules first (any confirmed fail → *Not Eligible*; any unknown → *Information Required*), then preferences shown as "Met X of Y". No hidden weights and no confidence percentage.
7. **Review the explanation**: matches, failures, unknowns, evidence limitations, data age.
8. **Record a disposition**: *Accept for Follow-up*, *Hold for Information* or *Reject for this requirement*, with a reason.
9. **Trace it**: every material action appears in the audit history; a basic dashboard shows current counts.

The build manual also includes an opportunity pipeline after step 8. It is not built and is Phase 2 (D-24, approved by BNCS on 23 Dec 2026).

---

## What the pilot will not do

- No public access, self-registration, or external supplier or buyer accounts.
- No payments, orders, contracts, customs filing, live registry integrations or scraping.
- No factory audits, automatic verification or certification, and no "Verified" badges.
- No autonomous AI decisions, AI scoring or compliance conclusions. No LLM in v0.1 (D-20). No embeddings or semantic similarity (D-11, D-28). Pilot data never leaves the environment.
- No real personal or commercial data, and no production deployment.

---

## Architecture

```
Browser ──► Next.js (frontend, :3000) ──/api/*, /admin/*, /static/*──► Django + DRF (backend, :8000) ──► PostgreSQL 17 + pgvector (db)
                                                                              │
                                                                              └── HTTP ──► FastAPI matching engine (matching, :8001)
```

| Layer | Technology | Notes |
|---|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript, TanStack Query, CSS Modules | Renders and proxies only. No business logic, authorisation or secrets (TD-10). |
| Backend | Python 3.12, Django 5.2 LTS, Django REST Framework, drf-spectacular | The single authority for auth, permissions, validation, workflow and audit. |
| Database | PostgreSQL 17 with pgvector (`pgvector/pgvector:0.8.6-pg17-bookworm`) | Schema owned by Django migrations. |
| Matching engine | FastAPI, Pydantic, uvicorn (`backend/ai_matching/`) | Separate Compose service (TD-11). Deterministic rules only; no embedding library or model (D-11 closed). |
| Tests | pytest + pytest-django, Vitest + React Testing Library, Playwright | |
| Tooling | GitHub Actions, gitleaks, pip-audit, bandit, npm audit | Dependabot removed 23 Nov 2026 (TD-12). |
| Environment | Docker Compose v2: `db`, `matching`, `backend`, `frontend` | The demo and UAT environment (D-16). |

The stack (D-01), including Django instead of the build manual's Spring Boot, is **approved by BNCS** (recorded 30 Nov 2026; [ARCHITECTURE §10](docs/ARCHITECTURE.md#10-build-manual-deviations-and-pending-approvals)).

---

## Repository layout

```
.
├── README.md · AGENTS.md · CLAUDE.md   overview; shared rules and the eight role definitions; AI-agent pointer
├── docker-compose.yml · .env.example   reference environment and its settings template
├── backend/                            Django project + FastAPI engine (one Dockerfile, two targets)
│   ├── config/                         settings, URLs, error handling
│   ├── apps/accounts/                  M1 users, roles, auth, policy.py, create_platform_admin
│   ├── apps/registry/                  M2–M3 suppliers, products, evidence metadata
│   ├── apps/readiness/                 M4 China-readiness assessments (Baseline v2.2)
│   ├── apps/demand/                    M5 buyer requirements
│   ├── apps/matching/                  M6–M7 runs, retry, dispositions; client for the engine
│   ├── apps/audit/                     M10 append-only audit events
│   ├── apps/dashboard/                 M9 dashboard summary
│   ├── apps/opportunities/             M8 (empty shell; Phase 2)
│   └── ai_matching/                    FastAPI matching engine
├── frontend/                           Next.js app (src/app, src/components, src/lib/api)
├── e2e/                                Playwright suite
├── database/                           early data prototype, kept as a project record; not used by the application (TD-14)
├── .github/                            CI and security workflows
└── docs/                               all documentation (map below)
```

Ownership of every path: [ARCHITECTURE.md §4](docs/ARCHITECTURE.md#4-repository-layout-and-ownership).

---

## Tests

| Suite | Command | Latest result (2 Jan 2027, code of PR #224; frontend and Compose: PR #220) |
|---|---|---|
| Backend (Django) | `cd backend && SECRET_KEY=local USE_SQLITE=True REQUIRE_ENGINE_TESTS=1 python -m pytest --ds=config.settings apps` | 643 passed on PostgreSQL |
| Migrations | `cd backend && SECRET_KEY=local USE_SQLITE=True python manage.py makemigrations --check --dry-run` | no changes |
| Matching engine | `cd backend && python -m pytest ai_matching/tests` | 221 passed |
| Frontend | `cd frontend && npm run lint && npm run typecheck && npm test` | clean, clean, 123 passed |
| Lint (backend) | `cd backend && ruff check . && ruff format --check .` | **Clean**; also in CI (PR #197) |
| End-to-end | `cd e2e && npm ci && npm test` (see `e2e/README.md`) | CI runs the smoke set. 53 regular tests passed on native services; the 6 seeded tests, with the full journey, passed on Compose |

Details, PostgreSQL runs and security scans: [IMPLEMENTATION.md §6](docs/IMPLEMENTATION.md#6-running-tests-and-quality-checks).

---

## Documentation map

| If you want to… | Read |
|---|---|
| Set up and run the project | [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) |
| Know the rules and your role (people and AI agents) | [AGENTS.md](AGENTS.md) |
| Know what to build and the acceptance criteria | [docs/MVP_FEATURES.md](docs/MVP_FEATURES.md) and [Baseline v2.2](docs/source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) |
| Know how it is built, who owns what, technical decisions | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| See decisions, risks, issues, dependencies, gates | [docs/governance/REGISTERS.md](docs/governance/REGISTERS.md) |
| See interface contracts and the integration plan | [docs/governance/INTEGRATION_PLAN.md](docs/governance/INTEGRATION_PLAN.md) |
| Use the application | [User guide](docs/product/user-guide.md) (draft) |
| Read the latest BNCS responses | [31 December record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md), [30 December record](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md), [23 December record](docs/governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) and [25 December clarifications](docs/governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md) |
| Read the API contract | [docs/api/](docs/api/README.md) and Swagger at `/api/docs/` |
| Security pack | [docs/security/](docs/security/README.md) |
| QA strategy, traceability, defects | [docs/qa/](docs/qa/README.md) |
| Matching engine design | [docs/ai/](docs/ai/README.md) |
| Data dictionary, migration notes, backup and restore | [docs/data/](docs/data/) |
| Handover packs, runbook, known limitations, Phase 2 backlog, final report (interim) | [docs/governance/handover-index.md](docs/governance/handover-index.md) |
| Weekly progress | [docs/daily-reports/](docs/daily-reports/README.md) |
| Original source documents (PDFs and the BNCS-approved field dictionaries) and precedence | [docs/source-documents/](docs/source-documents/README.md) |

**Which source wins.** Baseline v2.2 (BNCS, 16 Nov 2026) governs readiness, buyer requirements, matching and disposition. The revised ownership and timeline govern people and dates. The build manual governs everything else. Later dated BNCS decisions amend these ([decision records](docs/governance/README.md)); a proposal does not count until BNCS approves it on record.

---

## Team

Roles effective 26 Oct 2026 ([revised ownership PDF](docs/source-documents/InChi_Pilot_User_Delivery%20Ownership%20(revised).pdf)). Approvers above the team: **Mohan Das**, Venture Build Director and Chief Product Officer, is the approver of record (D-25) and the BNCS Programme Sponsor, who gives final acceptance. **Albert** is the Senior Technical Mentor, who advises, and the BNCS UAT Representative (both named 30 Dec 2026).

| Member | Role | Owns | Weekly report |
|---|---|---|---|
| Aryan Ghai | Technical Project Coordinator, Product Operations and Integration Governance | `docs/governance/`, README, AGENTS, IMPLEMENTATION, decision records | [aryan-ghai.md](docs/daily-reports/aryan-ghai.md) |
| Ajendra Nath Tripathi | Cybersecurity and DevSecOps Engineer | `docs/security/`, security CI, secrets baseline | [ajendra-nath-tripathi.md](docs/daily-reports/ajendra-nath-tripathi.md) |
| Adrika T Kumar | Product UX and Commercial Workflow Analyst | `docs/product/`, requirement content of MVP_FEATURES | [adrika-t-kumar.md](docs/daily-reports/adrika-t-kumar.md) |
| Priyanka Singh | Frontend Web and Client-Side Integration Engineer | `frontend/` | [priyanka-singh.md](docs/daily-reports/priyanka-singh.md) |
| Abhishek Kumar | Application Backend and Access-Control Engineer | Django config, views, serializers, permissions; OpenAPI; backend Dockerfile; Compose | [abhishek-kumar.md](docs/daily-reports/abhishek-kumar.md) |
| Vishal Chauhan | Data and Platform Services Engineer | Models, migrations, seed data, queries, `db` service, data docs | [vishal-chauhan.md](docs/daily-reports/vishal-chauhan.md) |
| Alok Tiwari | AI Matching and Data Intelligence Engineer | `backend/ai_matching/`, `backend/apps/matching/` services, `docs/ai/` | [alok-tiwari.md](docs/daily-reports/alok-tiwari.md) |
| Harish Pal | QA and Test Automation Engineer | `e2e/`, `docs/qa/`, test CI jobs | [harish-pal.md](docs/daily-reports/harish-pal.md) |

Contributing: branch `<area>/<short-description>`, one purpose per PR, linked to an `M#-AC#` or `D-xx`, with the PR template in [AGENTS.md §B](AGENTS.md#branches-commits-and-prs). No direct pushes to `main`.
