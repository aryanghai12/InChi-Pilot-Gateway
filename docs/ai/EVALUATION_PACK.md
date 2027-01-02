# Deterministic Matching Engine Evaluation Pack

> **Interim engine-level test evidence — not final acceptance evidence.** BNCS reviewed the December draft and required changes (December 2026). This version applies the changes that can be made now. The rest are listed in §6 as pending, with what each one waits for.

| | |
|---|---|
| **Requirements** | M6-AC7, M11-AC8 (as corrected by D-21 and D-26); Baseline v2.2 AC-12 to AC-18, AC-23, AC-25; BNCS CFG directions; Configuration Request v1.3 |
| **Owner** | Alok Tiwari (C7). Reviewers: Harish (C8, cases and expected results; reviewed the 17 Dec 2026 draft; **review of the application-level cases EV-13, EV-25 and EV-27 and of the EV-18 product type cases pending before resubmission**) and Aryan (C1, route to BNCS) |
| **What is evaluated** | The Baseline v2.2 **deterministic rules engine** and its Django integration. No AI capability is evaluated: there is no model, score, weight, ranking, confidence percentage, semantic similarity or fallback engine (D-05, D-21, D-26, D-28). |
| **Versions** | Contract `0.8.0`, rules `v2.2-rules-r8` (`NEW-54`, 1 Jan 2027: four conditionally approved non-grade v0.9.2 attributes behind `MATCHING_DICTIONARY_ENABLED`, off by default). Previously `0.7.0` / `v2.2-rules-r7` (`NEW-40`, APR-48: 90-day lab validity, tested lot, `MISSING_EVIDENCE` / `EVIDENCE_EXPIRED` / `EVIDENCE_SCOPE_MISMATCH`), `0.6.0` / `v2.2-rules-r6` (`NEW-51`: `PRODUCT_TYPE_MISSING`, `PRODUCT_TYPE_MISMATCH`), `0.5.0` / `v2.2-rules-r5` (APR-15, PR #186), `v2.2-rules-r4` (APR-43 clarification 1, PR #185) and `v2.2-rules-r3` (product type gate, PR #165). Earlier runs used `0.4.0` / `v2.2-rules-r2`. |
| **Data** | Synthetic only, labelled "Synthetic" |
| **Tests** | Engine level: [`backend/ai_matching/tests/test_evaluation_pack.py`](../../backend/ai_matching/tests/test_evaluation_pack.py). Application level (Django endpoint, database, real engine in-process): [`backend/apps/matching/tests/test_evaluation_pack_api.py`](../../backend/apps/matching/tests/test_evaluation_pack_api.py). |

## 1. Response to the BNCS review

| # | BNCS correction | Status | Where |
|---|---|---|---|
| 1 | Rename to "Deterministic Matching Engine Evaluation Pack"; not an AI evaluation pack | Done | Title and the "What is evaluated" row |
| 2 | EV-13: an evidence criterion without an approved assurance level keeps the requirement out of READY_FOR_MATCHING, so no run is created; UNKNOWN only as the defence for legacy data | Done | EV-13 (§3.2), application level |
| 3 | Product type a mandatory structured registry field; black pepper against a cumin requirement gives Product Type FAIL and NOT_ELIGIBLE; update EV-18 | **Done in the engine and the Django integration, merged in PR #165 (merge commit `50006af`, on `main` by 24 Dec 2026).** `product_type_code` on product and requirement (Vishal, PR #159) and the API and Ready gate (Abhishek, PR #160) are on `main`; PR #165 added the engine gate (contract `0.5.0`, rules `v2.2-rules-r3`) and sends both values. Post-merge regression: [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §6. EV-18 is back in the tests at engine and application level. The product and buyer requirement forms ask for the product type (Priyanka, PR #155). Aryan recorded the decision on 24 Dec 2026 (BNCS Q5, CRQ-004). | EV-18 (§3.1), §6 P-03 |
| 4 | Actual cumin and black pepper ELIGIBLE, INFORMATION_REQUIRED and NOT_ELIGIBLE cases; ELIGIBLE with preference evaluation | INFORMATION_REQUIRED and NOT_ELIGIBLE: done (EV-01 to EV-17, both products). **ELIGIBLE: pending** BNCS activation of the dictionary attributes, because until then the specification is always UNKNOWN (§2). | §3.1, §6 P-01 |
| 5 | PASS, FAIL and UNKNOWN cases for each approved attribute | **Done in tests with the switch on** for the four conditionally approved non-grade attributes (EV-30). **Live cases pending** BNCS activation (APR-14). Grade is not built: BNCS has not confirmed its standard | EV-30 (§3.3), §6 P-02 |
| 6 | One immutable run = one requirement version against one supplier-product snapshot; batch runs, separately traceable candidates | **Decided:** BNCS approved this model with binding conditions on 30 Dec 2026 (APR-46) | §4 |
| 7 | Separate the fixed as-of date from the true execution timestamp | Done | EV-27 (§3.3), §5 |
| 8 | D-26 through the application endpoint and persistent storage | Done | EV-25 (§3.3), application level |
| 9 | AC-25 through the integrated application, including the UI | **Pending:** the matching screen against the live API (Priyanka) and the end-to-end UI run (Harish) | §6 P-04 |
| 10 | Repository PR with the test file, the pack, the head commit SHA, the command and fresh CI output | This document and both test files are in the PR; the head SHA and the CI run of that commit are in the PR description | §7 |
| 11 | Re-run in the approved CI environment | CI runs both files on PostgreSQL (`ci.yml`: `pytest apps`, `pytest ai_matching/tests`); the latest run is linked in §7. Earlier local runs are supporting developer evidence only ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md)) | §7 |
| 12 | Inter 12-point, black, white and grey | **Re-exported, 23 Dec 2026.** With Inter now installed, the Word file was rebuilt in Inter 12 pt (code in Consolas), black, white and grey only, with repeated table headers. The PDF is saved from it, and its embedded fonts are checked, before resubmission. | n/a |

