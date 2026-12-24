# BNCS clarifications on APR-43 — approved 25 December 2026

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Approved / recorded** | 25 December 2026 |
| **From** | Mohan Das, Venture Build Director and Chief Product Officer, approver of record (D-25) |
| **Subject** | Three clarifications of APR-43, the reach of a Reviewer-confirmed evidence failure |
| **Outcome** | **All three approved as recommended**, option (a) in each case |
| **Clarifies** | APR-43 in the [23 December record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) §3. That rule is unchanged. |
| **What this is not** | Not implementation acceptance, MVP acceptance or project closure |
| **Tracked in** | [NEW-39](../../ISSUES.md#abhishek-kumar), [REGISTERS §1.1c](REGISTERS.md#11c-approval-request-v12-items-apr) |

## 1. Request as sent

> **APR-43: three clarifications for approval**
>
> **1. Several documents of the same type, at least one with a Reviewer-confirmed failure**
>
> Recommended:
>
> - A document with a confirmed failure in scope cannot satisfy that criterion.
> - If another document satisfies the criterion, the result is PASS.
> - If none does, and at least one has no confirmed failure (for example unverified, expired or discrepant), the result is UNKNOWN (INFORMATION_REQUIRED).
> - The result is FAIL only when every document of that type has a confirmed failure in scope.
>
> Reason: APR-43 says other evidence is assessed on its own, and CFG-01 keeps unresolved evidence at Unknown. An Analyst or Administrator can verify the open document, or a Reviewer can confirm a failure on it.
>
> Options: (a) approve; (b) keep today's rule: FAIL if any document has a confirmed failure and none satisfies the criterion.
>
> **2. Meaning of "validity period"**
>
> Recommended: a confirmed failure stays with that evidence record and does not end on the expiry date, because CFG-01 allows a failure to be confirmed on expired evidence. A renewed or re-issued document is added as a new record and assessed on its own. Correcting the dates on the old record does not remove the failure. The failure always stays in the audit history.
>
> Options: (a) approve; (b) the failure ends on the document's expiry date; (c) another reading BNCS specifies.
>
> **3. "Requirements that rely on that evidence record"**
>
> Recommended: each confirmation applies to the one buyer requirement the Reviewer names. Another requirement needs its own confirmation.
>
> Options: (a) approve; (b) apply it to every requirement that relies on that record.

## 2. Reply as received

> Hi Aryan,
>
> 1. approve
> 2. approve
> 3. approve

## 3. What still has to change

Read on 25 December 2026 from `main` at `feb4c57` and open PR #182 at `fc9f132`. No tests were run for this record.

| # | Approved rule | `main` | PR #182 (open) | To do |
|---|---|---|---|---|
| 1 | FAIL only when every document of that type has a confirmed failure in scope | **Differs.** `assess_evidence()` in `backend/ai_matching/services/eligibility.py` gives FAIL when any document has a confirmed failure and none satisfies the criterion | Not changed | Alok: change the rule, with tests and a new rules version |
| 1 | A document with a confirmed failure in scope cannot satisfy the criterion | **Differs.** The same function does not exclude such a document, so it can still give PASS if its recorded condition is acceptable | Not changed | Alok: exclude it, with a test |
| 2 | The failure stays with the record. It does not end on expiry, or when the dates are corrected | Dates are not checked, so the failure stays | **Differs.** `ConfirmedEvidenceFailure.applies_to()` stops counting the failure when the issue or expiry date changes | Vishal: remove the date comparison and the `UNAPPROVED` note, and update the test and impact note. The stored dates can stay as history |
| 2 | A renewed document is a new evidence record | Not stated on the screen | Not stated | Priyanka: say so where a Reviewer confirms a failure or a user edits evidence dates |
| 3 | One confirmation applies to the one requirement the Reviewer names | **Differs.** It reaches every requirement that asks for that document type | **Matches.** `requirement_id` is required, and only that requirement is affected | Merge PR #182 with the matching screen change (Priyanka) |

The tested lot is part of APR-43 and still waits for NEW-40. Harish tests all three rules. RSK-16 stays open until they are built.
