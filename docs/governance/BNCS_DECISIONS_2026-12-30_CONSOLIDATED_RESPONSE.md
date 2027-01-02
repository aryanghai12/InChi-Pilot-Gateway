# BNCS consolidated decision response — 30 December 2026

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Decided / recorded** | 30 December 2026 |
| **From** | Mohan Das, Programme Sponsor, Venture Build Director, Chief Product Officer and approver of record (D-25) |
| **Answers** | [Consolidated BNCS Decision Request, revised 25 December 2026](../source-documents/InChi_BNCS_Consolidated_Decision_Request_REVISED_2026-12-25.pdf) (8 items, code position `da3e179`) |
| **Source** | [Response PDF, 6 pages](../source-documents/InChi_BNCS_Consolidated_Decision_Response_FINAL.pdf). **If this record and the PDF differ, the PDF governs.** |
| **Outcome** | Final business decisions for the internship close-out. One consolidated handover is due by **3 January 2027**. BNCS wants no further decision requests or document-revision cycles. |
| **What this is not** | Not engine acceptance, UAT, security certification, Gate 5 acceptance, production readiness or project closure |
| **Supplemented by** | [BNCS final direction of 31 December 2026](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md). It conditionally approves the dictionary (§9 here) and answers APR-49, DS-32 and DS-35 (§12 here). The text below is kept as recorded on 30 December |
| **Tracked in** | [REGISTERS §1.1d](REGISTERS.md#11d-bncs-response-of-30-december-2026), [ISSUES.md](../../ISSUES.md), [handover index](handover-index.md) |

## 1. Decisions

| # | Item | Decision |
|---|---|---|
| 1 | Extension (APR-44, D-30) | **31 January 2027 is not approved.** Approved for the current completion week only. The final package is due **no later than 3 January 2027**. The week is for completion, remediation, integration, testing and handover. No further extension and no Phase 2 development |
| 2 | Governance | See §2 |
| 3 | Match-run model (APR-46) | **Approved with binding conditions** (§3) |
| 4 | Readiness controls (APR-47, AC-07, AC-08) | **Approved** (§4) |
| 5 | Laboratory reason codes (APR-48) | **Approved** (§5) |
| 6 | Acceptance criteria (APR-20, NEW-15) | **Annex A approved as amended** (§6). No further draft is needed |
| 7 | Development-tool findings (R8) | **Conditionally accepted**, for the supervised, non-production pilot only (§7) |
| 8 | Historical records (APR-21) | **BNCS reconciles them.** The team hands over what it has (§8) |
| — | Attribute dictionary (APR-14, NEW-32) | **Not approved.** It keeps its separate business approval (§9) |

## 2. Appointments

| Role | Appointment |
|---|---|
| Programme Sponsor, BNCS Product Authority, approver of record | Mohan Das |
| BNCS UAT Representative and Senior Technical Mentor | Albert |
| Technical Project Coordinator | Aryan Ghai |
| Final demonstration representatives | **Pending BNCS nomination.** This must not delay the handover |
| Handover recipient | BNCS Product Authority |

Albert records technical verification and UAT findings separately. BNCS notes that the audit of `da3e179` did not run Docker Compose, PostgreSQL or live screens, and that reported CI results are not acceptance evidence by themselves.

## 3. Match-run model (APR-46)

`MatchRun` stays the batch and `MatchResult` the individual immutable evaluation. Conditions:

- Keep the full buyer-requirement version. References to supplier and product versions are accepted **only when those historical versions cannot be overwritten and stay retrievable**.
- Keep the exact requirement, supplier, product and evidence state; the dictionary, contract and rules versions; and timestamps, findings, explanations and disposition history. Keep batch and evaluation IDs distinct.
- Updates and archiving must not change historical results. Show historical retrieval after updates, and version links after a database restore.
- A retry creates a new evaluation and audit event. Failed evaluations stay unchanged, with no partial findings. Completed independent evaluations stay intact, and the batch status discloses failures.
- Alok demonstrates the model. Albert records the verification.

## 4. Readiness controls (APR-47)

These are enforced at the backend endpoint, not only on the screen:

- Submission with CR-05 blank stays allowed (APR-07). The supplier-product readiness transition is blocked until CR-05 is answered. An explicit "None" is valid. The Reviewer may choose Information Required.
- Missing or expired **mandatory** evidence blocks supplier-product readiness. Expired optional evidence is flagged and does not block.
- A mandatory discrepancy blocks readiness unless it is reflected in the outcome, or resolved with a recorded reason and an audit event.
- Supplier-product readiness, buyer-requirement readiness and eligibility stay separate. A defect in supplier evidence must not block an otherwise valid buyer requirement.
- Use **approved evidence mappings only**. The response does not approve commodity evidence mappings or a mandatory-evidence list (§9).

## 5. Laboratory reason codes (APR-48)

- `EVIDENCE_EXPIRED`: evidence older than 90 calendar days.
- `EVIDENCE_SCOPE_MISMATCH`: a different tested lot.
- Validity runs from the test date to the matching evaluation date, or to the date of the readiness check at that gate. The submission date is audit metadata.
- Both give UNKNOWN unless a separate confirmed-failure rule applies. Missing evidence keeps its own behaviour. NEW-40 must be tested.

## 6. Acceptance criteria (APR-20)

The wording is applied in [MVP_FEATURES M6, M7 and M11](../MVP_FEATURES.md#m6--explainable-matching). BNCS asks the team to use it for the existing build and its test evidence, and not to add scope. The points that change earlier text:

| Ref. | Change |
|---|---|
| A1, M6-AC1 | A confirmed failure applies to the named evidence record, supplier or product, tested lot, buyer requirement **and criterion**. The applicable evidence set is defined by subject, criterion, evidence type, lot and assurance. FAIL only when that set is not empty and every item in it has a confirmed failure; otherwise UNKNOWN |
| A2, M6-AC7 | What each evaluation case must record |
| A3, M11-AC4 | The live demonstration must show **all three outcomes**, exclusions, eligible-only preferences, a disposition, audit retrieval, a D-26 failure with retry, and retrieval of an old result after an input update. Stored fixtures and screenshots alone do not count. A recording may accompany the handover |
| A4, M11-AC8 | Contents of the Matching Rules Evaluation Pack |
| A5, M6-AC6 | Apply APR-46. This replaces the sentence in the proposed annex that runs store no contract version |
| A6, M7 | Reviewer only, in the interface and the API. **If material inputs or rules change, a current evaluation is needed before `ACCEPT_FOR_FOLLOW_UP`** |
| A7 | A candidate is never left out only because of its product type. Missing gives `PRODUCT_TYPE_MISSING`; invalid or different gives `PRODUCT_TYPE_MISMATCH`; both are FAIL and `NOT_ELIGIBLE`. This is the definitive APR-42 rule |

## 7. Development-tool findings (R8)

`parse5` and `jsdom` (High), `vitest` and `@vitest/mocker` (Moderate). Conditions:

- Keep them out of the deployed runtime, restrict test environments, and use synthetic data only.
- Albert validates the residual-risk assessment.
- Keep them in the remediation register and the Phase 2 backlog, with owner, target date and retest status.
- No major upgrades this week only to clear them. Reassess if exposure changes. Fix and retest before any production use.

## 8. Historical records (APR-21)

Aryan hands over the available D-02 / CRQ-001 evidence of 19 November 2026 and the exact versions and dates of the three field dictionaries. Missing evidence is recorded for BNCS to retrieve. Nothing is backdated or reopened. BNCS checks the v1.2 signature position itself. This response does not verify historical signatures.

## 9. Attribute dictionary (APR-14): still not approved

- Hand over the dictionary, its approval sheet and Alok's compatibility review.
- Correct only remaining inconsistencies: report age, generic reason codes including the two new ones, the exact product-type rule, and the version and sign-off status.
- Commodity evidence mappings, mandatory evidence, sources and limits are **not approved**. Do not activate unapproved attributes or invent requirements.
- If approval does not arrive in time, record the affected build and tests as open for BNCS.

## 10. Handover due by 3 January 2027

Aryan coordinates **one** indexed submission to the BNCS Product Authority. Each item needs a version or repository reference, an owner, a status and a link to evidence. There is one final status list with three states: completed and verified; completed but unverified; outstanding (with impact, exact next action, evidence and proposed BNCS owner).

| Reference | Item |
|---|---|
| APR-14, NEW-32 | Dictionary, approval sheet, compatibility review, pending status |
| APR-27 | Engine and service build reference, integration and acceptance-test results |
| APR-35, 36, 37 | Matching Rules Evaluation Pack, synthetic dataset, live demonstration script with results or recording |
| APR-38 | Six packs: product, technical, security, QA/UAT, matching, governance |
| APR-39, R8 | Known limitations, Phase 2 backlog, security remediation register |
| R10, UAT | PostgreSQL restore, concurrency and persistence evidence; UAT results and open defects |
| Closure record | Decision register, final commit and setup instructions, outstanding items and ownership transfer |

After the handover, Albert reviews the technical evidence, risk and UAT. BNCS runs the final demonstration and Gate 5 review and records closure. Follow-up belongs to BNCS, not the interns. **The Gate 5 classification does not change:** partial, supervised, non-production technical prototype.

## 11. State of the build against these decisions

Read in the code on `main` at `296d2a2` on 30 December 2026. This is a source check, not a test run or a verification by Albert.

| Decision | On `main`? | Issue |
|---|---|---|
| APR-46: full requirement version kept; run and result IDs distinct; a retry is a new run | **Yes** | — |
| APR-46: old supplier and product versions stay retrievable | **No.** Both records hold only a version number, and an edit overwrites the content | NEW-50 |
| APR-46: contract and dictionary versions stored with the run | **No.** Only the rules version is stored | NEW-50 |
| APR-46: exact evidence state | **Partly.** Findings hold the evidence conditions used, not the full evidence record | NEW-50 |
| APR-47: CR-05 check | **No** | NEW-44 |
| APR-47: missing, expired and disputed mandatory evidence | **No** | NEW-49 |
| APR-48: the two reason codes, test date and lot | **No** | NEW-40 |
| A7: product type is a rule, not an exclusion | **Yes**, FAIL and `NOT_ELIGIBLE` | — |
| A7: `PRODUCT_TYPE_MISSING` and `PRODUCT_TYPE_MISMATCH` codes | **No.** The finding has text only | NEW-51 |
| A7: result order; preferences for eligible candidates only | **Yes** | — |
| A6: Reviewer only, mandatory reason, append-only history, Accept only for `ELIGIBLE` | **Yes** | — |
| A6: current evaluation required before Accept | **No** | NEW-52 |
| A1: failure limited to one requirement and one evidence record | **Yes**, except the tested lot | NEW-39, NEW-40 |
| A3: live *Eligible* result | **Not possible** while the dictionary is not approved | NEW-32 |
| R8: development tools outside the runtime image | The final stage of `frontend/Dockerfile` copies only the standalone build. No built image was inspected | — |

**Update, 2 January 2027:** everything in this table that can be built without a further BNCS decision is now built; the table above is the earlier state. Current state: [register](REGISTERS.md#11-business-decisions) and [audit](AUDIT_2027-01-02.md).

## 12. Notes for the record

- **Two versions of the request.** The PDF that was sent has 8 items, and proposed 31 January 2027. The [repository draft](BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md) of 26 December has 9. **Its item 9, how readiness history is counted (APR-49), is not in the sent request, so BNCS has not answered it.** The same applies to the seed size (DS-32). No further request may be sent, so both go into the final status list (DS-33).
- **Dictionary version.** The request and the response say "v0.9". The current files are **v0.9.2**, filed today. Their status is the same: not approved (DS-34).
- **Evidence set (A1).** On 25 December BNCS approved that a document without a confirmed failure keeps the result at UNKNOWN. A1 now also uses assurance to decide which documents count. It is unclear whether a document below the required assurance level still counts. The team keeps the behaviour of 25 December, which never turns an open question into a Fail, and reports this in the final status list (DS-35).
