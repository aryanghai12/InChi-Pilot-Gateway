# InChi Pilot Gateway — Integration Plan and Interface Contracts

| | |
|---|---|
| **Owner** | Aryan Ghai, Technical Project Coordinator |
| **Contract owners** | Abhishek (Django API, IF-01–IF-04, IF-07, IF-08), Priyanka (frontend consumer), Vishal (models, audit storage), Alok (IF-05 engine), Harish (contract tests), Ajendra (security review) |
| **Last updated** | 2 January 2027: interfaces, §8 and §9 updated for `main` at `b1220f8` and PR #220. Before that, 30 December 2026: IF-02 to IF-05, IF-07, IF-08, §8 and §9 updated for `main` at `296d2a2` and the BNCS response ([30 Dec record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)). Previously 26 December 2026: §8 to §10 updated for `main` at `6a9f4a4` (PRs #192, #196, #197, #198), the ruleset change, and Adrika's evidence list and confirmation; IF-02 to IF-04 aligned with the latest decisions after Adrika's review of PR #184. Previously 25 December 2026: IF-02 to IF-05, IF-07, §8 and §9 checked on `main` at `14980b1` (PRs #188 to #191 and #193 included); §10 added. Previously 24 December 2026: PRs #165 and #166 (merged 23 Dec) reflected in IF-02, IF-05, §8 and §9, checked on `main` at `c54f264`; NEW-44 added. Previously 23 December 2026: IF-01 to IF-05 and IF-08 re-checked against `main` at `d3f38d5`; gate outcomes and §8 added from the BNCS response of 23 Dec ([record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)). Previously 14 December 2026: BNCS confirmation of v1.3 applied ([record](BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)); §7 Week 8 sequence added; PRs #126 and #132 (frontend, merged 11 and 13 Dec) reflected. Previously 11 December 2026: BNCS matching-configuration directions applied to IF-04, IF-05 and IF-08 ([record](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)), PR #108 reflected, §6 added. Previously 8 December 2026 (Week 7): IF-03, IF-04, IF-05, IF-06, IF-07 and IF-08 updated after PRs #113, #116 and #118 (merged 8 Dec), checked against source and the test suites; BNCS matching decisions of 8 Dec applied ([record](BNCS_DECISIONS_2026-12-08_MATCHING.md)); §5 Week 7 sequence added. Previously 2 December 2026: IF-06 read API and IF-07 updated after PR #110 (merged 1 Dec), checked against source and the backend test suites. Earlier wiring was verified against the running stack on 21 November 2026 ([audit §1](AUDIT_2026-11-21.md#1-checks-actually-run)); the Compose stack was not re-run. |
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
- `product_type_code` (`CUMIN_SEEDS`, `BLACK_PEPPER`), price unit and the evidence subject fields are stored. `POST /api/v1/evidence/{id}/verify/` is for an Analyst or Administrator (NEW-27, APR-02). `POST {id}/confirm-failure/` is for a Reviewer only, and every role can read `GET {id}/confirmed-failures/` (NEW-28).
- **Since 25 Dec:** `verify/` refuses a call without a condition (PR #179). `confirm-failure/` needs `requirement_id`, and the failure applies to that requirement only (PRs #182, #178). Approved units, countries and categories are stored and offered; older values are flagged (PRs #173, #178). **Since 31 Dec (PR #204):** the database stores the test date, the tested lot and append-only supplier and product versions. **Since PR #214 (1 Jan):** the evidence API has `test_date` and `lot_number`, `confirm-failure/` copies the lot, and every change of a supplier or product writes a version. **PR #220:** `GET /api/v1/dictionary-attributes/` and `declared_attributes` on products, refused while the dictionary is switched off (NEW-54). Supplier types stay as built (D-23, APR-04, approved).

### IF-03 China-readiness assessment — Live

- `GET /api/v1/assessments/criteria/` (CR-01–CR-18 definitions).
- `/api/v1/assessments/` CRUD; `GET {id}/submission-gate/`; `POST {id}/submit/`; `POST {id}/start-review/`; `POST {id}/request-information/`; `POST {id}/complete-review/` (outcome + reason; reviewer cannot review own submission).
- `/api/v1/assessment-evidence/` evidence conditions per criterion (nine v2.2 codes).
- **Since PR #118 (8 Dec):** `criteria/` serves the 18 v2.2 §6 questions verbatim (checked against Adrika's CR wording sheet); PATCH/PUT only in Draft and Information Required; a changed evidence condition needs `change_reason` and is audited; tests are collected by `pytest apps`. Evidence is linked by four IDs, and the screen picks a stored record (PRs #182, #178). Role checks follow the three roles as built (D-22, approved, APR-01). CR-05 is asked but does not block submission (D-03, APR-07, approved 23 Dec); the screen follows this since PR #167. **Evidence requirements per criterion: clarified.** The [list](EVIDENCE_REQUIREMENTS_NEW-45_2026-12-26.md) for CR-01 to CR-18 is complete and confirmed by Adrika (NEW-45, closed 26 Dec). It changes nothing in the interface. **Since PR #202 (APR-47):** `complete-review/` refuses `READY_FOR_MATCHING` while CR-05 is blank (NEW-44), and for missing, expired or unresolved disputed evidence linked to CR-14 (NEW-49). The answer is 400 with the field name. Submission and Information Required stay possible. A list of mandatory documents per product waits for BNCS.

### IF-04 Buyer requirement — Live

- `/api/v1/requirements/` CRUD; `POST {id}/mark-ready/` (completeness gate, AC-11); `POST {id}/close/`. States: draft, ready_for_matching, closed (v2.2 §8.2).
- **Since PR #118 (8 Dec):** a PATCH that changes `requirement_status` returns 400 `invalid_transition` (ISSUE-007 closed); clients use `mark-ready/` and `close/`. The Ready gate requires a product type, a valid category and an accepted evidence setting (NEW-33; PR #138, 18 Dec; PR #160, 22 Dec). Since PR #183 every mandatory evidence entry needs a level and a separate Yes or No. Every edit saves a version, and a material edit returns a Ready requirement to Draft (PR #174). **An edit that breaks the Ready gate (NEW-46, built in PR #202):** the edit is saved, the requirement returns to Draft, the previous version is kept, the audit event records user, time and status change, and matching stays blocked until the gate passes again. **PR #220 (ISSUE-046):** a criterion that the engine cannot read is refused with 400, on save and at the Ready gate. **PR #224** extends this to the contents of `value` (units, numbers, currency, basis, codes), repeated keys, a preference that repeats a preferred document, and the engine's size limits. Buyer Organisation stays a name field as built, approved (D-23, D-27, APR-04, APR-05).

### IF-05 Django ↔ matching engine — Live

- **Provider:** `GET http://matching:8001/health`, `POST http://matching:8001/match`. Contract version **`0.8.0`**, rules version **`v2.2-rules-r8`** ([docs/ai/MATCHING_CONTRACT.md](../ai/MATCHING_CONTRACT.md)): the four dictionary attributes, switched off (NEW-54, PR #212). `0.7.0` / r7 added the laboratory report rule (NEW-40, PR #210), and `0.6.0` / r6 a reason code on each mandatory finding (NEW-51, PR #206). Before it, contract `0.5.0`: r3 added the product-type gate (CRQ-004; PR #165, 23 Dec), r4 the APR-43 evidence rule (PR #185, 25 Dec) and r5 the separate assurance level (PR #186, 25 Dec). Previously `0.4.0` / `v2.2-rules-r2` (PRs #130 and #140).
- **Consumer:** `backend/apps/matching/integrations/ai_engine_client.py` with `services/request_builder.py`, `supplier_selector.py`, `result_handler.py` and `matching_service.run_matching()`, which cross-checks the response against the request (#119, #120) and fails the run on any mismatch.
- **BNCS, 8 Dec 2026:** rules-only with no AI influence reconfirmed; semantic similarity not approved. The unapproved module and its settings are removed (NEW-29; PRs #140, #150, #157, #164).
- **BNCS, 11 Dec 2026 ([record](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)):** comparable contradictions may Fail automatically (CFG-02), and only a mandatory-evidence failure needs Reviewer confirmation (NEW-28). The contract carries what each evidence criterion accepts, the price unit and the approved codes (NEW-30, done). Django filters candidates before the call and stores who was left out and why (CFG-05, NEW-31, done).
- **Trust boundary (TD-13):** Django authenticates to the engine with a shared token in `X-Engine-Token`. Built in PRs #180 and #181 (merged 25 Dec). Reviewed by Ajendra on 25 Dec: it meets every TD-13 condition.
- **D-21 decided (recorded 30 Nov 2026), engine delivered in PR #116.** The response carries per-criterion Pass / Unknown / Fail, preference Met / Not Met / Unknown, eligibility ELIGIBLE / INFORMATION_REQUIRED / NOT_ELIGIBLE, the rules version, input versions and a deterministic explanation, with **no score or confidence percentage** (v2.2 §9.3, §9.4, AC-18).
- **Failure policy (D-26, M6-AC5):** if the engine cannot complete deterministic rule evaluation, the run is stored as `Failed` with its requirement input version and rules version, an audit event with an error reference is written, the UI shows a safe failure message, and an authorised user may retry. No eligibility result, no rule bypass, no alternative or fallback engine, no disposition. The engine, the Django service, storage and the retry API implement this (PRs #116, #148).

- **Reason codes (BNCS, 30 Dec):** `PRODUCT_TYPE_MISSING` and `PRODUCT_TYPE_MISMATCH` are in the engine and stored with each result (NEW-51, PR #206). `MISSING_EVIDENCE`, `EVIDENCE_EXPIRED` and `EVIDENCE_SCOPE_MISMATCH` came with PR #210. The API returns `reason_code` (PR #214) and the screen shows it (PR #209).

### IF-06 Audit events — Live (write side and read API)

- `apps.audit.services.record_event()` inside the same transaction as the change. Append-only in the app; a database trigger rejects UPDATE and DELETE (TD-03).
- **Read API (PR #110, merged 1 Dec 2026):** `GET /api/v1/audit/events/` and `GET /api/v1/audit/events/{id}/`, read-only, ordered by timestamp then id. Platform Admin sees every event; Analyst and Reviewer see business-record events only (`policy.py` `AUDIT_FULL_VISIBILITY_ROLES`, `BUSINESS_AUDIT_OBJECT_TYPES`, UNAPPROVED, Ajendra to confirm). Tests in `apps/audit/tests/`, run in CI. Consumer guide: `backend/FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md`.
- **Consumer:** the `/audit` and `/reports` pages (SCR-07) are wired to this API in PR #113 (merged 8 Dec).

### IF-07 Dashboard — Live

- **Provider (PR #110):** `GET /api/v1/dashboard/summary/` returns the v2.2 SCR-01 counts (`total_suppliers`, `total_products`, `assessments_needing_review`, `open_requirements`, archived suppliers excluded) and the work queue (record ID, type, state, owner, age, action). Tests in `apps/dashboard/tests/`, run in CI.
- **Readiness outcomes (APR-17, NEW-35):** `readiness_outcomes` counts each product once, by its latest completed review (PR #182). `readiness_outcomes_history` counts the earlier ones (PR #189). They are never added together. BNCS confirmed the rule on 31 Dec (APR-49). Archived products must be left out as well, which is not built.
- **Consumer:** `dashboard/page.tsx` shows the history in its own section (PR #193). It reads the SCR-01 fields and work queue, shows "—" and an error state on failure, and has no percentages (PR #113; ISSUE-025, NEW-02, AUD-04 closed).

### IF-08 Match run, results and disposition — Live

- **Provider (PRs #148 and #151, merged 19 Dec; #153, merged 20 Dec):** `GET/POST /api/v1/matching/runs/`, `GET runs/{id}/`, `POST runs/{id}/retry/`, `GET/POST /api/v1/matching/dispositions/`, `GET dispositions/{id}/`. All are in `docs/api/openapi.yaml`.
- **Behaviour:** the requirement must be Ready for Matching (AC-12), otherwise no run exists. A run stores its results, the candidates left out with reasons (CFG-05), the evaluation date and the versions used. A failed run keeps its versions and can be retried by an authorised user (D-26). A Reviewer records `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION` or `REJECT` with a mandatory reason (AC-19).
- **Consumer (PR #152, merged 20 Dec; #155, merged 23 Dec):** the `/matching` screens use these endpoints.
- **Since 1 Jan:** Accept is refused when inputs or rules have changed since the run (NEW-52, PR #211). Runs store the contract version, the dictionary version and the evidence state, and return the supplier and product as they were (NEW-50, PRs #207, #214).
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

BNCS approved the sequence on 23 Dec (APR-41). On 30 Dec it set the end: **one handover by 3 January 2027**, and no Phase 2 work ([record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)). Rows that are not finished by then go into the [final status list](handover-index.md#final-status-list) as outstanding. The 15 conditions are in the [23 December record, §5](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md#5-closure-sequence-apr-41-sequence-only).

| Order | Next step | Owner | Depends on |
|---|---|---|---|
| — | Done: request v1.2 final and PR #143 merged; product-type gate; assurance level; evidence links; confirmed-failure scope; engine token; requirement versions; approved codes; readiness history on the dashboard (PRs #143 to #193) | All | — |
| — | Done 25 Dec: independent tests of NEW-34 to NEW-39 and NEW-43, list check on Compose (ISSUE-043), automated rehearsal of the journey (PR #190); `database/` kept as a project record (TD-14) | Harish; Vishal, Aryan | — |
| — | Done 25 Dec: backend Ruff clean (PR #192, NEW-19); security review of the engine token, role policy, NEW-39 and restore evidence; independent approval of PR #121 | Abhishek; Ajendra; Aryan | — |
| — | Done 26 Dec: list of evidence requirements per criterion ([record](EVIDENCE_REQUIREMENTS_NEW-45_2026-12-26.md), NEW-45 closed) | Adrika | — |
| — | Done 26 Dec: `main` requires passing CI, an up-to-date branch and one independent approval (NEW-41, §10); retested by Ajendra | Aryan; Ajendra | — |
| — | Done 26 Dec: approved inactive-category text everywhere (NEW-47) and one set of category codes (PR #196); backend Ruff in CI (PR #197, ISSUE-045); certificate storage recorded and one rule for the latest review (PR #198) | Alok; Harish; Vishal | — |
| — | Done 26 Dec: Adrika confirmed the Annex A wording and proposed the wording for item 4 | Adrika | — |
| — | Done 26 Dec: security retests and register updates (PR #195); evidence text and old labels on the screens (PR #199, NEW-48) | Ajendra; Priyanka | — |
| — | Done 30 Dec: BNCS answered the decision request; acceptance wording approved and applied (APR-20, NEW-15) | Aryan, Adrika | — |
| — | Done 31 Dec: storage for supplier and product versions, run versions, evidence state, test date and lot (PR #204; NEW-50, NEW-40) | Vishal | — |
| — | Done 31 Dec to 1 Jan: version history and run records (NEW-50), checks before Ready for Matching and the edit back to Draft (NEW-44, NEW-46, NEW-49), reason codes (NEW-51), laboratory reports (NEW-40), check before Accept (NEW-52), archived products left out (NEW-35), the engine part of the attributes (NEW-54). PRs #202 to #216 | Abhishek, Vishal, Alok, Priyanka | — |
| — | Done 1 Jan: independent regression and retests ([QA record](../qa/closure-2027-01-01.md), PR #217) | Harish | — |
| — | Done 2 Jan (PRs #219, #220, #222 and #223 merged): corrected screens, criteria checks, attribute forms and storage (off), drafts of the product pack, Compose check ([audit](AUDIT_2027-01-02.md), PR #220) | Aryan | — |
| 1 | Review and merge PRs #224 (ISSUE-046), #221 and #203 | Abhishek, Harish, owners | — |
| 2 | Retest of ISSUE-046; demonstration of the run records; check of the product drafts | Harish; Alok; Adrika | Row 1 |
| 3 | Final commit, full regression on PostgreSQL and Compose, live demonstration with a recording, UAT | Harish, Adrika | Rows 1 and 2, as far as finished |
| 4 | Final packs, attestations, build tag and **one submission by 3 January 2027** (NEW-53) | Pack owners, Aryan | Row 3 |
| — | Activation of the attributes; standard for grade | BNCS | Verification of the two files (APR-14) |
| — | Albert's review, final demonstration, Gate 5 review and closure | BNCS | Row 4 |

---

## 9. What each member does next

Updated 2 January 2027. Everything is due by **3 January 2027**. Details and acceptance checks are in [ISSUES.md](../../ISSUES.md).

| Member | To do now | Waiting for |
|---|---|---|
| **Aryan** | Name the final commit. Update the [final status list](handover-index.md#final-status-list) on it and send the one submission (NEW-53). Ask for missing weekly reports (NEW-08) | Merge of PRs #203, #221 and #224; final packs |
| **Abhishek** | Review PR #224 (ISSUE-046). Update PR #203 and get it approved | — |
| **Vishal** | Nothing open. PRs #194 and #220 are merged | — |
| **Alok** | Confirm the criteria rules in PR #224. Demonstrate the run records (NEW-50). Run the evaluation pack on the final commit (NEW-42) | The final commit |
| **Adrika** | Correct and confirm the [product drafts](../product/README.md) (ISSUE-021). Final copy of v1.3 (NEW-32). UAT with Harish. Reports for Weeks 5 to 8 | The final commit, for UAT |
| **Priyanka** | Get PR #221 (reports) approved and merged | — |
| **Harish** | Retest ISSUE-046 after PR #224. Walk through the [runbook](demo-runbook.md) by hand for both products | The final commit, for the regression, UAT record and QA report |
| **Ajendra** | Record the four npm findings fixed by PR #222 | The final commit, for scans, risk statement and attestation |

If time runs out, report what is left as outstanding. Do not skip the regression on the final commit.

---

## 10. `main` branch settings (NEW-41)

BNCS approved the merge rule on 23 Dec 2026 (APR-40). **GitHub enforces it since 26 December.** Aryan set ruleset `26029548`, and every value below was checked through the GitHub API. The ruleset is active with no bypass, and it also blocks force pushes and deletion.

In GitHub: **Settings → Rules → Rulesets → the `main` ruleset**.

| Setting | Value |
|---|---|
| Require a pull request before merging → Required approvals | **1** |
| Dismiss stale pull request approvals when new commits are pushed | On |
| Require status checks to pass | On |
| Require branches to be up to date before merging | On |
| Required checks, CI | `qa-tooling`, `application-source`, `frontend`, `backend`, `e2e` |
| Required checks, Security CI | `Secret Leak Detection (Gitleaks)`, `Frontend & E2E Audit (npm audit)`, `Backend Security (pip-audit, bandit & check --deploy)`, `Repository Hygiene & Synthetic Data Checks` |

**Effect on reviews.** GitHub counts only a formal review (**Files changed → Review changes → Approve**). An approval written as a comment is not enough. Do not require `external-api-regression`: it is skipped on normal pull requests.

**Checked by Ajendra on 26 December:** enforced. The entry is in the security register (PR #195). The bypass list is not public; Aryan read it through the API on 26 December, and it is empty. PRs #196 to #198 merged under the rule, each with an approval on its last commit. NEW-41 is closed.
