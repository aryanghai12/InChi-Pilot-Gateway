# Weekly reports - Aryan Ghai

Technical Project Coordinator, Product Operations and Integration Governance. Process, template and rules: [README.md](README.md)

Only Aryan Ghai writes in this file. Newest report first.

<!-- Add new reports directly below this line. -->

## After Week 8 - 26 December 2026-2 January 2027

_BNCS allowed completion and handover until 3 January 2027 (D-30). This report follows the one for 21 to 25 December._

**Completed**
- Recorded the BNCS response of 30 December and updated the registers, acceptance criteria and handover documents - merged 30 Dec - evidence: PR #201, [record](../governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md).
- Recorded the BNCS final direction of 31 December - merged 31 Dec - evidence: PR #208, [record](../governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md).
- Corrected stale statements in Alok's evaluation documents on the PR branch - merged 2 Jan - evidence: PR #218, commit `201ab2c`.
- Audited the whole repository, fixed what was wrong on the screens and in the criteria checks, and built the storage, API and forms of the dictionary attributes, switched off - merged 2 Jan - evidence: PR #220, [audit](../governance/AUDIT_2027-01-02.md).
- Updated the [status list](../governance/handover-index.md), [runbook](../governance/demo-runbook.md), [limitations](../governance/known-limitations.md), [final report](../governance/final-report.md), registers and [ISSUES.md](../../ISSUES.md). Closed 8 issues. Wrote [drafts of the product documents](../product/README.md) for Adrika to confirm - merged 2 Jan - evidence: PR #220.
- Reopened ISSUE-046, which I had closed too early, after Harish's test. Fixed the check of criterion values and repeated keys in Abhishek's area - in review - evidence: PR #224, [correction](../governance/AUDIT_2027-01-02.md#correction-after-harishs-test).

**Meetings, reviews and coordination**
- Approved PRs #195 to #200 (26 Dec), #205 (30 Dec), #202 and #209 (31 Dec), #211 and #213 (1 Jan), #216 and #217 (2 Jan). Changes were requested on #216 before approval. Reviewed #219, #222 and #223 on 2 Jan - evidence: GitHub review history.

**In progress**
- One handover to BNCS - NEW-53 - the final commit, the regression on it, the demonstration, UAT and the signed statements are missing.

**Tests and validation**
- 2 Jan, code of PR #220, PostgreSQL 17: backend apps -> 629 passed with the project settings (an earlier fast run had 2 failures, explained in the [audit](../governance/AUDIT_2027-01-02.md#the-two-failures-in-the-first-backend-run)); engine -> 221 passed; QA suites -> 308 passed, 5 skipped; Vitest -> 123 passed; typecheck, lint, Ruff -> clean.
- 2 Jan, code of PR #224, PostgreSQL 17: backend apps -> 641 passed; engine -> 221 passed; QA suites -> 308 passed, 5 skipped; Playwright on native services -> 53 regular and 6 seeded passed; Ruff -> clean. Compose not repeated.
- Code of PR #220: Playwright -> 53 regular tests passed on native services; 6 seeded tests passed on Docker Compose.
- Docker Compose, both products through the API, with denied access, engine failure and retry -> passed.
- Not run: a walkthrough by hand, UAT, and the regression on a final commit.

**Blocked, dependencies and decisions needed**
- Activation of the attribute dictionary - waiting on BNCS - since 2026-12-31 - APR-14. No live Eligible result before that.
- Weekly reports: Adrika Weeks 5 to 8 - NEW-08.

**Next week**
- Merge PRs #203, #221, #222 and #224 after review, name the final commit and send the handover by 3 January - NEW-53.

## After Week 8 - 21-25 December 2026

_The approved programme ended on 18 December. This report covers the closure work after it. An extension is requested, not confirmed (D-30)._

