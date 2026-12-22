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
| A safe failure message is shown | `matching_service.SAFE_FAILURE_MESSAGE`. It exposes no internals or payload values. `POST /api/v1/matching/runs/` returns the stored failed run (201) with that message and the reference (Abhishek, `test_engine_failure_is_a_stored_failed_run_with_a_safe_message`); Priyanka's UI displays them. |
| An authorised retry is allowed | `POST /api/v1/matching/runs/{id}/retry/` starts a new, independent run and never changes the original (`test_retry_after_failure_is_a_new_independent_run`). Who may retry is the `match_run` policy (Abhishek; Commercial Analyst and Reviewer, UNAPPROVED D-09). |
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

The semantic module was therefore removed from the engine (NEW-29): the similarity and provider code, the embedding settings, the semantic `/health` fields and the optional requirements file on 16 Dec 2026, and the last provider package on 22 Dec 2026, once Ajendra's `test_sec_19` no longer imported it.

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
- **End to end through the API** (22 Dec 2026, [TEST_REPORT_v1.3.md](TEST_REPORT_v1.3.md) §5): `POST /api/v1/matching/runs/` with the real engine in-process stores the run and results, and a Reviewer-confirmed failure turns `UNKNOWN` evidence into `FAIL` (`apps/matching/tests/test_confirmed_failure_flow.py`).

**Evaluation pack:** [EVALUATION_PACK.md](EVALUATION_PACK.md) (PR #158), the Deterministic Matching Engine Evaluation Pack for cumin seeds and black pepper, revised for the BNCS review of December 2026. It is **interim engine-level test evidence, not final acceptance evidence**. Its ELIGIBLE cases with preferences and its per-attribute PASS/FAIL/UNKNOWN cases are pending the attribute dictionary approval (P-01, P-02; v1.3-C6), and the end-to-end UI run for AC-25 is pending (P-04). Vishal's `seed_demo` now exists in `backend/` for the AC-25 demo dataset; structured criteria at the source are still open ([MATCHING_CONTRACT.md](MATCHING_CONTRACT.md) O-1).
