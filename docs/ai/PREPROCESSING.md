# Preprocessing and Normalisation

| | |
|---|---|
| **Status** | Implemented; updated for contract `0.3.0-proposed` (D-21). Rules are technical normalisation only, not business rules. |
| **Owner** | Alok Tiwari (C7) |
| **Code** | [`backend/ai_matching/services/preprocessing.py`](../../backend/ai_matching/services/preprocessing.py), tests in [`test_preprocessing.py`](../../backend/ai_matching/tests/test_preprocessing.py) |

## 1. Principles

1. **Unknown stays unknown.** A missing value is `None`, never zero or a default (M3-AC2). An unrecognised code becomes `None` with a quality flag. Nothing is guessed, and the v2.2 rules then report Unknown.
2. **No conversion.** Quantity units, lead-time units, currencies and price bases are never converted (v2.2 AC-16, AC-17). Category codes from different reference lists are never mapped onto each other (D-23).
3. **Flags inform; they never decide.** Quality flags feed the missing-information warnings. Results are decided only by the v2.2 rules in `services/eligibility.py`.
4. **Deterministic.** The same input always gives the same output.

## 2. Text

`normalise_text`: Unicode NFKC, control and format characters replaced by spaces, whitespace collapsed, trimmed. Lengths are bounded by the request schema, so text is rejected rather than silently truncated.

## 3. Codes

Matching is case- and separator-insensitive (`"metric tonnes"`, `"Metric-Tonnes"` and `"METRIC_TONNES"` are all the same token).

| Field | Canonical codes | Source of codes |
|---|---|---|
| Quantity unit (MOQ, capacity, requirement quantity) | `MT`, `KG`, `PIECES`, `BOXES`, `CONTAINERS`, `LITRE`, `CARTON` | `registry.QuantityUnit`, plus the v2.2 §5.1 units. The v2.2 spellings `PIECE`, `KILOGRAM` and `METRIC_TONNE` are aliases of the registry codes (same unit). `BOX` is **not** `CARTON`. |
| Lead-time unit | `DAYS`, `WEEKS`, `MONTHS` | `registry.LeadTimeUnit`. Lowercase `days` maps to `DAYS`. |
| Capacity period | `WEEK`, `MONTH`, `QUARTER`, `YEAR` | `registry.CapacityPeriod`, plus `WEEK` (v2.2 PRD-011) |
| Country (origin, supplier, market) | `IN`, `CN`, `AE` | Registry serializer (India, China) and the demand seed markets |
| Category: v2.2 list | `ENG_COMPONENT`, `INDUSTRIAL_INPUT`, `SHELF_STABLE_FOOD` | v2.2 §5.1 |
| Category: v1.4 list | `AGRI_FOOD`, `TEXTILES`, `ENGINEERING`, `ELECTRONICS`, `CHEMICALS`, `MINERALS`, `MARINE` | **Provisional.** The `apps.demand` "Field Dictionary v1.4" categories. Which list is authoritative is **D-23**. A code from one list is never treated as equal to a code from the other: category fit is then Unknown. |
| Currency | Any three-letter alphabetic code | ISO 4217 shape only |
| Price basis | Upper-case token, e.g. `FOB`, `CIF` | Compared exactly; `FOB` and `FOB_MUMBAI` are different |
| Evidence type | Upper-case token, e.g. `TEST_REPORT` | Requirement `evidence_type` / registry `document_type` |
| Evidence condition | The nine v2.2 §7 codes, in any case (e.g. `document_received_unverified`) | v2.2 §7, `apps.readiness.EvidenceCondition`. Anything else is `None` and flagged, and it can't satisfy a criterion. |
| Requirement status | Upper-case token, e.g. `READY_FOR_MATCHING` | `apps.demand.RequirementStatus` (rule 1 gate) |

`ton` is deliberately **not** mapped, because it is ambiguous between metric and short tons.

**Known cross-module mismatches this resolves:**
- Registry `Product.origin` holds free text (default `"India"`), while the demand criteria use `IN`.
- Registry `product_category` is free text, while the demand schema uses codes.
- Registry lead-time units are `DAYS`, while the demand seed uses `days`.

The lasting fix is controlled values at the source (Vishal and Adrika).

## 4. Quality flags

| Flag | Raised when |
|---|---|
| `missing_value` | A matched field is absent (category, origin, supplier country, MOQ, capacity, lead time, price range, requirement quantity) |
| `missing_unit` | A numeric value has no unit |
| `unrecognised_unit` / `unrecognised_country` / `unrecognised_category` / `unrecognised_currency` | A value is present but not a known code |
| `unrecognised_evidence_condition` | An evidence item has no v2.2 §7 condition code |
| `incomplete_range` | Only one price bound is given |
| `no_descriptive_text` | No description or specifications (candidate), or no title or specification (requirement) |

Optional requirement fields (target market, delivery country, lead time) are flagged only when present but unrecognised.

## 5. Embedding-ready records: optional module only

**Not used by MVP matching (D-21).** These records exist only for the optional semantic module, a v2.2 §3 *Could* that is out of MVP scope ([EMBEDDING_MODEL_SELECTION.md](EMBEDDING_MODEL_SELECTION.md)). The rules engine never reads them.

Template `embedding-text-v0`: labelled lines, empty fields omitted, joined by newlines.

| Record | Lines, in order |
|---|---|
| Candidate | `Product`, `Category` (code if recognised, else raw), `Description`, `Specifications`, `Supplier capability` (supplier industry description) |
| Requirement | `Requirement` (title), `Category`, `Specification` |

Numeric and commercial fields (MOQ, price, currency, capacity, lead time) are excluded. Those are matched by rules, not by semantic similarity.

`source_hash = SHA-256("embedding-text-v0\n" + text)`. It matches TD-01's `embedding_source_hash`: Vishal's stored embedding can be reused while the hash is unchanged and must be regenerated when it changes. Whitespace-only edits don't change the hash. Changing the template means bumping the version, which changes every hash.

English only; multilingual is Phase 2 (DS-11). Mandarin fields are not embedded.

## 6. Open

- The authoritative category and unit lists (D-23). When controlled values become authoritative in the backend, the alias tables should be replaced by values passed in or loaded from them.
- The readiness outcome and assessment version travel as given by the caller, for display and traceability (v2.2 §9.4). No v2.2 §9.2 rule uses the readiness outcome.
