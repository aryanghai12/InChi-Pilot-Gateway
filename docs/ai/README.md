# Matching and Data Intelligence: Workstream Specification (C7)

| | |
|---|---|
| **Lead engineer** | Alok Tiwari (`@role: ai`, `@role: matching`) |
| **Modules** | M6 (explainable matching), feeding M7 (human review and disposition) |
| **Governing source** | [Baseline v2.2](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §9 (matching rules), §11 (worked examples), §12 (AC-12 to AC-18), §14.2 (AI boundary) |
| **Decisions** | **D-21** (30 Nov 2026): the MVP engine is the v2.2 deterministic rules engine. **D-26**: on failure, the run fails with an error reference and no results; there is no alternative engine. D-04 and D-05 were decided by v2.2 §9: a fixed rule sequence, and no weights. **BNCS CFG directions** ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md), verbatim): confirmed with comments in Configuration Request v1.3 (14 Dec 2026, reference `CFG-v1.3-CONF-01`); D-25 names Mohan Das as approver of record. **D-28** (8 Dec 2026): semantic similarity not approved. |
| **Status** | Engine and Django integration implemented to contract `0.4.0` and rules `v2.2-rules-r2`: the CFG directions as confirmed with comments in Configuration Request v1.3. PR #130 merged; versions finalised and post-merge regression run on `main` on 16 Dec 2026 ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §4). Semantic module removed from the engine (NEW-29). Waiting on: Abhishek's and Vishal's agreement to the finalised contract and BNCS's final acceptance (v1.3-C8); match-run storage (Vishal); the DRF endpoint (Abhishek); the demand readiness gate for evidence assurance levels (Abhishek/Vishal); structured criteria and attributes at the source; a price-unit field ([MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) §9). |

## 1. Purpose and principles

The workstream matches one buyer requirement version against candidate supplier–product records using the **Baseline v2.2 deterministic rules** (§9.2). It gives each candidate:
- a result: `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE` (§9.3);
- per-criterion findings (Pass / Unknown / Fail) and preference findings (Met / Not Met / Unknown, "Met X of Y");
- a deterministic explanation (§9.4).

**Principles:**
- **Mandatory rules decide; preferences never do.** A confirmed mandatory failure gives `NOT_ELIGIBLE`, and preferences aren't even evaluated unless every mandatory criterion passes (AC-13, AC-15).
- **Unknown is not a pass.** Missing values, different units, currencies, price units, bases or capacity periods, lead times not in days, and expired, missing or discrepant evidence all give Unknown and `INFORMATION_REQUIRED` (AC-14, AC-16, AC-17, CFG-02). Nothing is converted or guessed. Only a structured, comparable contradiction, or a Reviewer-confirmed evidence failure, gives Fail.
- **Only eligible candidates enter a run (CFG-05, v1.3).** Django prefilters out suppliers that are not Active (Complete counts as Active for the MVP, through a versioned mapping), archived products, and products whose own latest Review Complete assessment is not `READY_FOR_MATCHING`. The engine reports candidates in a Phase 2 category as not included. Both are recorded as not included and get no eligibility result. Only Agriculture & Food (`AGRICULTURE_FOOD`) is active; a requirement in any other category is blocked before a run.
- **No hidden weights.** There are no scores, ranks, weights or confidence percentages anywhere (D-05, §9.4).
- **Explicit failure (D-26).** If rule evaluation can't be completed, the run fails with an error reference, preserved input and rules versions, an audit event and a safe message. There is no partial result, no mandatory-rule bypass and no alternative or fallback engine. The engine never records a disposition.
- **Humans decide.** A Reviewer records every disposition (v2.2 §8.3). No LLM is used (D-20).

## 2. Two components

```text
backend/
├── apps/matching/   Component A: Django integration layer (C7)
└── ai_matching/     Component B: FastAPI matching engine (C7), its own `matching` Compose service (TD-11)
```

### Component A: `backend/apps/matching/`

