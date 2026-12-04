# InChi Pilot Gateway — Integration Plan and Interface Contracts

| | |
|---|---|
| **Owner** | Aryan Ghai, Technical Project Coordinator |
| **Contract owners** | Abhishek (Django API, IF-01–IF-04, IF-07, IF-08), Priyanka (frontend consumer), Vishal (models, audit storage), Alok (IF-05 engine), Harish (contract tests), Ajendra (security review) |
| **Last updated** | 2 December 2026: IF-06 read API and IF-07 updated after PR #110 (merged 1 Dec), checked against source and the backend test suites. Earlier wiring was verified against the running stack on 21 November 2026 ([audit §1](AUDIT_2026-11-21.md#1-checks-actually-run)); the Compose stack was not re-run. |
| **Rule** | A contract changes only with its consumer's agreement, is versioned or backward-compatible, and the OpenAPI file is regenerated in the same PR (AGENTS.md §B rule 4). |

---

## 1. Components

| Component | Path | Runtime (Compose service) | Owner |
|---|---|---|---|
| Frontend | `frontend/` | `frontend`, Next.js standalone, the only public entry point (`http://localhost:3000`) | Priyanka |
| Application API | `backend/config/`, `backend/apps/*` (views, serializers, permissions, URLs) | `backend`, Django + DRF under gunicorn, internal port 8000 | Abhishek |
| Data layer | `backend/apps/*/models.py`, `migrations/` | `db`, PostgreSQL 17 + pgvector image | Vishal |
| Matching integration | `backend/apps/matching/` (services, client, schemas, tests) | Runs inside `backend` | Alok |
| Matching engine | `backend/ai_matching/` | `matching`, FastAPI under uvicorn, internal port 8001 (TD-11) | Alok |

```
Browser ──► Next.js (frontend:3000) ──rewrites /api/*, /admin/*, /static/*──► Django (backend:8000) ──ORM──► PostgreSQL (db:5432)
                                                                                   │
                                                                                   └─HTTP JSON (IF-05)──► FastAPI engine (matching:8001)
```

The browser never talks to Django or the engine directly. The engine never touches the database (TD-02).

---

## 2. Contracts

Wiring status: **Live** = verified on 21 Nov through the Next.js origin. **Partial** = provider exists, consumer or storage missing. **Planned** = not built.

### IF-01 Authentication and session — Live

- **Endpoints:** `GET /api/v1/auth/csrf/` (sets `csrftoken`), `POST /api/v1/auth/login/` (`email`, `password`; rotates session and CSRF), `POST /api/v1/auth/logout/`, `GET /api/v1/auth/me/`, `/api/v1/auth/users/` (user management, admin only).
- **Errors:** 401 `not_authenticated`; 403 `permission_denied`; 403 `csrf_failed`. All errors use `{code, message, field_errors, correlation_id}`.
- **AUD-01 fixed:** the anonymous `register/`, `verify/` and `verify/status/` routes were removed in PR #83 (merged via #109, 29 Nov 2026) and are absent from the URLconf on 30 Nov. Open on this contract: authenticated CSRF failures still return `permission_denied` instead of `csrf_failed` (ISSUE-011), and reactivation is denied (ISSUE-010).

### IF-02 Supplier, product and evidence registry — Live

- `/api/v1/suppliers/` CRUD, `POST {id}/complete/`, `POST {id}/archive/`. States: draft, complete, archived. `version` for optimistic concurrency (409 on conflict).
- `/api/v1/products/` CRUD, linked to a supplier (AC-02).
- `/api/v1/evidence/` evidence metadata only (D-10).
- **To align:** controlled values (category, supplier type, units, capacity period) under D-23.

### IF-03 China-readiness assessment — Live; missing from committed OpenAPI

