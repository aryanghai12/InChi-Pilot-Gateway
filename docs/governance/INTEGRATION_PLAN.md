# InChi Pilot Gateway — Integration Plan and Interface Contracts

| | |
|---|---|
| **Owner** | Aryan Ghai, Technical Project Coordinator |
| **Contract owners** | Abhishek (Django API, IF-01–IF-04, IF-07, IF-08), Priyanka (frontend consumer), Vishal (models, audit storage), Alok (IF-05 engine), Harish (contract tests), Ajendra (security review) |
| **Last updated** | 24 December 2026: PRs #165 and #166 (merged 23 Dec) reflected in IF-02, IF-05, §8 and §9, checked on `main` at `c54f264`; NEW-44 added. Previously 23 December 2026: IF-01 to IF-05 and IF-08 re-checked against `main` at `d3f38d5`; gate outcomes and §8 added from the BNCS response of 23 Dec ([record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)). Previously 14 December 2026: BNCS confirmation of v1.3 applied ([record](BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)); §7 Week 8 sequence added; PRs #126 and #132 (frontend, merged 11 and 13 Dec) reflected. Previously 11 December 2026: BNCS matching-configuration directions applied to IF-04, IF-05 and IF-08 ([record](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)), PR #108 reflected, §6 added. Previously 8 December 2026 (Week 7): IF-03, IF-04, IF-05, IF-06, IF-07 and IF-08 updated after PRs #113, #116 and #118 (merged 8 Dec), checked against source and the test suites; BNCS matching decisions of 8 Dec applied ([record](BNCS_DECISIONS_2026-12-08_MATCHING.md)); §5 Week 7 sequence added. Previously 2 December 2026: IF-06 read API and IF-07 updated after PR #110 (merged 1 Dec), checked against source and the backend test suites. Earlier wiring was verified against the running stack on 21 November 2026 ([audit §1](AUDIT_2026-11-21.md#1-checks-actually-run)); the Compose stack was not re-run. |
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

Wiring status: **Live** = provider, storage and consumer are on `main` and covered by automated tests. **Partial** = provider exists, consumer or storage missing. **Planned** = not built. *Live* does not mean demonstrated: the stack was last checked by hand on 21 Nov, and a live demonstration on the final build is still outstanding (§8).

### IF-01 Authentication and session — Live

- **Endpoints:** `GET /api/v1/auth/csrf/` (sets `csrftoken`), `POST /api/v1/auth/login/` (`email`, `password`; rotates session and CSRF), `POST /api/v1/auth/logout/`, `GET /api/v1/auth/me/`, `/api/v1/auth/users/` (user management, admin only).
- **Errors:** 401 `not_authenticated`; 403 `permission_denied`; 403 `csrf_failed`. All errors use `{code, message, field_errors, correlation_id}`.
- **AUD-01 fixed:** the anonymous `register/`, `verify/` and `verify/status/` routes were removed in PR #83 (merged via #109, 29 Nov 2026) and are absent from the URLconf on 30 Nov. Since PR #118 (8 Dec) authenticated CSRF failures return 403 `csrf_failed` and an admin can reactivate a user (ISSUE-010, ISSUE-011 closed). Login throttling returns 429 `throttled` after five failed attempts a minute. The count is shared by all workers through the database cache (TD-04; PR #108, 9 Dec; PR #150, 19 Dec).

### IF-02 Supplier, product and evidence registry — Live