**Completed**
- Recorded the BNCS responses of 21 and 23 December, filed the final decision record v1.2, and brought the registers, plan and main documents up to date - merged 24 Dec - evidence: PR #143, [23 Dec record](../governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md).
- Recorded the three APR-43 clarifications approved on 25 December, decision TD-14 (amended on 25 December to keep `database/` as a project record) and the engine-token setup steps - in review - evidence: PR #184, [25 Dec record](../governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md).
- Re-checked every open issue on `main`, last at `6a9f4a4` on 26 Dec: closed 16, added NEW-45 to NEW-49 (NEW-45 is also closed) - in review - evidence: PR #184, [ISSUES.md](../../ISSUES.md).
- Wrote the [handover index](../governance/handover-index.md), [runbook](../governance/demo-runbook.md), [known limitations](../governance/known-limitations.md), [Phase 2 backlog](../governance/phase-2-backlog.md) and interim [final report](../governance/final-report.md) - drafted, in review - evidence: PR #184.
- Prepared the next [decision request](../governance/BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md) - ready, not sent. Applied Adrika's comments and added the counting rule for readiness history. On 26 Dec Adrika confirmed Annex A and gave the wording for item 4. After Adrika's review of PR #184, separated the completed evidence clarification (NEW-45) from the pending policy decision (NEW-49, APR-47). Applied three of Harish's four review points; R10 joins the request after PR #195 merges.

**Meetings, reviews and coordination**
- Reviewed team PRs from #158 (22 Dec) to #193 (25 Dec); all are merged - evidence: review comments on each PR. Changes were requested on #168, #178, #183 and #190 before approval.
- Reviewed PR #195 (security retests) on 25 Dec and asked for a correction of its R10 text. Ajendra corrected it on 26 Dec; my second review is still to do.
- Approved and merged PRs #196, #197 and #198 on 26 Dec.
- Approved PR #121 on 25 Dec, after its merge, so that it has an independent review. Set the `main` rules on 26 Dec: one approval, nine required checks and an up-to-date branch. Ajendra retested them the same day - NEW-41, closed.

**In progress**
- BNCS answers still open - NEW-03.
- Governance pack - M11-AC5, M11-AC11 - final versions follow the live demonstration and UAT.

**Tests and validation**
- 25 Dec, `main` at `14980b1` (SQLite, `REQUIRE_ENGINE_TESTS=1`): backend apps -> 518 passed, 14 skipped; `pytest ai_matching/tests` -> 204 passed; QA suites in `e2e/backend` -> 306 passed, 7 skipped; `vitest run` -> 108 passed; typecheck and lint -> clean; `makemigrations --check --dry-run` -> no changes.
- 26 Dec, `main` at `6a9f4a4`, CI on PostgreSQL: backend apps -> 535 passed; engine -> 206 passed; QA suites -> 308 passed, 5 skipped; Vitest -> 108 passed; backend Ruff -> clean.
- Test run on `complete-review/` -> accepts Ready for Matching with CR-05 blank and with expired or disputed evidence (NEW-44, NEW-49).
- Docker Compose stack, Playwright and live screens not run.

**Blocked, dependencies and decisions needed**
- Extension and end date, Programme Sponsor - waiting on BNCS - since 2026-12-18 - D-30.
- Attribute dictionary - waiting on BNCS; v0.9.2 files waiting on Adrika - since 2026-12-23 - APR-14, NEW-32.
- Weekly reports: Adrika Weeks 5 to 8, Priyanka Week 8 - NEW-08.

**Next week**
- Send the decision request to BNCS - NEW-03.
- Review PR #195 again.
- Rehearse the runbook with Harish - M11-AC4.

## Week 8 - 14-18 December 2026

_Recorded late on 2026-12-23._

**Completed**
- Recorded the BNCS confirmation of Configuration Request v1.3 with its eight conditions - 14 Dec - merged - evidence: [record](../governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md), PR #124.
- Logged Adrika's decision and gate closure draft, and closed ten decisions on the basis of a BNCS meeting or call - 17 Dec - in review - evidence: PR #143. _Written basis added later: BNCS approved the same points through request v1.2 on 23 Dec._
- Merged team PRs: #130, #134, #136, #137 (14 Dec); #133 (15 Dec); #135, #139, #140, #142, #144 (17 Dec); #138, #141, #145, #146, #147 (18 Dec) - evidence: `merged_by` on each PR.

