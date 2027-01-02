# InChi Pilot Gateway: final report (interim version)

| | |
|---|---|
| **For** | Mohan Das, BNCS Product Authority and Programme Sponsor |
| **Prepared by** | Aryan Ghai, Technical Project Coordinator |
| **Date** | 30 December 2026, `main` at `296d2a2` |
| **State** | **Interim.** The final version goes into the handover by 3 January 2027. |

## Summary

The team built a working internal prototype for the journey from supplier record to human decision. The code for that journey is complete except for the parts that depend on the attribute dictionary and the changes BNCS approved on 30 December. Automated tests pass.

The pilot is **not finished**. The approved programme ended on 18 December 2026. The journey has not been demonstrated live, UAT has not run, and BNCS has not accepted the MVP.

On 30 December BNCS answered the last decision request. Completion and handover are allowed until **3 January 2027**; a longer extension is not approved. On 31 December it approved the attribute dictionary with conditions and answered the last policy points ([record](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md)). Unfinished work passes to BNCS with its limits recorded.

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

- **Live Eligible results.** They need active dictionary attributes. BNCS approved the dictionary with conditions on 31 December (APR-14); the attributes are not built (NEW-54).
- **Changes approved on 30 December, partly built:** version history of suppliers and products (NEW-50) and laboratory report age and lot (NEW-40). The database can store them (PR #204), but the application does not use them yet.
- **Changes approved on 30 December, not built yet:** checks before Ready for Matching (NEW-44, NEW-49), product-type codes (NEW-51), and a current evaluation before Accept (NEW-52).
- **Decided on 31 December ([record](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md)):** readiness counts leave out archived products (NEW-35, not built), and the synthetic data needs a written description, not more records (DS-32).
- **Evidence:** live demonstration by hand, UAT, the final regression and the final security scans.
- **Documents:** the Product and UX pack with the user guide, the final evaluation pack, the final security and QA reports.

The full lists are in the [known limitations](known-limitations.md), [ISSUES.md](../../ISSUES.md) and the [handover index](handover-index.md).

## Test results, 30 December 2026

| Check | Result |
|---|---|
| Backend | 535 passed |
| Matching engine | 206 passed |
| QA suites across components | 308 passed, 5 skipped |
| Frontend | 108 passed; type check and lint clean |
| CI and Security CI on `main` | Passed |

These are the results of the scheduled CI run on `main` at `296d2a2`, with PostgreSQL. BNCS does not treat CI results as acceptance evidence by themselves. Harish also ran the stack with Docker Compose on `da3e179`: PostgreSQL QA tests, browser tests and an automated rehearsal of the journey passed ([QA record](../qa/closure-2026-12-25.md)). Nobody has yet done the full journey by hand on the screens.

## Gates

| Gate | BNCS outcome, 23 December 2026, unchanged on 30 December |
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

Decide on the dictionary first: without it, no live *Eligible* result is possible. Then finish the outstanding items in the [final status list](handover-index.md#final-status-list), run the full regression and UAT on one commit, and hold the Gate 5 review. Until then, use the system only as a supervised pilot with synthetic data.

Later work is in the [Phase 2 backlog](phase-2-backlog.md).
