# Feature-freeze defect baseline (Gate 3, 4 December 2026)

> **December 3 baseline.** These results describe the earlier implementation. See the [current retest](retest-2026-12-11.md) for results on merged main.

Owner: Harish Pal (QA). Prepared 3 December 2026 from execution on `main` `0432d31` (via branch `qa/week5-6-matching-regression-baseline`). Evidence: [Week 5 matching](execution-2026-12-03-week5-matching.md), [Week 6 regression](execution-2026-12-03-week6-regression.md), [defect register](defects.md#week-5-6-findings-3-december-2026).

This is QA's evidence baseline, not an acceptance decision. BNCS accepts the pilot. Aryan triages severities and prepares the Gate 3 decision pack. Severities marked "proposed" are QA proposals until triaged.

Release rule (AGENTS.md §F, build manual §9): Critical must close before acceptance. High must close or have an approved, documented workaround. Medium and Low stay visible.

## 1. Snapshot

| Measure | Result (3 Dec 2026) |
|---|---|
| Backend and Django suites (SQLite / PostgreSQL 17.12) | 434 / 18 / 22 and 436 / 18 / 20 (passed / failed / Blocked), 0 errors (final run after the second pass) |
| Matching engine suite | 148 / 0 / 2 on both |
| Frontend Vitest | 45 passed / 5 failed (W6-F01 ×4, ISSUE-043 ×1). Lint, typecheck, clean `npm ci` and build pass. |
| Browser and Playwright E2E | **52 / 52 Pass** through the Next.js proxy on a disposable PostgreSQL 17 stack |
| Open Critical | **0** (verified: none recorded in ISSUES.md or by QA) |
| Priority journey (9 steps) | Steps 1–4 and 9 pass via API. Steps 5–6 work only at service level, with the engine on test-double configuration. **Steps 7–8 are not implemented.** |

## 2. Release-blocking (Critical/High, or a gap that stops the agreed journey)

| ID | Item | Severity / priority | Owner | Verified by QA on 3 Dec? | Release impact |
|---|---|---|---|---|---|
| NEW-01 | Engine not re-based on the v2.2 rules engine. Category fit is not evaluated by default (false match), and the journey fails with AI disabled (D-21). | High / P1 | Alok (Abhishek, Vishal) | **Yes**, 2 failing cases | The D-21 matching and D-26 controlled-failure demonstration cannot be given on the approved design |
| GAP-M6/M7 | No match-run or disposition API, storage or UI. The engine is not reachable from the product. | Scope gap / P1 | Abhishek, Vishal, Alok, Priyanka | **Yes**: JSON 404 and Blocked cases | Journey steps 5–7 cannot be demonstrated end to end. M6-AC5..AC7 and M7 are untestable. |
| GAP-M8 | Opportunities module empty (no models, API or UI) | Scope gap / P1 | Abhishek, Vishal, Priyanka | **Yes**: JSON 404, placeholder page | Journey step 8 cannot be demonstrated. M8 is untestable. |
| NEW-02 | UI shows "Verified" labels and percentage scores that v2.2 forbids | High (ISSUES.md) | Priyanka | No (taken from ISSUES.md) | Must close or have an approved workaround |
| ISSUE-042 | Two divergent buyer-requirement schemas; `database/` not integrated | High (ISSUES.md) | Vishal | No (taken from ISSUES.md) | Must close or have an approved workaround |
| NEW-10 | `pytest apps` does not collect the readiness and demand `tests.py` files | High (ISSUES.md) | Abhishek (Harish, CI) | Partly: CI and the QA runner collect them explicitly (17 + 5 pass), and QA confirmed a directory argument silently drops them | Mitigated in CI; the acceptance criterion is not met |

Gaps are not defects in implemented code. They are listed here because AGENTS.md §A judges success on demonstrating the full priority journey. Whether the gaps are accepted at feature freeze, deferred, or re-planned into Week 7 is a Gate 3 decision for Aryan and BNCS, not QA.

## 3. Non-blocking (Medium/Low, stay visible)

| ID | Item | Severity / priority (proposed) | Owner | QA status 3 Dec |
|---|---|---|---|---|
| W5-02 | Django accepts a ranked candidate with a failed or Unknown mandatory rule | Medium / P2 | Alok | Open on main; fixed at open PR [#116](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/116) head |
| W5-03 | Run record trusts the response's requirement ID, version and candidates | Medium / P2 | Alok | [#119](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/119), open (also at the #116 head) |
| W5-04 | Malformed list field gives `TypeError`: no failed run or audit (D-26) | Medium / P2 | Alok | [#120](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/120), open (partly fixed at the #116 head) |
| W6-F01 | Matching, Audit and Opportunities pages show an empty state on error; Audit hides returned events | Medium / P2 | Priyanka | Open on main; fixed at open PR [#113](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/113) head |
| ISSUE-043 | List pages hide records beyond 25 (UI); API reachability passes | Medium / P2 | Priyanka / Abhishek | Reproduced (also at the #113 head) |
| ISSUE-029 | No backend `seed_demo` | Medium / P2 | Vishal | Reproduced; also blocks AC-25 and seed-volume reconciliation |
| NEW-24 | Submitted, under-review and reviewed assessments editable by PATCH | Medium / P1 | Abhishek | Reproduced, 3 cases |
| ISSUE-009 | Partial update of a priced product fails (`currency`) | Medium / P2 | Abhishek | Reproduced |
| ISSUE-011 | Authenticated CSRF failure gives `permission_denied`, not `csrf_failed` | Medium / P2 | Abhishek | Reproduced |
| NEW-26 | Decimal-string `version` gives 500 | Low / P3 | Abhishek | Reproduced |
| W6-02 | Committed OpenAPI schema built on SQLite (21 `int64` bounds); CI drift check fails on PostgreSQL | Low / P2 | Abhishek | [#122](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/122), open (CI run 47174733258) |
| ISSUE-016 | Orphan evidence accepted | Low / P3 | Abhishek | Reproduced |
| ISSUE-025 | Dashboard UI does not use the summary API; errors show 0 | Medium | Priyanka | Not re-executed (API side passes R4) |
| Other open Medium/Low items in ISSUES.md | NEW-23, NEW-25, NEW-27, ISSUE-006, ISSUE-008, ISSUE-010, ISSUE-041, ISSUE-043, ISSUE-048 and others | As recorded | Per ISSUES.md | Not re-executed in this baseline |

P1 means fix before the Week 7 UAT starts. P2 means fix during Week 7 regression. P3 means it may stay on the limitation register.

## 4. Fixed and verified since the last QA register

QA-001, QA-002, QA-003, QA-005, QA-006 (backend and proxy), W4-01, W4-02, W4-03, W4-05, W4-06, QA-B04 and QA-B05. ISSUE-007's reopen path was not reproduced. Details: [retest table](defects.md#retest-of-previously-reported-defects-3-december-2026).

## 5. Unverified observations and open questions

| Ref | Observation | Needs |
|---|---|---|
| OBS-01 | A failed run's audit event has an empty `correlation_id` when the caller passes none. The engine's ID is discarded. | Confirm what D-26's "error reference" means (Alok, Abhishek) |
| OBS-02 | `criteria_version` path traversal is refused with 500, not 4xx | Owner view (Alok) |
| OBS-03 | `rank: true` is accepted as 1; metrics are not reconciled with the lists | Owner view (Alok) |
| OBS-04 | The engine ranks archived or draft suppliers unless a status rule is supplied | Candidate-query contract (Vishal) |

## 6. Environment and tooling

- **Python:** 3.12.0 venv with the repository's pinned requirements.
- **Databases:** in-memory SQLite, and disposable `pgvector/pgvector:pg17` (PostgreSQL 17.12) on 127.0.0.1, removed after use.
- **Frontend:** Node 22.19.0. `npm ci`, lint, typecheck and `npm run build` all pass (exit 0).
- **Engine configuration:** the matching engine ran on the engine team's synthetic test configuration and keyword embedder, never on an approved or real configuration.
- **CI:** every backend check is a **blocking** step: full `pytest apps` (NEW-10 override), the engine suite, the QA cross-stack suites, `ruff check` and the OpenAPI drift check (ISSUE-045). The first GitHub Actions run (47174733258) also failed the drift check on real drift (W6-02). The frontend job runs `npm test` blocking. CI will therefore fail until the open defects close: 18 backend QA cases, 147 Ruff findings (NEW-19) and 5 Vitest cases. Nothing was made non-blocking. Details: [Week 6 report, second pass](execution-2026-12-03-week6-regression.md#second-pass-3-december-2026-root-cause-of-the-17-failures-and-blocking-ci).

## 7. QA position for Gate 3

Implemented modules M1–M5, the M9 summary API and the M10 audit API pass the regression on both databases. No Critical defect is open.

The full priority journey cannot be demonstrated: matching is not wired, and disposition and opportunities are absent. NEW-01 keeps the matching engine off the approved D-21 design.

QA therefore cannot provide evidence for full-journey acceptance. Gate 3 should record a decision on the M6–M8 gaps and on NEW-01, NEW-02 and ISSUE-042 (close, or approved workaround) before Week 7 UAT.