**Meetings, reviews and coordination**
- PR reviews: #130 approved 14 Dec; #133 changes requested 14 Dec, approved 15 Dec; #135 changes requested 14 Dec, approved 17 Dec; #138 and #141 changes requested 17 Dec, approved 18 Dec; #142 and #144 approved 17 Dec; #145 approved 18 Dec - evidence: GitHub review history.
- Abhishek reviewed PR #143 on 17 Dec and asked for a wording fix in MVP_FEATURES §5 and the date and form of the BNCS confirmation for D-22 and D-09.

**In progress**
- PR #143 - open at the end of the week.
- Approval request to BNCS (version 1.1 dated 18 Dec, later replaced by version 1.2) - NEW-03.
- Gate 2, 3 and 4 outcomes - not recorded by the end of the week.

**Tests and validation**
- 14 Dec, `main` at `339a6b4` (SQLite): `pytest --ds=config.settings apps` -> 263 passed, 1 skipped; `pytest ai_matching` -> 164 passed, 2 skipped; `vitest run` -> 83 passed.
- 17 Dec, `main` at `19e0e7b` (SQLite): `pytest --ds=config.settings apps` -> 294 passed, 1 skipped; `pytest` in `ai_matching` -> 158 passed; `ruff check .` -> 161 errors; `makemigrations --check --dry-run` -> no changes. Docker Compose, PostgreSQL-only behaviour and Playwright not run.

**Blocked, dependencies and decisions needed**
- Attribute dictionary (D-29) - waiting on Adrika, Alok and then BNCS - since 2026-12-14 - NEW-32.
- The integrated journey was not ready for UAT or the Gate 5 demonstration on 18 Dec: the match-run and disposition APIs were still in review.

**Next week**
- Get the decisions signed by BNCS and record the gate outcomes - NEW-03.
- Correct PR #143 after Abhishek's review.


## Week 7 - 7-11 December 2026

_Recorded late on 2026-12-14._

**Completed**
- Recorded the BNCS response on AI matching (D-04, D-05, D-21, D-26, D-28, D-11 closed, D-29 opened) and re-audited ISSUES.md after PRs #113, #116 and #118 - 8 Dec - evidence: [record](../governance/BNCS_DECISIONS_2026-12-08_MATCHING.md), commit `c81ac86` in PR #124 (open).
- Recorded the BNCS matching-configuration directions CFG-01 to CFG-12 and D-25 word for word, with a check against the code. Added NEW-30, NEW-31 and NEW-32, and closed ISSUE-019, ISSUE-020 and ISSUE-044. Filed the D-02/CRQ-001 approved shortlist (approved 19 Nov 2026) - 11 Dec - evidence: [record](../governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md), commits `9482750` and `e6400a9` in PR #124 (open).
- Merged team PRs: #113 (Priyanka), #116 (Alok) and #118 (Abhishek) on 8 Dec; #108 (Ajendra), #123 (Vishal), #125 (Priyanka) and #127 (Abhishek) on 9 Dec; #126 (Priyanka) on 11 Dec - evidence: `merged_by` on each PR.

**Meetings, reviews and coordination**
- PR reviews: #113 approved 8 Dec; #108 and #127 approved 9 Dec; #126 changes requested 9 Dec and again 10 Dec, approved 11 Dec; #130 (Alok, CFG directions in the engine) changes requested 11 Dec - evidence: GitHub review history.
- Configuration Request v1.3 (dated 11 Dec) went to BNCS for final confirmation. BNCS confirmed it with comments on 14 Dec (recorded in Week 8).

**In progress**
- PR #124 (governance records for 8, 11 and 14 Dec, Week 7 re-audit) - open.
- Gate 4 (Fri 11 Dec) review record - outcome not recorded.