| File | Role |
|---|---|
| `services/matching_service.py` | `run_matching()`. Applies the requirement gate (no run unless Ready for Matching, AC-12), the CFG-05 prefilter, builds the request, calls the engine, checks the response answers the request (#119), and turns every engine-side failure into a failed outcome with an error reference (D-26). |
| `services/request_builder.py` | Maps `BuyerRequirement` read-only to the contract. Free-text criteria become `manual_review`. Evidence entries carry the CFG-01 verification level. |
| `services/supplier_selector.py` | CFG-05 prefilter (`prefilter_candidates`, `latest_review_complete_assessment`). Maps registry `Product` and `Supplier` to candidates: input versions, and evidence conditions per v2.2 §7 (AC-05 default). Defines no query; candidate queries are Vishal's. |
| `services/result_handler.py` | Builds `MatchRunRecord` (including the not-included candidates) and `MatchResultRecord`. Stores the run and its audit event atomically through Vishal's persister. |
| `services/weekly_summary.py` | Weekly counts for reports |
| `integrations/ai_engine_client.py` | Standard-library HTTP client with typed errors |
| `schemas/` | Request and response dataclasses. The response parser re-checks v2.2 §9.3. |

The DRF endpoints, serializers and permissions are Abhishek's. Models and migrations (`MatchRun`, `MatchResult`) are Vishal's.

### Component B: `backend/ai_matching/`

| File | Role |
|---|---|
| `services/matching_pipeline.py` | Gate, then preparation, then requirement validation, then rules 2–9, the §9.3 result, preferences (ELIGIBLE only), and the explanation. All candidates or none. |
| `services/eligibility.py` | The v2.2 §9.2 rules, the configured-criterion vocabulary, and evidence conditions with expiry |
| `services/preferences.py` | Rule 10: Met / Not Met / Unknown |
| `services/explainability.py` | §9.4 explanations, with no score or percentage |
| `services/preprocessing.py` | Normalisation of codes, units and conditions, and quality flags. Nothing is converted. |
| `schemas/` | Pydantic contract; `CandidateResult` enforces §9.3 and rule 10 |
| `api/`, `main.py` | `POST /match`, `GET /health`, and the error envelope with `error_reference` |
| `providers/embedding_provider.py` | **Not part of the engine.** One unused loader kept only because Ajendra's `test_sec_19` imports it; deleted once that test changes (§4, NEW-29) |

## 3. Pipeline (rules `v2.2-rules-r2`)

```mermaid
flowchart TD
    A["Django: requirement Ready for Matching?"] -->|No| X["No run is created (AC-12): blocked precondition"]
    A -->|Yes| Q["Category active? (v1.3) then CFG-05 prefilter: Active supplier, product not archived, product's latest Review Complete READY_FOR_MATCHING"]
    Q -->|"Not admitted"| N["Reported as not included on the run and in the audit event; no eligibility result"]
    Q --> B["POST /match: requirement, admitted candidates with input versions, rules version, evaluation date"]
    B --> C["Rule 1 gate + requirement validation (§9.1)"]
    C -->|"Invalid / incomplete"| F["Error envelope + error reference, no results (D-26)"]
    C --> D["Rules 2–8 per candidate: category, specification, monthly capacity, MOQ, lead time in days, evidence (CFG-01), price range (CFG-07)"]
    D --> E["§9.3: any FAIL → NOT_ELIGIBLE; else any UNKNOWN → INFORMATION_REQUIRED; else ELIGIBLE"]
    E -->|ELIGIBLE only| P["Rule 10: preferences Met / Not Met / Unknown"]
    E --> G["§9.4 deterministic explanation"]
    P --> G
    D -->|"Evaluation cannot complete"| F
    G --> H["Django stores run + results + audit event (one transaction)"]
    F --> I["Django stores failed run: versions + error reference + audit event; safe message; authorised retry"]
    H --> R["Reviewer records disposition (M7)"]
```

The rule-by-rule table and the configured-criterion vocabulary are in [MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) §6. Failure behaviour and evaluation are in [EVALUATION_AND_FALLBACK_DESIGN.md](EVALUATION_AND_FALLBACK_DESIGN.md).

## 4. Semantic similarity: not approved, removed (NEW-29)

**BNCS, 8 Dec 2026 (D-28): semantic similarity is not approved.** D-11 is closed with no model selected. The engine therefore contains no semantic module (NEW-29, 16 Dec 2026):
- removed: `services/semantic_matcher.py`, `services/similarity.py`, `providers/base.py`, `providers/download_model.py`, `requirements-semantic.txt`, the embedding settings in `core/config.py`, the embedding exceptions, the embedding-ready text in preprocessing, the semantic fields of `GET /health`, and their tests;
- `GET /health` reports only status, versions and the engine mode;
- the engine reads no `EMBEDDING_*` variable, and its image installs no ML library.

**Still to remove, outside C7's files:** `providers/embedding_provider.py` keeps one unused loader because Ajendra's `test_sec_19` imports it; it is deleted once that test changes. The `EMBEDDING_*` and Hugging Face lines in `.env.example` and `docker-compose.yml` (Abhishek) and the `requirements-semantic.txt` entry in `security.yml` (Ajendra) no longer have any effect on the engine.

Any future AI experiment needs a new BNCS approval; the only one proposed is draft Mandarin translation (D-28), not scheduled. [EMBEDDING_MODEL_SELECTION.md](EMBEDDING_MODEL_SELECTION.md) is kept as the record of the withdrawn D-11 proposal.

## 5. Team boundaries

| Partner | Boundary |
|---|---|
| **Abhishek (C5)** | DRF endpoint that calls `run_matching()`: `match_run` permission, the assessment to cite per supplier, and showing the safe failure message with its reference. Agrees the contract. |
| **Vishal (C6)** | `MatchRun` / `MatchResult` models and the `MatchRunPersister`; candidate queries; attribute storage and v2.2 controlled values (D-23) |
| **Adrika (C3)** | Structured criteria in the field dictionary. Issues configuration v1.3 for BNCS. With Alok, the CFG-06/CFG-11 attribute dictionary ([proposal](ATTRIBUTE_DICTIONARY_PROPOSAL.md)). Explanation wording. |
| **Priyanka (C4)** | Shows results, findings, "Met X of Y" and explanations, with no scores or percentages, and failures with their reference |
| **Harish (C8)** | Evaluation set and AC-25 demo dataset; runs `ai_matching` and `apps/matching` tests in CI with `REQUIRE_ENGINE_TESTS=1` |
| **Ajendra (C2)** | Service-authentication decision (MATCHING_CONTRACT.md O-3); reviews NEW-29 and updates `test_sec_19` so the last provider file can go |
| **Aryan (C1)** | Records the contract, the rule interpretations and the service-authentication decision |

## 6. Decision status

| ID | Topic | Status |
|---|---|---|
| D-21 | Matching approach | **Decided 30 Nov 2026:** v2.2 deterministic rules engine |
| D-26 | Behaviour when rule evaluation fails | **Decided 30 Nov 2026:** failed run with error reference; no fallback or alternative engine |
| D-04, D-05 | Mandatory rules, preferences, weights | **Decided by v2.2 §9** (16 Nov 2026): fixed sequence, no weights |
| CFG-01 to CFG-12 | Configuration directions | **Confirmed with comments in Configuration Request v1.3** (BNCS); implemented with the v1.3 conditions ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md) §2A) |
| CFG-04 | Categories | **v1.3:** Agriculture & Food (`AGRICULTURE_FOOD`) active; second category Phase 2. D-02/CRQ-001 source goes in the closure package. |
| CFG-06 + CFG-11 | Attribute dictionary (cumin seeds, black pepper) | Proposal skeleton with stable IDs; Adrika completes; submitted separately to BNCS before implementation |
| D-25 | Approver of record | **Decided:** Mohan Das, BNCS Product Authority |
| D-23 | Controlled values (category, unit) | Open for categories. The engine accepts both category lists and maps neither onto the other. Units are settled by CFG-03. |
| D-11 | Embedding model | **Closed, not approved** (BNCS, 8 Dec 2026; D-28). Semantic module removed (NEW-29). |
| TD-11 | Engine as its own Compose service | Approved with the stack (D-01, 30 Nov 2026) |
| D-20 | LLM | None in v0.1 |
