# BNCS response to approval request v1.2 — received 23 December 2026

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Received / recorded** | 23 December 2026 |
| **From** | Mohan Das, Venture Build Director and Chief Product Officer, approver of record (D-25) |
| **Document reviewed** | [*BNCS Decision, Gate and Approval Request*, version 1.2, 23 December 2026](../source-documents/InChi_BNCS_Decision_and_Approval_Request_v1.2_2026-12-23.pdf), prepared by Aryan Ghai. It replaces version 1.1 (18 December). |
| **Outcome** | **Approved with targeted mandatory corrections.** The corrected copy becomes the controlled BNCS decision instrument. |
| **What this is not** | **Not final MVP acceptance and not project closure** (stated in the message). |
| **Final record** | [Version 1.2 (final), 23 December 2026](../source-documents/InChi_BNCS_Decision_and_Approval_Record_v1.2_FINAL_2026-12-23.pdf). It contains the six corrections (§2) and the outcome of every item. The [corrected working copy](../source-documents/InChi_BNCS_Decision_and_Approval_Request_v1.2_CORRECTED_2026-12-23.pdf) and the reviewed copy stay on file as history. |
| **Signature** | None is required, as reported by the coordinator on 23 December 2026: Mohan Das asked for the document to be corrected and finalised, with no further signature or approval. The written basis on file is the message in §1; this last point is not itself in writing. |
| **Still to come** | At the time: APR-14, APR-44 and the Programme Sponsor. **Answered on 30 December 2026** ([record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)), except APR-14, which is still not approved. |
| **Amends** | The [17 December record](BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md): see §4 |
| **Registered in** | [REGISTERS §1.1, §1.1c, §6, §7](REGISTERS.md#11c-approval-request-v12-items-apr), [ISSUES.md](../../ISSUES.md) (NEW-34 to NEW-43) |

## 1. Message as received

> Approved with targeted mandatory corrections. Please make the following final corrections:
>
> - APR-07 must reproduce or clearly describe CR-05 and explain why a requirement labelled “Required” does not block submission.
>
> - APR-43 must include a safer amended rule. A confirmed failure should apply to the specific evidence record, relevant supplier/product, tested lot where applicable, validity period and requirements relying on that evidence. It must not automatically affect every requirement merely because it uses the same general evidence type.
>
> - APR-44 must not state that Mohan Das has confirmed the extension unless a dated written record is cited. Otherwise, rewrite it as a request for BNCS approval to extend the programme beyond 18 December 2026.
>
> - APR-40 must require the pull request to be updated against current main, CI to run successfully against the proposed merge result, and approval by someone other than the author. This is necessary because separately passing pull requests previously broke main when combined.
>
> - On the cover, change “technical sign-off by Alok Tiwari” to “Attribute Dictionary technical compatibility sign-off by Alok Tiwari.” This must not be confused with the final-build technical attestation in Annex B.
>
> - Retain the requirement for BNCS to name the Programme Sponsor and provide the revised programme end date.
>
> BNCS’s intended direction is:
>
> - APR-15: Confirm wording
>
> - APR-17: Confirm per product
>
> - APR-18: Confirm wording
>
> - APR-19: Confirm wording
>
> - APR-42: Confirm wording
>
> - APR-43: Amend
>
> - APR-45: Use the matching evaluation date
>
> - Gate 2: Not Passed
>
> - Gates 3, 4 and 5: Confirm the recorded outcomes
>
> - APR-40: Approve with amendment
>
> - APR-41: Approve sequence only
>
> - APR-14 remains subject to BNCS’s separate review of Attribute Dictionary v0.9 and its approval sheet.
>
> Once these corrections are made, Version 1.2 will be suitable as the controlled BNCS decision instrument. It must still not be treated as final MVP acceptance or project closure.

## 2. Corrections made to the request

Owner: Aryan. All six are in the [corrected copy](../source-documents/InChi_BNCS_Decision_and_Approval_Request_v1.2_CORRECTED_2026-12-23.pdf); its Annex A lists where each one is answered, as does Annex A of the final record.

| # | Item | Correction |
|---|---|---|
| 1 | APR-07 | Reproduce or describe CR-05, and explain why a question marked "Required" does not block submission |
| 2 | APR-43 | Replace the proposal with the safer rule in §3 |
| 3 | APR-44 | Remove the statement that Mohan Das has confirmed the extension, unless a dated written record is cited. Otherwise ask BNCS to approve an extension beyond 18 December 2026 |
| 4 | APR-40 | Add the three merge conditions in §3 |
| 5 | Cover | "Attribute Dictionary technical compatibility sign-off by Alok Tiwari" |
| 6 | Cover, APR-33, APR-44 | Keep the requests to name the Programme Sponsor and to give the revised end date |

**Found while correcting APR-07.** v2.2 §6 says "Required means required before submission", while the §6.1 list leaves CR-05 out. The two sections conflict. The reviewed copy said the build follows §6.1; that is true of the backend only. The readiness screen still blocks Submit while CR-05 is blank, and nothing stops a Reviewer from recording Ready for Matching without the answer. The corrected APR-07 states both. Submission is tracked in NEW-43 and the review stage in NEW-44.

**No dated written record of an extension is on file**, so the extension is recorded as **requested, not confirmed** (D-30).

## 3. Items BNCS gave a direction on

BNCS answered these items one by one. With the corrections made, they are **decided** (§4), except APR-14. "Built?" is `main` at `d3f38d5` (23 December, after PRs #155 and #164).

| Item | Direction | Rule | Built? | Tracked in |
|---|---|---|---|---|
| APR-15 | Confirm wording | `assurance_level` (`presence` or `source_check`) is required on every mandatory evidence criterion, with no default. `declaration_permitted` is a separate explicit Yes or No and never replaces the level. `source_check` with Yes is rejected. | **Partly.** The form offers `declaration_permitted` as a third level, and the Ready gate accepts it alone | NEW-34 |
| APR-17 | Confirm **per product** | Current status counts only the latest Review Complete assessment, once per product. History is separate and labelled. Archived suppliers are excluded. Work queue: 20 rows, newest first. | **Partly.** Archived suppliers and the queue are as directed. Outcomes still count every reviewed assessment | NEW-35 |
| APR-18 | Confirm wording | A reference is valid only when `evidence_id`, `criterion_id`, `subject_type` and `subject_id` all match. The document name is a label only. | **Partly.** Registry evidence has the subject fields. The readiness gate still matches on criterion and document name | NEW-36 |
| APR-19 | Confirm wording | The evidence condition must be stated. No default. | **No.** The verify API still falls back to Official Source Checked. Open PR #165 removes the default on the matching side only | NEW-37 |
| APR-42 | Confirm wording | `product_type_code` is always Mandatory and matched exactly. A different, invalid or missing product code gives Fail and `NOT_ELIGIBLE`. A requirement without a code cannot become Ready. | **Partly.** Fields, API, Ready gate and forms are on `main`. The matching rule is only in open PR #165 | NEW-38, CRQ-004 |
| APR-43 | **Amend** | A confirmed failure applies to the specific evidence record, the relevant supplier or product, the tested lot where applicable, the validity period and the requirements that rely on that evidence. It must not reach every requirement that uses the same evidence type. | **No.** `main` applies the latest failure of an evidence item to every requirement that asks for that type | NEW-39 |
| APR-45 | Use the **matching evaluation date** | A laboratory report counts for 90 calendar days from its test date, for the tested lot only, measured to the matching evaluation date. After that: Unknown, `MISSING_EVIDENCE`. | **No.** Evidence has no test date or lot number. It belongs to the dictionary, so it also waits for APR-14 | NEW-40 |
| APR-14 | **Separate review** | Attribute Dictionary v0.9 and its approval sheet | **Not approved.** Nothing is built, and nothing may be | NEW-32, D-29 |
| APR-30 | Gate 2: **Not Passed** | Replaces the proposal "Passed with conditions" | — | REGISTERS §7 |
| APR-31 | Gate 3: confirm the record | **Not Declared** | — | REGISTERS §7 |
| APR-32 | Gate 4: confirm the record | **Not Passed** | — | REGISTERS §7 |
| APR-33 | Gate 5: confirm the record | **Not accepted as a completed MVP.** Classified as a partial, supervised, non-production technical prototype. The Programme Sponsor confirms this record. | — | REGISTERS §7 |
| APR-40 | Approve **with amendment** | Before merging: the PR is updated against current `main`; CI passes on the proposed merge result; someone other than the author approves. | **No.** `main` requires a pull request only | NEW-41 |
| APR-41 | Approve **sequence only** | The order of work in §5. It does not close the project. | 15 conditions, none signed off | §5 |

**Update, 24 December (`main` at `c54f264`).** PRs #165 and #166 merged on 23 December after this check. **APR-42 is built** (contract `0.5.0`, rules `v2.2-rules-r3`; NEW-38 closed). **APR-19 is partly built:** matching has no default condition and the Record Condition screen always sends one; the verify API still falls back to a default (NEW-37). The table above keeps the position of 23 December.

**Update, 25 December.** Mohan Das approved three clarifications of APR-43: see the [25 December record](BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md).

## 4. Approval status of every item

BNCS answered "Approved with targeted mandatory corrections", and the corrections are made. The coordinator reports that no further signature or approval is needed. The items are therefore recorded as follows:

| Outcome | Items | Basis |
|---|---|---|
| **Decided** (Mohan Das, 23 Dec 2026) | APR-15, 17, 18, 19, 30 to 33, 40 to 43, 45 | Answered one by one in the message (§3) |
| **Decided** (Mohan Das, 23 Dec 2026) | APR-01 to 13, 16, 22 to 26, 28, 29, 34; risks R1, R2, R3, R4, R6, R11 accepted for the supervised pilot | The overall approval of the request, as proposed in it. The message does not name these items |
| **Open** | APR-14 (dictionary), APR-44 (extension and end date), APR-21 (information BNCS is asked to supply), the Programme Sponsor and the Sponsor's confirmation of Gate 5 | BNCS kept APR-14 separate and asked for APR-44 to be written as a request |
| **Not ready, not approved** | APR-20, APR-27, APR-35 to APR-39, risks R7, R8 and R10 | No approval was asked |

R9 closes with APR-01, APR-02 and APR-12. This approval is **not** final MVP acceptance or project closure (§1).

**Effect on the 17 December record.** The decisions it closed on a reported meeting or call now have a dated approval:

| Decision | Item | Decision | Item |
|---|---|---|---|
| D-22 roles | APR-01 | D-16 staging | APR-08 |
| D-09 permission matrix | APR-02 | D-20 no LLM | APR-09 |
| D-06 Reviewer-only disposition | APR-03 | D-24 M8 to Phase 2 | APR-10 |
| D-23 supplier types, buyer organisation | APR-04 | D-07 opportunity stages | APR-11 |
| D-27 dictionaries as built | APR-05 | CRQ-002 | APR-12 |
| D-14 Mandarin fields | APR-06 | CRQ-003 | APR-13 |
| D-03 CR-05 gate | APR-07 | | |

The code already behaves this way. Abhishek can now remove the `UNAPPROVED` marker (NEW-05). Decisions with an earlier dated record (16 and 19 November; 30 November; 8, 11 and 14 December) are unchanged.

## 5. Closure sequence (APR-41, sequence only)

State on 23 December, `main` at `d3f38d5`. A condition is complete only when its verifier confirms it; none has been confirmed.

| No. | Condition | Owner → verifier | State |
|---|---|---|---|
| 1 | v1.2 decisions recorded; PR #143 merged | Aryan → Adrika | Recorded in PR #143; Adrika to verify |
| 2 | `main` enforces passing CI and an independent approval | Aryan → Ajendra | Not started (NEW-41) |
| 3 | Dictionary approved (APR-14, APR-45); APR-20 wording submitted and approved | Adrika, Alok → BNCS | Dictionary with BNCS; APR-45 decided; APR-20 wording not written |
| 4 | Product-type gate (APR-42) and approved attributes (APR-14, APR-45) built | Vishal, Abhishek, Alok, Priyanka → Harish | Gate rule in open PR #165; attributes wait for approval |
| 5 | APR-07, 15, 17, 18, 19 and 43 built | Abhishek, Vishal, Alok, Priyanka → Harish | Not complete (NEW-34 to NEW-37, NEW-39, NEW-43) |
| 6 | PR #155 merged with passing CI; disposition works live | Priyanka → Harish | Merged 23 December; live check outstanding |
| 7 | Remaining unused embedding settings removed (R7) | Abhishek → Ajendra | Merged in PR #164 on 23 December; Ajendra to verify |
| 8 | Frontend package vulnerabilities fixed or reassessed (R8) | Priyanka → Ajendra | PR #155 ran `npm audit fix`; 4 development-only findings remain (2 high, 2 moderate); reassessment outstanding |
| 9 | PostgreSQL concurrency, restore and post-restore audit tests (R10) | Vishal → Harish, Ajendra | Outstanding |
| 10 | Final commit fixed; all suites rerun; skipped tests explained | Harish → Aryan | Outstanding |
| 11 | Live demonstration and UAT | Harish, Adrika → BNCS | Outstanding |
| 12 | Six handover packs delivered and verified | Pack owners → Aryan, BNCS | Outstanding |
| 13 | Technical, QA and security attestations signed | Named signatories → Harish | Outstanding |
| 14 | Build tagged `v0.1-pilot`; handover index published | Aryan → BNCS | Outstanding |
| 15 | Final Closure Confirmation signed | BNCS | Outstanding |

**Update, 24 December.** The states above are those of 23 December. Since then:

- **Condition 2:** Ajendra checked the ruleset; the conditions are not enforced yet (NEW-41).
- **Condition 4:** the product-type gate is on `main` (PR #165). The approved attributes still wait for APR-14.
- **Condition 5:** also needs the review-stage rule for complete answers (APR-07, NEW-44).
- **Condition 7:** verified by Ajendra on `main` at `c54f264` ([PR #143 review](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/143)). The register entry is in open PR #170.
- **Condition 8:** reassessed by Ajendra in the same review: no production findings, and 4 development-only findings rated Low. The register entry is in open PR #170.

**Update, 25 December** (`main` at `14980b1`; Aryan's reading, not a verification by the named verifiers):

- **Condition 1:** PR #143 merged on 24 December. Adrika still has to verify the record.
- **Condition 2:** not enforced. The settings are in [INTEGRATION_PLAN §10](INTEGRATION_PLAN.md#10-main-branch-settings-new-41).
- **Condition 3:** the APR-20 wording is drafted, not approved. The dictionary is not approved.
- **Condition 5:** APR-15, 18, 19 and 43 are built (PRs #178, #179, #182, #183, #185, #186), and APR-07 for submission (PR #167). APR-17 is built (PRs #182, #189, #193), but BNCS still has to confirm how history is counted (NEW-35). Still missing: the review-stage rule (NEW-44) and the tested lot (NEW-40).
- **Conditions 7 and 8:** the register entries are on `main` (PR #170). R8 still needs a BNCS answer.
- **Condition 9:** Vishal recorded a passed restore and concurrency test on 24 December (PR #176). Harish verified it on PostgreSQL on 25 December (PR #190). Ajendra still has to verify it.
- **Condition 12:** drafts of the governance pack are filed ([handover index](handover-index.md)).

**Update, 26 December** (`main` at `1311507`):

- **Condition 2:** set. GitHub now requires one approval, nine passing checks and an up-to-date branch. Ajendra still has to verify it.
- **Condition 9:** Ajendra reviewed the evidence on 25 December and confirmed the restore and the triggers after restore ([PR #184](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/184), register entry in PR #195). Ajendra named one gap, a rollback test not run on PostgreSQL. CI does run it on PostgreSQL 17, so the register text needs a correction. BNCS decides whether R10 closes.

**Update later on 26 December** (`main` at `6a9f4a4`):

- **Condition 2:** Ajendra retested the ruleset: enforced (NEW-41 closed).
- **Condition 3:** Adrika confirmed the APR-20 wording. BNCS has not approved it yet.
- **Condition 9:** Ajendra corrected the register text in PR #195, which is still open.

**Update, 30 December** (`main` at `296d2a2`): conditions 2, 7 and 8 are recorded by Ajendra (PR #195). APR-20 is approved (condition 3); the dictionary is not. BNCS set new conditions for the build and wants one handover by 3 January 2027. The current position is in the [final status list](handover-index.md#final-status-list).

What each member does next is in [INTEGRATION_PLAN §9](INTEGRATION_PLAN.md#9-what-each-member-does-next).

## 6. Verification for this record

Run by Aryan on 23 December 2026 on PR #143 merged with `main` at `d3f38d5` (the PR changes documents only). Windows, SQLite, Python 3.14, `REQUIRE_ENGINE_TESTS=1`.

| Check | Actual result |
|---|---|
| `pytest --ds=config.settings` over every backend app (run in three parts) | **416 passed** (170 matching, 104 registry and demand, 142 the rest) |
| `pytest` in `backend/ai_matching` | **171 passed** |
| `manage.py check` · `makemigrations --check --dry-run` | No issues · No changes detected |
| `ruff check .` · `ruff format --check .` in `backend/` | **67 errors** · **24 files** to reformat |
| QA cross-stack suite (`e2e/backend`, the four CI files), run on `main` | **268 passed, 20 skipped, 1 failed**: the unreachable-engine case gets a timeout on Windows. CI on the same commit: 271 passed, 18 skipped |
| `npm audit` · `npm audit --omit=dev` on `main` | **4 findings** (2 high, 2 moderate) · **0** |

**Not run:** PostgreSQL-only behaviour, the Docker Compose stack, Playwright, and a live demonstration. Frontend checks were last run on the PR #155 head before its merge: 98 Vitest tests passed, type-check and lint clean.