## 2. Why no cumin or black pepper candidate is ELIGIBLE yet

BNCS **conditionally approved** the CFG-06/CFG-11 attribute dictionary v0.9.2 for cumin seeds and black pepper on 31 December 2026 (APR-14, D-29, [31 Dec record](../governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md)). Its four non-grade attributes are built in the engine but **not active**: `MATCHING_DICTIONARY_ENABLED` stays off until BNCS verifies the files and confirms the definitions and evidence mappings. The forms, API and storage for these attributes are in PR #220, also switched off (NEW-54). Until activation, a requirement's specification is free text, and rule 3 gives UNKNOWN (CFG-02). Under v2.2 §9.3 the best possible result is INFORMATION_REQUIRED. This is the approved behaviour, not a defect. The ELIGIBLE path itself is shown by the v2.2 §11 worked example A in its own category (§3.4).

## 3. Cases

**Baseline buyer:** 10 METRIC_TONNE, delivery within 30 days, a mandatory test report with assurance level `presence`, category `AGRICULTURE_FOOD`, the product type of the product under test (`CUMIN_SEEDS` or `BLACK_PEPPER`), target market CN.
**Baseline supplier:** 20 METRIC_TONNE a month, MOQ 5, lead time 21 days, USD 2,500–2,800 FOB per tonne, a source-checked test report, origin IN, the same product type as the buyer.

Each case changes one thing from the baseline. The expected result was written before the run. "Level" says where the case is verified:
- **Engine:** the engine's rule plan and request schema are called directly.
- **Engine API:** an HTTP request to the engine's own endpoint, `POST /match`.
- **Application:** the Django endpoint `POST /api/v1/matching/runs/` and the database, with the real engine in-process.

### 3.1 Results and findings (engine level; EV-01 to EV-17 run once for each product)

Preferences are not evaluated in any of these cases, because no result is ELIGIBLE (AC-15).

