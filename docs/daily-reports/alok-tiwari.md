# Weekly reports — Alok Tiwari



AI Matching and Data Intelligence Engineer · Process, template and rules: [README.md](README.md)



Only Alok Tiwari writes in this file. Newest entry first.



<!-- Add new entries directly below this line. -->

## Week 5 - 23-27 November 2026

_Recorded late on 2026-12-03, with an AI coding agent from `git log`, ISSUES.md and the governance registers._

**Completed**
- None. I made no commits on any branch between 2026-11-22 and 2026-11-29.

**Meetings, reviews and coordination**
- None recorded.

**In progress**
- Re-basing the engine and `docs/ai/` on Baseline v2.2 - AUD-02, NEW-01, NEW-21 - waiting on D-21 (RSK-02 records that Week 5 ended with the engine still built around mandatory semantic scoring)

**Tests and validation**
- None.

**Blocked, dependencies and decisions needed**
- D-21 matching approach (v2.2 rules engine vs semantic hybrid) - waiting on BNCS via Aryan - since 2026-11-21 - [AUDIT_2026-11-21.md](../governance/AUDIT_2026-11-21.md) AUD-02 (decided 2026-11-30)
- `MatchRun`/`MatchResult` models and persister - waiting on Vishal - since 2026-11-16 - DEP-04 in [REGISTERS.md](../governance/REGISTERS.md)
- Removing the unrecorded embedding model default - with Ajendra - since 2026-11-21 - AUD-07, ISSUE-048

**Next week**
- Re-base the engine on v2.2 §9.2–§9.4 with D-26 failure handling, and rewrite `docs/ai/` and ARCHITECTURE §6 - NEW-01, NEW-21, ISSUE-048

## Week 4 - 16-20 November 2026

_Draft prepared with an AI coding agent on 2026-11-16, updated 2026-11-19; to be checked and completed after the Friday sprint review._

**Completed**
- C7 Week 1–3 foundation (contract, FastAPI app, preprocessing, Django client) - merged 2026-11-17 - PR #67
- Full engine pipeline: eligibility, hybrid scoring from versioned config, ranking, Python explainability; contract 0.2.0-proposed - drafted (uncommitted) - [backend/ai_matching/](../../backend/ai_matching/)
- Embedding provider for `sentence-transformers/all-MiniLM-L6-v2` (env-configured, lazy single load, offline-only by default) - drafted (uncommitted)
- Django `run_matching` service, result records + atomic persist/audit hand-off, weekly matching summary, BuyerRequirement adapter - drafted (uncommitted) - [backend/apps/matching/](../../backend/apps/matching/)

**Meetings, reviews and coordination**
- None.

**In progress**
- Contract review with Abhishek and Vishal - M6-AC6 - [MATCHING_CONTRACT.md](../ai/MATCHING_CONTRACT.md) not yet reviewed

**Tests and validation**
- `python -m pytest ai_matching/tests` -> 144 passed, 2 skipped (opt-in real-model tests)
- `RUN_REAL_MODEL_TESTS=1 … pytest ai_matching/tests/test_real_model.py` (offline, all-MiniLM-L6-v2) -> 2 passed
- `python manage.py test apps` -> 81 tests, OK
- `bandit -r ai_matching apps/matching -ll -ii` -> no issues reported
- Live smoke test, real model + synthetic test-only config: excluded candidate never ranked; model loaded once (~19 s), reused (~0.05 s)

**Blocked, dependencies and decisions needed**
- D-04 criteria / D-05 weights - waiting on BNCS (Gate 2, 20 Nov) - since 2026-10-26 - decision register
- D-11 model selected by me 2026-11-19 - needs Ajendra review and Aryan's ARCHITECTURE.md §9 record - since 2026-11-19
- Rules-only fallback conflict - waiting on Aryan → mentor/BNCS - since 2026-11-16 - [EVALUATION_AND_FALLBACK_DESIGN.md](../ai/EVALUATION_AND_FALLBACK_DESIGN.md)
- MatchRun/MatchResult models + persister - waiting on Vishal - since 2026-11-16 - not yet raised in channel

**Next week**
- Evaluation set with Harish; DRF matching endpoints with Abhishek - M6-AC7

_Correction 2026-12-03: the three items marked "drafted (uncommitted)" (engine pipeline, embedding provider, Django `run_matching` service) were committed on 2026-11-19 (`ae9884b`) and merged on 2026-11-21 in PR #72, together with the fixes for ISSUE-034, ISSUE-035 and the C7 part of ISSUE-045 (`e43edb3`). The repository-wide code audit (`ISSUES.md`, source of the `ISSUE-0xx` IDs) was committed on 2026-11-19 on branch `fix/issue-found` (`ebdd0cb`). The Gate 2 outcome (2026-11-20) is not yet recorded. Under D-21 (2026-11-30) the hybrid scoring and the embedding-model default described above were later withdrawn (PR #116)._

