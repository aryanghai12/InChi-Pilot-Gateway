# InChi Pilot Gateway: final report (interim version)

| | |
|---|---|
| **For** | BNCS Product Authority and Programme Sponsor (to be named) |
| **Prepared by** | Aryan Ghai, Technical Project Coordinator |
| **Date** | 25 December 2026, `main` at `14980b1` |
| **State** | **Interim.** The final version follows the live demonstration, UAT and the BNCS decision. |

## Summary

The team built a working internal prototype for the journey from supplier record to human decision. The code for that journey is complete except for the parts that depend on the attribute dictionary and a few open rules. Automated tests pass.

The pilot is **not finished**. The approved programme ended on 18 December 2026. The journey has not been demonstrated live, UAT has not run, and BNCS has not accepted the MVP.

BNCS needs to decide three things first: the extension and its end date, the attribute dictionary, and the name of the Programme Sponsor.

## What works

| Area | State |
|---|---|
| Sign-in and roles | Three roles, checked on the server |
| Suppliers, products and evidence | Create, edit and search, with approved codes and evidence conditions |
| China readiness | 18 questions from Baseline v2.2, a submission check and a Reviewer outcome |
| Buyer requirements | Mandatory criteria separate from preferences, a readiness check and version history |
| Matching | Fixed rules without AI, scores or weights. Each finding has a reason. A failed run gives no results and can be retried |
| Decision | Only a Reviewer decides, with a reason |
| Dashboard and audit | Counts from stored records. Audit events cannot be changed or deleted through the application |

## What is missing

- **Live Eligible results.** They need the approved dictionary (APR-14).
- **Rules still to settle:** checks before Ready for Matching (NEW-44, NEW-45), and how earlier readiness outcomes are counted (NEW-35).
- **Evidence:** live demonstration by hand, UAT, the final regression and the final security scans.
- **Documents:** the Product and UX pack with the user guide, the final evaluation pack, the final security and QA reports.

The full lists are in the [known limitations](known-limitations.md), [ISSUES.md](../../ISSUES.md) and the [handover index](handover-index.md).

## Test results, 25 December 2026

| Check | Result |
|---|---|
| Backend | 518 passed, 14 skipped |
| Matching engine | 204 passed |
| QA suites across components | 306 passed, 7 skipped |
| Frontend | 108 passed; type check and lint clean |
| CI and Security CI on `main` | Passed |

The first four were run on Windows with SQLite; CI uses PostgreSQL. Harish also ran the stack with Docker Compose on `da3e179`: PostgreSQL QA tests, browser tests and an automated rehearsal of the journey passed ([QA record](../qa/closure-2026-12-25.md)). Nobody has yet done the full journey by hand on the screens.

## Gates

| Gate | BNCS outcome, 23 December 2026 |
|---|---|
| 1. Access and records | Passed |
| 2. Rules approved before integration | Not Passed |
| 3. Journey and feature freeze | Not Declared |
| 4. UAT and critical issues | Not Passed |
| 5. Demonstration and handover | Not accepted as a completed MVP |

## What we learned

- **Rules came late.** Most matching rules were approved after Gate 2, so finished work had to be changed. Next time, agree rules and attributes before integration starts.
- **Changes that pass alone can fail together.** This broke `main` on 22 December. The merge rule now asks for tests on the combined code. GitHub enforces it since 26 December.
- **Stored examples can look like live results.** The interface labels them, and live evidence is recorded separately.
- **Documents went out of date quickly.** Statuses now sit mainly in one place, `ISSUES.md`, and are checked against the code.

## Recommendation

Approve an extension with an end date, and decide on the dictionary. Then build the attributes, fix one final commit, run the full regression and UAT, and repeat the Gate 5 review. Until then, use the system only as a supervised pilot with synthetic data.

Later work is in the [Phase 2 backlog](phase-2-backlog.md).
