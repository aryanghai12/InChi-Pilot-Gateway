# BNCS Configuration Directions (CFG-01 to CFG-12, D-25)

| | |
|---|---|
| **What this is** | The BNCS response to the BNCS Configuration Request (prepared by Adrika), kept **verbatim** in §1; the BNCS decision on Configuration Request v1.3, kept **verbatim** in §1A; and how the C7 matching code implements both (§2, §2A). |
| **Recorded in this file** | §1 on 11 December 2026 and §1A on 14 December 2026, by Alok Tiwari (C7), from the text forwarded to the team. Aryan recorded the v1.3 confirmation on **14 December 2026** with reference **`CFG-v1.3-CONF-01`** ([record](../governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md), [decision register](../governance/REGISTERS.md)). |
| **Approval status** | **Configuration Request v1.3: Confirmed with comments** (§1A), approver of record Mohan Das, Venture Build Director and CPO (D-25). The CFG directions are confirmed subject to the v1.3 conditions. **Still open:** the CFG-06/CFG-11 attribute dictionary for cumin seeds and black pepper (separate BNCS approval before any attribute is implemented), and the closure package (D-02/CRQ-001 source, test report, fixed technical documents). |
| **Versions** | Rules `v2.2-rules-r2` and contract `0.4.0`, finalised on 16 Dec 2026 after PR #130 merged (worked on as `-proposed`). v1.3 makes final acceptance subject to the merge, finalised versions and post-merge regression evidence: all three are now done ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §4); BNCS's acceptance is awaited. |
| **Owner of this file** | Alok Tiwari (C7). The governance record of the decisions belongs to Aryan; configuration v1.3 belongs to Adrika. |

## 1. BNCS communication (verbatim)

The text below is reproduced exactly as received. It is in a code block so that no character, bullet or punctuation mark is changed by Markdown rendering.

```text
Good morning Aryan. First of all, apologies for the delay. Kindly reflect my apologies to the team as well.

The document contains several implementation errors. 
Also, the directions below are issued immediately so the team does not remain blocked while Aadrika prepares v1.3.

- CFG-01: Amend the evidence logic. Self-Declared evidence may pass only where the buyer criterion explicitly permits a declaration. Unverified documents may satisfy a presence-only requirement but cannot satisfy a source-check requirement. Missing, expired or discrepant mandatory evidence remains Unknown unless an authorised Reviewer records an objective confirmed failure with a reason and audit event.

- CFG-02: Structured and comparable contradictions may automatically produce Fail. Missing data, free text, incompatible units and non-comparable values remain Unknown. They must not be converted into Reviewer-confirmed failures merely because the engine cannot interpret them.

- CFG-03: Approved. Use PIECE, KILOGRAM, METRIC_TONNE, LITRE and CARTON as the canonical unit codes. Spelling aliases may be normalised to these codes. No unit or quantity conversion is approved.

- CFG-04: The document must attach the approved D-02/CRQ-001 record before claiming that five categories replaced the Baseline v2.2 categories. Until that evidence is attached, the existing baseline categories govern. Only one or two approved categories should be active for the MVP demonstration; the rest may remain Phase 2.

- CFG-05: Only Active suppliers, non-archived products and the latest Review Complete assessment with a READY_FOR_MATCHING outcome may enter a match run. Other candidates must be recorded in a prefilter or batch audit report as not included. They must not receive an eligibility result.

- CFG-06 and CFG-11: Merge these into one configuration item. Aadrika and Alok are to propose the complete structured attribute dictionary and buyer-criteria vocabulary for one or two demonstration product types. BNCS will approve the proposed dictionary; the interns must not implement unspecified attributes.

- CFG-07: Do not use only the supplier’s lowest price to generate a Pass. If the supplier’s minimum exceeds the buyer’s maximum, the result is Fail. If the supplier’s maximum is within the buyer’s maximum, the result is Pass. If the ranges overlap, the result is Unknown. Currency, unit and price basis must match exactly.

- CFG-08: Capacity period cannot be ignored. For the MVP demonstration, capacity should be standardised to monthly capacity and buyer quantity should represent one-month fulfilment. Where periods are incompatible or the fulfilment window is shorter, the result is Unknown.

- CFG-09: Approved. Lead time must be recorded and compared in whole calendar days only. Weeks or months must be corrected by the user and must not be automatically converted.

- CFG-10: No export-market or language criterion is mandatory for the MVP. If these are introduced later, country codes and language codes must be maintained as separate controlled values.

- CFG-12: Use ISO 3166-1 alpha-2 country codes. IN is the pilot supplier-origin code and CN is the buyer-destination code. Legacy free-text values must be flagged for correction and must not be silently mapped.

- D-25: Mohan Das, Venture Build Director and Chief Product Officer, is the BNCS Product Authority and approver of record. The technical mentor’s role remains advisory.

Additional mandatory corrections:

- Correct Rule 9. The current Export and Language row incorrectly repeats the commercial price rule.
- Keep Requirement Not Ready as a blocked precondition with no match run; do not record it as a failed eligibility result.
- Combine CFG-06 with CFG-11 and remove the country-code duplication between CFG-10 and CFG-12.
- Attach the PR #116 commit reference, current test report and the technical-reference documents listed in Section 7.
- Replace matching contract version “0.3.0-proposed” with the approved version after configuration is closed and increment the rules version.
- Update the document date and response deadline.
- Reformat the document using Inter, 12-point body text and the approved black, white and grey format.

The team may continue immediately with the already confirmed D-21 and D-26 work, including deterministic matching, failed-run persistence, audit-event creation, safe failure messaging and authorised retry. No AI fallback, alternative engine or simplified-rules fallback is permitted.

Please issue v1.3 incorporating these decisions for final confirmation. This should be a correction and consolidation exercise, not another broad round of open questions.
```

