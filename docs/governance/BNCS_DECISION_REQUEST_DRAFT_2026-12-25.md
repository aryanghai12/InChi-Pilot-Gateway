# BNCS decision request — 25 December 2026, updated 26 December 2026

| | |
|---|---|
| **To** | Mohan Das, Venture Build Director and Chief Product Officer, approver of record (D-25) |
| **From** | Aryan Ghai, Technical Project Coordinator |
| **Status** | **History. Closed on 30 December 2026.** BNCS received the [PDF version](../source-documents/InChi_BNCS_Consolidated_Decision_Request_REVISED_2026-12-25.pdf) (8 items) and answered it ([record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)). This draft differs from it: **item 9 (APR-49) and the seed-size line in Annex A were never sent**, so they are not answered (DS-33). The approved acceptance wording is in [MVP_FEATURES](../MVP_FEATURES.md#m6--explainable-matching), not in Annex A below. |
| **Follows** | [Decision record v1.2 (final)](../source-documents/InChi_BNCS_Decision_and_Approval_Record_v1.2_FINAL_2026-12-23.pdf) of 23 December and the [APR-43 clarifications](BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md) of 25 December 2026. Earlier decisions stay as they are, except the reason codes in item 5. |
| **Code** | `main` at `6a9f4a4`, 26 December 2026 |
| **Sent separately** | Attribute dictionary v0.9.2 and its approval sheet (APR-14) |

**Product review:** on 26 December Adrika confirmed the wording of Annex A and gave the proposed wording for item 4. This covers the wording only, not acceptance of the build or UAT.

## 1. What we need

| # | Request | Type |
|---|---|---|
| 1 | Extend the programme beyond 18 December 2026 and set a new end date (APR-44, D-30) | Decision |
| 2 | Name the Programme Sponsor and the people for the demonstration and handover | Names |
| 3 | Confirm how match runs are stored (APR-46, proposed) | Decision |
| 4 | Decide what blocks Ready for Matching (APR-47, proposed) | Decision |
| 5 | Approve two reason codes for laboratory reports (APR-48, proposed) | Decision |
| 6 | Approve the revised acceptance wording in Annex A (APR-20) | Decision |
| 7 | Accept four findings in development tools (R8) | Decision |
| 8 | Supply three missing records (APR-21 and v1.2) | Records |
| 9 | Confirm how earlier readiness outcomes are counted (APR-49, proposed) | Decision |

This request does not ask for acceptance of the product, UAT approval or project closure.

## 2. Decisions

### Item 1. Programme extension (APR-44, D-30)

- **Decision:** approve an extension beyond 18 December 2026 and give the new end date.
- **Why:** the approved timeline has ended, and no written extension is on file.
- **Recommendation:** allow time to build the approved dictionary, repeat all tests, run UAT and hold a new Gate 5 review.
- **Effect:** no new date is used until BNCS gives one. The gate outcomes stay as recorded.

New end date: ____________________ [ ] Approve [ ] Approve with changes [ ] Reject

Comments: ____________________

### Item 2. Names

| Needed | Name and title |
|---|---|
| Programme Sponsor, who confirms the Gate 5 record and signs the Final Closure Confirmation | |
| If no separate Sponsor is named: may Mohan Das sign as Sponsor? | [ ] Yes [ ] No |
| BNCS participants for the demonstration and UAT | |
| Person who receives the handover | |
| Senior Technical Mentor | |

### Item 3. How match runs are stored (APR-46, proposed)

- **Direction of 21 December:** one immutable run represents one buyer-requirement version against one supplier-product snapshot. A batch may start several runs.
- **In the system:** `MatchRun` is the batch. Each `MatchResult` is the individual run for one supplier and product, with its own versions, findings, explanation and decision history.
- **Snapshot:** the requirement text is stored in full for each version, and every new run links to its version. Supplier, product and assessment versions are stored as references, not as full copies.
- **Decision:** confirm that this meets the direction.
- **Effect:** if not, the database, API and screens change, and that is extra scope.

[ ] Confirm [ ] Require full supplier and product copies [ ] Require one stored run per candidate [ ] Other: __________

Comments: ____________________

### Item 4. What blocks Ready for Matching (APR-47, proposed)

- **Today:** a Reviewer can record Ready for Matching while CR-05 (export countries in the last three years) is blank, or while linked evidence is expired or disputed. A test on 25 December confirmed all three.
- **Baseline v2.2:** §6.2 expects complete answers. AC-07 says an expired mandatory document blocks Ready for Matching. AC-08 says a discrepancy appears in the outcome or is resolved with a reason.
- **Status of this item:** a proposal. None of it is an approved implementation requirement, and nothing is built before BNCS answers.
- **Option A, recommended:** the system refuses Ready for Matching while
  1. CR-05 is blank ("None" is a valid answer);
  2. evidence that is mandatory for that assessment is expired; or
  3. evidence that is mandatory for that assessment has a discrepancy without a recorded resolution.

  The Reviewer can still choose Information Required.
- **Option B:** no system check for CR-05. The user guide tells the Reviewer to check it. This choice covers CR-05 only. Points 2 and 3 come from AC-07 and AC-08 and are decided separately below.
- **Unchanged:** an assessment can still be submitted with CR-05 blank (APR-07).
- **Baseline conditions:** not every criterion needs a document. Baseline v2.2 §6 sets the condition for each one. For example, CR-02 depends on the supplier status, CR-03 on whether a GSTIN is legally required, and CR-04 needs an IEC when export is proposed. CR-05 accepts a self-declaration.
- **List per criterion:** Adrika's [list](EVIDENCE_REQUIREMENTS_NEW-45_2026-12-26.md) of 26 December covers CR-01 to CR-18. It is a completed clarification of v2.2 and needs no approval. It does not decide what blocks.
- **Decision for points 2 and 3:** v2.2 does not say when a document counts as mandatory. Please confirm this wording, proposed by Adrika on 26 December:

> Only documents explicitly required for the particular assessment under the applicable Baseline v2.2 criterion or an approved buyer requirement should block Ready for Matching when expired or when an unresolved discrepancy exists.
>
> Optional documents, acceptable self-declarations and documents marked NOT_APPLICABLE must not block readiness solely because they are absent, expired or disputed.
>
> The mandatory status should be traceable to the applicable criterion or approved requirement, rather than being assigned arbitrarily by a Reviewer. If the system cannot determine this from the existing requirement configuration, the case should be referred for review rather than applying a blanket blocking rule.
>
> This preserves the existing baseline conditions without making every linked EvidenceItem mandatory.

- **Effect if confirmed:** the conditions in v2.2 stay as they are, and a linked document is not mandatory just because it is linked. Today the system does not store which documents an assessment requires. The build would then add that link to the criterion or requirement.

CR-05: [ ] Option A [ ] Option B

Expired or disputed documents: [ ] Confirm the proposed wording [ ] Every linked document blocks, including optional ones [ ] Other: __________

Comments: ____________________

### Item 5. Reason codes for laboratory reports (APR-48, proposed; changes APR-45)

- **Decision:** use `EVIDENCE_EXPIRED` for a report older than 90 calendar days, and `EVIDENCE_SCOPE_MISMATCH` for a report on a different lot.
- **Why:** APR-45 uses `MISSING_EVIDENCE` for both, so a user cannot see the difference. Dictionary v0.9.2 uses the two new codes.
- **Unchanged:** the 90 days, the count from test date to matching evaluation date, the tested lot and the result Unknown. Building follows APR-14.

[ ] Approve [ ] Approve with changes [ ] Reject

Comments: ____________________

### Item 6. Matching acceptance wording (APR-20)

- **Decision:** approve the wording in Annex A.
- **Why:** the present text still mentions ranking, weights, semantic scores, a fallback engine and the opportunity step. BNCS has withdrawn all of them.
- **Effect:** QA and UAT test against the approved wording. Acceptance of the build is a separate decision (APR-27) and is not part of this item.

[ ] Approve [ ] Approve with changes [ ] Reject

Comments: ____________________

### Item 7. Findings in development tools (R8)

| Package | Severity | Advisory | Correction |
|---|---|---|---|
| `parse5`, `jsdom` | High | GHSA-wp8c-jm64-5g84 | `jsdom` 29 |
| `vitest`, `@vitest/mocker` | Moderate | GHSA-82fw-gwwq-j7x9, GHSA-qxg6-89mg-rqv8 | `vitest` 5 |

- **Position:** these tools are used for testing only and are not in the running application. `npm audit` found 0 findings in production packages on 25 December. Security rated the four Low on 24 December ([remediation register](../security/REMEDIATION_REGISTER.md) §6).
- **Decision:** accept them for the supervised pilot. The upgrades are then item P2-19 in the [Phase 2 backlog](phase-2-backlog.md).

[ ] Accept [ ] Do not accept: upgrade before closure

Comments: ____________________

### Item 8. Records

Please send:

1. the original message of 19 November 2026 that approves the product shortlist (D-02, CRQ-001);
2. the approval dates of the three field dictionaries (APR-21);
3. one line confirming that decision record v1.2 needs no further signature.

These do not stop the build. The closure package needs them.

### Item 9. Counting earlier readiness outcomes (APR-49, proposed; completes APR-17)

- **Decided in APR-17:** the current status counts each product once, by its latest completed review. History is shown separately and is never added to it.
- **Not defined:** how to count the history.
- **In the system:** each earlier completed review counts once for every product it covers. A product's latest review is left out. Archived suppliers are left out.
- **Example:** two earlier reviews of one product count as 2. One earlier review that covers two products also counts as 2.
- **Decision:** confirm this rule. The screen calls the total "earlier product outcomes".

[ ] Confirm [ ] Count each review once [ ] Other: __________

Comments: ____________________

## 3. Approval

This approval covers items 1 to 9 only. It does not cover the attribute dictionary (APR-14), implementation acceptance (APR-27), UAT, Gate 5 or closure.

| Role | Name | Signature or message reference | Date |
|---|---|---|---|
| BNCS Product Authority | Mohan Das | | |

## 4. What comes later

| Submission | When |
|---|---|
| Engine and service acceptance (APR-27) | Approved rules and dictionary are built, and all tests are repeated on the final commit |
| Evaluation pack and demonstration data (APR-35, APR-36) | Live runs show all three outcomes |
| Demonstration script, handover packs, limitations and Phase 2 backlog (APR-37 to APR-39) | Each is complete and checked |
| Restore and simultaneous-change evidence (R10) | QA and Security checked it on 25 December. It follows when the security record (PR #195) is on `main` |
| New Gate 5 review and Final Closure Confirmation | UAT is signed and every closure condition is verified |

## Annex A. Revised acceptance criteria (APR-20)

Prepared from Adrika's NEW-15 Revision 1.2 of 24 December 2026, with the changes on `main` since then. It replaces the matching text in [MVP_FEATURES](../MVP_FEATURES.md) once approved. Criteria not listed stay as they are, including M6-AC4 and M6-AC5. Ranking, weights, semantic scores, a fallback engine and the opportunity step are withdrawn. This annex names them only to say that they are not part of the pilot.

### M6. Matching

**M6-AC1. Who is evaluated, and the result.**

- A run is created only for a requirement that is `READY_FOR_MATCHING`. Otherwise the request is blocked, and no run or result exists.
- A candidate enters the run only if its supplier is Active, its product is not archived, and the latest Review Complete assessment linked to that product has the outcome `READY_FOR_MATCHING`. Supplier status Complete counts as Active through a versioned mapping.
- Other candidates are listed as not included, with the reason. They get no result. An inactive category is listed as `category_not_active`.
- Mandatory criteria come before preferences. Any FAIL gives `NOT_ELIGIBLE`. Otherwise any UNKNOWN gives `INFORMATION_REQUIRED`. `ELIGIBLE` needs PASS on every mandatory criterion.
- A Reviewer-confirmed evidence failure stays with its evidence record, also after the expiry date or a date correction, and applies only to the requirement the Reviewer names. A document with such a failure cannot satisfy the criterion. The criterion is FAIL only when every document of that type has one. If another document satisfies it, the criterion is PASS. Otherwise it is UNKNOWN. A renewed document is a new record.
- Where a report covers a lot, the failure also applies to that lot only.

**M6-AC2. Missing values.** A missing value is UNKNOWN unless an approved rule says otherwise. The exception is the product type: a missing, invalid or different candidate `product_type_code` is FAIL and `NOT_ELIGIBLE`. A requirement without a valid product type cannot become `READY_FOR_MATCHING`.

**M6-AC3. What is shown.** For each evaluated candidate the system shows PASS, FAIL or UNKNOWN for every mandatory criterion, the overall result, and the reason for every finding that is not PASS. Preferences are evaluated only for `ELIGIBLE` candidates, as MET, NOT_MET or UNKNOWN with "Met X of Y". For other candidates they are shown as "not evaluated". Preferences never change the result or the order. No weight, score, similarity, rank or confidence percentage is calculated or shown.

**M6-AC6. What is stored.**

- **Run:** ID, requirement and its version, link to the stored requirement version, status, engine, rules version, evaluation date, user, correlation ID, start and end time, counts, input versions, supplier-status mapping version, candidates left out with reasons, warnings, and the error code, message and reference.
- **Result:** candidate, supplier, product and assessment with their versions, readiness outcome, eligibility, findings, preference findings and explanation.
- The run stores no contract version and no model name. The engine is `deterministic_rules`.
- An authorised retry creates a new run. The failed run stays unchanged. Each run has its own audit event.

**M6-AC7. Expected results.** On the agreed synthetic evaluation set, each candidate gets the expected finding for every criterion and the expected result, and the order follows M6-AC1 and step 7 below. Results are recorded in the evaluation pack. No claim goes beyond that evidence.

### M7. Human decision

- **M7-AC1.** Only a Reviewer can record a disposition. The interface and the API both refuse other roles.
- **M7-AC2.** Each disposition stores the user, time, value, mandatory reason, run, result, requirement with its version, and rules version. A later disposition replaces the current one. The earlier one stays in the history.
- **M7-AC3.** The interface shows success only after the server confirms the save.
- **M7-AC4.** The system never records a disposition by itself.
- **M7-AC5.** `ACCEPT_FOR_FOLLOW_UP` is allowed only for an `ELIGIBLE` result of a completed run. `HOLD_FOR_INFORMATION` and `REJECT` are allowed for any result of a completed run, with a reason. A failed run and a candidate that was not included cannot have a disposition.

### M11. Evidence and demonstration

**M11-AC3.** A new contributor can start the full stack and load the synthetic data from the README alone. The data has at least three suppliers with two products each, three buyer requirements and six match runs, as in Baseline v2.2 §3.2. *(The present text asks for 15 suppliers, 30 products and 10 requirements. Baseline v2.2 is the later source.)*

**M11-AC4.** The live demonstration follows the journey on synthetic data: sign in, supplier and product, readiness, requirement, matching, human decision, and dashboard and audit. It includes one denied action and one failed match run with an authorised retry. The opportunity step is Phase 2, and there is no fallback engine.

**M11-AC8. Deterministic Matching Engine Evaluation Pack.**

- It names the commit, rules version, dataset and its origin, expected and actual findings, executed tests, skipped tests and limitations.
- It covers: product type equal, different, missing and invalid; every reason for leaving a candidate out; PASS, FAIL and UNKNOWN; preferences for `ELIGIBLE` only; missing assurance level; the rules for a confirmed evidence failure; expired reports and a different lot; and a technical failure with retry.
- It includes evidence from the API, database and interface. Engine tests alone do not show that the product works.
- It reports rule results only, without accuracy, model, similarity, score or fallback claims.
- It is run on the final commit and checked by someone other than its author.

### MVP_FEATURES §3, journey table

| # | Stage | New platform response | New exit evidence |
|---|---|---|---|
| 5 | Generate match | Prefilter, mandatory rules, preferences for eligible candidates, neutral order, reasons and rules version. A technical failure gives a failed run | Each candidate has the expected findings and result. A failed run has no results |
| 6 | Review and decide | Shows findings, reasons and missing data. Records the Reviewer's decision and reason | The Reviewer can explain each result and records a traceable decision |
| 7 | Manage opportunity | Phase 2 (D-24). Not part of the pilot | None |

### MVP_FEATURES §7, matching process

1. **Requirement check.** Accept only a requirement that is `READY_FOR_MATCHING`, with an active category, a valid product type and an assurance level for each mandatory evidence item. Permission for a declaration is a separate Yes or No and never replaces the level.
2. **Prefilter.** Apply M6-AC1. Record the reason for each candidate left out. The product type is not part of the prefilter.
3. **Category and product type.** List inactive categories as not included. Compare the product type exactly.
4. **Mandatory rules.** Evaluate the approved criteria. A structured, comparable contradiction can be FAIL. Everything else that is missing or cannot be compared is UNKNOWN.
5. **Result.** Combine the findings as in M6-AC1.
6. **Preferences.** Evaluate them for `ELIGIBLE` candidates only.
7. **Order.** `ELIGIBLE`, `INFORMATION_REQUIRED`, `NOT_ELIGIBLE`. Within each group, sort by supplier ID, then candidate ID.
8. **Store and audit.** Store the fields in M6-AC6 and write the audit event.
9. **Human decision.** Apply M7.

### Other lines in MVP_FEATURES that change with this approval

These lines still mention withdrawn ideas. They are corrected in the same way, so that no acceptance text contradicts this annex.

| Where | Present text | New text |
|---|---|---|
| §1, purpose | "explainable, ranked supplier matches"; "track the resulting commercial opportunities"; "convert the outcome into an opportunity" | Explainable matches in a neutral order. The pilot ends with the recorded decision, dashboard and audit history |
| §2, scope | "weighted preferences"; "approved weighted scoring, then bounded semantic comparison"; "evaluated semantic matching"; "controlled opportunity creation" | Preferences without weights. Fixed rules, explanations and warnings. Human decision |
| §3 and M11, demonstration script | "stages 1 to 8"; "service-failure or fallback case" | Stages 1 to 6 and 8. One denied action and one failed run with an authorised retry |
| M6, description and dependencies | "ranked eligible candidates"; "approved criteria and weights"; "embedding model" | Candidates grouped by result in a neutral order. Approved criteria only |
| M7, description | "each ranked candidate"; `Accepted`, `Rejected`, `On hold` | Each evaluated candidate; `ACCEPT_FOR_FOLLOW_UP`, `REJECT`, `HOLD_FOR_INFORMATION` |
| M9, description and dependencies | Opportunity counts; "M2 to M8" | No opportunity counts. M2 to M7 |
| M11, handover pack 3 | "AI Evaluation Pack"; weights, prompt, model and fallback evidence | Deterministic Matching Engine Evaluation Pack, as in M11-AC8 |
| §6, data | Weights, semantic signal, opportunity records | Rules version and findings. Opportunity records are Phase 2 |
| §7, old pipeline and history notes | Semantic, similarity, hybrid score and ranking steps | Removed. The process above replaces them |

The gate definitions in §13 stay as history, because BNCS has recorded their outcomes.