## Week 3 - 9-13 November 2026

_Recorded late on 2026-12-03, with an AI coding agent from `git log` and merged PRs._

**Completed**
- Scaffolded both C7 layers as placeholder modules marked "pending implementation approval": Django `backend/apps/matching/` and FastAPI `backend/ai_matching/` - merged 2026-11-11 - PR #43 (`cbcab2b`)

**Meetings, reviews and coordination**
- PR #43 merged by Aryan Ghai - 2026-11-11

**In progress**
- Week 3 duties (preprocessing, request builder, embedding-ready records, D-11 shortlist) - M6 - delivered in Week 4 (PR #67)

**Tests and validation**
- None. The scaffold contained placeholders only, with no tests.

**Blocked, dependencies and decisions needed**
- D-11 embedding model - waiting on mentor and Ajendra - since 2026-10-26 - decision register
- D-04 criteria / D-05 weights - waiting on BNCS - since 2026-10-26 - decision register

**Next week**
- Preprocessing, request builder and Django–engine client; D-11 shortlist - M6

## Week 2 - 2-6 November 2026

_Recorded late on 2026-12-03 in the weekly template. The daily entry of 2026-11-04 below remains as historical evidence._

**Completed**
- C7 two-component architecture (Django `apps/matching/` + FastAPI `ai_matching/`), pipeline and explicit-failure rule documented across AGENTS.md, ARCHITECTURE.md, MVP_FEATURES.md, README.md and the new `docs/ai/README.md` - merged 2026-11-05 - PR #13 (`3b894d8`)

**Meetings, reviews and coordination**
- PR #13 merged by Aryan Ghai - 2026-11-05

**In progress**
- Scaffolding of both C7 layers - M6 - completed in Week 3 (PR #43)

**Tests and validation**
- `git diff --stat` -> documentation-only changes (as recorded in the 2026-11-04 entry)

**Blocked, dependencies and decisions needed**
- D-11 embedding model - waiting on mentor and Ajendra - since 2026-10-26 - decision register
- D-04 criteria / D-05 weights - waiting on BNCS - since 2026-10-26 - decision register

**Next week**
- Scaffold `backend/apps/matching/` and `backend/ai_matching/` - M6

## 2026-11-04 · Wed · Week 2



**Completed**

- Aligned C7 AI Matching architecture and documentation across the repository — drafted — [AGENTS.md](../../AGENTS.md), [ARCHITECTURE.md](../ARCHITECTURE.md), [MVP_FEATURES.md](../MVP_FEATURES.md), [README.md](../../README.md), and [docs/ai/README.md](../ai/README.md)

- Formalized C7 two-component architecture (Django integration layer `backend/apps/matching/` + FastAPI AI matching engine `backend/ai_matching/`) and target folder structure

- Documented 9-step matching pipeline, mandatory eligibility hard gates, mandatory semantic matching, and explicit failure policy (no silent fallback)



**In progress**

- Scaffolding of Component A (`apps/matching/`) and Component B (`ai_matching/`) — M6 / M7 — awaiting phase start



**Tests and validation**

- `git diff --stat` → documentation updates verified with zero unrelated modifications



**Blocked, dependencies and decisions needed**

- D-11 (Embedding model selection) — waiting on mentor and team review — since 2026-10-26 — tracked in decision register

- D-15 (Matching engine deployment arrangement) — waiting on team confirmation — since 2026-10-26 — tracked in decision register

- D-03 / D-05 / D-06 (Mandatory eligibility criteria & scoring weights) — waiting on BNCS — since 2026-10-26 — tracked in decision register



**Next**

- Begin implementation scaffolding of `backend/apps/matching/` and `backend/ai_matching/` once authorized — M6, M7

## Week 1 - 26-30 October 2026

_Recorded late on 2026-12-03, with an AI coding agent from `git log`._

**Completed**
- Initial AI matching service structure (`ai-matching-service/`, placeholder files) - submitted 2026-10-28, not merged into `main` - PR #4 (`83859a0`)
- Proposal for a FastAPI hybrid matching service (`docs/ai/FASTAPI_HYBRID_MATCHING_PROPOSAL.md`) - submitted 2026-10-29, not merged into `main` - PR #6 (`00d3c55`)

**Meetings, reviews and coordination**
- None recorded.

**In progress**
- Matching contracts and pipeline documentation (AGENTS.md C7 Week 1) - M6 - completed in Week 2 (PR #13)

**Tests and validation**
- None.

**Blocked, dependencies and decisions needed**
- D-11 embedding model - open in ARCHITECTURE.md §9 - since 2026-10-26 - decision register
- D-04 criteria / D-05 weights - waiting on BNCS - since 2026-10-26 - decision register

**Next week**
- Align the C7 architecture and documentation across the repository - M6