| ID | Case | Rule | Expected finding | Expected result |
|---|---|---|---|---|
| EV-01 | Baseline | All | Category, product type, capacity, MOQ, lead time, evidence PASS; specification UNKNOWN | INFORMATION_REQUIRED |
| EV-02 | Each product against its own requirement | 3 | Specification UNKNOWN (free text); product type PASS | INFORMATION_REQUIRED for both |
| EV-03 | MOQ 15 tonnes, above the 10 requested | 5 | FAIL | NOT_ELIGIBLE |
| EV-04 | Monthly capacity 8 tonnes, below 10 | 4 | FAIL | NOT_ELIGIBLE |
| EV-05 | Lead time 45 days, above the 30 allowed | 6 | FAIL | NOT_ELIGIBLE |
| EV-06 | Buyer maximum USD 3,000; supplier USD 3,200–3,500 | 8 | FAIL (CFG-07) | NOT_ELIGIBLE |
| EV-07 | Expired report with a Reviewer-confirmed failure (reason and audit event) | 7 | FAIL (CFG-01) | NOT_ELIGIBLE |
| EV-08 | Capacity stated per year | 4 | UNKNOWN; no period conversion (CFG-08) | INFORMATION_REQUIRED |
| EV-09 | MOQ 5,000 KILOGRAM against tonnes | 5 | UNKNOWN; no unit conversion (CFG-03) | INFORMATION_REQUIRED |
| EV-10 | Lead time 3 WEEKS | 6 | UNKNOWN; not converted to days (CFG-09) | INFORMATION_REQUIRED |
| EV-11 | Report expired, no Reviewer confirmation | 7 | UNKNOWN, never FAIL from the engine (CFG-01) | INFORMATION_REQUIRED |
| EV-12 | Criterion asks for `source_check`; report received but unverified | 7 | UNKNOWN (CFG-01) | INFORMATION_REQUIRED |
| EV-13 legacy defence | Legacy criterion with no assurance level reaches the engine | 7 | UNKNOWN (v1.3-C3); the acceptance case is EV-13 in §3.2 | INFORMATION_REQUIRED |
| EV-14 | Presence level with a declaration permitted; supplier self-declared. From rules `v2.2-rules-r5` the level is stated separately (APR-15); a declaration permission alone is Unknown (engine test `test_declaration_permitted_alone_is_not_an_assurance_level`) | 7 | PASS (CFG-01, APR-15) | INFORMATION_REQUIRED |
| EV-15 | Buyer maximum USD 3,000; supplier USD 2,500–2,800 | 8 | PASS (CFG-07) | INFORMATION_REQUIRED |
| EV-16 | Buyer maximum USD 3,000; supplier USD 2,800–3,200 (overlap) | 8 | UNKNOWN (CFG-07) | INFORMATION_REQUIRED |
| EV-17 | Supplier quotes in EUR | 8 | UNKNOWN; no currency conversion (AC-17) | INFORMATION_REQUIRED |
| EV-18 | Black pepper offered against a cumin requirement, and the reverse | Product type | **Product Type FAIL** (BNCS Q5); preferences not evaluated even when all are met | **NOT_ELIGIBLE** |
| EV-18 missing | Product with no product type, or one that is not an exact code (`CUMIN`, `cumin_seeds`) | Product type | **FAIL**, never UNKNOWN (BNCS exception to "missing = Unknown") | **NOT_ELIGIBLE** |
| EV-18 control | Same product type on both sides | Product type | PASS | As the other findings decide |
| EV-18 requirement | Requirement in `AGRICULTURE_FOOD` with no or an invalid product type | Product type | Refused before evaluation: 422 `requirement_incomplete` (`requirement.product_type_code`); no result. The demand Ready gate already refuses it. | No run result |
| EV-18 never Preferred | `product_type_code` configured as a mandatory criterion, a structured preference or a free-text preference | Product type | Refused (422 `validation_error`) | No run result |

### 3.2 Scope, gates and manipulated input

| ID | Case | Expected behaviour | Level |
|---|---|---|---|
| EV-13 | Mandatory evidence criterion without an assurance level | `mark-ready` is refused (400, `required_evidence`); the requirement stays Draft; `POST /api/v1/matching/runs/` is refused (400); no run, no audit event, no engine call. Control: with `verification: presence` the same requirement becomes Ready. Legacy Ready data without a level gives UNKNOWN, never PASS. | Application |
| EV-19 | A frozen shrimp candidate (Marine Products, Phase 2) in a cumin run | Not included, `category_not_active`; no eligibility result (v1.3-C4) | Engine |
| EV-20 | A requirement in Marine Products | Blocked before evaluation, `category_not_active` (v1.3-C4) | Engine |
| EV-21 | A requirement in Draft | Refused; no run (AC-12, v1.3-C2) | Engine; also through the application in `test_api.py` (`test_blocked_preconditions_return_400_and_create_nothing`) |
| EV-22 | A mandatory `origin_country` criterion | Engine: the rule plan refuses it (CFG-10). Engine API: HTTP 422, `validation_error`, error envelope only, no result | Engine and engine API |
| EV-23 | An unknown field injected into a candidate | Engine: the schema rejects it. Engine API: HTTP 422, `validation_error`; the injected value is not echoed. The application builds the engine payload itself, so the field cannot be injected through it. | Engine and engine API |
| EV-24 | Supplier origin written as "India" | Flagged `legacy_free_text_value`, never mapped to IN (CFG-12) | Engine |

