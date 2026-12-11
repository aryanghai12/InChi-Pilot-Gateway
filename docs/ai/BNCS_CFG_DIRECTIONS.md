# BNCS Configuration Directions (CFG-01 to CFG-12, D-25)

| | |
|---|---|
| **What this is** | The BNCS response to the BNCS Configuration Request (prepared by Adrika), kept **verbatim** in §1, and how the C7 matching code implements it (§2). |
| **Recorded in this file** | 11 December 2026, by Alok Tiwari (C7), from the text forwarded to the team. The date BNCS sent the message is not recorded here; Aryan records it with the approver in the [decision register](../governance/REGISTERS.md). |
| **Approval status** | **Approved:** CFG-03 (canonical units) and CFG-09 (lead time in whole calendar days). **D-25:** Mohan Das (Venture Build Director and CPO) is the BNCS Product Authority and approver of record. **Every other CFG item is an immediate implementation direction, pending BNCS confirmation of configuration v1.3.** CFG-06/CFG-11 need a proposal from Adrika and Alok and then BNCS approval. CFG-04 needs the approved D-02/CRQ-001 record. |
| **Versions** | Implemented as rules `v2.2-rules-r2-proposed` and contract `0.4.0-proposed`. The approved contract and rules versions are set only after BNCS closes the configuration; they are not chosen here. |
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

## 2. How the matching code implements each item

"Implemented" means done in Alok's code (`backend/ai_matching/`, `backend/apps/matching/`) and covered by tests. Status words: **Approved** (BNCS approved), **Direction** (immediate direction, final confirmation in v1.3), **Proposal** (needs a proposal and BNCS approval).

