# Weekly reports — Alok Tiwari



AI Matching and Data Intelligence Engineer · Process, template and rules: [README.md](README.md)



Only Alok Tiwari writes in this file. Newest entry first.



<!-- Add new entries directly below this line. -->

## Week 8 - 14-18 December 2026

_In-progress draft, started with an AI coding agent on 2026-12-14 from the working tree of branch `fix/alok-week-7-bncs-alignment` (PR #130); updated 2026-12-16 from the working tree of branch `fix/alok-week8-implementation` (merged as PR #140), 2026-12-17 from the working tree of branch `chore/new-19-ruff-format`, 2026-12-22 from the working tree of branch `fix/alok-ai-matching-integration-updates` (after the programme week, once the co-owners' storage and API had merged; PR #157), 2026-12-24 from the working tree of branch `docs/alok-final-handover-2026-12-24` (after PR #165 merged), and again on 2026-12-24 from the working tree of branch `fix/alok-run-requirement-snapshot` (after PRs #168, #169, #172 and #174 merged), and 2026-12-25 from the working tree of branch `fix/alok-apr43-evidence-outcome` (after PRs #177, #179, #180 and #181 merged), then from branch `fix/alok-issues-2026-12-25` (on `main` at `1311507`, after PRs #182 to #193 merged)._

**Completed**
- 2027-01-02, NEW-42 final C7 documentation and evaluation pack update on branch `docs/alok-new-42-evaluation-handover` (from `main` at `bf73822`, after PR #212 and Abhishek's PR #214 merged):
  - Updated [EVALUATION_PACK.md](../ai/EVALUATION_PACK.md), [HANDOVER.md](../ai/HANDOVER.md), [README.md](../ai/README.md), and [TEST_REPORT_v1.3.md](../ai/TEST_REPORT_v1.3.md) to contract `0.8.0` and rules `v2.2-rules-r8`, documenting `NEW-50`, `NEW-51`, `NEW-40`, and `NEW-54` (`EV-27` to `EV-30`), with APR-14 activation cases (`P-01`, `P-02`) marked open for BNCS.
  - Updated `NEW-42` status in Alok's section of [ISSUES.md](../../ISSUES.md#alok-tiwari).
  - Verified full Docker Compose stack (`db`, `matching`, `backend`, `frontend`) locally on `main` (`dd20a6a`) with `seed_demo` and live `CUMIN_SEEDS` match run (`v2.2-rules-r8`).
- 2027-01-01, NEW-54 / APR-14 (BNCS 31 Dec 2026 direction) engine + contract implementation on branch `matching/new-54-dictionary-attributes`:
  - Bumped matching contract to `0.8.0` and rules to `v2.2-rules-r8` (`ai_matching/core/constants.py`, `apps/matching/schemas/matching_request.py`, `docs/ai/MATCHING_CONTRACT.md`).
  - Added `MATCHING_DICTIONARY_ENABLED` switch (`ai_matching/core/config.py`, **OFF by default**), returning `dictionary_version=""` when off and `"v0.9.2"` when on (`MatchResponse`, `MatchingResponsePayload`, `matching_service.py`).
  - Enforced the four conditionally approved non-grade dictionary v0.9.2 attributes (`spec.product_form`, `spec.packaging_type`, `spec.moisture_content`, `spec.extraneous_matter`), `PCT_MASS` `0.0–100.0` (max 1 decimal place, no rounding/conversion), `VALUE_MISSING` / `UNIT_MISMATCH` reason codes, and refusal of `spec.grade`, foreign matter, `AGF-A-001`, `AGF-A-007`, and unknown keys when active.
  - Added comprehensive switch ON/OFF, refusal, and per-attribute tests in `ai_matching/tests/test_eligibility.py` (`DictionaryAttributeTests`) and `apps/matching/tests/test_contract.py`; updated Alok's section in `ISSUES.md`.
- 2027-01-01, NEW-40 / APR-48 & NEW-39 engine + integration implementation on branch `matching/new-40-lab-validity`:
  - Bumped matching contract to `0.7.0` and rules to `v2.2-rules-r7` (`ai_matching/core/constants.py`, `apps/matching/schemas/matching_request.py`, `docs/ai/MATCHING_CONTRACT.md`).
  - Added `test_date` and `lot_number` to `EvidenceInput` / `EvidencePayload` and `lot_number` to `EvidenceCriterionInput` / `EvidenceCriterionPayload`, wired through `request_builder.py`, `supplier_selector.py`, and `preprocessing.py`.
  - Implemented 90-day laboratory report `test_date` validity (day 0 to 90 current; day 91+ `EVIDENCE_EXPIRED`; future `test_date` invalid/UNKNOWN), tested `lot_number` scoping (`EVIDENCE_SCOPE_MISMATCH`), and `MISSING_EVIDENCE` reason code in `ai_matching/services/eligibility.py`.
  - Added unit and round-trip contract tests in `ai_matching/tests/test_eligibility.py`, `apps/matching/tests/test_contract.py`, and `apps/matching/tests/test_confirmed_failure_flow.py`; updated `ISSUES.md` (NEW-34/NEW-39/NEW-40 notes).
- 2026-12-31, after PR #204 merged (NEW-50 / APR-46 persister follow-up on branch `matching/new-50-persister`):
  - Updated `DjangoMatchRunPersister.save_run()` (`backend/apps/matching/services/persister.py`), `result_handler.py`, `matching_service.py`, and `supplier_selector.py` so every saved `MatchRun` records `contract_version` (`0.5.0`) and `dictionary_version` (`""` until APR-14) and every saved `MatchResult` records `supplier_snapshot`, `product_snapshot`, and `evidence_snapshot` (including fallback loading from `EvidenceItem` when `MatchRunRecord` is constructed directly, e.g. by `seed_demo`).
  - Kept `MatchResult.objects.bulk_create()` inside `transaction.atomic()` with `_validate_result_snapshots()` running `MatchResult.save()` snapshot consistency checks beforehand so query counts remain constant.
  - Added tests in `backend/apps/matching/tests/test_requirement_snapshot.py` (`ResultSnapshotAndValidationTests`). PR #207 merged.
- 2026-12-23 to 2026-12-24, after the programme week:
  - BNCS Q5 product type exact-match gate and APR-19 (no default evidence condition) in the engine and the Django integration: contract `0.5.0`, rules `v2.2-rules-r3`, EV-18 in the evaluation pack. Abhishek's and Harish's test fixtures were updated in the same PR with their approval (fixture lines only). PR #165, merged (merge commit `50006af`). See [ISSUES.md](../../ISSUES.md#alok-tiwari).
  - Post-merge regression of contract `0.5.0` on `main` at `c54f264`. See [TEST_REPORT_v1.3.md](../ai/TEST_REPORT_v1.3.md) §6.
  - Handover notes for the matching workstream, with the carry-forward list for after the dictionary approval, and the `docs/ai/` status lines updated for the merge of PR #165. PR #168, merged; NEW-19 formatting line, PR #169, merged. See [HANDOVER.md](../ai/HANDOVER.md).
  - ISSUE-008 / ISSUE-042, my part: each new match run, completed or failed, is now linked to the stored copy of its requirement version (`MatchRun.requirement_snapshot`), in the same transaction as the run and its audit event, as Aryan asked in his review of Vishal's PR #174. The change is in Vishal's `persister.py`, with his approval; no contract change. PR #177, merged. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- 2026-12-22, follow-up after the co-owners' work merged on `main` (`6f81990`). PR #157, merged.
  - NEW-29 closed: the last `ai_matching/providers/` package deleted after Ajendra's `test_sec_19` stopped importing it and Abhishek removed the `EMBEDDING_*` lines; a test now fails if a provider, `sentence_transformers` or `trust_remote_code` comes back. Both acceptance boxes ticked. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
  - Integration checked: Abhishek's match-run API (with retry, dispositions and the NEW-28 Reviewer action) and Vishal's storage and persister work with my matching services and the engine with no change to my code. Evidence in [TEST_REPORT_v1.3.md](../ai/TEST_REPORT_v1.3.md) §5.
  - NEW-28: the two co-owner acceptance boxes ticked from their passing tests; only Priyanka's UI control remains. NEW-30 and NEW-31 notes, my dependency list, `docs/ai/` (README, MATCHING_CONTRACT, BNCS_CFG_DIRECTIONS, EVALUATION_AND_FALLBACK_DESIGN, EMBEDDING_MODEL_SELECTION) and ARCHITECTURE §6 updated to what is now on `main`.
- 2026-12-24, engine service token (TD-13, ISSUE-048), engine side: `POST /match` now requires `X-Engine-Token` equal to `MATCHING_INTERNAL_TOKEN` (constant-time compare, no default, 401 `engine_token_rejected` otherwise, never logged; `/health` open). Test-only header changes in Abhishek's and Harish's test files with their approval; existing assertions kept; new missing/invalid token cases. Contract `0.5.0` unchanged (header only). Tests: engine 193 passed (13 new); engine-calling Django suites 46 passed; CI QA suites 277 passed, 12 skipped, 0 failed; negative check confirmed. PR #181, merged after Abhishek's Django client and Compose PR #180. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- 2026-12-25, APR-43 clarification 1 (approved by BNCS on 25 Dec 2026), engine: a document with a Reviewer-confirmed failure never satisfies an evidence criterion, and the criterion is FAIL only when every document of that type has one; otherwise UNKNOWN. Preferred evidence follows the same rule. Rules `v2.2-rules-r4`, contract `0.5.0` unchanged. One assertion in Abhishek's `test_confirmed_failure_flow.py` changed from PASS to FAIL with his approval. PR #185, merged. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- 2026-12-25, NEW-34 / APR-15, engine: a declaration permission no longer stands in for the evidence assurance level; a criterion with no `verification` is UNKNOWN (required and preferred). Rules `v2.2-rules-r5`, contract `0.5.0` unchanged; evaluation pack EV-14 states the presence level. No other member's file changed. PR #186, merged after PR #185 and Abhishek's Ready gate PR #183. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- 2026-12-31, `NEW-51` (APR-20 A7, branch `matching/new-51-reason-codes`): added optional `reason_code` (`str | None = None`) on `mandatory_findings[]` across engine (`ai_matching/core/constants.py`, `services/eligibility.py`, `schemas/result.py`, `services/matching_pipeline.py`) and Django integration (`apps/matching/schemas/matching_request.py`, `matching_response.py`, `services/result_handler.py`), bumping contract to `0.6.0` and rules to `v2.2-rules-r6`. Missing candidate `product_type_code` emits `PRODUCT_TYPE_MISSING`; invalid or different emits `PRODUCT_TYPE_MISMATCH`; candidates are never excluded for product type. Added/updated tests in `test_evaluation_pack.py`, `test_contract.py`, `test_evaluation_pack_api.py`, and `test_views.py`, and updated `docs/ai/` (`MATCHING_CONTRACT.md`, `README.md`, `HANDOVER.md`, `EVALUATION_PACK.md`) and `ISSUES.md`. Not run locally (no pytest/venv installed in this environment); to be verified in CI / local venv. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- 2026-12-25, after all of the above merged (`main` at `1311507`), from Aryan's list of work with no blocker: the engine now uses the approved APR-16 text for an inactive category, both for a candidate left out and for a refused requirement (NEW-47, my part); the four inactive category codes are confirmed as the registry's (`MINERALS_METALS`, `MARINE_PRODUCTS`, `CHEMICALS`, `PETROLEUM_PRODUCTS`), the engine's own codes now equal them, and a test fails if they drift (NEW-04, my part); HANDOVER §6 and §8 corrected now that APR-43 and APR-15 are built; certificate storage agreed with Adrika: each certificate is an `EvidenceItem` linked to the product (ISSUE-030, my part); final regression on `main` in [TEST_REPORT_v1.3.md](../ai/TEST_REPORT_v1.3.md) §7. No rule result changes, so the rules version stays `v2.2-rules-r5`. PR from branch `fix/alok-issues-2026-12-25`. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- v1.3-C8 post-merge regression run on `main` at `379b814` after PR #130 merged, and the versions finalised: contract `0.4.0`, rules `v2.2-rules-r2` (no rule or field change). PR #140, merged. See [TEST_REPORT_v1.3.md](../ai/TEST_REPORT_v1.3.md) §4. NEW-30 resolved; NEW-31 resolved (PR #130 merged).
- NEW-29: the unapproved semantic module removed from the engine (similarity and provider code, embedding settings and exceptions, embedding-ready text, semantic `/health` fields, optional requirements file and their tests); `docs/ai/` and ARCHITECTURE §6 updated. PR #140, merged; closed on 2026-12-22 (above). See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- Closure-package references in `docs/ai/` corrected: the D-02/CRQ-001 source PDF is already in `docs/source-documents/`, and the v1.3 approval is recorded as 14 Dec 2026, `CFG-v1.3-CONF-01`. 2026-12-16. See [BNCS_CFG_DIRECTIONS.md](../ai/BNCS_CFG_DIRECTIONS.md) §2A.
- NEW-19, my part: `ruff format ai_matching apps/matching` (36 files, formatting only, no logic change), 2026-12-17; formatting-only PR merged. On 2026-12-22 one line in `apps/matching/tests/test_services.py` needs formatting again after the `price_unit` change; it goes in a separate formatting-only PR. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- BNCS Configuration Request v1.3 conditions implemented. PR #130, merged. See [BNCS_CFG_DIRECTIONS.md](../ai/BNCS_CFG_DIRECTIONS.md) §2A.
  - Agriculture & Food (`AGRICULTURE_FOOD`) is the only active category. Phase 2 requirements are blocked before a run; Phase 2 candidates are reported as not included, never a Category Fail.
  - Readiness comes from the latest Review Complete assessment linked to the exact product.
  - An evidence criterion with no assurance level gives Unknown.
  - Complete = Active through the versioned mapping `mvp-supplier-status-v1`.
- BNCS v1.3 decision recorded verbatim; contract, README, PREPROCESSING, ARCHITECTURE §6 and my ISSUES.md section updated. Drafted. See [MATCHING_CONTRACT.md](../ai/MATCHING_CONTRACT.md).
- CFG-06/CFG-11 dictionary skeleton with stable IDs for cumin seeds and black pepper, for Adrika to complete. Drafted. See [ATTRIBUTE_DICTIONARY_PROPOSAL.md](../ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md).
- Pre-merge test report for the v1.3 closure package. Drafted. See [TEST_REPORT_v1.3.md](../ai/TEST_REPORT_v1.3.md).

**Meetings, reviews and coordination**
- Technical reviews of Adrika's attribute dictionary and BNCS approval sheet for cumin seeds and black pepper, 2026-12-23 to 2026-12-24. My v0.9 sign-off (23 Dec) was returned by BNCS (Mohan Das) with changes required and withdrawn; my v0.9.1 delta review gave changes required (four technical corrections); for the v0.9.2 FINAL files I issued a technical sign-off on 24 Dec and sent it to Aryan: APPROVED WITH CONDITIONS, technical compatibility only, identified by file name and SHA-256, against `main` at `c54f264`. BNCS has not approved the dictionary. See [TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md](../ai/TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md).
- Technical reviews on 2026-12-24, each checked against the code on `main` and the BNCS record of 23 Dec:
  - Adrika's NEW-32 / APR-14 dictionary approval pack: six technical points (APR-45 reason-code conflict as an explicit BNCS question, my sign-off's condition IDs, the source of the black pepper values, APR-42 wording, the two known editorial errors in the dictionary, one stray line). All fixed in her revised draft; no further technical comments.
  - Adrika's NEW-15 / APR-20 matching acceptance criteria (v1.0 to v1.2): product type is an engine rule, not a prefilter; preferences only for ELIGIBLE candidates; M6-AC6 matched to the stored `MatchRun` fields; the APR-42, APR-43 and APR-15 points; wrong-lot evidence pending; the requirement version status after PRs #172 and #174; retry wording. All fixed in v1.2; no further technical comments.
  - Vishal's NEW-04 / ISSUE-030 branch: approved from the matching side (category codes recognised by the engine, unit spellings equal to the engine's aliases, a blank origin read as missing); suggested recording certificates as evidence items, for Adrika and BNCS to decide.
  - Harish's QA closure work (PR #171, already merged): EV-18, D-26 retry and Reviewer disposition tests checked; noted that a live cumin or black pepper candidate cannot be ELIGIBLE before APR-14.