- `GET /api/v1/assessments/criteria/` (CR-01–CR-18 definitions).
- `/api/v1/assessments/` CRUD; `GET {id}/submission-gate/`; `POST {id}/submit/`; `POST {id}/request-information/`; `POST {id}/complete-review/` (outcome + reason; reviewer cannot review own submission).
- `/api/v1/assessment-evidence/` evidence conditions per criterion (nine v2.2 codes).
- **Gaps:** 16 backend tests exist in `apps/readiness/tests.py` but are not collected by default or run in CI (NEW-10); the question text served by `criteria/` does not match v2.2 §6 apart from CR-03, CR-04, CR-18 and part of CR-01 (NEW-23); a reviewed assessment can still be edited by PATCH (NEW-24); evidence-condition edits are not audited (NEW-25); role checks to align under D-22. Paths are in `docs/api/openapi.yaml` since PR #110 (AUD-06 closed).

### IF-04 Buyer requirement — Live

- `/api/v1/requirements/` CRUD; `POST {id}/mark-ready/` (completeness gate, AC-11); `POST {id}/close/`. States: draft, ready_for_matching, closed (v2.2 §8.2).
- **Gaps:** backend tests exist in `apps/demand/tests.py` but are not collected by default (NEW-10); status still writable by PATCH (ISSUE-007); Buyer Organisation entity and v2.2 category codes (D-23); requirement version history for match inputs (AC-18).

### IF-05 Django ↔ matching engine — Partial

- **Provider:** `GET http://matching:8001/health`, `POST http://matching:8001/match`. Contract version `0.2.0-proposed` ([docs/ai/MATCHING_CONTRACT.md](../ai/MATCHING_CONTRACT.md)).
- **Consumer:** `backend/apps/matching/integrations/ai_engine_client.py` with `services/request_builder.py`, `supplier_selector.py` and `result_handler.py`; 62 Django-side tests pass.
- **Missing:** no Django API to trigger a run, no `MatchRun`/`MatchResult` storage, no URL route.
- **D-21 decided (recorded 30 Nov 2026): v2.2 deterministic rules engine.** The response must carry per-criterion Pass / Unknown / Fail, preference Met / Not Met / Unknown, eligibility ELIGIBLE / INFORMATION_REQUIRED / NOT_ELIGIBLE, the rules version, input versions and a deterministic explanation, with **no score or confidence percentage** (v2.2 §9.3, §9.4, AC-18).
- **Failure policy (D-26, M6-AC5):** if the engine cannot complete deterministic rule evaluation, the run is stored as `Failed` with its requirement input version and rules version, an audit event with an error reference is written, the UI shows a safe failure message, and an authorised user may retry. No eligibility result, no rule bypass, no alternative or fallback engine, no disposition. The engine must return an error, never partial results; the contract version is bumped when this is added.

### IF-06 Audit events — Live (write side and read API)