| Item | Status | What the code does | Code and tests | Still needed from others |
|---|---|---|---|---|
| CFG-01 Evidence | Direction | Each evidence criterion carries `verification` (`presence` by default, or `source_check`) and `declaration_permitted` (default false). Source-checked items satisfy any criterion; received-unverified items satisfy presence only; `SELF_DECLARED` only where a declaration is permitted. Missing, expired, discrepant or not-applicable evidence is `UNKNOWN`. `FAIL` only when Django sends a `reviewer_confirmed_failure` (reason + audit event ID). | `eligibility.assess_evidence`, `satisfies`; `test_eligibility.RequiredEvidenceTests` | The demand form has no `verification`/`declaration_permitted` input (Priyanka, Abhishek). No model or Reviewer action records a confirmed evidence failure yet, so Django never sends one (Vishal, Abhishek; v2.2 permissions). |
| CFG-02 Contradictions | Direction | `FAIL` only from a structured, comparable contradiction. Missing data, free text, different units or periods, non-numeric values and unrecognised codes give `UNKNOWN`; the engine never produces a Reviewer-confirmed failure. | `eligibility` module docstring and every rule; `test_engine_never_invents_a_confirmed_failure` | None |
| CFG-03 Units | **Approved** | Canonical codes `PIECE`, `KILOGRAM`, `METRIC_TONNE`, `LITRE`, `CARTON`. Spelling aliases (incl. registry `PIECES`, `KG`, `MT`) normalise to them. `BOXES`, `CONTAINERS` and anything else are unrecognised, so comparisons are `UNKNOWN`. No conversion. | `preprocessing.QUANTITY_UNIT_ALIASES`, `CANONICAL_QUANTITY_UNITS`; `test_only_cfg03_canonical_units_exist`, `test_kilogram_and_tonne_are_not_converted` | Registry `QuantityUnit` still offers `BOXES` and `CONTAINERS` (Vishal) |
| CFG-04 Categories | Direction | Unchanged: the v2.2 baseline list and the v1.4 dictionary list are both recognised and never mapped onto each other (D-23, D-27); no five-category list is used. | `preprocessing.CATEGORY_ALIASES` | Which one or two categories are active for the demo is not decided; the D-02/CRQ-001 record must be attached (Adrika, Aryan). `apps.demand` still stores v1.4 categories (D-27). |
| CFG-05 Inclusion | Direction | `prefilter_candidates()` admits only an Active supplier, a non-archived product and a supplier whose latest Review Complete assessment is `READY_FOR_MATCHING`. Others are reported as `excluded_candidates` (reason code) on the run record and counted in the audit event; they are never sent to the engine. The engine refuses (422) any candidate without a `READY_FOR_MATCHING` assessment. | `supplier_selector.prefilter_candidates`, `latest_review_complete_assessment`; `test_views.MatchingServiceTests`, `LatestAssessmentTests`, `test_cfg05_*` | **UNAPPROVED interpretation:** the registry has no "Active" supplier state, so `complete` is treated as Active, and products have no archive state (Vishal, Adrika). The DRF endpoint must load each supplier's assessments (Abhishek). |
| CFG-06 + CFG-11 Attribute dictionary | Proposal | No attribute is hard-coded. The engine compares only `spec.*` attributes a requirement configures. A draft for two demonstration product types is in [ATTRIBUTE_DICTIONARY_PROPOSAL.md](ATTRIBUTE_DICTIONARY_PROPOSAL.md), marked Proposed. | `eligibility.ATTRIBUTE_PREFIXES` | Adrika and Alok finalise the proposal; BNCS approves; Vishal adds attribute storage (D-23) |
| CFG-07 Price | Direction | Supplier minimum > buyer maximum → `FAIL`; supplier maximum ≤ buyer maximum → `PASS`; otherwise (overlap, or the deciding bound unknown) → `UNKNOWN`. Currency, price unit and price basis must match exactly. | `eligibility._commercial_fit`; `test_cfg07_price_range_against_buyer_maximum`, `test_ac17_*` | Neither `Product` nor `BuyerRequirement` has a price-unit field, so Django sends it empty and a target price is `UNKNOWN` until one is added (Vishal, Abhishek) |
| CFG-08 Capacity | Direction | Only `MONTH` capacity is compared, against the buyer quantity as one month of fulfilment. Any other or missing period → `UNKNOWN`. A delivery window shorter than one calendar month → `UNKNOWN`. No period conversion. | `eligibility._quantity_capacity`, `window_shorter_than_a_month`; `MonthlyCapacityTests` | None |
| CFG-09 Lead time | **Approved** | Compared only when both sides are in `DAYS`. Weeks or months → `UNKNOWN` with "correct to whole calendar days"; a configured lead-time criterion in another unit is refused. | `eligibility._lead_time`; `test_weeks_or_months_on_both_sides_are_unknown_not_compared`, `test_lead_time_criterion_must_be_in_days` | Registry `LeadTimeUnit` still offers `WEEKS` and `MONTHS` (Vishal) |
| CFG-10 Export and language | Direction | A mandatory `export.*`, `language.*`, `origin_country` or `supplier_country` criterion is refused (422). They may still be preferences. Rule 9 produces no mandatory finding in the MVP. | `eligibility.parse_mandatory_criteria`; `test_export_and_language_criteria_are_never_mandatory` | None |
| CFG-12 Country codes | Direction | Only ISO 3166-1 alpha-2 codes are recognised (any case). Names such as "India" and alpha-3 codes are flagged `legacy_free_text_value` for correction and never mapped. | `preprocessing.normalise_country`, `_country_field`; `test_country_codes_are_iso_alpha2_and_names_are_never_mapped` | Registry `Product.origin` defaults to "India" and demand `target_market` to "China" (Vishal) |
| D-25 | **Decided** | n/a | n/a | Aryan records it in the decision register |
| Rule 9 correction | Document fix | The engine's Rule 9 never repeated the price rule; the error is in the configuration request document. Correct wording for v1.3: "Rule 9 — Export and language: not evaluated as a mandatory criterion in the MVP (CFG-10)." | n/a | Adrika (v1.3) |
| Requirement Not Ready | Confirmed | Blocked precondition: `run_matching()` raises before any run exists; the engine answers 409. Never a failed eligibility result. | `test_not_ready_requirement_creates_no_run`, `test_ac12_*` | None |
| Contract and rules versions | Pending closure | Working versions `0.4.0-proposed` / `v2.2-rules-r2-proposed`. The approved versions are set after BNCS closes the configuration. | `core/constants.py`, `schemas/matching_request.py` | BNCS closure; Abhishek agrees the contract |
| D-21 / D-26 | Confirmed | Deterministic rules only; failed run with error reference, no results, audit event, safe message, authorised retry as a new run; no fallback or alternative engine. | `test_pipeline` (forced failure), `test_views` (failed run, audit, retry) | Vishal (`MatchRun` storage, DEP-04), Abhishek (endpoint and retry) |

## 3. For configuration v1.3 (Adrika)

Material from the C7 side that v1.3 can attach (BNCS "Additional mandatory corrections"):
- **Commit references:** PR #116 (v2.2 rules engine) and this CFG update. Aryan or the PR author supplies the merge commit hashes.
- **Current test report:** see the Week 7 entry in [alok-tiwari.md](../daily-reports/alok-tiwari.md) for the exact commands and results.
- **Technical references:** [MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) (contract, rules table, vocabulary), this file, and [ATTRIBUTE_DICTIONARY_PROPOSAL.md](ATTRIBUTE_DICTIONARY_PROPOSAL.md).
- The CFG-10/CFG-12 country-code duplication, the document date, the response deadline and the Inter 12-point black, white and grey formatting are changes to the v1.3 document itself.
