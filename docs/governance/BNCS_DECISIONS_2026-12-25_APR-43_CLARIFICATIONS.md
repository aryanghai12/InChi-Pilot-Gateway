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
| **Later decision** | 30 December 2026: BNCS confirmed the rule in M6-AC1 and added the named criterion and the applicable evidence set ([record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §6, §12) |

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

## 3. Build status

Checked on 25 December 2026 on `main` at `da3e179`, and again at `14980b1`.

| # | Approved rule | Built in | Evidence (run 25 Dec, SQLite) |
|---|---|---|---|
| 1 | A document with a confirmed failure cannot satisfy the criterion. FAIL only when every document of that type has one | PR #185, rules `v2.2-rules-r4` (now r5) | Engine suite: 204 passed |
| 2 | The failure stays with the record. It does not end on expiry, or when the dates are corrected | PR #182 | `test_correcting_the_dates_does_not_remove_the_failure` passed |
| 2 | A renewed document is a new evidence record | PR #182; the screen says so (PR #178) | `test_a_renewed_document_is_a_new_record_judged_on_its_own` passed |
| 3 | One confirmation applies to the one requirement the Reviewer names | PR #182; the screen sends the requirement (PR #178) | `test_another_requirement_for_the_same_evidence_type_is_not_affected` passed |

**Remaining:** the tested lot, which waits for NEW-40 and the dictionary (APR-14). Harish's independent tests passed (PR #190), and Ajendra's retest passed on 25 December.

When this record was first written, on 25 December from `main` at `feb4c57`, the engine rule and the scope were not on `main`. The Git history has that version.