- `apps.audit.services.record_event()` inside the same transaction as the change. Append-only in the app; a database trigger rejects UPDATE and DELETE (TD-03).
- **Read API (PR #110, merged 1 Dec 2026):** `GET /api/v1/audit/events/` and `GET /api/v1/audit/events/{id}/`, read-only, ordered by timestamp then id. Platform Admin sees every event; Analyst and Reviewer see business-record events only (`policy.py` `AUDIT_FULL_VISIBILITY_ROLES`, `BUSINESS_AUDIT_OBJECT_TYPES`, UNAPPROVED, Ajendra to confirm). Tests in `apps/audit/tests/`, run in CI. Consumer guide: `backend/FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md`.
- **Open:** the `/audit` page (SCR-07) still needs to be wired to this API (Priyanka).

### IF-07 Dashboard — Live (API); frontend not yet aligned

- **Provider (PR #110):** `GET /api/v1/dashboard/summary/` returns the v2.2 SCR-01 counts (`total_suppliers`, `total_products`, `assessments_needing_review`, `open_requirements`, archived suppliers excluded) and the work queue (record ID, type, state, owner, age, action). Tests in `apps/dashboard/tests/`, run in CI.
- **Open:** `dashboard/page.tsx` still reads `average_readiness` and counts page 1 of suppliers and products; it must switch to the SCR-01 fields and must not show readiness percentages or match scores (ISSUE-025, NEW-02, AUD-04).

### IF-08 Match run, results and disposition — Planned

- Run a match for one requirement (gate: requirement must be Ready for Matching, AC-12), list runs and results (SCR-05), open one result (SCR-06), record a disposition `ACCEPT_FOR_FOLLOW_UP` / `HOLD_FOR_INFORMATION` / `REJECT` with a mandatory reason (AC-19), and mark earlier dispositions `Superseded` when inputs change (AC-21).

---

## 3. Integration gates

| Gate | Date | Integration content | Status |
|---|---|---|---|
| Gate 1 | 6 Nov | IF-01, IF-02, IF-06 (write), single-origin proxy | Demonstrated; gate record to be added |
| Gate 2 | 20 Nov | IF-03, IF-04 live; rule baseline (v2.2) available before AI integration | Review held; **outcome not recorded**. Since then: D-21 and D-26 decided, AUD-01 fixed; D-22 to D-25 open |
| Gate 3 | 4 Dec | IF-05, IF-07, IF-08 live; audit read API; full journey on seeded synthetic data; feature freeze | Scheduled; **at risk**. IF-07 and the audit read API are live since PR #110 (1 Dec); no IF-05 Django API or IF-08 yet (2 Dec) |
| Gate 4 | 11 Dec | No critical access-control defect; regression and UAT evidence | Scheduled |
| Gate 5 | 18 Dec | Repeatable demo and handover | Scheduled |

---

## 4. Week 6 integration sequence (replanned 30 Nov 2026)

**Week 5 outcome.** The Week 5 exit review (explainable candidates and a human decision end-to-end) was not met: D-21 was not recorded until 30 Nov, and no match-run, disposition, dashboard or audit-history API exists. Merged in Week 5: the governance audit (#107), landing-page copy aligned to v2.2 (#78), `database/` indexes (#80); the backend security and readiness fixes (#83–#87, #101, #104) merged on Sun 29 Nov via #109. The Week 5 items below are replanned into Week 6. If an item misses its day, it slips into the feature-freeze decision pack for BNCS rather than being built after the freeze without approval (build manual §11 rule 10).

| Day | Item | Owner | Depends on |
|---|---|---|---|
| Mon 30 Nov | Record D-01, D-02 (final categories), D-19, D-21 and D-26; re-audit and per-member [ISSUES.md](../../ISSUES.md); brief Alok on M6-AC5 | Aryan | — |
| Mon 30 Nov – Tue 1 Dec | Engine contract v0.3: v2.2 §9.2 rule sequence, §9.3 results, Met X of Y, D-26 error behaviour; semantic path off | Alok, agreed with Abhishek | D-21, D-26 |
| Mon 30 Nov – Tue 1 Dec | `MatchRun`, `MatchResult`, disposition models in `backend/` with input version, rules version and error reference | Vishal | D-21, D-26, D-02 (categories) |
| Tue 1 – Wed 2 Dec | Match orchestration, disposition API and authorised retry (IF-08); OpenAPI regenerated into `docs/api/` | Abhishek, Alok | DEP-04, DEP-05 |
| Tue 1 – Wed 2 Dec | `seed_demo` in `backend/` with the v2.2 §3.2 dataset, products and categories from the BNCS-approved shortlist (D-02) | Vishal | D-02 |
| Wed 2 – Thu 3 Dec | SCR-05 and SCR-06 screens (results, explanation, failure message, retry); SCR-01 dashboard without percentages | Priyanka | IF-08, IF-07 |
| ~~Wed 2 – Thu 3 Dec~~ Done 1 Dec | Dashboard and audit read APIs (IF-07, IF-06 read): **delivered early in PR #110**. Opportunity API only if D-24 keeps M8 | Abhishek, Vishal | D-24 |
| Thu 3 Dec | Full-journey E2E on seeded data (AC-25), including one failed run (D-26) and one denied access | Harish | DEP-07 |
| Fri 4 Dec | Gate 3, feature-freeze decision pack | Aryan | — |
