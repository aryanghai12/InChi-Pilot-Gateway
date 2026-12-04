# Django ↔ Matching Engine Contract

| | |
|---|---|
| **Contract version** | `0.3.0-proposed` (change log in §8) |
| **Rules version** | `v2.2-rules-r1`: the Baseline v2.2 deterministic rules (§6) |
| **Status** | **Proposed.** Abhishek (C5, orchestration and API) and Vishal (C6, data fields) need to review it before it is treated as agreed. Aryan records it in the interface register once agreed. |
| **Decisions** | **D-21** (30 Nov 2026): the MVP engine **is** the v2.2 deterministic rules engine. **D-26**: if rule evaluation can't be completed, the run fails with an error reference and no results. **D-04 / D-05** were decided by v2.2 §9: a fixed rule sequence, and no weights. |
| **Owner** | Alok Tiwari (C7) |
| **Code** | Engine: [`backend/ai_matching/schemas/`](../../backend/ai_matching/schemas/). Django: [`backend/apps/matching/schemas/`](../../backend/apps/matching/schemas/). [`apps/matching/tests/test_contract.py`](../../backend/apps/matching/tests/test_contract.py) checks that they agree, including a round trip through the real engine. |
| **Requirements** | Baseline v2.2 §9.1–§9.4, §11, AC-12 to AC-18, AC-23; MVP_FEATURES M6 |

## 1. Boundary

- **Django** collects the data, decides permissions and readiness, and stores results. The engine never reads or writes the database.
- **Django sends one self-contained request:** a requirement version, its configured criteria and preferences, the full candidate pool with the input version of every candidate, the rules version it expects, and the evaluation date.
- **The engine returns either a complete result or an error envelope** with an error reference. A partial result is never returned, so none can be stored (D-26).
- **No semantic model, embedding, weight, score, rank or percentage** takes part in matching (D-05, D-21).

```
Django (apps/matching)                                         FastAPI engine (ai_matching)
matching_service.run_matching
  ├─ requirement gate (Ready for Matching, no blockers) — else no run (AC-12)
  ├─ request_builder.requirement_payload_from_model (BuyerRequirement, read-only)
  ├─ supplier_selector.build_candidate_payloads   (Products from C6's query, input versions)
  ├─ request_builder.build_matching_request
  ├─ ai_engine_client.match ──────── POST /match ───────────► gate → prepare → rules 2–9 → §9.3 result
  │                          ◄── 200 MatchResponse | error ──┘   → preferences (ELIGIBLE only) → explanation
  └─ result_handler.persist_outcome (persister from C6 + audit event, one transaction)
```

## 2. Endpoints

| Method and path | Purpose | Success | Failure |
|---|---|---|---|
| `GET /health` | Liveness, contract and rules versions, `engine`, `semantic_required: false`. It also reports the real state of the optional semantic module: `embedding_provider`, `embedding_model_configured`, and `semantic_library_available`, which checks whether `sentence-transformers` is actually installed. Nothing is loaded by this call. | 200 | n/a |
| `POST /match` | Evaluate one requirement version against its candidates | 200 `MatchResponse` | Error envelope (§5) |

**Headers:** `Content-Type: application/json`. `X-Correlation-ID` is optional: letters, digits and `-_.`, at most 100 characters. It is echoed back in errors.

There is no service-to-service authentication (O-3).

## 3. Request: `MatchRequest`

Unknown fields are rejected at every level. Decimals travel as strings or numbers. `null` means **unknown**, never zero (M3-AC2).

| Field | Type | Notes |
|---|---|---|
| `contract_version` | string | Must equal `0.3.0-proposed` |
| `rules_version` | string | Must equal the engine's `RULES_VERSION` (`v2.2-rules-r1`), otherwise 422. Django stores it on every run, including failed ones (AC-18, D-26). |
| `evaluation_date` | ISO date | Evidence expiry is judged against this date, so a run can be reproduced exactly |
| `correlation_id` | string ≤ 100 | Optional |
| `requirement` | `BuyerRequirementInput` | See below |
| `candidates` | list of `SupplierCandidateInput`, ≤ 1000 | `candidate_id` must be unique. An empty list is valid. |

### `BuyerRequirementInput`

