# Structured Attribute Dictionary and Buyer-Criteria Vocabulary — Proposal (CFG-06 + CFG-11)

| | |
|---|---|
| **Status (24 Dec 2026)** | **Superseded for the BNCS submission.** The submission to BNCS is Adrika's **v0.9.2** pair, filed in `docs/source-documents/` on 30 Dec 2026: [`InChi_Attribute_Dictionary_v0.9.2_FINAL.pdf`](../source-documents/InChi_Attribute_Dictionary_v0.9.2_FINAL.pdf) (SHA-256 `f5f9d4f11fda27ca21117356265015f88c71358e66ff1de0ec5357055a5941b8`) and [`InChi_BNCS_Approval_Sheet_v0.9.2_FINAL.pdf`](../source-documents/InChi_BNCS_Approval_Sheet_v0.9.2_FINAL.pdf) (SHA-256 `cf2405d92d18abbeb72a0dbd753e20981942e9081c61e8b27629e055b2253728`). Alok's technical sign-off on those exact files, 24 Dec 2026 ([TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md](TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md)): **APPROVED WITH CONDITIONS** (technical compatibility only), checked against `main` at `c54f264`, contract `0.5.0`, rules `v2.2-rules-r3`. **BNCS has not approved v0.9.2.** Nothing below is implemented; the conditions for implementation after approval are in [HANDOVER.md](HANDOVER.md) §6. This skeleton is kept as the history of the stable IDs. |
| **Earlier status** | **Proposed — not approved.** Configuration Request v1.3 (BNCS, confirmed with comments) requires this dictionary to use stable identifiers, to cover **cumin seeds and black pepper**, and to be **submitted separately for BNCS approval before those attributes are implemented**. Nothing here is implemented in the engine or treated as approved. |
| **Scope** | Active MVP category Agriculture & Food (`AGRICULTURE_FOOD`); product types `CUMIN_SEEDS` and `BLACK_PEPPER` (both confirmed by BNCS in v1.3). Every other category is Phase 2. |
| **Authors** | **Adrika T Kumar:** business definitions, allowed values, limits, Mandatory/Preferred use and evidence expectations (NEW-32). **Alok Tiwari (C7):** stable IDs, `criterion_key` spellings, value types, operators and compatibility with [MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) §6 (this skeleton). |
| **Source** | [BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md) §1 (CFG-01 to CFG-12) and §1A (v1.3 decision); Alok's technical review of Adrika's NEW-32 Frozen Shrimp draft (11 Dec 2026), whose structural points are applied here |
| **Date** | Skeleton revised 14 December 2026 for the v1.3 product types |

## 1. Rules for this dictionary

1. **Stable IDs.** Each attribute has an ID `AGF-A-###` and each buyer criterion that uses it an ID `AGF-C-###`. IDs are never reused or renumbered; a withdrawn row is marked Withdrawn, not deleted.
2. **One engine key per attribute.** The engine compares product attributes only as `spec.<name>` keys in `declared_attributes`. The key is part of the approved row and must not change after approval.
3. **No duplicates of built-in fields.** These are already standard fields with their own v2.2 rules and are **not** dictionary attributes:
   - category (rule 2);
   - quantity and unit (CFG-03);
   - monthly capacity (CFG-08);
   - MOQ;
   - lead time in days (CFG-09);
   - price range with currency, price unit and basis (CFG-07);
   - country of origin (CFG-12);
   - evidence with its assurance level (CFG-01).
4. **One unit per attribute.** No conversion is performed, so a buyer and a supplier using different units always give Unknown. Percent and other non-quantity units are outside CFG-03; each one needs a single agreed unit token (Q3).
5. **Controlled values are single codes**, e.g. `WHOLE`, `GROUND`. A range or band of grades is a list of codes, not a numeric range.
6. **Mandatory or Preferred is set per buyer requirement**, not on the attribute. Export-market and language attributes are excluded (CFG-10).
7. **Not implemented before approval.** After BNCS approval, the approved keys and values are enforced where criteria are entered (demand form and API: Priyanka, Abhishek) and where attributes are stored (Vishal, D-23). The engine needs no change to compare them.