- 2026-12-25: checked Abhishek's TD-13 Django client and Compose change (PR #180) on `main` after the merge: header and variable names agree with the engine, the token is sent only as a header and never logged, a 401 becomes a Failed run (D-26), and Compose refuses to start without the token for both `backend` and `matching`. No issues found. Proposed recommended answers to the three APR-43 clarifications, which BNCS approved on 25 Dec. Reviewed Aryan's PR #184 (APR-43 record, TD-14, engine token in the setup guide): approved, with two minor points (Ajendra's review now done; one merge date). Reviewed Abhishek's PR #183 (NEW-34 Ready gate): approved; ran it on a copy with the matching and QA suites; noted that the engine change is rules r5, not r4, and that one line in my test file was changed without tagging me.
- Reviewed Adrika's attribute dictionary proposal v0.3 for cumin seeds and black pepper and the BNCS decision sheet against the engine contract (product codes confirmed in v1.3, built-in fields not dictionary attributes, reserved IDs AGF-C-002 to 006, built-in field citation), 2026-12-16 to 2026-12-17. Her final citation-corrected version of 17 Dec is ready for BNCS; not approved.
- Matching Evaluation Pack draft (27 synthetic cases for cumin seeds and black pepper) reviewed by Harish and Aryan, 2026-12-17: cases and expected results consistent, four revisions requested (reference existing boundary and CFG-01 tests, shuffled-order EV-26, engine versus API level for EV-22/EV-23, reproducibility details). All four applied in a revised draft and re-run locally (14 tests, 56 subtests passed). BNCS then reviewed it and required changes; the revised pack and its tests are in the repository as interim engine-level evidence in PR #158 ([EVALUATION_PACK.md](../ai/EVALUATION_PACK.md)).
- Reviewed Vishal's `DjangoMatchRunPersister` against my `MatchRunRecord` hand-off (every field stored) and Abhishek's match-run API against my services (linked assessments, persister, D-26 failed run and retry), 2026-12-18 to 2026-12-22. Abhishek raised a CFG-01 policy question (document-level versus per-criterion confirmed failure), recorded in ISSUES.md for Aryan.

