# Matching Engine Test Report — Configuration v1.3 (pre-merge and post-merge)

| | |
|---|---|
| **Purpose** | The "referenced test report" for the Configuration Request v1.3 closure package ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md) §1A), for the C7 matching code. |
| **Runs** | §1–§3: 14 December 2026, PR #130 branch **before merge**. **§4: 16 December 2026, after PR #130 merged:** on `main` at `379b814`, then with the versions finalised (v1.3-C8). |
| **Versions under test** | Pre-merge and on `main`: rules `v2.2-rules-r2-proposed`, contract `0.4.0-proposed`. Finalised: rules `v2.2-rules-r2`, contract `0.4.0`. |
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

The limitations in §3 still apply: there is no `MatchRun` storage or matching endpoint yet, so this evidence is at service and engine level, not through the UI.