## 1A. BNCS decision on Configuration Request v1.3 (verbatim)

Reproduced exactly as received, in a code block for the same reason as §1.

```text
Good news.

I have completed the review of Configuration Request v1.3.

Final decision: Confirmed with comments. The document is approved to unblock the team and proceed with the remaining configuration and implementation work.

The following selections are confirmed:

- Active MVP demonstration category: Agriculture & Food.
- Category code: AGRICULTURE_FOOD.
- Product types: Cumin seeds and black pepper.
- Product codes: CUMIN_SEEDS and BLACK_PEPPER.
- Second demonstration category: Not applicable for the MVP and deferred to Phase 2.
- Section 5 interpretations: Confirmed subject to the amendments below.
- Approver of record: Mohan Das, Venture Build Director and Chief Product Officer.

Please incorporate the following final conditions:

- Candidate readiness must be based on the latest Review Complete assessment linked to the exact candidate product, not merely the supplier’s latest assessment.

- Do not introduce a separate “Not Ready” requirement status. Any requirement whose status is not READY_FOR_MATCHING must be blocked before a match run is created.

- A mandatory evidence criterion that does not define its accepted assurance level is incomplete and must prevent the buyer requirement from becoming Ready for Matching. If legacy data nevertheless reaches evaluation, the finding remains Unknown.

- Candidates and buyer requirements belonging to inactive Phase 2 categories must be blocked or excluded with a recorded reason. They must not receive a Category Fail solely because the category is inactive.

- The current Complete supplier status may be treated as Active for this MVP only. This must be recorded as an explicit versioned mapping.

- The CFG-06/CFG-11 dictionary must use stable identifiers and must cover cumin seeds and black pepper. It must be submitted separately for BNCS approval before those attributes are implemented.

- The original D-02/CRQ-001 approval source, the referenced test report and the fixed technical documents must accompany the closure package.

- Final implementation acceptance remains subject to PR #130 being merged, the proposed rules and contract versions being finalised, and post-merge regression evidence confirming PASS, FAIL, UNKNOWN and D-26 failure-handling behaviour.

No further broad configuration questionnaire is required. The team may proceed immediately on the basis of these decisions.

Please issue the final controlled copy incorporating these comments and record the approval date and reference.
```