Mapped from `apps.demand.models.BuyerRequirement` by `requirement_payload_from_model`:

| Field | Source | Used by |
|---|---|---|
| `requirement_id`, `requirement_version` | `id`, `version` | Traceability |
| `requirement_status` | `requirement_status` | Rule 1 gate: must be `ready_for_matching` |
| `product_category` | `product_category` | Rule 2. Required, and must be a recognised code. |
| `specification_text` | `product_specifications` (≤ 5000) | Rule 3, when no `spec.*` attributes are configured |
| `quantity_value`, `quantity_unit` | same names | Rules 4 and 5. The quantity is required. |
| `required_lead_time_value`, `required_lead_time_unit` | same names | Rule 6, applied only when a value is set |
| `target_price_max`, `currency_code`, `price_basis` | same names | Rule 8, applied only when `target_price_max` is set. `target_price_min` is carried but not used. |
| `title`, `target_market` | `requirement_title`, `target_market` | Display and normalisation only |
| `mandatory_criteria[]` | `mandatory_criteria` | Structured entries `{criterion_key, operator, value}` pass through. Free-text entries become `manual_review`. |
| `preference_criteria[]` | `preferred_criteria` | Structured `{preference_key, value: {operator, …}}` entries pass through. Free text becomes `{text}`. |
| `evidence_criteria[]` | `required_evidence` | `{evidence_type, classification}`. `is_mandatory: false` becomes `preferred`. |

### `SupplierCandidateInput`

One product with its supplier (v2.2 §2.2):

- **Identity and input versions:** `candidate_id` (the product ID), `supplier_id`, `supplier_version`, `product_version`, `assessment_id`, `assessment_version` and `readiness_outcome`. Each is null when not supplied.
- **Product attributes:**
  - `supplier_name`, `supplier_country`, `supplier_industry_description`;
  - `product_name`, `product_category`, `description`, `specifications`, `origin`;
  - the MOQ, capacity (with period) and lead-time values with their units;
  - `price_min`, `price_max`, `currency`, `price_basis`.
- **`declared_attributes`:** a bounded JSON object of declared `spec.*`, `export.*` and `language.*` attributes. Each value is a scalar or `{value, unit}`. The registry has no attribute store yet, so Django sends `{}` (O-1).
- **`evidence[]`:** `{evidence_type, condition, expiry_date}`. `condition` is a v2.2 §7 code. Django maps registry evidence as follows:
  - a `presence_status` of `not_provided` becomes `NOT_PROVIDED`;
  - a `review_status` that is already a v2.2 code passes through;
  - anything else becomes `DOCUMENT_RECEIVED_UNVERIFIED` (AC-05).

**Bounds:**
- Short text ≤ 255, long text ≤ 5000, codes ≤ 100.
- ≤ 50 criteria per list and ≤ 50 evidence items per candidate.
- Each criterion value, preference value and `declared_attributes` object is ≤ 4000 characters when serialised, and nested ≤ 4 levels deep.
- Django caps free-text criterion text at 500 characters.

## 4. Success response: `MatchResponse` (HTTP 200)

| Field | Notes |
|---|---|
| `contract_version`, `status` | `status` is always `completed` on 200 |
| `engine` | Always `deterministic_rules`. Django rejects anything else, so no alternative engine's output can be stored (D-26). |
| `rules_version`, `evaluation_date`, `requirement_id`, `requirement_version` | Traceability (AC-18) |
| `results[]` | One per candidate. Listed `ELIGIBLE`, then `INFORMATION_REQUIRED`, then `NOT_ELIGIBLE`, each group ordered by supplier ID and product ID. The order has **no ranking meaning**. |
| `run_warnings[]` | For example "No ELIGIBLE candidates" |
| `metrics` | `candidates_received`, `eligible`, `information_required`, `not_eligible` |

Each result has:
- **Input versions:** `candidate_id`, `supplier_id`, `supplier_version`, `product_version`, `assessment_id`, `assessment_version` and `readiness_outcome`.
- **`eligibility_result`:** `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE` (v2.2 §5.1).
- **`mandatory_findings[]`:** `{rule, criterion_key, outcome: PASS|UNKNOWN|FAIL, detail}`, in the §6 rule order (MCH-005).
- **Preference fields:**
  - `preferences_evaluated` is `true` only for `ELIGIBLE` results;
  - `preference_findings[]` is `{preference_key, outcome: MET|NOT_MET|UNKNOWN, detail}` (MCH-006);
  - `preferences_met` and `preferences_total` give "Met X of Y".