## 2. Comparison vocabulary (implemented, contract `0.4.0`)

This says how a configured attribute is compared. It is technical, not business policy.

| Value type | Operators | Requirement `value` | Supplier `declared_attributes` value | Outcome (CFG-02) |
|---|---|---|---|---|
| Controlled code | `equals`, `not_equals`, `in` | `{"value": "WHOLE"}` or `{"value": ["WHOLE", "GROUND"]}` | `"WHOLE"` | Case- and separator-insensitive. Different code → `FAIL`. Missing → `UNKNOWN`. |
| Number with unit | `equals`, `lte`, `gte` | `{"value": 12, "unit": "PERCENT"}` | `{"value": 10, "unit": "PERCENT"}` | Units must be identical; no conversion. Different or missing unit → `UNKNOWN`. |
| Number range | `between` | `{"value": [lo, hi], "unit": "…"}` | `{"value": n, "unit": "…"}` | Non-numeric → `UNKNOWN`. |
| Boolean | `equals` | `{"value": true}` | `true` | Missing → `UNKNOWN`. |

## 3. Attribute skeleton for cumin seeds and black pepper

**Every row is Proposed.**
- The product-type codes are BNCS-confirmed (v1.3).
- The other rows are **candidate attributes**, offered only to show the structure. Adrika confirms, renames or removes each one from the BNCS-approved field dictionaries. **Allowed values and limits are deliberately not set.**

| ID | `criterion_key` | Attribute | Applies to | Value type | Unit | Allowed values / limits | Status |
|---|---|---|---|---|---|---|---|
| AGF-A-001 | `spec.product_type` | Product type | Both | Controlled code | — | `CUMIN_SEEDS`, `BLACK_PEPPER` (**BNCS-confirmed codes, v1.3**) | Proposed as an attribute |
| AGF-A-002 | `spec.product_form` | Form supplied | Both | Controlled code | — | To be set by Adrika | Proposed — candidate |
| AGF-A-003 | `spec.grade` | Trade or quality grade | Both | Controlled code | — | Approved grade vocabulary required; no bands invented | Proposed — candidate |
| AGF-A-004 | `spec.moisture` | Moisture content | Both | Number with unit | One token, to agree (Q3) | Limit to be set by Adrika | Proposed — candidate |
| AGF-A-005 | `spec.extraneous_matter` | Extraneous matter | Both | Number with unit | One token, to agree (Q3) | Limit to be set by Adrika | Proposed — candidate |
| AGF-A-006 | `spec.packaging_type` | Packaging type | Both | Controlled code | — | Vocabulary to be set by Adrika | Proposed — candidate |

Buyer criteria reference these rows. An example of the shape:

| ID | Attribute | Operator | Example requirement `value` | Mandatory / Preferred |
|---|---|---|---|---|
| AGF-C-001 | AGF-A-001 | `equals` | `{"value": "CUMIN_SEEDS"}` | Set per requirement |

## 4. Questions to settle before submission to BNCS

| # | Question | Owner |
|---|---|---|
| Q1 | Which candidate attributes (AGF-A-002 to AGF-A-006) stay, and what does each mean for cumin seeds and for black pepper? | Adrika |
| Q2 | Allowed values for each code attribute (form, grade, packaging) and limits for each numeric attribute | Adrika, BNCS approval |
| Q3 | Unit tokens for non-quantity measures (e.g. percent): CFG-03 lists quantity units only | Adrika, BNCS approval |
| Q4 | Evidence types per product type, each with its assurance level (presence or source check) and whether a self-declaration is allowed (CFG-01; v1.3 makes an undefined level incomplete) | Adrika |
| Q5 | Is the product type a dictionary attribute (AGF-A-001) or a registry field? | Adrika, Vishal |
| Q6 | Where are declared attributes stored and entered? | Vishal (storage, D-23); Priyanka and Abhishek (entry) |