### 3.3 Run behaviour

| ID | Case | Expected behaviour | Level |
|---|---|---|---|
| EV-18 application | Black pepper product against a cumin requirement, and a product with no product type, through `POST /api/v1/matching/runs/` | Both product types reach the engine; the stored result is NOT_ELIGIBLE with a Product Type FAIL finding. A matching product type gives PASS. | Application |
| EV-25 | Rule evaluation fails during a run | Engine: error, no result for any candidate, no fallback. Application: a stored Failed run with no results; requirement and rules versions and input versions kept; the engine's `MER-` error reference; the safe message only; an audit event (`failure`) with the reference. An authorised retry creates a new completed run, and the failed run is unchanged (D-26). | Engine and application |
| EV-26 | Four candidates, two in each of two result groups, in all 24 input orders | Identical output for every order: grouped by result, then supplier ID, then candidate ID, including within a group; no ranking (D-05) | Engine |
| EV-27 | Versions and time | Engine: the response carries contract `0.8.0`, rules `v2.2-rules-r8`, `dictionary_version` (`""` when off; `"v0.9.2"` when active) and the as-of evaluation date fixed by the request (fixture 2026-12-01). Application: the stored run's `started_at`/`finished_at` are the true execution time in UTC, separate from `evaluation_date` (§5), with `contract_version`, `dictionary_version`, and immutable requirement/supplier/product/evidence snapshots (`NEW-50`, APR-46). | Engine and application |
| EV-28 | Product type reason codes (`NEW-51`, APR-20 A7) | Missing candidate `product_type_code` emits `PRODUCT_TYPE_MISSING`; invalid or different emits `PRODUCT_TYPE_MISMATCH`; both are `FAIL` / `NOT_ELIGIBLE` and never excluded | Engine and application |
| EV-29 | Lab report 90-day validity, lot scope and reason codes (`NEW-40`, APR-48) | `test_date` day 0–90 passes; day 91+ gives `UNKNOWN` / `EVIDENCE_EXPIRED`; future `test_date` is invalid (`UNKNOWN`); wrong lot gives `UNKNOWN` / `EVIDENCE_SCOPE_MISMATCH`; missing evidence gives `UNKNOWN` / `MISSING_EVIDENCE` | Engine and contract |
| EV-30 | Guarded v0.9.2 non-grade attributes (`NEW-54`, APR-14) | Switch OFF by default: existing runs unchanged and `dictionary_version == ""`. Switch ON: only `spec.product_form`, `spec.packaging_type`, `spec.moisture_content`, `spec.extraneous_matter` accepted (`0.0–100.0` `PCT_MASS`, 1 decimal, v0.9.2 vocab); `spec.grade` and unknown keys refused (422); `MatchRun.dictionary_version == "v0.9.2"` | Engine and application |

### 3.4 Already covered by the main suites (not duplicated)

| Area | Tests |
|---|---|
| ELIGIBLE path with preferences "Met X of Y" | v2.2 §11 worked examples A (ELIGIBLE), B and C in their own categories: `test_pipeline.py` `WorkedExampleTests`; `AcceptanceCriteriaTests` (AC-13 to AC-15) |
| Boundary values | `test_eligibility.py`: `test_moq_equal_to_quantity_passes`, `test_capacity_meeting_quantity_passes_and_below_fails`, `LeadTimeTests.test_within_and_beyond_maximum`, `MonthlyCapacityTests.test_window_boundaries`; `test_pipeline.py`: `test_cfg07_price_range_against_buyer_maximum` |
| CFG-01 evidence | `test_eligibility.py` `RequiredEvidenceTests`; `test_pipeline.py` `EvidenceAssuranceLevelTests`; end to end `apps/matching/tests/test_confirmed_failure_flow.py` |
| Prefilter and readiness per product (CFG-05, v1.3-C1, C5) | `apps/matching/tests/test_views.py`; through the API `test_api.py` `test_prefilter_report_lists_excluded_candidates` |
| Dispositions (M7) | `apps/matching/tests/test_dispositions_api.py` |
| Explanations | `test_explanation_states_why_and_has_no_score_or_percentage` |

