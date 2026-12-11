# Week 6 feature-set regression and defect retest

> **December 3 baseline.** These results describe the earlier implementation. See the [current retest](retest-2026-12-11.md) for results on merged main.

Owner: Harish Pal (QA). Responsibility window: Week 6, 30 November–4 December 2026 ("feature-set regression and defect baseline"). **Executed 3 December 2026**, within the window, before Gate 3 on 4 December.

Branch: `qa/week5-6-matching-regression-baseline` from `main` `0432d31`. QA-only changes; no product code was changed. The defect baseline is in [feature-freeze-baseline-2026-12-03.md](feature-freeze-baseline-2026-12-03.md).

## Scope derived from the repository

| Journey step (AGENTS.md §A) | Implemented on `main`? | Regression coverage |
|---|---|---|
| 1. Sign in, role-aware workspace | Yes (M1 API). Frontend route guard exists. | Real CSRF and login endpoints, `me`, logout, then 401. Role read matrix. Browser routing not run. |
| 2. Supplier and product records | Yes (M2/M3 API and UI) | Create, complete, product link, validation, stale writes, archive |
| 3. Readiness assessment and review | Yes (M4 API) | Create, submit, start review and complete review via API. Self-review is denied. Locked-state edits (NEW-24). |
| 4. Buyer requirement | Yes (M5 API) | Create with structured criteria, mark ready, stale write, closed-to-draft PATCH |
| 5–6. Matching and explained results | Engine and Django client only; no API or UI | Stored records go through the real engine at service level (see [Week 5](execution-2026-12-03-week5-matching.md)). The API is asserted absent. |
| 7. Disposition | **Not implemented** | Asserted absent (JSON 404); Blocked |
| 8. Opportunity (M8) | **Not implemented**: `apps/opportunities` has no models, views or URLs; the UI is a placeholder | Asserted absent (JSON 404); Blocked |
| 9. Dashboard (M9) | API live (PR #110). The UI does not use it (ISSUE-025). | Database reconciliation, archived exclusion, no forbidden metrics, read-only |
| 9. Audit history (M10) | API live (PR #110). The UI discards the API data (W6-F01). | Trace of every journey step, role scoping (list and detail), read-only API, filter validation, PostgreSQL trigger |

## Regression suite (`e2e/backend/test_week6_regression.py`, 68 cases)

| Group | Cases | Content |
|---|---:|---|
| R1 priority journey | 1 | The whole journey above, with three real sign-ins. The stored run is audited as `match_run`. Dashboard counts are compared with direct database queries. Audit events exist for create, complete, product create, submit, start review, review, mark ready and match run. Login events are visible to the Admin only. Logout, then 401. |
| R2 permissions | 21 | 6 denied writes: 403 `permission_denied`, no row created, session still valid. A 14-case read matrix, including anonymous 401 with an envelope. Self-review is denied. |
| R3 audit | 6 | Login events hidden from the Analyst (list and detail 404) but visible to the Admin, with no password. POST, PUT, PATCH and DELETE give 405 and leave the record unchanged. Date filter validation. |
| R4 dashboard | 3 | Archiving a supplier removes it from totals, products, review counts and the work queue. No score, percentage, average, match or opportunity fields (D-24). POST gives 405. |
| R5 validation and consistency | 15 | 6 product field errors (incl. v2.2 AC-03 negative capacity and lead time) and an invalid supplier email, each with no row created. 3 stale-version 409s (supplier, product, requirement) with no mutation. Malformed JSON gives a 400 envelope. No product under an archived supplier. ISSUE-043 API half: all 30 records reachable via `next` (×3). |
| R6 defect retests | 11 | QA-003, ISSUE-009, QA-005, ISSUE-011, QA-006 (backend part), ISSUE-007, NEW-24 (×3), NEW-26, ISSUE-016 |
| R7 absent features | 4 | `/opportunities/`, `/matching/runs/`, `/match-runs/` and `/dispositions/` give JSON 404 |
| ISSUE-029 seed check | 1 | `manage.py seed_demo` runs on an empty database, meets the minimums in the issue and is idempotent |
| Blocked | 6 | M8 opportunities, M6/M7 API journey, M9 UI, M10 UI, five-role matrix (D-22), seed-volume reconciliation (ISSUE-029) |

Frontend: `frontend/src/app/(workspace)/workspace-states.qa.test.tsx` has 7 Vitest cases, and `list-pagination.qa.test.tsx` has 1 (ISSUE-043 UI half: all 30 suppliers reachable). The 7 cases check that each of the Matching, Audit and Opportunities pages requests its documented resource endpoint (3 cases). They also check that a 500 is not shown as an empty state (3 cases), and that the Audit page does not claim "No Audit Records" when events are returned (1 case).

Role checks describe the current **UNAPPROVED** three-role policy (D-09, D-22). They do not approve it.

## Execution

Commands and environment are as in the [Week 5 report](execution-2026-12-03-week5-matching.md#execution). The frontend commands were run in `frontend/` after a clean `npm ci` (Node 22.19.0).

| Suite | SQLite: passed / failed / Blocked | PostgreSQL 17.12: passed / failed / Blocked |
|---|---:|---:|
| **Week 6 regression** (`test_week6_regression.py`) | **54 / 8 / 6** | **54 / 8 / 6** |
| Week 5 matching (`test_week5_matching.py`) | 98 / 10 / 6 | 98 / 10 / 6 |
| Week 4 retest (`test_week4_workflows.py`) | 113 / 0 / 8 | 113 / 0 / 8 |
| QA controls (`test_controls.py`) | 4 / 0 / 2 | 6 / 0 / 0 |
| Backend apps: accounts 32, registry 20, readiness 17, demand 5, matching 63, dashboard 10, audit 18 | 165 / 0 / 0 | 165 / 0 / 0 |
| **Django total** | **434 / 18 / 22**, exit 1 | **436 / 18 / 20**, exit 1 |
| Engine (`ai_matching/tests`) | 148 / 0 / 2 | 148 / 0 / 2 |

Final run on 3 Dec at 18:06 UTC (SQLite) and 18:09 UTC (PostgreSQL), after the second pass. 0 errors. Exit 1 is expected: every one of the 18 failures is a product finding, listed below and in the [baseline](feature-freeze-baseline-2026-12-03.md). The sanitised per-case results are in [archived evidence](https://github.com/aryanghai12/InChi-Pilot-Gateway/tree/8069cbe51d0e6c974a273116d287ef353f7c7f2c/docs/qa/evidence/week5-6).

| Frontend check | Result |
|---|---|
| `npm ci` (clean, from lockfile) | Pass (QA-B04 no longer reproduces) |
| `npm run lint` | Pass, 0 problems (QA-B05 no longer reproduces) |
| `npm run typecheck` | Pass |
| `npm test` (Vitest) | 45 passed / 5 failed. The failures are W6-F01 (×4) and ISSUE-043 (×1); the 42 existing cases pass. |
| `npm run build` | Pass (exit 0) |
| Playwright through the Next.js proxy (`local-qa.py`, disposable PostgreSQL 17 stack) | **52 passed / 0 failed** ([evidence](https://github.com/aryanghai12/InChi-Pilot-Gateway/blob/8069cbe51d0e6c974a273116d287ef353f7c7f2c/docs/qa/evidence/week5-6/playwright-stack-2026-12-03.json)) |

Other checks on this branch:

- `ruff check` and `ruff format --check` on the new QA Python files: all pass.
- The CI YAML parses.
- `git check-ignore frontend/.env.example`: not ignored (QA-002 fixed).

Corrections during execution: 4 cases first failed because of QA fixture errors, not product behaviour. I assumed the wrong response nesting for supplier completion and the wrong object type for login audit events (`user`, action `login`). In the stale-version case, the priced fixture product hid the stale-version check behind ISSUE-009. Separately, an ORM-created requirement lacked a category, which the API requires. All four were fixed; none is counted as a product result. The runner also lists app suites explicitly, because pytest silently drops `apps/readiness/tests.py` when `apps` is also passed (the NEW-10 pattern).

## Week 6 results

| ID | Result | Status |
|---|---|---|
| R1 journey (M1–M5, M6 service level, M9, M10) | **Pass** on both databases | Integrated for implemented modules |
| ISSUE-009 | Fail: PATCH `product_name` on a priced product gives 400 `currency` | Open |
| ISSUE-011 | Fail: authenticated POST without CSRF gives 403 `permission_denied`, not `csrf_failed` | Open |
| NEW-24 | Fail ×3: `submitted`, `under_review` and `review_complete` answers changed with 200 | Open |
| NEW-26 | Fail: `"version": "1.0"` on an assessment PATCH gives 500 | Open |
| ISSUE-016 | Fail: orphan evidence gives 201 | Open |
| ISSUE-029 | Fail: `Unknown command: 'seed_demo'` in `backend/` | Open (Vishal) |
| ISSUE-043 | UI Fail: Suppliers shows 25 of 30 with no way to reach the rest; API Pass | Open (Priyanka/Abhishek) |
| **W6-F01** (new) | Fail ×4 (Vitest): Matching, Audit and Opportunities pages show their empty state after a 500. The Audit page shows "No Audit Records" when the API returns events. | Open on main; **all 7 cases pass at the head of open PR [#113](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/113)** |

Retests that now pass (fixed on `main`):

- QA-003 (omitted currency gives 400).
- QA-005 (login without CSRF gives 403 JSON `csrf_failed` and no session).
- QA-001 (all eight workspace routes redirect anonymous users) and QA-006 (JSON 404 through the Next.js rewrite): Playwright on the full stack, 52/52.
- ISSUE-007 reopen path (a closed requirement stays closed after a status PATCH).
- W4-01, W4-02, W4-03, W4-05 and W4-06 (the Week 4 file has 0 failures; W4-06 was fixed by `38c6ec8`, #112).

The full retest table is in [defects.md](defects.md#retest-of-previously-reported-defects-3-december-2026).

## Not executed

- Browser UI journeys beyond the existing 52 Playwright cases (no Playwright case drives matching, dashboard or audit pages yet; on main those pages are not wired).
- The dashboard figures as shown in the UI (ISSUE-025).
- Remote GitHub Actions for this branch (not pushed).
- Backup and restore (Vishal's area).
- Concurrency races beyond sequential stale writes.
- Security headers and `check --deploy` (Ajendra's area).

## Second pass, 3 December 2026: root cause of the 17 failures and blocking CI

### The 17 failures are not Week 4 failures returning

The Week 4 run on 23 Nov also had exactly 17 failures (116 passed / 17 failed / 10 Blocked, PR [#105](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/105), commit `f412132`). Comparing failing test names shows **no overlap**:

- Week 4 (23 Nov): 17 cases, all in `test_week4_workflows.py`. These were W4-01 (6), W4-02 (8), W4-03 (1) and W4-05 (2), fixed by `2827ffd`, `1d0bbe8` and `939d501` (#101–#104, closed 29 Nov). W4-06 (6 cases, 30 Nov retest) was fixed by `38c6ec8` (#112/#117). PR #105 was approved by Aryan on 3 Dec and merged as `0432d31`.
- Today `test_week4_workflows.py` gives **113 passed / 0 failed / 8 Blocked** on both databases. No Week 4 fix has regressed.
- The 17 failures in the first 3 Dec run are all **new test cases added on 3 Dec** in `test_week5_matching.py` (10) and `test_week6_regression.py` (7). They had never run before, so none is a regression. The count of 17 is a coincidence. Sources: `evidence/week4/summary.json`, `evidence/week4/retest-2026-11-30-sqlite.json` and [archived SQLite results](https://github.com/aryanghai12/InChi-Pilot-Gateway/blob/8069cbe51d0e6c974a273116d287ef353f7c7f2c/docs/qa/evidence/week5-6/backend-sqlite-2026-12-03.json).

| Failing cases | Classification | Origin of the behaviour | Tracking |
|---|---|---|---|
| `test_w5_false_category_mismatch_*`, `test_w5_failure_ai_disabled_*` (2) | Genuine product defect (D-21 design gap) | Hybrid engine design, `ae9884b` (Alok, 19 Nov) | NEW-01; fix in open PR #116 |
| `test_w5_tampered_ranked_candidate_*` (2) | Genuine product defect | Response parser `9b810a6` / `ae9884b` (Alok) | W5-02; fixed at the #116 head |
| `test_w5_integration_response_for_another_requirement_*`, `..._unsubmitted_candidate_*` (2) | Genuine product defect | `result_handler.build_run_record`, `ae9884b` (Alok) | [#119](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/119) |
| `test_w5_tampered_malformed_list_field_*` ×3, `test_w5_failure_malformed_success_body_*` (4) | Genuine product defect | `matching_response.py` `9b810a6`; `run_matching` catches only `MatchingEngineError` (`ae9884b`) | [#120](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/120); partly fixed at the #116 head |
| `test_w6_retest_issue009_*` (1) | Genuine product defect (side effect of a fix) | `baeb8c9` (Abhishek, 17 Nov, QA-003 fix #60) reads `initial_data["currency"]` | ISSUE-009 |
| `test_w6_retest_issue011_*` (1) | Genuine product defect | No CSRF mapping in the exception handler since the backend skeleton | ISSUE-011 |
| `test_w6_retest_new24_*` ×3 | Genuine product defect | Readiness lifecycle APIs `19ec1c2` (Abhishek, 20 Nov) have no state guard on PATCH | NEW-24 |
| `test_w6_retest_new26_*` (1) | Genuine product defect | `int(initial_data["version"])` in the readiness serializer (`19ec1c2`) | NEW-26 |
| `test_w6_retest_issue016_*` (1) | Genuine product defect | Evidence serializer has no parent requirement | ISSUE-016 |

None is a test or fixture defect, a changed contract or an environment issue. During the first pass, 8 QA-side mistakes were fixed before any result was counted (listed under "Corrections during execution" above and in the Week 5 report). One forthcoming **contract change** is known: open PR #116 (v2.2 rules engine, contract `0.3.0-proposed`) removes `ai_matching.core.scoring_config`, the hybrid test factories and `embedding_provider_dependency`. `test_week5_matching.py` fails to import against its head, so the engine-level part of the Week 5 suite must be rebased onto the new contract when #116 merges (QA follow-up, Harish). Two further QA harness corrections came from running `workspace-states.qa.test.tsx` against the #113 head. First, the check that a page calls its endpoint required an exact list of calls; it now requires a request to the page's resource endpoint, because #113 pages also call `/auth/me/` and add `?page=1`. Second, a `next/navigation` stub was added for pages that read the URL. Neither changes what the failure assertions check, and both still fail or pass identically on main. The second pass added 8 cases (AC-03 ×3, ISSUE-043 ×3 API and 1 UI, ISSUE-029). ISSUE-029 is the 18th backend failure.

### CI (ISSUE-045, NEW-10)

`.github/workflows/ci.yml`, backend job. Every step is **blocking**; `if: !cancelled()` only lets later steps run and report after an earlier failure. The earlier non-blocking (`continue-on-error`) step from the first pass was removed.

| Step | Command | Local result (3 Dec) |
|---|---|---|
| Backend app suites | `pytest --ds=config.settings -o "python_files=tests.py test_*.py" apps` | 165 collected (143 without the override). The 22 extra are the readiness and demand `tests.py` files (NEW-10). All pass. |
| Matching engine | `pytest ai_matching/tests` with `REQUIRE_ENGINE_TESTS=1` and `ai_matching/requirements-dev.txt` installed | 148 passed / 2 Blocked (real-model tests, D-11) |
| QA cross-stack | controls + Week 4 + Week 5 + Week 6 files | **Fails**: 18 product defects above |
| Ruff | `ruff check . ../e2e` | **Fails**: backend findings (NEW-19, Abhishek/Alok): 147 locally on Windows, 148 on the Linux runner. `e2e/` is clean from both the repository root and `backend/`: 9 findings fixed, and 4 import-order findings that appeared only when run from `backend/` fixed with `e2e/ruff.toml` (first-party packages). |
| OpenAPI drift | `manage.py spectacular --file ../docs/api/openapi.yaml` then `git diff --exit-code` | **Fails on CI (real drift, W6-02).** My earlier local "no drift" result compared SQLite builds only. The committed schema is identical to a SQLite build; a PostgreSQL 17 build (the supported database, and the CI service) differs in 21 integer bounds (`maximum: 9223372036854775807`, `format: int64` → `maximum: 2147483647`). |
| Frontend job (unchanged) | lint, typecheck, `npm test`, build | `npm test` **fails**: W6-F01 ×4, ISSUE-043 ×1 |

The D-26 failed-run test against a real MatchRun model stays Blocked until NEW-01 and the run storage land (#116 adds the contract; MatchRun storage is Vishal's). The pipeline cannot be green until the owners close the defects above or record approved exceptions. CI has not run on GitHub for this branch (not pushed).

### First GitHub Actions run on PR #121 (3 December 2026, run 47174733258)

| Job / step | Result | Matches local? |
|---|---|---|
| backend: `manage.py check`, `makemigrations --check` | Pass | Yes |
| backend: `pytest apps` (with `-o python_files`) | 165 passed | Yes |
| backend: engine suite | 148 passed / 2 skipped | Yes |
| backend: QA cross-stack | 271 passed / 18 failed / 20 skipped | Yes (the same 18 product defects) |
| backend: Ruff | Fail, 152 = 148 backend (NEW-19) + 4 `e2e` import-order findings | `e2e` part fixed in the follow-up commit |
| backend: OpenAPI drift | Fail, 21 integer bounds | No: a local SQLite-only comparison hid it. Real finding W6-02 |
| backend: database model tests | 11 passed | Yes |
| frontend: lint, typecheck | Pass | Yes |
| frontend: `npm test` | Fail (W6-F01 ×4, ISSUE-043) | Yes; `build` was skipped after the failure |
| qa-tooling, application-source | Pass | Yes |
| Security workflow (Ajendra): gitleaks, pip-audit/bandit, npm audit, hygiene | Pass | n/a |

**W6-02 ([#122](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/122), proposed Low, assigned to Abhishek, who owns `docs/api/openapi.yaml`):** the committed OpenAPI schema was regenerated on SQLite (`e5a622f`, 1 Dec). Django's SQLite backend reports 64-bit integer ranges, so every `IntegerField` and `PositiveIntegerField` is published with `int64` bounds that PostgreSQL rejects above 2147483647. Fix: regenerate with `DATABASE_URL` pointing at PostgreSQL, as CI does. The CI step stays blocking. Open PRs #113, #116 and #118 all carry the same 21 SQLite bounds.

### Open PRs re-checked against these suites (read-only `git archive` of each head)

| PR | Head | Result with the QA suites |
|---|---|---|
| [#116](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/116) (Alok, v2.2 rules engine) | `30dbdc3` | Its own suites pass (engine 164, Django matching 75). W5-02 fixed; #119 still reproduces; #120 partly fixed. `test_week5_matching.py` does not import (contract change); it must be rebased when #116 merges |
| [#113](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/113) (Priyanka, M6–M8 UI) | `d1fafc2` | Vitest 71 / 72: W6-F01 fixed; ISSUE-043 still fails |
| [#118](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/118) (Abhishek, ISSUES.md fixes) | `e8e090f` | Week 5 + Week 6 files: 159 passed / 11 failed / 12 blocked. **All 7 Week 6 backend retests pass** (ISSUE-009, ISSUE-011, NEW-24 ×3, NEW-26, ISSUE-016). The remaining failures are ISSUE-029 and the 10 Week 5 matching cases, which #118 does not touch. #118 also stops the empty-`DATABASE_URL` SQLite fallback (`USE_SQLITE=True` is now needed); `e2e/scripts/week5-6-qa.py` must set it once #118 merges |
