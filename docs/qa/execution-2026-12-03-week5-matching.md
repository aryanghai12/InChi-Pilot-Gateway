# Week 5 explainable matching: test cases, execution and findings

> **December 3 baseline.** These results describe the earlier implementation. See the [current retest](retest-2026-12-11.md) for results on merged main.

Owner: Harish Pal (QA). Responsibility window: Week 5, 23–27 November 2026 ("test false, missed, missing, manipulated and failure scenarios"). **Actual execution: 3 December 2026 (Week 6).** This is delayed execution, not backdated Week 5 evidence. No Week 5 matching tests were written or run during 23–27 November.

Branch: `qa/week5-6-matching-regression-baseline`, created from GitHub `main` at `0432d31` (merge of PR #105). The application source comes from `main`. This branch changes only QA tests, the QA runner, the CI test job and `docs/qa/`. No product code was changed.

## What exists to test (3 Dec 2026)

| Component | State on `main` | How it was tested |
|---|---|---|
| FastAPI engine `backend/ai_matching/` | Built, **not integrated**. It still implements the withdrawn hybrid design: semantic matching is mandatory and scores are weighted (NEW-01, D-21). The committed `criteria/v0-UNAPPROVED.json` has no weights, so every real call returns `503 stage_not_available`. | The real app and `run_pipeline`, with the engine team's own synthetic **test doubles**: an approved test configuration and a keyword embedder (`ai_matching/tests/factories.py`). The test weights are not proposed or approved values, and no weighting rule is asserted. |
| Django client `backend/apps/matching/` | Request builder, urllib client, response contract validation, `run_matching`, `persist_outcome` and audit. No models, views or URLs. | Stored registry and demand records, sent through the real engine in process, plus a local stub engine over real HTTP for failures. A recording persister stands in for the absent `MatchRun` model. |
| Match-run, disposition and results UI (M6-AC7, M7) | Absent. `/matching` only calls a non-existent `/api/v1/matching/runs/`. | Asserted absent, then reported as Blocked. Frontend failure behaviour is covered by Vitest (see Week 6, W6-F01). |

Expected behaviour comes from MVP_FEATURES M6/M7 and D-21/D-26 (as recorded in AGENTS.md and ISSUES.md), plus the engine contract. Where the engine still implements the withdrawn design, the D-21 expectation is asserted and the case fails visibly. There are no xfail markers.

## Test cases (`e2e/backend/test_week5_matching.py`)

Counts are collected pytest cases, after parametrisation.

| Area | Cases | What is asserted | Requirement |
|---|---:|---|---|
| False matches | 9 | A mandatory failure is never ranked, however similar the text. A unit, currency or capacity-period mismatch is Unknown, never a pass. Numeric boundaries are exact. A supplier-status rule is honoured. Category fit is evaluated with no explicit rule (D-21). | M6-AC1/AC2, D-21 |
| Missed matches | 15 | All 7 stored demand categories normalise. Aliases such as `pcs`, `Piece`, `IND`, ` india ` and `Quality-Certificate` keep a suitable candidate. With no threshold, 25 of 25 eligible candidates are ranked. Several products from one supplier are all ranked. Ranking is deterministic. | M6-AC1/AC4 |
| Missing or malformed inputs | 11 | Unknown values stay Unknown (null, never 0) and raise a warning. Missing evidence is "not proof of absence". A free-text rule needs a reviewer. An empty pool completes honestly. Missing contract fields and malformed JSON return a 422 envelope. | M6-AC2/AC3, M3-AC2 |
| Manipulated inputs | 29 | Forged result fields are rejected. So are zero, negative, NaN and infinite numbers, duplicate IDs, an unsupported key, operator or code, duplicate rule keys, and oversized or deeply nested rule values. Instruction text in a description cannot override a rule. Path traversal in `criteria_version` is refused. An unapproved configuration is refused, or labelled when explicitly allowed. Values are not echoed. Correlation-ID headers are sanitised. | M6-AC1/AC6, THREAT_MODEL T-DS-01, ISSUE-048 |
| Tampered engine results reaching Django | 15 | Existing shape guards (10 cases). Ranked candidates with a failed or Unknown mandatory criterion. Malformed list fields become a typed contract error. | M6-AC1/AC2, D-26 |
| Integration (database, engine, record) | 5 | Stored records go through the real engine into a run record with matching versions. A requirement that is not ready, or has no criteria version, is refused before any run. A response for another requirement, or naming an unsubmitted candidate, is rejected. | M5-AC2, M6-AC6 |
| Failure contract (D-26) | 13 | 7 transport and contract failures: unreachable, timeout, HTML 500, 503 envelope, invalid JSON, empty body, wrong contract. Each must give status `failed`, no results, preserved versions, an audit event (`failure`, error code, correlation ID, actor) and a safe message. Also: a malformed 200 body, authorised retry, embedding error, internal error, AI disabled under D-21, and no result lists in errors. | M6-AC5, D-26, M10 |
| Explainability | 8 | Rank, total and score line. "X of Y passed" equals the criterion results. Each non-pass criterion is named with its detail. Details quote the actual values. Warnings name the missing fields. The decision-support note is last. Semantic similarity is labelled "not a verified capability". The stored record equals the engine output. | M6-AC3, v2.2 §9.4 |
| Human decision | 3 | The engine output carries no decision or disposition field. No fallback mode exists. No match-run or disposition API is exposed. | M6-AC5, M7 |
| Blocked | 6 | `MatchRun` storage with status Failed, retry permission, disposition API (M7-AC1..AC5, and AC5 for Accepted), results UI, and v2.2 worked examples A–C. | M6/M7, NEW-01 |
| **Total** | **114** | | |

## Execution

The commands were run from the repository root. They used an isolated Python 3.12.0 virtual environment (`.cache/week5-venv`, ignored) with the repository's own pinned requirements: `backend/requirements-dev.txt`, `database/requirements.txt` and `backend/ai_matching/requirements-dev.txt`.

```powershell
.cache/week5-venv/Scripts/python.exe e2e/scripts/week5-6-qa.py
$env:DATABASE_URL = "<disposable synthetic PostgreSQL URL>"; .cache/week5-venv/Scripts/python.exe e2e/scripts/week5-6-qa.py --postgres
```

PostgreSQL was a disposable local `pgvector/pgvector:pg17` container (PostgreSQL 17.12) bound to 127.0.0.1 with a generated password. It was removed after each run. No shared database, `.env` or live server was used. The runner disables dotenv, generates the signing key in memory and sets `REQUIRE_ENGINE_TESTS=1`.

| Suite | SQLite: passed / failed / Blocked | PostgreSQL: passed / failed / Blocked |
|---|---:|---:|
| **Week 5 matching** (`test_week5_matching.py`) | **98 / 10 / 6** | **98 / 10 / 6** |
| Engine regression (`ai_matching/tests`) | 148 / 0 / 2 | 148 / 0 / 2 |
| Django matching regression (`apps/matching/tests`) | 63 / 0 / 0 | 63 / 0 / 0 |

0 errors. The 2 engine Blocked cases are the real-model tests: they need `RUN_REAL_MODEL_TESTS=1` and an embedding model, which is not decided (D-11) and not needed under D-21. The sanitised per-case results are in [archived evidence](https://github.com/aryanghai12/InChi-Pilot-Gateway/tree/8069cbe51d0e6c974a273116d287ef353f7c7f2c/docs/qa/evidence/week5-6) and the full-run totals are in the [Week 6 report](execution-2026-12-03-week6-regression.md#execution).

Corrections during execution: 4 cases first failed because of a QA helper bug (`criteria_version` was passed twice). The helper was fixed and none of those failures is counted as a product result.

## Failure-scenario coverage

| Scenario asked for | Covered by | Result |
|---|---|---|
| Engine error or unavailable dependency | unreachable, `stage_not_available_503`, `html_500`, embedding error, internal error | Pass. Each gives a failed run with no results and an audit event, and errors return the envelope without echoing values. |
| Timeout | `timeout` (0.3 s client and a 1 s stub) | Pass |
| Retrieval failure | Requirement not ready, missing criteria version | Pass (refused before a run). A candidate query does not exist yet (Vishal), so retrieval itself is **Blocked**. |
| Malformed response | invalid JSON, empty body, wrong contract version, shape tampering (10) | Pass |
| Malformed response with wrong field types | `warnings`, `explanation` or `criteria` not a list | **Fail, W5-04** |
| Tampered or misrouted result | Ranked candidate with a failed or Unknown rule; another requirement; unsubmitted candidate | **Fail, W5-02 and W5-03** |
| Fallback | No fallback mode, failure is not a partial result, authorised retry creates a new run | Pass. Retry permission is **Blocked** (no API). |
| AI disabled (D-21) | `ai_disabled_journey_still_completes_under_d21` | **Fail, NEW-01** (known) |
| Uncertain result | Unknown, unit or currency mismatch, free-text rule, missing evidence | Pass: Information Required, never ranked |

## Findings

| ID | Finding | Cases | Proposed severity | Owner | Status |
|---|---|---:|---|---|---|
| NEW-01 (known) | Category fit is not evaluated unless supplied as a criterion, so a Textiles product is **ranked** for an ELECTRONICS requirement. With no embedding provider, every run fails with `stage_not_available`, so the journey cannot work with AI disabled (D-21). | 2 | High (existing) | Alok | Confirmed by execution; already tracked; not re-raised |
| **W5-02** | `MatchingResponsePayload.from_dict` accepts a **ranked** candidate whose mandatory criterion is `fail` or `insufficient_data`. Django is the persistence boundary and has no other guard. Engine service authentication is still open (ISSUE-048). | 2 | Medium | Alok (with Abhishek) | Open on main; **fixed at open PR [#116](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/116) head** (§9.3 re-check rejects both bodies) |
| **W5-03** | The run record takes `requirement_id`, `requirement_version` and `criteria_version` from the engine response, not the request. A response for a different requirement, or one naming a candidate that was never submitted, is accepted as `completed`. | 2 | Medium | Alok | **[#119](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/119)**; still reproduces at the #116 head |
| **W5-04** | A 200 response whose `warnings`, `explanation` or `criteria` is not a list raises `TypeError` inside `from_dict`. `run_matching` catches only `MatchingEngineError`, so the exception escapes: no failed run and no audit event, contrary to D-26. | 4 | Medium | Alok | **[#120](https://github.com/aryanghai12/InChi-Pilot-Gateway/issues/120)**; at the #116 head only `warnings` still raises `TypeError` |

Each new finding has a failing automated case that shows the expected behaviour. Reproduction and evidence are in [defects.md](defects.md#week-5-6-findings-3-december-2026).

Observations that need confirmation and are **not** recorded as defects:

- **OBS-01** (addressed at the #116 head: failed runs get an `MRD-` error reference): a failed run's audit event needs an "error reference". When the caller passes no correlation ID, the event has `reason` = error code and an empty `correlation_id`. The engine's own generated correlation ID is discarded. Is the error code enough? (Alok, Abhishek)
- **OBS-02:** a `criteria_version` containing path characters is refused, but with 500 `engine_configuration_error` rather than a 4xx validation error. Nothing leaks.
- **OBS-03:** the Django validator accepts JSON `true` as `rank` 1, and does not reconcile `metrics` with the list lengths.
- **OBS-04:** the engine ranks candidates from archived or draft suppliers unless a `supplier_record_status` rule is supplied. Candidate selection is Vishal's query, which does not exist yet.

## Not covered

- Browser or E2E matching UI (none exists).
- Real embedding model (D-11 open; not needed after D-21).
- v2.2 worked examples A–C (the rules engine is not implemented).
- Concurrency of simultaneous runs.
- Performance at pilot volume.

Open PR #116 (v2.2 rules engine, contract `0.3.0-proposed`) removes engine internals this suite imports; the engine-level cases must be rebased onto that contract when it merges (see the [Week 6 second pass](execution-2026-12-03-week6-regression.md#second-pass-3-december-2026-root-cause-of-the-17-failures-and-blocking-ci)). The existing engine and Django matching tests by Alok (211 cases, all passing) cover contract shapes, the client, the request builder and the selector; those cases were not duplicated here.
