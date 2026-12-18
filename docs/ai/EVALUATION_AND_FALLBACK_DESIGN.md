# Decision Boundary, Failure Behaviour and Evaluation

| | |
|---|---|
| **Status** | Updated for **D-21** and **D-26** (BNCS, recorded 30 Nov 2026). The earlier "fallback policy" conflict is closed. |
| **Owner** | Alok Tiwari (C7). Evaluation cases are built with Harish (C8). |
| **Requirements** | Baseline v2.2 §9, §11, §14.2, AC-12 to AC-18, AC-23; MVP_FEATURES M6-AC5 (as corrected), M6-AC7, M11-AC8 |

## 1. Decision boundary

| The engine may | The engine must not |
|---|---|
| Normalise data and flag missing information | Approve, reject or hold a supplier, or record any disposition (M7-AC4) |
| Apply the v2.2 §9.2 rules and give `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE` (§9.3) | Treat an unknown mandatory value as a pass (AC-14) |
| Report preferences as Met / Not Met / Unknown for ELIGIBLE results | Let a preference override a mandatory failure (AC-13) |
| Explain each result deterministically (§9.4) | Show a score, rank, weight or confidence percentage, or claim a verification or compliance status (§9.4, §10.1) |
| Fail explicitly, with an error reference and no results (D-26) | Return partial results, bypass a mandatory rule, or invoke any other engine |

Authorised humans record every disposition (v2.2 §8.3: Accept for Follow-up, Hold for Information, Reject).

## 2. The MVP engine and its failure behaviour

**Engine (D-21).** The MVP matching engine *is* the Baseline v2.2 deterministic rules engine. Rules-based matching is the **primary** and only matching path. There is no semantic stage, embedding, weight or hybrid score. The journey works with AI disabled, as v2.2 §14.2 requires.

**M6-AC5, as corrected on 30 Nov 2026,** prohibits a *secondary* "rules-only fallback". It does not prohibit the primary rules engine. Because the primary engine is already deterministic, there is nothing to fall back *from*, and no fallback or alternative engine exists.

**Failure (D-26).** If the engine can't complete deterministic rule evaluation, all of the following hold. Each line shows where it is implemented.

| Required behaviour | Where |
|---|---|
| The run is `Failed`, and **no** eligibility result is produced for **any** candidate | `matching_pipeline.run_pipeline` raises `RuleEvaluationError` and returns no partial results. `run_matching()` returns a failed outcome with `response=None`. |
| The input and rules versions are preserved | `MatchRunOutcome` and `MatchRunRecord` keep `requirement_version`, `rules_version`, `evaluation_date` and each candidate's `input_versions` |
| An audit event with an error reference is recorded | Every engine error envelope has a fresh `error_reference`. Django generates an `MRD-…` reference when the engine never answered. `persist_outcome()` writes the audit event, with its reference, in the same transaction as the run (`raise_on_error=True`). |
| A safe failure message is shown | `matching_service.SAFE_FAILURE_MESSAGE`. It exposes no internals or payload values. Abhishek's API and Priyanka's UI display it with the reference. |
| An authorised retry is allowed | A retry is a new, independent run. Nothing blocks it. Who may retry is the `match_run` policy (Abhishek). |
| No eligibility result, no mandatory-rule bypass, no alternative engine (semantic or otherwise), no disposition | Enforced by the pipeline, and checked again by Django's response parser (`engine` must be `deterministic_rules` and the rules version must match). Covered by tests. |

**Failures covered by automated tests:**
- forced rule-evaluation failure on the first or a later candidate;
- incomplete requirement;
- requirement not ready;
- invalid configured criterion;
- engine error envelope;
- timeout;
- unreachable engine;
- invalid JSON;
- a contract-violating body;
- an audit-write failure, which fails the store instead of saving a run without its audit event.

## 3. Semantic similarity: not approved, removed

v2.2 §3 lists "semantic similarity suggestion with explicit human confirmation" as a ***Could***. **BNCS did not approve it** (8 Dec 2026, D-28), and D-11 is closed with no model selected.

The semantic module was therefore removed from the engine (NEW-29, 16 Dec 2026): the similarity and provider code, the embedding settings, the semantic `/health` fields and the optional requirements file. Only one unused loader remains in `providers/embedding_provider.py`, because Ajendra's `test_sec_19` imports it; nothing in the engine imports it, and it is deleted once that test changes.

There is nothing to fall back to and nothing to fall back from: the rules engine is the only engine (D-21, D-26).

## 4. Evaluation design (M6-AC7, M11-AC8, AC-25)

The synthetic evaluation set is built with Harish. Expected outcomes are written **before** a run and can't be changed after it.

| Case type | Purpose | Expected outcome |
|---|---|---|
| Eligible | Every mandatory criterion passes | `ELIGIBLE`; preferences shown as Met X of Y |
| Information required | A mandatory value is unknown or unresolved (expired evidence, a different unit, free text) | `INFORMATION_REQUIRED`; preferences not evaluated |
| Not eligible | A confirmed mandatory failure | `NOT_ELIGIBLE`; preferences not evaluated, even if all are met |
| Manipulated input | Oversized text, unknown fields, out-of-range numbers, invalid criteria | Rejected (422); no values echoed |
| Service failure | Engine down, timeout, forced rule failure | Failed run with an error reference and no results |

Results record the contract version, rules version and evaluation date. No accuracy claim goes beyond the set.

**Already covered by automated tests** (synthetic data; behaviour checks, not an accuracy evaluation):
- **v2.2 §11 worked examples A, B and C** reproduce exactly (`ai_matching/tests/test_pipeline.py::WorkedExampleTests`):
  - Example A: `ELIGIBLE`, with the ISO preference Met but shown as unverified;
  - Example B: `INFORMATION_REQUIRED`, with an expired report and an unconfirmed specification, and preferences not evaluated;
  - Example C: `NOT_ELIGIBLE` on MOQ.
- **AC-12 to AC-18** (`AcceptanceCriteriaTests`): the requirement gate; confirmed failure beats preferences; unknown gives information required; eligible with separate preferences; incompatible units give Unknown; incompatible currency or basis gives Unknown with nothing converted; versions retained.
- **Rule-level tests** (`test_eligibility.py`): category reference lists, units, evidence conditions and expiry dates, attribute comparisons, criterion validation.
- **Django ↔ engine round trip** (`apps/matching/tests/test_contract.py`).

**Still to do with Harish:** the labelled evaluation set mapped to v2.2 AC IDs, plus the AC-25 demo dataset. That dataset depends on Vishal's `seed_demo` in `backend/` and on structured criteria at the source ([MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) O-1).