## 4. Match run granularity (decided, APR-46)

BNCS directed: "one immutable match run represents one buyer-requirement version against one supplier-product snapshot. A batch may initiate multiple individual runs, but candidate records must remain separately traceable."

**Approved by BNCS with binding conditions on 30 December 2026** (APR-46, [30 Dec record](../governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §3): `MatchRun` is the **batch**: one requirement version against the admitted candidates of one request. Each `MatchResult` is the **immutable individual run** the direction describes: one requirement version × one supplier-product snapshot, with its own input versions (supplier version, product version, the assessment and its version), its own findings and explanation, and its own disposition history. Candidates left out are listed on the batch with a reason. A changed input needs a new batch (v2.2 AC-21).

The conditions are tracked in NEW-50. Each new run stores its contract, rules and dictionary versions, and each result links to the exact supplier and product versions and keeps the evidence state it used (PRs #204, #207 and #214). **Remaining:** Alok demonstrates the model, and Albert records the verification.

## 5. As-of date and execution timestamp

| Field | Meaning |
|---|---|
| `evaluation_date` | The **as-of date** the rules are applied on (evidence expiry is judged against it). In the application it is the run's own date (`timezone.localdate()`, UTC). Engine-level tests pass a **fixed fixture date** (2026-12-01) so they repeat exactly. |
| `started_at`, `finished_at` | The **true execution time** of the stored run, in UTC (`TIME_ZONE = "UTC"`, `USE_TZ = True`). **BNCS's `executed_at_utc` is the stored field `MatchRun.started_at`** (UTC); `finished_at` is when the run completed or failed. Both are returned by the API. |

## 6. Pending

| ID | Item | Waiting on | What changes |
|---|---|---|---|
| P-01 | ELIGIBLE cases for cumin seeds and black pepper, with preference evaluation | BNCS activation of dictionary v0.9.2 (APR-14; conditionally approved 31 Dec 2026). The attribute forms, API and storage are in PR #220 (NEW-54) | Live cases with active attributes that PASS; preferences are evaluated |
| P-02 | PASS, FAIL and UNKNOWN cases for each approved attribute | Tests with the switch on: **done** for the four non-grade attributes (EV-30, `DictionaryAttributeTests`). Live cases: same as P-01. Grade waits for BNCS to confirm its standard | One live case per outcome per active attribute |
| P-03 | Product type (EV-18: Product Type FAIL, NOT_ELIGIBLE) | **Done.** Engine and integration (PR #165; fields #159, API and Ready gate #160; form inputs #155); BNCS Q5 recorded by Aryan as CRQ-004 (24 Dec 2026) | EV-18 in the tests (done); the forms let users record it (done) |
| P-04 | AC-25 through the integrated application, including the UI | Owners: Priyanka (matching screen against the live API) and Harish (end-to-end UI run); `seed_demo` (Vishal, done). Target date to be agreed with Aryan. | The same journey shown through the UI |
| P-05 | Run granularity | **Decided** (APR-46, 30 Dec 2026; §4). Remaining: Alok's demonstration and Albert's verification (NEW-50) | The verification is recorded |
| P-06 | Final acceptance run | Engine and integration work for `NEW-50`, `NEW-51`, `NEW-40` and `NEW-54` (off by default) is merged on `main` (`bf73822`, contract `0.8.0`, rules `v2.2-rules-r8`). Latest PostgreSQL CI evidence is recorded in §7 and [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §8 ([CI run 53237169662](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/53237169662?pr=218), tested SHA `9f0c1bdcbf9b0e87c9573c6edbee596d365f7639`). **Pending:** final-build verification by Harish and the open live/UI cases (`P-01`, `P-02`, `P-04`, plus BNCS activation of APR-14). | §7 updated with the PostgreSQL CI evidence |

## 7. How to run

From `backend/`, with `REQUIRE_ENGINE_TESTS=1`:

```text
python -m pytest ai_matching/tests/test_evaluation_pack.py -v
python -m pytest --ds=config.settings apps/matching/tests/test_evaluation_pack_api.py -v
```

| Case | Test |
|---|---|
| EV-01 to EV-17 (incl. EV-13 legacy defence) | `test_evaluation_pack.py` `EvaluationOutcomeCases.test_outcome_cases_for_both_products` (one subtest per case and product) |
| EV-02 | `EvaluationOutcomeCases.test_ev02_no_cumin_or_black_pepper_candidate_is_eligible_before_the_dictionary` |
| EV-18 | `test_evaluation_pack.py` `ProductTypeCases` (mismatch both ways, missing and unrecognised, control, preferences, requirement side, never Preferred); `test_evaluation_pack_api.py`: `test_ev18_product_types_reach_the_engine_and_a_match_passes`, `test_ev18_mismatched_product_type_is_not_eligible_through_the_endpoint`, `test_ev18_product_without_a_product_type_is_not_eligible` |
| EV-13 | `test_evaluation_pack_api.py`: `test_ev13_no_assurance_level_blocks_ready_and_creates_no_run`, `test_ev13_with_an_assurance_level_the_same_requirement_becomes_ready`, `test_ev13_legacy_ready_requirement_reaching_the_engine_gives_unknown` |
| EV-19 to EV-24 | `EvaluationScopeAndInputCases` (EV-22 and EV-23 at engine and engine API level) |
| EV-25 | `EvaluationRunCases.test_ev25_forced_failure_returns_no_results`; `test_ev25_d26_failed_run_through_the_endpoint_then_authorised_retry` |
| EV-26 | `EvaluationRunCases.test_ev26_order_is_neutral_and_independent_of_input_order` (24 subtests) |
| EV-27 | `EvaluationRunCases.test_ev27_run_records_versions_and_evaluation_date`; `test_ev27_execution_time_is_recorded_separately_from_the_as_of_date`; `test_requirement_snapshot.py::ResultSnapshotAndValidationTests` |
| EV-28 | `test_contract.py::test_product_type_reason_codes_round_trip_through_real_engine`; `test_evaluation_pack_api.py` (`test_ev18_*`) |
| EV-29 | `test_eligibility.py` (lab report day 0/90/91, future `test_date`, lot mismatch, `MISSING_EVIDENCE`); `test_contract.py::test_lab_report_validity_and_lot_reason_codes_round_trip_through_real_engine` |
| EV-30 | `test_eligibility.py::DictionaryAttributeTests`; `test_contract.py::test_dictionary_switch_off_by_default_and_stores_version_only_when_on`; `test_requirement_snapshot.py::test_saved_match_run_records_dictionary_version_only_when_switch_is_on` |

**PostgreSQL CI run (2 January 2027, contract `0.8.0`, rules `v2.2-rules-r8`, `REQUIRE_ENGINE_TESTS=1`):** [CI run 53237169662](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/53237169662?pr=218) on tested SHA `9f0c1bdcbf9b0e87c9573c6edbee596d365f7639` (on `main` `bf73822`) → backend apps `602 passed`; matching engine `221 passed`; QA cross-stack `308 passed, 5 skipped` (all 5 skips are pre-existing blocked items in `e2e/backend/test_week4_workflows.py`; see [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §8); database regression `11 passed`; frontend, e2e, Ruff, OpenAPI drift, and security checks passed. **Pending:** final-build verification and open live/UI cases (`P-01`, `P-02`, `P-04`).

## 8. Limitations

- No cumin or black pepper candidate can be ELIGIBLE in a live run until BNCS activates the dictionary attributes (§2).
- Product type is compared from contract `0.5.0`, and the product and requirement forms ask for it (PR #155).
- The evidence covers the engine, its API and the Django endpoint with storage; not the UI.
- These are behaviour checks on small synthetic cases, not an accuracy evaluation; the engine has nothing probabilistic to measure.