**In progress**
- Attribute dictionary for cumin seeds and black pepper: v0.9.2 with my technical sign-off, awaiting BNCS approval (D-29, v1.3-C6). The implementation after approval is listed in [HANDOVER.md](../ai/HANDOVER.md) §6.
- Matching Evaluation Pack: in the repository as interim engine-level evidence (PR #158, merged; [EVALUATION_PACK.md](../ai/EVALUATION_PACK.md)); the ELIGIBLE and per-attribute cases are pending the dictionary approval (P-01, P-02), so the final rerun and resubmission (NEW-42) wait for APR-14

**Tests and validation**
- 2026-12-14, PR #130 branch before merge: `pytest ai_matching/tests` -> 195 passed, 2 skipped; `apps/matching` -> 114 passed; `apps` -> 289 passed
- 2026-12-16, `main` at `379b814` (post-merge): `pytest ai_matching/tests` -> 197 passed, 2 skipped; `REQUIRE_ENGINE_TESTS=1 pytest --ds=config.settings apps/matching` (SQLite) -> 115 passed; `pytest --ds=config.settings apps` (SQLite) -> 295 passed; `ruff check ai_matching apps/matching` -> All checks passed
- 2026-12-16, after finalising versions and NEW-29: `pytest ai_matching/tests` -> 158 passed, 0 skipped; `apps/matching` -> 115 passed; `apps/matching` + `test_security_posture.py` -> 177 passed; `apps` -> 295 passed; named PASS 4, FAIL 3, UNKNOWN 18, D-26 3 + 14 tests passed; `ruff check` -> All checks passed
- 2026-12-17, `chore/new-19-ruff-format` after PR #140 merged: before formatting `pytest ai_matching/tests` -> 158 passed, `apps` -> 295 passed; `ruff format ai_matching apps/matching` -> 36 files reformatted; after it `ruff format --check` -> 54 files already formatted, `ruff check` -> All checks passed, `ai_matching/tests` -> 158 passed, `apps/matching` + `test_security_posture.py` -> 177 passed, `apps` -> 295 passed
- 2026-12-22, `main` at `6f81990` before my changes: `pytest ai_matching/tests` -> 158 passed; `apps/matching` + `test_security_posture.py` -> 226 passed; `apps` -> 380 passed (Ruff 0.17.8, SQLite, `REQUIRE_ENGINE_TESTS=1`)
- 2026-12-22, after removing `providers/` and updating the docs: `ruff check` on my matching code -> All checks passed; `ai_matching/tests` -> 158 passed; integration suites (`test_api`, `test_confirmed_failure_flow`, `test_persistence`, `test_dispositions_api`, `test_contract`) -> 73 passed, none skipped; `apps/registry/tests/test_confirm_failure_api.py` -> 14 passed; `apps/matching` + `test_security_posture.py` -> 226 passed; `apps` -> 380 passed; NEW-29 negative check failed as expected with a temporary provider file and passed once removed
- 2026-12-23, PR #165 branch after merging `main` at `d3f38d5`: `pytest ai_matching/tests` -> 180 passed; `apps` -> 425 passed; QA suites -> 268 passed, 20 skipped, 1 failed (`[unreachable]`, Windows only); `manage.py check` -> no issues; `makemigrations --check` -> no changes; `ruff check` -> passed
- 2026-12-24, `main` at `c54f264` after PR #165 merged: `pytest ai_matching/tests` -> 180 passed; evaluation pack 19 passed (engine) and 10 passed (application); `apps/matching` -> 179 passed; `apps` -> 425 passed; QA suites -> 268 passed, 20 skipped, 1 failed (same `[unreachable]` case); `manage.py check` -> no issues; `makemigrations --check` -> no changes; `ruff check` -> All checks passed. See [TEST_REPORT_v1.3.md](../ai/TEST_REPORT_v1.3.md) §6.
- 2026-12-24, branch `fix/alok-run-requirement-snapshot` from `main` at `adc8a1b`: `apps/matching/tests/test_requirement_snapshot.py` -> 7 passed (negative check: with the link set to `None`, 4 failed; restored, 7 passed); `pytest ai_matching/tests` -> 180 passed; `apps` -> 462 passed, 3 skipped, 1 failed (Vishal's `BackfillTests`, a SQLite-only limitation of `schema_editor()` inside a transaction, not the persister); CI QA suites -> 275 passed, 12 skipped, 0 failed; `ruff check` and `ruff format --check` -> passed; `makemigrations --check` -> no changes. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- 2026-12-25, branch `fix/alok-apr43-evidence-outcome` from `main` at `feb4c57`: `pytest ai_matching/tests` -> 201 passed (8 new); `apps/matching` + `test_security_posture.py` -> 257 passed; `apps` -> 474 passed, 13 skipped, 0 failed; CI QA suites -> 277 passed, 12 skipped, 0 failed; `ruff check` and `ruff format --check` on the changed files -> passed; `makemigrations --check` -> no changes; `manage.py check` -> no issues. See [ISSUES.md](../../ISSUES.md#alok-tiwari).
- 2026-12-25, branch `fix/alok-new34-assurance-input` on top of the r4 branch: `pytest ai_matching/tests` -> 204 passed; `apps` -> 474 passed, 13 skipped, 0 failed; CI QA suites -> 277 passed, 12 skipped, 0 failed; `ruff check` and `ruff format` on the changed files -> passed. Abhishek's PR #183 checked on a copy with it applied: `apps/demand` + `apps/matching` + QA suites -> 527 passed, 16 skipped, 0 failed.
- 2026-12-31 (`NEW-51` on `matching/new-51-reason-codes`): tests and Ruff not run locally (no `pytest` / `ruff` installed in local Python environment). Ready to run in local venv / CI.
- 2026-12-25, final regression ([TEST_REPORT_v1.3.md](../ai/TEST_REPORT_v1.3.md) §7). On `main` at `1311507`: `pytest ai_matching/tests` -> 204 passed; evaluation pack 19 passed (engine) and 10 passed (application); `apps/matching` -> 207 passed; `apps` -> 516 passed, 14 skipped, 2 failed; CI QA suites -> 306 passed, 7 skipped, 0 failed; `manage.py check`, `makemigrations --check` and `ruff` -> clean. With branch `fix/alok-issues-2026-12-25`: engine -> 206 passed; `test_contract.py` -> 31 passed; evaluation pack 19 and 10 passed; `apps` -> 519 passed, 14 skipped, 3 failed; QA -> 306 passed, 7 skipped, 0 failed; checks clean. Every failure is in Vishal's dashboard tests, a different subset on each run (also 1, 2 and 1 failures in three runs of `apps/dashboard` alone on `main`); they do not use the matching code.
- Not run: PostgreSQL, Docker Compose, Playwright, the UI

**Blocked, dependencies and decisions needed**
- BNCS final acceptance of the finalised contract `0.4.0` and rules `v2.2-rules-r2` (v1.3-C8); Aryan records the contract (IF-05, IF-08) and sends the evidence.
- BNCS decisions on the cumin seeds and black pepper dictionary (v1.3-C6): needed for ELIGIBLE results and the evaluation pack. v0.9.2 carries my technical sign-off; BNCS approval is awaited.
- APR-18 (evidence matched by stable IDs in the engine): evidence links by ID now exist at the source (NEW-36, PR #182); the contract change waits for the controlled evidence type codes with the dictionary (APR-14).
- The 90-day laboratory-report rule and the tested lot in a confirmation's scope (NEW-40) and its reason code (APR-45): after APR-14.
- Done since the last entries: service authentication (ISSUE-048, TD-13; PRs #180, #181), the scope of a Reviewer-confirmed failure (APR-43 with the three 25 Dec clarifications; PRs #182, #185), the assurance level and declaration as separate inputs (APR-15, NEW-34; PRs #183, #186, #178). Aryan recorded BNCS Q5, APR-19 and contract `0.5.0` (24 Dec) and records the APR-43 clarifications in PR #184 (open on 25 Dec; I approved my section).

**Next week**
- None. The programme ends on 18 December; remaining items go into the handover pack.

## Week 7 - 7-11 December 2026

_Drafted with an AI coding agent on 2026-12-11 from the working tree of branch `fix/alok-week-7-bncs-alignment`; to be checked after the Friday sprint review. Updated 2026-12-14 (not yet merged): the CFG work is in review as PR #130, and the NEW-32 review is added._

**Completed**
- Matching rules updated to the BNCS configuration directions. In review, PR #130. See [eligibility.py](../../backend/ai_matching/services/eligibility.py) and [preprocessing.py](../../backend/ai_matching/services/preprocessing.py).
  - Evidence per CFG-01; canonical units per CFG-03; price range per CFG-07.
  - Monthly capacity and delivery window per CFG-08; lead time in days per CFG-09.
  - No mandatory export or language criterion per CFG-10; ISO alpha-2 countries per CFG-12.
  - Rules `v2.2-rules-r2-proposed`, contract `0.4.0-proposed`.
- CFG-05 candidate prefilter: only Active suppliers, non-archived products and a latest Review Complete `READY_FOR_MATCHING` assessment enter a run. The rest are reported on the run record and audit event as not included, and the engine refuses any other candidate. In review, PR #130. See [supplier_selector.py](../../backend/apps/matching/services/supplier_selector.py) and [result_handler.py](../../backend/apps/matching/services/result_handler.py).
- BNCS response recorded verbatim with per-item implementation status; attribute dictionary proposal drafted for Adrika (CFG-06/CFG-11, marked Proposed); `docs/ai/`, ARCHITECTURE §6.1–§6.3 and my ISSUES.md section updated. In review, PR #130. See [BNCS_CFG_DIRECTIONS.md](../ai/BNCS_CFG_DIRECTIONS.md).

**Meetings, reviews and coordination**
- Reviewed Adrika's NEW-32 Frozen Shrimp attribute dictionary draft against the engine contract and sent technical feedback (category scope, `spec.*` keys, built-in fields, units, count grade, evidence assurance level), 2026-12-11.

**In progress**
- CFG-06/CFG-11 attribute dictionary with Adrika for BNCS approval - [proposal](../ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md)
- NEW-19 formatting-only PR (`ruff format`, 42 files) - to follow the logic PR (AGENTS §G)

**Tests and validation**
- `pytest ai_matching/tests` -> 188 passed, 2 skipped (opt-in real-model tests); worked examples A–C unchanged
- `REQUIRE_ENGINE_TESTS=1 pytest --ds=config.settings apps/matching` (SQLite) -> 101 passed
- `pytest --ds=config.settings apps` (SQLite) -> 276 passed
- `ruff check ai_matching apps/matching` -> All checks passed; `ruff format --check ai_matching apps/matching` -> 42 files would be reformatted (NEW-19)
- Not run: PostgreSQL, Docker Compose, Playwright

**Blocked, dependencies and decisions needed**
- Price-unit field, supplier Active state, product archive state, Reviewer-confirmed evidence failure storage, `MatchRun` storage - waiting on Vishal - since 2026-12-11 (DEP-04 since 2026-11-16) - [ISSUES.md](../../ISSUES.md#alok-tiwari) "CFG dependencies"
- Matching endpoint, authorised retry, Reviewer confirmed-failure action - waiting on Abhishek - since 2026-12-11 - same
- Configuration v1.3, active demo categories (CFG-04) - waiting on Adrika and BNCS - since 2026-12-11 - [BNCS_CFG_DIRECTIONS.md](../ai/BNCS_CFG_DIRECTIONS.md)
- Service authentication decision (ISSUE-048) - waiting on Ajendra and Abhishek - since 2026-12-03 - MATCHING_CONTRACT O-3

**Next week**
- Raise the CFG logic PR, then the NEW-19 formatting PR; finalise the attribute dictionary with Adrika; evaluation dataset with Harish (M11-AC8)

## Week 6 - 30 November-4 December 2026

_Recorded late on 2026-12-11, with an AI coding agent from the session record and commits `911c2af` and `30dbdc3` on `fix/ai-resolve-issue`._

**Completed**
- Matching engine re-based on the Baseline v2.2 deterministic rules engine (D-21) with D-26 failure handling; hybrid scoring, weights and the mandatory semantic stage removed; contract `0.3.0-proposed`, rules `v2.2-rules-r1` - in review - PR #116 (`911c2af`) - NEW-01, NEW-21 resolved, ISSUE-048 partly resolved
- PR #116 branch rebased onto `main`; ARCHITECTURE.md §6.3 conflict resolved keeping my section - 2026-12-03 - PR #116
- Weekly reports for Weeks 1–5 recorded late and my ISSUES.md section updated - 2026-12-03 - `30dbdc3`
- Fixed Harish's GitHub issues #119 (run record trusted the engine's IDs) and #120 (malformed `warnings` crashed the run) - 2026-12-04 - on the PR #116 branch

**Meetings, reviews and coordination**
- Reviewed Adrika's draft BNCS Configuration Request against the engine and prepared corrections (notably: r1 treated unverified evidence as a pass) - 2026-12-04

**In progress**
- None.

**Tests and validation**
- 2026-12-03: `pytest ai_matching` -> 164 passed, 2 skipped; `REQUIRE_ENGINE_TESTS=1 pytest --ds=config.settings apps` -> 155 passed
- 2026-12-04, after #119/#120: `pytest --ds=config.settings` (backend) -> 332 passed, 3 skipped; `pytest ai_matching/tests` -> 164 passed, 2 skipped; `ruff check apps/matching ai_matching` -> All checks passed

**Blocked, dependencies and decisions needed**
- BNCS answers to the five rule interpretations - waiting on BNCS via Adrika and Aryan - since 2026-12-03 - answered in Week 7 (CFG directions)
- `MatchRun`/`MatchResult` storage - waiting on Vishal - since 2026-11-16 - DEP-04
- Matching endpoint and authorised retry - waiting on Abhishek - since 2026-12-03 - MATCHING_CONTRACT O-5

**Next week**
- Apply the BNCS configuration answers to the rules; evaluation dataset (M11-AC8); NEW-19 formatting PR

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