**Tests and validation**
- 11 Dec, `pytest --ds=config.settings apps` (SQLite, `main` at `6a90a94`) -> 263 passed, 1 skipped; `pytest ai_matching` -> 164 passed, 2 skipped; `makemigrations --check --dry-run` -> no changes. Docker Compose, PostgreSQL-only behaviour, Playwright and frontend checks not run that day.

**Blocked, dependencies and decisions needed**
- D-22, D-23, D-24, D-27 - waiting on BNCS - since 2026-11-21 / 2026-12-02 - [REGISTERS §1.3](../governance/REGISTERS.md#13-pending-decisions--escalation-list).
- Gate 2 and Gate 4 outcomes unrecorded - since 2026-11-20 and 2026-12-11.
- Match-run storage (Vishal, DEP-04) and match-run and disposition APIs (Abhishek, IF-08) - still not started.
- Weekly reports missing - [NEW-08](../../ISSUES.md#aryan-ghai).

**Next week**
- Week 8: demo runbook, handover index, final report and Phase 2 backlog; Gate 5 (Fri 18 Dec) - revised timeline Week 8.
- Record the BNCS answer on v1.3 and drive PR #130, the dictionary and the closure package - NEW-03, NEW-32.

## Week 6 - 30 November-4 December 2026

_Recorded late on 2026-12-08._

**Completed**
- Week 5 re-audit: per-member [ISSUES.md](../../ISSUES.md) and the AGENTS.md §G fix-and-mark workflow; BNCS decisions D-01, D-02, D-19, D-21 and D-26 recorded with approver and date; the three BNCS-approved field dictionaries added to `docs/source-documents/`, with D-27, DS-23 and DS-24 raised; NEW-23 to NEW-27 added for Abhishek - merged 2 Dec - evidence: PR #111.
- Merged team PRs: #110 (Abhishek, dashboard summary and audit-history APIs, OpenAPI regenerated) on 1 Dec; #117 (Abhishek, no-op readiness PATCH keeps version and skips audit, fixes #112) and #105 (Harish, Week 4 readiness and buyer-demand boundary tests) on 3 Dec - evidence: `merged_by` on each PR.

**Meetings, reviews and coordination**
- PR reviews: #110 changes requested 30 Nov, approved 1 Dec; #105 changes requested 30 Nov, approved 3 Dec; #108 (Ajendra, security pack and TD-04) changes requested 3 Dec; #113 (Priyanka, matching, opportunity, dashboard and audit screens) changes requested 3 Dec - evidence: GitHub review history.
- Sent the decisions the Gate 3 feature freeze depends on (D-22, D-23, D-24, D-27) to BNCS for approval - awaiting answer - evidence: [escalation list](../governance/REGISTERS.md#13-pending-decisions--escalation-list).

**In progress**
- Gate 3 (Fri 4 Dec) feature-freeze decision pack - Gate 3 / D-19 - **freeze not declared**; waiting on the BNCS answers above. Journey not demonstrable end to end: no match-run or disposition API (RSK-05).
- Reviews of #113, #116 (Alok, v2.2 rules engine) and #118 (Abhishek, ISSUES.md fixes), opened 1–2 Dec - carried into Week 7 (merged Mon 8 Dec).

**Tests and validation**
- 2 Dec, `pytest --ds=config.settings apps` (SQLite) -> 137 passed, 6 skipped; readiness and demand `tests.py` -> 16 passed; `apps/dashboard/tests apps/audit/tests` -> 28 passed.
- 2 Dec, `pytest ai_matching` -> 148 passed, 2 skipped; `ruff check .` -> 146 errors; `ruff format --check .` -> 93 files; fresh `manage.py spectacular` matches `docs/api/openapi.yaml`.
- 2 Dec, frontend lint and typecheck clean; Vitest 42 passed. Docker Compose, PostgreSQL-only behaviour and Playwright not run.

**Blocked, dependencies and decisions needed**
- D-22 (roles), D-23 (controlled values, Buyer Organisation), D-24 (M8 scope), D-25 (approver of record) - waiting on BNCS - since 2026-11-21 - [REGISTERS §1.3](../governance/REGISTERS.md#13-pending-decisions--escalation-list).
- D-27 (field dictionaries vs v2.2) - waiting on BNCS - since 2026-12-02 - PR #111.
- Gate 2 outcome still unrecorded - waiting on BNCS - since 2026-11-20.
- M6–M7 APIs - waiting on Vishal (run models, DEP-04) and Abhishek (orchestration, IF-08) - since 2026-11-23.
- Weekly reports: Week 5 missing for Abhishek, Adrika, Ajendra, Harish, Priyanka and Vishal - [NEW-08](../../ISSUES.md#aryan-ghai).

**Next week**
- Week 7: UAT, defect triage and acceptance tracking; finish M6–M7 integration first ([INTEGRATION_PLAN §5](../governance/INTEGRATION_PLAN.md#5-week-7-integration-sequence-8-dec-2026)) - revised timeline Week 7, Gate 4 (Fri 11 Dec).
- Record the BNCS response on AI matching and re-audit ISSUES.md after #113, #116, #118 - D-04, D-05, D-21, NEW-03.
- Record the Gate 3 feature freeze once BNCS answers D-22, D-23, D-24 and D-27 - NEW-03.

## Week 5 - 23-27 November 2026

**Completed**
- Merged the Week 4 governance audit and documentation alignment to Baseline v2.2 - merged 23 Nov - evidence: PR #107, [AUDIT_2026-11-21.md](../governance/AUDIT_2026-11-21.md).
- Reviewed and merged team PRs: #106 (Harish, Week 4 report) and #78 (Priyanka, landing copy aligned to v2.2) on 23 Nov; #80 (Vishal, `database/` dashboard indexes and review evidence) on 26 Nov; #109 (Abhishek, fixes for AUD-01, AUD-15, user deletion, evidence verification, audit events and readiness transitions) on Sun 29 Nov, after the Sprint Review - evidence: `git log origin/main --merges`.
- Decided to remove `.github/dependabot.yml` (coordinator decision, recorded as TD-12) - merged 23 Nov in #107 - evidence: commit `64f34e2`, [ARCHITECTURE §9](../ARCHITECTURE.md#9-technical-decision-record).

**Meetings, reviews and coordination**
- Chaired the Sprint Start meeting on Mon 23 Nov and the Sprint Review on Fri 27 Nov - completed - evidence: Aryan's meeting record (not yet in the repository).
- Conducted the weekly sprint meetings from Tue 24 Nov to Thu 26 Nov on Week 5 matching, disposition and the backend security fixes - completed - evidence: Aryan's meeting record.
- Ran the Week 5 integration and evaluation review against the exit target ("explainable candidates and a human decision work end-to-end with fallback") - completed - outcome: **target not met**; no match-run, disposition, dashboard or audit-history API exists - evidence: [INTEGRATION_PLAN §4](../governance/INTEGRATION_PLAN.md#4-week-6-integration-sequence-replanned-30-nov-2026).
- Obtained BNCS decisions and recorded them on 30 Nov with approver (BNCS) and date: **D-01** technology stack approved, including Django and the separate FastAPI engine service; **D-02** final pilot categories (Agriculture & Food, Minerals & Metals, Marine Products, Chemicals, Petroleum Products) from the product shortlist report drafted by Adrika, replacing the v2.2 category codes (CRQ-001); **D-19** revised timeline approved; **D-21** the MVP engine is the v2.2 deterministic rules engine ("semantic matching is mandatory" withdrawn); **D-26** match-run technical-failure handling, with M6-AC5 corrected to prohibit a secondary "rules-only fallback"; the shortlist report added to source documents as the final category source - evidence: [REGISTERS §1](../governance/REGISTERS.md#1-decision-register), [MVP_FEATURES M6-AC5](../MVP_FEATURES.md).

**In progress**
- Week 6 re-audit: per-member [ISSUES.md](../../ISSUES.md) re-verified against the code, AGENTS.md §G fix-and-mark workflow, docs updated for D-19, D-21 and D-26 - branch `governance/week5-audit-and-bncs-decisions` - to be reviewed.
- 2 Dec: addressed the PR #111 review. Merged `origin/main` (PR #110), closed ISSUE-018 and AUD-06, marked the dashboard and audit read APIs live, corrected the D-03 gap note, added NEW-23 to NEW-27 for Abhishek (reproduced with scratch tests), added the §G formatting-only PR exception - branch `governance/week5-audit-and-bncs-decisions` - PR #111.
- 2 Dec: added the three BNCS-approved field dictionaries (M2/M3 of 4 Nov, Buyer Requirement v1.4 of 11–13 Nov, v1 of 29 Oct) to `docs/source-documents/`. Indexed them, compared them with Baseline v2.2 and the code, recorded the conflicts as DS-23 and the workbook-ID clash as DS-24, and raised D-27 for BNCS - PR #111. The approval date is still to be recorded.
- Brief Alok on M6-AC5, D-21 and D-26 (message recorded in ISSUES.md, Alok's section) - NEW-01.

**Tests and validation**
- 30 Nov, `pytest --ds=config.settings apps` (SQLite) -> 114 passed, 1 skipped; `pytest apps/readiness/tests.py apps/demand/tests.py` -> 16 passed (not collected by the first command; NEW-10).
- 30 Nov, `ai_matching` tests -> 148 passed, 2 skipped; `ruff check .` -> 138 errors; `ruff format --check .` -> 86 files to reformat.
- 30 Nov, frontend `npm run typecheck` -> clean; `npm run lint` -> clean; `vitest run` -> 42 passed.
- 30 Nov, `manage.py spectacular` vs `docs/api/openapi.yaml` -> stale (assessment paths missing, removed auth paths still listed; ISSUE-018). Docker Compose and Playwright not run.

**Blocked, dependencies and decisions needed**
- D-22 (roles), D-23 (controlled values other than category, Buyer Organisation), D-24 (M8 scope), D-25 (approver of record) - waiting on BNCS - since 2026-11-21 - raised in [REGISTERS §1.3](../governance/REGISTERS.md#13-pending-decisions--escalation-list).
- Gate 2 outcome still unrecorded - waiting on BNCS - since 2026-11-20.
- M6–M7 APIs - waiting on Vishal (run models, ISSUE-042), Alok (engine re-base, NEW-01) and Abhishek (orchestration) - since 2026-11-23.
- Weekly reports missing: Ajendra Weeks 3-4, Alok Weeks 1 and 3; Priyanka not in the template - reminders due - [NEW-08](../../ISSUES.md#aryan-ghai).

**Next week**
- Run Week 6 final integration against the replanned sequence and prepare the Gate 3 feature-freeze decision pack for Fri 4 Dec - revised timeline Week 6.
- Escalate D-22 to D-25; record the Gate 1 and Gate 2 outcomes - NEW-03.

## Week 4 - 16-20 November 2026

**Completed**
- Held the Gate 2 (Workflow and Rule Approval) review on Fri 20 Nov against the revised-timeline exit review ("fields, rules, criteria and interfaces receive approval before AI integration"), using China Readiness Implementation Baseline v2.2 (BNCS, dated 16 Nov 2026) as the rule baseline - review held; outcome, approver and conditions not yet recorded - evidence: [gate register](../governance/REGISTERS.md#7-gate-register).
- Reviewed and merged the week's PRs: #66 and #65 (QA Week 1-3 delivery), #67 (AI matching Week 3 data preparation), #68 and #70 (backend demand and China-readiness APIs with RBAC and audit; #70 includes the QA fixes referenced as #60, #61, #62), #69 (frontend issue fixes), #71 (one-command Docker Compose full stack), #75 (frontend Week 4 readiness desk, completeness gate, OpenAPI sync, Next.js 16.4.6 upgrade), #76 (weekly report) - merged 16-20 Nov - evidence: `git log --merges` on `main`.
- Monitored dependency and secret-scanning configuration: Next.js 16.4.6 in `frontend/package.json`, `.gitleaks.toml` tuning merged in #75 - completed - evidence: `.github/workflows/security.yml`, `.gitleaks.toml`.

**Meetings, reviews and coordination**
- Chaired Monday Sprint Start (16 Nov) and Friday Sprint Review with the Gate 2 review (20 Nov) - completed - evidence: Aryan's meeting minutes (not yet in the repository).
- Coordination syncs 17-19 Nov with Abhishek, Priyanka, Alok, Harish and Ajendra on M4/M5 integration and the matching-engine boundary - completed - evidence: team channel.
- Gate 2 rule review of Baseline v2.2 (18 questions, nine evidence conditions, categorical outcomes) and the buyer-requirement fields used by `demand` - completed - evidence: review notes.
- Followed up weekly reports after the Sprint Review - completed - evidence: [missing-report check](../governance/AUDIT_2026-11-21.md#72-missing-weekly-reports-weeks-14).

**In progress**
- Repository and documentation audit after merging `main`, with README, IMPLEMENTATION, registers and integration plan updated to the verified state - M11 / D-19 - branch `governance/audit-and-implementation`, to be reviewed.
- Week 5 matching (M6) and disposition (M7) coordination - waiting on D-21.

**Tests and validation**
- `git log origin/main --merges` for 16-20 Nov -> 9 PR merges (#65, #66, #67, #68, #69, #70, #71, #75, #76) plus one branch-sync merge; #77 merged on 21 Nov, after the week.
- `docker compose config` -> 4 services (`db`, `matching`, `backend`, `frontend`) validated.

**Blocked, dependencies and decisions needed**
- Baseline v2.2 conflicts with the built design: rules-only matching vs mandatory semantic hybrid scoring (D-21), five roles vs three (D-22), controlled values and Buyer Organisation (D-23), opportunity pipeline scope (D-24), approver of record and change control (D-25) - waiting on BNCS - since 2026-11-21 - raised in [REGISTERS.md §1.3](../governance/REGISTERS.md#13-pending-decisions--escalation-list).
- Critical defect AUD-01 (anonymous self-registration as `platform_admin`) and High AUD-15 (plaintext passwords for admin-created users) - waiting on Abhishek (fix) and Ajendra (retest) - since 2026-11-21 - raised in the [audit](../governance/AUDIT_2026-11-21.md#4-findings-register).
- D-11 embedding model named in `.env.example` without a decision record - waiting on Alok and Ajendra - since 2026-11-19.
- D-19 revised timeline approval - waiting on BNCS Programme Sponsor and University Coordinator - since 2026-10-26.
- Week 1 registers and integration plan were not produced in Week 1; first versions created 21 Nov in `docs/governance/`.

**Next week**
- Record D-21 to D-25 and the Gate 2 outcome with BNCS at Sprint Start (23 Nov); coordinate Week 5 explainable matching and human decision - revised timeline Week 5.

## Week 3 - 9-13 November 2026

**Completed**
- Coordinated Week 3 delivery of the supplier registry and China-readiness workflow target - completed - evidence: [MVP timeline](../MVP_FEATURES.md#13-timeline-and-acceptance-gates).
- Reviewed and merged the week's PRs: #21 (DevSecOps CI and security pack), #43 (C7 AI matching scaffold), #44 (frontend Week 3 modules), #17 and #45 (weekly reports) - merged 9-12 Nov; followed by #46 (buyer-requirement schema and seed), #47 (frontend session auth and proxy rewrites), #50 (backend) and #51 (weekly report), merged Sat 14 Nov - evidence: `git log --merges` on `main`.
- Interface coordination between Abhishek, Priyanka and Vishal on DRF pagination unwrapping and field-name aliases - completed - evidence: interface review notes.

**Meetings, reviews and coordination**
- Chaired Sprint Start (9 Nov) and Sprint Review (13 Nov) - completed - evidence: Aryan's meeting minutes (not yet in the repository).
- Mid-week integration check-ins with Abhishek, Priyanka and Vishal on supplier/product contracts and the audit-event schema - completed - evidence: team channel.
- Reviewed PRs for requirement tags (M2, M3, M10) and test evidence - completed - evidence: PR review comments.
- Reminded members about weekly reports and open dependencies - completed - evidence: team channel.

**In progress**
- Week 4 targets: buyer demand (M5), Baseline v2.2 readiness (M4) and Gate 2 preparation - Gate 2 / D-19.

**Tests and validation**
- `git log origin/main --merges` for 9-13 Nov -> 5 PR merges (#21, #43, #17, #44, #45); 4 more on 14 Nov (#46, #47, #50, #51).
- Checked GitHub Actions results on the merged PRs.

**Blocked, dependencies and decisions needed**
- Readiness questionnaire and criteria (D-03) - waiting on the final baseline from BNCS - unblocked by Baseline v2.2 (dated 16 Nov 2026).
- D-19 revised timeline approval - waiting on BNCS Programme Sponsor and University Coordinator - since 2026-10-26.

**Next week**
- Coordinate Week 4 buyer demand (M5), Baseline v2.2 readiness (M4) and the Gate 2 review - revised timeline Week 4.

## Week 2 - 2-6 November 2026

_Recorded late on 7 November 2026._

**Completed**
- Coordinated Week 2 delivery against the proposed revised timeline's authenticated supplier-product vertical-slice target - completed - evidence: [MVP timeline](../MVP_FEATURES.md#13-timeline-and-acceptance-gates).

**Meetings, reviews and coordination**
- Conducted sprint coordination meetings from Tuesday 3 November through Thursday 5 November - completed - evidence: Aryan's meeting record.
- Reviewed and merged team pull requests raised during the week - completed - evidence: repository merge history for 2-6 November 2026.

**In progress**
- Track Gate 1 evidence and open dependencies - Gate 1 / D-19 - formal revised-timeline approval remains open.

**Tests and validation**
- `git log --merges --since=2026-11-02 --until=2026-11-06` -> merge history reviewed for the weekly record.

**Blocked, dependencies and decisions needed**
- Formal approval of the proposed revised timeline - waiting on BNCS Programme Sponsor and University Coordinator - D-19 remains open.

**Next week**
- Coordinate Week 3 supplier-registry and China-readiness work, dependencies and evidence - revised timeline Week 3.

## Week 1 - 26-30 October 2026

_Recorded late on 7 November 2026._

**Completed**
- Created the project repository and added the team as repository collaborators - completed - evidence: repository history beginning 27 October 2026 and GitHub collaborator access record.
- Conducted the Sprint Start meeting on Monday 26 October and Sprint Review meeting on Friday 30 October - completed - evidence: Aryan's meeting record.

**Meetings, reviews and coordination**
- Conducted sprint coordination meetings from Tuesday 27 October through Thursday 29 October - completed - evidence: Aryan's meeting record.
- Reviewed and merged team pull requests raised during the week - completed - evidence: repository merge history for 26-30 October 2026.

**In progress**
- Maintain delivery coordination, pull-request review and integration governance - M11 / D-19 - continue through the revised programme timeline.

**Tests and validation**
- `git log --merges --since=2026-10-26 --until=2026-10-30` -> repository merge history reviewed for the weekly record.

**Blocked, dependencies and decisions needed**
- Formal approval of the proposed revised timeline - waiting on BNCS Programme Sponsor and University Coordinator - D-19 remains open.

**Next week**
- Coordinate the Week 2 vertical-slice work and Gate 1 evidence - revised timeline Week 2.
