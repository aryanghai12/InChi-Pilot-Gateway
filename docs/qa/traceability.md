# Requirements-to-test traceability (M11-AC2)

## Close-out retest on 1 January 2027

See the [QA close-out record](closure-2027-01-01.md) for the tested revision, commands,
results and remaining checks. The rows below supersede the corresponding status rows
from earlier runs. Historical results stay attached to their original revisions.

| Area | Verified scope and remaining dependency |
|---|---|
| M4-AC7 / NEW-44 / APR-47 | PostgreSQL tests cover blank CR-05 allowed at submission and refused at Ready for Matching, with explicit `None` accepted. |
| M4-AC2/3 / AC-07, AC-08 / NEW-49 / APR-47 | PR #202 enforces the CR-14 evidence gate. The readiness API tests cover missing and expired evidence, unresolved discrepancies, reasoned audit resolution and optional expiry warnings. W4-04 remains skipped for commodity-specific mandatory mappings under APR-14. |
| M5-AC2/3 / NEW-46 | The approved gate-breaking edit is saved as Draft. The version history test verifies the retained version, audit transition and matching refusal. |
| M6 / AC-13 / APR-42 / NEW-51 | The real-engine QA test distinguishes missing, invalid and valid-but-mismatched candidate types. Otherwise included candidates stay in the results and return `FAIL` / `NOT_ELIGIBLE` with `PRODUCT_TYPE_MISSING` or `PRODUCT_TYPE_MISMATCH` as applicable. Django endpoint tests assert the missing and mismatched codes in storage and the API. UI verification is tracked in the close-out record. |
| M9 / NEW-35 / APR-49 | The dashboard API counts the latest completed review once per product and excludes archived suppliers and products. Earlier outcomes are separate history. PR #216 aligns the query helpers with that filter. |

