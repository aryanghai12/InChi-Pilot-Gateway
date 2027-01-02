# InChi Pilot Gateway: final report (interim version)

| | |
|---|---|
| **For** | Mohan Das, BNCS Product Authority and Programme Sponsor |
| **Prepared by** | Aryan Ghai, Technical Project Coordinator |
| **Date** | 2 January 2027, code of PR #220 |
| **State** | **Interim.** The final version goes into the handover by 3 January 2027. |

## Summary

The team built a working internal prototype for the journey from supplier record to human decision. The code for that journey is complete, including the changes BNCS approved on 30 and 31 December. The product attributes are built, but switched off until BNCS activates them. Automated tests pass, also on the full Docker Compose stack.

The pilot is **not finished**. The approved programme ended on 18 December 2026. No person has demonstrated the journey yet, UAT has not run, and BNCS has not accepted the MVP.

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

- **Live Eligible results.** They need the product attributes of the dictionary. These are built, but switched off until BNCS activates them (APR-14, NEW-54).
- **A list of mandatory documents per product.** BNCS has to confirm it (NEW-49).
- **Evidence:** the demonstration by a person, UAT, the regression on the final commit and the final security scans.
- **Documents:** Adrika's confirmation of the [product pack](../product/README.md), the evaluation pack on the final commit, and the signed security and QA statements.

Everything that BNCS decided on 30 and 31 December is built: the checks before Ready for Matching, version history, the laboratory report rule, reason codes, the check before Accept, and the corrected dashboard counts. Harish verified these parts on 1 January ([QA record](../qa/closure-2027-01-01.md)). The attribute forms and storage came after that and still need a check.

The full lists are in the [known limitations](known-limitations.md), [ISSUES.md](../../ISSUES.md) and the [handover index](handover-index.md).

## Test results, 2 January 2027

| Check | Result |
|---|---|
| Backend | 627 passed; 2 more pass only with the project settings, not in the fast run |
| Matching engine | 221 passed |
| QA suites across components | 308 passed, 5 skipped |
| Frontend | 123 passed; type check and lint clean |
| Browser tests | 53 regular and 6 seeded passed |
| Docker Compose, all four services | Started healthy; the full journey passed |

These results are for the code of PR #220, with PostgreSQL 17. Details are in the [audit](AUDIT_2027-01-02.md). They have to be repeated on the final commit. BNCS does not accept automated results as acceptance evidence by themselves.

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
- **Screens need tests against the real API.** Several buttons never appeared, because the screens and the API wrote a status differently. Tests with invented data did not show it. A browser test of the whole journey now does.
- **Documents went out of date quickly.** Statuses now sit mainly in one place, `ISSUES.md`, and are checked against the code.

## Recommendation

Activate the dictionary first: without it, no live *Eligible* result is possible. Then finish the outstanding items in the [final status list](handover-index.md#final-status-list), run the full regression and UAT on one commit, and hold the Gate 5 review. Until then, use the system only as a supervised pilot with synthetic data.

Later work is in the [Phase 2 backlog](phase-2-backlog.md).
