# BNCS reviews of the evaluation pack and the attribute dictionary — received 21 December 2026

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Received / recorded** | Received by the coordinator on **21 December 2026**; recorded on 23 December 2026 |
| **From** | Mohan Das, Venture Build Director and Chief Product Officer, approver of record (D-25) |
| **Subjects** | (1) Matching Evaluation Pack. (2) and (3) the attribute dictionary for cumin seeds and black pepper (CFG-06/11, D-29) |
| **Outcome** | **Changes required on both.** Neither document is approved. Product type, evidence subject and evidence use (Q5 to Q7) are decided. |
| **Followed by** | The team revised the documents and resubmitted them with approval request v1.2 on 23 December. **They are not approved** (APR-14 and APR-35, see the [23 December record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)). |
| **Registered in** | [REGISTERS §1.1](REGISTERS.md#11-business-decisions) (D-29), [§1.1c](REGISTERS.md#11c-approval-request-v12-items-apr), [§6](REGISTERS.md#6-change-request-log-v22-153) (CRQ-004), [ISSUES.md](../../ISSUES.md) (NEW-32, NEW-38, NEW-42) |

## 1. Messages as received

### 1.1 Matching Evaluation Pack

> Good evening, Aryan.
>
> I have completed the review of the Matching Evaluation Pack.
>
> Decision: Changes required. The pack is not approved as final acceptance evidence, although it may be retained as interim engine-level test evidence.
>
> The following corrections are required:
>
> - Rename the document “Deterministic Matching Engine Evaluation Pack.” It must not be called an AI Evaluation Pack because no AI capability is being evaluated.
>
> - EV-13 must be corrected. A mandatory evidence criterion without an approved assurance level makes the buyer requirement incomplete and must prevent it from becoming READY_FOR_MATCHING. No match run should be created. UNKNOWN is only the defensive behaviour if malformed legacy data reaches the engine.
>
> - Product type must be implemented as a mandatory structured registry field. A black-pepper candidate against a cumin-seeds requirement must produce Product Type Fail and NOT_ELIGIBLE. Category match alone is insufficient. EV-18 must be updated accordingly.
>
> - The final pack must include actual cumin-seeds and black-pepper cases producing ELIGIBLE, INFORMATION_REQUIRED and NOT_ELIGIBLE outcomes. The ELIGIBLE case must also demonstrate preference evaluation.
>
> - Add PASS, FAIL and UNKNOWN cases for each approved product-specification attribute after the CFG-06/CFG-11 dictionary is approved.
>
> - Clarify that one immutable match run represents one buyer-requirement version against one supplier-product snapshot. A batch may initiate multiple individual runs, but candidate records must remain separately traceable.
>
> - Separate the fixed fixture or as-of date from the actual execution timestamp. Every run must retain the true executed_at_utc timestamp.
>
> - D-26 must be verified through the actual application endpoint and persistent storage. The final evidence must show the Failed run, input and rules versions, audit event, error reference, safe message and authorised retry.
>
> - AC-25 must be demonstrated through the integrated application, including the Django matching endpoint, database persistence and UI. Engine-only testing is insufficient for final acceptance.
>
> - Create the actual repository PR before resubmission. The PR must include the test file, evaluation pack, exact head commit SHA, execution command and fresh CI output from that same commit.
>
> - Re-run the tests in the approved integrated or CI environment. The local Windows run may remain as supporting developer evidence but cannot be the final acceptance run.
>
> - Reformat the document using Inter 12-point body text and the approved black, white and grey professional format. The current Arial 9–11-point presentation is too dense.
>
> Please mark the current version as “Interim engine-level test evidence — not final acceptance evidence.”
>
> Once the above items are completed, please resubmit the revised pack together with the PR reference, CI results and end-to-end demonstration evidence.

### 1.2 Attribute dictionary, first review

> Please address the following:
>
> - This document currently functions as a questionnaire rather than an implementable Attribute Dictionary. The team must submit the completed, research-backed dictionary for BNCS approval.
>
> - Q5 is already decided. Product type must be a mandatory dedicated product-registry field named product_type_code, separate from the broader category and declared_attributes. The MVP values are CUMIN_SEEDS and BLACK_PEPPER.
>
> - For Q1–Q4, Aadrika and Alok must propose the complete attribute applicability, vocabularies, definitions, units, validation rules, operators, evidence requirements and authoritative sources. BNCS will then approve or reject the proposals.
>
> - Q6 is confirmed as both product-linked and supplier-linked evidence, using explicit subject_type and subject_id fields.
>
> - Q7 is confirmed as both readiness and buyer-requirement use. However, Mandatory or Preferred status is determined only when the buyer creates a requirement.
>
> - Separate dictionary data-validation ranges from buyer-specific commercial acceptance thresholds.
>
> - Add the permitted matching operators and missing-value behaviour for every attribute.
>
> - Replace the generic PERCENT token with a precise proposed unit and defined precision.
>
> - Finalise all stable IDs, criterion keys and canonical field names before requesting approval.
>
> - Include the complete revised Attribute Dictionary—not only the approval sheet—and add its version, effective date and change history.
>
> - Rename the current document as a draft. It cannot be marked “FINAL” while all material decisions remain pending.
>
> - Reformat the document in Inter, 12 pt, black/white/grey. Correct the broken table continuation, repeat table headers across pages and make all dates/version references consistent.
>
> - Please resubmit the actual dictionary and its completed approval sheet together. Alok should not implement the unresolved attributes until this revision is approved.

### 1.3 Attribute dictionary, second review

> Please address the following:
>
> - The document is still a decision-request paper rather than an implementable Attribute Dictionary. Almost every material value remains unresolved.
>
> - Product type is now confirmed as a dedicated mandatory registry field named product_type_code.
>
> - The permitted MVP values are CUMIN_SEEDS and BLACK_PEPPER.
>
> - Product type must always be an exact-match eligibility gate. It cannot be made Preferred by the buyer.
>
> - A missing or mismatched product_type_code must return NOT_ELIGIBLE.
>
> - Remove product type from the unresolved Attribute Dictionary rows and treat it as a core structured product field.
>
> - Aadrika must research and propose the commodity definitions, applicability, controlled vocabularies, units, evidence requirements and authoritative sources for AGF-A-002 through AGF-A-006.
>
> - Alok must validate the keys, data types, operators, units, stable IDs and matching-contract compatibility.
>
> - BNCS will approve, reject or amend the completed proposals. The document should not ask BNCS to undertake the team’s initial commodity research.
>
> - Separate dictionary data-validation ranges from buyer-specific commercial thresholds.
>
> - Define the operators, missing-value behaviour, evidence-missing behaviour and deterministic reason codes for every attribute.
>
> - Evidence must support both supplier and product linkage through subject_type and subject_id.
>
> - No factory-audit requirement is to be introduced.
>
> - Replace the ambiguous PERCENT token with a precise proposed unit, range and decimal precision.
>
> - Submit a completed v0.4 dictionary matrix, not another list of open questions.
>
> - Rename the document as a draft until all material decisions have been completed and approved.
>
> Please submit the revised Attribute Dictionary v0.4 together with the corresponding completed approval sheet. The unresolved attribute criteria must not be activated before approval.

## 2. What was decided

| Point | Decision | Scope |
|---|---|---|
| Q5 product type | `product_type_code` is a mandatory, dedicated registry field, separate from the category and from `declared_attributes`. Values: `CUMIN_SEEDS`, `BLACK_PEPPER`. It is always an exact-match gate and can never be Preferred. A missing or different code gives `NOT_ELIGIBLE`. | Registry, demand, engine. Differs from v2.2 §9.2, so it is logged as **CRQ-004** |
| Q6 evidence subject | Evidence can belong to a product or a supplier, through `subject_type` and `subject_id`. | Evidence records |
| Q7 use | Attributes serve readiness and buyer requirements. Mandatory or Preferred is set only when the buyer creates a requirement. | Dictionary |
| Q1 to Q4 | **Not decided.** Adrika and Alok propose; BNCS approves or rejects. | Dictionary |
| Factory audit | No factory-audit requirement is to be introduced. | Dictionary |
| Activation | No unresolved attribute may be implemented or activated before approval. | Engine, registry |
| Evaluation pack | Kept only as **interim engine-level test evidence — not final acceptance evidence**. | M6-AC7, M11-AC8 |

## 3. Evaluation pack: corrections against `main` at `d3f38d5`

The revised pack is [`docs/ai/EVALUATION_PACK.md`](../ai/EVALUATION_PACK.md) (PR #158, 22 Dec).

| Correction | State on 23 December |
|---|---|
| Rename; mark as interim | Done (PR #158) |
| EV-13: no assurance level blocks Ready, no run | Done at application level (PRs #138, #158, #163). The gate still accepts `declaration_permitted` in place of a level; APR-15 changes that (NEW-34) |
| Product type field, Product Type Fail, EV-18 | **Partly.** Fields, API, Ready gate and forms are on `main` (PRs #155, #159, #160). The matching rule and EV-18 are only in **open PR #165** |
| ELIGIBLE, INFORMATION_REQUIRED and NOT_ELIGIBLE for both products, with preferences | **Partly.** ELIGIBLE needs the approved dictionary |
| PASS, FAIL and UNKNOWN per approved attribute | Not possible before the dictionary is approved |
| One run = one requirement version against one supplier-product snapshot | **Gap to settle.** One stored run holds one requirement version and several separate candidate results. The pack proposes a reading (its §4); BNCS has not answered it |
| As-of date separate from execution time | Done: `MatchRun` stores `evaluation_date`, `started_at` and `finished_at` separately (EV-27). The name `executed_at_utc` is not used |
| D-26 through the endpoint and storage | Done at API level (EV-25). The interface demonstration is outstanding |
| AC-25 through the integrated application, with the UI | **Not done.** The screens are on `main` (PR #155); no live end-to-end run is recorded |
| Repository PR with commit SHA, command and CI output | PR #158. A fresh run on the final commit is outstanding |
| Inter 12-point, black, white and grey | PDF re-export outstanding (Alok) |

**Update, 24 December.** The product-type matching rule and EV-18 are on `main` (PR #165, merged 23 December).

## 4. Attribute dictionary: what was sent back

- [Attribute Dictionary v0.9](../source-documents/InChi_Attribute_Dictionary_v0.9_REVISED.pdf) and its [approval sheet](../source-documents/InChi_BNCS_Approval_Sheet_v0.9_REVISED.pdf). Status: **submitted, not approved**. It covers AGF-A-002 to AGF-A-007 (form, grade, moisture, extraneous matter, packaging, grade scheme). AGF-A-001 (product type) is withdrawn because it is now a registry field.
- [Technical compatibility sign-off](../source-documents/InChi_Alok_Technical_SignOff_Dictionary_v0.9_2026-12-23.pdf) by Alok, 23 December: **Compatible, with conditions**. This covers the dictionary's technical compatibility only. It is neither BNCS approval nor the final-build attestation.
- No attribute from the dictionary is implemented on `main`.
