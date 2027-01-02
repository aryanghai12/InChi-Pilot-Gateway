# Matching and Data Intelligence: Workstream Specification (C7)

| | |
|---|---|
| **Lead engineer** | Alok Tiwari (`@role: ai`, `@role: matching`) |
| **Modules** | M6 (explainable matching), feeding M7 (human review and disposition) |
| **Governing source** | [Baseline v2.2](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §9 (matching rules), §11 (worked examples), §12 (AC-12 to AC-18), §14.2 (AI boundary) |
| **Decisions** | **D-21** (30 Nov 2026): the MVP engine is the v2.2 deterministic rules engine. **D-26**: on failure, the run fails with an error reference and no results; there is no alternative engine. D-04 and D-05 were decided by v2.2 §9: a fixed rule sequence, and no weights. **BNCS CFG directions** ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md), verbatim): confirmed with comments in Configuration Request v1.3 (14 Dec 2026, reference `CFG-v1.3-CONF-01`); D-25 names Mohan Das as approver of record. **D-28** (8 Dec 2026): semantic similarity not approved. |
| **Status** | **On `main` at `bf73822` (2 Jan 2027): contract `0.8.0`, rules `v2.2-rules-r8`.** This includes the product-type reason codes (`NEW-51`, PR #206), the 90-day and tested-lot rule (`NEW-40`, PR #210) and the four non-grade dictionary attributes, switched off (`NEW-54`, PR #212). Latest PostgreSQL CI evidence in [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §8; final-build verification is pending. Inactive categories use the approved APR-16 text, and the five category codes are the registry's (NEW-04; PR #196). **Rules `v2.2-rules-r5` (PR #186, contract unchanged):** a declaration permission never sets the evidence assurance level; a criterion without `verification` is Unknown (APR-15, NEW-34). **Rules `v2.2-rules-r4` (PR #185, contract unchanged):** a document with a Reviewer-confirmed failure never satisfies a criterion, and evidence is `FAIL` only when every document of the type has one (APR-43 clarification 1, approved by BNCS on 25 Dec 2026). **Contract `0.5.0`, rules `v2.2-rules-r3`, merged on `main` in PR #165 (merge commit `50006af`, 24 Dec 2026):** the BNCS Q5 product type exact-match gate, and no default evidence condition (APR-19). Post-merge regression in [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §6; handover notes in [HANDOVER.md](HANDOVER.md). Before it, the engine and Django integration were implemented to contract `0.4.0` and rules `v2.2-rules-r2`: the CFG directions as confirmed with comments in Configuration Request v1.3. PR #130 merged; versions finalised and post-merge regression run on `main` on 16 Dec 2026 ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §4). Semantic module fully removed (NEW-29, closed 22 Dec 2026). **Integrated on `main` (22 Dec 2026):** match-run storage and persister (Vishal), the match-run API with authorised retry, the disposition API and the Reviewer confirmed-failure action (Abhishek), the demand Ready gate for evidence assurance levels (NEW-33), and `price_unit` and the product archive state at the source ([TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §5). Waiting on: BNCS's final acceptance (v1.3-C8), BNCS activation of the cumin seeds and black pepper dictionary (APR-14; conditionally approved 31 Dec 2026), and the demonstration and verification of the run model (`NEW-50`, APR-46; storage and run links are on `main`); **done on `main`:** the engine token decided in TD-13 (ISSUE-048; Django PR #180, engine PR #181), separate assurance level and declaration (APR-15, NEW-34; PRs #183, #186, #199) and the narrower reach of a confirmed failure (APR-43, NEW-39; PRs #182, #185), listed in [HANDOVER.md](HANDOVER.md) §6; declared attributes at the source ([MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) §9). |

## 1. Purpose and principles

The workstream matches one buyer requirement version against candidate supplier–product records using the **Baseline v2.2 deterministic rules** (§9.2). It gives each candidate:
- a result: `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE` (§9.3);
- per-criterion findings (Pass / Unknown / Fail) and preference findings (Met / Not Met / Unknown, "Met X of Y");
- a deterministic explanation (§9.4).

**Principles:**
- **Mandatory rules decide; preferences never do.** A confirmed mandatory failure gives `NOT_ELIGIBLE`, and preferences aren't even evaluated unless every mandatory criterion passes (AC-13, AC-15).
- **Unknown is not a pass.** Missing values, different units, currencies, price units, bases or capacity periods, lead times not in days, and expired, missing or discrepant evidence all give Unknown and `INFORMATION_REQUIRED` (AC-14, AC-16, AC-17, CFG-02). Nothing is converted or guessed. Only a structured, comparable contradiction, or a Reviewer-confirmed failure on every document of the required evidence type (APR-43 clarification 1), gives Fail.
- **Product type is an exact-match gate (BNCS Q5).** A product whose `product_type_code` is missing or differs from the requirement's is Fail and `NOT_ELIGIBLE`: BNCS's explicit exception to "missing = Unknown". Product type can never be a criterion or a preference.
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
| `services/supplier_selector.py` | CFG-05 prefilter (`prefilter_candidates`, `latest_review_complete_assessment`). Maps registry `Product` and `Supplier` to candidates: input versions, the product type (BNCS Q5), and evidence conditions per v2.2 §7 with no default (APR-19: a condition not explicitly recorded is sent empty, so it satisfies no criterion). Defines no query; candidate queries are Vishal's. |
| `services/result_handler.py` | Builds `MatchRunRecord` (including the not-included candidates) and `MatchResultRecord`. Stores the run and its audit event atomically through Vishal's persister. |
| `services/weekly_summary.py` | Weekly counts for reports |
| `integrations/ai_engine_client.py` | Standard-library HTTP client with typed errors |
| `schemas/` | Request and response dataclasses. The response parser re-checks v2.2 §9.3. |

The DRF endpoints, serializers and permissions (`views.py`, `serializers.py`, `urls.py`: `/api/v1/matching/runs/`, `/retry/`, `/api/v1/matching/dispositions/`) are Abhishek's. Models, migrations, the persister and the demo seed (`models.py`, `migrations/`, `services/persister.py`, `management/commands/seed_demo.py`: `MatchRun`, `MatchResult`, `MatchDisposition`) are Vishal's.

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

## 3. Pipeline (rules `v2.2-rules-r8`)

```mermaid
flowchart TD
    A["Django: requirement Ready for Matching?"] -->|No| X["No run is created (AC-12): blocked precondition"]
    A -->|Yes| Q["Category active? (v1.3) then CFG-05 prefilter: Active supplier, product not archived, product's latest Review Complete READY_FOR_MATCHING"]
    Q -->|"Not admitted"| N["Reported as not included on the run and in the audit event; no eligibility result"]
    Q --> B["POST /match: requirement, admitted candidates with input versions, rules version, evaluation date"]
    B --> C["Rule 1 gate + requirement validation (§9.1)"]
    C -->|"Invalid / incomplete"| F["Error envelope + error reference, no results (D-26)"]
    C --> D["Rules 2–8 per candidate: category, product type (exact match, BNCS Q5), specification, monthly capacity, MOQ, lead time in days, evidence (CFG-01), price range (CFG-07)"]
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

**BNCS, 8 Dec 2026 (D-28): semantic similarity is not approved.** D-11 is closed with no model selected. The engine therefore contains no semantic module (NEW-29):
- removed on 16 Dec 2026: `services/semantic_matcher.py`, `services/similarity.py`, `providers/base.py`, `providers/download_model.py`, `requirements-semantic.txt`, the embedding settings in `core/config.py`, the embedding exceptions, the embedding-ready text in preprocessing, the semantic fields of `GET /health`, and their tests;
- removed on 22 Dec 2026: the whole `providers/` package, after Ajendra's `test_sec_19` stopped importing its last loader;
- `GET /health` reports only status, versions and the engine mode;
- the engine reads no `EMBEDDING_*` variable, and its image installs no ML library. `NoSemanticModuleTests` fails if a provider, `sentence_transformers` or `trust_remote_code` comes back.

Outside C7's files, `.env.example` and `docker-compose.yml` no longer carry `EMBEDDING_*` settings (Abhishek), and `.env.example` states that semantic similarity is not approved.

Any future AI experiment needs a new BNCS approval; the only one proposed is draft Mandarin translation (D-28), not scheduled. [EMBEDDING_MODEL_SELECTION.md](EMBEDDING_MODEL_SELECTION.md) is kept as the record of the withdrawn D-11 proposal.

## 5. Team boundaries

| Partner | Boundary |
|---|---|
| **Abhishek (C5)** | The match-run API that calls `run_matching()` with each product's linked assessments and Vishal's persister, the authorised retry, the disposition API and the Reviewer confirmed-failure action (`match_run`, `disposition` policies, UNAPPROVED D-09). Built on contract `0.4.0`; `product_type_code` in the serializers and the Ready gate (PR #160), which contract `0.5.0` sends to the engine. |
| **Vishal (C6)** | `MatchRun`, `MatchResult`, `MatchDisposition` and `ConfirmedEvidenceFailure` models and `DjangoMatchRunPersister`; candidate queries; `seed_demo`; attribute storage and v2.2 controlled values (D-23) |
| **Adrika (C3)** | Structured criteria in the field dictionary. Issues configuration v1.3 for BNCS. With Alok, the CFG-06/CFG-11 attribute dictionary ([proposal](ATTRIBUTE_DICTIONARY_PROPOSAL.md)). Explanation wording. |
| **Priyanka (C4)** | Shows results, findings, "Met X of Y" and explanations, with no scores or percentages, and failures with their reference |
| **Harish (C8)** | Evaluation set and AC-25 demo dataset; runs `ai_matching` and `apps/matching` tests in CI with `REQUIRE_ENGINE_TESTS=1` |
| **Ajendra (C2)** | Service authentication: decided 21 Dec 2026 (TD-13), reviews the build (MATCHING_CONTRACT.md O-3); reviews NEW-29 (`test_sec_19` no longer imports a provider, so the package was removed) |
| **Aryan (C1)** | Records the contract, the rule interpretations and the service-authentication decision |

## 6. Decision status

| ID | Topic | Status |
|---|---|---|
| D-21 | Matching approach | **Decided 30 Nov 2026:** v2.2 deterministic rules engine |
| D-26 | Behaviour when rule evaluation fails | **Decided 30 Nov 2026:** failed run with error reference; no fallback or alternative engine |
| D-04, D-05 | Mandatory rules, preferences, weights | **Decided by v2.2 §9** (16 Nov 2026): fixed sequence, no weights |
| CFG-01 to CFG-12 | Configuration directions | **Confirmed with comments in Configuration Request v1.3** (BNCS); implemented with the v1.3 conditions ([BNCS_CFG_DIRECTIONS.md](BNCS_CFG_DIRECTIONS.md) §2A) |
| CFG-04 | Categories | **v1.3:** Agriculture & Food (`AGRICULTURE_FOOD`) active; second category Phase 2. D-02/CRQ-001 source goes in the closure package. |
| CFG-06 + CFG-11 | Attribute dictionary (cumin seeds, black pepper) | **Conditionally approved 31 Dec 2026 (APR-14, NEW-54):** 4 non-grade attributes built behind `MATCHING_DICTIONARY_ENABLED` (off by default, `0.8.0` / `v2.2-rules-r8`, PR #212); activation awaits BNCS file/hash verification |
| D-25 | Approver of record | **Decided:** Mohan Das, BNCS Product Authority |
| Q5 | Product type | **Decided by BNCS** (Mohan Das review comments on the attribute dictionary, December 2026): mandatory `product_type_code` (`CUMIN_SEEDS`, `BLACK_PEPPER`), exact-match gate, never Preferred, missing or mismatched `NOT_ELIGIBLE`. Implemented in rules `v2.2-rules-r3`. Recorded as CRQ-004. |
| APR-19 | Evidence condition | **BNCS: may proceed** (Mohan Das comments on the Decision and Approval Request): explicit, no default. Implemented in `supplier_selector`. Aryan to record it. |
| APR-18 | Evidence matched by IDs, not names | **Not implemented:** needs controlled evidence types and criterion IDs at the source first ([MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) O-11) |
| D-23 | Controlled values (category, unit) | Open for categories. The engine accepts both category lists and maps neither onto the other. Units are settled by CFG-03. |
| D-11 | Embedding model | **Closed, not approved** (BNCS, 8 Dec 2026; D-28). Semantic module removed (NEW-29). |
| TD-11 | Engine as its own Compose service | Approved with the stack (D-01, 30 Nov 2026) |
| D-20 | LLM | None in v0.1 |
