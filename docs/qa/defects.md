# Defect process and register

> **Current open issues are in [ISSUES.md](../../ISSUES.md).** The preference defect of 1 January 2027 is NEW-55: fixed in PR #220, retest by Harish pending. The register below is history.

> **December 3 baseline.** These results describe the earlier implementation. See the [current retest](retest-2026-12-11.md) for results on merged main.

## Week 5-6 findings (3 December 2026)

Executed 3 Dec 2026 on `qa/week5-6-matching-regression-baseline` from `main` `0432d31`, on SQLite and on a disposable PostgreSQL 17.12. The reports are [Week 5 matching](execution-2026-12-03-week5-matching.md) and [Week 6 regression](execution-2026-12-03-week6-regression.md); the release view is the [feature-freeze baseline](feature-freeze-baseline-2026-12-03.md). Severities are QA proposals for Aryan's triage. Second pass on the same day: W5-03 and W5-04 were raised as [#119](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/119) and [#120](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/120) (assigned to Alok, owner of `apps/matching/` under AGENTS §C7). W5-02 and W6-F01 were checked against the open PR heads (#116 `30dbdc3`, #113 `d1fafc2`, extracted read-only) and are fixed there, so no duplicate issue was raised. No one was messaged.

| ID | Finding | Requirement | Proposed severity / priority | Owner / reviewer | Evidence (failing cases) | Status |
|---|---|---|---|---|---|---|
| W5-02 | Django response validation accepts a **ranked** candidate whose mandatory criterion is `fail` or `insufficient_data` | M6-AC1/AC2 | Medium / P2 | Alok / Abhishek, Ajendra | `test_w5_tampered_ranked_candidate_with_failed_mandatory_rule_is_rejected`, `..._unknown_mandatory_rule_is_rejected` | Open on main. **Fixed in open PR [#116](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/116)** (the v2.2 §9.3 re-check rejects both tampered bodies at its head); awaiting merge and QA re-verification |
| W5-03 | The run record takes requirement ID, version and criteria version from the engine response, not the request. A response for another requirement, or one naming an unsubmitted candidate, is stored as `completed` | M6-AC6, D-26 | Medium / P2 | Alok / Abhishek | `test_w5_integration_response_for_another_requirement_is_rejected`, `..._result_for_unsubmitted_candidate_is_rejected` | **Open: [#119](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/119)**. Still reproduces at the #116 head |
| W5-04 | Non-list `warnings`, `explanation` or `criteria` in a 200 body raises `TypeError`, which escapes `run_matching`: no failed run, no audit event | M6-AC5, D-26 | Medium / P2 | Alok / Abhishek | `test_w5_tampered_malformed_list_field_becomes_contract_error` ×3, `test_w5_failure_malformed_success_body_is_a_failed_run_not_a_crash` | **Open: [#120](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/120)**. Partly fixed at the #116 head: three fields are type-checked, `warnings` still raises `TypeError` |
| W6-F01 | Matching, Audit and Opportunities pages show their empty state ("No … Initiated/Records/Opportunities") after an API 500, because `isError` is never read. The Audit page discards returned events and still says "No Audit Records" | M6-AC5 (explicit failure), M10-AC1, ARCHITECTURE §7 | Medium / P2 | Priyanka / Adrika | `workspace-states.qa.test.tsx`: 4 failing Vitest cases | Open on main. **Fixed in open PR [#113](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/113)**: all 7 QA cases pass at its head; awaiting merge and re-verification |
| ISSUE-043 (UI half) | Suppliers page shows only page 1 (25 of 30); no control reaches the rest. The API half passes (all 30 reachable via `next`) | M2-AC3, ISSUE-043 | Medium (ISSUES.md) | Priyanka / Abhishek | `list-pagination.qa.test.tsx` (Fail on main and at the #113 head); `test_w6_r5_issue043_every_record_reachable_through_api_pages` ×3 Pass | Open (ISSUES.md ISSUE-043) |
| ISSUE-029 | Backend has no `seed_demo` command (`CommandError: Unknown command`) | M11-AC3, v2.2 AC-25 | Medium (ISSUES.md) | Vishal | `test_w6_issue029_backend_seed_demo_runs_and_is_idempotent` Fail | Open (ISSUES.md ISSUE-029) |
| W6-02 | Committed `docs/api/openapi.yaml` was generated on SQLite: 21 integer fields carry `int64` bounds (max 9223372036854775807) that the supported PostgreSQL database rejects (max 2147483647) | ARCHITECTURE §5 (OpenAPI is the contract), ISSUE-045 drift check | Low / P2 (proposed) | Abhishek | CI OpenAPI drift step (run 47174733258) fails; local PostgreSQL build reproduces 21 differing bounds | **Open: [#122](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/122)** (assigned to Abhishek, 4 Dec 2026) |
| NEW-01 (existing) | Category fit is not evaluated by default (a Textiles product is ranked for an ELECTRONICS requirement); with AI disabled every run fails | D-21, v2.2 §9.2 | High (existing) | Alok | `test_w5_false_category_mismatch_not_ranked_without_explicit_rule`, `test_w5_failure_ai_disabled_journey_still_completes_under_d21` | Confirmed by execution; not re-raised |

**Reproduction (all findings):** from the repository root, run `<python 3.12 venv>/Scripts/python.exe e2e/scripts/week5-6-qa.py`. The case names above identify each failure. For W6-F01, run `cd frontend; npx vitest run "src/app/(workspace)/workspace-states.qa.test.tsx"`. Steps and expected versus actual behaviour:

- **W5-02:** take a valid engine success body and set `ranked[0].criteria[0].outcome` to `"fail"`, then call `MatchingResponsePayload.from_dict(body)`. *Expected:* `InvalidMatchingPayloadError`. *Actual:* the body is accepted and the candidate keeps rank 1.
- **W5-03:** have a stub engine return a valid body whose `requirement_id` is a new UUID, then call `run_matching(...)` for a ready requirement. *Expected:* a `failed` outcome. *Actual:* `completed`, and the run record carries the foreign requirement ID. The same happens with a `candidate_id` that was never submitted.
- **W5-04:** set `ranked[0].warnings = 5` in a 200 body. *Expected:* a `failed` outcome with an audit event. *Actual:* `TypeError: 'int' object is not iterable` from `matching_response.py`, raised through `run_matching`.
- **W6-F01:** render each page with `apiFetch` rejecting `ApiError(500)`. *Expected:* an error state. *Actual:* the empty-state heading is shown. With the Audit API returning one event, "No Audit Records" is still shown.

Observations that need an owner to confirm expected behaviour (not counted as defects): OBS-01 to OBS-04 in the [Week 5 report](execution-2026-12-03-week5-matching.md#findings).

### Retest of previously reported defects (3 December 2026)

| ID | Last recorded status | Retest on `0432d31` | Evidence | Status now |
|---|---|---|---|---|
| QA-001 | Open (anonymous workspace routes) | Playwright `auth.spec.ts` on the disposable full stack (production Next.js build, 3 Dec): all eight workspace routes redirect an anonymous browser to login | [Playwright evidence](https://github.com/aryanghai12/InChi-Pilot-Gateway/blob/8069cbe51d0e6c974a273116d287ef353f7c7f2c/docs/qa/evidence/week5-6/playwright-stack-2026-12-03.json): 52/52 Pass | **Fixed** (ISSUE-022/023 track the remaining demo-session item) |
| QA-002 | Open (`.env.example` ignored) | `git check-ignore -v frontend/.env.example` exits 1; the file is tracked | Command output | **Fixed** |
| QA-003 | Open (implicit USD) | Priced product without currency gives 400 `currency` | `test_w6_retest_qa003_...` Pass | **Fixed** |
| QA-004 | Confidential | Closed in ISSUES.md (AUD-01, #83). Not independently re-executed (restricted). | ISSUES.md closed log | Closed (owner record) |
| QA-005 | Open (HTML CSRF) | Login without CSRF gives 403 JSON `csrf_failed` and no session | `test_w6_retest_qa005_...` Pass | **Fixed** |
| QA-006 | Open (HTML 404 via proxy) | Backend gives JSON 404 (APIClient), and `api-contract.spec.ts` through the Next.js rewrite on the full stack also gives JSON 404 | `test_w6_retest_qa006_...` Pass; Playwright 52/52 | **Fixed** |
| W4-01, W4-02, W4-03, W4-05 | Fixed 29 Nov | Week 4 file re-run: 113 passed / 0 failed | Runner evidence | **Fixed (no regression)** |
| W4-06 | Open (no-op PATCH bumps version) | The 6 cases now pass. Fixed by `38c6ec8` (#112). | Runner evidence | **Fixed** |
| W4-04 | Blocked | Unchanged | 2 Blocked cases | Blocked |
| ISSUE-009 | Open | PATCH name on a priced product gives 400 `currency` | `test_w6_retest_issue009_...` Fail | **Open (reproduced)** |
| ISSUE-011 | Open | Authenticated POST without CSRF gives `permission_denied` | `test_w6_retest_issue011_...` Fail | **Open (reproduced)** |
| ISSUE-007 | Partly resolved | A closed requirement stays closed after `PATCH requirement_status=draft` | `test_w6_retest_issue007_...` Pass | Reopen path **not reproduced**; the remaining transition-table work is not asserted |
| NEW-24 | Open | Answers edited in `submitted`, `under_review` and `review_complete` (200) | `test_w6_retest_new24_...` ×3 Fail | **Open (reproduced)** |
| NEW-26 | Open | `"version": "1.0"` gives 500 | `test_w6_retest_new26_...` Fail | **Open (reproduced)** |
| ISSUE-016 | Open | Orphan evidence gives 201 | `test_w6_retest_issue016_...` Fail | **Open (reproduced)** |
| QA-B04 / QA-B05 | Blocker | `npm ci` and `npm run lint` pass | Week 6 report | **Resolved** |

---

**Week 4 update, retested 30 November 2026:** [execution evidence and retest](execution-2026-11-23-week4.md), [issue drafts (published as #101–#104)](week4-issue-drafts.md). Original run 23 November on main `e4e320d`: 116 passed / 17 genuine product failures / 10 Blocked, 0 errors. Retest after merging main `61d99ae` into the QA branch, with the assertions tightened in PR review (committed `e7dfcee`): **179 passed / 6 failed / 10 Blocked** (SQLite) and **181 passed / 6 failed / 8 Blocked** (PostgreSQL 17 + pgvector), 0 errors. All four confirmed findings are fixed on main and their issues are closed. The six failures are a new finding, W4-06. W4-04 remains Blocked.

| ID | Finding | Requirement | Severity | Owner / reviewer | 23 Nov result | Status after 30 Nov retest |
|---|---|---|---|---|---|---|
| W4-01 | Analyst PATCH bypasses reviewer outcome/status and can forge submitted-by/reviewer | M4-AC2/3/5 | High | Abhishek / Ajendra | 6 failures; 200 and unauthorized values stored | [#101](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/101) closed 29 Nov; fix `2827ffd`, `1d0bbe8`. Fixed: protected values are no longer stored (200, field ignored). The same 6 cases now fail on W4-06 |
| W4-02 | Review actions accept Draft, Submitted, Review Complete and Archived | M4-AC3/4, v2.2 section 8.1 | High | Abhishek / Adrika | 8 failures; 200 | [#102](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/102) closed 29 Nov; fix `1d0bbe8`. 8 cases Pass: 400 `invalid_transition`, state and version unchanged |
| W4-03 | Submission accepts referenced document without Evidence record | M4-AC1, v2.2 section 6.1 | High | Abhishek / Vishal | 1 failure; 200 | [#103](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/103) closed 29 Nov; fix `1d0bbe8` (matching rule marked UNAPPROVED in code). 1 case Pass, plus 3 matching-rule cases Pass (linked 200; wrong criterion 400; wrong name 400) |
| W4-04 | Mandatory assessment evidence applicability contract absent | v2.2 AC-07/08, M4-AC2/3 | Not assigned | Adrika / Abhishek | 2 cases Blocked | Still Blocked; no issue. Open question: does the `evidence_required` flag on `GET /api/v1/assessments/criteria/` count as the agreed contract? CR-13, used by the fixture, has `evidence_required: false` |
| W4-05 | Buyer readiness omits specification gate on action and PATCH | M5-AC2, v2.2 AC-11 | High | Abhishek / Adrika | 2 failures; 200 | [#104](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/104) closed 29 Nov; fix `939d501`. 2 cases Pass |
| W4-06 | No-op PATCH of protected readiness fields bumps `version` and writes an empty `update` audit event | M4-AC5/6, M3/M4 concurrency, v2.2 AC-23 | Proposed Medium | Abhishek / Ajendra | Not tested (assertion added 30 Nov) | Found 30 Nov in PR review: 6 failures; 200, `version` 1 → 2, `update` event with `changes == {}`, then 409 for a client holding version 1. [Draft](week4-issue-drafts.md#w4-06-no-op-patch-of-protected-readiness-fields-bumps-version-and-writes-empty-audit-event); issue not yet raised |

Related issues **#86** (closed 29 Nov; fixes `9ab80d7`, `d427a9f`) and **#87** (closed 29 Nov; fixes `2a95e78`, `da011e7`) were not fully re-executed in this focused retest; only the Week 4 audit-existence assertions cover them. On 23 November, GitHub open and closed issues were checked through the public REST API, and the then-open **#83 (QA-004/AUD-01), #84 (AUD-15), #85, #86 and #87** were not recreated. W4-03/04 concern assessment evidence linkage/outcome guards, distinct from #86's registry verification write. Missing audit content belongs to #87. Existing security issues were not re-executed as part of this focused run and are not claimed fixed. The old QA-001/003/005/006 statuses below describe 16 November evidence; governance records later fixes. Closed clean-install/lint issues #63/#64 are not current blockers.

Blocked work: mandatory assessment evidence applicability (W4-04), five-role acceptance (D-22), immutable version/history and match-run APIs, assignment/reassessment/archive contracts, approved criteria/reference API (D-23), SEC-03 record boundary definition, concurrency and live browser stack (PostgreSQL triggers were executed in the 30 November retest). Final review corrected the earlier 19-failure/five-defect claim: 17 failures establish four findings; two cases require the applicability contract. These are deferred dependencies, not passing tests or newly reproduced defects. No Gate 2 acceptance is claimed.

---

The remainder preserves the original Week 1-3 defect record and execution context.

**Owner:** Harish Pal · **Triage:** Aryan · **Updated:** 16 November 2026, integrated verification on `test@a7cc398` plus QA-only changes.

All QA-001–004 findings are now confirmed by execution or a deterministic repository check; they are no longer suspected. [Execution report](execution-2026-11-16-integrated.md) links commands, environment and raw output. Product code remains unchanged. No GitHub Issues or messages were sent; owners below identify the required coordination, not a completed notification or accepted assignment.

## Process

Use GitHub Issues/Projects (D-18), with `defect`, severity and module labels. This local register carries the findings for review; external issues were not created in this session.

Lifecycle: `New → Triaged → Assigned → In progress → Fixed → Retest → Closed`, or `Reopened`, `Deferred` / `Duplicate` with a recorded reason. Every record needs requirement, environment/revision, steps, expected/actual, severity, owner and retest evidence. QA reports product defects; the product owner fixes them. Critical defects must close before acceptance; High defects need closure or an approved documented workaround; Medium/Low remain visible.

## Confirmed open defects

| ID | Finding | Requirement | Severity | Owner for coordination | Status |
|---|---|---|---|---|---|
| QA-001 | Anonymous workspace routes render without login | M1-AC1/AC2 | High | Priyanka | Confirmed/reproduced; open |
| QA-002 | Frontend ignore pattern hides `.env.example` | M1-AC6 | Low | Ajendra/Priyanka | Confirmed repository check; open |
| QA-003 | Priced product creation accepts omitted currency | M3-AC2 | High | Abhishek/Vishal | Confirmed API failure; open |
| QA-004 | Confidential security finding; details withheld | M1, D-12 | Critical | Abhishek/Ajendra; triage Aryan | Confirmed; private review required |
| QA-005 | Login CSRF rejection returns HTML instead of structured JSON | M1-AC3, TD-05 | Medium | Abhishek | Confirmed backend/API contract failure; open |
| QA-006 | Unknown API path returns HTML 404 through proxy | TD-09 | Medium | Abhishek/Priyanka | Confirmed API routing contract failure; open |

### QA-001 — Unauthenticated workspace access

- **Environment:** integrated source `a7cc398`, built frontend, PostgreSQL 17 synthetic stack; see report for manifest-compatible dependency versions and clean-lock limitation.
- **Steps:** fresh browser context, no session; open `/requirements`, `/matching`, `/opportunities`, `/audit` individually.
- **Expected:** redirect to `/login?next=<requested path>`; no authenticated workspace.
- **Actual:** all four remain on their workspace URL. The fallback demo-user implementation is still present. Dashboard/suppliers/products/readiness redirect cases pass; those passing cases do not close the remaining route failures. No protected backend-data exposure is claimed from this UI finding alone.
- **Evidence/retest:** [sanitized execution record](execution-2026-11-16-integrated.md); four normal failing assertions in `auth.spec.ts`. Owner must fix the shared guard, then rerun all eight routes.

### QA-002 — `.env.example` ignored

- **Steps:** `git check-ignore -v frontend/.env.example`.
- **Expected:** placeholder configuration can be tracked.
- **Actual:** `frontend/.gitignore:34:.env*` matches. Root ignore exceptions do not override the deeper frontend rule. This proves the prospective example would be ignored; it is not evidence of a leaked secret.
- **Evidence/retest:** [raw check](evidence/delivery/sanitized-results.json). Fix belongs to Ajendra/Priyanka; QA did not edit either ignore file.

### QA-003 — Explicit currency validation

- **Steps:** authenticate synthetic analyst, create supplier, POST a product with positive `price_min`/`price_max` and no `currency`.
- **Expected:** HTTP 400 with a currency field error (M3-AC2).
- **Actual:** HTTP **201**. Source defines a USD default and lacks the explicit-currency gate; the runtime test confirms acceptance of the incomplete input. The response currency itself was not separately captured as evidence.
- **Evidence/retest:** `registry-api.spec.ts` omitted-currency assertion in [sanitized execution record](execution-2026-11-16-integrated.md). Remains a normal failing test.

### QA-004 ? Confidential security finding

Details and restricted evidence are preserved in a separate local confidential report. No public reproduction or diagnostic is included. Private owner review is required before any disclosure.

### QA-005 — Structured CSRF response missing

- **Steps:** send anonymous login with missing CSRF cookie/token, then with a bootstrapped cookie but invalid header.
- **Expected:** HTTP 403 JSON with `code=csrf_failed`; no session is issued.
- **Actual:** HTTP **403**, content type **text/html**. CSRF protection is enforced, but its required JSON error contract and client retry signal are absent.
- **Evidence/retest:** [QA backend controls](evidence/delivery/sanitized-results.json), plus missing/invalid-CSRF failures in the [sanitized execution record](execution-2026-11-16-integrated.md). Do not weaken the tests to accept HTML.

### QA-006 — API 404 content type

- **Steps:** GET `/api/v1/qa-no-such-endpoint/` through Next.js.
- **Expected:** Django JSON 404, not an HTML page (TD-09).
- **Actual:** HTTP **404** with **text/html**.
- **Evidence/retest:** `api-contract.spec.ts` in [sanitized execution record](execution-2026-11-16-integrated.md). Owner should supply the agreed JSON handler; QA leaves product routing unchanged.

## Dependencies and build blockers

| ID | Current state | Required action |
|---|---|---|
| QA-B01 | **Resolved for local verification:** source integrated, isolated stack executed and removed | Preserve the new evidence; earlier blocked results remain historical |
| QA-B02 | **Blocked:** readiness backend workflow/API/schema absent; D-03 open, D-09 unapproved | Abhishek/Adrika/Vishal provide contract/schema; BNCS approval recorded before acceptance |
| QA-B03 | **Locally unblocked / source dependency still open:** backend requirements omit psycopg; existing database requirements provide it | QA CI/local runner install both existing requirement files; Abhishek/Vishal reconcile standalone backend dependency declaration |
| QA-B04 | **Confirmed clean-install blocker:** `npm ci` rejects tinypool 1.1.1 versus override resolving 2.2.0 | Priyanka/Ajendra regenerate/review the lockfile; local no-save install is temporary evidence, not clean-clone proof |
| QA-B05 | **Confirmed CI blocker:** frontend lint reports 36 errors and 5 warnings | Priyanka fixes product files; QA reruns the gate afterward |

The initial browser 403 test failed because an unscoped alert locator matched Next.js's route announcer as well as the product alert. QA scoped it to the error banner and the focused retest passed, including live 403 and session preservation. This was a repaired test defect, not an unresolved product defect. No expected-failure marker or skipped case hides any remaining failure.
