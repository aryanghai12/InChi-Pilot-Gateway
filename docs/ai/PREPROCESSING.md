# Preprocessing and Normalisation

| | |
|---|---|
| **Status** | Implemented; updated for contract `0.4.0-proposed` and the BNCS CFG directions ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md)): units per CFG-03 (approved), countries per CFG-12. |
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
| Quantity unit (MOQ, capacity, requirement quantity, price unit) | `PIECE`, `KILOGRAM`, `METRIC_TONNE`, `LITRE`, `CARTON` | **CFG-03 (approved).** Spelling aliases map onto them, including the registry codes `PIECES`, `KG` and `MT`. `BOXES`, `CONTAINERS` and any other unit are unrecognised (`BOX` is **not** `CARTON`). No conversion. |
| Lead-time unit | `DAYS`, `WEEKS`, `MONTHS` recognised; **only `DAYS` is compared** | `registry.LeadTimeUnit`. Lowercase `days` maps to `DAYS`. CFG-09 (approved): weeks and months are corrected by the user, never converted. |
| Capacity period | `WEEK`, `MONTH`, `QUARTER`, `YEAR` recognised; **only `MONTH` is compared** | `registry.CapacityPeriod`, plus `WEEK` (v2.2 PRD-011). CFG-08: no period conversion. |
| Country (origin, supplier, market) | Any ISO 3166-1 alpha-2 code (`IN` pilot supplier origin, `CN` buyer destination) | **CFG-12.** Names ("India") and alpha-3 codes are flagged `legacy_free_text_value` for correction and **never mapped**. |
| Category: v2.2 list | `ENG_COMPONENT`, `INDUSTRIAL_INPUT`, `SHELF_STABLE_FOOD` | v2.2 §5.1 |
| Category: v1.4 list | `AGRICULTURE_FOOD`, `TEXTILES`, `ENGINEERING`, `ELECTRONICS`, `CHEMICALS`, `MINERALS`, `MARINE` | The `apps.demand` "Field Dictionary v1.4" categories. **Configuration v1.3: `AGRICULTURE_FOOD` (also spelt "Agriculture & Food", "Agriculture and Food", `AGRI_FOOD`) is the only active MVP category.** Every other recognised code, in either list, is Phase 2: such a requirement is blocked and such a candidate is reported as not included. A code from one list is never treated as equal to a code from the other. |
| Currency | Any three-letter alphabetic code | ISO 4217 shape only |
| Price basis | Upper-case token, e.g. `FOB`, `CIF` | Compared exactly; `FOB` and `FOB_MUMBAI` are different |
| Evidence type | Upper-case token, e.g. `TEST_REPORT` | Requirement `evidence_type` / registry `document_type` |
| Evidence condition | The nine v2.2 §7 codes, in any case (e.g. `document_received_unverified`) | v2.2 §7, `apps.readiness.EvidenceCondition`. Anything else is `None` and flagged, and it can't satisfy a criterion. |
| Requirement status | Upper-case token, e.g. `READY_FOR_MATCHING` | `apps.demand.RequirementStatus` (rule 1 gate) |

`ton` is deliberately **not** mapped, because it is ambiguous between metric and short tons.

**Known cross-module mismatches:**
- Registry `Product.origin` defaults to free text `"India"` and demand `target_market` to `"China"`. Under CFG-12 these are flagged for correction, not mapped; the source defaults need changing (Vishal).
- Registry `QuantityUnit` still offers `BOXES` and `CONTAINERS`, and `LeadTimeUnit` offers `WEEKS` and `MONTHS`; under CFG-03 and CFG-09 comparisons with them are Unknown.
- Registry `product_category` is free text, while the demand schema uses codes.
- Registry lead-time units are `DAYS`, while the demand seed uses `days` (case only; handled).

The lasting fix is controlled values at the source (Vishal and Adrika).

## 4. Quality flags

| Flag | Raised when |
|---|---|
| `missing_value` | A matched field is absent (category, MOQ, capacity, lead time, price range, requirement quantity) |
| `missing_unit` | A numeric value has no unit |
| `unrecognised_unit` / `unrecognised_category` / `unrecognised_currency` | A value is present but not a known code |
| `legacy_free_text_value` | A country field (origin, supplier country, target market) is not an ISO 3166-1 alpha-2 code; correct it at the source (CFG-12) |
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

- The authoritative category list (D-23, CFG-04). Units are settled by CFG-03. When controlled values become authoritative in the backend, the alias tables should be replaced by values passed in or loaded from them.
- The readiness outcome and assessment version travel for display and traceability (v2.2 §9.4). No v2.2 §9.2 rule uses them, but under CFG-05 the outcome must be `READY_FOR_MATCHING` for a candidate to enter a run at all (Django prefilters; the engine refuses anything else).
