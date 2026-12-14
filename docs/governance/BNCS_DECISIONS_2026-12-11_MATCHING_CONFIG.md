# BNCS directions on matching configuration — recorded 11 December 2026

> **Followed on 14 December 2026** by the [BNCS confirmation of v1.3](BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md), which is "confirmed with comments" (Mohan Das). CFG-04 is decided: Agriculture & Food (`AGRICULTURE_FOOD`) is the only active category, with cumin seeds and black pepper; no second category in the MVP. The §4 team readings are confirmed, with two amendments. An evidence criterion that does not state its assurance level now blocks Ready for Matching (it no longer means "source check only"). Complete is treated as Active through a versioned mapping, for the MVP only. CFG-05 now uses the latest Review Complete assessment **linked to the candidate product**. Inactive categories are excluded, not failed. Configuration closes once BNCS approves the cumin seeds and black pepper dictionary. The rest of this record stands.

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Recorded on** | 11 December 2026 (Week 7) |
| **Source** | BNCS's written response to the draft *BNCS Configuration Request – Rules-Based Matching Engine (Baseline v2.2)*, v1.2 of 4 December 2026. Reproduced word for word in §1. The draft itself is not final and is not stored in the repository. |
| **Approver of record** | **Mohan Das, Venture Build Director and Chief Product Officer** (D-25, decided in this message). The message does not name its sender, so the directions are recorded as "BNCS · recorded 11 Dec 2026". |
| **Standing** | Issued by BNCS "immediately so the team does not remain blocked". **They apply now.** Configuration is **closed** only when BNCS gives final confirmation of v1.3 of the document. |
| **Amends** | The [8 December record](BNCS_DECISIONS_2026-12-08_MATCHING.md): who may record a failure (D-04), candidate inclusion and attributes (D-29), and D-25. Everything else in that record stands. |
| **Registered in** | [REGISTERS §1.1](REGISTERS.md#11-business-decisions) and [§1.1a](REGISTERS.md#11a-matching-configuration-directions-cfg), [MVP_FEATURES §12](../MVP_FEATURES.md#12-open-decisions), [ISSUES.md](../../ISSUES.md) (NEW-04, NEW-28, NEW-30, NEW-31, NEW-32) |

## 1. Message as received

> Good morning Aryan. First of all, apologies for the delay. Kindly reflect my apologies to the team as well.
>
> The document contains several implementation errors.
> Also, the directions below are issued immediately so the team does not remain blocked while Aadrika prepares v1.3.
>
> - CFG-01: Amend the evidence logic. Self-Declared evidence may pass only where the buyer criterion explicitly permits a declaration. Unverified documents may satisfy a presence-only requirement but cannot satisfy a source-check requirement. Missing, expired or discrepant mandatory evidence remains Unknown unless an authorised Reviewer records an objective confirmed failure with a reason and audit event.
>
> - CFG-02: Structured and comparable contradictions may automatically produce Fail. Missing data, free text, incompatible units and non-comparable values remain Unknown. They must not be converted into Reviewer-confirmed failures merely because the engine cannot interpret them.
>
> - CFG-03: Approved. Use PIECE, KILOGRAM, METRIC_TONNE, LITRE and CARTON as the canonical unit codes. Spelling aliases may be normalised to these codes. No unit or quantity conversion is approved.
>
> - CFG-04: The document must attach the approved D-02/CRQ-001 record before claiming that five categories replaced the Baseline v2.2 categories. Until that evidence is attached, the existing baseline categories govern. Only one or two approved categories should be active for the MVP demonstration; the rest may remain Phase 2.
>
> - CFG-05: Only Active suppliers, non-archived products and the latest Review Complete assessment with a READY_FOR_MATCHING outcome may enter a match run. Other candidates must be recorded in a prefilter or batch audit report as not included. They must not receive an eligibility result.
>
> - CFG-06 and CFG-11: Merge these into one configuration item. Aadrika and Alok are to propose the complete structured attribute dictionary and buyer-criteria vocabulary for one or two demonstration product types. BNCS will approve the proposed dictionary; the interns must not implement unspecified attributes.
>
> - CFG-07: Do not use only the supplier’s lowest price to generate a Pass. If the supplier’s minimum exceeds the buyer’s maximum, the result is Fail. If the supplier’s maximum is within the buyer’s maximum, the result is Pass. If the ranges overlap, the result is Unknown. Currency, unit and price basis must match exactly.
>
> - CFG-08: Capacity period cannot be ignored. For the MVP demonstration, capacity should be standardised to monthly capacity and buyer quantity should represent one-month fulfilment. Where periods are incompatible or the fulfilment window is shorter, the result is Unknown.
>
> - CFG-09: Approved. Lead time must be recorded and compared in whole calendar days only. Weeks or months must be corrected by the user and must not be automatically converted.
>
> - CFG-10: No export-market or language criterion is mandatory for the MVP. If these are introduced later, country codes and language codes must be maintained as separate controlled values.
>
> - CFG-12: Use ISO 3166-1 alpha-2 country codes. IN is the pilot supplier-origin code and CN is the buyer-destination code. Legacy free-text values must be flagged for correction and must not be silently mapped.
>
> - D-25: Mohan Das, Venture Build Director and Chief Product Officer, is the BNCS Product Authority and approver of record. The technical mentor’s role remains advisory.
>
> Additional mandatory corrections:
>
> - Correct Rule 9. The current Export and Language row incorrectly repeats the commercial price rule.
> - Keep Requirement Not Ready as a blocked precondition with no match run; do not record it as a failed eligibility result.
> - Combine CFG-06 with CFG-11 and remove the country-code duplication between CFG-10 and CFG-12.
> - Attach the PR #116 commit reference, current test report and the technical-reference documents listed in Section 7.
> - Replace matching contract version “0.3.0-proposed” with the approved version after configuration is closed and increment the rules version.
> - Update the document date and response deadline.
> - Reformat the document using Inter, 12-point body text and the approved black, white and grey format.
>
> The team may continue immediately with the already confirmed D-21 and D-26 work, including deterministic matching, failed-run persistence, audit-event creation, safe failure messaging and authorised retry. No AI fallback, alternative engine or simplified-rules fallback is permitted.
>
> Please issue v1.3 incorporating these decisions for final confirmation. This should be a correction and consolidation exercise, not another broad round of open questions.

## 2. What changes against the existing record

| Item | Before | Now | Register |
|---|---|---|---|
| Automatic Fail | 8 Dec record: a confirmed failure is recorded **only** by an authorised Reviewer, so the engine's own `FAIL` was logged as a defect (NEW-28) | **The engine may return Fail** when the data is structured, comparable and contradicts the requirement. The Reviewer-confirmed failure applies to missing, expired or discrepant **mandatory evidence**. It must not be used for values the engine cannot interpret. | D-04, CFG-01, CFG-02 |
| Pilot categories | D-02 "Decided (final)": five shortlist categories replace the v2.2 §5.1 codes | **Record supplied the same day.** BNCS approved the five categories and their products on 19 Nov 2026; the [approved shortlist](../source-documents/InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf) is on file and goes with v1.3. D-02 stands. One or two approved categories are active in the demonstration; BNCS still has to name them. | D-02, CRQ-001, CFG-04 |
| Candidate inclusion | Open (D-29) | **Decided:** Active supplier, non-archived product, latest Review Complete assessment with `READY_FOR_MATCHING`. Others are reported as not included, with no eligibility result. | D-29, CFG-05 |
| Technical attributes | Open (D-29), BNCS to supply | **Adrika and Alok propose** the dictionary and buyer-criteria vocabulary for one or two product types; **BNCS approves**. Nothing unspecified is implemented. | D-29, CFG-06 (merged with CFG-11) |
| Units, lead time, countries | Open under D-23 / D-27 | **Decided** for matching: five v2.2 unit codes, whole calendar days, ISO 3166-1 alpha-2 codes. No conversion, no silent mapping. | D-23 (part), CFG-03, CFG-09, CFG-12 |
| Price and capacity comparison | Team interpretation, awaiting confirmation | **Decided, and different from what is built** | CFG-07, CFG-08 |
| Approver of record | Open | **Mohan Das**, VBD and CPO. The technical mentor advises. | D-25 |

D-05, D-21, D-26 and D-28 are unchanged. The message again rules out an AI fallback, an alternative engine and a simplified-rules fallback.

## 3. Verification against the code (11 Dec 2026, `origin/main` at `6a90a94`)

Checked by reading the source. Line numbers may move.

| Direction | What the merged code does | Verdict |
|---|---|---|
| CFG-01 evidence | `assess_evidence()` passes any recorded item in five "usable" conditions, including `SELF_DECLARED` and both `*_RECEIVED_UNVERIFIED` conditions. The evidence criterion holds only a type and a mandatory/preferred flag, so a buyer cannot say whether a declaration, presence or a source check is needed. Missing, expired and discrepant evidence is Unknown. There is no Reviewer-confirmed failure input. | **Gap:** NEW-30 (logic), NEW-28 (Reviewer input) |
| CFG-02 automatic Fail | `eligibility.py` returns `FAIL` only for comparable contradictions. Missing data, free text and unit mismatches return `UNKNOWN`. | **Met.** NEW-28 re-scoped |
| CFG-03 units | Engine codes are `MT`, `KG`, `PIECES`, `BOXES`, `CONTAINERS`, `LITRE`, `CARTON`. `registry.QuantityUnit` has `MT`, `KG`, `PIECES`, `BOXES`, `CONTAINERS`. `demand` normalises to the same older codes and leaves others as free text. No conversion anywhere. | **Gap:** NEW-30, NEW-04 |
| CFG-04 categories | The engine accepts the three v2.2 codes and seven v1.4 categories. `demand` offers the seven v1.4 categories; `registry` stores free text. No list restricts the demonstration to one or two categories. | **Gap:** NEW-04, to the five categories approved under D-02 |
| CFG-05 inclusion | `supplier_selector.py` filters nothing. The readiness outcome is passed through and does not affect the run. There is no "not included" report. The supplier status is `complete`, not Active, and `registry.Product` has no status, so a product cannot be archived. | **Gap:** NEW-31 |
| CFG-06 dictionary | None exists. Any `spec.*` key is accepted, and `declared_attributes` is always sent empty. | **Waiting** for the proposal: NEW-32, ISSUE-046 |
| CFG-07 price | `_commercial_fit()` compares only `price_min` (or `price_max` when it is missing) with the buyer's maximum, so an overlapping range **passes**. Currency and basis must match. **No price unit is stored** on products or requirements, so "unit must match exactly" cannot be checked. | **Gap:** NEW-30, NEW-04 |
| CFG-08 capacity | `_quantity_capacity()` shows the capacity period but does not compare it. A yearly capacity can pass against a one-month quantity. | **Gap:** NEW-30 |
| CFG-09 lead time | Days, weeks and months are all accepted; matching weeks or months are compared. Nothing is converted. | **Gap:** NEW-30, NEW-04 |
| CFG-10 export, language | Evaluated only when the buyer configures them. | **Met** |
| CFG-12 countries | Free text is silently mapped in two places: the engine's `COUNTRY_ALIASES` (`INDIA` → `IN`, `CHINA` → `CN`) and the registry serializer. `Product.origin` defaults to `"India"` and `target_market` to `"China"`. | **Gap:** NEW-30, NEW-04, ISSUE-030 |
| Requirement Not Ready | `matching_service.py` refuses before a run is created, and the engine returns `requirement_not_ready`. Neither produces an eligibility result. | **Met** in code; the v1.2 table needs correcting (NEW-32) |
| D-26 failure handling | The engine returns an error reference and no partial results, and the Django service prepares the failed run and audit event. No run model, API or authorised retry exists. | **Partly met:** DEP-04, IF-08. BNCS confirmed that this work may continue now. |

## 4. How the team reads the directions

These follow from the wording and choose Unknown over a guess. They are **coordinator readings, not BNCS decisions**. v1.3 should state them so that BNCS confirms them with the rest.

| Case | Reading |
|---|---|
| CFG-01: a buyer evidence criterion does not say what it accepts | Self-Declared and unverified evidence give Unknown. Only source-checked evidence passes. |
| CFG-07: only one supplier price is recorded | Minimum only: Fail if it exceeds the buyer's maximum, otherwise Unknown. Maximum only: Pass if it is within the buyer's maximum, otherwise Unknown. |
| CFG-08: capacity is recorded per week, quarter or year, or has no period | Unknown. The user corrects it to a monthly figure; the system does not convert it. |
| CFG-05: "Active" supplier | The current `complete` status, until D-27 settles the name (DS-23 item 1). |

## 5. Actions

| # | Action | Owner | Tracked in |
|---|---|---|---|
| 1 | Record the directions and update the registers, MVP_FEATURES, ARCHITECTURE, AGENTS, README and ISSUES | Aryan | PR #124 |
| 2 | **Done 11 Dec for the record:** approved shortlist (19 Nov 2026) filed. Still to do: attach it to v1.3 and get BNCS to name the one or two active categories. | Aryan | NEW-03 |
| 3 | Issue v1.3 with every correction in §1, using the evidence in §6 | Adrika, reviewed by Alok and Aryan | NEW-32 |
| 4 | Propose the attribute dictionary and buyer-criteria vocabulary for one or two product types | Adrika and Alok | NEW-32, ISSUE-046 |
| 5 | Change the engine rules for CFG-01, 03, 07, 08, 09 and 12; increment the rules version | Alok | NEW-30 |
| 6 | Build the candidate prefilter and the "not included" report | Alok, with Vishal and Abhishek | NEW-31 |
| 7 | Align stored units, lead time, countries and price unit; flag legacy values | Vishal, with Abhishek and Priyanka | NEW-04, ISSUE-030 |
| 8 | Continue D-21/D-26 work: run storage, failed runs, audit events, safe message, authorised retry | Vishal, Abhishek, Alok, Priyanka | DEP-04, IF-08 |
| 9 | Replace `0.3.0-proposed` with the approved contract version once BNCS confirms v1.3 | Alok, Abhishek | NEW-30, IF-05 |

## 6. Evidence for v1.3

BNCS asked for the PR #116 commit reference, a current test report and the Section 7 documents.

- **PR #116:** merged to `main` on 8 Dec 2026 as `f667471ab34f2330e49034c00c1fc5a0d7f64444`; branch head `7972983aa155b39af28670655b74bedc0ad52508`.
- **Statements in v1.2 that are out of date:** it says PR #116 is "open, not yet merged" and that `main` still refuses match requests with HTTP 503. Both stopped being true on 8 Dec.
- **Section 7 documents, all on `main`:** [MATCHING_CONTRACT](../ai/MATCHING_CONTRACT.md), [PREPROCESSING](../ai/PREPROCESSING.md), [EVALUATION_AND_FALLBACK_DESIGN](../ai/EVALUATION_AND_FALLBACK_DESIGN.md), [ARCHITECTURE §6](../ARCHITECTURE.md). They describe the rules **before** these directions (`v2.2-rules-r1`).
- **Test report, 11 Dec 2026**, run locally on SQLite with the backend code of `main` at `6a90a94`:

| Command | Result |
|---|---|
| `python -m pytest --ds=config.settings apps` | 263 passed, 1 skipped |
| `python -m pytest ai_matching` | 164 passed, 2 skipped |
| `python manage.py makemigrations --check --dry-run` | No changes detected |

The scheduled CI and security workflows on `main` passed on 10 Dec 2026. Not run locally: PostgreSQL-only behaviour, Docker Compose, Playwright and the frontend tests.

These tests prove the rules as built, not the new directions. Several expected results will change under NEW-30.
