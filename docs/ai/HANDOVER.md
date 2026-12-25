# Matching Workstream Handover (C7)

| | |
|---|---|
| **Status as of** | 25 December 2026, `main` at `feb4c57`, plus the PRs from branches `fix/alok-apr43-evidence-outcome` and `fix/alok-new34-assurance-input` |
| **Versions** | Contract `0.5.0` (PR #165, merge commit `50006af`), rules `v2.2-rules-r5` (APR-15, PR from branch `fix/alok-new34-assurance-input`); `v2.2-rules-r4` (APR-43 clarification 1, PR from branch `fix/alok-apr43-evidence-outcome`) and `v2.2-rules-r3` before it |
| **Owner** | Alok Tiwari, AI Matching and Data Intelligence Engineer (C7) |
| **Pack** | Part of handover pack 3, the AI Evaluation Pack (MVP_FEATURES §10), with [EVALUATION_PACK.md](EVALUATION_PACK.md) and [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md). Reviewers: Adrika, Harish, Ajendra. |
| **Purpose** | Notes for an incoming engineer to understand, run, maintain and extend the matching work (build manual §7, item 5). Everything below describes what is on `main` on the date above. Items that wait for a decision are written as "when X, then Y". |

## 1. What the workstream does

It matches one buyer requirement version against candidate supplier–product records with the **Baseline v2.2 deterministic rules** (D-21). Each admitted candidate gets `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE`, per-criterion findings (Pass / Unknown / Fail), preferences as "Met X of Y" for eligible candidates only, and a deterministic explanation. There is no AI model, embedding, weight, score, rank or confidence percentage (D-05, D-28), and no fallback engine (D-26). A Reviewer records every disposition.

Principles, the pipeline diagram and the team boundaries are in [README.md](README.md). The contract and the rule table are in [MATCHING_CONTRACT.md](MATCHING_CONTRACT.md).

## 2. What is built

| Component | Where | Main files |
|---|---|---|
| A. Django integration (C7) | `backend/apps/matching/` | `services/matching_service.py` (`run_matching()`: Ready gate, CFG-05 prefilter, engine call, D-26 failed outcome); `services/request_builder.py`; `services/supplier_selector.py` (prefilter, candidate payloads, product type, evidence condition with no default); `services/result_handler.py`; `integrations/ai_engine_client.py`; `schemas/` |
| B. Matching engine (C7) | `backend/ai_matching/` | `services/matching_pipeline.py`, `eligibility.py`, `preferences.py`, `explainability.py`, `preprocessing.py`; `schemas/`; `api/` and `main.py` (`POST /match`, `GET /health`); `core/constants.py` (versions, product type codes) |
| Not C7's, used by C7 | `backend/apps/matching/` | Abhishek: `views.py`, `serializers.py`, `urls.py` (`POST /api/v1/matching/runs/`, `/{id}/retry/`, `/api/v1/matching/dispositions/`). Vishal: `models.py`, `migrations/`, `services/persister.py`, `management/commands/seed_demo.py` |

Rules in order (rules `v2.2-rules-r5`): requirement gate, category, **product type** (exact match, BNCS Q5), specification, monthly capacity, MOQ, lead time in days, evidence (CFG-01; a document with a Reviewer-confirmed failure never satisfies a criterion, and `FAIL` needs a confirmed failure on every document of the type, APR-43 clarification 1), price range (CFG-07), then the §9.3 result and preferences.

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

Latest results: [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §6.

## 5. How to change the engine safely

1. **A rule change** goes in `ai_matching/services/` with its tests. Any change to a result is a new rules version.
2. **Versions** are defined twice and must agree: `ai_matching/core/constants.py` and `apps/matching/schemas/matching_request.py` (`CONTRACT_VERSION`, `RULES_VERSION`). `apps/matching/tests/test_contract.py::test_shared_constants_agree` fails if they differ. Django refuses an engine response whose rules version differs from the request's.
3. **A contract change** (a new field or code) changes both schema folders (`ai_matching/schemas/`, `apps/matching/schemas/`), the round-trip tests in `test_contract.py`, and `MATCHING_CONTRACT.md` (header and §8 change log). Agree it with Abhishek (API) and Vishal (data fields) first (AGENTS §B rule 4); Aryan records it in the interface register.
4. **Docs** that cite the versions: `README.md`, `MATCHING_CONTRACT.md`, `EVALUATION_PACK.md`, ARCHITECTURE §6.2–§6.3.
5. **After merge**, run the regression on `main` and add it to the test report (contract O-10).
6. **Never add** weights, scores, ranking, semantic similarity, an LLM or a fallback engine (D-05, D-20, D-26, D-28), and never let the engine record a disposition. A business rule needs a BNCS decision first (AGENTS §B rule 9).

## 6. Carry-forward work

Unless a row says otherwise, nothing below is implemented. Each item starts only when its condition is met. The BNCS decisions of 23 Dec 2026 are in [BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md](../governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md).

| When | Then | Owners |
|---|---|---|
| BNCS approves the attribute dictionary v0.9.2 (D-29, v1.3-C6) | **PR A, engine and contract:** an allowlist of the five approved keys (`spec.product_form`, `spec.grade`, `spec.moisture_content`, `spec.extraneous_matter`, `spec.packaging_type`) and their operators; a `reason_code` on each finding, separate from the outcome; PCT_MASS range and precision checked in the engine itself; grade compared only with its scheme. Tests for each, plus the evaluation pack's ELIGIBLE and per-attribute cases (P-01, P-02). New contract and rules versions. | Alok |
| The approval is recorded **and** the evidence fields and the evidence-to-criterion link exist at the source | **PR B, evidence:** the 90-day rule from `test_date` to the evaluation date (`EVIDENCE_EXPIRED`), lot and subject scope (`EVIDENCE_SCOPE_MISMATCH`), the evidence metadata fields, and matching by `evidence_id`, `criterion_id`, `subject_type`, `subject_id` instead of document names (APR-18, contract O-11). The 90-day rule itself is decided (APR-45, 23 Dec 2026, NEW-40), but the reason code for an expired report differs between the records: APR-45 says `MISSING_EVIDENCE`, while dictionary v0.9.2 and Mohan Das's review of the technical sign-off say `EVIDENCE_EXPIRED`, never `MISSING_EVIDENCE`. Confirm which applies when BNCS approves v0.9.2, before building | Vishal (data, NEW-40), Abhishek (API), then Alok |
| Vishal adds a dictionary version field to `MatchRun` | **PR C:** Django sends the approved dictionary version or hash with each run (sign-off condition B5) | Vishal, then Alok |
| **Done (PR #177, merged 24 Dec 2026)** (ISSUE-008, ISSUE-042). Vishal's version table merged in PRs #172 and #174 | Each new run, completed or failed, is linked to the `BuyerRequirementVersion` row with its own `requirement_version` (`MatchRun.requirement_snapshot`), in the same transaction as the run and its audit event; with no recorded row the link stays empty. The contract's `requirement_version` integer is unchanged. Tests: `apps/matching/tests/test_requirement_snapshot.py` | Vishal (model, reviewer of the `persister.py` change), Alok (persister and tests) |
| **Done, both sides merged** (TD-13, ISSUE-048): Abhishek's Django client, Compose and `.env.example` (PR #180) and the engine (PR #181) | Engine service authentication: `POST /match` requires the `X-Engine-Token` header with the value of `MATCHING_INTERNAL_TOKEN` (no default), compared in constant time; 401 `engine_token_rejected` when missing, wrong or not configured; never logged; `GET /health` open (contract §2, O-3). Engine side: `require_engine_token()` in `ai_matching/api/dependencies.py`. In-process test callers use the synthetic `engine_auth_headers()`. Ajendra reviews | Alok (engine), Abhishek (client, Compose) |
| **Decided by BNCS (APR-43, amended, Mohan Das, 23 Dec 2026; three clarifications approved by BNCS on 25 Dec 2026). Clarification 1 built in rules `v2.2-rules-r4`; the scope is not built yet.** Vishal stores the scope with each confirmation, Abhishek's API asks for the requirement (NEW-39, PR #182) | A Reviewer-confirmed failure applies only to the specific evidence record, its supplier or product, the tested lot where the evidence is for a lot, the validity period of that evidence, and the requirements that rely on that record; never to every requirement that uses the same evidence type. Clarifications: (1) a document with a confirmed failure never satisfies the criterion; `FAIL` only when every document of that type has one, otherwise `UNKNOWN` (engine, r4); (2) the failure stays with that evidence record and does not end on its expiry date, a renewed document is a new record assessed on its own, and correcting the old record's dates does not remove the failure; (3) each confirmation applies only to the one buyer requirement the Reviewer names. Alok: `supplier_selector` sends a confirmation only where its scope matches the requirement and candidate (contract O-7). The tested lot comes with NEW-40 | Abhishek (NEW-39 owner), Alok (selector, contract), Vishal (stored scope), Priyanka (UI) |
| **Decided by BNCS (APR-15, 23 Dec 2026). Engine done in rules `v2.2-rules-r5` (PR from branch `fix/alok-new34-assurance-input`); Ready gate in Abhishek's PR #183; form with Priyanka** (NEW-34) | Every mandatory evidence criterion states `assurance_level` (`presence` or `source_check`) with no default; `declaration_permitted` is a separate explicit Yes or No and never replaces the level; `source_check` with Yes is refused. Alok: the engine and `request_builder` read the level and the Yes/No as two separate inputs, and an input with only `declaration_permitted` is no longer a defined level | Abhishek (NEW-34 owner, Ready gate), Alok (engine input), Priyanka (form) |
| BNCS answers the run-granularity reading (evaluation pack §4, P-05) | If "no": changes to models, API and UI, not to the engine | Vishal, Abhishek, Priyanka |

The conditions behind PRs A to C are the ones in Alok's technical sign-off on the v0.9.2 files (24 December 2026, conditions A1 to A7, B5, C6 and T1): [TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md](TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md), §6. A1, the product type gate, is already on `main`.

## 7. Failure modes

| Failure | What happens | Where |
|---|---|---|
| Rule evaluation cannot complete | No result for any candidate; error envelope with an `error_reference` | `matching_pipeline.run_pipeline` (`RuleEvaluationError`) |
| Engine unreachable, timeout, invalid JSON, contract-violating response | Django stores a Failed run with no results, the input and rules versions, an `MRD-` or `MER-` reference, the safe message and an audit event; an authorised retry is a new run | `matching_service.run_matching()`, `result_handler.persist_outcome()` |
| Requirement not Ready, incomplete, or in a Phase 2 category | No run is created | Django gate; engine rule 1 refusal (422) |
| Invalid configured criterion, unknown field, oversized input | Refused with 422 `validation_error`; no input value echoed | Engine schemas and rule plan |
| Audit write fails | The whole store fails; no run is saved without its audit event | `result_handler.persist_outcome()` (`raise_on_error=True`) |

The D-26 behaviour table is in [EVALUATION_AND_FALLBACK_DESIGN.md](EVALUATION_AND_FALLBACK_DESIGN.md) §2.

## 8. Known limitations

- No cumin or black pepper candidate can be `ELIGIBLE` until the attribute dictionary is approved: the specification is free text, so rule 3 gives Unknown ([EVALUATION_PACK.md](EVALUATION_PACK.md) §2).
- Evidence is matched to a criterion by document type text, not by stable IDs (APR-18, §6).
- Since TD-13 (PRs #180 and #181), a deployment must set the same non-blank `MATCHING_INTERNAL_TOKEN` for `backend` and `matching`, or every run fails with 401. Compose refuses to start without it.
- **A confirmed evidence failure reaches too far (APR-43, NEW-39).** `supplier_selector._confirmed_failure()` attaches the latest confirmed failure to the evidence item, and the engine matches evidence to a criterion by evidence type. A failure confirmed for one buyer's requirement can therefore make the same supplier `NOT_ELIGIBLE` for another buyer's requirement that uses the same evidence type. Until NEW-39 is built, a Reviewer should not confirm a failure on evidence that other requirements share. From rules `v2.2-rules-r4` the confirmed document also stays blocked after it is source-checked again (APR-43 clarification 2); a new evidence record of the same type is assessed on its own.
- **The assurance level and self-declaration (APR-15, NEW-34).** From rules `v2.2-rules-r5` the engine no longer treats "declaration permitted" as a level: a criterion without `verification` is Unknown. Abhishek's PR #183 makes the Ready gate refuse such a criterion. A requirement made Ready before that, with only `declaration_permitted`, now gives `INFORMATION_REQUIRED` until its level is stated. The form's two separate inputs are Priyanka's.
- Registry units still offer `BOXES`, `CONTAINERS`, `WEEKS` and `MONTHS`, and country fields default to "India" and "China" (Vishal, NEW-04). The engine gives Unknown or a quality flag for them; it never converts.
- Vishal's `seed_demo` stores its demo mismatch rule as `PRODUCT_TYPE_MISMATCH`; the engine's rule code is `PRODUCT_TYPE`.
- One QA test, `test_w5_failure_becomes_failed_run_with_no_results_and_audit[unreachable]`, fails on local Windows (the error code is `matching_engine_timeout` instead of `matching_engine_unavailable`) and passed in Linux CI for PR #165. It does not reach the engine ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §6.2).
- Evidence so far is local SQLite plus CI on PostgreSQL. Docker Compose, Playwright and the UI journey (AC-25, P-04) were not run by C7.

## 9. Recommendations for Phase 2

Technical recommendations only. Business rules, attributes and limits need BNCS approval first.

- Deliver PRs A to C in §6 in that order once approved, each with its tests and a new contract and rules version.
- Keep the engine token (TD-13) in place for any shared or hosted environment, with a strong random value per environment (ARCHITECTURE §8: required before hosted staging).
- Store structured criteria and declared attributes at the source, so that real requirements can reach `ELIGIBLE` without free text (contract O-1).
- Run the engine and Django matching suites against PostgreSQL locally (Compose `db`), not only in CI.
- Adding a product type or activating a category after a BNCS decision touches three places that must agree: the engine's `PRODUCT_TYPE_CODES_BY_CATEGORY` and `ACTIVE_CATEGORY_CODES` (`ai_matching/core/constants.py`), Django's `ACTIVE_CATEGORY_CODE` (`apps/matching/schemas/matching_request.py`; checked by `test_active_category_agrees_with_the_engine`), and Vishal's `ProductTypeCode` choices on the registry models, with a migration.
