# Django ↔ Matching Engine Contract

| | |
|---|---|
| **Contract version** | `0.8.0` (change log in §8): adds optional `dictionary_version` on `MatchResponse` (`NEW-54`, APR-14, switched off by default). `0.7.0` added `test_date` and `lot_number` (`NEW-40`); `0.6.0` added optional `reason_code` (`NEW-51`); `0.5.0` added `product_type_code` (BNCS Q5). |
| **Rules version** | `v2.2-rules-r8`: adds conditionally approved v0.9.2 non-grade attribute allowlist and `PCT_MASS` validation behind `MATCHING_DICTIONARY_ENABLED` (off by default; `NEW-54`, APR-14, 31 Dec 2026) on top of `v2.2-rules-r7` (`NEW-40`). |
| **Status** | **`0.8.0` is in `matching/new-54-dictionary-attributes` (NEW-54, off by default).** **`0.7.0` (NEW-40) and `0.6.0` (NEW-51) are merged on `main`.** **`0.5.0` merged on `main` in PR #165 (merge commit `50006af`, 24 Dec 2026)**, on the `product_type_code` fields from PRs #159 and #160; post-merge regression on `main` at `c54f264` in [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §6. `0.4.0` is finalised and integrated: Abhishek's match-run API (C5) and Vishal's storage and source fields (C6), merged on `main` by 22 Dec 2026, are built on it, and the end-to-end tests pass ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §5). Aryan records the agreement in the interface register (IF-05, IF-08). |
| **Decisions** | **D-21** (30 Nov 2026): the MVP engine **is** the v2.2 deterministic rules engine. **D-26**: if rule evaluation can't be completed, the run fails with an error reference and no results. **D-04 / D-05** were decided by v2.2 §9: a fixed rule sequence, and no weights. **BNCS CFG directions** ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md)), **confirmed with comments in Configuration Request v1.3** (approver of record Mohan Das, D-25): only Agriculture & Food (`AGRICULTURE_FOOD`) is active; readiness per exact product; an evidence criterion without an assurance level is Unknown; Complete = Active through a versioned mapping. **BNCS Q5** (Mohan Das review comments on the attribute dictionary, December 2026): `product_type_code` is a mandatory dedicated registry field (`CUMIN_SEEDS`, `BLACK_PEPPER`), an exact-match eligibility gate that can never be Preferred; missing or mismatched gives `NOT_ELIGIBLE`. **APR-19** (Mohan Das comments on the Decision and Approval Request): the evidence condition must be explicit, with no default. Aryan to record both in the decision register. |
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
  ├─ supplier_selector.prefilter_candidates       (CFG-05: others reported as not included)
  ├─ supplier_selector.build_candidate_payloads   (Products from C6's query, input versions)
  ├─ request_builder.build_matching_request
  ├─ ai_engine_client.match ──────── POST /match ───────────► gate → prepare → rules 2–9 → §9.3 result
  │                          ◄── 200 MatchResponse | error ──┘   → preferences (ELIGIBLE only) → explanation
  └─ result_handler.persist_outcome (persister from C6 + audit event, one transaction)
```

## 2. Endpoints

| Method and path | Purpose | Success | Failure |
|---|---|---|---|
| `GET /health` | Liveness: `status`, `service`, `contract_version`, `engine` (`deterministic_rules`) and `rules_version`. No semantic or embedding fields: the engine has no such module (D-28, NEW-29). | 200 | n/a |
| `POST /match` | Evaluate one requirement version against its candidates | 200 `MatchResponse` | Error envelope (§5) |

**Headers:** `Content-Type: application/json`. `X-Correlation-ID` is optional: letters, digits and `-_.`, at most 100 characters. It is echoed back in errors.

**Service token (TD-13; O-3; ISSUE-048):** every `POST /match` must send `X-Engine-Token` with the shared secret from `MATCHING_INTERNAL_TOKEN` (no default; set on both sides). The engine compares it in constant time and answers **401** `engine_token_rejected`, with the error envelope and an `error_reference`, when the header is missing or wrong or the engine has no token configured; one message for all three. The token is checked before the body, so an unauthenticated caller gets no validation detail. Neither the expected nor the supplied value is ever returned or logged; only the reason category is logged. `GET /health` stays open for the internal Docker health check. Django turns a 401 into a Failed run with that reference (D-26).

## 3. Request: `MatchRequest`

Unknown fields are rejected at every level. Decimals travel as strings or numbers. `null` means **unknown**, never zero (M3-AC2).

| Field | Type | Notes |
|---|---|---|
| `contract_version` | string | Must equal `0.8.0` |
| `rules_version` | string | Must equal the engine's `RULES_VERSION` (`v2.2-rules-r8`), otherwise 422. Django stores it on every run, including failed ones (AC-18, D-26). |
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
| `product_category` | `product_category` | Rule 2. Required, and must be a recognised code. **v1.3:** must be the active category `AGRICULTURE_FOOD`. Django blocks any other category before a run is created; the engine answers 409 `category_not_active` if one arrives. |
| `product_type_code` | `product_type_code` | **BNCS Q5 product type gate (0.5.0).** For a category with approved product types (only `AGRICULTURE_FOOD`: `CUMIN_SEEDS`, `BLACK_PEPPER`) it is required and must be one of them, matched exactly (no case folding or alias), otherwise 422 `requirement_incomplete`. A category without product types must not name one. The demand Ready gate already requires it. |
| `specification_text` | `product_specifications` (≤ 5000) | Rule 3, when no `spec.*` attributes are configured |
| `quantity_value`, `quantity_unit` | same names | Rules 4 and 5. The quantity is required. |
| `required_lead_time_value`, `required_lead_time_unit` | same names | Rule 6, applied only when a value is set. Compared only in `DAYS` (CFG-09). |
| `delivery_window_start`, `delivery_window_end` | same names (ISO dates) | Rule 4: a window shorter than one calendar month makes capacity `UNKNOWN` (CFG-08) |
| `target_price_max`, `currency_code`, `price_basis`, `price_unit` | same names (`price_unit` from `BuyerRequirement.price_unit`; empty when not recorded, which makes the price rule `UNKNOWN`) | Rule 8, applied only when `target_price_max` is set (CFG-07). `target_price_min` is carried but not used. |
| `title`, `target_market` | `requirement_title`, `target_market` | Display and normalisation only. `target_market` must be ISO 3166-1 alpha-2 (`CN`); free text is flagged (CFG-12). |
| `mandatory_criteria[]` | `mandatory_criteria` | Structured entries `{criterion_key, operator, value}` pass through. Free-text entries become `manual_review`. Export and language keys are refused as mandatory (CFG-10). |
| `preference_criteria[]` | `preferred_criteria` | Structured `{preference_key, value: {operator, …}}` entries pass through. Free text becomes `{text}`. |
| `evidence_criteria[]` | `required_evidence` | `{evidence_type, classification, verification, declaration_permitted, lot_number}`. `lot_number` (0.7.0, NEW-40) is optional; empty means no lot is required. Two entries of one type with different lots are `UNKNOWN`. `is_mandatory: false` becomes `preferred`. `verification` is `presence` or `source_check`. **v1.3:** if the entry states no recognised assurance level, `verification` is `null`; the criterion is incomplete and its finding is `UNKNOWN`. `declaration_permitted` is true only when the entry says so explicitly, and never with `source_check` (CFG-01). **APR-15 (rules `v2.2-rules-r5`):** `declaration_permitted` never sets the level; an entry with `declaration_permitted: true` and no `verification` is still `null` and `UNKNOWN`. The Ready gate refuses such an entry (NEW-34, PR #183). |

### `SupplierCandidateInput`

One product with its supplier (v2.2 §2.2):

- **Candidate inclusion (CFG-05, v1.3).** Django sends only candidates that pass `prefilter_candidates()`:
  - an Active supplier. Configuration v1.3 allows the registry's `complete` status to count as Active for the MVP only, through the versioned `SUPPLIER_STATUS_MAPPING` (`mvp-supplier-status-v1`, stored on every run record and audit event);
  - a non-archived product (`Product.record_status` is not `archived`);
  - the latest Review Complete assessment **linked to that exact product** (`linked_products`), with outcome `READY_FOR_MATCHING`.

  The others are stored on the run as `excluded_candidates` `{candidate_id, supplier_id, reason_code, detail}` and counted in the audit event (`candidates_not_included`, `not_included_reasons`); they get no result. Reason codes: `supplier_not_active`, `product_archived`, `no_review_complete_assessment`, `assessment_not_ready_for_matching`, and `category_not_active` (from the engine's `not_included`, §4).
- **Identity and input versions:** `candidate_id` (the product ID), `supplier_id`, `supplier_version`, `product_version`, and the **required** `assessment_id`, `assessment_version` and `readiness_outcome`. The engine refuses (422) a candidate whose `readiness_outcome` is not `READY_FOR_MATCHING`, so such a candidate can never receive an eligibility result.
- **Product attributes:**
  - `supplier_name`, `supplier_country`, `supplier_industry_description`;
  - `product_name`, `product_category`, `description`, `specifications`, `origin`;
  - `product_type_code` (0.5.0), from `Product.product_type_code` as recorded; empty when not recorded, which fails the product type gate (§6);
  - the MOQ, capacity (with period) and lead-time values with their units;
  - `price_min`, `price_max`, `currency`, `price_basis`, `price_unit` (from `Product.price_unit`; empty when not recorded).
  - Countries (`supplier_country`, `origin`) are ISO 3166-1 alpha-2. Free text such as "India" is flagged `legacy_free_text_value` and never mapped (CFG-12).
- **`declared_attributes`:** a bounded JSON object of declared `spec.*` attributes. Each value is a scalar or `{value, unit}`. The registry has no attribute store yet, so Django sends `{}` (O-1). Which attributes exist is the CFG-06/CFG-11 dictionary v0.9.2, conditionally approved and switched off (APR-14, §6).
- **`evidence[]`:** `{evidence_type, condition, expiry_date, test_date, lot_number, reviewer_confirmed_failure}`. `test_date` and `lot_number` (0.7.0, NEW-40) are optional and come from `EvidenceItem`. `condition` is a v2.2 §7 code. `reviewer_confirmed_failure` is `null` or `{reason, audit_event_id}`: an objective failure an authorised Reviewer recorded (CFG-01) through `POST /api/v1/evidence/{id}/confirm-failure/` (stored as `registry.ConfirmedEvidenceFailure`). Django sends the latest confirmed failure of that evidence item, which applies to the document itself; the `criterion_id` the Reviewer cited is kept on the record for audit (O-7). From rules `v2.2-rules-r4` a document sent with a confirmed failure can never satisfy a criterion of its type, whatever its `condition` (APR-43 clarification 1; §6 rule 7). Django maps registry evidence as follows:
  - a `presence_status` of `not_provided` becomes `NOT_PROVIDED`;
  - a `review_status` that is already a v2.2 code (recorded explicitly through the registry verify action) passes through;
  - anything else, including the registry default `unreviewed`, is sent as an empty `condition`. **APR-19: there is no default condition.** The engine flags it `unrecognised_evidence_condition`, and it satisfies no criterion (`UNKNOWN`) until a user records the condition. Before 23 Dec 2026 it became `DOCUMENT_RECEIVED_UNVERIFIED` (AC-05).
  - Evidence is still matched to criteria by `evidence_type` text (`document_type` against the requirement's `document_name`). **APR-18** requires stable evidence and criterion IDs instead; that needs controlled evidence types and criterion IDs at the source first (O-11).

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
| `dictionary_version` | **0.8.0 (NEW-54).** `""` while the dictionary switch is off, `v0.9.2` when it is on. Django stores it on the run. |
| `results[]` | One per evaluated candidate. Listed `ELIGIBLE`, then `INFORMATION_REQUIRED`, then `NOT_ELIGIBLE`, each group ordered by supplier ID and product ID. The order has **no ranking meaning**. |
| `not_included[]` | **v1.3.** `{candidate_id, supplier_id, reason_code, detail}` for each candidate the engine did not evaluate because its category is Phase 2 (`category_not_active`, with the approved APR-16 `detail` "Category is not active for the MVP demonstration (Phase 2)."). No result and no Category Fail. Every submitted candidate is in exactly one of `results` and `not_included`. An unrecognised category is not Phase 2: it is evaluated and gives `UNKNOWN`. |
| `run_warnings[]` | For example "No ELIGIBLE candidates" |
| `metrics` | `candidates_received`, `eligible`, `information_required`, `not_eligible`, `not_included` |

Each result has:
- **Input versions:** `candidate_id`, `supplier_id`, `supplier_version`, `product_version`, `assessment_id`, `assessment_version` and `readiness_outcome`.
- **`eligibility_result`:** `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE` (v2.2 §5.1).
- **`mandatory_findings[]`:** `{rule, criterion_key, outcome: PASS|UNKNOWN|FAIL, reason_code, detail}`, in the §6 rule order (MCH-005). `reason_code` is a string code or `null` (`PRODUCT_TYPE_MISSING` or `PRODUCT_TYPE_MISMATCH`, `NEW-51`; `MISSING_EVIDENCE`, `EVIDENCE_EXPIRED` or `EVIDENCE_SCOPE_MISMATCH`, `NEW-40`; the `VALUE_*` and `UNIT_MISMATCH` codes of §6 when the dictionary is on, `NEW-54`).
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
| 409 | `category_not_active` | **v1.3:** the requirement's category is Phase 2. Django already refuses before calling, so no run is created. Message: the APR-16 text followed by "No match run is created." |
| 422 | `requirement_incomplete` | Missing or unrecognised `product_category`, no `quantity_value`, no specification text and no `spec.*` attribute (§9.1), or a missing or invalid `product_type_code` (BNCS Q5). `field_errors` names the fields. **Django side:** the demand Ready gate requires a product type, so only a legacy Ready requirement without one can reach this; it is stored as a failed run with the engine's error reference. |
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

**Caller errors never become a run:** a requirement whose status is not `READY_FOR_MATCHING` (there is no separate "Not Ready" status, v1.3), one that has readiness blockers, or one in a Phase 2 category (v1.3). These raise `InvalidMatchingPayloadError` before any request is sent.

## 6. Rules: Baseline v2.2 §9.2 and §9.3 with the BNCS CFG directions and the product type gate (`v2.2-rules-r8`)

CFG-02 applies to every row: only a structured, comparable contradiction gives `FAIL`. Missing data, free text, incompatible units or periods and non-comparable values give `UNKNOWN`, and the engine never turns them into a Reviewer-confirmed failure. Nothing is converted (AC-16, AC-17, CFG-03). **The one exception is the product type gate:** BNCS decided (Q5) that a missing or mismatched product type gives `NOT_ELIGIBLE`, so it is `FAIL`, never `UNKNOWN`.

| # | Rule (`rule` code) | Applied | PASS | UNKNOWN | FAIL |
|---|---|---|---|---|---|
| 1 | Requirement gate | Always, before anything else | n/a | n/a | Error `requirement_not_ready`. **No run** (a blocked precondition, never a failed eligibility result). |
| 2 | `CATEGORY_FIT` | **Always**, for candidates that entered evaluation. A Phase 2 category never reaches this rule (v1.3: blocked or `not_included`, never a Category Fail). | Same category code | Category missing or unrecognised, or the two codes come from different reference lists (v2.2 vs v1.4; no mapping is approved, D-23) | Different codes in the same list, both active |
| 2a | `PRODUCT_TYPE` (`criterion_key` `product_type_code`) | **Always** after category fit, when the requirement's category has approved product types (`AGRICULTURE_FOOD`). It can never be configured as a criterion or a preference: a `product_type_code` key in `mandatory_criteria` or `preference_criteria` is refused (422). | The candidate's `product_type_code` equals the requirement's exactly (`reason_code: null`) | Never | Missing candidate product type gives `PRODUCT_TYPE_MISSING`; unrecognised or different gives `PRODUCT_TYPE_MISMATCH`. Both are `FAIL` and `NOT_ELIGIBLE` (BNCS Q5, APR-20 A7) |
| 3 | `TECHNICAL_SPECIFICATION` | Each configured `spec.*` attribute. Otherwise one free-text finding. | Declared attribute satisfies the operator | Attribute not declared, unit differs, not comparable, or specification is free text only | Declared attribute does not satisfy the operator |
| 4 | `QUANTITY_CAPACITY` | Always | **Monthly** capacity ≥ requested one-month quantity, same unit (CFG-08) | Capacity or unit unknown, units differ, capacity period not `MONTH` or missing, or a delivery window shorter than one calendar month | Monthly capacity < requested quantity |
| 5 | `MOQ` | Always | Requested quantity ≥ MOQ, same unit | MOQ or unit unknown, or units differ | Requested quantity < MOQ |
| 6 | `LEAD_TIME_DELIVERY` | When the buyer set a maximum lead time | Declared lead time ≤ maximum, both in `DAYS` (CFG-09) | Unknown, or either side not in `DAYS` (weeks or months are corrected by the user, never converted) | Declared lead time > maximum |
| 7 | `REQUIRED_EVIDENCE` | Each mandatory evidence type | An item without a Reviewer-confirmed failure satisfies the criterion (CFG-01, see below) and is not past its `expiry_date`. The condition is shown: "recorded, not verified" where it applies. | The criterion defines no accepted assurance level (v1.3: incomplete); none recorded (not proof of absence); or no item satisfies the criterion and at least one item has no confirmed failure: `NOT_PROVIDED`, `EXPIRED` (or past expiry), `DISCREPANCY`, `NOT_APPLICABLE`, an unrecognised condition, an unverified document for a source-check criterion, or a self-declaration that is not permitted. Where other items have a confirmed failure, the detail names their audit events | Only when **every** item of that evidence type has a Reviewer-confirmed failure (`reviewer_confirmed_failure` with a reason and audit event). An item with a confirmed failure never satisfies the criterion, whatever its condition (APR-43 clarification 1, BNCS, 25 Dec 2026; rules `v2.2-rules-r4`) |
| 8 | `COMMERCIAL_FIT` | When the buyer set `target_price_max` | Supplier **maximum** price ≤ buyer maximum, with identical currency, price unit and basis (CFG-07) | Ranges overlap; only the minimum is known and it is within the maximum; only the maximum is known and it is above; price unknown; currency, price unit or basis differs or is missing | Supplier **minimum** price > buyer maximum |
| 9 | `EXPORT_LANGUAGE` | **Never mandatory in the MVP (CFG-10).** A mandatory `export.*`, `language.*`, `origin_country` or `supplier_country` criterion is refused (422). They may be preferences. | n/a | n/a | n/a |
| — | `UNSTRUCTURED_CRITERION` | Each free-text mandatory criterion (`manual_review`) | n/a | Always. A reviewer resolves it. | n/a |
| 10 | Preferences | **ELIGIBLE results only** | `MET` | `UNKNOWN`: free text, undeclared value, or preferred evidence that does not satisfy its criterion | `NOT_MET` (including preferred evidence where every item of the type has a Reviewer-confirmed failure, judged as in rule 7) |

**Result logic (§9.3):** any `FAIL` gives `NOT_ELIGIBLE`. Otherwise any `UNKNOWN` gives `INFORMATION_REQUIRED`. Otherwise the result is `ELIGIBLE`. Preferences never change the result (AC-13, AC-15).

**Laboratory report age and tested lot (APR-45, APR-48, NEW-40; rules `v2.2-rules-r7`):**

- **Age.** A laboratory report counts from day 0 to day 90 after its `test_date`, measured to `evaluation_date`. From day 91 it is `UNKNOWN` with `EVIDENCE_EXPIRED`. Evidence types are free text, so a laboratory report is a type with the word `LAB` or `LABORATORY`, or with both `TEST` and `REPORT`. Other evidence uses only its `expiry_date`. A report without a `test_date` has no age check.
- **Future `test_date`.** Invalid for any evidence: `UNKNOWN`, without a code.
- **Lot.** If the criterion names a `lot_number`, only documents for that lot are applicable (upper and lower case are equal). If there are documents but none for that lot, the result is `UNKNOWN` with `EVIDENCE_SCOPE_MISMATCH`, also when one has a confirmed failure. `FAIL` needs a confirmed failure on every document for that lot.
- **Nothing recorded, or `NOT_PROVIDED`:** `UNKNOWN` with `MISSING_EVIDENCE`.
- If the applicable documents fail for different reasons, `reason_code` is `null` and `detail` names each reason.

**Which evidence satisfies a criterion (CFG-01):**

| Condition | `verification: presence` | `verification: source_check` |
|---|---|---|
| `OFFICIAL_SOURCE_CHECKED`, `THIRD_PARTY_REPORT_SOURCE_CHECKED` | Satisfies | Satisfies |
| `DOCUMENT_RECEIVED_UNVERIFIED`, `THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED` | Satisfies (shown as "recorded, not verified") | Does not satisfy |
| `SELF_DECLARED` | Satisfies only if `declaration_permitted` is true | Does not satisfy (a source-check criterion cannot permit a declaration) |
| `NOT_PROVIDED`, `EXPIRED`, `DISCREPANCY`, `NOT_APPLICABLE`, unrecognised | Does not satisfy | Does not satisfy |

### Configured-criterion vocabulary

This says **how** a configured criterion is compared. **Which** criteria a requirement uses is buyer data.

| `criterion_key` | Compared with | Operators | `value` object |
|---|---|---|---|
| `spec.<name>` | `declared_attributes["<key>"]` | `equals`, `not_equals`, `in` (text: case- and separator-insensitive; or numbers), `lte`, `gte`, `between` | `{"value": "SS316"}`, `{"value": 40, "unit": "MM"}`, `{"value": [14, 16]}` |
| `export.<name>`, `language.<name>` | as `spec.*` | as `spec.*` | **Preferences only** (CFG-10) |
| `product_category` | Normalised code | `equals`, `not_equals`, `in` | `{"value": "ENG_COMPONENT"}` |
| `origin_country`, `supplier_country` | ISO 3166-1 alpha-2 code; names are refused (CFG-12) | `equals`, `not_equals`, `in` | `{"value": "IN"}`. **Preferences only** (CFG-10) |
| `moq` | Value and unit (CFG-03 canonical units) | `equals`, `lte`, `gte` | `{"value": 500, "unit": "KILOGRAM"}` |
| `lead_time` | Value in `DAYS` only (CFG-09); another unit is refused | `equals`, `lte`, `gte` | `{"value": 30, "unit": "DAYS"}` |
| `capacity` | Monthly value and unit (CFG-08); `period` may be omitted or `MONTH`, anything else is refused | `equals`, `lte`, `gte` | `{"value": 500, "unit": "KILOGRAM"}` |
| `price_min`, `price_max` | Price, with **required** `currency`, `basis` and `price_unit` (CFG-07) | `equals`, `lte`, `gte` | `{"value": 20, "currency": "USD", "basis": "FOB", "price_unit": "PIECE"}` |
| any key, with operator `manual_review` | none | n/a | `{"text": "<free text>"}` |

Configured `moq`, `lead_time`, `capacity`, `price_*` and `product_category` criteria are reported under their v2.2 rule, as extra findings next to the built-in ones.

**Dictionary v0.9.2 (NEW-54, APR-14; rules `v2.2-rules-r8`).** `MATCHING_DICTIONARY_ENABLED` on the engine is **off by default**, and only BNCS confirmation turns it on. While it is off, the table above applies unchanged. When it is on, `spec.*` criteria and preferences accept only these keys; grade, foreign matter and every other `spec.*` key are refused (422):

| `criterion_key` | Operators | Value |
|---|---|---|
| `spec.product_form` | `equals`, `in` | `WHOLE`, `CRACKED`, `GROUND` |
| `spec.packaging_type` | `equals`, `in` | `BAG`, `CARTON`, `DRUM`, `BULK` |
| `spec.moisture_content` | `equals`, `lte`, `gte`, `between` | `PCT_MASS`, 0.0 to 100.0, at most one decimal; never rounded or converted |
| `spec.extraneous_matter` | as moisture | as moisture. Applies only to cumin `WHOLE`/`CRACKED` and black pepper `WHOLE`; any other or undeclared form is `UNKNOWN`, without a code |

Mandatory attribute findings carry a `reason_code` (dictionary §13.3): `VALUE_MATCH` (`PASS`), `VALUE_MISMATCH` (`FAIL`), and with `UNKNOWN`: `VALUE_MISSING`, `VALUE_INVALID` (type, range, precision or vocabulary) or `UNIT_MISMATCH`.

Each of these is refused with 422 rather than guessed:
- an unknown key;
- a bare prefix (such as `spec.`);
- an unsupported operator;
- a bad value or unit;
- a duplicate key.

Preferences use the same vocabulary, with the operator inside `value`: `{"preference_key": "spec.finish", "value": {"operator": "equals", "value": "polished"}}`. Preferred evidence types become the preference `evidence.<TYPE>`.

### Rule interpretations: what BNCS decided (CFG directions)

The five interpretations listed in rules `v2.2-rules-r1` went to BNCS in the configuration request. The answers are in [BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md):

| # | `v2.2-rules-r1` interpretation | BNCS answer | `v2.2-rules-r2` |
|---|---|---|---|
| 1 | Free-text specification gives `UNKNOWN` | Consistent with CFG-02 (free text stays Unknown) | Unchanged |
| 2 | Capacity compared regardless of period | **Changed by CFG-08:** the period cannot be ignored | Monthly capacity only; other periods and short windows `UNKNOWN` |
| 3 | Lowest price compared with the buyer maximum | **Changed by CFG-07:** the lowest price alone never passes | Range comparison, with currency, price unit and basis identical |
| 4 | Maximum lead time only | CFG-09 (approved): whole calendar days only | Days only; weeks and months `UNKNOWN`, never converted |
| 5 | Evidence never gives `FAIL` | **Changed by CFG-01:** `FAIL` only from a Reviewer-confirmed failure with reason and audit event | Implemented end to end: a Reviewer records one through `POST /api/v1/evidence/{id}/confirm-failure/` (O-7). **Rules `v2.2-rules-r4` (APR-43 clarification 1, BNCS, 25 Dec 2026):** `FAIL` only when every document of the type has a confirmed failure; otherwise `UNKNOWN` |

**Configuration Request v1.3** (BNCS, confirmed with comments) confirmed these interpretations, set Agriculture & Food as the only active category, and added the conditions in [BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md) §2A. **Still open with BNCS:** the attribute dictionary for cumin seeds and black pepper (submitted separately) and the closure package.

## 7. Versions

- `RULES_VERSION` is defined in `ai_matching/core/constants.py` and mirrored in `apps/matching/schemas/matching_request.py`. `test_contract.py` checks they match.
- Any change to a rule's behaviour bumps the rules version.
- There is no scoring-configuration file, weight or semantic mapping. D-05 decided there are no weights.
- **Finalisation (16 Dec 2026).** The 11 Dec directions said to replace the working contract version "after configuration is closed". The 14 Dec v1.3 confirmation, which is later, lists finalised rules and contract versions as one of the conditions for final implementation acceptance (C8). The `-proposed` suffix was therefore removed after PR #130 merged (`0.4.0`, `v2.2-rules-r2`), with no change to any rule or field. Any later rule change bumps the version again (r3).
- **`0.5.0` / `v2.2-rules-r3` (23 Dec 2026).** The product type gate is a BNCS decision (Q5), not a configuration still under discussion, so the versions carry no `-proposed` suffix. They took effect when PR #165 merged (merge commit `50006af`); the run record keeps whichever version produced it.
- **`0.5.0` / `v2.2-rules-r4` (25 Dec 2026).** Rule 7 and preferred evidence follow the APR-43 clarification 1, approved by BNCS on 25 Dec 2026: a document with a Reviewer-confirmed failure never satisfies the criterion, and the result is `FAIL` only when every document of that type has one; otherwise `UNKNOWN`. No field changes, so the contract stays `0.5.0`. Runs stored before this keep `v2.2-rules-r3`.
- **`0.5.0` / `v2.2-rules-r5` (25 Dec 2026).** APR-15 (BNCS, 23 Dec 2026; NEW-34): an evidence criterion with `declaration_permitted: true` and no `verification` has no assurance level, so it is `UNKNOWN`; before r5 the engine read it as `presence`. Required and preferred evidence alike. No field changes, so the contract stays `0.5.0`. A requirement made Ready before Abhishek's Ready gate change (PR #183) with only `declaration_permitted` now gives `INFORMATION_REQUIRED` until its level is stated.
- **`0.6.0` / `v2.2-rules-r6` (31 Dec 2026).** `NEW-51` (APR-20 A7, BNCS, 30 Dec 2026): adds `reason_code: str | None = None` to `mandatory_findings[]`. Missing candidate `product_type_code` emits `PRODUCT_TYPE_MISSING`; unrecognised or mismatched emits `PRODUCT_TYPE_MISMATCH`. Both remain `FAIL` / `NOT_ELIGIBLE` and the candidate is never excluded.
- **`0.7.0` / `v2.2-rules-r7` (1 Jan 2027).** `NEW-40` (APR-45, APR-48; BNCS, 31 Dec 2026): laboratory report age, tested lot and three evidence reason codes (§6). Runs stored before this keep their own version.
- **`0.8.0` / `v2.2-rules-r8` (1 Jan 2027).** `NEW-54` (APR-14; BNCS, 31 Dec 2026): the four non-grade dictionary v0.9.2 attributes, switched off by default (§6). With the switch off, results do not change.

## 8. Change log

| Version | Change |
|---|---|
| 0.1.0-proposed | Initial contract (Weeks 1–3) |
| 0.2.0-proposed (19 Nov 2026) | Hybrid scoring fields (superseded) |
| **0.3.0-proposed (1 Dec 2026)** | **Breaking.** The engine is the v2.2 deterministic rules engine (D-21). **Removed:** `criteria_version`, `configuration_status`, `mode`, embedding fields, `scores`, `rank`, weights and `weight_key`, `unknown_policy`, `supplier_record_status`, `delivery_country`, and the `ranked`/`excluded`/`insufficient_data` lists. **Added:** `rules_version`, `evaluation_date`, `requirement_status`, `engine`, a single `results[]` list with the v2.2 result codes, `mandatory_findings` with `rule`, `preference_findings` with Met X of Y, candidate input versions, `declared_attributes`, evidence `condition`, and `error_reference` in the error envelope (D-26). |
| **0.4.0 (11 Dec 2026; finalised 16 Dec 2026)** | **Breaking.** BNCS CFG directions; rules `v2.2-rules-r2`. Worked on as `0.4.0-proposed` / `v2.2-rules-r2-proposed` until PR #130 merged. **Added:** requirement `price_unit`, `delivery_window_start`, `delivery_window_end`; evidence criterion `verification` and `declaration_permitted`; candidate `price_unit`; evidence `reviewer_confirmed_failure`; quality flag `legacy_free_text_value`; Django run record `excluded_candidates`. **Changed:** candidate `assessment_id`, `assessment_version` and `readiness_outcome` are required and the outcome must be `READY_FOR_MATCHING` (CFG-05); canonical quantity units are the CFG-03 codes; countries are ISO alpha-2 only (CFG-12); export and language criteria cannot be mandatory (CFG-10); lead time is compared in days only (CFG-09); capacity is monthly only (CFG-08); price is a range comparison (CFG-07); evidence follows CFG-01. **Amended 14 Dec 2026 for Configuration Request v1.3 (same unreleased version, PR #130):** response `not_included[]` and `metrics.not_included`; error `category_not_active` (409); only `AGRICULTURE_FOOD` is active; evidence `verification` may be `null` (undefined → `UNKNOWN`); Django cites each candidate's assessment per exact product and records the supplier status mapping version. **Amended 16 Dec 2026 (NEW-29), before finalisation:** `GET /health` no longer returns `semantic_required`, `embedding_provider`, `embedding_model_configured` or `semantic_library_available`; the engine no longer reads `EMBEDDING_*` variables. Django never read those fields. |
| **0.5.0 (23 Dec 2026)** | **Breaking** (a requirement in `AGRICULTURE_FOOD` without a valid product type is now refused). Rules `v2.2-rules-r3`. **Added:** requirement and candidate `product_type_code`; rule code `PRODUCT_TYPE` (finding `criterion_key` `product_type_code`, after `CATEGORY_FIT`); `requirement_incomplete` for a missing or invalid requirement product type. **Changed (Django mapping, no field change):** an evidence item without an explicitly recorded condition is sent with an empty `condition` instead of `DOCUMENT_RECEIVED_UNVERIFIED` (APR-19). **Amended 24 Dec 2026 (TD-13; Django client PR #180, engine PR #181, both merged):** `POST /match` requires the `X-Engine-Token` header (§2), and a missing or wrong token gives 401 `engine_token_rejected`. No request or response field changes, so `contract_version` stays `0.5.0`: it versions the payload schema, and the header is a transport requirement decided separately in TD-13 (agreed by Abhishek as contract reviewer). **Amended 25 Dec 2026 (rules `v2.2-rules-r4`, APR-43 clarification 1):** an evidence document with a Reviewer-confirmed failure never satisfies a criterion, and the criterion is `FAIL` only when every document of its type has one, otherwise `UNKNOWN` (§6 rule 7). No field changes. **Amended 25 Dec 2026 (rules `v2.2-rules-r5`, APR-15, NEW-34):** `declaration_permitted` never sets the assurance level; a criterion with it and no `verification` is `UNKNOWN`. No field changes. **Amended 25 Dec 2026 (NEW-47, NEW-04; no version change):** the `not_included[].detail` for `category_not_active` and the 409 message use the approved APR-16 text; the engine's canonical category codes `MINERALS` and `MARINE` became the registry's `MINERALS_METALS` and `MARINE_PRODUCTS` (old spellings still accepted). Both affect only candidates and requirements in inactive categories, which are never evaluated, so no result changes and the rules version stays `v2.2-rules-r5`. |

| **0.6.0 (31 Dec 2026)** | **Additive.** Rules `v2.2-rules-r6` (`NEW-51`, APR-20 A7, 30 Dec 2026). **Added:** optional `reason_code` (`str \| null`) on `mandatory_findings[]`. Missing candidate `product_type_code` emits `PRODUCT_TYPE_MISSING`; unrecognised or different emits `PRODUCT_TYPE_MISMATCH`. Candidates are never excluded for product type. |
| **0.7.0 (1 Jan 2027)** | **Additive.** Rules `v2.2-rules-r7` (`NEW-40`, APR-45, APR-48). **Added:** optional `test_date` and `lot_number` on `evidence[]`, optional `lot_number` on `evidence_criteria[]`, and the reason codes `MISSING_EVIDENCE`, `EVIDENCE_EXPIRED` and `EVIDENCE_SCOPE_MISMATCH` on `REQUIRED_EVIDENCE` findings. |
| **0.8.0 (1 Jan 2027)** | **Additive.** Rules `v2.2-rules-r8` (`NEW-54`, APR-14). **Added:** `dictionary_version` on the response, and the reason codes `VALUE_MATCH`, `VALUE_MISMATCH`, `VALUE_MISSING`, `VALUE_INVALID` and `UNIT_MISMATCH` on attribute findings. Both apply only when `MATCHING_DICTIONARY_ENABLED` is on; it is off by default. |

Breaking changes bump `contract_version` on both sides in the same PR. Abhishek reviews them, and Vishal reviews any data-field change. `test_contract.py` must keep passing.

## 9. Open items

| ID | Item | Needs |
|---|---|---|
| O-1 | **Structured criteria and attributes at the source.** The demand UI saves free-text criteria, which can only become `manual_review`, so a real requirement can't be `ELIGIBLE` until criteria are structured. The registry has no store for declared `spec.*`, `export.*` or `language.*` attributes. Controlled values (categories, units) still differ from v2.2 §5.1. | Adrika (field dictionary); Vishal (attribute storage, D-23); Priyanka and Abhishek (structured entry) |
| O-2 | Confirm the rule interpretations in §6. **Answered by the BNCS CFG directions** and confirmed with comments in configuration v1.3 (14 Dec 2026); implemented in `v2.2-rules-r2`. Remaining: the final controlled copy. | Adrika issues the controlled copy; Aryan records it |
| O-3 | **Django → engine service authentication (ISSUE-048).** The engine is on the internal Compose network only (`expose`, no published port). **Decided 21 Dec 2026 ([ARCHITECTURE §9](../ARCHITECTURE.md#9-technical-decision-record), TD-13):** a shared-secret header (`X-Engine-Token`) read from `MATCHING_INTERNAL_TOKEN` on both sides and compared in constant time, refusing every call when it's missing. **Done, both sides merged:** Abhishek's Django client, Compose and `.env.example` (PR #180) and the engine (PR #181). `require_engine_token()` in `ai_matching/api/dependencies.py` guards `POST /match` (§2); tests in `ai_matching/tests/test_engine_token.py` and `apps/matching/tests/test_engine_token_flow.py`; the in-process test callers send a synthetic token (`ai_matching/tests/factories.engine_auth_headers()`). | Abhishek (client, Compose; contract reviewer) and Alok (engine); Ajendra reviews |
| O-4 | `MatchRun` / `MatchResult` models and a `MatchRunPersister` that stores `MatchRunRecord` as-is, including the input versions, rules version and error reference | **Done** (Vishal, merged on `main`): `apps/matching/models.py`, `services/persister.py` (`DjangoMatchRunPersister`); every `MatchRunRecord` field is stored. **Requirement version link (ISSUE-008, ISSUE-042):** Vishal's `demand.BuyerRequirementVersion` stores the full content of every requirement version (PRs #172, #174), and `save_run()` now links each new run, completed or failed, to the row with the run's own `requirement_version` (`MatchRun.requirement_snapshot`), in the same transaction as the run and its audit event; with no recorded row the link stays empty (PR #177, merged 24 Dec 2026; `apps/matching/tests/test_requirement_snapshot.py`). This contract is unchanged: the engine still receives only `requirement_version`. |
| O-5 | DRF endpoint that calls `run_matching()`: who may run (`match_run` policy), which assessment to cite per supplier, the candidate query, and showing `SAFE_FAILURE_MESSAGE` with the error reference | **Done** (Abhishek, merged on `main`): `POST /api/v1/matching/runs/` and `/{id}/retry/` (`apps/matching/views.py`) with each product's linked assessments (v1.3-C1); policy `match_run` UNAPPROVED (D-09) |
| O-6 | Engine deployment as its own Compose service (TD-11) | Approved with the stack (D-01, 30 Nov 2026); nothing further from C7 |
| O-7 | **Reviewer-confirmed evidence failure (CFG-01).** **Done** on the backend: the Reviewer action `POST /api/v1/evidence/{id}/confirm-failure/` (Abhishek) stores `ConfirmedEvidenceFailure` with reason, criterion, reviewer and audit event (Vishal), and Django sends it as `reviewer_confirmed_failure`, so that evidence gives `FAIL` (`test_confirmed_failure_flow.py`). The Reviewer "Confirm Failure" control is in the UI on `/suppliers` (Priyanka; on `main`, checked 24 Dec 2026). **Scope built (APR-43, amended, Mohan Das, 23 Dec 2026, with the three clarifications approved by BNCS on 25 Dec 2026; NEW-39):** each confirmation stores its requirement and subject (PR #182), and `supplier_selector._confirmed_failure()` sends it only where `ConfirmedEvidenceFailure.applies_to()` matches the run's requirement and the evidence's subject; the stored dates are history and never compared, so a failure stays after expiry or a date correction. The engine applies clarification 1 (PR #185, rules `v2.2-rules-r4`). No contract change: the engine still receives only `{reason, audit_event_id}` on the evidence it applies to. Confirmations made before NEW-39 carry no requirement and apply to none. **Remaining:** the tested lot, with NEW-40 after APR-14. | Abhishek (NEW-39 owner), Alok (selector, contract), Vishal (stored scope), Priyanka (UI) |
| O-8 | **Candidate inclusion and requirement data.** **Done:** product archive state and `price_unit` on Product and BuyerRequirement; the mandatory-evidence assurance Ready gate (NEW-33); assurance-level inputs on the demand form. `complete` = Active remains the versioned MVP mapping confirmed by BNCS. **Controlled values done at the source (Vishal, PRs #173, #178; NEW-04):** approved unit, day, country and category codes; older values such as `BOXES`, weeks or a free-text country are kept and flagged for correction, never converted, and a blank origin stays blank. The engine treats any that remain as `UNKNOWN` or flags them (CFG-03, CFG-09, CFG-12). The registry's five category codes are the engine's (25 Dec 2026). | None from C7 |
| O-9 | The attribute dictionary for cumin seeds and black pepper (CFG-06/CFG-11, [proposal](ATTRIBUTE_DICTIONARY_PROPOSAL.md)), submitted separately; the closure package with the D-02/CRQ-001 source. (Active category settled by v1.3.) | Adrika and Alok propose; BNCS approves; Aryan records |
| O-10 | **Final acceptance (v1.3-C8):** PR #130 merged (done); versions finalised as `0.4.0` / `v2.2-rules-r2` (done, 16 Dec 2026); post-merge regression on `main` at `379b814` (done, [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §4); integration with the storage and API built on it (done, 22 Dec 2026, §5). **0.5.0:** PR #165 merged (`50006af`); fresh regression on `main` at `c54f264` done, 24 Dec 2026 ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §6). Rules `v2.2-rules-r4` and `r5` (PRs #185, #186): final regression on `main` at `1311507`, 25 Dec 2026 (§7). Remaining: BNCS's acceptance. | Aryan records IF-05/IF-08 and sends the evidence; BNCS accepts |
| O-11 | **APR-18: evidence matched by stable IDs, not names.** Today an evidence item satisfies a criterion when its `document_type` text equals the requirement's `document_name` text (as tokens). APR-18 requires stable evidence IDs, criterion IDs and `subject_type`/`subject_id`. That needs, at the source, controlled evidence type codes (they come with the attribute dictionary, not yet approved) and a `criterion_id` on each requirement evidence entry, then a contract bump to carry `criterion_id` and the evidence ID. **Not implemented in the engine.** At the source, readiness evidence is now linked by evidence ID and evidence items carry `subject_type`/`subject_id` (NEW-36, PR #182), and confirmations store their scope by ID (NEW-39); the controlled evidence type codes still wait for the dictionary (APR-14). | Vishal (data), Abhishek (API), Adrika and BNCS (evidence type codes, D-29); then Alok (contract) |
