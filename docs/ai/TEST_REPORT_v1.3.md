# Matching Engine Test Report — Configuration v1.3 (pre-merge and post-merge)

| | |
|---|---|
| **Purpose** | The "referenced test report" for the Configuration Request v1.3 closure package ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md) §1A), for the C7 matching code. |
| **Runs** | §1–§3: 14 December 2026, PR #130 branch **before merge**. **§4: 16 December 2026, after PR #130 merged:** on `main` at `379b814`, then with the versions finalised (v1.3-C8). **§5: 22 December 2026, integration** on `main` at `6f81990`, after the storage and API merged, then with the last semantic files removed (NEW-29). **§6: 24 December 2026, post-merge regression of contract `0.5.0`** on `main` at `c54f264`, after PR #165 merged (contract O-10). **§7: 25 December 2026, final regression** on `main` at `1311507` and with the follow-up branch `fix/alok-issues-2026-12-25`. |
| **Versions under test** | Pre-merge and on `main`: rules `v2.2-rules-r2-proposed`, contract `0.4.0-proposed`. Finalised: rules `v2.2-rules-r2`, contract `0.4.0`. §6: contract `0.5.0`, rules `v2.2-rules-r3`. §7: contract `0.5.0`, rules `v2.2-rules-r5`. §8: contract `0.8.0`, rules `v2.2-rules-r8`. |
| **Environment** | §1–§7: local Windows, Python 3.12 virtual environment with `backend/requirements-dev.txt` and `backend/ai_matching/requirements-dev.txt`; Django on SQLite (`USE_SQLITE=True`); `REQUIRE_ENGINE_TESTS=1`. |
| **Not run** | §1–§7: PostgreSQL (so the audit-immutability trigger is not exercised), Docker Compose, Playwright E2E. §8 adds a PostgreSQL CI run and a local Docker Compose smoke check. |

## 1. Commands and results

All commands run from `backend/`.

| Command | Result |
|---|---|
| `python -m pytest ai_matching/tests -q` | 195 passed, 2 skipped (the opt-in real-embedding-model tests, out of MVP scope) |
| `python -m pytest --ds=config.settings apps/matching -q` | 114 passed (includes the contract tests against the real engine) |
| `python -m pytest --ds=config.settings apps -q` | 289 passed |
| `python -m ruff check ai_matching apps/matching` | All checks passed |

## 2. What the suites show (v1.3 acceptance behaviour)