- `/api/v1/suppliers/` CRUD, `POST {id}/complete/`, `POST {id}/archive/`. States: draft, complete, archived. `version` for optimistic concurrency (409 on conflict).
- `/api/v1/products/` CRUD, linked to a supplier (AC-02).
- `/api/v1/evidence/` evidence metadata only (D-10).
- `product_type_code` (`CUMIN_SEEDS`, `BLACK_PEPPER`), price unit and the evidence subject fields are stored. `POST /api/v1/evidence/{id}/verify/`, `POST {id}/confirm-failure/` and `GET {id}/confirmed-failures/` are Reviewer actions (NEW-28).
- **Open:** legacy code values (NEW-04); the verify API still has a default evidence condition (NEW-37; the screen always sends one since PR #166); a confirmed failure reaches more requirements than BNCS wants (NEW-39). Supplier types stay as built (D-23, APR-04, approved).

### IF-03 China-readiness assessment — Live

- `GET /api/v1/assessments/criteria/` (CR-01–CR-18 definitions).
- `/api/v1/assessments/` CRUD; `GET {id}/submission-gate/`; `POST {id}/submit/`; `POST {id}/request-information/`; `POST {id}/complete-review/` (outcome + reason; reviewer cannot review own submission).
- `/api/v1/assessment-evidence/` evidence conditions per criterion (nine v2.2 codes).
- **Since PR #118 (8 Dec):** `criteria/` serves the 18 v2.2 §6 questions verbatim (checked against Adrika's CR wording sheet); PATCH/PUT only in Draft and Information Required; a changed evidence condition needs `change_reason` and is audited; tests are collected by `pytest apps`. **Open:** evidence references must match on IDs, not on document name (NEW-36). Role checks follow the three roles as built (D-22, approved, APR-01). CR-05 is asked but does not block submission (D-03, APR-07, approved 23 Dec); the screen still has to follow this (NEW-43, open PR #167). `complete-review/` accepts Ready for Matching with CR-05 blank; the review-stage rule is to be defined (NEW-44).

### IF-04 Buyer requirement — Live

- `/api/v1/requirements/` CRUD; `POST {id}/mark-ready/` (completeness gate, AC-11); `POST {id}/close/`. States: draft, ready_for_matching, closed (v2.2 §8.2).
- **Since PR #118 (8 Dec):** a PATCH that changes `requirement_status` returns 400 `invalid_transition` (ISSUE-007 closed); clients use `mark-ready/` and `close/`. The Ready gate requires a product type, a valid category and an accepted evidence setting (NEW-33; PR #138, 18 Dec; PR #160, 22 Dec). **Open:** `declaration_permitted` alone still satisfies the gate and must become a separate Yes or No (NEW-34); legacy codes (NEW-04). Buyer Organisation stays a name field as built, approved (D-23, D-27, APR-04, APR-05).

### IF-05 Django ↔ matching engine — Live

- **Provider:** `GET http://matching:8001/health`, `POST http://matching:8001/match`. Contract version **`0.5.0`**, rules version **`v2.2-rules-r3`** (PR #165, merged 23 Dec; [docs/ai/MATCHING_CONTRACT.md](../ai/MATCHING_CONTRACT.md)). It adds the product-type gate (CRQ-004) and sends no default evidence condition. Previously `0.4.0` / `v2.2-rules-r2` (PRs #130 and #140).
- **Consumer:** `backend/apps/matching/integrations/ai_engine_client.py` with `services/request_builder.py`, `supplier_selector.py`, `result_handler.py` and `matching_service.run_matching()`, which cross-checks the response against the request (#119, #120) and fails the run on any mismatch.
- **BNCS, 8 Dec 2026:** rules-only with no AI influence reconfirmed; semantic similarity not approved. The unapproved module and its settings are removed (NEW-29; PRs #140, #150, #157, #164).
- **BNCS, 11 Dec 2026 ([record](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)):** comparable contradictions may Fail automatically (CFG-02), and only a mandatory-evidence failure needs Reviewer confirmation (NEW-28). The contract carries what each evidence criterion accepts, the price unit and the approved codes (NEW-30, done). Django filters candidates before the call and stores who was left out and why (CFG-05, NEW-31, done).
- **Trust boundary (TD-13):** Django authenticates to the engine with a shared token in `X-Engine-Token`. Built in PRs #180 and #181 (24 Dec); Ajendra's review is outstanding (ISSUE-048).
- **D-21 decided (recorded 30 Nov 2026), engine delivered in PR #116.** The response carries per-criterion Pass / Unknown / Fail, preference Met / Not Met / Unknown, eligibility ELIGIBLE / INFORMATION_REQUIRED / NOT_ELIGIBLE, the rules version, input versions and a deterministic explanation, with **no score or confidence percentage** (v2.2 §9.3, §9.4, AC-18).
- **Failure policy (D-26, M6-AC5):** if the engine cannot complete deterministic rule evaluation, the run is stored as `Failed` with its requirement input version and rules version, an audit event with an error reference is written, the UI shows a safe failure message, and an authorised user may retry. No eligibility result, no rule bypass, no alternative or fallback engine, no disposition. The engine, the Django service, storage and the retry API implement this (PRs #116, #148).

### IF-06 Audit events — Live (write side and read API)

- `apps.audit.services.record_event()` inside the same transaction as the change. Append-only in the app; a database trigger rejects UPDATE and DELETE (TD-03).
- **Read API (PR #110, merged 1 Dec 2026):** `GET /api/v1/audit/events/` and `GET /api/v1/audit/events/{id}/`, read-only, ordered by timestamp then id. Platform Admin sees every event; Analyst and Reviewer see business-record events only (`policy.py` `AUDIT_FULL_VISIBILITY_ROLES`, `BUSINESS_AUDIT_OBJECT_TYPES`, UNAPPROVED, Ajendra to confirm). Tests in `apps/audit/tests/`, run in CI. Consumer guide: `backend/FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md`.
- **Consumer:** the `/audit` and `/reports` pages (SCR-07) are wired to this API in PR #113 (merged 8 Dec).

### IF-07 Dashboard — Live

- **Provider (PR #110):** `GET /api/v1/dashboard/summary/` returns the v2.2 SCR-01 counts (`total_suppliers`, `total_products`, `assessments_needing_review`, `open_requirements`, archived suppliers excluded) and the work queue (record ID, type, state, owner, age, action). Tests in `apps/dashboard/tests/`, run in CI.
- **Consumer:** `dashboard/page.tsx` reads the SCR-01 fields and work queue, shows "—" and an error state on failure, and has no percentages (PR #113; ISSUE-025, NEW-02, AUD-04 closed).

### IF-08 Match run, results and disposition — Live

- **Provider (PRs #148 and #151, merged 19 Dec; #153, merged 20 Dec):** `GET/POST /api/v1/matching/runs/`, `GET runs/{id}/`, `POST runs/{id}/retry/`, `GET/POST /api/v1/matching/dispositions/`, `GET dispositions/{id}/`. All are in `docs/api/openapi.yaml`.
- **Behaviour:** the requirement must be Ready for Matching (AC-12), otherwise no run exists. A run stores its results, the candidates left out with reasons (CFG-05), the evaluation date and the versions used. A failed run keeps its versions and can be retried by an authorised user (D-26). A Reviewer records `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION` or `REJECT` with a mandatory reason (AC-19).
- **Consumer (PR #152, merged 20 Dec; #155, merged 23 Dec):** the `/matching` screens use these endpoints.
- **Opportunities are not part of this interface.** No `/api/v1/opportunities/` endpoint exists; M8 is Phase 2 (D-24, APR-10).

---

## 3. Integration gates

| Gate | Date | Integration content | Status |
|---|---|---|---|
| Gate 1 | 6 Nov | IF-01, IF-02, IF-06 (write), single-origin proxy | **Passed** (BNCS, 23 Dec, APR-29) |
| Gate 2 | 20 Nov | IF-03, IF-04 live; rule baseline (v2.2) available before AI integration | **Not Passed** (BNCS, 23 Dec, APR-30) |
| Gate 3 | 4 Dec | IF-05, IF-07, IF-08 live; audit read API; full journey on seeded synthetic data; feature freeze | **Not Declared** (BNCS, 23 Dec, APR-31). The interfaces reached `main` by 23 Dec, after the gate date |
| Gate 4 | 11 Dec | No critical access-control defect; regression and UAT evidence | **Not Passed** (BNCS, 23 Dec, APR-32). UAT was not run |
| Gate 5 | 18 Dec | Repeatable demo and handover | **Not accepted as a completed MVP** (BNCS, 23 Dec, APR-33) |

These outcomes are final for the original timeline ([record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md), [gate register](REGISTERS.md#7-gate-register)).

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

**Week 6 outcome (recorded 8 Dec 2026).** The Week 6 exit review (priority journey from access through audit review; feature scope freezes) was **not met**. The re-based engine (#116), the matching, opportunity, dashboard and audit screens (#113) and the backend fixes (#118) were reviewed in Week 6 but merged on Mon 8 Dec. No match-run storage, match-run API, disposition API or `seed_demo` exists, so the journey cannot run end to end. The feature freeze is not declared: the decisions it depends on were sent to BNCS and are awaited.

---

## 5. Week 7 integration sequence (8 Dec 2026)

Week 7 (7–11 Dec) is hardening, security validation and UAT, with Gate 4 on Fri 11 Dec. Integration work that is still missing is finished first, because UAT needs the journey. Anything not integrated by Thu 10 Dec goes into the BNCS decision pack for Gate 4 instead of being built after it without approval.

| Day | Item | Owner | Depends on |
|---|---|---|---|
| Mon 8 Dec | Record the BNCS matching decisions (D-04, D-05, D-21, D-26, D-28, D-29); re-audit after #113, #116, #118; request D-29 configuration; chase D-22 to D-25, D-27 | Aryan | — |
| Mon 8 – Tue 9 Dec | Agree the Reviewer-confirmed failure design: how the engine marks a mismatch, the Reviewer confirm action, reason and audit event (NEW-28) | Adrika (wording), Alok, Abhishek, Vishal, Priyanka | D-04 (8 Dec) |
| Mon 8 – Tue 9 Dec | `MatchRun`, `MatchResult`, disposition and failure-reference models in `backend/` | Vishal | DEP-04 |
| Tue 9 – Wed 10 Dec | Match-run API with authorised retry, disposition API, Reviewer fail-confirmation; agree contract `0.3.x` and the PR #113 shapes; regenerate OpenAPI | Abhishek, Alok | Models, NEW-28 |
| Tue 9 Dec | Merge #121 with known failures marked expected; merge #108 and #123 after their review follow-ups | Harish, Ajendra, Vishal | Coordinator reviews of 8 Dec |
| Wed 10 Dec | `seed_demo` in `backend/` (v2.2 §3.2 dataset, D-02 categories) | Vishal | D-02 |
| Wed 10 – Thu 11 Dec | UAT on seeded data with one denied access and one controlled failed run (D-26); regression; defect triage | Harish, Adrika, Aryan | Above |
| Fri 11 Dec | Gate 4: critical issues closed, UAT, regression and residual-risk evidence | Aryan, Ajendra, Harish | — |

---

## 6. After the BNCS directions of 11 December 2026

**Position.** BNCS confirmed that the D-21 and D-26 work can continue now. No match-run storage, match-run API, disposition API or `seed_demo` is on `main` yet, so the §5 items for those are carried forward. The NEW-28 design item in §5 is withdrawn (CFG-02). PRs #108 and #123 merged on 9 Dec; #121 and #126 are open.

The order below follows the dependencies. Dates are agreed at the Week 8 Sprint Start.

| Order | Item | Owner | Depends on |
|---|---|---|---|
| 1 | ~~Get the one or two active demonstration categories named~~ **Done 14 Dec:** Agriculture & Food, cumin seeds and black pepper; the D-02/CRQ-001 approval is on file (NEW-03) | Aryan | BNCS |
| 1 | Issue v1.3 and propose the attribute dictionary (NEW-32) | Adrika, Alok | [Record](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md) §6 for the evidence |
| 1 | Engine rules for CFG-01, 03, 07, 08, 09 and 12; new rules version (NEW-30) | Alok | Contract change agreed with Abhishek |
| 1 | Run, result, failed-run, prefilter-report and disposition models (DEP-04, NEW-31) | Vishal | — |
| 2 | Approved unit, day and country codes and price unit; legacy values flagged (NEW-04) | Vishal, Abhishek, Priyanka | — |
| 2 | Prefilter, match-run API with authorised retry, disposition API, evidence-failure confirmation (NEW-31, IF-08, NEW-28) | Abhishek, Alok | Models |
| 3 | `seed_demo` with the active categories only | Vishal | Category evidence, NEW-04 |
| 4 | Pass, Fail and Unknown tests for each direction; UAT on the matching journey | Harish, Adrika | All above |
| 5 | Set the approved contract version and close the configuration | Alok, Abhishek, Aryan | BNCS confirms v1.3 |

Anything not finished for Gate 5 (Fri 18 Dec) is stated as a limitation in the handover, not presented as working.

---

## 7. Week 8 sequence after the v1.3 confirmation (14 December 2026)

**Position.** BNCS confirmed v1.3 with comments on 14 Dec ([record](BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)). The demonstration is **Agriculture & Food only (`AGRICULTURE_FOOD`), with cumin seeds (`CUMIN_SEEDS`) and black pepper (`BLACK_PEPPER`)**. `main` is at `339a6b4`. The frontend fixes from PR #126 and the Week 7 accessibility work from PR #132 are merged. PR #130 (engine rules r2, contract 0.4.0) is open with changes requested. Not yet on `main`: match-run storage, the match-run API, the disposition API and `seed_demo`. §6 rows 1 (active categories) and 5 (v1.3 confirmation) are done. Gate 5 is **Fri 18 Dec 2026**.

| Order | Item | Owner | Depends on |
|---|---|---|---|
| 1 | Rework PR #130 for v1.3-C1 (product-linked assessment), C3 (missing assurance level gives Unknown, with no default), C4 (inactive category gives exclusion with a reason, not Fail), C5 (versioned Complete→Active mapping) and the `AGRICULTURE_FOOD` code. Then merge (NEW-30, NEW-31) | Alok; reviews by Abhishek, Vishal, Harish, Adrika, Ajendra | DEP-13 wording |
| 1 | Propose the cumin seeds and black pepper dictionary with stable IDs and submit it to BNCS separately (NEW-32, v1.3-C6) | Adrika, Alok | — |
| 1 | Issue the final controlled copy of the configuration request (approval date, reference `CFG-v1.3-CONF-01`, comments) | Adrika, Aryan | — |
| 1 | Run, result, failed-run, prefilter-report and disposition models (DEP-04) | Vishal | — |
| 2 | Ready gate: assurance level required on mandatory evidence criteria; inactive-category requirements blocked (NEW-33) | Abhishek, Priyanka | DEP-13 |
| 2 | Store `AGRICULTURE_FOOD` and the product codes, and flag legacy categories (NEW-04) | Vishal, Abhishek, Priyanka | — |
| 2 | Match-run API with authorised retry, and disposition API (IF-08) | Abhishek | Models |
| 3 | `seed_demo`: Agriculture & Food, cumin seeds and black pepper, plus edge cases (ISSUE-029) | Vishal | NEW-04 |
| 4 | Post-merge regression: PASS, FAIL, UNKNOWN and D-26 failure (v1.3-C8); UAT on the demo journey | Harish, Adrika | PR #130 merged |
| 5 | Closure package: original D-02 approval source, standalone test report, fixed technical documents at the PR #130 merge commit (v1.3-C7) | Aryan | Row 4 |
| 5 | Finalise the rules and contract versions; record configuration closure and implementation acceptance | Alok, Abhishek, Aryan | BNCS approves the dictionary; row 4 |

Until the dictionary is approved and built, every specification criterion is Unknown, so no candidate can be ELIGIBLE. The Gate 5 demo states this as a limitation (RSK-12).

**Status on 17 Dec 2026** ([decision and gate closure record](BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md); `main` at `19e0e7b`):

| Row | Status |
|---|---|
| Rework and merge PR #130 | **Done.** Merged 14 Dec. |
| Finalise rules and contract versions | **Done.** PR #140, merged 17 Dec: `v2.2-rules-r2`, `0.4.0`. |
| Post-merge regression | **Done.** Alok's [`TEST_REPORT_v1.3.md`](../ai/TEST_REPORT_v1.3.md) (16 Dec) and Aryan's re-run on 17 Dec: backend 294 passed / 1 skipped, engine 158 passed. UAT not run. |
| Closure package | Test report on file. The original D-02 approval source is still missing. |
| Dictionary approval | Open. |
| Implementation acceptance | Pending with BNCS. |
| Ready gate (NEW-33), codes (NEW-04), models and APIs (DEP-04, IF-08), `seed_demo` | Open. |

**Decisions reported on 17 Dec (D-22, D-23, D-24, D-27):** approved by BNCS on 23 Dec through request v1.2 ([record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) §4).

**Week 8 outcome (recorded 23 Dec 2026).** By Fri 18 Dec the Ready gate (#138) and `seed_demo` in `backend/` (#141) were merged. The match-run and disposition APIs followed on 19 and 20 Dec (#148, #151, #153) and the final matching screens on 23 Dec (#155). The integrated journey was therefore not available for UAT or the Gate 5 demonstration.

---

## 8. Closure sequence after 18 December 2026

BNCS approved the **sequence only** on 23 Dec (APR-41). It does not extend the programme or close the project: the extension is requested, not confirmed (D-30), so no dates are given here. The 15 conditions, with owner, verifier and state, are in the [23 December record, §5](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md#5-closure-sequence-apr-41-sequence-only).

| Order | Next step | Owner | Depends on |
|---|---|---|---|
| — | Done 23 Dec: request v1.2 corrected and finalised | Aryan | — |
| 1 | Merge PR #143 after independent review | Aryan → Adrika | Review |
| 1 | Require passing CI, an up-to-date branch and one independent approval on `main` (NEW-41) | Aryan → Ajendra | — |
| — | Done 23 Dec: product-type gate merged (PR #165, NEW-38 closed) and Record Condition screen merged (PR #166) | Alok; Priyanka | — |
| 2 | Assurance level, dashboard status per product, evidence references, no default condition (NEW-34 to NEW-37) | Abhishek, Vishal, Priyanka, Alok | — |
| 2 | Remove the `UNAPPROVED` marker (NEW-05); make the readiness screen follow APR-07 (NEW-43, open PR #167) | Abhishek; Priyanka | — |
| 2 | Define how complete answers are ensured before Ready for Matching: backend check or Reviewer procedure (NEW-44) | Adrika; then Abhishek if it is a backend check; Harish tests | — |
| 2 | Limit what a confirmed evidence failure reaches (NEW-39) | Abhishek, Vishal, Alok, Priyanka | — |
| 2 | Engine token (ISSUE-048, TD-13) | Alok, Abhishek → Ajendra | — |
| 3 | Dictionary attributes and laboratory-report validity (NEW-32, NEW-40) | Vishal, Alok, Adrika | BNCS approves the dictionary (APR-14) |
| 4 | Final commit, full regression on PostgreSQL and Compose, live demonstration, UAT | Harish, Adrika | Rows 1 to 3 |
| 5 | Handover packs, attestations, build tag and Final Closure Confirmation | Pack owners, Aryan → BNCS | Row 4 |

---

## 9. What each member does next

Written 23 December 2026 after BNCS approved request v1.2; updated 24 December. Work in order from top to bottom; details and acceptance checks are in [ISSUES.md](../../ISSUES.md). No dates are given, because BNCS has not set the new end date (D-30).

| Member | Build or fix now | Then, for closure |
|---|---|---|
| **Aryan** | Merge PR #143 after an independent review. Set the `main` ruleset (NEW-41). Get from BNCS: extension and end date, Programme Sponsor, dictionary answer, original D-02 approval (NEW-03) | Handover index, runbook, limitations register, Phase 2 backlog and final report. Chase missing weekly reports (NEW-08). Tag `v0.1-pilot`. Obtain the Final Closure Confirmation |
| **Alok** | Finish the handover notes (open PR #168). Do the matching side of assurance level and confirmed failures (NEW-34, NEW-39). Build the engine token with Abhishek (ISSUE-048) | After APR-14: the six attributes and the 90-day rule (NEW-40). Rerun the evaluation pack on the final commit (NEW-42). Technical attestation |
| **Abhishek** | Scope of a confirmed failure (NEW-39), first. Assurance level (NEW-34), dashboard per product (NEW-35), no default condition (NEW-37), `UNAPPROVED` marker (NEW-05). Send the engine token (ISSUE-048) | Criteria validation (ISSUE-046). Ruff clean-up (NEW-19). Update `BACKEND_HANDOVER.md`. Technical attestation |
| **Vishal** | Settle the `database/` project and one requirement schema (ISSUE-042) with version history (ISSUE-008). Evidence linked by four IDs (NEW-36). Units, days, countries, categories (NEW-04). Origin default (ISSUE-030) | After APR-14: test date and lot number (NEW-40). PostgreSQL concurrency, restore and post-restore audit tests. Data dictionary and backup guide for the application database (ISSUE-032). Technical attestation |
| **Priyanka** | CR-05 no longer blocks Submit (NEW-43, open PR #167). Two separate assurance inputs (NEW-34), dashboard labels (NEW-35), evidence picker (NEW-36), confirmed-failure scope (NEW-39). Hide or label `/opportunities` | Live check of the disposition screen. The four npm findings. Structured criteria inputs after APR-14 (ISSUE-046). Week 8 report. Technical attestation |
| **Adrika** | Follow the dictionary answer (APR-14) and correct its 90-day date to the matching evaluation date (NEW-32). Write the matching acceptance wording for BNCS (APR-20, NEW-15). Define the review-stage rule for complete answers (NEW-44) | Create `docs/product/` with the UX pack and user guide (ISSUE-021). Run UAT with Harish. Reports for Weeks 5 to 8 |
| **Harish** | Tests for NEW-34 to NEW-37, NEW-39, NEW-43 and NEW-44, with separate expectations for submission and for readiness approval. Replace the skipped matching and disposition tests | Ruff in CI after NEW-19 (ISSUE-045). Full regression on the final commit with PostgreSQL and Compose. Live journey and UAT record. Demo script, QA report and attestation |
| **Ajendra** | Verify the removed embedding settings (PR #164), the npm findings and the `main` ruleset. Update the access matrix to the approved three roles | Review the engine token and NEW-39. Check the PostgreSQL restore results. Final scans, risk statement and security attestation |