## 2A. How the matching code implements the v1.3 conditions

| v1.3 condition | Status | What the code does | Code and tests | Still needed from others |
|---|---|---|---|---|
| Active category Agriculture & Food (`AGRICULTURE_FOOD`); second category Phase 2 | Implemented | `ACTIVE_CATEGORY_CODES = {AGRICULTURE_FOOD}` in the engine, mirrored by Django's requirement gate (contract test checks they agree). "Agriculture & Food", "Agriculture and Food" and `AGRI_FOOD` normalise to it. | `core/constants.py`, `services/preprocessing.py`, `matching_request.ACTIVE_CATEGORY_*`; `ActiveCategoryTests`, `test_active_category_agrees_with_the_engine` | `apps.demand` still stores the display value "Agriculture and Food"; registry `product_category` is free text (Vishal, D-27) |
| Product types `CUMIN_SEEDS`, `BLACK_PEPPER` | Recorded | Used in the dictionary proposal only. No product-type rule or attribute is implemented until BNCS approves the dictionary. | [ATTRIBUTE_DICTIONARY_PROPOSAL.md](ATTRIBUTE_DICTIONARY_PROPOSAL.md) | Adrika and Alok submit the dictionary; BNCS approves |
| Readiness from the latest Review Complete assessment linked to the exact product | Implemented | `latest_review_complete_assessment(assessments, product_id)` uses `ReadinessAssessment.linked_products`; `run_matching(assessments_by_product=…)` cites one assessment per product. A newer assessment for another product of the same supplier is ignored. | `supplier_selector.py`; `LatestAssessmentTests` (including the real model), `test_assessment_cited_for_another_product_does_not_count` | None. Abhishek's `POST /api/v1/matching/runs/` loads each product's assessments with `linked_products` (merged; 22 Dec 2026) |
| No separate "Not Ready" status; any status other than `READY_FOR_MATCHING` blocked before a run | Implemented (unchanged) | `run_matching()` raises before any run or audit event exists; the engine also answers 409. | `test_not_ready_requirement_creates_no_run`, `test_ac12_*` | None |
| Mandatory evidence without an accepted assurance level is incomplete; legacy data → Unknown | Implemented | If legacy data reaches evaluation without `verification` (`presence` / `source_check`), the engine returns `UNKNOWN`. The demand Ready gate (NEW-33, `apps/demand/services.py`, Abhishek) refuses Ready for Matching without an accepted assurance level, and the demand form asks for it (Priyanka). | `eligibility.assess_evidence`; NEW-33 | None (the field wording stays UNAPPROVED, DEP-13) |
| Phase 2 requirements and candidates blocked or excluded with a reason, never a Category Fail | Implemented | Requirement: Django blocks it before a run (no run, no audit event); the engine answers 409 `category_not_active` if one ever arrives. Candidate: the engine reports it in `not_included` (`category_not_active`) with no result; Django stores it in the run's not-included report and audit counts. An unrecognised category is not "Phase 2" and stays `UNKNOWN` (CFG-02). | `matching_service._check_ready`, `matching_pipeline.run_pipeline`; `ActiveCategoryTests`, `test_requirement_in_phase2_category_creates_no_run`, `test_engine_not_included_candidate_is_recorded_without_a_result` | None |
| Complete = Active for the MVP only, as an explicit versioned mapping | Implemented | `SUPPLIER_STATUS_MAPPING` (`COMPLETE → ACTIVE`, `ACTIVE → ACTIVE`), version `mvp-supplier-status-v1`, stored on every run record and audit event. | `supplier_selector.py`; `test_supplier_status_mapping_version_is_recorded` | None |
| CFG-06/CFG-11 dictionary with stable IDs for cumin seeds and black pepper, submitted separately | Proposal drafted | Stable-ID skeleton for both product types; nothing implemented. | [ATTRIBUTE_DICTIONARY_PROPOSAL.md](ATTRIBUTE_DICTIONARY_PROPOSAL.md) | Adrika completes field meanings and values; joint submission to BNCS |
| Closure package: D-02/CRQ-001 source, test report, fixed technical documents | C7 part provided | C7 test report with pre-merge and post-merge runs: [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md). Fixed technical documents: this file, [MATCHING_CONTRACT.md](MATCHING_CONTRACT.md), [PREPROCESSING.md](PREPROCESSING.md), [EVALUATION_AND_FALLBACK_DESIGN.md](EVALUATION_AND_FALLBACK_DESIGN.md), ARCHITECTURE.md §6. The D-02/CRQ-001 source is already in the repository: [`InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf`](../source-documents/InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf). | n/a | Adrika/Aryan assemble the package; approval date and reference are recorded (14 Dec 2026, `CFG-v1.3-CONF-01`) |
| Final acceptance: PR #130 merged, versions finalised, post-merge regression | Done by C7; BNCS acceptance awaited | PR #130 merged. Versions finalised: contract `0.4.0`, rules `v2.2-rules-r2`. Post-merge regression on `main` at `379b814` shows PASS, FAIL, UNKNOWN and D-26 handling. Integrated with Vishal's storage and Abhishek's API on 22 Dec 2026. | `core/constants.py`, `schemas/matching_request.py`; [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §4, §5 | Aryan records the contract (IF-05, IF-08) and sends the evidence; BNCS accepts |