| Behaviour | Tests (file → test) |
|---|---|
| **PASS** paths | `test_pipeline.py` → `WorkedExampleTests.test_example_a_eligible_engineering_component`, `test_cfg07_price_range_against_buyer_maximum` ("range within"); `test_eligibility.py` → `CategoryFitTests.test_same_code_passes`, `MonthlyCapacityTests.test_monthly_capacity_is_compared` |
| **FAIL** paths (structured, comparable contradiction only) | `test_pipeline.py` → `test_example_c_not_eligible_for_this_requirement` (MOQ), `test_different_code_in_active_categories_is_a_category_fail`, `test_cfg07_*` ("minimum above"); `test_eligibility.py` → `test_reviewer_confirmed_failure_is_the_only_evidence_fail` |
| **UNKNOWN** paths | `test_pipeline.py` → `test_example_b_information_required_shelf_stable_food`, `test_ac16_*`, `test_ac17_*`, `EvidenceAssuranceLevelTests`, `test_unrecognised_candidate_category_is_evaluated_as_unknown_not_excluded`; `test_eligibility.py` → `test_weeks_or_months_on_both_sides_are_unknown_not_compared`, `test_other_or_missing_period_is_unknown_not_converted`, `test_engine_never_invents_a_confirmed_failure` |
| **D-26 failure handling** | `test_pipeline.py` → `test_forced_rule_failure_raises_and_returns_no_results`, `test_failure_on_a_later_candidate_still_returns_nothing`; `test_api.py` → `test_forced_engine_failure_returns_reference_and_no_results`; `apps/matching/tests/test_views.py` → `test_engine_error_becomes_failed_outcome_with_engine_reference_and_no_results`, `test_failed_run_persisted_with_no_results_and_audit_with_error_reference`, `test_retry_after_failure_is_a_new_independent_run`, `test_response_*_fails_the_run` (#119), `test_contract.py` → `test_malformed_*` (#120) |
| Requirement not Ready: blocked, no run | `test_pipeline.py` → `test_ac12_requirement_not_ready_creates_no_run`; `test_views.py` → `test_not_ready_requirement_creates_no_run` |
| v1.3: active category; Phase 2 blocked or excluded, never a Category Fail | `test_pipeline.py` → `ActiveCategoryTests`; `test_views.py` → `test_requirement_in_phase2_category_creates_no_run`, `test_engine_not_included_candidate_is_recorded_without_a_result`; `test_contract.py` → `test_requirement_in_phase2_category_is_refused_by_the_engine`, `test_active_category_agrees_with_the_engine` |
| v1.3: readiness from the assessment linked to the exact product | `test_views.py` → `LatestAssessmentTests` (including `test_reads_linked_products_from_the_real_model`), `test_assessment_cited_for_another_product_does_not_count`; `test_services.py` → `test_assessment_lookup_by_product` |
| v1.3: undefined evidence assurance level → Unknown | `test_pipeline.py` → `EvidenceAssuranceLevelTests`; `test_contract.py` → `test_undefined_evidence_assurance_level_is_unknown_through_the_engine`; `test_views.py` → `test_unrecognised_assurance_level_is_undefined_not_presence` |
| v1.3: Complete = Active through a versioned mapping | `test_views.py` → `test_supplier_status_mapping_version_is_recorded`, `test_draft_supplier_is_not_included`, `test_archived_supplier_is_not_included` |
| Determinism | `test_pipeline.py` → `test_deterministic` |

## 3. Known limitations at the time of the run

- No `MatchRun`/`MatchResult` models exist yet (DEP-04, Vishal). Persistence is tested through a test persister that implements the agreed `MatchRunPersister` interface.
- No matching API endpoint exists yet (Abhishek). The service layer it will call is what is tested.
- The demand readiness gate does not yet refuse an evidence criterion without an assurance level (Abhishek/Vishal). The engine's Unknown behaviour for such legacy data is tested.
- No price-unit field exists on `Product` or `BuyerRequirement`, so in real data a buyer target price is always Unknown (Vishal).

## 4. Post-merge regression (v1.3-C8), 16 December 2026

PR #130 merged into `main`. The branch for this work was created from `main` at `379b814` after `git pull` (read from the local branch log; no other commit was in between).

### 4.1 On `main` at `379b814`, unchanged

| Command (from `backend/`) | Result |
|---|---|
| `python -m pytest ai_matching/tests -q` | 197 passed, 2 skipped (the two skips are the opt-in real-embedding-model tests, removed in §4.2) |
| `python -m pytest --ds=config.settings apps/matching -q` | 115 passed |
| `python -m pytest --ds=config.settings apps -q` | 295 passed |
| `python -m ruff check ai_matching apps/matching` | All checks passed (Ruff 0.17.7) |

### 4.2 With the versions finalised and the semantic module removed (NEW-29)

Changes: `0.4.0-proposed` → `0.4.0` and `v2.2-rules-r2-proposed` → `v2.2-rules-r2` on both sides, with no change to any rule or field; the unapproved semantic module removed (D-28). The tests removed with it were the similarity, embedding-provider and real-model tests and the embedding-text tests; tests were added that the module, its settings and its `/health` fields are gone.

| Command (from `backend/`) | Result |
|---|---|
| `python -m pytest ai_matching/tests -q` | 158 passed, 0 skipped |
| `python -m pytest --ds=config.settings apps/matching -q` | 115 passed |
| `python -m pytest --ds=config.settings apps/matching apps/accounts/tests/test_security_posture.py -q` | 177 passed (Ajendra's security tests, including `test_sec_19`, still pass) |
| `python -m pytest --ds=config.settings apps -q` | 295 passed |
| `python -m ruff check ai_matching apps/matching` | All checks passed |

### 4.3 The four behaviours v1.3-C8 names, run by test name on the finalised versions

| Behaviour | Tests (as listed in §2) | Result |
|---|---|---|
| **PASS** | `test_example_a_eligible_engineering_component`, `test_cfg07_price_range_against_buyer_maximum`, `test_same_code_passes`, `test_monthly_capacity_is_compared` | 4 passed |
| **FAIL** (structured, comparable contradiction; Reviewer-confirmed evidence failure) | `test_example_c_not_eligible_for_this_requirement`, `test_different_code_in_active_categories_is_a_category_fail`, `test_reviewer_confirmed_failure_is_the_only_evidence_fail` | 3 passed |
| **UNKNOWN** | `test_example_b_information_required_shelf_stable_food`, `EvidenceAssuranceLevelTests`, `test_weeks_or_months_on_both_sides_are_unknown_not_compared`, `test_other_or_missing_period_is_unknown_not_converted`, `test_engine_never_invents_a_confirmed_failure`, `test_ac16_*`, `test_ac17_*` | 18 passed |
| **D-26 failure handling**, engine | `test_forced_rule_failure_raises_and_returns_no_results`, `test_failure_on_a_later_candidate_still_returns_nothing`, `test_forced_engine_failure_returns_reference_and_no_results` | 3 passed |
| **D-26 failure handling**, Django | `test_engine_error_becomes_failed_outcome_with_engine_reference_and_no_results`, `test_failed_run_persisted_with_no_results_and_audit_with_error_reference`, `test_retry_after_failure_is_a_new_independent_run`, `test_response_*` (#119), `test_malformed_*` (#120) | 14 passed |

On 16 December the limitations in §3 still applied: there was no `MatchRun` storage or matching endpoint yet, so this evidence is at service and engine level. §5 adds the run through the API.

## 5. Integration on `main`, 22 December 2026

Since §4, `main` gained Vishal's storage (`MatchRun`, `MatchResult`, `MatchDisposition`, `ConfirmedEvidenceFailure`, `DjangoMatchRunPersister`, `price_unit`, the product archive state, `seed_demo`) and Abhishek's API (`POST /api/v1/matching/runs/`, `/{id}/retry/`, `/api/v1/matching/dispositions/`, `POST /api/v1/evidence/{id}/confirm-failure/`, the NEW-33 Ready gate). Python 3.12, Ruff 0.17.8, SQLite, `REQUIRE_ENGINE_TESTS=1`, from `backend/`.

### 5.1 On `main` at `6f81990`, unchanged

| Command | Result |
|---|---|
| `python -m pytest ai_matching/tests -q` | 158 passed |
| `python -m pytest --ds=config.settings apps/matching apps/accounts/tests/test_security_posture.py -q` | 226 passed |
| `python -m pytest --ds=config.settings apps -q` | 380 passed |

### 5.2 With `ai_matching/providers/` removed (NEW-29) and the docs updated

| Command | Result |
|---|---|
| `python -m ruff check ai_matching apps/matching/services apps/matching/schemas apps/matching/integrations` | All checks passed |
| `python -m pytest ai_matching/tests -q` | 158 passed |
| Integration: `python -m pytest --ds=config.settings apps/matching/tests/test_api.py apps/matching/tests/test_confirmed_failure_flow.py apps/matching/tests/test_persistence.py apps/matching/tests/test_dispositions_api.py apps/matching/tests/test_contract.py -q` | 73 passed, none skipped |
| NEW-28 Reviewer action: `python -m pytest --ds=config.settings apps/registry/tests/test_confirm_failure_api.py -q` | 14 passed |
| `python -m pytest --ds=config.settings apps/matching apps/accounts/tests/test_security_posture.py -q` | 226 passed |
| `python -m pytest --ds=config.settings apps -q` | 380 passed |

### 5.3 What the integration run shows

| Behaviour | Tests |
|---|---|
| A completed run through the API is stored with its results, versions and audit event | `test_api.py` → `test_completed_run_is_stored_and_returned` |
| Vishal's `seed_demo` creates its demo match runs idempotently and refuses a stored result that does not match | `test_persistence.py` → `test_seed_demo_creates_full_idempotent_issue_029_dataset`, `test_seed_demo_rejects_mismatched_persisted_result` |
| D-26 through the API: a failed run is stored with no results, the safe message and an error reference; retry is a new run | `test_engine_failure_is_a_stored_failed_run_with_a_safe_message`, `test_retry_after_failure_is_a_new_independent_run` |
| AC-12 and v1.3-C2/C4 through the API: a blocked requirement creates no run and no audit event | `test_blocked_preconditions_return_400_and_create_nothing` |
| CFG-05 through the API: not-included candidates are listed with a reason | `test_prefilter_report_lists_excluded_candidates` |
| CFG-01 end to end with the real engine in-process: evidence is UNKNOWN until a Reviewer confirms a failure, then FAIL with the reason and audit event ID | `test_confirmed_failure_flow.py` |
| Dispositions: Reviewer only, never set automatically, not on a failed run, Accept only for ELIGIBLE (M7-AC5), append-only with versions | `test_dispositions_api.py` → `test_only_the_reviewer_records_a_disposition`, `test_no_disposition_is_ever_set_automatically`, `test_result_of_a_failed_run_cannot_have_a_disposition`, `test_accept_only_for_eligible_hold_and_reject_for_any_result`, `test_a_change_is_a_new_version_that_supersedes_the_previous_one` |
| NEW-29: no provider, `sentence_transformers` or `trust_remote_code` in engine code | `NoSemanticModuleTests`; a temporary provider file made it fail (2 failed), and it passed once removed |

These tests are Abhishek's and Vishal's (API and storage) and Alok's (contract); the integration needed no change to C7's code. Not run: PostgreSQL (so the audit-immutability trigger is not exercised), Docker Compose, Playwright, the UI.

## 6. Post-merge regression of contract `0.5.0`, 24 December 2026

PR #165 (the BNCS Q5 product type gate and APR-19, no default evidence condition) merged into `main` as `50006af`; Priyanka's PR #166 followed as `c54f264`. This run is on `main` at `c54f264`, with no local change to any code. Contract `0.5.0`, rules `v2.2-rules-r3`. Python 3.12.8, Ruff 0.17.8, SQLite, `REQUIRE_ENGINE_TESTS=1`, from `backend/`. It answers contract O-10 ("0.5.0 needs a fresh regression on `main` after its PR merges").

### 6.1 Commands and results

| Command | Result |
|---|---|
| `python -m pytest ai_matching/tests -q` | 180 passed, 240 subtests passed |
| `python -m pytest ai_matching/tests/test_evaluation_pack.py -q` | 19 passed, 73 subtests passed (includes `ProductTypeCases`, EV-18) |
| `python -m pytest --ds=config.settings apps/matching/tests/test_evaluation_pack_api.py -q` | 10 passed (EV-13, EV-18, EV-25, EV-27 through the endpoint and the database) |
| `python -m pytest --ds=config.settings apps/matching -q` | 179 passed, 100 subtests passed |
| `python -m pytest --ds=config.settings apps -q` | 425 passed, 444 subtests passed |
| QA suites run by CI: `python -m pytest --ds=config.settings -rs ../e2e/backend/test_controls.py ../e2e/backend/test_week4_workflows.py ../e2e/backend/test_week5_matching.py ../e2e/backend/test_week6_regression.py -q` | 268 passed, 20 skipped, 1 failed (see §6.2) |
| `python manage.py check` | No issues |
| `python manage.py makemigrations --check --dry-run` | No changes detected |
| `python -m ruff check ai_matching apps/matching/services apps/matching/schemas apps/matching/integrations` | All checks passed |

### 6.2 The one QA failure

`test_week5_matching.py::test_w5_failure_becomes_failed_run_with_no_results_and_audit[unreachable]` (Harish's file) expects the error code for an unavailable engine; on this Windows machine the connection attempt times out first, so the outcome carries `matching_engine_timeout`. Re-run alone with `--tb=short`: the assertion that the outcome is `failed` with no response (line 768) passes, and the error-code assertion (line 771) fails; the checks after line 771 are not reached in this run. The engine is never reached, so the test does not exercise the product type change. It fails the same way on `main` locally (this run is on `main`), and CI on Linux passed for PR #165.

### 6.3 What this run shows for `0.5.0`

| Behaviour | Tests |
|---|---|
| Product type exact match: a different, missing or unrecognised candidate `product_type_code` is FAIL and `NOT_ELIGIBLE`; a matching one passes | `test_evaluation_pack.py` → `ProductTypeCases`; `test_evaluation_pack_api.py` → `test_ev18_*`; `test_pipeline.py` → `ProductTypeScopeTests` |
| A requirement in `AGRICULTURE_FOOD` without a valid product type is refused; `product_type_code` can never be a criterion or a preference | `ProductTypeCases`, `ProductTypeScopeTests` |
| APR-19: an evidence item with no recorded condition satisfies no criterion (UNKNOWN) | `test_evaluation_pack_api.py` → `test_apr19_unreviewed_evidence_has_no_default_condition`, `test_apr19_an_explicitly_recorded_condition_is_used` |
| All earlier behaviour unchanged: PASS, FAIL, UNKNOWN, D-26 failed run and retry, prefilter, dispositions | the suites in §4 and §5, all passing in §6.1 |

Not run: PostgreSQL (so the audit-immutability trigger is not exercised), Docker Compose, Playwright, the UI.

## 7. Final regression on `main`, 25 December 2026

After the last matching and co-owner PRs merged: PR #182 (NEW-36, NEW-39 scope, NEW-35), #183 (NEW-34 Ready gate), #185 (rules `v2.2-rules-r4`, APR-43 clarification 1), #186 (rules `v2.2-rules-r5`, APR-15), and #187 to #193. Two runs: **A** on `main` at `1311507` with no local change, and **B** on branch `fix/alok-issues-2026-12-25` (APR-16 text and NEW-04 category codes; no rule result changes). Contract `0.5.0`, rules `v2.2-rules-r5`. Python 3.12.8, Ruff 0.17.8, SQLite, `REQUIRE_ENGINE_TESTS=1`, from `backend/`. Aryan's PR #184 (documentation only) was still open.

### 7.1 Commands and results

| Command | A: `main` at `1311507` | B: with this branch |
|---|---|---|
| `python -m pytest ai_matching/tests -q` | 204 passed | 206 passed (2 new: APR-16 text, D-02 codes) |
| `python -m pytest ai_matching/tests/test_evaluation_pack.py -q` | 19 passed, 73 subtests | 19 passed, 73 subtests |
| `python -m pytest --ds=config.settings apps/matching/tests/test_evaluation_pack_api.py -q` | 10 passed | 10 passed |
| `python -m pytest --ds=config.settings apps/matching -q` | 207 passed | `test_contract.py` 31 passed (2 new: registry and demand categories agree with the engine); the rest is in the `apps` run |
| `python -m pytest --ds=config.settings apps -q` | 516 passed, 14 skipped, 2 failed (§7.2) | 519 passed, 14 skipped, 3 failed (§7.2) |
| QA suites run by CI (`e2e/backend` controls, week 4–6) | 306 passed, 7 skipped, 0 failed | 306 passed, 7 skipped, 0 failed |
| `python manage.py check` | No issues | No issues |
| `python manage.py makemigrations --check --dry-run` | No changes detected | No changes detected |
| `python -m ruff check ai_matching apps/matching`; `ruff format --check` | All checks passed; 70 files already formatted | All checks passed; 70 files already formatted |

The `[unreachable]` QA case that failed on Windows in §6.2 passes in both runs.

### 7.2 The failures: Vishal's dashboard tests, intermittent on Windows

Every failure is in `apps/dashboard/tests/test_dashboard.py` (Vishal's NEW-35 readiness counts), and a different subset fails on each run: `apps/dashboard` alone, run three times on `main` with no change, gave 1, 2 and 1 failures in different tests (for example `test_populated_counts_match_direct_queries`, `test_an_older_review_edited_later_stays_in_history`, `test_history_excludes_archived_suppliers`). The tests create two reviews one after the other, which can get the same `created_at` on this machine's clock, and `dashboard/queries.py` orders by `-created_at, -version` with both at version 1, so the "latest" review is not fixed. They do not use the matching code and fail the same way without this branch. The tests and the query are Vishal's; recorded here for him. CI on Linux is the reference run. No matching test failed.

### 7.3 What this run shows

| Behaviour | Tests |
|---|---|
| APR-43: a document with a confirmed failure never satisfies; FAIL only when every document of the type has one; the failure applies only to the named requirement and the evidence's subject, and stays after a date change | `test_eligibility.py` → `ConfirmedFailureAmongSeveralDocumentsTests`; `test_confirmed_failure_flow.py`; Vishal's and Abhishek's scope tests in `apps/registry` |
| APR-15: a declaration permission never sets the assurance level; the Ready gate refuses a criterion without one | `test_pipeline.py` → `test_declaration_permitted_alone_is_not_an_assurance_level`; `test_eligibility.py`; `apps/demand` Ready gate tests |
| APR-16: the approved inactive-category text, for a candidate left out and a refused requirement (B only) | `test_pipeline.py` → `test_inactive_category_uses_the_approved_apr16_text` |
| NEW-04: the five D-02 codes are the registry's codes in the engine; older demand values are recognised (B only) | `test_contract.py` → `test_registry_category_codes_are_the_engine_codes`, `test_older_demand_categories_are_recognised_by_the_engine`; `test_preprocessing.py` → `test_d02_category_codes_are_the_registry_codes` |
| The evaluation pack, D-26 failed run and retry, the engine token, the requirement version link, product type gate | the evaluation pack suites; `test_engine_token*.py`; `test_requirement_snapshot.py`; all passing in §7.1 |

Not run: PostgreSQL, Docker Compose, Playwright, the UI. The final acceptance run of the evaluation pack waits for the dictionary (APR-14; [EVALUATION_PACK.md](EVALUATION_PACK.md) P-06).

## 8. Final pre-handover baseline on `main` (`bf73822`), 2 January 2027

By 2 January 2027, the following C7 and integrated changes merged into `main` (`bf73822`), bringing the matching contract to `0.8.0` and rules to `v2.2-rules-r8`:

| Change | Contract / Rules | Key Tests Added |
|---|---|---|
| **NEW-50** (PR #207): `DjangoMatchRunPersister.save_run()` stores `contract_version`, `dictionary_version`, `supplier_snapshot`, `product_snapshot`, and `evidence_snapshot`, and enforces snapshot consistency checks before `bulk_create()` | `0.5.0` / `v2.2-rules-r5` | `apps/matching/tests/test_requirement_snapshot.py::ResultSnapshotAndValidationTests` |
| **NEW-51** (PR #206): `reason_code` on `mandatory_findings[]` (`PRODUCT_TYPE_MISSING`, `PRODUCT_TYPE_MISMATCH`) + serializer exposure (PR #214) | `0.6.0` / `v2.2-rules-r6` | `test_contract.py::test_product_type_reason_codes_round_trip_through_real_engine`, `test_evaluation_pack_api.py` (`test_ev18_*`) |
| **NEW-40 & NEW-39** (PR merged 1 Jan; API lot scope PR #214): 90-day laboratory report `test_date` validity (day 0–90; future `test_date` invalid/`UNKNOWN`), tested `lot_number` scope, and `MISSING_EVIDENCE` / `EVIDENCE_EXPIRED` / `EVIDENCE_SCOPE_MISMATCH` | `0.7.0` / `v2.2-rules-r7` | `ai_matching/tests/test_eligibility.py`, `test_contract.py::test_lab_report_validity_and_lot_reason_codes_round_trip_through_real_engine`, `test_confirmed_failure_flow.py` |
| **NEW-54** (PR #212): 4 non-grade v0.9.2 attributes (`spec.product_form`, `spec.packaging_type`, `spec.moisture_content`, `spec.extraneous_matter`), v0.9.2 vocabulary, `PCT_MASS` `0.0–100.0` (1 decimal), grade/unknown refusal, behind `MATCHING_DICTIONARY_ENABLED` (OFF by default; `MatchRun.dictionary_version == ""` when off, `"v0.9.2"` when on) | `0.8.0` / `v2.2-rules-r8` | `ai_matching/tests/test_eligibility.py::DictionaryAttributeTests`, `test_contract.py::test_dictionary_switch_off_by_default_and_stores_version_only_when_on`, `test_requirement_snapshot.py::test_saved_match_run_records_dictionary_version_only_when_switch_is_on` |

### 8.1 PostgreSQL CI run (2 January 2027)

- **CI run:** [CI run 53237169662](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/53237169662?pr=218) (`PostgreSQL 17`, `REQUIRE_ENGINE_TESTS=1`)
- **Tested commit SHA:** `9f0c1bdcbf9b0e87c9573c6edbee596d365f7639` (on `main` `bf73822`)
- **Backend app suites (`pytest --ds=config.settings apps`):** `602 passed, 376 warnings in 221.91s`
- **Matching engine tests (`pytest ai_matching/tests`):** `221 passed, 1 warning in 1.20s`
- **QA cross-stack suites (`test_controls.py`, `test_week4_workflows.py`, `test_week5_matching.py`, `test_week6_regression.py`):** `308 passed, 5 skipped, 203 warnings in 21.73s`
  - Skips (all pre-existing blocked items in `e2e/backend/test_week4_workflows.py`): `2` at line 438 (`W4-04`, `NEW-45` mandatory assessment evidence applicability); `1` at line 858 (`M4-AC4` `AC-10` immutable submission/history API absent); `1` at line 858 (`M4 v2.2 8.1` assignment/reassessment/archive contracts absent); `1` at line 858 (`M5-AC4` `D-23` reference/criteria-version API absent).
- **Database model & seed regression (`pytest --ds=config.settings apps/demand/tests`):** `11 passed in 1.61s`

### 8.2 Supporting local Docker Compose smoke check (`dd20a6a`, 1 January 2027)

Separate from the Linux/PostgreSQL CI run above, a local Docker Compose smoke check on `main` at `dd20a6a` (1 Jan 2027) confirmed `db` (PostgreSQL 17 + pgvector), `matching`, `backend`, and `frontend` healthy, `seed_demo` idempotent, and a live `CUMIN_SEEDS` match run executing against `v2.2-rules-r8` (`0` eligible, `2` info required, `3` not eligible, `1` not included). This smoke check does not replace full PostgreSQL CI or UI E2E verification.
