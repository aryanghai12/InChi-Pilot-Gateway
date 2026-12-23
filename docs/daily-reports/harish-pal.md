# Harish Pal — QA & Test Automation Engineer

## Week 8 - 14 December–18 December 2026

**Completed**

- Reconciled the Week 7 UAT findings with the BNCS-confirmed v1.3 configuration. Updated prerequisites and expected results, mapped decisions to test cases, and recorded defect owners and retest status. Preserved the original Week 7 execution results. [QA addendum](https://chatgpt.com/library?file_id=libfile_58042ecbc3d0819191a86d30e2b44fa6&account_id=personal) · [Revised UAT checklist](https://chatgpt.com/library?file_id=libfile_93a1714a86548191a8f4b9acb7aae757&account_id=personal)
- Prepared a UAT runbook with test steps, pass criteria and evidence requirements for all 13 runnable cases, plus owners and prerequisites for all 36 blocked cases. Added one targeted regression case for the v1.3 Ready gate. [UAT runbook](https://chatgpt.com/library?file_id=libfile_7d07c15f84048191a48da3c24811f02c&account_id=personal)
- Refreshed the Week 5–6 QA branch with merged frontend fixes and updated the matching regression fixtures for the v1.3 contract. Opened a separate one-file PR to update the Week 4 Ready workflow fixture, preserving the test name and assertions for traceability. [PR #121](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/121) · [PR #145](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/145)

**Meetings, reviews and coordination**

- Reviewed Alok’s Matching Evaluation Pack with Aryan on 17 December. The revised pack includes the requested boundary-test references, candidate-order checks, clarification of engine versus API coverage, and reproducibility details. [Revised evaluation pack](https://chatgpt.com/library?file_id=libfile_4fa5498ea6d48191894538429d3f7e66&account_id=personal)
- Confirmed QA support for retaining the synthetic `ELIGIBLE` example for ISSUE-029 with its fixture-only identifiers and warning. Live matching still requires separate AC-25 verification. [Issue #129](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/129) · [PR #141](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/141)

**Tests and validation**

- **PR #121:** Local validation recorded 91 frontend, 290 Django and 197 matching-engine tests passed. The cross-stack suite recorded 269 passed, 20 skipped and 1 failed. The failure was the missing `seed_demo` command in the live backend. GitHub backend CI remained red. [PR #121 CI](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/49269761827)
- **PR #145:** The targeted Ready workflow test passed locally against PR #138 with the fixture change applied. Both CI and Security & DevSecOps CI passed on PR #145. [CI](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/50224581436) · [Security CI](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/50224581536)
- **Integrated UAT:** The revised v1.3 plan records 0 passed, 0 failed, 13 not run, 36 blocked and 2 out of scope. The reconciliation recorded no new integrated executions. The original Week 7 results are preserved in the workbook.

**Blocked, dependencies and decisions needed**

- Full integrated UAT remains **Not Ready** pending the Ready-gate fix, live match-run persistence and authorised retry, Reviewer disposition, and approval of the cumin seeds and black pepper attribute dictionary. [PR #138](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/138) · [QA addendum](https://chatgpt.com/library?file_id=libfile_58042ecbc3d0819191a86d30e2b44fa6&account_id=personal)

**Next steps**

- Run the 13 runnable UAT cases and record the build revision, actual results and evidence.
- Retest the Ready workflow on PR #138 after PR #145 merges. Rerun PR #121 and the affected UAT cases after the seed fix and their integration dependencies are available.


## Week 7 - 7 December-11 December 2026

**Completed**
- Reviewed the Baseline v2.2 UAT checklist and expanded it from 45 to 50 scenarios. Recorded readiness, execution results, dependencies and evidence separately.
- Completed the Week 7 QA report and issued a **Not Ready for full UAT** recommendation for the tested build. The remaining ready scenarios can proceed.
- Retested Week 5–6 automation against `main` at `6a90a94`. The retest covered the merged deterministic matching contract, registry and readiness fixes, and the PostgreSQL OpenAPI correction. [December 11 regression retest](https://github.com/aryanghai12/InChi-Pilot-Gateway/blob/581ec90fd1f820033b39a85d486ef7c350e9e6f9/docs/qa/retest-2026-12-11.md)

**Meetings, reviews and coordination**
- Reviewed the BNCS matching decisions dated 8 and 11 December and mapped the applicable directions to the UAT checklist and QA findings. [Governance PR #124](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/124)
- Tracked supplier pagination, Audit and Opportunities error states, and live-backend demo data as separate findings. The original PR #121 run remains the evidence for the failures observed on its December 11 revision. [PR #121 CI](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/48768820615) · [Issue #128](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/128) · [Issue #129](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/129)

**In progress**
- PR #121 remains open. The supplier pagination test passed with the relevant #126 changes applied, and #126 merged on 11 December. PR #132 subsequently closed #128. Both frontend fixes require a rerun of the exact QA suite on a refreshed #121 branch. [PR #121](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/121) · [PR #126](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/126) · [PR #132](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/132)
- PR #130 merged on 14 December with matching contract `0.4.0-proposed`. The six BNCS discrepancies below describe the 11 December build. QA retesting against the merged rules is pending. [PR #130](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/130)

**Tests and validation**

| Check on the 11 December build | Result |
|---|---|
| Integrated UAT checklist | 2 passed, 0 failed, 10 ready and not run, 36 blocked, 2 not applicable |
| Playwright browser and API regression through Next.js | 52 passed on the isolated local stack |
| Frontend Vitest on `main` | 64 passed |
| Matching engine regression | 164 passed, 2 skipped |
| Django and Week 4 regression checks | 378 passed, 10 skipped. Three initial local setup failures passed on focused rerun after the checkout was corrected. |
| Focused BNCS matching checks | 5 passed, 6 failed against the 11 December directions |

- The two integrated UAT passes were supplier creation with a matching audit event and product-to-supplier linkage with unlinked creation rejected.
- The six BNCS discrepancies concerned evidence modes, canonical unit codes, overlapping price ranges, capacity periods, calendar-day lead times and legacy country codes.
- The December 11 PR #121 CI run recorded one backend QA failure for the missing live demo seed and three frontend failures covering pagination and error states. Main CI's Playwright run passed 12 checks and skipped 40 after it could not reach the backend. The local integrated run executed all 52. [Main CI](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/48310477287) · [PR #121 CI](https://github.com/aryanghai12/InChi-Pilot-Gateway/actions/runs/48768820615)

**Blocked, dependencies and decisions needed**
- Full matching-to-disposition UAT awaits persisted match runs, authorised retry, Reviewer dispositions and the remaining role, evidence and configuration decisions. The merged engine rules still depend on application fields and workflows, including price-unit storage and Reviewer-confirmed evidence failures. [PR #130](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/130)
- The live backend still lacks the demo seed command. Issue #129 remains open. [Issue #129](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/129)

**Next week**
- Refresh PR #121 against current `main`, adapt affected assertions to the proposed 0.4.0 contract and rerun the frontend and backend QA checks.
- Execute the remaining ready UAT scenarios and update the checklist as the matching workflow, approved rules and demo-data dependencies become testable.

---

## Week 6 - 30 November-4 December 2026

**Completed**
- Added 68 automated regression cases covering the priority application journey, role permissions, validation, stale writes, dashboard reconciliation, audit scoping and earlier defect retests.
- Added frontend regression checks for error and empty states and supplier pagination. Updated the feature-freeze defect baseline, Baseline v2.2 traceability and QA CI coverage. Submitted with the Week 5 matching work in [PR #121](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/121).

**Meetings, reviews and coordination**
- Compared baseline failures with the available matching, backend and frontend fixes in PRs #116, #118 and #113. Raised the PostgreSQL OpenAPI schema drift as issue #122. [Week 6 execution report](https://github.com/aryanghai12/InChi-Pilot-Gateway/blob/581ec90fd1f820033b39a85d486ef7c350e9e6f9/docs/qa/execution-2026-12-03-week6-regression.md) · [Issue #122](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/122)

**In progress**
- Tracked the fixes needed for the Week 5–6 QA PR and prepared the matching suite for the merged deterministic engine contract.

**Tests and validation**
- Executed on 3 December against `main` at `0432d31`. The Week 6 backend suite recorded **54 passed, 8 failed and 6 blocked** on both SQLite and PostgreSQL.
- Playwright through the isolated Next.js/PostgreSQL stack recorded **52 passed**. Vitest recorded **45 passed and 5 failed**. Frontend lint, typecheck and build passed.
- Detected OpenAPI drift on PostgreSQL. PR #127 later corrected the committed schema and closed issue #122. [OpenAPI fix #127](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/127)

**Blocked, dependencies and decisions needed**
- Persisted match runs, disposition and opportunity APIs, approved five-role permissions and record ownership rules were unavailable for complete acceptance coverage.

**Next week**
- Retest the merged fixes, update the defect baseline and separate executable UAT scenarios from those awaiting implementation or approval.

---

## Week 5 - 23 November-27 November 2026

_Recorded on 14 December. The Week 5 matching tests were written and executed on 3 December, during Week 6._

**Completed**
- Delivered the deferred Week 5 matching scope through PR #121. The 114 cases cover false and missed matches, missing values, input validation, engine response validation, explainability and the boundary between matching results and Reviewer decisions.
- Added D-26 checks for engine failures and the failed-run handoff. Recorded matching findings in issues #119 and #120. [PR #121](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/121) · [Issue #119](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/119) · [Issue #120](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/120)

**Meetings, reviews and coordination**
- No Week 5 QA coordination activity was recorded.

**In progress**
- At the December 3 execution, the engine and Django matching service were testable. Integrated matching and Reviewer disposition remained pending.

**Tests and validation**
- The 3 December matching suite recorded **98 passed, 10 failed and 6 blocked** on both SQLite and PostgreSQL. The separate engine regression recorded **148 passed and 2 skipped**. [Week 5 execution report](https://github.com/aryanghai12/InChi-Pilot-Gateway/blob/581ec90fd1f820033b39a85d486ef7c350e9e6f9/docs/qa/execution-2026-12-03-week5-matching.md)

**Blocked, dependencies and decisions needed**
- Persisted match runs, authorised retry, disposition APIs and integrated results UI were unavailable at the December 3 baseline.

**Next week**
- Rerun the matching suite after contract changes and confirm the failures that remain on the integrated build.

---

## Week 4 - 16 November-20 November 2026

**Product target:** Buyer demand and rule approval gate.

### Completed

- Implemented 115 automated cases covering M4 China-readiness and M5 Buyer Requirements workflows, including evidence linkage, reviewer actions, state transitions, field validation, role boundaries and CSRF.
- Extended CI and local regression execution and updated traceability, defect records and sanitised evidence.
- Reported four confirmed product defects. [#101 Readiness workflow and actor fields](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/101) · [#102 Review transitions](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/102) · [#103 Evidence linkage](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/103) · [#104 Buyer specification gate](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/104)

### Testing and Validation

_Executed on 23 November against the Week 4 implementation._

| Suite or environment | Passed | Failed | Blocked |
|---|---:|---:|---:|
| New Week 4 tests, local SQLite | 90 | 17 | 8 |
| Existing backend regression, local SQLite | 26 | 0 | 2 |
| **Total local execution** | **116** | **17** | **10** |
| **GitHub Actions, PostgreSQL** | **118** | **17** | **8** |

- All 17 initial failures mapped to the four reported product defects. PostgreSQL CI also executed two trigger checks that were blocked locally.
- Ruff, formatting, CI YAML and Git diff checks passed. Frontend, E2E, QA tooling and security CI checks passed.

### Dependencies / Blockers

- W4-04 mandatory evidence applicability required an agreed contract. Five-role permissions, immutable history, assignment actions and approved reference APIs also remained dependent on implementation or governance decisions.

### Delivery

- Branch `qa/week4-demand-readiness-boundaries`. Evidence in [execution-2026-11-23-week4.md](../qa/execution-2026-11-23-week4.md) and [traceability.md](../qa/traceability.md).
- Issues #101–#104 were fixed and closed on 29 November. PR #105 merged on 3 December. The table retains the original 23 November results. [PR #105](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/105)

---

## Week 3 - 9 November-13 November 2026

**Product target:** Supplier registry and China-readiness workflow.

### Completed

- Extended the QA plan for supplier and product CRUD, role-based access, input validation and regression.
- Reviewed session, CSRF, authorisation and audit-control requirements.
- Identified dependencies on the China-readiness API, schema and workflow decisions. Defined the scope for consolidated Week 1–3 regression.

### Testing and Validation

- Reviewed requirements and test specifications. Integrated execution was recorded on 16 November in the subsequent verification below.

### Dependencies / Blockers

- China-readiness API and schema, D-03/D-09 decisions, and an isolated environment for integrated regression.

---

## Week 2 - 2 November-6 November 2026

**Product target:** Authenticated supplier-product vertical slice.

### Completed

- Established Playwright smoke coverage for authentication, protected routes, session behaviour and API contracts.
- Added frontend and E2E jobs to CI. Updated the QA strategy, traceability and defect documentation.
- Identified route protection and frontend configuration issues for follow-up.

### Testing and Validation

- Executed available frontend unit tests, lint and type checks, and initial Playwright smoke tests. Recorded passes and skips.

### Dependencies / Blockers

- Backend integration, test accounts and a consistent environment were required for integrated CRUD and role-based testing.

---

## Week 1 - 26 October-30 October 2026

**Product target:** Definition, architecture and delivery skeleton.

### Completed

- Established the initial QA strategy for functional, API, authentication, authorisation, validation and regression testing.
- Mapped requirements to module and acceptance-criteria IDs. Defined core smoke scenarios, defect severity and reporting conventions.
- Created the initial QA documentation on the `test` branch.

### Testing and Validation

- Reviewed product requirements, architecture and planned workflows. Integrated application execution was not recorded during this week.

### Dependencies / Blockers

- Automated execution required a runnable application environment and stable API contracts.

---

## Subsequent verification of Week 1–3 deliverables

_Executed on 16 November in an isolated synthetic environment._

| Suite or check | Result |
|---|---|
| Playwright API and browser regression | 44 passed, 8 failed |
| Existing backend tests | 22 passed |
| Additional backend QA controls | 5 passed, 1 failed |
| PostgreSQL database tests | 5 passed |
| Frontend unit tests | 15 passed |
| QA configuration tests | 6 passed |
| Frontend build and TypeScript | Passed |
| Backend system and migration checks | Passed |
| Frontend clean dependency installation | Failed due to a lockfile conflict |
| Frontend lint | 36 errors and 5 warnings |

- The run identified route authentication, currency validation and API error-response defects. China-readiness automation still depended on the API and workflow decisions.
- Branch `qa/week1-3-delivery`, commit `6a0d706`. PR #65 merged on 17 November. [PR #65](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/65) · [Verification evidence](https://github.com/aryanghai12/InChi-Pilot-Gateway/blob/6a0d7067e6f1801b8ce4056325bfd9852beff626/docs/qa/delivery/verification.md)