- **`explanation[]`:** deterministic lines (§9.4). They give:
  - why the result occurred;
  - the exact inputs, assessment version, rules version and evaluation date;
  - every finding;
  - what is missing;
  - which evidence conditions applied;
  - whether preferences were evaluated;
  - a decision-support note.
  There is **no score, rank, weight or percentage**.
- **`warnings[]`:** data-quality warnings `{flag, field, message}`.

**What the engine schema and Django's parser both enforce.** A body that breaks any of these is rejected as `invalid_matching_payload` and recorded as a failed run:
- the result follows §9.3 from its findings;
- a result that isn't `ELIGIBLE` has no preferences;
- the preference counts match the findings;
- at least one finding and an explanation are present;
- each rule and outcome is a known code;
- candidates aren't duplicated;
- the engine and rules version are the expected ones;
- `warnings[]` and `run_warnings[]` are lists when present (absent means empty); each warning has text `flag`, `field` and `message`, and each run warning is text (#120).

**Django also checks the response answers the request it sent (#119).** `run_matching()` rejects the body, and records a failed run, unless:
- `requirement_id`, `requirement_version`, `rules_version` and `evaluation_date` equal the request's;
- there is exactly one result per submitted candidate, and no other;
- each result's `supplier_id`, `supplier_version`, `product_version`, `assessment_id`, `assessment_version` and `readiness_outcome` equal the submitted candidate's.

The run record cites the submitted requirement ID and version, never the engine's echo of them.

## 5. Errors (D-26)

Every non-2xx response uses the envelope `{"code", "message", "field_errors", "correlation_id", "error_reference"}`. `error_reference` (`MER-` followed by 20 hex characters) is fresh for every error and is logged with its code. An error response never contains any result.

| HTTP | `code` | When |
|---|---|---|
| 409 | `requirement_not_ready` | Rule 1 gate: the requirement isn't Ready for Matching (AC-12). Django already refuses before calling. |
| 422 | `requirement_incomplete` | Missing or unrecognised `product_category`, no `quantity_value`, or no specification text and no `spec.*` attribute (§9.1). `field_errors` names the fields. |
| 422 | `validation_error` | A contract violation, wrong `rules_version`, or an invalid configured criterion or preference. Paths look like `requirement.mandatory_criteria.0`. Values are never echoed. |
| 500 | `rule_evaluation_failed` | Rule evaluation couldn't be completed for any candidate. No result is produced for **any** candidate. |
| 500 | `engine_configuration_error`, `internal_error` | Engine or configuration fault |

**On the Django side,** `run_matching()` turns every engine-side failure into a **failed `MatchRunOutcome`**. Engine-side failures are:
- an error envelope;
- a timeout;
- an unreachable engine;
- a contract-violating body.

A failed outcome:
- has no results and no eligibility result;
- preserves the requirement version, the rules version and every candidate's input versions;
- carries the engine's error reference, or an `MRD-…` reference generated by Django when the engine never answered;
- carries a safe failure message.

`result_handler.persist_outcome()` stores the run and its audit event in one transaction, with `raise_on_error=True`. The audit event records the outcome `failure`, the error code and the reference.

An authorised retry is a new, independent run. No fallback or alternative engine is ever called. The engine never records a disposition.

**Caller errors never become a run:** a requirement that isn't ready, or that has readiness blockers. These raise `InvalidMatchingPayloadError` before any request is sent.

## 6. Rules: Baseline v2.2 §9.2 and §9.3 (`v2.2-rules-r1`)

| # | Rule (`rule` code) | Applied | PASS | UNKNOWN | FAIL |
|---|---|---|---|---|---|
| 1 | Requirement gate | Always, before anything else | n/a | n/a | Error `requirement_not_ready`. No run. |
| 2 | `CATEGORY_FIT` | **Always** | Same category code | Category missing or unrecognised, or the two codes come from different reference lists (v2.2 vs v1.4; no mapping is approved, D-23) | Different codes in the same list |
| 3 | `TECHNICAL_SPECIFICATION` | Each configured `spec.*` attribute. Otherwise one free-text finding. | Declared attribute satisfies the operator | Attribute not declared, unit differs, not comparable, or specification is free text only | Declared attribute does not satisfy the operator |
| 4 | `QUANTITY_CAPACITY` | Always | Capacity ≥ requested quantity, same unit | Capacity or unit unknown, or units differ (AC-16) | Capacity < requested quantity |
| 5 | `MOQ` | Always | Requested quantity ≥ MOQ, same unit | MOQ or unit unknown, or units differ | Requested quantity < MOQ |
| 6 | `LEAD_TIME_DELIVERY` | When the buyer set a maximum lead time | Declared lead time ≤ maximum, same unit | Unknown, or units differ (no days↔weeks conversion) | Declared lead time > maximum |
| 7 | `REQUIRED_EVIDENCE` | Each mandatory evidence type | An item of that type has a usable condition and is not past its `expiry_date`. The condition is shown: "recorded, not verified" where it applies. | None recorded (not proof of absence), or only `NOT_PROVIDED`, `EXPIRED` (or past expiry), `DISCREPANCY`, `NOT_APPLICABLE` or an unrecognised condition | Never. No input can confirm a failure. |
| 8 | `COMMERCIAL_FIT` | When the buyer set `target_price_max` | Lowest indicative price ≤ maximum, same currency **and** basis | Price unknown, currency differs or is missing, or basis differs or is missing (AC-17). Nothing is converted. | Lowest indicative price > maximum |
| 9 | `EXPORT_LANGUAGE` | Only when configured (`export.*`, `language.*`, `origin_country`, `supplier_country`) | As for configured criteria | As for configured criteria | As for configured criteria |
| — | `UNSTRUCTURED_CRITERION` | Each free-text mandatory criterion (`manual_review`) | n/a | Always. A reviewer resolves it. | n/a |
| 10 | Preferences | **ELIGIBLE results only** | `MET` | `UNKNOWN`: free text, undeclared value, or unusable preferred evidence | `NOT_MET` |

**Result logic (§9.3):** any `FAIL` gives `NOT_ELIGIBLE`. Otherwise any `UNKNOWN` gives `INFORMATION_REQUIRED`. Otherwise the result is `ELIGIBLE`. Preferences never change the result (AC-13, AC-15).

**Usable evidence conditions:**
- `SELF_DECLARED`
- `DOCUMENT_RECEIVED_UNVERIFIED`
- `OFFICIAL_SOURCE_CHECKED`
- `THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED`
- `THIRD_PARTY_REPORT_SOURCE_CHECKED`

### Configured-criterion vocabulary

This says **how** a configured criterion is compared. **Which** criteria a requirement uses is buyer data.

| `criterion_key` | Compared with | Operators | `value` object |
|---|---|---|---|
| `spec.<name>`, `export.<name>`, `language.<name>` | `declared_attributes["<key>"]` | `equals`, `not_equals`, `in` (text: case- and separator-insensitive; or numbers), `lte`, `gte`, `between` | `{"value": "SS316"}`, `{"value": 40, "unit": "MM"}`, `{"value": [14, 16]}` |
| `product_category`, `origin_country`, `supplier_country` | Normalised code | `equals`, `not_equals`, `in` | `{"value": "IN"}` or `{"value": ["IN", "AE"]}` |
| `moq`, `lead_time`, `capacity` | Value and unit (capacity also takes an optional `period`) | `equals`, `lte`, `gte` | `{"value": 500, "unit": "KG"}` |
| `price_min`, `price_max` | Price, currency and optional `basis` | `equals`, `lte`, `gte` | `{"value": 20, "currency": "USD", "basis": "FOB"}` |
| any key, with operator `manual_review` | none | n/a | `{"text": "<free text>"}` |

Configured `moq`, `lead_time`, `capacity`, `price_*` and `product_category` criteria are reported under their v2.2 rule, as extra findings next to the built-in ones.

Each of these is refused with 422 rather than guessed:
- an unknown key;
- a bare prefix (such as `spec.`);
- an unsupported operator;
- a bad value or unit;
- a duplicate key.

Preferences use the same vocabulary, with the operator inside `value`: `{"preference_key": "spec.finish", "value": {"operator": "equals", "value": "polished"}}`. Preferred evidence types become the preference `evidence.<TYPE>`.

### Rule interpretations for Adrika and BNCS to confirm

v2.2 doesn't spell these out. Each was chosen to be the conservative option: Unknown rather than a guess.

1. **Free-text specification:** a requirement with specification text but no configured attributes gives `TECHNICAL_SPECIFICATION = UNKNOWN`. A reviewer must confirm it.
2. **Capacity versus quantity:** capacity is compared with the requested quantity regardless of capacity period (Example A: 10,000 per month against an 8,000 order).
3. **Commercial fit:** compares the supplier's lowest indicative price with the buyer's **maximum** target, and only when the buyer set one.
4. **Lead time:** uses the maximum lead time only. Delivery windows aren't evaluated, because no order date exists.
5. **Evidence:** never gives `FAIL`, because no input can record a confirmed evidence failure.

## 7. Versions

- `RULES_VERSION` is defined in `ai_matching/core/constants.py` and mirrored in `apps/matching/schemas/matching_request.py`. `test_contract.py` checks they match.
- Any change to a rule's behaviour bumps the rules version.
- There is no scoring-configuration file, weight or semantic mapping. D-05 decided there are no weights.

## 8. Change log

| Version | Change |
|---|---|
| 0.1.0-proposed | Initial contract (Weeks 1–3) |
| 0.2.0-proposed (19 Nov 2026) | Hybrid scoring fields (superseded) |
| **0.3.0-proposed (1 Dec 2026)** | **Breaking.** The engine is the v2.2 deterministic rules engine (D-21). **Removed:** `criteria_version`, `configuration_status`, `mode`, embedding fields, `scores`, `rank`, weights and `weight_key`, `unknown_policy`, `supplier_record_status`, `delivery_country`, and the `ranked`/`excluded`/`insufficient_data` lists. **Added:** `rules_version`, `evaluation_date`, `requirement_status`, `engine`, a single `results[]` list with the v2.2 result codes, `mandatory_findings` with `rule`, `preference_findings` with Met X of Y, candidate input versions, `declared_attributes`, evidence `condition`, and `error_reference` in the error envelope (D-26). |

Breaking changes bump `contract_version` on both sides in the same PR. Abhishek reviews them, and Vishal reviews any data-field change. `test_contract.py` must keep passing.

## 9. Open items

| ID | Item | Needs |
|---|---|---|
| O-1 | **Structured criteria and attributes at the source.** The demand UI saves free-text criteria, which can only become `manual_review`, so a real requirement can't be `ELIGIBLE` until criteria are structured. The registry has no store for declared `spec.*`, `export.*` or `language.*` attributes. Controlled values (categories, units) still differ from v2.2 §5.1. | Adrika (field dictionary); Vishal (attribute storage, D-23); Priyanka and Abhishek (structured entry) |
| O-2 | Confirm the rule interpretations in §6 | Adrika drafts; BNCS Product Authority confirms |
| O-3 | **Django → engine service authentication (ISSUE-048).** The engine is on the internal Compose network only (`expose`, no published port) and accepts any caller there. **Proposal for decision:** a shared-secret header (`X-Engine-Token`) read from an environment variable on both sides and compared in constant time, refusing every call when it's missing. The engine side would be a FastAPI dependency in `ai_matching/api/dependencies.py`. **Not implemented:** it waits for the decision. | Ajendra and Abhishek decide; Aryan records it in ARCHITECTURE.md §9 |
| O-4 | `MatchRun` / `MatchResult` models and a `MatchRunPersister` that stores `MatchRunRecord` as-is, including the input versions, rules version and error reference | Vishal |
| O-5 | DRF endpoint that calls `run_matching()`: who may run (`match_run` policy), which assessment to cite per supplier, the candidate query, and showing `SAFE_FAILURE_MESSAGE` with the error reference | Abhishek, with Vishal (query) |
| O-6 | Engine deployment as its own Compose service (TD-11) | Mentor confirmation; Aryan records |
