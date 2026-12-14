# BNCS decisions on AI matching — recorded 8 December 2026

> **Amended on 11 December 2026** by the [BNCS matching-configuration directions](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md). Structured, comparable contradictions may Fail automatically, and only a mandatory-evidence failure needs Reviewer confirmation (D-04). D-25 is decided. Candidate inclusion (D-29) is decided. Below, the "Gap" verdict on engine-recorded failures and actions 2, 4 and 5 are superseded. The rest is kept as recorded on 8 December. **14 December 2026:** BNCS confirmed Configuration Request v1.3 with comments ([record](BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)). The D-29 dictionary is now for cumin seeds and black pepper in Agriculture & Food.

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Recorded on** | 8 December 2026 (Week 7) |
| **Source** | BNCS's response to the pending AI-matching decisions, communicated to the coordinator as a written message. The message text is reproduced in §1 without changes to its substance. |
| **Approver of record** | BNCS. The message does not name the individual approver. D-25 (whether the v2.2 Product Authority, VBD + CPO, is the approver of record) is still open, and the message itself says the Product Authority structure needs clarification. |
| **Supersedes** | The earlier hybrid-scoring proposal (weighted preferences, semantic similarity, `v0-UNAPPROVED` weights) and any "rules-only fallback" architecture. |
| **Registered in** | [REGISTERS §1](REGISTERS.md#1-decision-register) (D-04, D-05, D-11, D-20, D-21, D-26, D-28, D-29), [MVP_FEATURES §12](../MVP_FEATURES.md#12-open-decisions), [ARCHITECTURE §9–§10](../ARCHITECTURE.md#9-technical-decision-record), [ISSUES.md](../../ISSUES.md) (NEW-28, NEW-29) |

## 1. Message as received

> We have received BNCS's response to the pending AI Matching decisions. The response clarifies the earlier D-04, D-05 and rules-only fallback questions. Please consider the previous hybrid-scoring proposal superseded by the following direction.
>
> **1. D-04 – Mandatory Eligibility Criteria.** BNCS has confirmed the eligibility logic:
> - Partial supplier specifications must be treated as Unknown.
> - Missing, expired or discrepant evidence remains Information Required.
> - A confirmed failure can only be recorded when an authorised Reviewer establishes an objective failure, with a mandatory reason and audit event.
>
> **2. D-05 – Preference Treatment.** BNCS has confirmed neutral deterministic ordering for eligible results.
> - No preference weights or hybrid scoring.
> - No ranking based on preference count.
> - No semantic similarity or derived scores.
> - No confidence percentages.
>
> **3. D-21 – Matching Engine and Failure Handling.** The MVP must adopt Baseline v2.2 and use a deterministic, rules-only matching engine, with no AI influence. If deterministic evaluation cannot be completed:
> - Mark the run as Failed.
> - Retain the input and rules versions.
> - Create an audit event and error reference.
> - Display a safe failure message and permit an authorised retry.
> - Do not generate an eligibility result or disposition.
> - Do not use an alternative engine, AI fallback or simplified-rules fallback.
>
> **4. AI Boundary.** The only proposed AI experiment is draft Mandarin translation. Semantic similarity is not approved. Any AI output must remain separate from source data, be labelled as a suggestion and require recorded human confirmation.
>
> **Implementation considerations:**
> - The earlier HTTP 503 dependency associated with pending D-05 hybrid-scoring approval should be reassessed against the newly confirmed rules-only direction. Please verify the existing `/match` behaviour and release conditions before making changes.
> - The category-specific technical attributes and candidate-inclusion rules must come from approved BNCS configuration; these should not be independently defined.
> - D-25 and the Product Authority structure still require clarification.
>
> Please align the implementation with these confirmed decisions and coordinate with Aryan regarding any remaining dependencies. We should avoid proceeding with the previously proposed weighted scoring, semantic matching or fallback architecture.

## 2. What changes against the existing record

| Item | Before (recorded 16–30 Nov 2026) | After (recorded 8 Dec 2026) | Register ID |
|---|---|---|---|
| Partial supplier specification | Not stated explicitly | **Unknown** (never Pass, never Fail) | D-04 |
| Missing, expired or discrepant evidence | v2.2 §9.2 rule 7: Unknown, never a confirmed failure | Unchanged: **Information Required** | D-04 |
| Confirmed failure | v2.2 §9.3: any confirmed Fail → NOT_ELIGIBLE, derived by the engine | **Only an authorised Reviewer** records a confirmed failure, with a mandatory reason and an audit event | D-04 (new condition) |
| Ordering of eligible results | No weights; preferences as Met X of Y | **Neutral deterministic ordering.** No ranking by preference count | D-05 |
| Semantic similarity | Optional, human-confirmed v2.2 §3 *Could* | **Not approved** | D-05, D-11, D-28 |
| Engine and failure handling | D-21 rules engine; D-26 failure rule | Reconfirmed. Adds "no AI influence" and "no simplified-rules fallback" | D-21, D-26 |
| AI experiments | One isolated v2.2 §14.2 experiment possible after Must scope | **Only draft Mandarin translation** is proposed. AI output is kept separate from source data, labelled a suggestion, and needs recorded human confirmation | D-20, D-28 |
| Category technical attributes and candidate-inclusion rules | Not decided; the engine accepts any `spec.*`, `export.*` or `language.*` key that a requirement supplies | Must come from **approved BNCS configuration**; the team must not define them | D-29 (open: configuration not yet supplied) |
| D-25, Product Authority | Open | Still open; clarification required | D-25 |

## 3. Verification against the code (8 Dec 2026, `origin/main` at `4a6bd9c`)

The message asks for the existing behaviour to be verified before changes are made. Checked by reading the source and running the engine suite (`python -m pytest ai_matching` → 164 passed, 2 skipped).

| BNCS point | What the merged code does (PR #116, merged 8 Dec) | Verdict |
|---|---|---|
| HTTP 503 tied to D-05 approval | `POST /match` no longer depends on unapproved weights: `scoring_config.py`, `criteria/v0-UNAPPROVED.json` and `StageNotAvailableError` were removed in #116. The only 503 left is `EmbeddingGenerationError` in the optional semantic module, which `/match` never calls. | **Resolved.** QA-008 closed. No release condition remains tied to D-05. |
| No weights, scores, percentages; neutral order | `matching_pipeline.py` sorts results by result category (Eligible, Information Required, Not Eligible), then `supplier_id`, then `candidate_id`. Preferences are reported only as Met X of Y and do not affect order. No score or percentage field in `schemas/result.py`. | **Met.** |
| Partial specification → Unknown | Free-text specification → Unknown. An undeclared attribute, a unit mismatch or a non-numeric value → Unknown. A declared value that does not meet the criterion → **FAIL**. | **Partly met.** See the next row. |
| Confirmed failure only by a Reviewer | `eligibility.py` returns `FAIL` for category, quantity/capacity, MOQ, lead time, commercial fit and configured attribute mismatches, and §9.3 then sets **NOT_ELIGIBLE** with no Reviewer action. There is no Reviewer fail-confirmation endpoint (M6–M7 APIs not built). | **Gap.** ISSUES.md **NEW-28** (Alok, with Abhishek, Vishal, Priyanka and Adrika). |
| Evidence missing, expired or discrepant → Information Required | `assess_evidence()` never returns a confirmed failure; unusable evidence gives Unknown, so the candidate is INFORMATION_REQUIRED. Expiry is judged against the run's evaluation date. | **Met.** |
| Failure handling (D-26) | Engine errors carry an `error_reference` and no partial results; the Django service marks the run failed with its versions and an `MRD-` reference and writes the run and audit event atomically. No storage model or API yet (DEP-04). | **Engine and service met; end to end not yet built.** |
| No AI influence; semantic similarity not approved | `/match` uses no model. The optional semantic module (`services/semantic_matcher.py`, `services/similarity.py`, `providers/`, `requirements-semantic.txt`, `semantic_library_available` in `/health`) is still in the code base. | **No AI influence on results.** Removal or fencing of the unapproved module: ISSUES.md **NEW-29** (Alok, Ajendra to review). |
| Attributes and inclusion rules from approved BNCS configuration | No approved configuration exists. `ATTRIBUTE_PREFIXES` accepts any `spec.*`, `export.*`, `language.*` key from the requirement; `supplier_selector.py` performs no inclusion filtering and sends `declared_attributes` empty, so these criteria are always Unknown. | **Open dependency on BNCS** (D-29, DEP-10). The team does not define the attributes. |

## 4. Actions

| # | Action | Owner | Tracked in |
|---|---|---|---|
| 1 | Register the decisions and update MVP_FEATURES, ARCHITECTURE, AGENTS and README | Aryan | This PR |
| 2 | Agree how an engine-detected mismatch is presented until a Reviewer confirms it (for example a "Fail – Reviewer confirmation required" finding that keeps the candidate out of ELIGIBLE but not yet NOT_ELIGIBLE), and the Reviewer action, reason and audit event that confirm it. Proposed wording goes to BNCS if it changes v2.2 §9.3 labels | Adrika (wording), Alok (engine), Abhishek (API, permission), Vishal (storage), Priyanka (UI) | NEW-28, NEW-15 |
| 3 | Remove or fence off the semantic module and its health fields | Alok, reviewed by Ajendra | NEW-29 |
| 4 | Request the approved category-specific attribute list and candidate-inclusion rules from BNCS | Aryan | D-29, DEP-10, escalation list |
| 5 | Ask BNCS to clarify D-25 and the Product Authority structure | Aryan | D-25 |