**Added on 2 January 2027 by the coordinator (PR #220), for Harish to confirm.** Automated checks on the Compose stack; see the [audit](../governance/AUDIT_2027-01-02.md).

| Area | Scope |
|---|---|
| M2-AC2, M3-AC1, M5-AC2, M6-AC1, M7-AC1 | `e2e/seeded/journey.spec.ts`: one journey through the screens, from supplier to the Reviewer's decision. The Reviewer saves *Hold for Information* and it is still there after a reload. The Analyst's button is disabled and the API answers 403 |
| M6-AC3 / APR-20 A7 | Preferences are shown only for Eligible candidates (`record-screens.test.tsx`, `journey.spec.ts`). Closes the open defect of 1 January; retest pending |
| M5 / ISSUE-046 | `test_criteria_validation.py`: a criterion that the engine cannot read gives 400 on save and at the Ready gate |
| M3, M6 / NEW-54 | `test_dictionary_attributes.py`: switch off (refused, nothing sent) and on (valid, invalid, grade refused) |
| M9 / NEW-35 | The history section was checked on the screen with real history data |

### Independent QA retest on 2 January 2027

[QA close-out evidence](closure-2027-01-02.md) records the commands, tested merge
`0f82ad1`, observed results and outstanding acceptance work. This retest supersedes
the coordinator's statuses above where the same paths were executed.

| Area | Independent QA result |
|---|---|
| M2–M7 / NEW-56; M4 / NEW-57 | The seeded journey passed on native services, including product-linked lot, Reviewer Hold after reload and Analyst denial. Empty readiness and stored Documents coverage passed in Vitest. |
| M6-AC3 / NEW-55 / APR-20 A7 | Preference counts stayed hidden for Information Required on both live rounds. The labelled Eligible fixture displayed a count. |
| M5 / ISSUE-046 | **Outstanding.** Unsupported key was refused. A `lead_time` criterion in `WEEKS` and duplicate criterion keys passed save and Ready, then produced failed live runs. Retest after the demand API rejects them before matching. |
| M3, M6 / NEW-54 | Disabled runtime omitted the attribute controls and returned no attributes. Scoped on/off automated cases passed. BNCS activation is outstanding. |
| M2/M3 / NEW-04, ISSUE-030 | The product screens preserved and displayed blank origin, accepted a canonical unit in the edit form and showed the correct product-linked certificate in readiness. |
| M10 / NEW-58 | Downloaded CSV preserved text after `#` and embedded quotes, and neutralised the tested leading formula indicator. |
| M11-AC4 / APR-36/37 | Both scripted native rehearsals completed, including denial, failure and retry. The manual Compose walkthrough and formal UAT remain outstanding. |

## Independent verification on 25 December 2026

This section supersedes older status columns for the listed requirements. The earlier matrices preserve the findings at their original dates. See the [execution record](closure-2026-12-25.md) and [test identifiers, counts and skip reasons](evidence/closure-2026-12-25.json). Source was the GitHub main archive at `da3e179` with the local QA changes. PR #184 at `6dca065` supplied the updated work list. The NEW-35 row was retested on `main` at `8c168e7` with these QA changes.

The table uses test name prefixes in [Week 4](../../e2e/backend/test_week4_workflows.py), [Week 5](../../e2e/backend/test_week5_matching.py) and [Week 6](../../e2e/backend/test_week6_regression.py). Browser checks are in [seeded](../../e2e/seeded/closure.spec.ts) and [regular](../../e2e/tests) suites. PASS applies only to the stated scope. Partial coverage does not establish UAT or Compose acceptance.

| Area | Evidence | Current finding |
|---|---|---|
| M1, M2, AC-01 | registry-api.spec.ts, test_w6_r1_priority_journey | PASS for draft persistence, stable ID and the journey audit trail |
| M3, AC-02, AC-03 | registry-api.spec.ts, test_w6_r5_product_validation, test_w6_r5_supplier_invalid | PASS for supplier links and tested invalid inputs |
| M4, AC-04, NEW-43, APR-07 | test_new43, test_m4_ac1, frontend/src/lib/readiness/evaluation.test.ts | PASS for blank CR-05 allowed and blank CR-11 refused. Browser submission still needs rehearsal |
| AC-05, NEW-36, APR-18 | test_m4_ac05, test_new36, apps/readiness/test_evidence_links.py | PASS for unverified default and record identity. Same label with another ID is refused, then the actual link succeeds. No backfill to test: `readiness.0002` keeps existing rows unlinked by design ([migration impact](../data/NEW-36-migration-impact.md)) |
| AC-06, SEC-02, NEW-37, APR-19 | test_sec02_explicit_evidence_condition_by_pilot_role, test_new37 | PASS under APR-01/02 for Analyst and Admin writes, Reviewer denial and preserving the prior review when the new condition is omitted, null or empty. Contributor is outside the approved pilot |
| AC-07, AC-08 | test_m4_ac07_ac08 | Blocked at this baseline. See the 1 January retest for the CR-14 controls merged in #202. The commodity-specific mapping portion of W4-04 remains outstanding under APR-14. |
| AC-09 | test_m4_ac05, test_new37 | Partial. Metadata checks cannot establish all supplier and factory screen labels |
| AC-10, M4-AC4 | test_w6_retest_new24, test_week4_blocked_contracts | Edit lock passes. Immutable assessment history and reassessment actions remain unverified |
| M5, AC-11, NEW-34, APR-15 | test_new34 in Weeks 4 and 5, test_m5_ac2_ready_gate | PASS for Ready validation and real engine. Declaration permission does not supply an assurance level. See the 1 January retest for NEW-46. |
| M5-AC4 | test_week4_blocked_contracts | BLOCKED for active criteria version selection. D-23 category decisions do not provide a version-selection API |
| M6, AC-12 | test_w5_integration_requirement_not_ready, test_edited_requirement_cannot_be_matched_until_ready_again | PASS for refusing non-Ready input and requiring a new Ready transition |
| AC-13, NEW-38, BNCS Q5 | test_new38_product_type_gate, test_w5_false_mandatory | PASS for exact match, mismatch, blank and unrecognised case. Contract 0.5.0 rule 2a explicitly fails missing product type |
| AC-13 to AC-15, NEW-39, APR-43 | test_new39 in Weeks 4 and 5, test_w5_missing_information, test_w5_integration_db_records | PASS for named requirement, expiry changes, renewal isolation and order-independent document outcomes. One unresolved alternative gives Unknown. All failed gives Fail. A valid alternative can pass. No live Eligible claim |
| AC-16, AC-17 | test_w5_false_noncomparable, test_w5_missed_unit_alias | PASS for covered unit, period and price comparisons |
| AC-18, AC-21, ISSUE-008, M5-AC3 | test_requirement_history_stale_edit, test_run_keeps_the_version_it_used_after_an_edit, test_every_change_is_kept_and_the_ready_version_survives | PASS for stored snapshots, retained run link, Ready to Draft and stale 409 without an extra version. PostgreSQL version protection and competing writers passed R10 |
| M7, AC-19 | test_w5_reviewer_accepts_eligible_only_with_reason, test_invalid_input_is_400_and_stores_nothing | PASS for required reason and valid outcome handling |
| AC-20 | test_accept_only_for_eligible_hold_and_reject_for_any_result | Partial. Disposition acceptance does not prove continued supplier eligibility on a different requirement |
| M8 | test_w6_r7_unmounted_routes | D-24 Phase 2. Unmounted route check passes. No pipeline acceptance |
| AC-22, SEC-01, SEC-03 | test_w6_r2, test_sec03, registry-api.spec.ts | PASS for tested three-role permissions and unchanged records after denied edits. APR-01/02 supersede Viewer and Contributor scenarios. No owner-only restriction inferred |
| M9, NEW-35, APR-17 | test_new35, test_w6_dashboard_volume, seeded M9 | PASS at this baseline for latest completed review per product and the seeded metrics. Separate history counts passed on SQLite through the API (PR #189). The screen failed at this baseline because it did not display history. See the 1 January retest for the later screen and APR-49 results. |
| M10, AC-23, SEC-06 | test_w6_r1, test_w6_r3, seeded M10, test_m10_ac2_database_trigger | PASS for journey audit, three-role Compose visibility and application read-only checks. Partial for exhaustive UTC and summary content. Both raw mutation checks passed on PostgreSQL |
| AC-24 | test_w5_explanations_cite_findings | Partial. Text in engine output does not establish colour-independent rendering of every screen state |
| M11, AC-25, ISSUE-043 | test_w6_issue029, test_w6_r5_issue043, seeded ISSUE-043 | PASS for stored result classes. ISSUE-043 passed on Compose with all 90 IDs visible once across three lists, 30 per list |
| SEC-04, SEC-05 | Metadata-only evidence, API envelope and failure checks in Weeks 5 and 6 | Upload checks inapplicable under D-10. Error coverage is partial for SEC-05. No fresh repository-wide security attestation |
| R10, ISSUE-032, ISSUE-042 | apps/demand/test_versions.py, apps/demand/test_version_history_api.py, apps/registry/tests/test_simultaneous_changes.py | PASS for QA restore and lock proof on PostgreSQL 17.11, including two separate database services and ten concurrency tests. Security review remains independent |
| M11-AC4, APR-37 | PR #184 demo-runbook.md, test_w5_failed_run_is_preserved_across_denied_and_authorised_retry | PASS for automated Compose API rehearsal including controlled outage and retry. Screen-by-screen presentation and UAT remain separate |

## Historical results through 24 December 2026


> **December 3 baseline.** These results describe the earlier implementation. See the [11 December retest](retest-2026-12-11.md) and [24 December closure review](closure-2026-12-24.md) for updated M6/M7, roles, scope and UAT evidence.

**Week 5–6 update, executed 3 December 2026** on `main` `0432d31`: see the [Week 5 matching](execution-2026-12-03-week5-matching.md) and [Week 6 regression](execution-2026-12-03-week6-regression.md) reports and the [feature-freeze baseline](feature-freeze-baseline-2026-12-03.md). The new files are `e2e/backend/test_week5_matching.py` (114 cases), `e2e/backend/test_week6_regression.py` (61) and `frontend/src/app/(workspace)/workspace-states.qa.test.tsx` (7). Totals on SQLite / PostgreSQL 17.12: Django 428/17/22 and 430/17/20, engine 148/0/2 (passed / failed / Blocked). Week 5 work was executed late, on 3 Dec, not during 23–27 Nov. The rows below supersede the "planned / Blocked" M6–M10 rows further down. Week 1–4 rows remain the historical record.

| Requirement | Week 5–6 automation (test-name prefix) | Executed status / remaining dependency |
|---|---|---|
| M6-AC1 (mandatory before similarity; ineligible never ranked) | `test_w5_false_*`, `test_w5_tampered_*`, `test_w5_manipulated_instruction_text_*` | Engine guarantees Pass. Category fit with no explicit rule **Fail (NEW-01)**. Django accepts a ranked candidate with a failed or Unknown rule: **Fail (W5-02)** |
| M6-AC2 (Unknown is not a pass) | `test_w5_missing_*`, `test_w5_false_unit_currency_period_*` | Pass (engine); Django defence-in-depth **Fail (W5-02)** |
| M6-AC3 (explanation and warnings match the results) | `test_w5_explain_*` (8) | Pass. The explanation still shows a hybrid score, which v2.2 withdraws (NEW-01, NEW-02) |
| M6-AC4 (no promotion; honest empty result) | `test_w5_missed_no_threshold_*`, `test_w5_missing_empty_candidate_pool_*` | Pass |
| M6-AC5 / D-26 (explicit failure, no partial results, no fallback) | `test_w5_failure_*` (13), `test_w5_human_no_fallback_mode_exists` | Transport, contract and engine failures give a failed run with no results and an audit event: Pass. Malformed list fields: **Fail (W5-04)**. AI disabled (D-21): **Fail (NEW-01)**. `MatchRun` storage and retry permission: **Blocked** (no model or API) |
| M6-AC6 (run traceable to requirement, criteria and model versions) | `test_w5_integration_*` | Versions preserved: Pass. Response for another requirement or an unsubmitted candidate accepted: **Fail (W5-03)** |
| M6-AC7 (results UI) | `test_w5_blocked_contracts` | **Blocked**: no results UI |
| M7-AC1..AC5 (human disposition) | `test_w5_human_*`, `test_w6_r7_*`, Blocked cases | No AI decision field: Pass. Disposition API absent (JSON 404). M7 **Blocked** |
| M8-AC1..AC5 (opportunities) | `test_w6_r7_unimplemented_apis_return_json_404`, Blocked | **Blocked**: module empty |
| M9-AC1/AC3 (figures reconcile with stored records) | `test_w6_r1_priority_journey_end_to_end`, `test_w6_r4_dashboard_excludes_archived_*` | API Pass on both databases. UI not using the API (ISSUE-025): not re-executed |
| M9-AC2/AC4 (definitions, scoped, no forbidden metrics) | `test_w6_r4_*`, `test_w6_r2_read_access_matrix` | Pass for the API. Definitions remain UNAPPROVED (D-08) |
| M10-AC1 (material actions traceable) | `test_w6_r1_*` audit trail; `test_w5_failure_*` audit events | Pass: create, complete, submit, start review, review, mark ready and match run. The UI does not show events: **Fail (W6-F01)** |
| M10-AC2 (immutable) | `test_w6_r3_audit_api_is_read_only`, `test_controls.py` trigger cases | Pass. The trigger was run on PostgreSQL only. |
| M10-AC3/AC4 (role-scoped) | `test_w6_r3_login_events_hidden_*`, R1 admin-only login check | Pass (current UNAPPROVED scoping, D-09) |
| M1-AC1..AC3 regression | `test_w6_r1_*` (real CSRF login and logout), `test_w6_r2_*`, `test_w6_retest_qa005_*`, `test_w6_retest_issue011_*` | Pass, except authenticated CSRF code: **Fail (ISSUE-011)** |
| M2/M3 regression | `test_w6_r5_*`, `test_w6_retest_qa003_*`, `test_w6_retest_issue009_*`, `test_w6_retest_issue016_*` | Pass, except **ISSUE-009** and **ISSUE-016** (Fail) |
| M4 regression | `test_w6_r1_*`, Week 4 file (113 / 0 / 8), `test_w6_retest_new24_*`, `test_w6_retest_new26_*` | Pass, except **NEW-24** (×3) and **NEW-26** (Fail) |
| M5 regression | `test_w6_r1_*`, `test_w6_r5_stale_*`, `test_w6_retest_issue007_*` | Pass |
| v2.2 AC-13..AC-18 (rules engine), worked examples A–C | `test_w5_blocked_contracts` | **Blocked** on NEW-01. Full v2.2 mapping: see the next table. |

### v2.2 acceptance and security criteria (NEW-22, mapped 3 December 2026)

IDs and wording were checked against `docs/source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`: §12 (AC-01–AC-25, pages 21–22) and §14.3 (SEC-01–SEC-06, page 24). v2.2 defines no SEC-07 or higher; mentions of SEC-07–SEC-09 elsewhere in the repository are not v2.2 IDs. The `R-xx` column is v2.2 §13.

Coverage values: **Covered** means every condition in the criterion is asserted by an executed test that passes. **Partially covered** means some conditions are asserted, or they are asserted only under the current UNAPPROVED three-role model. **Not covered** means no test exists. **Blocked** means the feature or decision the test needs is absent. **Fail** means the test was executed and the product does not meet it (for example, Covered (Fail)). Results are from the 3 Dec runs on SQLite and on PostgreSQL 17.12.

| v2.2 ID | Criterion (short) | v2.2 R / MVP AC | Tests | Coverage (3 Dec) |
|---|---|---|---|---|
| AC-01 | Valid supplier save gives a unique ID and an audit event | R-01 / M2-AC1, M2-AC6 | `test_w6_r1_priority_journey_end_to_end`; registry `test_create_draft_supplier_success` | **Covered**, Pass ("contributor" is the current Analyst role, D-22) |
| AC-02 | Product linked to supplier; cannot exist without it | R-02 / M3-AC1 | registry product tests (missing/invalid supplier), `test_w6_r5_product_cannot_be_moved_to_archived_supplier` | **Covered**, Pass |
| AC-03 | Invalid email, negative capacity, zero MOQ, negative lead time are blocked | R-01/02 / M2-AC2, M3-AC2 | `test_w6_r5_supplier_invalid_email_is_field_specific`, `test_w6_r5_product_validation_is_field_specific` (MOQ 0, capacity −5, lead time −3) | **Covered**, Pass |
| AC-04 | Incomplete draft assessment cannot be submitted; every blocking item listed | R-03 / M4-AC1 | `test_m4_ac1_each_missing_submission_answer_is_rejected` (16 cases), `blank_required_response_is_rejected` | **Covered**, Pass |
| AC-05 | New document reference defaults to Document Received Unverified | R-04 / M2-AC5 | `test_m4_evidence_defaults_unverified` | **Covered**, Pass |
| AC-06 | A Contributor cannot select Official Source Checked; the attempt is denied and logged | R-04, R-09 / M1-AC3, M2-AC5 | — | **Blocked**: the Contributor role does not exist (D-22). Evidence verify is Reviewer-only (NEW-27). |
| AC-07 | An expired mandatory document blocks Ready for Matching | R-03 / M4-AC2/AC3 | `unresolved_mandatory_evidence_blocks_ready` (Week 4) | **Blocked**: the mandatory-evidence applicability contract (W4-04) |
| AC-08 | A discrepancy is carried into the outcome or resolved with a reason | R-03 / M4-AC3 | as AC-07 | **Blocked** (W4-04) |
| AC-09 | A third-party report never labels a supplier or factory Verified | R-04 / M2-AC5 | — | **Not covered**. Overlaps NEW-02 (UI "Verified" labels, open); no QA test yet. |
| AC-10 | A material change to a completed assessment creates a new version; the old one is unchanged | R-03 / M4-AC4, M4-AC6 | `test_w6_retest_new24_locked_assessment_cannot_be_edited` (×3) | **Covered (Fail)**: NEW-24, edited in place with 200 |
| AC-11 | Incomplete requirement cannot become Ready; missing fields identified | R-05 / M5-AC2 | Week 4 `ready_gate_cannot_be_bypassed`, R1 journey | **Covered**, Pass |
| AC-12 | Requirement not Ready: no match run is created | R-05 / M5-AC2 | `test_w5_integration_requirement_not_ready_is_refused_before_any_run` | **Partially covered**: Pass at service level; no match-run API (GAP-M6) |
| AC-13 | A confirmed mandatory failure gives Not Eligible; preferences cannot override it | R-06/07 / M6-AC1 | `test_w5_false_mandatory_failure_not_ranked_*`, `test_w5_false_category_mismatch_*` | **Partially covered**: an explicit rule failure gives `excluded` (Pass). Category fit is not evaluated by default (Fail, NEW-01). The v2.2 result vocabulary is absent (NEW-01). |
| AC-14 | No failure but Unknown mandatory value gives Information Required | R-06 / M6-AC2 | `test_w5_missing_candidate_value_is_unknown_not_zero`, `..._missing_evidence_*` | **Partially covered**: Pass as `insufficient_data`; v2.2 label absent (NEW-01) |
| AC-15 | All mandatory pass gives Eligible, with preferences shown separately | R-06/07 / M6-AC1, M6-AC3 | `test_w5_explain_*`, `test_w5_missed_*` | **Partially covered**: Pass, but preferences are weighted into a hybrid score, which v2.2 withdraws (NEW-01) |
| AC-16 | Incompatible quantity units give Unknown, not a guess | R-06 / M6-AC2 | `test_w5_false_unit_currency_period_mismatch_is_not_a_pass[moq_unit-…]` and `[capacity_period-…]` | **Covered**, Pass (engine level) |
| AC-17 | Incompatible currency or basis gives Unknown; no invented conversion | R-06 / M6-AC2 | `…[currency-EUR-…]` | **Partially covered**: currency Pass; price basis not asserted |
| AC-18 | A completed run retains exact input versions, rules version, timestamp and findings | R-06 / M6-AC6 | `test_w5_integration_db_records_through_real_engine`, `…_response_for_another_requirement_*` | **Partially covered (Fail)**: versions are kept when they agree, but the response's versions are trusted (W5-03). Storage is Blocked (no MatchRun). |
| AC-19 | A disposition without a reason is blocked | R-08 / M7-AC2 | `test_w5_blocked_contracts` | **Blocked**: no disposition API (GAP-M7) |
| AC-20 | Rejection for one requirement leaves the supplier active for others | R-08 / M7 | — | **Blocked** (GAP-M7) |
| AC-21 | A material edit after a run preserves the old run and requires a new one | R-08 / M5-AC3 | — | **Blocked**: no MatchRun storage; requirement versioning is ISSUE-008 |
| AC-22 | A Viewer is denied every create, edit, match and decision action | R-09 / M1-AC3 | `test_w6_r2_role_denied_write_*` (Reviewer/Admin analogue) | **Blocked**: the Viewer role does not exist (D-22). The analogous denials pass. |
| AC-23 | Every material action is audited with actor, UTC time, object, action and summary | R-10 / M10-AC1, M2-AC6, M5-AC5 | R1 audit trail, `test_w5_failure_becomes_failed_run_*` (actor, reason, correlation) | **Partially covered**: event existence and actor Pass; the UTC and summary content of every event is not asserted |
| AC-24 | Unknown, Not Provided, Expired and Discrepancy states are shown as text, not colour alone | R-11 / M6-AC3, M3-AC2 | — | **Not covered** (no UI test; browser accessibility not executed) |
| AC-25 | The demo dataset shows Eligible, Information Required and Not Eligible without database edits | R-12 / M11-AC4 | `test_w6_issue029_backend_seed_demo_runs_and_is_idempotent` | **Blocked / Fail**: no backend `seed_demo` (ISSUE-029, test fails); no match UI (GAP-M6) |
| SEC-01 | A Viewer cannot call create or update endpoints | R-09 / M1-AC3 | `test_w6_r2_role_denied_write_*` | **Blocked** (Viewer role absent, D-22). Analogous denials: 6/6 Pass. |
| SEC-02 | A Contributor cannot mark evidence Official Source Checked | R-04, R-09 / M2-AC5 | registry verify-permission tests | **Blocked** (Contributor absent, D-22; NEW-27) |
| SEC-03 | A user cannot alter another record by changing a URL or ID | R-09 / M1-AC3 | `week4_blocked_contracts` (SEC-03 entry) | **Blocked**: the record-ownership boundary is undefined (D-09) |
| SEC-04 | Unsupported or oversized uploads are rejected (if upload is implemented) | — | — | **Not covered (not applicable)**: no file upload exists; evidence is metadata only (D-10) |
| SEC-05 | Sensitive values are absent from console, error messages and source control | M1-AC5/AC6, M10-AC3 | `test_w5_manipulated_values_are_not_echoed_*`, `test_w5_failure_engine_internal_error_is_safe_envelope`, `test_w6_r3_login_events_*` (no password), QA-002 check | **Partially covered**: Pass for API and audit; browser console not asserted; repository secret scan is Ajendra's gitleaks job |
| SEC-06 | Audit records cannot be edited through normal application functions | R-10 / M10-AC2 | `test_w6_r3_audit_api_is_read_only` (×4), `test_controls.py` raw-SQL trigger | **Covered**, Pass (trigger on PostgreSQL only) |

Totals for the 31 IDs: **Covered 9** (AC-10 among them executes and fails, NEW-24), **Partially covered 8** (AC-18 partly failing, W5-03), **Not covered 3**, **Blocked 11** (AC-25 also has a failing seed check, ISSUE-029).

**Week 4 update - executed 23 November 2026, retested 30 November 2026:** [execution and retest](execution-2026-11-23-week4.md), sanitized per-case evidence: [23 Nov](evidence/week4/summary.json), [30 Nov SQLite](evidence/week4/retest-2026-11-30-sqlite.json), [30 Nov PostgreSQL](evidence/week4/retest-2026-11-30-postgres.json). New tests: `e2e/backend/test_week4_workflows.py` on `qa/week4-demand-readiness-boundaries`. 23 Nov on main `e4e320d`: 90 passed / 17 failed / 8 Blocked (116 / 17 / 10 including existing regression). **30 Nov, after merging main `61d99ae`, with assertions tightened in PR review (`e7dfcee`): 107 passed / 6 failed (W4-06) / 8 Blocked; including existing regression and main's readiness/demand unit tests, 179 / 6 / 10 on SQLite and 181 / 6 / 8 on PostgreSQL, 0 errors.** Statuses below are the 30 Nov retest results. This update supersedes the old M4/M5 dependency/status rows below; Week 1-3 evidence remains historical. D-03/04/05/09/15 are decided by v2.2; implementation alignment (D-21/22/23) and Gate 2 acceptance remain open.

| Requirement | Week 4 automation (test names in the file above) | Executed status / remaining dependency |
|---|---|---|
| M4-AC1; v2.2 AC-04, section 6.1 | `each_missing_submission_answer_is_rejected`, `blank_required_response_is_rejected`, `product_link_required`, `limitation_confirmation_required`, `gate_requires_referenced_evidence_record`, `gate_referenced_evidence_matching_rule` | Required-answer/product/declaration cases Pass; missing referenced Evidence record Pass after fix (W4-03, #103; was Fail on 23 Nov); linked/wrong-criterion/wrong-name matching cases Pass (rule UNAPPROVED); snapshots Blocked |
| M4-AC2/3; v2.2 AC-07/08, section 8.1 | `submit_persists_actor_version_and_audit`, `permitted_review_actions_persist`, `reason_required`, `self_review_denied`, `analyst_cannot_bypass_review_with_patch`, `review_actions_require_under_review_state`, `submit_start_review_complete_review_end_to_end`, `current_policy_denies_start_review`, `unresolved_mandatory_evidence_blocks_ready` | Valid actions/reasons/self-review Pass; invalid review states Pass with exact 400 `invalid_transition` (W4-02, #102); protected values no longer stored (W4-01, #101) but no-op PATCH bumps version and writes an empty audit event: Fail W4-06; start-review end to end and role denials Pass; AC-07/08 evidence applicability cases Blocked W4-04: prose does not establish mandatory evidence |
| M4-AC4; v2.2 AC-10 | `request_information_resubmit_preserves_reviewer_notes` | Current answers/notes retained: Pass; immutable previous answers/submission snapshots/history API: Blocked, not proved by notes or a counter |
| M4-AC5/6; v2.2 AC-23 | `submit_persists_actor_version_and_audit`, `analyst_cannot_forge_workflow_actors`, `permitted_review_actions_persist` | Version 2.2 and current submit/review audit existence Pass; forged workflow actors not stored (W4-01, #101), but the no-op PATCH Fails W4-06; explicit submission/review timestamps and version history remain Gap/Blocked; complete audit diffs were addressed under #87 (closed 29 Nov) but are not asserted by these tests |
| M4 evidence; v2.2 AC-05 | `evidence_defaults_unverified`, `evidence_rejects_invalid_condition` | Pass for initial metadata persistence/default and invalid enum/null values; full nine-condition/reason/expiry UI coverage remains Gap |
| M5-AC1 | `create_ready_close_persists_and_audits` | Mandatory/preferred values persist separately: Pass for API/storage; UI distinction not executed |
| M5-AC2; v2.2 AC-11, section 8.2 | `invalid_patch_is_field_specific_and_atomic`, `quantity_valid_decimal_boundaries_persist`, `price_bounds`, `delivery_window_bounds`, `ready_gate_cannot_be_bypassed`, `create_ready_close_persists_and_audits` | Numeric/date/basic field gates and lifecycle Pass; blank specification readiness Pass after fix (W4-05, #104; was Fail on 23 Nov); mandatory criteria schema/reference approval integration Blocked D-23 |
| M5-AC3; v2.2 AC-18/21 | `stale_patch_returns_409_without_mutation` (also M4 concurrency) | Current-record stale PATCH rejection Pass; immutable requirement versions and previous match-run references Blocked |
| M5-AC4 | `week4_blocked_contracts` | Blocked: active approved criteria/reference-version API absent, D-23 |
| M5-AC5; v2.2 AC-23 | `create_ready_close_persists_and_audits` | Create/ready/close audit existence Pass; before/after completeness not asserted as passing (#87) |
| M1-AC2/3 supporting M4/M5; v2.2 section 14.1 | `anonymous_read_denied`, `anonymous_mutation_denied`, `session_mutations_require_csrf`, `current_policy_denies_source_edits`, `current_policy_denies_review_actions`, `current_policy_reviewer_lifecycle_denied` | Pass for current three-role implementation only; Contributor/Viewer and changed Admin/Reviewer permissions Blocked D-22 (AC-06/22, SEC-01/02); SEC-03 object boundary contract Blocked |
| M10-AC2; v2.2 SEC-06 | Existing `test_controls.py` raw SQL checks | Pass in the 30 Nov PostgreSQL retest (2 trigger cases); Blocked on SQLite runs |

No new weighted/semantic scoring implementation or approval is inferred. Deterministic matching requires D-21 alignment and an integrated match-run API. Browser/proxy behavior is not covered by APIClient execution. See execution report for infrastructure limits and issue drafts.

**Owner:** Harish Pal · **Updated:** 16 November 2026 · QA base `test@a7cc398` plus QA-only working-tree changes.

Current evidence: [sanitized integrated report](execution-2026-11-16-integrated.md). Source main `e89ab65` is integrated and QA preserved. Latest observed public-case ledger: **44 Pass / 8 Fail across 52 cases**, combining full and focused runs, not a single complete 52-case execution. One restricted case/evidence is maintained privately and excluded from the public collection. Historical raw reports remain local.

Status values: Pass / Fail (executed), Not Run (not attempted), Blocked (missing dependency), Gap (missing design/automation). Pass applies to the stated checks, not automatic approval of an entire criterion. D-09 permissions remain UNAPPROVED. All current results link to the report and raw evidence; later-week planning rows are retained as historical planning notes.

## M1 — Authentication and access

| AC | Existing/new test coverage | Current status and remaining gap |
|---|---|---|
| M1-AC1 | Per-role login/cookie checks in `session-api.spec.ts` pass. | **Partial Pass** for public login checks. A related confidential finding is tracked privately as QA-004. Full role-navigation coverage remains Gap. |
| M1-AC2 | `auth.spec.ts` now checks all eight workspace routes; API absent/invalid sessions, invalid login, logout/replay pass. QA backend expiry test passes. | **Fail QA-001** on requirements/matching/opportunities/audit. Dashboard/suppliers/products/readiness redirect cases pass. |
| M1-AC3 | Allowed/denied registry/user-management API cases pass with unchanged state and session preservation. `workspace.spec.ts` real 403 UI/session test passes after locator repair. | **Fail QA-005**: missing/invalid login CSRF returns HTML instead of structured JSON. Other inaccessible object scopes remain partial. |
| M1-AC4 | `e2e/backend/test_controls.py` deactivates a disposable account through the admin API and verifies the next protected request is 401. | **Pass** on PostgreSQL; existing shared role accounts were not deactivated. |
| M1-AC5 | Planned login success/failure/denial audit assertions including actor/outcome and absence of secrets. SQL immutability is covered separately under M10. | **Gap / Not Run** for authentication event completeness/content; immutability alone does not satisfy this criterion. |
| M1-AC6 | `git check-ignore -v frontend/.env.example` confirms the frontend ignore pattern. Runtime secrets generated in process environments; API traces disabled. | **Fail QA-002** for environment-example tracking. Complete repository secrets scan **Not Run**. |

## M2 — Supplier registry

| AC | Existing/new test coverage | Current status and remaining gap |
|---|---|---|
| M2-AC1 | API draft create/retrieve/search, stable ID, persisted edit; `workspace.spec.ts` creates a draft through the browser and reloads persisted data. | **Pass** for executed supplier flows. Archive semantics retained; no invented hard-delete requirement. |
| M2-AC2 | Complete validation rejection leaves draft/version unchanged; valid Complete persists. Existing backend tests also pass. | **Pass** for current implementation fields; business field approval remains separate. |
| M2-AC3 | API search, status/country match, mismatch and empty results pass. | **Partial Pass**; full approved seed-size, category/sort and UI empty-guidance breadth remain Gap. |
| M2-AC4 [DEFERRABLE] | Planned duplicate warning without merging/deleting either record. | **Gap / Not Run** pending duplicate contract or deferral decision. |
| M2-AC5 | Planned evidence provided-versus-verified and reviewer restrictions. | **Gap / Not Run** for full evidence verification workflow. |
| M2-AC6 | Existing backend create/Complete audit-existence assertions pass. | **Partial Pass**; exactly-one event, actor/time/changed-fields and rollback assertions remain Gap. |
| M2-AC7 | API persisted winning edit/version, 409 stale write, and unchanged data after rejection pass; backend conflict test passes. | **Pass** for executed stale-write scenarios on PostgreSQL; simultaneous transaction race coverage remains Gap. |

## M3 — Product catalogue

| AC | Existing/new test coverage | Current status and remaining gap |
|---|---|---|
| M3-AC1 | Linked product create/retrieve/update, invalid/missing supplier rejection, role-denied direct mutations and archived-supplier backend check pass. | **Pass** for implemented checks; broader ownership scopes require agreed object policy. |
| M3-AC2 | Numeric nulls, units, zero/negative MOQ, price bounds and invalid/blank currency checks pass. Omitted-currency assertion fails. | **Fail QA-003**: positive prices accepted with implicit USD. UI numeric boundary breadth remains partial. |
| M3-AC3 | API search/supplier/category inclusion and exclusion pass. | **Partial Pass**; at least 30-product seed reconciliation/pagination still Gap. |
| M3-AC4 | Mandarin update remains provided_unreviewed; backend translation check passes. | **Partial Pass**; full UI labels/reviewer-only verification need further coverage. |
| M3-AC5 | Denied edits preserve product data; audit service exists. | **Gap / Not Run** for material-change audit event content/exact count. |

## M4 — China-readiness assessment (historical design; Week 4 results above supersede statuses)

These are designed functional/API/regression cases, **not automated or executed cases**. The inspected backend has only app scaffolding and no readiness API. Do not guess URLs/payloads or treat local UI rules as approved business criteria. Dependencies: Abhishek workflow/API, Vishal storage/history, Adrika question schema, BNCS D-03; reviewer permissions D-09.

| AC / case | Preconditions and steps | Expected result | Status |
|---|---|---|---|
| M4-AC1 / TC-M4-01 | Versioned approved questions and supplier; omit each mandatory answer in turn; submit through UI and direct API; retrieve assessment. | Field-specific missing list and corrective guidance; no submitted status or new review outcome. | Blocked; automation Gap |
| M4-AC2 / TC-M4-02 | Analyst completes every required answer; save/submit and retrieve status/outcome. | Completeness never automatically grants a readiness outcome; human review still required. | Blocked; automation Gap |
| M4-AC3 / TC-M4-03 | Analyst/admin/reviewer sessions; try outcome and more-information actions with valid, missing and blank reason; try self-review. | Only permitted reviewer succeeds with reason; denied request changes no data and preserves session. Self-review follows agreed security contract. | Blocked; automation Gap |
| M4-AC4 / TC-M4-04 | Reviewer requests more information; analyst changes answer and resubmits; retrieve history before/after. | Prior answers, comments and outcomes remain; new submission is distinguishable. | Blocked; automation Gap |
| M4-AC5 / TC-M4-05 | Submit then review with different authorised users; inspect record and audit events. | Correct submitted/reviewed actor/time, outcome and reason persist; each material action is auditable. | Blocked; automation Gap |
| M4-AC6 / TC-M4-06 | Create assessment using question set A, introduce version B, retrieve original and new assessments. | Original references A; new assessment references B; historical interpretation is preserved. | Blocked; automation Gap |

## Later-week scope retained

The following planned M5–M11 baseline is outside Week 1–3 execution; its dependency statements are planning notes, not a new run result.
## M5 — Buyer requirement capture (historical plan; Week 4 results above supersede status)

| AC | Test(s) | Status |
|---|---|---|
| M5-AC1 – M5-AC5 | Planned Week 4 (mandatory vs preference, ready gate, versioning, criteria version, audit) | Blocked — backend, D-04/D-05 |

## M6 — Explainable matching

| AC | Test(s) | Status |
|---|---|---|
| M6-AC1 – M6-AC7 | Planned Week 5 with Alok: expected, false, missed, missing-data, manipulated-input, semantic-failure (run `Failed`, no partial results) | Blocked — engine not on `main`, D-11 |

## M7 — Human review and disposition

| AC | Test(s) | Status |
|---|---|---|
| M7-AC1 – M7-AC5 | Planned Week 5 (deciding role only, server-confirmed success, no auto-disposition, no `Accepted` for ineligible) | Blocked — backend, D-06 |

## M8 — Opportunity pipeline

| AC | Test(s) | Status |
|---|---|---|
| M8-AC1 – M8-AC5 | Planned Week 6 (only from accepted match, stage transitions, one per disposition) | Blocked — backend, D-07 |

## M9 — Dashboard

| AC | Test(s) | Status |
|---|---|---|
| M9-AC1 | Manual reconciliation of every figure against direct queries on seed data (with Vishal) | Blocked |
| M9-AC2 – M9-AC4 | Definitions reviewed; no hard-coded figures; permission-scoped data | Blocked — D-08 |

## M10 — Audit history

| AC | Test(s) | Status |
|---|---|---|
| M10-AC1 ? M10-AC4 | `e2e/backend/test_controls.py` raw SQL UPDATE/DELETE trigger tests pass on PostgreSQL (M10-AC2); other event completeness/content/visibility checks remain planned. | Partial Pass; remaining audit coverage Gap |

## M11 — Security, QA, documentation and demo

| AC | Test(s) | Status |
|---|---|---|
| M11-AC1 | Defect register shows no open Critical at acceptance | Not run — see [defects.md](defects.md) |
| M11-AC2 | This matrix | In progress |
| M11-AC3 | Isolated stack ran, but clean frontend install rejects lock/override mismatch. | Blocked ? QA-B04; fresh-clone reproducibility not established |
| M11-AC4 | 8-step demo script incl. denied case + failure case | Gap — Week 8 |
| M11-AC5 – M11-AC11 | Handover packs verified against their checklists | Gap — Weeks 7–8 |

## Supporting technical checks

| Check | Test | Current status |
|---|---|---|
| Next.js deep route / unknown UI 404 / security headers | `routing.spec.ts` | Pass, full run |
| Unknown API path returns JSON 404 | `api-contract.spec.ts` | Fail QA-006: HTML response |
| Actual session-key rotation / expiry | `e2e/backend/test_controls.py` | Pass on disposable PostgreSQL |
| Database audit immutability | Raw SQL UPDATE and DELETE tests in QA controls | Pass: both rejected by PostgreSQL trigger |
| QA configuration / TypeScript / discovery | Existing QA tooling | Pass: 6 configuration checks; 52 public cases collected (restricted coverage excluded); strict TypeScript passes |
| Build / clean install / lint | Frontend commands | Build Pass; clean install Fail QA-B04; lint Fail QA-B05 |

## Remaining execution dependencies

1. M4 workflow/API/question schema and D-03 approval remain absent; no readiness acceptance result is claimed.
2. D-09 business permission approval remains open. Tested provisional rules are not approved policy.
3. Owners must fix QA-001?006 and frontend lock/lint failures; remote CI and acceptance/UAT remain Not Run.
4. Local frontend runs used recorded manifest-compatible versions (Next 16.4.6, tinypool 2.2.0), not the inconsistent clean lock. Owner reconciliation is required before clean-clone evidence.