## 2. How the matching code implements each item

The table below was written on 11 December; §2A takes precedence where they differ (categories, readiness per product, evidence assurance level, the supplier status mapping).

"Implemented" means done in Alok's code (`backend/ai_matching/`, `backend/apps/matching/`) and covered by tests. Status words: **Approved** (BNCS approved), **Direction** (immediate direction, final confirmation in v1.3), **Proposal** (needs a proposal and BNCS approval).

| Item | Status | What the code does | Code and tests | Still needed from others |
|---|---|---|---|---|
| CFG-01 Evidence | Direction | Each evidence criterion carries `verification` (`presence` or `source_check`; since v1.3 there is no default, and an undefined level gives `UNKNOWN`) and `declaration_permitted` (default false). Source-checked items satisfy any criterion; received-unverified items satisfy presence only; `SELF_DECLARED` only where a declaration is permitted. Missing, expired, discrepant or not-applicable evidence is `UNKNOWN`. `FAIL` only from a `reviewer_confirmed_failure` (reason + audit event ID): since rules `v2.2-rules-r4` a document with one never satisfies, and the criterion is `FAIL` only when every document of the type has one, otherwise `UNKNOWN` (APR-43 clarification 1, PR #185). Django sends a confirmation only for the requirement it was confirmed for (APR-43, PR #182). Since `v2.2-rules-r5`, `declaration_permitted` never sets the level (APR-15, PR #186). | `eligibility.assess_evidence`, `satisfies`; `test_eligibility.RequiredEvidenceTests`, `ConfirmedFailureAmongSeveralDocumentsTests`; end to end `test_confirmed_failure_flow.py` | Done (22 Dec 2026): the demand form asks for the assurance level (Priyanka); a Reviewer records a confirmed failure through `POST /api/v1/evidence/{id}/confirm-failure/` (Abhishek, Vishal) and Django sends it. The Reviewer "Confirm Failure" control is in the UI on `/suppliers` (Priyanka; checked in the code on `main` at `c54f264`, 24 Dec 2026). |
| CFG-02 Contradictions | Direction | `FAIL` only from a structured, comparable contradiction. Missing data, free text, different units or periods, non-numeric values and unrecognised codes give `UNKNOWN`; the engine never produces a Reviewer-confirmed failure. | `eligibility` module docstring and every rule; `test_engine_never_invents_a_confirmed_failure` | None |
| CFG-03 Units | **Approved** | Canonical codes `PIECE`, `KILOGRAM`, `METRIC_TONNE`, `LITRE`, `CARTON`. Spelling aliases (incl. registry `PIECES`, `KG`, `MT`) normalise to them. `BOXES`, `CONTAINERS` and anything else are unrecognised, so comparisons are `UNKNOWN`. No conversion. | `preprocessing.QUANTITY_UNIT_ALIASES`, `CANONICAL_QUANTITY_UNITS`; `test_only_cfg03_canonical_units_exist`, `test_kilogram_and_tonne_are_not_converted` | None: the registry and demand use the approved codes; older values such as `BOXES` and `CONTAINERS` are kept, flagged for correction and never converted (Vishal, PRs #173, #178; NEW-04) |
| CFG-04 Categories | **Settled by v1.3** | Agriculture & Food (`AGRICULTURE_FOOD`) is the only active category; all others are Phase 2 (see §2A). Both reference lists stay recognised, never mapped onto each other (D-23, D-27). The five D-02 codes are the registry's (`AGRICULTURE_FOOD`, `MINERALS_METALS`, `MARINE_PRODUCTS`, `CHEMICALS`, `PETROLEUM_PRODUCTS`; NEW-04, 25 Dec 2026). A candidate in an inactive one is left out with the APR-16 text. | `preprocessing.CATEGORY_ALIASES`, `constants.ACTIVE_CATEGORY_CODES`, `INACTIVE_CATEGORY_TEXT`; `test_registry_category_codes_are_the_engine_codes`, `test_inactive_category_uses_the_approved_apr16_text` | None. The D-02/CRQ-001 source is in `docs/source-documents/` (§2A) |
| CFG-05 Inclusion | Direction | `prefilter_candidates()` admits only a Complete supplier through the versioned MVP mapping, a non-archived product and a supplier's latest Review Complete assessment linked to that exact product with outcome `READY_FOR_MATCHING`. Others are recorded as excluded and receive no eligibility result. | `supplier_selector.prefilter_candidates`, `registry.Product.record_status`; `test_archived_product_is_not_included`, `test_prefilter_excludes_archived_product_model`, `test_cfg05_*`; through the API `test_prefilter_report_lists_excluded_candidates` | None. The match-run API loads each product's assessments and stores the not-included report (Abhishek, Vishal). |
| CFG-06 + CFG-11 Attribute dictionary | Proposal | No attribute is hard-coded. The engine compares only `spec.*` attributes a requirement configures. A draft for two demonstration product types is in [ATTRIBUTE_DICTIONARY_PROPOSAL.md](ATTRIBUTE_DICTIONARY_PROPOSAL.md), marked Proposed. | `eligibility.ATTRIBUTE_PREFIXES` | Adrika and Alok finalise the proposal; BNCS approves; Vishal adds attribute storage (D-23) |
| CFG-07 Price | Direction | Supplier minimum > buyer maximum → `FAIL`; supplier maximum ≤ buyer maximum → `PASS`; otherwise (overlap, or the deciding bound unknown) → `UNKNOWN`. Currency, price unit and price basis must match exactly. The backend stores and passes `price_unit` on both Product and BuyerRequirement. | `eligibility._commercial_fit`; `ProductSerializer`, `BuyerRequirementSerializer`, `test_delivery_window_and_price_unit`, `test_carries_product_price_unit` | None for persistence and matching payloads. |
| CFG-08 Capacity | Direction | Only `MONTH` capacity is compared, against the buyer quantity as one month of fulfilment. Any other or missing period → `UNKNOWN`. A delivery window shorter than one calendar month → `UNKNOWN`. No period conversion. | `eligibility._quantity_capacity`, `window_shorter_than_a_month`; `MonthlyCapacityTests` | None |
| CFG-09 Lead time | **Approved** | Compared only when both sides are in `DAYS`. Weeks or months → `UNKNOWN` with "correct to whole calendar days"; a configured lead-time criterion in another unit is refused. | `eligibility._lead_time`; `test_weeks_or_months_on_both_sides_are_unknown_not_compared`, `test_lead_time_criterion_must_be_in_days` | None: lead time is stored in days; older weeks and months values are kept and flagged, never converted (Vishal, PRs #173, #178; NEW-04) |
| CFG-10 Export and language | Direction | A mandatory `export.*`, `language.*`, `origin_country` or `supplier_country` criterion is refused (422). They may still be preferences. Rule 9 produces no mandatory finding in the MVP. | `eligibility.parse_mandatory_criteria`; `test_export_and_language_criteria_are_never_mandatory` | None |
| CFG-12 Country codes | Direction | Only ISO 3166-1 alpha-2 codes are recognised (any case). Names such as "India" and alpha-3 codes are flagged `legacy_free_text_value` for correction and never mapped. | `preprocessing.normalise_country`, `_country_field`; `test_country_codes_are_iso_alpha2_and_names_are_never_mapped` | None: country fields take ISO codes, a blank origin stays blank ("Not provided"), and older free-text values are flagged (Vishal, PRs #173, #178; NEW-04, ISSUE-030) |
| D-25 | **Decided** | n/a | n/a | None: recorded in the decision register (Mohan Das, approver of record) |
| Rule 9 correction | Document fix | The engine's Rule 9 never repeated the price rule; the error is in the configuration request document. Correct wording for v1.3: "Rule 9 — Export and language: not evaluated as a mandatory criterion in the MVP (CFG-10)." | n/a | Adrika (v1.3) |
| Requirement Not Ready | Confirmed | Blocked precondition: `run_matching()` raises before any run exists; the engine answers 409. Never a failed eligibility result. | `test_not_ready_requirement_creates_no_run`, `test_ac12_*` | None |
| Contract and rules versions | Finalised (16 Dec 2026) | `0.4.0` / `v2.2-rules-r2`. The 14 Dec v1.3 conditions (later than this table) list finalised versions as a condition of acceptance, so they were finalised after PR #130 merged (see §2A). | `core/constants.py`, `schemas/matching_request.py` | Aryan records the contract (IF-05); BNCS final acceptance |
| D-21 / D-26 | Confirmed | Deterministic rules only; failed run with error reference, no results, audit event, safe message, authorised retry as a new run; no fallback or alternative engine. The backend stores run snapshots and results and writes the audit event atomically. | `result_handler.persist_outcome`, `DjangoMatchRunPersister`, `test_pipeline`, `test_views`; through the API `test_engine_failure_is_a_stored_failed_run_with_a_safe_message`, `test_retry_after_failure_is_a_new_independent_run` | None (endpoint and retry merged, 22 Dec 2026) |

## 3. For configuration v1.3 (Adrika)

Material from the C7 side that v1.3 can attach (BNCS "Additional mandatory corrections"):
- **Commit references:** PR #116 (v2.2 rules engine) and this CFG update. Aryan or the PR author supplies the merge commit hashes.
- **Current test report:** [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) (pre-merge run of 14 Dec and post-merge run on `main` of 16 Dec 2026).
- **Technical references:** [MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) (contract, rules table, vocabulary), this file, and [ATTRIBUTE_DICTIONARY_PROPOSAL.md](ATTRIBUTE_DICTIONARY_PROPOSAL.md).
- The CFG-10/CFG-12 country-code duplication, the document date, the response deadline and the Inter 12-point black, white and grey formatting are changes to the v1.3 document itself.
