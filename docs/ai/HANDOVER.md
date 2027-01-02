# Matching Workstream Handover (C7)

| | |
|---|---|
| **Status as of** | 2 January 2027, `main` at `bf73822` (`NEW-50` persister snapshots PR #207, `NEW-51` PR #206, `NEW-40` 90-day lab validity & lot scope, `NEW-54` guarded v0.9.2 non-grade attributes PR #212, and Abhishek's PR #214) |
| **Versions** | Contract `0.8.0` (`NEW-54`), rules `v2.2-rules-r8` (`NEW-54`); previously `0.7.0` / `v2.2-rules-r7` (`NEW-40`), `0.6.0` / `v2.2-rules-r6` (`NEW-51`), `0.5.0` / `v2.2-rules-r5` (APR-15, PR #186), `v2.2-rules-r4` (APR-43 clarification 1, PR #185) and `v2.2-rules-r3` (product type gate, PR #165) |
| **Owner** | Alok Tiwari, AI Matching and Data Intelligence Engineer (C7) |
| **Pack** | Part of handover pack 3, the AI Evaluation Pack (MVP_FEATURES §10), with [EVALUATION_PACK.md](EVALUATION_PACK.md) and [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md). Reviewers: Adrika, Harish, Ajendra. |
| **Purpose** | Notes for an incoming engineer to understand, run, maintain and extend the matching work (build manual §7, item 5). Everything below describes what is on `main` on the date above. Items that wait for a decision are written as "when X, then Y". |

## 1. What the workstream does

It matches one buyer requirement version against candidate supplier–product records with the **Baseline v2.2 deterministic rules** (D-21). Each admitted candidate gets `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE`, per-criterion findings (Pass / Unknown / Fail), preferences as "Met X of Y" for eligible candidates only, and a deterministic explanation. There is no AI model, embedding, weight, score, rank or confidence percentage (D-05, D-28), and no fallback engine (D-26). A Reviewer records every disposition.

Principles, the pipeline diagram and the team boundaries are in [README.md](README.md). The contract and the rule table are in [MATCHING_CONTRACT.md](MATCHING_CONTRACT.md).

## 2. What is built

| Component | Where | Main files |
|---|---|---|
| A. Django integration (C7) | `backend/apps/matching/` | `services/matching_service.py` (`run_matching()`: Ready gate, CFG-05 prefilter, engine call, D-26 failed outcome); `services/request_builder.py`; `services/supplier_selector.py` (prefilter, candidate payloads, product type, evidence condition with no default, a confirmed failure sent only where its stored scope covers the requirement, APR-43); `services/result_handler.py`; `integrations/ai_engine_client.py`; `schemas/` |
| B. Matching engine (C7) | `backend/ai_matching/` | `services/matching_pipeline.py`, `eligibility.py`, `preferences.py`, `explainability.py`, `preprocessing.py`; `schemas/`; `api/` and `main.py` (`POST /match`, `GET /health`); `core/constants.py` (versions, product type codes) |
| Not C7's, used by C7 | `backend/apps/matching/` | Abhishek: `views.py`, `serializers.py`, `urls.py` (`POST /api/v1/matching/runs/`, `/{id}/retry/`, `/api/v1/matching/dispositions/`). Vishal: `models.py`, `migrations/`, `services/persister.py`, `management/commands/seed_demo.py` |

Rules in order (rules `v2.2-rules-r8`): requirement gate, category (only `AGRICULTURE_FOOD` is active; a candidate in another D-02 category is left out with the APR-16 text, never a Category Fail), **product type** (exact match, BNCS Q5; `PRODUCT_TYPE_MISSING` / `PRODUCT_TYPE_MISMATCH`), specification (guarded v0.9.2 non-grade attributes off by default via `MATCHING_DICTIONARY_ENABLED`, `NEW-54`), monthly capacity, MOQ, lead time in days, evidence (CFG-01; `verification` never replaced by `declaration_permitted`, APR-15; 90-day lab report `test_date` validity & `lot_number` scope with `MISSING_EVIDENCE` / `EVIDENCE_EXPIRED` / `EVIDENCE_SCOPE_MISMATCH`, `NEW-40`; Reviewer-confirmed failure never satisfies and `FAIL` needs every applicable document failed, APR-43), price range (CFG-07), then the §9.3 result and preferences.

## 3. How to run

**Full stack:** from the repository root, `cp .env.example .env`, fill in the placeholders, then `docker compose up`. The engine runs as its own `matching` service on the internal network only (`expose: 8001`, no published port; TD-11). Django reaches it at `FASTAPI_MATCHING_URL=http://matching:8001`.

**Engine alone (development):** from `backend/`:

```text
uvicorn ai_matching.main:app --host 127.0.0.1 --port 8001
```

| Variable | Read by | Meaning |
|---|---|---|
| `MATCHING_ENGINE_HOST`, `MATCHING_ENGINE_PORT` | Engine (`ai_matching/core/config.py`) | Bind address; default `127.0.0.1:8001`. Compose sets `0.0.0.0`. |
| `FASTAPI_MATCHING_URL` | Django (`integrations/ai_engine_client.py`) | Engine base URL |
| `MATCHING_ENGINE_TIMEOUT_SECONDS` | Django | Per-request timeout; default 30 |
| `MATCHING_INTERNAL_TOKEN` | Engine and Django (TD-13) | Shared secret sent as `X-Engine-Token` on `POST /match`. No default: unset or blank on the engine means every `/match` call gets 401. Never logged. Tests use a synthetic value from `ai_matching/tests/factories.engine_auth_headers()` |
| `MATCHING_DICTIONARY_ENABLED` | Engine (`ai_matching/core/config.py`) and Django (`apps/registry/dictionary_attributes.py`), NEW-54 | Turns on the four non-grade dictionary v0.9.2 attributes. Default off. **Only BNCS activation (APR-14) may turn it on.** `docker-compose.yml` passes it to the engine (PR #215) and to Django (PR #220). Both must have the same value |

The engine reads no other setting: no model, weights or embedding configuration exists.

## 4. How to test

From `backend/`. Locally with `USE_SQLITE=True`, a `SECRET_KEY` and `REQUIRE_ENGINE_TESTS=1` (without it, the Django tests that need the real engine skip when the engine's dependencies are not installed; with it, they fail instead, so a missing install cannot hide). CI runs the same suites on PostgreSQL (`.github/workflows/ci.yml`).

| Suite | Command |
|---|---|
| Engine | `python -m pytest ai_matching/tests` |
| Django matching | `python -m pytest --ds=config.settings apps/matching` |
| All Django apps | `python -m pytest --ds=config.settings apps` |
| Evaluation pack | `python -m pytest ai_matching/tests/test_evaluation_pack.py` and `python -m pytest --ds=config.settings apps/matching/tests/test_evaluation_pack_api.py` |
| QA suites in CI | `python -m pytest --ds=config.settings ../e2e/backend/test_controls.py ../e2e/backend/test_week4_workflows.py ../e2e/backend/test_week5_matching.py ../e2e/backend/test_week6_regression.py` |
| Lint | `python -m ruff check ai_matching apps/matching/services apps/matching/schemas apps/matching/integrations` |

Latest results: [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §8.

## 5. How to change the engine safely

1. **A rule change** goes in `ai_matching/services/` with its tests. Any change to a result is a new rules version.
2. **Versions** are defined twice and must agree: `ai_matching/core/constants.py` and `apps/matching/schemas/matching_request.py` (`CONTRACT_VERSION`, `RULES_VERSION`). `apps/matching/tests/test_contract.py::test_shared_constants_agree` fails if they differ. Django refuses an engine response whose rules version differs from the request's.
3. **A contract change** (a new field or code) changes both schema folders (`ai_matching/schemas/`, `apps/matching/schemas/`), the round-trip tests in `test_contract.py`, and `MATCHING_CONTRACT.md` (header and §8 change log). Agree it with Abhishek (API) and Vishal (data fields) first (AGENTS §B rule 4); Aryan records it in the interface register.
4. **Docs** that cite the versions: `README.md`, `MATCHING_CONTRACT.md`, `EVALUATION_PACK.md`, ARCHITECTURE §6.2–§6.3.
5. **After merge**, run the regression on `main` and add it to the test report (contract O-10).
6. **Never add** weights, scores, ranking, semantic similarity, an LLM or a fallback engine (D-05, D-20, D-26, D-28), and never let the engine record a disposition. A business rule needs a BNCS decision first (AGENTS §B rule 9).

## 6. Carry-forward work

> **Update, 30 December 2026 (Aryan).** BNCS answered the open points ([record](../governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)). The run model is confirmed with conditions (APR-46, NEW-50), and the evidence and product-type reason codes are decided (APR-48, APR-42).
>
> **Update, 2 January 2027.** BNCS conditionally approved dictionary v0.9.2 on 31 December ([31 Dec record](../governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md)). The engine work is on `main`: the product-type codes (NEW-51), the 90-day and lot rule (NEW-40) and the four non-grade attributes, switched off (NEW-54). The rows below show what remains.

Unless a row says otherwise, nothing below is implemented. Each item starts only when its condition is met. The BNCS decisions of 23 Dec 2026 are in [BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md](../governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md).

| When | Then | Owners |
|---|---|---|
| **Done, switched OFF by default (`NEW-54`, PR #212, merged 1 Jan 2027)** | Four conditionally approved non-grade v0.9.2 keys (`spec.product_form`, `spec.packaging_type`, `spec.moisture_content`, `spec.extraneous_matter`), v0.9.2 vocabulary (`WHOLE`/`CRACKED`/`GROUND`; `BAG`/`CARTON`/`DRUM`/`BULK`), `PCT_MASS` `0.0–100.0` (max 1 decimal, no rounding/conversion), `VALUE_MISSING` / `UNIT_MISMATCH`, and refusal of `spec.grade` / unknown keys behind `MATCHING_DICTIONARY_ENABLED` (default `false`). `MatchRun.dictionary_version` stays `""` when off and records `"v0.9.2"` when on | Alok |
| **Done (`NEW-40`, merged 1 Jan 2027; API follow-up PR #214)** | 90-day laboratory report `test_date` validity (day 0–90; future `test_date` invalid/`UNKNOWN`), tested `lot_number` scope matching, and evidence reason codes (`MISSING_EVIDENCE`, `EVIDENCE_EXPIRED`, `EVIDENCE_SCOPE_MISMATCH`) in contract `0.7.0` / rules `v2.2-rules-r7`; lot-scoped `ConfirmedEvidenceFailure` | Vishal, Abhishek, Alok |
| BNCS verifies v0.9.2 files/hashes and activates APR-14 (four non-grade attributes only); source forms/API record structured attributes (O-1) and criterion IDs (APR-18) | Flip `MATCHING_DICTIONARY_ENABLED=true` to activate the four non-grade attributes (`spec.product_form`, `spec.packaging_type`, `spec.moisture_content`, `spec.extraneous_matter`), enable live *Eligible* evaluation pack cases for those attributes (`P-01`, `P-02`), and migrate evidence matching to `evidence_id`/`criterion_id` (APR-18) | BNCS, Priyanka, Abhishek, Vishal, Alok |
| BNCS separately confirms authoritative standard code, edition, amendment, effective date and source for grade (31 Dec 2026 direction §1) | **Separate from APR-14 non-grade activation:** implement and test `spec.grade` with `grade_scheme_code` and its scheme rules; remains inactive until BNCS confirms the authoritative standard | BNCS, Adrika, Alok |
| **Done (PR #177, merged 24 Dec 2026)** (ISSUE-008, ISSUE-042). Vishal's version table merged in PRs #172 and #174 | Each new run, completed or failed, is linked to the `BuyerRequirementVersion` row with its own `requirement_version` (`MatchRun.requirement_snapshot`), in the same transaction as the run and its audit event; with no recorded row the link stays empty. The contract's `requirement_version` integer is unchanged. Tests: `apps/matching/tests/test_requirement_snapshot.py` | Vishal (model, reviewer of the `persister.py` change), Alok (persister and tests) |
| **Done, both sides merged** (TD-13, ISSUE-048): Abhishek's Django client, Compose and `.env.example` (PR #180) and the engine (PR #181) | Engine service authentication: `POST /match` requires the `X-Engine-Token` header with the value of `MATCHING_INTERNAL_TOKEN` (no default), compared in constant time; 401 `engine_token_rejected` when missing, wrong or not configured; never logged; `GET /health` open (contract §2, O-3). Engine side: `require_engine_token()` in `ai_matching/api/dependencies.py`. In-process test callers use the synthetic `engine_auth_headers()`. Ajendra reviews | Alok (engine), Abhishek (client, Compose) |
| **Done (APR-43, amended, Mohan Das, 23 Dec 2026; three clarifications approved by BNCS on 25 Dec 2026, [record](../governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)).** Clarification 1 in the engine (PR #185, rules `v2.2-rules-r4`); the stored scope, `applies_to()` and the requirement on each confirmation (PR #182, Vishal and Abhishek); the screen asks for the requirement (PR #178, Priyanka). The tested lot is part of the scope since NEW-40 (PRs #204, #210 and #214) | A Reviewer-confirmed failure applies only to the specific evidence record, its supplier or product, the tested lot where the evidence is for a lot, the validity period of that evidence, and the requirements that rely on that record; never to every requirement that uses the same evidence type. Clarifications: (1) a document with a confirmed failure never satisfies the criterion; `FAIL` only when every document of that type has one, otherwise `UNKNOWN` (engine, r4); (2) the failure stays with that evidence record and does not end on its expiry date, a renewed document is a new record assessed on its own, and correcting the old record's dates does not remove the failure; (3) each confirmation applies only to the one buyer requirement the Reviewer names. `supplier_selector._confirmed_failure()` sends a confirmation only where `ConfirmedEvidenceFailure.applies_to()` matches the requirement and the evidence's subject; dates are kept as history and never compared. Confirmations recorded before NEW-39 carry no requirement, so they apply to none until a Reviewer confirms again. The lot fields came with contract `0.7.0` | Abhishek (NEW-39 owner), Alok (selector, contract), Vishal (stored scope), Priyanka (UI) |
| **Done (APR-15, 23 Dec 2026; NEW-34).** Engine in rules `v2.2-rules-r5` (PR #186); Ready gate (Abhishek, PR #183); the form's two inputs (Priyanka, PR #178). The help text on the form is corrected too (PR #199, NEW-48) | Every mandatory evidence criterion states `assurance_level` (`presence` or `source_check`) with no default; `declaration_permitted` is a separate explicit Yes or No and never replaces the level; `source_check` with Yes is refused. Alok: the engine and `request_builder` read the level and the Yes/No as two separate inputs, and an input with only `declaration_permitted` is no longer a defined level | Abhishek (NEW-34 owner, Ready gate), Alok (engine input), Priyanka (form) |
| **Answered (APR-46, 30 Dec 2026; evaluation pack §4, P-05):** one `MatchRun` per batch and one `MatchResult` per candidate is accepted, with conditions | Supplier and product versions that cannot be overwritten; contract and dictionary versions and the evidence state on the run; a demonstration of retrieval after an update and after a restore (NEW-50). Alok demonstrates, Albert verifies | Vishal, Abhishek, Alok |

The technical conditions for the dictionary work are the ones in Alok's technical sign-off on the v0.9.2 files (24 December 2026, conditions A1 to A7, B5, C6 and T1): [TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md](TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md), §6. Still open: matching evidence by stable IDs (A4, APR-18), and grade (C6). The attribute forms, API and storage are in PR #220 (NEW-54).

## 7. Failure modes

| Failure | What happens | Where |
|---|---|---|
| Rule evaluation cannot complete | No result for any candidate; error envelope with an `error_reference` | `matching_pipeline.run_pipeline` (`RuleEvaluationError`) |
| Engine unreachable, timeout, invalid JSON, contract-violating response | Django stores a Failed run with no results, the input and rules versions, an `MRD-` or `MER-` reference, the safe message and an audit event; an authorised retry is a new run | `matching_service.run_matching()`, `result_handler.persist_outcome()` |
| Requirement not Ready, incomplete, or in a Phase 2 category | No run is created. An inactive category gives the APR-16 text "Category is not active for the MVP demonstration (Phase 2)." | Django gate; engine rule 1 refusal (422), or 409 `category_not_active` |
| Invalid configured criterion, unknown field, oversized input | Refused with 422 `validation_error`; no input value echoed | Engine schemas and rule plan |
| Audit write fails | The whole store fails; no run is saved without its audit event | `result_handler.persist_outcome()` (`raise_on_error=True`) |

The D-26 behaviour table is in [EVALUATION_AND_FALLBACK_DESIGN.md](EVALUATION_AND_FALLBACK_DESIGN.md) §2.

## 8. Known limitations

- No cumin or black pepper candidate can be `ELIGIBLE` in a live run until BNCS activates the dictionary attributes: until then the specification is free text, so rule 3 gives Unknown ([EVALUATION_PACK.md](EVALUATION_PACK.md) §2).
- Evidence is matched to a criterion by document type text, not by stable IDs (APR-18, §6).
- Since TD-13 (PRs #180 and #181), a deployment must set the same non-blank `MATCHING_INTERNAL_TOKEN` for `backend` and `matching`, or every run fails with 401. Compose refuses to start without it.
- **A confirmed evidence failure** applies only to the requirement the Reviewer names, the evidence's supplier or product, and the tested `lot_number` (APR-43, NEW-39, NEW-40; PRs #182, #185, #214). A confirmed document stays blocked even after it is source-checked again (clarification 2); a new evidence record of the same type is assessed on its own. Confirmations recorded before NEW-39 apply to no requirement until a Reviewer confirms again.
- **The assurance level and self-declaration (APR-15, NEW-34).** From rules `v2.2-rules-r5` the engine no longer treats "declaration permitted" as a level: a criterion without `verification` is Unknown, and the Ready gate refuses it (PR #183). A requirement made Ready before that, with only `declaration_permitted`, gives `INFORMATION_REQUIRED` until its level is stated.
- Older units (`BOXES`, `CONTAINERS`, weeks, months) and free-text countries can still be stored on old records; they are flagged for correction, never converted (NEW-04). The engine gives Unknown or a quality flag for them.
- Certificates are evidence items (`EvidenceItem` linked to the product, with `document_type`, condition, dates and evidence ID), not a product field: agreed by Adrika and Alok on 25 Dec 2026 (ISSUE-030). The engine needs no change for this.
- Evidence so far is local SQLite, CI on PostgreSQL ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §8.1) and one local Docker Compose smoke check with a live cumin run (§8.2). C7 did not run Playwright or the UI journey (AC-25, P-04). On local Windows some of Vishal's dashboard tests fail intermittently (two reviews created in the same clock tick); they do not involve matching ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §7).

## 9. Recommendations for Phase 2

Technical recommendations only. Business rules, attributes and limits need BNCS approval first.

- After BNCS activates the dictionary, finish the remaining §6 work (attribute forms, API and storage, evidence matched by stable IDs, then grade), each with its tests and, where results or the contract change, a new version.
- Keep the engine token (TD-13) in place for any shared or hosted environment, with a strong random value per environment (ARCHITECTURE §8: required before hosted staging).
- Store structured criteria and declared attributes at the source, so that real requirements can reach `ELIGIBLE` without free text (contract O-1).
- Run the engine and Django matching suites against PostgreSQL locally (Compose `db`), not only in CI.
- Adding a product type or activating a category after a BNCS decision touches three places that must agree: the engine's `PRODUCT_TYPE_CODES_BY_CATEGORY` and `ACTIVE_CATEGORY_CODES` (`ai_matching/core/constants.py`), Django's `ACTIVE_CATEGORY_CODE` (`apps/matching/schemas/matching_request.py`; checked by `test_active_category_agrees_with_the_engine`), and Vishal's `ProductTypeCode` choices on the registry models, with a migration. The five category codes are the registry's `ProductCategoryCode` values; `test_registry_category_codes_are_the_engine_codes` fails if the engine's list drifts (NEW-04).
