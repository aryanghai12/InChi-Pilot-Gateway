# BNCS confirmation of Configuration Request v1.3 — recorded 14 December 2026

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Recorded on** | 14 December 2026 (Monday, Week 8) |
| **Decision** | **Confirmed with comments.** BNCS approves v1.3 so the team can continue configuration and implementation work. |
| **Approver of record** | **Mohan Das, Venture Build Director and Chief Product Officer** (D-25). The message names him as approver of record. |
| **Approval date and reference** | **14 December 2026**, the date the coordinator received and recorded the message. **Confirmation reference: `CFG-v1.3-CONF-01`**, assigned by the coordinator as BNCS asked ("record the approval date and reference"). It goes into the final controlled copy. If BNCS gives a different date, the controlled copy uses that date and this record is corrected. |
| **Document confirmed** | [`BNCS_Configuration_Request_v1.3_Corrected_Product_Shortlist.pdf`](../source-documents/BNCS_Configuration_Request_v1.3_Corrected_Product_Shortlist.pdf): *BNCS Configuration Request – Rules-Based Matching Engine (Baseline v2.2)*, v1.3, 11 December 2026. Prepared by the team; configuration proposal owners are Adrika T Kumar and Alok Tiwari. Filed 14 Dec 2026. Its §10 approval form is blank because the confirmation came by message. |
| **Amends** | The [11 December directions](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md) (CFG-04 decided, CFG-05 sharpened, the §4 team readings confirmed or amended) and, through them, the [8 December record](BNCS_DECISIONS_2026-12-08_MATCHING.md). Everything else in those records stands. |
| **Registered in** | [REGISTERS §1.1, §1.1a, §1.1b](REGISTERS.md#11-business-decisions), [MVP_FEATURES §12](../MVP_FEATURES.md#12-open-decisions), [ISSUES.md](../../ISSUES.md) (NEW-03, NEW-04, NEW-15, NEW-30, NEW-31, NEW-32, ISSUE-029, ISSUE-046, new NEW-33) |

## 1. Message as received

> Good news.
>
> I have completed the review of Configuration Request v1.3.
>
> Final decision: Confirmed with comments. The document is approved to unblock the team and proceed with the remaining configuration and implementation work.
>
> The following selections are confirmed:
>
> - Active MVP demonstration category: Agriculture & Food.
> - Category code: AGRICULTURE_FOOD.
> - Product types: Cumin seeds and black pepper.
> - Product codes: CUMIN_SEEDS and BLACK_PEPPER.
> - Second demonstration category: Not applicable for the MVP and deferred to Phase 2.
> - Section 5 interpretations: Confirmed subject to the amendments below.
> - Approver of record: Mohan Das, Venture Build Director and Chief Product Officer.
>
> Please incorporate the following final conditions:
>
> - Candidate readiness must be based on the latest Review Complete assessment linked to the exact candidate product, not merely the supplier's latest assessment.
>
> - Do not introduce a separate "Not Ready" requirement status. Any requirement whose status is not READY_FOR_MATCHING must be blocked before a match run is created.
>
> - A mandatory evidence criterion that does not define its accepted assurance level is incomplete and must prevent the buyer requirement from becoming Ready for Matching. If legacy data nevertheless reaches evaluation, the finding remains Unknown.
>
> - Candidates and buyer requirements belonging to inactive Phase 2 categories must be blocked or excluded with a recorded reason. They must not receive a Category Fail solely because the category is inactive.
>
> - The current Complete supplier status may be treated as Active for this MVP only. This must be recorded as an explicit versioned mapping.
>
> - The CFG-06/CFG-11 dictionary must use stable identifiers and must cover cumin seeds and black pepper. It must be submitted separately for BNCS approval before those attributes are implemented.
>
> - The original D-02/CRQ-001 approval source, the referenced test report and the fixed technical documents must accompany the closure package.
>
> - Final implementation acceptance remains subject to PR #130 being merged, the proposed rules and contract versions being finalised, and post-merge regression evidence confirming PASS, FAIL, UNKNOWN and D-26 failure-handling behaviour.
>
> No further broad configuration questionnaire is required. The team may proceed immediately on the basis of these decisions.
>
> Please issue the final controlled copy incorporating these comments and record the approval date and reference.

## 2. Decisions recorded

### 2.1 Selections

| Item | Decision | Register |
|---|---|---|
| v1.3 as a whole | **Confirmed with comments** | NEW-32 |
| Active demonstration category | **Agriculture & Food**, code **`AGRICULTURE_FOOD`** | CFG-04, D-02 |
| Demonstration product types | **Cumin seeds** (`CUMIN_SEEDS`) and **black pepper** (`BLACK_PEPPER`), both from the approved D-02 shortlist (Annex B of v1.3) | CFG-04, D-29 |
| Second demonstration category | **None for the MVP.** Deferred to Phase 2. Minerals & Metals, Marine Products, Chemicals and Petroleum Products stay approved (D-02) but are **inactive** for the MVP. | CFG-04 |
| v1.3 §5 team readings | **Confirmed, with the amendments in §2.2** | CFG-01, CFG-05, CFG-07 |
| Approver of record | Mohan Das, VBD and CPO (confirms D-25) | D-25 |
| Further questionnaire | **None needed.** The team proceeds now. | — |

### 2.2 Final conditions

Each condition has a stable ID so that issues, PRs and tests can cite it.

| ID | Condition | What it changes |
|---|---|---|
| **v1.3-C1** | Candidate readiness uses the **latest Review Complete assessment linked to the exact candidate product**, not the supplier's latest assessment. | Sharpens CFG-05. A supplier with one Ready product and one not-assessed product sends only the first into a run. |
| **v1.3-C2** | No separate "Not Ready" requirement status. Any requirement whose status is not `READY_FOR_MATCHING` is blocked **before a match run is created**. | Replaces v1.3 §3.1 wording. Statuses stay Draft / Ready for matching / Closed. |
| **v1.3-C3** | A mandatory evidence criterion that does not define its **accepted assurance level** (declaration permitted, presence only, or source check) is **incomplete** and **blocks Ready for Matching**. If legacy data still reaches evaluation, the finding is **Unknown**. | **Amends** the v1.3 §5 reading ("only source-checked evidence passes"). The gap is now stopped at the requirement gate. At evaluation it gives Unknown, and nothing passes by default. |
| **v1.3-C4** | Candidates and buyer requirements in **inactive Phase 2 categories** are **blocked or excluded with a recorded reason**. They never receive a Category Fail just because the category is inactive. | Adds to CFG-04 and CFG-05: a candidate in an inactive category is "not included", and a requirement in an inactive category cannot reach Ready for Matching. A Category Fail stays only for a real mismatch between two active, comparable categories. |
| **v1.3-C5** | The current supplier status **Complete is treated as Active for this MVP only**, through an **explicit, versioned mapping**. | **Confirms** the v1.3 §5 reading, with conditions. The mapping is configuration with a version, cited in run records, and it does not rename the status. It decides DS-23 item 1 for matching only; D-27 stays open for the rest. |
| **v1.3-C6** | The CFG-06/CFG-11 dictionary uses **stable identifiers**, covers **cumin seeds and black pepper**, and is **submitted separately for BNCS approval before** those attributes are implemented. | D-29 attributes: still open. The draft in PR #130 (`docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md`) covers a valve body and mango pulp from the v2.2 worked examples. It must be replaced. |
| **v1.3-C7** | The **closure package** includes the original D-02/CRQ-001 approval source, the referenced test report and the fixed technical documents. | See §5. |
| **v1.3-C8** | **Final implementation acceptance** needs PR #130 merged, the proposed rules and contract versions finalised, and **post-merge regression evidence** for PASS, FAIL, UNKNOWN and D-26 failure handling. | Rules `v2.2-rules-r2-proposed` and contract `0.4.0-proposed` stay "proposed" until then. |

The v1.3 §5 price readings (only a minimum recorded: Fail if above the buyer's maximum, else Unknown; only a maximum recorded: Pass if within it, else Unknown) were **confirmed without amendment**.

### 2.3 Configuration status after this confirmation

v1.3 §8 sets four closure conditions:

| Condition | Status on 14 Dec 2026 |
|---|---|
| (a) D-02/CRQ-001 approval evidence attached as Annex B | **Met.** Annex B of v1.3; [approved shortlist](../source-documents/InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf) on file. v1.3-C7 also asks for the **original approval source**, see §5. |
| (b) BNCS names one or two active categories | **Met.** Agriculture & Food only |
| (c) BNCS approves the CFG-06/CFG-11 dictionary for the selected product types | **Not met.** Cumin seeds and black pepper dictionary to be proposed and approved (v1.3-C6) |
| (d) BNCS confirms v1.3 | **Met, with comments** (this record) |

**The configuration decisions are confirmed. The configuration is not yet closed**, because condition (c) is open. **Implementation is not yet accepted** (v1.3-C8).

## 3. Check against the code (14 Dec 2026)

`main` is at `339a6b4` (after PRs #126, #131 and #132). PR #130 is open at `7ef2efd`, with changes requested on 11 Dec. Checked by reading the source.

| Item | `main` | PR #130 (open) | Verdict |
|---|---|---|---|
| `AGRICULTURE_FOOD` category code | `demand.ProductCategory` has seven v1.4 working categories, with values such as `"Agriculture and Food"`. `registry` stores free text. | The engine normalises to `AGRI_FOOD`, not `AGRICULTURE_FOOD`. | **Gap.** NEW-04 (stored values), NEW-30 (engine code) |
| `CUMIN_SEEDS`, `BLACK_PEPPER` product codes | No product-type field anywhere | None | **Gap.** NEW-04, NEW-33 (attributes need the dictionary first) |
| C1: product-linked assessment | No prefilter (NEW-31). `readiness.Assessment.linked_products` (M2M) exists, so the link is available. | `latest_review_complete_assessment()` picks the supplier's latest Review Complete assessment, whatever product it covers. | **Gap in PR #130.** NEW-31 |
| C2: no "Not Ready" status; block before the run | `RequirementStatus` is Draft / Ready for matching / Closed. `matching_service.py` refuses any status other than `ready_for_matching` before a run exists. | Same | **Met** |
| C3: evidence assurance level required | `demand.required_evidence` is free JSON. No assurance level, and nothing checks it at Ready. | `EvidenceCriterionInput.verification` **defaults to `presence`**, so a criterion without a level is treated as presence-only. | **Gap.** The engine must give Unknown, not default to presence (NEW-30). The Ready gate must reject it (NEW-33). |
| C4: inactive categories excluded, not failed | No active-category list. | No active-category list. A category mismatch gives FAIL. | **Gap.** NEW-31 (candidate exclusion), NEW-33 (requirement block) |
| C5: Complete as Active, versioned | — | `INCLUDED_SUPPLIER_STATUSES = {"ACTIVE", "COMPLETE"}`, a code constant marked UNAPPROVED, with no mapping version | **Partly.** Needs a versioned mapping cited in the run record (NEW-31) |
| C8: rules and contract versions | `v2.2-rules-r1`, contract `0.3.0-proposed` | `v2.2-rules-r2-proposed`, `0.4.0-proposed` | **Waiting** for C1, C3, C4, C5 and the code fix, then merge and regression (NEW-30) |

## 4. Actions

| # | Action | Owner | Tracked in |
|---|---|---|---|
| 1 | Record the confirmation and update the registers, MVP_FEATURES, ARCHITECTURE, AGENTS, README and ISSUES | Aryan | This PR (#124) |
| 2 | Issue the **final controlled copy** of the configuration request with these comments, the approval date and reference `CFG-v1.3-CONF-01`, and the filled §10 form | Adrika (document), Aryan (approval block, filing) | NEW-32 |
| 3 | Propose the CFG-06/CFG-11 dictionary for `CUMIN_SEEDS` and `BLACK_PEPPER`, with stable IDs and every column v1.3 §4.6 lists. Submit it separately to BNCS. Replace the valve and mango draft in PR #130. | Adrika and Alok | NEW-32, ISSUE-046 |
| 4 | Change PR #130 for C1, C3, C4, C5 and the category code. Then merge it, finalise the rules and contract versions, and supply regression evidence (C8). | Alok, with Abhishek and Vishal | NEW-30, NEW-31 |
| 5 | Requirement gate: an evidence criterion with no assurance level, or a requirement in an inactive category, cannot reach Ready for Matching | Abhishek (validation), Adrika (wording), Priyanka (form) | NEW-33 |
| 6 | Store `AGRICULTURE_FOOD` and the product codes, and flag legacy category values for correction rather than mapping them silently | Vishal, with Abhishek and Priyanka | NEW-04 |
| 7 | Seed data for Agriculture & Food with cumin seeds and black pepper, including inactive-category and missing-assurance edge cases | Vishal | ISSUE-029 |
| 8 | Post-merge regression run: PASS, FAIL, UNKNOWN, D-26 failure | Harish, with Alok | NEW-30, ISSUE-045 |
| 9 | Build the closure package (§5) | Aryan | NEW-03 |

## 5. Closure package (v1.3-C7)

| Item | Where | Status |
|---|---|---|
| Configuration Request v1.3 as confirmed | [`docs/source-documents/BNCS_Configuration_Request_v1.3_Corrected_Product_Shortlist.pdf`](../source-documents/BNCS_Configuration_Request_v1.3_Corrected_Product_Shortlist.pdf) | Filed 14 Dec 2026 |
| This confirmation record | This file | Done |
| **Original D-02/CRQ-001 approval source** | The approved shortlist PDF is on file. It carries no signature or approver name, and the 19 Nov approval was recorded from the coordinator's statement. The **original BNCS approval message or email of 19 Nov 2026** is not in the repository. | **Missing.** Aryan to file it (NEW-03) |
| Referenced test report (11 Dec 2026) | Results in the [11 Dec record §6](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md#6-evidence-for-v13). No standalone report file. Re-run on 14 Dec at `339a6b4`: same counts (see the ISSUES.md header). | **Partly.** Export a standalone report for the package (Aryan, with Harish) |
| Fixed technical documents (Matching Contract, Preprocessing, Evaluation and Failure Design, ARCHITECTURE §6.1–§6.3) | On `main` at `v2.2-rules-r1`; the updated versions are in PR #130 | **Waiting** for PR #130 merge. Then the fixed copies are taken at the merge commit |
| PR #116 reference | `f667471ab34f2330e49034c00c1fc5a0d7f64444`, 8 Dec 2026 | Done |
