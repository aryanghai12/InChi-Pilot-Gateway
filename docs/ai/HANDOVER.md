# Matching Workstream Handover (C7)

| | |
|---|---|
| **Status as of** | 24 December 2026, `main` at `c54f264` |
| **Versions** | Contract `0.5.0`, rules `v2.2-rules-r3` (PR #165, merge commit `50006af`) |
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

Rules in order (rules `v2.2-rules-r3`): requirement gate, category, **product type** (exact match, BNCS Q5), specification, monthly capacity, MOQ, lead time in days, evidence (CFG-01), price range (CFG-07), then the §9.3 result and preferences.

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

Nothing below is implemented. Each item starts only when its condition is met.

| When | Then | Owners |
|---|---|---|
| BNCS approves the attribute dictionary v0.9.2 (D-29, v1.3-C6) | **PR A, engine and contract:** an allowlist of the five approved keys (`spec.product_form`, `spec.grade`, `spec.moisture_content`, `spec.extraneous_matter`, `spec.packaging_type`) and their operators; a `reason_code` on each finding, separate from the outcome; PCT_MASS range and precision checked in the engine itself; grade compared only with its scheme. Tests for each, plus the evaluation pack's ELIGIBLE and per-attribute cases (P-01, P-02). New contract and rules versions. | Alok |
| The approval is recorded **and** the evidence fields and the evidence-to-criterion link exist at the source | **PR B, evidence:** the 90-day rule from `test_date` to the evaluation date (`EVIDENCE_EXPIRED`), lot and subject scope (`EVIDENCE_SCOPE_MISMATCH`), the evidence metadata fields, and matching by `evidence_id`, `criterion_id`, `subject_type`, `subject_id` instead of document names (APR-18, contract O-11) | Vishal (data), Abhishek (API), then Alok |
| Vishal adds a dictionary version field to `MatchRun` | **PR C:** Django sends the approved dictionary version or hash with each run (sign-off condition B5) | Vishal, then Alok |
| Vishal's requirement version table merges (ISSUE-042) | Each run is linked to its requirement version row in the same transaction; the contract's `requirement_version` integer stays unchanged | Vishal (model), Alok (services) |
| Ajendra and Abhishek decide on engine service authentication, and Aryan records it in ARCHITECTURE §9 (ISSUE-048) | The shared-secret header proposed in contract O-3, as a FastAPI dependency in `ai_matching/api/dependencies.py`, and the client side in `ai_engine_client.py` | Alok, Abhishek |
| BNCS answers the CFG-01 policy check (whole evidence item or one criterion) | If one criterion: `criterion_id` in `EvidencePayload` and a contract change (contract O-7) | Aryan, Adrika, then Alok |
| BNCS answers the run-granularity reading (evaluation pack §4, P-05) | If "no": changes to models, API and UI, not to the engine | Vishal, Abhishek, Priyanka |

The conditions behind PRs A to C are the ones in Alok's technical sign-off on the v0.9.2 files (24 December 2026, conditions A1 to A7, B5, C6 and T1). A1, the product type gate, is already on `main`.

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
- The engine accepts any caller on the internal Compose network (ISSUE-048, §6).
- Registry units still offer `BOXES`, `CONTAINERS`, `WEEKS` and `MONTHS`, and country fields default to "India" and "China" (Vishal, NEW-04). The engine gives Unknown or a quality flag for them; it never converts.
- The Reviewer "confirm evidence failure" control is not in the UI yet (Priyanka, NEW-28); the backend action exists.
- Vishal's `seed_demo` stores its demo mismatch rule as `PRODUCT_TYPE_MISMATCH`; the engine's rule code is `PRODUCT_TYPE`.
- One QA test, `test_w5_failure_becomes_failed_run_with_no_results_and_audit[unreachable]`, fails on local Windows (the error code is `matching_engine_timeout` instead of `matching_engine_unavailable`) and passed in Linux CI for PR #165. It does not reach the engine ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §6.2).
- Evidence so far is local SQLite plus CI on PostgreSQL. Docker Compose, Playwright and the UI journey (AC-25, P-04) were not run by C7.

## 9. Recommendations for Phase 2

Technical recommendations only. Business rules, attributes and limits need BNCS approval first.

- Deliver PRs A to C in §6 in that order once approved, each with its tests and a new contract and rules version.
- Decide and implement engine service authentication before any shared or hosted environment.
- Store structured criteria and declared attributes at the source, so that real requirements can reach `ELIGIBLE` without free text (contract O-1).
- Run the engine and Django matching suites against PostgreSQL locally (Compose `db`), not only in CI.
- Adding a product type or activating a category after a BNCS decision touches three places that must agree: the engine's `PRODUCT_TYPE_CODES_BY_CATEGORY` and `ACTIVE_CATEGORY_CODES` (`ai_matching/core/constants.py`), Django's `ACTIVE_CATEGORY_CODE` (`apps/matching/schemas/matching_request.py`; checked by `test_active_category_agrees_with_the_engine`), and Vishal's `ProductTypeCode` choices on the registry models, with a migration.
