# Workflow states

**Draft, 2 January 2027**, read from the code of PR #220. Roles follow the approved matrix (D-09, APR-02). Every change below writes an audit event in the same transaction.

## Supplier

| From | To | Who | Condition |
|---|---|---|---|
| — | Draft | Analyst | — |
| Draft | Complete | Analyst | Legal name, country of registration and supplier type are filled |
| Draft, Complete | Archived | Analyst | — |
| Archived | Draft | Analyst | *Restore to Draft* |

Matching reads *Complete* as *Active*. A product is *Active* or *Archived*.

## Readiness assessment

| From | To | Who | Condition |
|---|---|---|---|
| — | Draft | Analyst | Supplier and product chosen |
| Draft, Information Required | Submitted | Analyst | Required answers are given. CR-05 may be open |
| Submitted | Under Review | Reviewer | Not the person who submitted it |
| Under Review | Information Required | Reviewer | Notes say what is missing |
| Under Review | Review Complete | Reviewer | Outcome and notes |

**Outcomes:** *Ready for Matching*, *Information Required*, *Not Currently Eligible*. *Ready for Matching* also needs an answer to CR-05 and no open problem with the evidence of CR-14 (APR-47). Answers are locked after submission.

## Buyer requirement

| From | To | Who | Condition |
|---|---|---|---|
| — | Draft | Analyst | — |
| Draft | Ready for Matching | Analyst | Buyer, market, active category, product type, quantity with unit, delivery place and specifications. Currency and price basis if a price is given. Valid criteria. An accepted level for each mandatory document |
| Ready for Matching | Draft | System | Any edit except to the owner or the notes |
| Ready for Matching | Closed | Analyst | — |

A Closed requirement does not open again. Every save keeps the earlier version. The delivery place only has to be filled in: the system does not check that it is in China.

## Evidence

Evidence starts as *unreviewed*. The Analyst or Administrator records one of the nine conditions of Baseline v2.2 §7, with a reason. Only a Reviewer can confirm that a document fails. That applies to one requirement, and to one lot if a lot is given (APR-43). It cannot be undone; a corrected document is a new record. A laboratory report counts for 90 days from its test date; other evidence uses its expiry date.

## Match run and decision

| Record | States | Who |
|---|---|---|
| Match run | Completed or Failed. It never changes. A retry makes a new run | Analyst, Reviewer |
| Result | Eligible, Information Required or Not Eligible. It never changes | Rules engine |
| Decision | Accept for Follow-up, Hold for Information or Reject | Reviewer, with a reason |

Accept needs an Eligible result and a run that is still current (APR-20). An accepted match does not create an opportunity: that is Phase 2 (D-24).
