# Matching Engine Test Report — Configuration v1.3 (pre-merge and post-merge)

| | |
|---|---|
| **Purpose** | The "referenced test report" for the Configuration Request v1.3 closure package ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md) §1A), for the C7 matching code. |
| **Runs** | §1–§3: 14 December 2026, PR #130 branch **before merge**. **§4: 16 December 2026, after PR #130 merged:** on `main` at `379b814`, then with the versions finalised (v1.3-C8). **§5: 22 December 2026, integration** on `main` at `6f81990`, after the storage and API merged, then with the last semantic files removed (NEW-29). **§6: 24 December 2026, post-merge regression of contract `0.5.0`** on `main` at `c54f264`, after PR #165 merged (contract O-10). |
| **Versions under test** | Pre-merge and on `main`: rules `v2.2-rules-r2-proposed`, contract `0.4.0-proposed`. Finalised: rules `v2.2-rules-r2`, contract `0.4.0`. §6: contract `0.5.0`, rules `v2.2-rules-r3`. |
| **Environment** | Local Windows, Python 3.12 virtual environment with `backend/requirements-dev.txt` and `backend/ai_matching/requirements-dev.txt`; Django on SQLite (`USE_SQLITE=True`); `REQUIRE_ENGINE_TESTS=1`. |
| **Not run** | PostgreSQL (so the audit-immutability trigger is not exercised), Docker Compose, Playwright E2E. |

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
