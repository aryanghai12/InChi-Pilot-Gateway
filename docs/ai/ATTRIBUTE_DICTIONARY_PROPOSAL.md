# Structured Attribute Dictionary and Buyer-Criteria Vocabulary — Proposal (CFG-06 + CFG-11)

| | |
|---|---|
| **Status** | **Proposed — not approved.** BNCS merged CFG-06 and CFG-11 into one item and asked Adrika and Alok to propose the dictionary for one or two demonstration product types; BNCS approves it. Nothing here may be treated as approved, and no attribute below is hard-coded in the engine. |
| **Authors** | Alok Tiwari (C7): the comparison vocabulary (§2) and the draft rows (§3), taken only from the Baseline v2.2 §11 worked examples. **Adrika T Kumar** owns the field meanings and completes or corrects §3 from the BNCS-approved field dictionaries before it goes to BNCS. |
| **Source** | [BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md) (CFG-06, CFG-11, CFG-03, CFG-10); Baseline v2.2 §11.1 Example A and §11.2 Example B |
| **Date** | Drafted 11 December 2026 |

## 1. How the engine uses a dictionary

- A buyer requirement configures mandatory criteria and preferences by `criterion_key`. A supplier product declares values in `declared_attributes` under the same key.
- The engine compares a configured `spec.<name>` key only. It has no list of attribute names, so **an attribute that BNCS has not approved is never evaluated unless someone configures it**. The approved dictionary will be enforced where criteria are entered (demand form and API, Priyanka and Abhishek) and where attributes are stored (Vishal, D-23).
- Export-market and language attributes are **not** in this dictionary: CFG-10 makes none of them mandatory in the MVP.

## 2. Comparison vocabulary (implemented, contract `0.4.0-proposed`)

This says how a configured attribute is compared. It is technical, not business policy.

| Value type | Operators | Requirement `value` | Supplier `declared_attributes` value | Outcome rules (CFG-02) |
|---|---|---|---|---|
| Text code | `equals`, `not_equals`, `in` | `{"value": "SS316"}` or `{"value": ["SS304", "SS316"]}` | `"SS316"` | Case- and separator-insensitive. Different code → `FAIL`. Missing → `UNKNOWN`. |
| Number with unit | `equals`, `lte`, `gte` | `{"value": 40, "unit": "MM"}` | `{"value": 40, "unit": "MM"}` | Units must be identical; no conversion. Different or missing unit → `UNKNOWN`. |
| Number range | `between` | `{"value": [14, 16]}` (optionally `"unit"`) | `15` | Non-numeric → `UNKNOWN`. |
| Boolean | `equals` | `{"value": true}` | `true` | Missing → `UNKNOWN`. |

## 3. Draft rows for two demonstration product types

Only attributes that appear in the Baseline v2.2 worked examples are listed. Adrika adds or removes rows from the approved field dictionaries. **Every row is Proposed.**

| Product type (category) | `criterion_key` | Meaning | Value type | Unit | Typical use | Source | Status |
|---|---|---|---|---|---|---|---|
| Stainless steel valve body (`ENG_COMPONENT`) | `spec.material_grade` | Material grade of the body | Text code | — | Mandatory | v2.2 §11.1 Example A ("required material grade") | Proposed |
| Stainless steel valve body (`ENG_COMPONENT`) | `spec.bore_diameter` | Nominal bore diameter | Number with unit | `MM` (synthetic) | Mandatory | v2.2 §11.1 Example A ("dimensions"); the attribute and unit are a synthetic illustration | Proposed |
| Shelf-stable mango pulp (`SHELF_STABLE_FOOD`) | `spec.brix` | Soluble solids (degrees Brix) | Number range | — | Mandatory | v2.2 §11.2 Example B ("specified Brix range") | Proposed |

The `criterion_key` names are proposed spellings used in the engine's synthetic tests; they are not taken from a BNCS document.

Built-in fields that every product type already uses (not part of this dictionary, because the v2.2 rules read them directly): category, quantity and unit (CFG-03), monthly capacity (CFG-08), MOQ, lead time in days (CFG-09), price range with currency, price unit and basis (CFG-07), and evidence with its verification level (CFG-01).

## 4. Questions to settle before this goes to BNCS

| # | Question | Owner |
|---|---|---|
| Q1 | Are these the one or two demonstration product types, and do they sit in the categories BNCS activates under CFG-04? | Adrika, with Aryan (D-02/CRQ-001) |
| Q2 | What allowed values does `spec.material_grade` take, and in which unit list does `MM` sit (CFG-03 covers quantity units only)? | Adrika |
| Q3 | Which evidence types apply to each product type, and is each one presence-only or source-check, with or without a permitted declaration (CFG-01)? | Adrika |
| Q4 | Where are declared attributes stored and entered? | Vishal (storage, D-23); Priyanka and Abhishek (entry) |
