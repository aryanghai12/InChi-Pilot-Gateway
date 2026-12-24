# InChi Pilot Gateway — Open Issues by Member

| | |
|---|---|
| **Re-verified on** | **Updated 14 December 2026 (Week 8)** for the BNCS confirmation of Configuration Request v1.3 ([record](docs/governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)) and the merge of `main` at `339a6b4` (PRs #126, #131, #132). Priyanka's PR #126 issues were re-checked against `main`, and five were closed. Issues affected by the confirmation were updated, and NEW-33 was added. Open PR #130 was read for the 14 Dec conditions. This is not a full re-audit. Earlier: **Updated 11 December 2026** for the BNCS matching-configuration directions ([record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)) and the merge of `main` at `6a90a94` (PRs #108, #123, #125, #127). Only the issues these affect were re-checked; this is not a full re-audit. Last full re-audit: **8 December 2026 (start of Week 7)**, on branch `governance/week6-bncs-matching-decisions` from `origin/main` at `4a6bd9c` (after PRs #113, #116 and #118 merged on 8 Dec), and against the BNCS matching decisions recorded the same day ([record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)). Previously: 30 November 2026 (start of Week 6), on branch `governance/week5-audit-and-bncs-decisions` from `origin/main` at `61d99ae` (merge of PR #109). **Updated 2 December 2026** after merging `origin/main` at `d841195` (PR #110: dashboard and audit read APIs, OpenAPI regenerated) and the PR #111 review: ISSUE-018 closed, NEW-23 to NEW-27 added, ISSUE-005 note corrected. Later on 2 December: the three BNCS-approved field dictionaries (`.xlsx`) added to `docs/source-documents/`; ISSUE-021 partly resolved; D-27, DS-23 and DS-24 raised. |
| **Maintained by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1). Re-verified at least weekly. |
| **How verified** | **14 Dec run** (SQLite, Python 3.14, `main` at `339a6b4`): `pytest --ds=config.settings apps` → 263 passed, 1 skipped; `pytest ai_matching` → 164 passed, 2 skipped; `makemigrations --check --dry-run` → no changes. Frontend: `vitest run` → 83 passed (12 files); `npm run typecheck` and `npm run lint` → clean. Source search of `frontend/src` for "Verified", `FALLBACK_DEMO_USER`, `demo-session`, `localRequirements`, "weighted", "semantic" and "Ranking". PR #130 (`7ef2efd`) read in source, not run. Not run on 14 Dec: Ruff, Docker Compose, PostgreSQL-only behaviour, Playwright. **11 Dec run** (SQLite, Python 3.14, backend code of `main` at `6a90a94`): `pytest --ds=config.settings apps` → 263 passed, 1 skipped; `pytest ai_matching` → 164 passed, 2 skipped; `makemigrations --check --dry-run` → no changes. Engine rules, unit, country and price handling read in source. Not run on 11 Dec: Ruff, frontend checks, Docker Compose, Playwright. **8 Dec re-run (SQLite, Python 3.14 local):** `pytest --ds=config.settings apps` → 238 passed, 1 skipped (readiness and demand now collected); `pytest ai_matching` → 164 passed, 2 skipped; `makemigrations --check --dry-run` → no changes; `ruff check .` → 149 errors; `ruff format --check .` → 95 files to reformat (Ruff 0.17.5). Frontend: `vitest run` → 64 passed (7 files); `npm run typecheck` and `npm run lint` → no output (clean). Source checks: frontend search for "Verified", percentages, "semantic" and "weighted"; the 18 CR questions served by `criteria/` compared word for word with Adrika's PR #111 workbook (18 of 18 match); engine rule outcomes read in `ai_matching/services/eligibility.py`. **Not run:** Docker Compose, PostgreSQL-only behaviour, Playwright, CI on this branch. **Earlier runs:** Backend: `pytest --ds=config.settings apps` (SQLite) → 114 passed, 1 skipped; `pytest apps/readiness/tests.py apps/demand/tests.py` → 16 passed; `ai_matching` tests → 148 passed, 2 skipped; `ruff check .` → 138 errors; `ruff format --check .` → 86 files to reformat; `makemigrations --check` → no changes; `manage.py spectacular` compared with `docs/api/openapi.yaml`. Frontend: `npm run typecheck` → clean, `npm run lint` → clean, `vitest run` → 42 passed. Plus 16 scratch reproduction tests (Django test client, outside the repository) and source reading. **2 Dec re-run:** `pytest --ds=config.settings apps` → 137 passed, 6 skipped; readiness and demand `tests.py` → 16 passed; `apps/dashboard/tests apps/audit/tests` → 28 passed; `ai_matching` → 148 passed, 2 skipped; `ruff check .` → 146 errors, `ruff format --check .` → 93 files (Ruff 0.17.5); fresh `manage.py spectacular` matches `docs/api/openapi.yaml`; frontend lint and typecheck clean, 42 tests passed; 4 scratch reproductions for NEW-24 to NEW-27 (deleted after the run). **Not run:** the Docker Compose stack, PostgreSQL-only behaviour (audit trigger) and the Playwright E2E suite (Docker unavailable). |
| **Severity** | Build manual §9: **Critical** must close before acceptance. **High** must close or have an approved, documented workaround. **Medium/Low** stay visible. |
| **Governing baseline** | [Baseline v2.2](docs/source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) for readiness, matching, disposition and permissions, plus BNCS decisions D-01, D-02, D-19, D-21 and D-26 (recorded 30 Nov 2026) and D-04, D-05, D-21, D-26 and D-28 (recorded 8 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)), and the matching-configuration directions CFG-01 to CFG-12 and D-25 (recorded 11 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)), and the **v1.3 confirmation with comments** (Mohan Das, 14 Dec 2026, conditions v1.3-C1 to C8, [record](docs/governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)); [decision register](docs/governance/REGISTERS.md#11-business-decisions). |
| **GitHub Issues tab** | Not read for this audit. Fixes were traced through merged PRs (#83–#87, #101, #104 via #109; #110; #113, #116, #118) and confirmed against the code. PRs #108, #123, #125 and #127 merged on 8–9 Dec; #126 on 11 Dec; #131 and #132 on 13 Dec. Open PRs #121 (Harish) and #130 (Alok) are noted on their issues but not counted as fixes. Close any GitHub issue whose entry below is in the [closed log](#closed-log). |

## How to use this file

- **One section per member.** Each issue sits under its **primary owner**. Co-owners are named on the issue and get a pointer line in their own section, so every member's section is their complete to-do list.
- **Fixing a member's issues.** Tell the agent `Role: <Name> | <Role>` and `Fix my issues in ISSUES.md` (or `@role: <alias>` and `@issues: fix`). The agent follows [AGENTS.md §G](AGENTS.md#g-fixing-a-members-issues-from-issuesmd): it fixes that member's issues in severity order, updates **only that member's section** in the same PR, and raises one PR.
- **Status values.** `Open` · `Blocked — <decision or owner>` · `Partly resolved in PR #n (date)` · `Resolved in PR #n (date)`. Tick an acceptance box only when the check was run and passed.
- **Closing.** At the weekly re-audit Aryan moves `Resolved` issues to the [closed log](#closed-log) and updates the [issue register](docs/governance/REGISTERS.md#3-issue-register).
- **Public repository.** Do not add exploit steps for an open security issue. Share them privately with the owner, Ajendra and Aryan.
- **IDs.** `ISSUE-0xx` come from the 19 Nov code audit; `NEW-xx` from later audits. IDs are never reused.

## Summary

| Member | Open issues (severity) |
|---|---|
| [Aryan Ghai](#aryan-ghai) | NEW-03 (High), NEW-08 (Low) |
| [Ajendra Nath Tripathi](#ajendra-nath-tripathi) | NEW-06 (Low, partly resolved) |
| [Adrika T Kumar](#adrika-t-kumar) | NEW-32 (High, partly resolved 14 Dec: v1.3 confirmed; dictionary for cumin seeds and black pepper and the final controlled copy remain), ISSUE-021, ISSUE-046, NEW-15 (Medium) |
| [Priyanka Singh](#priyanka-singh) | ISSUE-043 (Medium, partly resolved in PR #126), ISSUE-028 (Low) |
| [Abhishek Kumar](#abhishek-kumar) | **NEW-33 (High, new 14 Dec)**, NEW-05 (Medium, blocked), ISSUE-016, ISSUE-017, NEW-19 (Low) |
| [Vishal Chauhan](#vishal-chauhan) | ISSUE-042 (High), ISSUE-008, ISSUE-029, ISSUE-030, NEW-04 (Medium; units, lead time, countries and the active category `AGRICULTURE_FOOD` with `CUMIN_SEEDS` and `BLACK_PEPPER` unblocked), ISSUE-031, ISSUE-032 (Low) |
| [Alok Tiwari](#alok-tiwari) | NEW-30, NEW-31 (High; fixes in open PR #130, which needs the 14 Dec conditions), NEW-28 (Medium, re-scoped 11 Dec), NEW-29, ISSUE-048 (Medium) |
| [Harish Pal](#harish-pal) | ISSUE-045 (Medium), ISSUE-038, NEW-22 (Low): fixes proposed in open PR #121 |

No Critical issue is open. NEW-05 is blocked on D-22. In NEW-04, supplier types and Buyer Organisation wait for D-27, then D-23. **Changed on 14 Dec:** BNCS confirmed v1.3 with comments. CFG-04 is decided (Agriculture & Food only, with cumin seeds and black pepper), so NEW-03's category item and NEW-04's category wait are cleared. **NEW-33** was added for the Ready-gate conditions (v1.3-C3, C4). NEW-30, NEW-31 and NEW-32 were updated for the conditions. Priyanka's NEW-02, ISSUE-022/023, ISSUE-024, NEW-16 and NEW-17 are closed (PR #126, merged 11 Dec). **Changed on 11 Dec:** ISSUE-019, ISSUE-020 and ISSUE-044 closed; NEW-30, NEW-31 and NEW-32 added; NEW-28 re-scoped, because BNCS approved automatic Fail for comparable contradictions (CFG-02). **Closed in this re-audit (8 Dec):** 17 issues, fixed by PRs #113, #116 and #118 (see the [closed log](#closed-log)). **New:** NEW-28 and NEW-29 from the BNCS matching decisions of 8 Dec 2026.

---

## Aryan Ghai

Technical Project Coordinator, Product Operations and Integration Governance. Area: `docs/governance/`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `ISSUES.md`, the weekly-report process, ARCHITECTURE §9–§10 records.

### [High] NEW-03: Record the remaining BNCS decisions and the Gate outcomes

**Status:** Partly resolved (14 Dec 2026): **BNCS confirmed Configuration Request v1.3 with comments** (Mohan Das, reference `CFG-v1.3-CONF-01`, [record](docs/governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)). **CFG-04 decided:** Agriculture & Food (`AGRICULTURE_FOOD`), product types `CUMIN_SEEDS` and `BLACK_PEPPER`, no second category. Remaining: the D-29 dictionary approval, the closure package (v1.3-C7), implementation acceptance (v1.3-C8), D-22, D-23, D-24, D-27 and the gate records. Earlier (11 Dec): **D-25 decided** (Mohan Das, VBD and CPO, is the approver of record) and the matching-configuration directions CFG-01 to CFG-12 recorded ([record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)). **D-02/CRQ-001 settled:** BNCS approved the five categories and their products on 19 Nov 2026, and the [approved shortlist](docs/source-documents/InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf) is on file. **Still urgent:** BNCS has to name the one or two active demonstration categories (CFG-04). Earlier: the BNCS matching decisions of 8 Dec ([record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)), and D-01, D-02, D-19, D-21 and D-26 recorded on 30 Nov.
**Labels:** `governance` `severity:high` `owner:aryan` · **Refs:** [REGISTERS §1.3](docs/governance/REGISTERS.md#13-pending-decisions--escalation-list), [§7](docs/governance/REGISTERS.md#7-gate-register)

**Description.** Still open on 14 Dec:
- **Closure package (v1.3-C7).** The original D-02/CRQ-001 approval source of 19 Nov 2026 (message or email) is not on file, because the filed PDF carries no signature. Also needed: a standalone test report, and the fixed technical documents once PR #130 merges.
- **Configuration closure.** This needs BNCS approval of the cumin seeds and black pepper dictionary (v1.3-C6, NEW-32). **Implementation acceptance** needs PR #130 merged, versions finalised and regression evidence (v1.3-C8).
- **D-22** (roles), **D-23** (controlled values other than category, and Buyer Organisation), and **D-24** (is M8 in scope?). All were due 23–25 Nov.
- **D-29**: candidate inclusion is decided (CFG-05, sharpened 14 Dec). The attribute dictionary for cumin seeds and black pepper is proposed by Adrika and Alok and approved by BNCS (NEW-32).
- **Gate 3 feature freeze** (4 Dec): not declared. The decisions it depends on (D-22, D-23, D-24, D-27) were sent to BNCS and are awaited.
- **D-27** (new, 2 Dec): the three field dictionaries are recorded as BNCS-approved on the coordinator's statement, but the **approval date and approver name are not yet recorded**, and BNCS must say whether v2.2 or the dictionary governs each DS-23 conflict.
- **Gate 2** (20 Nov) outcome, approver and conditions are not recorded. Gate 1 has no signed record. **Gate 4** (11 Dec) outcome is not recorded.

**Fix.** Request the original D-02 approval message from BNCS and file it. Build the closure package. Get D-22, D-23, D-24 and D-27 answered by the approver of record. Record each outcome with approver and date in REGISTERS.md, MVP_FEATURES §12 and ARCHITECTURE §9/§10. Raise a `CRQ-###` wherever BNCS keeps current behaviour. Add Gate 1 and Gate 2 records.

**Acceptance**
- [x] D-01, D-02, D-19, D-21, D-26 recorded with approver and date.
- [x] D-25 recorded with approver and date (11 Dec 2026).
- [x] BNCS matching-configuration directions recorded word for word and checked against the code (11 Dec 2026).
- [x] Approved D-02/CRQ-001 record filed, with approver (BNCS) and date (19 Nov 2026).
- [x] Active demonstration category named by BNCS and recorded (CFG-04): Agriculture & Food, `CUMIN_SEEDS`, `BLACK_PEPPER`; 14 Dec 2026.
- [ ] D-22, D-23 and D-24 recorded with approver and date.
- [x] Three BNCS-approved field dictionaries added to `docs/source-documents/` and indexed (2 Dec 2026, PR #111).
- [ ] Field-dictionary approval date and approver added; D-27 decided with approver and date.
- [x] BNCS matching decisions of 8 Dec recorded with a verbatim record and code verification (D-04, D-05, D-21, D-26, D-28, D-11).
- [x] Adrika's D-27 recommendation workbook added to `docs/source-documents/` and indexed (8 Dec 2026).
- [ ] D-29: attribute dictionary approved by BNCS and recorded (NEW-32).
- [x] BNCS confirmation of v1.3 recorded with approver, date and reference (confirmed with comments, 14 Dec 2026).
- [ ] Matching configuration closed (dictionary approved, v1.3 §8 (c)) and closure package filed (v1.3-C7).
- [ ] Implementation acceptance recorded (v1.3-C8).
- [ ] Gate 1, Gate 2 and Gate 4 records exist in `docs/governance/`.
- [ ] Feature-freeze decision pack published for Gate 3, and the freeze recorded with approver and date.

---

### [Low] NEW-08: Missing or non-template weekly reports

**Status:** Open (re-checked 14 Dec: Abhishek is now complete through Week 7, PR #131; Aryan's Week 7 is added in PR #124)
**Labels:** `governance` `weekly-report` `severity:low` `owner:aryan`

**Description.** Re-checked 14 Dec against `docs/daily-reports/` on `main` at `339a6b4`:
- **Week 5 (23–27 Nov) missing:** Adrika, Harish.
- **Week 6 (30 Nov–4 Dec) missing:** Adrika, Harish. Alok's is in open PR #130.
- **Week 7 (7–11 Dec) missing:** Adrika, Ajendra, Harish, Priyanka, Vishal. Alok's is in open PR #130.
- **Priyanka:** Weeks 1–6 are filed, but not under the weekly template headings (`## Week N - dates` with the six headings).
- **Complete through Week 7:** Abhishek (PR #131), Aryan (Weeks 6 and 7 in PR #124).

**Fix.** Remind each member in the team channel. Only that member writes their report (late ones carry `_Recorded late on YYYY-MM-DD._`). List any still missing at the next weekly check in the BNCS weekly report.

**Acceptance**
- [ ] All Week 1–7 reports present in the template.

**Also co-owner of:** ISSUE-042 (record the decision on the `database/` project), ISSUE-046 (record the criteria contract as IF-04/IF-05).

---

## Ajendra Nath Tripathi

Cybersecurity and DevSecOps Engineer. Area: `docs/security/`, security jobs in `.github/workflows/`, `.gitignore`, security test cases.

### [Low] NEW-06: Login throttling (TD-04) not implemented

**Status:** Partly resolved in PR #108 (2026-12-08). Policy decided in `docs/security/LOGIN_THROTTLING_DECISION_TD04.md`: `LoginView`-only `FailedLoginRateThrottle`, 5 failed attempts/minute per hashed normalised email (`REMOTE_ADDR` fallback), `NUM_PROXIES=0`, HTTP 429 `throttled`. `test_sec_17`, `test_sec_20`, `test_sec_20b` pass. Shared cache done in PR #150 (Abhishek) and retested by Ajendra on 2026-12-21 on `main` `a794399`: two Django processes on one database share the limit (attempts 1 to 5 return 400, 6 to 8 return 429 from both; SQLite, Compose not run), so R5 in `docs/security/RESIDUAL_RISK_STATEMENT.md` is closed. Remaining: the per-worker limitation text in the ARCHITECTURE §9 TD-04 record is out of date (Aryan); Priyanka's 429 UI handling.
**Labels:** `security` `M1` `severity:low` `owner:ajendra` · **Co-owner:** Abhishek (implements) · **Refs:** TD-04

**Description.** Re-verified 30 Nov: 15 consecutive failed logins all returned **400**; none returned 429. `config/settings.py` has no `DEFAULT_THROTTLE_CLASSES` or rates.

**Fix.** Ajendra decides the policy (for example a DRF `ScopedRateThrottle` on login) and records it in ARCHITECTURE §9 (TD-04). Abhishek implements it.

**Acceptance**
- [x] Repeated failed logins return 429.
- [ ] Test added; TD-04 updated. (Tests added and TD-04 is recorded in ARCHITECTURE §9; its per-worker limitation text needs updating — Aryan.)

**Also co-owner of:** ISSUE-048 (D-11 review, engine service auth), NEW-05 (access matrix). **Reviewer of:** ISSUE-011, 015, 017, 041, NEW-25 (audit) and NEW-27 (policy change), all merged in PR #118 on 8 Dec; your retests of ISSUE-011, 015, 017 and 041 are recorded in the remediation register; ISSUE-022/023, 024, 028 (CSP added in PR #113, awaiting your review); NEW-29 (removal of the unapproved semantic module); confirm the PR #110 audit-history role scoping in `policy.py` (`AUDIT_FULL_VISIBILITY_ROLES`).

---

## Adrika T Kumar

Product UX and Commercial Workflow Analyst. Area: `docs/product/` and the requirement content of `docs/MVP_FEATURES.md`.

### [High] NEW-32: Issue v1.3 of the configuration document and propose the attribute dictionary

**Status:** Partly resolved (14 Dec 2026): v1.3 was issued (11 Dec), and BNCS **confirmed it with comments** on 14 Dec ([record](docs/governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)). Remaining: (1) the **final controlled copy** with the comments, approval date 14 Dec 2026, reference `CFG-v1.3-CONF-01` and the filled §10 form; (2) the **CFG-06/11 dictionary for cumin seeds and black pepper**, with stable IDs, submitted to BNCS separately (v1.3-C6). The draft in PR #130 (valve body, mango pulp) does not count.
**Labels:** `product` `M6` `v2.2` `severity:high` `owner:adrika` · **Co-owners:** Alok (dictionary, technical content), Aryan (submission) · **Approver:** Mohan Das (D-25) · **Refs:** CFG-01 to CFG-12, D-29, [record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)

**Description.** BNCS reviewed v1.2 (4 Dec) and asked for a corrected v1.3 for final confirmation: "a correction and consolidation exercise, not another broad round of open questions". Matching configuration is not closed until BNCS confirms v1.3.

**Fix**
- Write each CFG direction in as a decision, not a question. Include the readings in §4 of the record so BNCS confirms them too.
- Correct Rule 9, which repeats the commercial price rule. Show Requirement Not Ready as a blocked precondition with no run, not under FAIL.
- Merge CFG-06 and CFG-11. Keep country codes only in CFG-12.
- Correct the out-of-date status: PR #116 **merged** on 8 Dec, and `main` no longer returns HTTP 503.
- Attach the [approved shortlist](docs/source-documents/InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf) (D-02/CRQ-001, approved by BNCS on 19 Nov 2026) and state the five categories. Ask BNCS to name the one or two active for the demonstration.
- Attach the PR #116 commit, the test report and the Section 7 documents. All are in §6 of the record.
- Record D-25. Update the document date and the response deadline. Format in Inter, 12-point body, black, white and grey.
- With Alok, propose the complete attribute dictionary and buyer-criteria vocabulary for **`CUMIN_SEEDS` and `BLACK_PEPPER`** (14 Dec). Each row needs a stable attribute ID, business definition, engine key, data type, canonical unit, controlled values, operator, Mandatory or Preferred, accepted evidence type, verification mode, declaration permission and Unknown handling (v1.3 §4.6). Map the standard fields (capacity, MOQ, price, origin, evidence) to their engine fields; do not duplicate them.
- **14 Dec:** issue the final controlled copy with BNCS's eight conditions (v1.3-C1 to C8), the approval date and the reference.

**Acceptance**
- [x] v1.3 covers every correction in §1 of the record and is sent to BNCS (v1.3 of 11 Dec, filed in `docs/source-documents/`).
- [x] BNCS confirmation is recorded in the register (confirmed with comments, 14 Dec 2026).
- [ ] Final controlled copy issued with the comments, approval date and reference.
- [ ] The cumin seeds and black pepper dictionary is proposed, then approved by BNCS with approver and date.

---

### [Medium] ISSUE-021: Product artefacts missing from the repository

**Status:** Partly resolved (8 Dec 2026): your PR #111 Product UX workbook (D-27 comparison, CR wording, v2.2 crosswalk and reconciliation) is in `docs/source-documents/` and indexed; its D-27 recommendations accompany the D-27 request to BNCS. Earlier: the three BNCS-approved dictionaries added on 2 Dec (PR #111); weekly reports for Weeks 1–4 filed (#88).
**Labels:** `docs` `product` `severity:medium` `owner:adrika` · **Refs:** AGENTS §C3, AUD-13, D-27, DS-23, DS-24

**Description.** The approved source workbooks are now in the repository, but they predate Baseline v2.2 and differ from it on the points in [DS-23](docs/governance/REGISTERS.md#8-source-discrepancy-register). Their open-decision IDs (`D-01`…, `BUY-D01`…) are local and collide with repository IDs (DS-24). `docs/product/` still does not exist: there is no working dictionary that maps the approved field IDs (SUP-01…, PRD-01…, BUY-001…) to v2.2 field IDs (SUP-001…, PRD-001…, BYR, REQ, ASM, EVD, MCH, DSP), no workflow state maps and no criteria drafts.

**Fix.** For D-27, prepare a one-page comparison for BNCS: each DS-23 item, the dictionary rule, the v2.2 rule, what is built and a recommendation. Then commit to `docs/product/`: a Markdown field dictionary that maps the approved dictionaries to v2.2 IDs, with conflicts marked "pending D-27"; the workflow state maps; the criteria vocabulary (ISSUE-046); and the v2.2 AC mapping for the MVP_FEATURES modules. Leave the source `.xlsx` files unedited.

**Acceptance**
- [x] Approved source dictionaries are in the repository (`docs/source-documents/`, 2 Dec 2026).
- [x] D-27 comparison given to Aryan for BNCS (workbook sheet *D-27 Comparison*, added 8 Dec 2026).
- [ ] Carried-over v1.4 sheets in the workbook marked superseded (seven categories, `target_market` gate, string-only buyer, preference ranking; DS-25).
- [ ] `docs/product/` exists with versioned artefacts linked from MVP_FEATURES.

---

### [Medium] ISSUE-046: Requirement criteria format not agreed (UI free text, API any JSON, engine structured)

**Status:** Open. **14 Dec:** the dictionary is for cumin seeds and black pepper. A mandatory evidence criterion must state its accepted assurance level, or the requirement cannot reach Ready (v1.3-C3; Ready-gate check in NEW-33). Alok's part done in PR #116 (engine vocabulary in `docs/ai/MATCHING_CONTRACT.md` §6; unknown operators and bare prefixes → 422). **11 Dec:** BNCS merged CFG-06 and CFG-11 into one item. Adrika and Alok propose the dictionary and vocabulary for one or two product types (cumin seeds and black pepper, chosen 14 Dec), and BNCS approves it (NEW-32). Do not implement unspecified attributes.
**Labels:** `integration` `M5` `M6` `severity:medium` `owner:adrika` · **Co-owners:** Abhishek (validation), Priyanka (UI), Alok (engine contract), Aryan (interface register) · **Refs:** v2.2 REQ-014, REQ-015, §9.2

**Description.** The requirements UI saves criteria as free text. Re-verified 30 Nov: the API accepts `mandatory_criteria=[{"anything": "goes"}, 42, "free"]` and `priority_weights={"x": 999}` with **201**. The engine evaluates only structured criteria. Buyer-entered weights contradict v2.2 (no hidden weights; D-05, D-21).

**Fix**
- **Adrika (with Alok):** propose the criteria vocabulary and attribute dictionary (NEW-32), including what each evidence criterion accepts: a declaration, presence only, or a source check (CFG-01).
- **Abhishek:** validate against it; drop or ignore `priority_weights`.
- **Priyanka:** render structured inputs.
- **Alok:** keep the engine contract aligned.
- **Aryan:** record the contract in IF-04 and IF-05.

**Acceptance**
- [ ] Invalid criteria return 400.
- [ ] UI, API and engine share one documented schema.

---

### [Medium] NEW-15: Re-base the matching acceptance criteria on D-21 and D-26

**Status:** Open
**Labels:** `product` `M6` `M11` `v2.2` `severity:medium` `owner:adrika` · **Approver:** BNCS · **Refs:** D-21, D-26, D-02

**Description.** On 30 Nov Aryan corrected **M6-AC5** to the BNCS wording (D-26) and annotated the criteria that still assume weighted or semantic scoring. The requirement text itself is Adrika's:
- **M6-AC3** still mentions "weighted contributions" and a "semantic signal"; **M6-AC6** "criteria/weights version" and a model ID; **M11-AC8** a "deterministic rules-only fallback" evidence item (withdrawn); MVP_FEATURES §7 pipeline steps 3–6 and the journey table row 5 ("weighted scoring, bounded semantic comparison").
- Category references: use the five categories approved under D-02/CRQ-001 (19 Nov 2026), and only Agriculture & Food, with cumin seeds and black pepper, in the demonstration (CFG-04, 14 Dec).

- **BNCS, 8 Dec 2026** ([record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)): partial specifications are Unknown; eligible results are in **neutral deterministic order** with no ranking by preference count; semantic similarity is **not approved** (so the v2.2 §3 *Could* drops out of the criteria). M6-AC1 ("never ranked as eligible ... whatever its preference or semantic score") drops the score wording.
- **BNCS, 11 Dec 2026** ([record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)): comparable contradictions give Fail automatically (CFG-02); only missing, expired or discrepant mandatory evidence needs a Reviewer-confirmed failure (CFG-01); only candidates that pass the prefilter get a result (CFG-05); Requirement Not Ready is a blocked precondition, not a failed result.
- **BNCS, 14 Dec 2026** ([record](docs/governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)): Agriculture & Food is the only active category, with cumin seeds and black pepper. Readiness is checked per candidate product (C1). Any requirement that is not Ready for Matching is blocked before a run, with no "Not Ready" status (C2). A mandatory evidence criterion with no assurance level blocks Ready (C3). Inactive categories are excluded with a reason, never failed (C4).
- **CR-05 gate question** (moved here from NEW-23, closed 8 Dec): v2.2 §6 marks CR-05 Required but §6.1 does not list it in the submission gate. The code follows §6.1. Confirm, or ask BNCS if it changes the gate.

**Fix.** Rewrite M6-AC1, M6-AC3, M6-AC6, M7, M11-AC8 and §7 to v2.2 §9 as clarified on 8 and 11 Dec (Pass / Unknown / Fail, Reviewer-confirmed evidence failure, prefilter, Met X of Y, neutral order, rules version, `Failed` run per D-26).

**Acceptance**
- [ ] No acceptance criterion requires weights, semantic scoring or a fallback engine.
- [ ] Requirement examples use only Agriculture & Food, cumin seeds or black pepper (CFG-04, 14 Dec).
- [ ] M6/M7 criteria state when Fail is automatic, when a Reviewer confirms an evidence failure, what the prefilter excludes, and that eligible results have a neutral order.

---

## Priyanka Singh

Frontend Web and Client-Side Integration Engineer. Area: `frontend/`.

### [Medium] ISSUE-043: List pages silently hide records beyond the first 25

**Status:** Partly resolved in PR #126 (merged 2026-12-11). Re-checked 14 Dec on `main`: `fetchAllPages` (`frontend/src/lib/api/client.ts`) is used by the Suppliers, Products and Requirements pages, and its unit tests pass (Vitest 83 passed). Remaining: there is no seed in `backend/` (ISSUE-029), so reachability of every seeded record has not been shown; Harish's E2E test is pending.
**Labels:** `frontend` `api` `M2` `M3` `severity:medium` `owner:priyanka` · **Co-owner:** Abhishek (page size) · **Tester:** Harish

**Description.** Re-verified 30 Nov: with 30 suppliers, `GET /api/v1/suppliers/` returns `count=30` and 25 results. The suppliers, products and requirements pages read only page 1.

**Fix.** Pagination controls (Priyanka), or a list page size that covers the seed, for example 100 (Abhishek), with a test (Harish).

**Acceptance**
- [ ] Every seeded record is reachable in each list.

---

### [Low] ISSUE-028: Content-Security-Policy header needs security review

**Status:** Partly resolved in PR #113 (2026-12-08): `next.config.ts` sets a Content-Security-Policy (`script-src 'self' 'unsafe-inline'`, plus `'unsafe-eval'` outside production), `Cross-Origin-Opener-Policy` and `X-DNS-Prefetch-Control`. Remaining: Ajendra's review and a console check on the main pages (not run: no browser session).
**Labels:** `security` `frontend` `severity:low` `owner:priyanka` · **Reviewer:** Ajendra

**Description.** `next.config.ts` sets four security headers but no CSP. ARCHITECTURE §7 requires one in Week 6.

**Acceptance**
- [ ] CSP added and reviewed by Ajendra; no console CSP errors on the main pages.

**Also co-owner of:** ISSUE-046 (structured criteria inputs), NEW-04 (unit, whole-day lead-time and country pickers; show legacy values for correction), NEW-31 (show candidates not included, with the reason), NEW-28 (Reviewer control for an evidence failure). The `/matching` and `/opportunities` screens (PR #113) call endpoints that do not exist yet; agree the shapes in `types.ts` with Abhishek and Alok (DEP-06, IF-08). **14 Dec:** offer only `AGRICULTURE_FOOD` and the cumin seeds and black pepper product types on the requirement and product forms, and require an assurance level on each mandatory evidence criterion (NEW-04, NEW-33). Disposition labels in `types.ts` (`Accept for Follow-up` etc.) should be the v2.2 codes `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION`, `REJECT` (D-06) when the API arrives.

---

## Abhishek Kumar

Application Backend and Access-Control Engineer. Area: `backend/config/`, serializers, views, permissions, services and URLs, `docs/api/openapi.yaml`, `requirements*.txt`, `.env.example`, `backend/README.md`.

### [High] NEW-33: Ready gate accepts evidence criteria without an assurance level and requirements in inactive categories

**Status:** Partly resolved in PR #138 (2026-12-15). Both checks are enforced on every Ready path: `mark-ready/` and the serializer (create as Ready, PATCH of a Ready requirement) share `apps/demand/services.py` (`ready_gate_errors`, `check_ready_gate`). C4: a category other than Agriculture & Food (accepted spellings `AGRICULTURE_FOOD`, `Agriculture and Food`, `AGRI_FOOD`, the same tokens as `apps/matching`) gets 400 with the reason, and a `denied` `mark_ready` audit event is written after the rolled-back transition. C3: each mandatory `required_evidence` entry needs `verification` (`presence` / `source_check`) or `declaration_permitted: true`; plain strings, unknown levels and source check plus declaration get 400; no default is written. Drafts stay storable in any category. Remaining: Harish updates `e2e/backend/test_week4_workflows.py::test_m5_ac1_ac5_create_ready_close_persists_and_audits` (C8 area), which still marks an Engineering Goods requirement Ready and now gets 400 under v1.3-C4; Adrika confirms the assurance-level wording and the block reason text (DEP-13; both marked UNAPPROVED in `services.py`); Priyanka's assurance-level input on the requirements form is in PR #135 (`963ec0d`), pending merge.
**Labels:** `api` `validation` `M5` `v2.2` `severity:high` `owner:abhishek` · **Co-owners:** Adrika (wording and allowed values, DEP-13), Priyanka (form inputs), Vishal (stored field if needed), Alok (engine side of C3 in NEW-30), Harish (tests) · **Refs:** v1.3-C3, v1.3-C4, CFG-01, CFG-04, D-15, [record](docs/governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)

**Description.** BNCS set two conditions on 14 Dec that the requirement gate (`mark-ready/`) must enforce:
- **C3:** a mandatory evidence criterion that does not state its accepted assurance level (declaration permitted, presence only, or source check) is incomplete and must stop the requirement from reaching Ready for Matching. Today `demand.required_evidence` is free JSON with no assurance level, and `mark-ready/` does not look at it.
- **C4:** a requirement in an inactive Phase 2 category must be blocked, with a recorded reason. Only Agriculture & Food (`AGRICULTURE_FOOD`) is active. Today any of the seven v1.4 working categories can reach Ready.

C2 is already met: there is no "Not Ready" status, and `matching_service.py` refuses any requirement that is not `ready_for_matching` before a run is created. Keep it that way.

**Fix.** Add both checks to the Ready gate, returning 400 with field errors in the standard shape and no state change. Record the inactive-category reason in the error and in the audit event. Accept the assurance level only from the values Adrika fixes under DEP-13, and do not invent a default. Update the policy and serializer notes and regenerate OpenAPI. Allowed values are configuration marked UNAPPROVED until they match the BNCS-approved wording.

**Acceptance**
- [x] `mark-ready/` returns 400 for a mandatory evidence criterion with no assurance level; test added. (`apps/demand/tests.py` `MarkReadyEvidenceAssuranceTests`, 2026-12-15.)
- [x] `mark-ready/` returns 400 with a recorded reason for a requirement outside `AGRICULTURE_FOOD`; test added. (`MarkReadyInactiveCategoryTests`: Chemicals, Textiles, Engineering Goods; the denied audit event persists.)
- [x] A Ready requirement in the active category with complete evidence criteria still passes; OpenAPI regenerated. (PostgreSQL backend per `docs/api/README.md`; only the `mark-ready/` description changed; a second run is identical.)

---

### [Medium] NEW-05: Align the role model with v2.2 (five roles)

**Status:** Blocked — D-22 (BNCS)
**Labels:** `security` `M1` `v2.2` `severity:medium` `blocked` `owner:abhishek` · **Co-owners:** Vishal (migration), Ajendra (access matrix) · **Refs:** v2.2 §4, §4.2, AC-06, AC-22, SEC-01, SEC-02

**Description.** v2.2 defines Administrator, Data Contributor, Analyst, Reviewer and Viewer. The code has three roles. AC-22 (Viewer denied) and SEC-01 cannot be tested. `policy.py` notes that `start-review` is gated to Reviewer while v2.2 §8.1 names the Analyst.

**Fix.** After D-22: add the roles and implement the §4.2 matrix, or record the approved CRQ that keeps three.

**Acceptance**
- [ ] `policy.py` matches the decided matrix; per-role tests exist.

---

### [Low] ISSUE-016: Evidence can be created without a supplier or product

**Status:** Partly resolved in PR #118 (2026-12-08). Serializer requires exactly one parent; orphan and double-parent creates return 400. Remaining: Vishal's `CheckConstraint` migration.
**Labels:** `validation` `M2` `severity:low` `owner:abhishek` · **Co-owner:** Vishal (constraint)

**Description.** Re-verified 30 Nov: `POST /api/v1/evidence/ {"document_type": "X", "evidence_reference": "SYN-2"}` returns **201** with both foreign keys null.

**Fix.** Serializer validation requiring exactly one parent (Abhishek); a `CheckConstraint` in a new migration (Vishal).

**Acceptance**
- [x] An orphan create returns 400; test added.

---

### [Low] ISSUE-017: Credentialed CORS still installed, contrary to TD-09

**Status:** Partly resolved in PR #118 (2026-12-08). `django-cors-headers` and its settings removed; test confirms no CORS headers. Remaining: the Playwright proxy smoke test (not run: no Docker) and the unused empty `CORS_ALLOWED_ORIGINS` at `docker-compose.yml` line 78.
**Labels:** `security` `config` `severity:low` `owner:abhishek` · **Reviewer:** Ajendra

**Description.** `config/settings.py` installs `corsheaders` with `CORS_ALLOW_CREDENTIALS = True` and default origins `localhost:3000`; `backend/.env.example` sets `CORS_ALLOWED_ORIGINS`. The single-origin design needs no CORS.

**Fix.** Remove `django-cors-headers`, its middleware and settings, and the `CORS_ALLOWED_ORIGINS` entries.

**Acceptance**
- [ ] No CORS headers are returned; the proxy smoke test still passes.

---

### [Low] NEW-19: Backend lint and format are not clean; Django range allows 5.1

**Status:** Open (re-run 8 Dec after PRs #116 and #118: `ruff check .` → 149 errors, `ruff format --check .` → 95 files; Ruff 0.17.5)
**Labels:** `tooling` `severity:low` `owner:abhishek` · **Co-owner:** Alok (`ai_matching`, `apps/matching`: 7 errors) · **Refs:** AGENTS §C5 evidence, ARCHITECTURE §1

**Description.** On 30 Nov `ruff check .` in `backend/` reported **138 errors** (registry 39, accounts 33, demand 21, readiness 18, config 9, audit 8, matching and engine 7, others 3) and `ruff format --check .` would reformat **86 files**. Re-run on 2 Dec after PR #110 (Ruff 0.17.5): **146 errors, 93 files**. CI does not run Ruff (ISSUE-045). `requirements.txt` pins `Django>=5.1,<5.3`, while the stack is Django 5.2 LTS.

**Fix.** Run `ruff check --fix` and `ruff format` in a **separate formatting-only PR** (AGENTS.md §G exception; §B rule 5), after the logic fixes in this section merge, fix the rest by hand, and pin `Django>=5.2,<5.3`.

**Acceptance**
- [ ] `ruff check .` and `ruff format --check .` are clean in `backend/`.

---

**Also co-owner of:** ISSUE-043 (page size), ISSUE-046 (criteria validation), NEW-06 (sign off the application-layer changes merged in PR #108; shared cache for the throttle), ISSUE-042 (schema choice), ISSUE-048 (service auth), NEW-28 (Reviewer action for an evidence failure: permission, reason and audit event), NEW-30 (contract change), NEW-31 (prefilter report in the match-run API), NEW-04 (serializers; stop silently mapping country names; offer only `AGRICULTURE_FOOD` and its two product types). **Build work (not an issue, tracked in [INTEGRATION_PLAN §7](docs/governance/INTEGRATION_PLAN.md#7-week-8-sequence-after-the-v13-confirmation-14-december-2026)), which BNCS confirmed on 11 Dec may continue now:** match-run API with D-26 failure handling and authorised retry, disposition API, agreement of engine contract `0.3.0-proposed` and of the PR #113 request shapes.

---

## Vishal Chauhan

Data and Platform Services Engineer. Area: `models.py` and `migrations/` in every app, `backend/seed/`, `docs/data/`, the `db` service.

### [High] ISSUE-042: Two divergent buyer-requirement schemas; `database/` is still not integrated

**Status:** Open (worse: the 26 Nov dashboard indexes, #80, were added to `database/`, not `backend/`)
**Labels:** `database` `integration` `M5` `severity:high` `owner:vishal` · **Co-owners:** Abhishek, Alok; Aryan records the decision · **Refs:** v2.2 §2.2, §2.3

**Description.** `database/` is a standalone Django project whose models (versioned requirements, criteria tables, new indexes) the running backend does not use. The backend uses a flat `BuyerRequirement` with JSON criteria and no versions. Work keeps landing in the unused project, and no `MatchRun`, `MatchResult` or disposition model exists in `backend/` for Week 6 (DEP-04).

**Fix.** Choose one schema for `backend/apps/demand` (recommended: migrate the versioned design in, aligned with v2.2 REQ and BYR fields), move the indexes and seed with it, and record what happens to `database/`.

**Acceptance**
- [ ] One authoritative demand schema in `backend/`; CI tests it; decision recorded.

---

### [Medium] ISSUE-008: Editing a ready requirement overwrites it; no version history

**Status:** Open
**Labels:** `database` `M5` `severity:medium` `owner:vishal` · **Co-owner:** Abhishek · **Refs:** v2.2 REQ-003, AC-18, AC-21, D-17, D-26

**Description.** `BuyerRequirement.version` is only an optimistic-concurrency counter; edits overwrite the row. Match runs cannot reference the exact input version (AC-18), and D-26 requires a failed run to preserve the input version.

**Fix.** Add a version snapshot model (with ISSUE-042); a material edit to a ready requirement creates a new version or returns it to Draft; runs store the version ID.

**Acceptance**
- [ ] Old versions are retrievable after an edit; tests added.

---

### [Medium] ISSUE-029: No synthetic demo seed in `backend/`

**Status:** Open
**Labels:** `database` `demo` `M11` `severity:medium` `owner:vishal` · **Tester:** Harish · **Refs:** AUD-08, v2.2 §3.2, AC-25

**Description.** `seed_demo` exists only in `database/` and seeds buyer requirements only. The demo journey and AC-25 cannot be reproduced on the running backend.

**Fix.** Add `seed_demo` to `backend/` meeting v2.2 §3.2 (≥3 suppliers × 2 products, 3 requirements, 6 runs, at least one Eligible, one Information Required, one Not Eligible, one expired document, one discrepancy; one user per role with `DEMO_USER_PASSWORD`). Use only **Agriculture & Food (`AGRICULTURE_FOOD`) with cumin seeds (`CUMIN_SEEDS`) and black pepper (`BLACK_PEPPER`)** (CFG-04, decided 14 Dec), the approved unit, day and country codes, and monthly capacity (CFG-08). Include a candidate whose product has no Ready assessment while another product of the same supplier does (v1.3-C1). Do not seed inactive-category products under CFG-04; cover the v1.3-C4 `category_not_active` behavior with a matching test fixture instead. Add a requirement whose evidence criterion has no assurance level, which must not reach Ready (v1.3-C3). Specification attributes wait for the approved dictionary (NEW-32). All data stays synthetic.

**Acceptance**
- [ ] `python manage.py seed_demo` runs on an empty database and is idempotent; documented in IMPLEMENTATION.md.

---

### [Medium] ISSUE-030: Product origin defaults to "India"; no certifications field

**Status:** Open
**Labels:** `database` `M3` `severity:medium` `owner:vishal` · **Co-owners:** Adrika, Alok · **Refs:** v2.2 PRD-016, §10.1

**Description.** Re-verified 30 Nov: a product created without `origin` reads back as `India` (`registry/models.py` line 132); `currency` defaults to USD. A mandatory origin rule could see a false Pass. Certifications exist only in evidence text.

**Note (2 Dec).** v2.2 PRD field `origin_country` is required with the rule "India for pilot products", and the BNCS-approved M2/M3 dictionary (PRD-07) makes origin conditional with granularity to be defined. A silent default still hides "not entered". **11 Dec (CFG-12):** the stored code is `IN`, and existing free-text values are flagged, not mapped. Whether `IN` may be pre-filled visibly is part of D-27.

**Fix.** Migration making `origin` blank by default (set it explicitly at creation, or pre-fill India visibly if D-27 allows); agree the certificate representation with Adrika and Alok.

**Acceptance**
- [ ] Unknown origin is stored and shown as unknown; migration plus impact note.

---

### [Medium] NEW-04: Align category and other controlled values; add the Buyer Organisation entity

**Status:** Open. **Unblocked 11 Dec:** units (CFG-03), lead time (CFG-09), country codes (CFG-12), the price unit (CFG-07) and the five approved categories (D-02). **Unblocked 14 Dec:** the active category is **`AGRICULTURE_FOOD`** and the product types are **`CUMIN_SEEDS`** and **`BLACK_PEPPER`** (CFG-04). **Blocked:** supplier types and Buyer Organisation — D-27, then D-23.
**Labels:** `database` `v2.2` `severity:medium` `owner:vishal` · **Co-owners:** Abhishek (serializers), Alok (engine category rule), Priyanka (pickers) · **Refs:** D-02, CRQ-001, v2.2 §5.1, BYR-001–003, D-23

**Description**
- **Categories (D-02, CRQ-001):** BNCS approved five shortlist categories on 19 Nov 2026, replacing the v2.2 codes (`ENG_COMPONENT`, `INDUSTRIAL_INPUT`, `SHELF_STABLE_FOOD`): **Agriculture & Food, Minerals & Metals, Marine Products, Chemicals, Petroleum Products**. `demand.ProductCategory` has seven values (includes Textiles, Engineering Goods, Electronic Goods; no Petroleum Products), taken from the v1.4 buyer dictionary's seven *working* groups. That dictionary is now in `docs/source-documents/`; under D-02 its categories are superseded, and its own Product Scope sheet marks them "pending finalisation". Update the model docstring that cites v1.4. `registry.Product.product_category` is free text. Matching rule 2 (category fit) needs one shared list.
- **Units (CFG-03):** `registry.QuantityUnit` is `MT`, `KG`, `PIECES`, `BOXES`, `CONTAINERS`; BNCS approved only `PIECE`, `KILOGRAM`, `METRIC_TONNE`, `LITRE`, `CARTON`. `demand.quantity_unit` is free text.
- **Lead time (CFG-09):** whole calendar days only. `LeadTimeUnit` allows weeks and months, and `demand.required_lead_time_unit` is free text.
- **Countries (CFG-12):** ISO 3166-1 alpha-2. `Product.origin` and `demand.target_market` are free text, and the registry serializer silently maps "India" and "China" to codes.
- **Price unit (CFG-07):** unit must match exactly, but neither products nor requirements store a price unit.
- **Other code lists (D-23 open, D-27 first):** supplier types differ from v2.2 §5.1; Buyer Organisation is a name field, not an entity. The built values follow the BNCS-approved M2/M3 and v1.4 field dictionaries, so do not change supplier types or add the entity until D-27 says whether v2.2 or the dictionary governs (DS-23).

**Fix.** Now: approved unit, day and country codes and a price unit in `registry` and `demand`, with a migration and impact note. Spelling variants of an approved unit may be normalised. Flag `BOXES`, `CONTAINERS`, weeks, months and free-text countries for the user to correct; do not convert or map them. Also now: one shared list of the five approved categories using stable codes, with `AGRICULTURE_FOOD` the only active one, and a product-type code (`CUMIN_SEEDS`, `BLACK_PEPPER`) on products and requirements. Flag legacy and free-text categories for correction rather than mapping them. Inactive categories stay storable but are excluded from matching (v1.3-C4, NEW-31, NEW-33). After D-23: supplier types and `BuyerOrganisation`.

**Acceptance**
- [ ] Registry, demand and engine share the approved unit, lead-time and country codes; migration plus impact note reviewed by Abhishek, Alok and Harish.
- [ ] Legacy values are flagged, and a test proves none is converted or silently mapped.
- [ ] Price unit stored on products and requirements.
- [ ] The five approved categories (D-02) shared by all three; only `AGRICULTURE_FOOD` active and offered in the demonstration; `CUMIN_SEEDS` and `BLACK_PEPPER` stored as product types.
- [ ] Supplier types and Buyer Organisation aligned after D-23.

---

### [Low] ISSUE-031: Seed criteria use `unknown_policy="exclude"` and inconsistent country codes

**Status:** Open
**Labels:** `database` `severity:low` `owner:vishal` · **Refs:** v2.2 §9.3

**Description.** `database/apps/demand/management/commands/seed_demo.py` (lines 205–206) sets `unknown_policy="exclude"` and compares `"IN"`, while the registry stores "India". Under v2.2 an unknown mandatory value means INFORMATION_REQUIRED.

**Acceptance**
- [ ] Seeded requirements demonstrate v2.2 unknown handling (moot if ISSUE-029 replaces this seed).

---

### [Low] ISSUE-032: Database integration and backup notes are stale

**Status:** Partly resolved in PR #123 (merged 9 Dec 2026): `backup-recovery.md` no longer cites port 5433. Re-checked 11 Dec: `backend-integration-notes.md` still refers to `database_backup_temp/` (lines 5, 63) and `DB_PORT=5433` (line 34).
**Labels:** `docs` `severity:low` `owner:vishal`

**Description.** `database/docs/backend-integration-notes.md` refers to `database_backup_temp/` and `DB_PORT=5433`; `backup-recovery.md` and `test-evidence.md` also cite port 5433. The package is `database/` and Compose uses 5432.

**Acceptance**
- [ ] The notes work when followed literally.

**Also co-owner of:** NEW-05 (role migration), ISSUE-016 (evidence parent constraint), NEW-28 (store the Reviewer's confirmed evidence failure, reason and actor), NEW-31 (candidate query including the assessment–product link (v1.3-C1), product archive state, stored "not included" report, versioned Complete→Active mapping (v1.3-C5)). **Week 7 build (DEP-04):** `MatchRun`/`MatchResult`/disposition models in `backend/` storing input version, rules version and error reference for D-26 (was a co-owner part of NEW-01, closed 8 Dec). BNCS confirmed on 11 Dec that this work may continue now. PR #123 (merged 9 Dec) added `database/` restore and index evidence (ISSUE-032).

---

## Alok Tiwari

AI Matching and Data Intelligence Engineer. Area: `backend/apps/matching/`, `backend/ai_matching/`, `docs/ai/`.

> **Message from Aryan (BNCS v1.3 confirmation recorded 14 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)).** BNCS confirmed v1.3 with comments. Before PR #130 can merge, it needs five changes. (1) Take readiness from the latest Review Complete assessment **linked to the candidate product**, not the supplier's latest (C1). (2) Remove the `presence` default on `EvidenceCriterionInput.verification`: a missing assurance level is Unknown (C3). (3) Exclude candidates in inactive categories as "not included" with a reason, never a Category Fail (C4). (4) Make the Complete→Active reading a versioned mapping that the run record cites (C5). (5) Use the category code `AGRICULTURE_FOOD`, not `AGRI_FOOD`. Replace the valve and mango draft dictionary with one for cumin seeds and black pepper, with Adrika (C6). Acceptance comes after merge, finalised versions and regression evidence (C8).
>
> **Message from Aryan (BNCS directions recorded 11 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)).** BNCS approved the engine returning **Fail** automatically for structured, comparable contradictions (CFG-02), so what you built in #116 stays and NEW-28 shrinks to the Reviewer-confirmed *evidence* failure. Please do not add a "pending confirmation" state. Three rules do change: evidence (CFG-01), price ranges (CFG-07) and capacity period (CFG-08). They are in **NEW-30**, and the prefilter is **NEW-31**. You also propose the attribute dictionary with Adrika (NEW-32). Where the message below says only a Reviewer may record a failure, this one replaces it.
>
> **Message from Aryan (BNCS decisions recorded 8 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)).** Thank you for #116: neutral ordering, no weights or scores, evidence gaps as Unknown and the D-26 error path all match what BNCS has now confirmed, and the old `/match` 503 tied to D-05 is gone (QA-008 closed). Two follow-ups come from the 8 Dec response: **NEW-28** (only an authorised Reviewer may record a confirmed failure) and **NEW-29** (semantic similarity is not approved). The category attributes and candidate-inclusion rules must come from BNCS configuration (D-29); please do not add attribute lists of your own.
>
> **Earlier message (30 Nov 2026).** **M6-AC5** must be read as prohibiting a *secondary* "rules-only fallback". It no longer says the MVP cannot use a rules-only engine: that wording conflicted with the approved Baseline v2.2 and has been corrected. Under **D-21** the MVP engine **is** the v2.2 deterministic rules engine. Under **D-26**, if the engine cannot complete deterministic rule evaluation, the run is `Failed`, the input and rules versions are preserved, an audit event with an error reference is recorded, a safe failure message is shown and an authorised retry is allowed. The engine must not produce an eligibility result, bypass a mandatory rule, invoke an alternative engine (semantic or otherwise), or record a disposition. NEW-01 and NEW-21 below are now unblocked.

### [Medium] NEW-28: No way for a Reviewer to confirm a mandatory-evidence failure

**Status:** Partly resolved. Alok's engine part in PR #130 (2026-12-14): the engine accepts `reviewer_confirmed_failure {reason, audit_event_id}` on an evidence item; that criterion is Fail with it and Unknown without it, and the engine never creates one itself. **Checked 2026-12-22 on `main` at `6f81990`:** Abhishek's Reviewer action `POST /api/v1/evidence/{id}/confirm-failure/` (Reviewer only; policy UNAPPROVED, D-09, role re-confirmed with D-22) and Vishal's `registry.ConfirmedEvidenceFailure` storage are merged, and `supplier_selector._confirmed_failure()` sends the latest confirmation to the engine, end to end. **Checked 2026-12-24 on `main` at `c54f264`:** the Reviewer control is in the UI: `frontend/src/app/(workspace)/suppliers/page.tsx` shows "Confirm Failure" only to the `reviewer` role and calls `POST /api/v1/evidence/{id}/confirm-failure/` with a reason (read in the code; the UI was not run by Alok). With it, all four co-owner parts are on `main`; what remains is the policy check below, which is Aryan's. **Policy check raised:** the confirmation applies to the whole evidence item (contract `0.4.0`), while the `criterion_id` is kept for audit; Aryan to check with Adrika and BNCS under CFG-01 whether it should apply only to that criterion (that would need `criterion_id` in `EvidencePayload` and a contract bump). Raised 8 Dec 2026; **re-scoped 11 Dec** after CFG-01 and CFG-02, severity High → Medium.
**Labels:** `ai-matching` `M6` `M7` `v2.2` `severity:medium` `owner:alok` · **Co-owners:** Abhishek (API, permission, audit), Vishal (storage), Priyanka (UI) · **Reviewer:** Ajendra (permission) · **Refs:** D-04, CFG-01, CFG-02, v2.2 §9.2 rule 7, AC-19

**Description.** This issue first said the engine must not return Fail on its own. BNCS decided otherwise on 11 Dec: structured, comparable contradictions may Fail automatically, which is what the engine does. What remains is mandatory **evidence**. Missing, expired or discrepant evidence stays Unknown unless an authorised Reviewer records an objective confirmed failure with a reason and an audit event, and no such action exists.

**Fix**
- **Abhishek:** a Reviewer-only action on a mandatory evidence criterion, with a mandatory reason and an audit event in the same transaction; policy entry marked UNAPPROVED until D-22. Refuse it for free text, missing data or incompatible units (CFG-02).
- **Alok:** accept the recorded confirmation as engine input; that criterion then gives Fail.
- **Vishal:** store the confirmation, reason, actor and time.
- **Priyanka:** the Reviewer control.

**Acceptance**
- [x] Missing, expired or discrepant evidence is Unknown without a confirmation and Fail with one. Engine level, PR #130: `test_reviewer_confirmed_failure_is_the_only_evidence_fail`, `test_engine_never_invents_a_confirmed_failure`; passed 2026-12-14.
- [x] A non-Reviewer gets 403; a missing reason gets 400; an audit event is written. Abhishek's `apps/registry/tests/test_confirm_failure_api.py`: `test_analyst_and_admin_get_403`, `test_missing_criterion_or_blank_reason_is_400`, `test_reviewer_confirms_a_failure_with_its_audit_event`, `test_audit_failure_rolls_back_and_stores_nothing` → 14 passed, 2026-12-22 (SQLite).
- [x] A criterion the engine cannot interpret cannot be turned into a confirmed failure. `test_free_text_and_non_evidence_criteria_are_refused`, and `NonEvidenceCriteriaAgreeWithEngineTests`, which keeps the refused keys equal to the engine's `FIELD_REGISTRY` and `ATTRIBUTE_PREFIXES` → passed in the same run. End to end with the real engine: `apps/matching/tests/test_confirmed_failure_flow.py` (UNKNOWN before the confirmation, FAIL with its reason and audit event ID after) → passed in the integration run (73 passed).

---

### [High] NEW-30: Align the engine rules with the BNCS configuration directions

**Status:** Resolved in PR #130 (merged; in local `main` at `379b814` on 2026-12-16) and the follow-up PR from branch `fix/alok-week8-implementation` (2026-12-16). Rules `v2.2-rules-r2`, contract `0.4.0`. The 14 Dec conditions are applied in commit `7892030`; the D-02 categories and the C3 "declaration permitted" level are added in the merge-resolution commit:
- no default assurance level: undefined gives Unknown, and "declaration permitted" counts as a defined level (v1.3-C3);
- `AGRICULTURE_FOOD` is the code, and `AGRI_FOOD` is only an alias;
- all five D-02 categories are recognised, so the four inactive ones are excluded rather than evaluated (v1.3-C4).

**16 Dec (v1.3-C8):** post-merge regression run on `main`, then `-proposed` removed from both versions with no rule or field change ([TEST_REPORT_v1.3.md](docs/ai/TEST_REPORT_v1.3.md) §4). **22 Dec:** Abhishek's match-run API and Vishal's storage, merged on `main`, are built on the finalised contract and pass end to end ([TEST_REPORT_v1.3.md](docs/ai/TEST_REPORT_v1.3.md) §5). Still with others: Aryan records the contract in the interface register (IF-05, IF-08); BNCS gives final acceptance. Raised 11 Dec 2026.
**Labels:** `ai-matching` `M6` `v2.2` `severity:high` `owner:alok` · **Co-owners:** Abhishek (contract), Harish (tests) · **Refs:** CFG-01, 03, 07, 08, 09, 12, v1.3-C3, v1.3-C8, [record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)

**Description.** The engine (`v2.2-rules-r1`) gives different results from the BNCS directions, and some are a **false Pass**:

| Direction | Now | Required |
|---|---|---|
| CFG-01 evidence | Any of five conditions passes, including Self-Declared | Self-Declared passes only if the criterion permits a declaration. Unverified documents pass only a presence-only criterion, never a source check. |
| CFG-07 price | Passes when the supplier's minimum is within the buyer's maximum | Minimum above the buyer's maximum: Fail. Supplier's maximum within it: Pass. Overlap: Unknown. Currency, unit and basis must match exactly. |
| CFG-08 capacity | Period shown but ignored | Compare monthly capacity with a one-month quantity. An incompatible period or a shorter fulfilment window: Unknown. |
| CFG-03 units | `MT`, `KG`, `PIECES`, `BOXES`, `CONTAINERS`, `LITRE`, `CARTON` | `PIECE`, `KILOGRAM`, `METRIC_TONNE`, `LITRE`, `CARTON`; spelling aliases allowed; no conversion |
| CFG-09 lead time | Compares weeks with weeks and months with months | Whole calendar days only; anything else Unknown |
| CFG-12 countries | Maps `INDIA` and `CHINA` to codes | ISO alpha-2 codes only; free text flagged |

**Fix.** Change the rules in `ai_matching/services/` and the mirrored Django payloads, and update `docs/ai/`. Increment the rules version. The evidence acceptance type and the price unit are new inputs, so agree the contract change with Abhishek. Keep `-proposed` in the contract version until the conditions of v1.3-C8 are met (BNCS confirmed v1.3 with comments on 14 Dec), then set the approved version. Align the category list with the five approved under D-02, with `AGRICULTURE_FOOD` as the code of the only active one, together with NEW-04. Where the directions are silent, use §4 of the record.

**Acceptance**
- [x] Pass, Fail and Unknown tests for each row, including overlapping price ranges and quarterly or yearly capacity (`test_cfg07_price_range_against_buyer_maximum`, `MonthlyCapacityTests`, `RequiredEvidenceTests`, `test_only_cfg03_canonical_units_exist`, `test_weeks_or_months_on_both_sides_are_unknown_not_compared`, `test_country_codes_are_iso_alpha2_and_names_are_never_mapped`).
- [x] The v2.2 worked examples A–C still reproduce. They run in their own v2.2 categories, which are Phase 2 under v1.3-C4 (`WORKED_EXAMPLE_CATEGORIES`).
- [x] Rules version incremented in the engine and Django (`v2.2-rules-r2`, finalised 16 Dec from `v2.2-rules-r2-proposed`; checked equal by `test_shared_constants_agree`); `docs/ai/MATCHING_CONTRACT.md` §6 updated.
- [x] An evidence criterion with no assurance level gives Unknown, never a default (v1.3-C3): `EvidenceAssuranceLevelTests`, `test_undefined_evidence_assurance_level_is_unknown_through_the_engine`.
- [x] Post-merge regression on `main` shows PASS, FAIL, UNKNOWN and D-26 failure handling; the rules and contract versions are finalised (v1.3-C8). 2026-12-16: on `main` at `379b814`, engine 197 passed, 2 skipped, `apps` 295 passed; finalised (`0.4.0`, `v2.2-rules-r2`): PASS 4, FAIL 3, UNKNOWN 18, D-26 3 + 14 named tests passed ([TEST_REPORT_v1.3.md](docs/ai/TEST_REPORT_v1.3.md) §4.3).

**Evidence (2026-12-14, PR #130 branch after merging `origin/main`, SQLite):**
- `pytest ai_matching/tests` → 197 passed, 2 skipped;
- `REQUIRE_ENGINE_TESTS=1 pytest --ds=config.settings apps/matching` → 115 passed;
- `ruff check ai_matching apps/matching` → All checks passed.

Pre-merge report: `docs/ai/TEST_REPORT_v1.3.md`. Not run: PostgreSQL, Docker Compose.

---

### [High] NEW-31: No candidate prefilter; every candidate gets an eligibility result

**Status:** Resolved in PR #130 (merged; in local `main` at `379b814` on 2026-12-16; post-merge `apps/matching` → 115 passed). The 14 Dec conditions are applied in commit `7892030`:
- readiness comes from the latest Review Complete assessment whose `linked_products` include the candidate product (`latest_review_complete_assessment(assessments, product_id)`, `run_matching(assessments_by_product=…)`, v1.3-C1);
- Phase 2 categories are excluded as "not included" with `category_not_active`, and a Phase 2 requirement is blocked (v1.3-C4);
- `SUPPLIER_STATUS_MAPPING` (`COMPLETE → ACTIVE`), version `mvp-supplier-status-v1`, is cited on every run record and audit event (v1.3-C5).

The co-owners' parts are also done on `main` (checked 2026-12-22): Vishal stores the report with the run (`MatchRun.excluded_candidates`, DEP-04) and added the product archive state (`Product.record_status`); Abhishek's `POST /api/v1/matching/runs/` loads assessments with `linked_products` and its response lists the not-included candidates (`test_prefilter_report_lists_excluded_candidates`). Raised 11 Dec 2026.
**Labels:** `ai-matching` `integration` `M6` `v2.2` `severity:high` `owner:alok` · **Co-owners:** Vishal (query, product archive state, storage), Abhishek (API), Priyanka (display), Harish (tests) · **Refs:** CFG-05, D-29, v1.3-C1, C4, C5, [record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)

**Description.** BNCS decided that only Active suppliers, non-archived products and the latest Review Complete assessment with a `READY_FOR_MATCHING` outcome may enter a run. `supplier_selector.py` maps every product it is given and filters nothing, and the readiness outcome does not affect the run. `registry.Product` has no status, so a product cannot be archived. The supplier status is `complete` rather than Active (DS-23 item 1).

**Fix.** Filter in Django before the engine call. Record every candidate left out, with its reason, in a prefilter report stored with the run. Send only the rest to the engine. **14 Dec:** take the readiness outcome from the latest Review Complete assessment whose `linked_products` include the candidate product (C1). Exclude candidates outside `AGRICULTURE_FOOD` as "not included" with a reason (C4). Read "Active" as `complete` through an explicit, versioned mapping recorded with each run, for the MVP only (C5).

**Acceptance**
- [x] Draft or archived suppliers, archived products, and suppliers without a latest Review Complete and `READY_FOR_MATCHING` assessment never reach the engine (`test_draft_supplier_is_not_included`, `test_archived_supplier_is_not_included`, `test_archived_product_is_not_included`, `test_supplier_without_review_complete_assessment_is_not_included`; the archived product is also tested with the real `Product.record_status` field, `test_prefilter_excludes_archived_product_model`).
- [x] Each one appears as "not included" with a reason and has no eligibility result (`_assert_not_included`: not sent to the engine, run record and audit counts).
- [x] A later assessment that is not ready excludes a supplier that was ready before (`test_latest_review_complete_is_chosen_and_newer_drafts_are_ignored`, `test_review_complete_but_not_ready_is_not_included`).
- [x] A product with no Ready assessment of its own is excluded even when another product of the same supplier is Ready (C1): `test_only_assessments_linked_to_the_product_count`, `test_assessment_cited_for_another_product_does_not_count`, `test_reads_linked_products_from_the_real_model`.
- [x] A candidate in an inactive category is "not included" with a reason and never gets a Category Fail (C4): `ActiveCategoryTests`, `test_engine_not_included_candidate_is_recorded_without_a_result`.
- [x] The run record cites the version of the Complete→Active mapping (C5): `test_supplier_status_mapping_version_is_recorded`.

**Evidence (2026-12-14):** `REQUIRE_ENGINE_TESTS=1 pytest --ds=config.settings apps/matching` → 115 passed (SQLite). Not run: PostgreSQL.

---

### [Medium] NEW-29: Unapproved semantic-similarity module still ships with the engine

**Status:** **Resolved in the PR from branch `fix/alok-ai-matching-integration-updates` (2026-12-22)**, after the co-owners' parts merged: Ajendra's `test_sec_19` no longer imports a provider and `security.yml` no longer lists `requirements-semantic.txt`; Abhishek removed the `EMBEDDING_*` lines from `.env.example` and `docker-compose.yml`. This PR deletes the whole `ai_matching/providers/` package, replaces the test that tolerated it with `test_engine_code_loads_no_embedding_provider_or_model`, and removes the "kept for `test_sec_19`" wording from `docs/ai/` and ARCHITECTURE §6. Earlier, in the PR from branch `fix/alok-week8-implementation` (PR #140, 2026-12-16), removed from the engine: `services/semantic_matcher.py`, `services/similarity.py`, `providers/base.py`, `providers/download_model.py`, `requirements-semantic.txt`, the `EMBEDDING_*` settings in `core/config.py`, `EmbeddingGenerationError` and `SimilarityComputationError`, the embedding-ready text in preprocessing (and "semantic signal" wording in its warnings), the four semantic `/health` fields, and `test_embeddings.py`, `test_real_model.py`, `test_similarity.py`. `docs/ai/` and ARCHITECTURE §6 now say semantic similarity is not approved and removed. **Optional follow-up, Ajendra's file:** `test_sec_19` still allows an existing `providers/` folder holding `embedding_provider.py`; now that the folder is gone, it can assert its absence (his "one-line follow-up"). `docs/security/MATCHING_THREAT_REVIEW.md` still cites `providers/embedding_provider.py`.

Raised 8 Dec 2026.
**Labels:** `ai-matching` `security` `v2.2` `severity:medium` `owner:alok` · **Reviewer:** Ajendra · **Refs:** D-05, D-11, D-28 (8 Dec)

**Description.** BNCS stated on 8 Dec 2026 that "semantic similarity is not approved". `/match` does not use it, but the engine still contains `services/semantic_matcher.py`, `services/similarity.py`, the `providers/` embedding classes, `requirements-semantic.txt`, the `EMBEDDING_*` settings, `semantic_library_available` in `GET /health`, `test_embeddings.py` and `test_real_model.py`, and `docs/ai/` still describes semantic similarity as an optional v2.2 *Could*. The `.env.example` still lists `EMBEDDING_*` variables.

**Fix.** Remove the module, its settings, health fields, optional requirements file and tests, or, if you want to keep it for Phase 2, move it out of the deployed engine package and state in `docs/ai/` that it is not approved. Ajendra reviews. Do not add any other AI code; the only proposed experiment is draft Mandarin translation (D-28), which is not scheduled.

**Acceptance**
- [x] The deployed engine has no embedding or similarity code path, setting or dependency. 2026-12-22: `ai_matching/providers/` deleted; `NoSemanticModuleTests` (including `test_engine_code_loads_no_embedding_provider_or_model`), `test_health_has_no_semantic_or_embedding_fields`, `test_settings_have_no_embedding_configuration`: `pytest ai_matching/tests` → 158 passed; Ajendra's `test_sec_19`, `test_sec_21`, `test_sec_32`, `test_sec_33` → 4 passed. Negative check: a temporary `providers/` file importing `sentence_transformers` made `NoSemanticModuleTests` fail (2 failed), and it passed again once removed.
- [x] `docs/ai/` and `.env.example` say semantic similarity is not approved (D-28). `docs/ai/` since 2026-12-16; `.env.example` section 3 ("Semantic similarity is not approved (BNCS, 8 Dec 2026; D-11 closed, NEW-29), so there are no embedding settings"), checked 2026-12-22.

---

### [Medium] ISSUE-048: Unrecorded embedding model in committed defaults; no engine service auth

**Status:** Partly resolved in PR #116 (2026-12-08, merged). Done and re-verified 8 Dec: `.env.example` has `EMBEDDING_PROVIDER=none` and an empty `EMBEDDING_MODEL_NAME`; `/health` reported `semantic_required: false` (since 16 Dec, NEW-29, `/health` has no semantic fields at all). D-11 is now closed as not approved (BNCS, 8 Dec). Remaining: the engine service-auth decision (proposal in `docs/ai/MATCHING_CONTRACT.md` O-3; Ajendra and Abhishek decide, Aryan records it in ARCHITECTURE §9).
**Labels:** `ai-matching` `config` `security` `severity:medium` `owner:alok` · **Co-owners:** Ajendra, Abhishek · **Refs:** AUD-07, D-11, D-21

**Description.** Root `.env.example` still sets `EMBEDDING_PROVIDER=sentence_transformers` and `EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2` (lines 80–81), with the comment "semantic matching is mandatory". The `matching` image does not install the library. The engine accepts any caller on the Docker network.

**Fix.** Set `EMBEDDING_PROVIDER=none` and leave `EMBEDDING_MODEL_NAME` empty (not needed after D-21); fix the comment; make `/health` report whether the library is importable; Ajendra and Abhishek decide on a shared-secret header for engine calls (ARCHITECTURE §9).

**Acceptance**
- [x] No model name in committed defaults; `/health` reflects reality (8 Dec).
- [ ] Service-auth decision recorded.

**Re-checked 2026-12-11:** `.env.example` lines 80–85 and `docker-compose.yml` lines 52–53 default to `EMBEDDING_PROVIDER=none` with an empty model name; `GET /health` reports `semantic_required: false` and `semantic_library_available` (`test_api.py` passes). The box stays unticked only because the service-auth decision (Ajendra, Abhishek; recorded by Aryan) is still not recorded. Alok's part is done; nothing more can be implemented until that decision exists.
**Re-checked 2026-12-16:** with NEW-29 the engine no longer reads any `EMBEDDING_*` variable and `/health` has no semantic fields, so the first box stays met. Abhishek proposed the variable name `MATCHING_INTERNAL_TOKEN` for the shared secret (O-3 proposes the header `X-Engine-Token`). Code waits for Ajendra's and Abhishek's decision and Aryan's §9 record.
**Re-checked 2026-12-22** on `main` at `6f81990`: `.env.example` and `docker-compose.yml` have no `EMBEDDING_*` lines, and `.env.example` states that semantic similarity is not approved, so the first box stays met. ARCHITECTURE §9 still has no service-authentication entry and neither side reads a token, so the second box stays open. Status unchanged: **Blocked — service-auth decision (Ajendra, Abhishek; recorded by Aryan).**
**Re-checked 2026-12-23** on `main` at `5284154`: no change; ARCHITECTURE §9 has no service-authentication entry. **Blocked — service-auth decision (Ajendra, Abhishek; recorded by Aryan).**

---

**Work without an issue ID yet, for Aryan to add (2026-12-23, PR #165 from branch `fix/alok-product-type-gate`; merged on `main`, merge commit `50006af`):**
- **Product type exact-match gate (BNCS Q5; evaluation pack P-03, EV-18). Resolved in PR #165 (merged by 2026-12-24).** Contract `0.5.0`, rules `v2.2-rules-r3`. The engine adds rule `PRODUCT_TYPE` after category fit: a missing, unrecognised or different candidate `product_type_code` is FAIL and `NOT_ELIGIBLE` (BNCS's exception to "missing = Unknown"); a requirement in `AGRICULTURE_FOOD` without a valid product type is refused (422 `requirement_incomplete`); `product_type_code` can never be a mandatory criterion or a preference (422). `request_builder` and `supplier_selector` send the fields Vishal (#159) and Abhishek (#160) added. Docs: `docs/ai/MATCHING_CONTRACT.md` (0.5.0), `EVALUATION_PACK.md`, `README.md`, `PREPROCESSING.md`, ARCHITECTURE §6.2–§6.3.
- **APR-19, no default evidence condition. Resolved in PR #165 (merged by 2026-12-24).** `supplier_selector.evidence_condition()` no longer turns an unreviewed item into `DOCUMENT_RECEIVED_UNVERIFIED`; it sends an empty condition, which satisfies no criterion (UNKNOWN) until a user records the condition through the verify action.
- **APR-18, evidence matched by stable IDs, not names. Blocked:** needs controlled evidence type codes (with the attribute dictionary, D-29) and a `criterion_id` on requirement evidence entries (Vishal, Abhishek) before the contract can carry them (`MATCHING_CONTRACT.md` O-11).
- **Evidence (2026-12-23, local Windows, SQLite, `REQUIRE_ENGINE_TESTS=1`):**
  - `pytest ai_matching/tests` → 180 passed (`test_evaluation_pack.py` 19 passed, including `ProductTypeCases`);
  - Alok's Django files (`test_evaluation_pack_api`, `test_services`, `test_views`, `test_contract`, `test_request_builder`, `test_integration`) → 131 passed;
  - `pytest --ds=config.settings apps` → 420 passed, **5 failed**, all in `apps/matching/tests/test_confirmed_failure_flow.py` (not Alok's file; see below);
  - CI's QA suites (`e2e/backend` week 4–6 and controls) → 261 passed, 20 skipped, **8 failed**, all in `test_week5_matching.py`: 7 use the `market` fixture without a product type; 1 (`[unreachable]`, timeout instead of unavailable) does not involve the changed code and was not checked on `main`;
  - `ruff check` on the changed code → passed. Not run: PostgreSQL, Docker Compose.
  - **After merging `main` at `d3f38d5` into the branch (PR #165 review, APR-40):** `pytest ai_matching/tests` → 180 passed; `pytest --ds=config.settings apps` → 425 passed; QA suites → 268 passed, 20 skipped, 1 failed (`[unreachable]`, Windows only, see below); `manage.py check` → no issues; `makemigrations --check` → no changes; `ruff check ../e2e` and the matching code → passed.
- **Post-merge regression on `main` at `c54f264` (2026-12-24, contract O-10):** see [TEST_REPORT_v1.3.md](docs/ai/TEST_REPORT_v1.3.md) §6. The other two items of that day: the technical sign-off on Adrika's attribute dictionary and approval sheet v0.9.2 (APPROVED WITH CONDITIONS, technical compatibility only; not BNCS approval), recorded in [ATTRIBUTE_DICTIONARY_PROPOSAL.md](docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md); and the handover notes with the carry-forward list, [HANDOVER.md](docs/ai/HANDOVER.md).
- **What the co-owners had to change before the PR could pass CI (their files; all done before the merge, kept for the record):**
  - **Abhishek:** `apps/matching/tests/test_api.py` `MatchRunApiBase` — `product_type_code="CUMIN_SEEDS"` on the `Product` in `make_candidate()` and in `make_requirement()` (the Ready gate already requires it); `apps/matching/tests/test_confirmed_failure_flow.py` `EvidencePayloadConfirmedFailureTests.item()` — `review_status="document_received_unverified"` instead of `"unreviewed"`, so the line-188 assertion holds with APR-19. **Done in this PR with Abhishek's approval (2026-12-23); fixture lines only.** After it: `pytest --ds=config.settings apps/matching` → 179 passed, 0 failed.
  - **Harish:** `e2e/backend/test_week5_matching.py` `market` fixture — `product_type_code="CUMIN_SEEDS"` on the three products and the requirement. **Done in this PR with Harish's approval (2026-12-23); fixture lines only.** After it: `test_week5_matching.py` → 90 passed, 4 skipped, 1 failed (`[unreachable]`: timeout instead of unavailable on the local Windows machine; the engine is never reached, so not related to this change). The PR #165 review confirmed it also fails on `main` on Windows without this PR, and CI on Linux passed.
  - **Priyanka:** **Done on `main` (checked 2026-12-24 at `c54f264`).** The product and requirement forms ask for `product_type_code` (PR #155). The "Record Condition" modal on `/suppliers` calls `POST /api/v1/evidence/{id}/verify/` (`frontend/src/app/(workspace)/suppliers/page.tsx`, test `evidence-verify.test.tsx`; PR #166, merged straight after PR #165), so a user can record an evidence condition and APR-19 no longer leaves form-added evidence without a way to satisfy a criterion. The matching screen shows each finding's `criterion_name` from the API, which the engine sends as "Product type" for the product type rule.
  - **Vishal:** `seed_demo`'s synthetic mismatch run stores the rule as `PRODUCT_TYPE_MISMATCH`; the engine's rule code is `PRODUCT_TYPE` (criterion key `product_type_code`). Align it if the demo should match the live engine.
  - **Aryan:** record BNCS Q5 and APR-19 in the decision register, and the contract change in the interface register (IF-05, IF-08).

**Also co-owner of:** ISSUE-046 (engine criteria contract), NEW-19 (Ruff lint and format in matching code; Alok's part resolved 17 Dec).
- ISSUE-046, Alok's part (2026-12-03, PR #116; updated 2026-12-11): the engine's configured-criterion vocabulary is documented in `docs/ai/MATCHING_CONTRACT.md` §6 and now follows CFG-03, CFG-07, CFG-08, CFG-09, CFG-10 and CFG-12; the engine rejects unknown keys, operators, non-day lead times, non-monthly capacity, price criteria without basis or price unit, and mandatory export or language criteria with 422. The CFG-06/CFG-11 attribute dictionary is a proposal with Adrika (`docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md`, not approved). The shared schema, API validation and UI remain with Adrika, Abhishek, Priyanka and Aryan.
- NEW-19, Alok's part: **Resolved in the formatting-only PR from `chore/new-19-ruff-format` (2026-12-17)**, raised after PR #140 merged (AGENTS §G). Ruff 0.17.7, default settings (the repository has no Ruff configuration), from `backend/`:
  - `ruff format ai_matching apps/matching` → 36 files reformatted, 18 unchanged; no logic change, line endings kept.
  - `ruff format --check ai_matching apps/matching` → 54 files already formatted; `ruff check ai_matching apps/matching` → All checks passed.
  - Tests unchanged before and after: `pytest ai_matching/tests` → 158 passed; `pytest --ds=config.settings apps/matching apps/accounts/tests/test_security_posture.py` → 177 passed; `pytest --ds=config.settings apps` → 295 passed (SQLite, `REQUIRE_ENGINE_TESTS=1`).
  - The rest of NEW-19 (the other backend apps and the `Django>=5.2,<5.3` pin) stays with Abhishek.
  - **Re-checked 2026-12-22** on `main` at `6f81990` (Ruff 0.17.8): `ruff check` on Alok's matching code (`ai_matching`, `apps/matching/services`, `schemas`, `integrations`) → All checks passed. `ruff format --check ai_matching apps/matching` → 6 files would be reformatted: one is Alok's (`apps/matching/tests/test_services.py`, one line added with the `price_unit` change), the other five are Vishal's (`models.py`, `migrations/0001_initial.py`, `migrations/0002_matchdisposition.py`, `management/commands/seed_demo.py`, `tests/test_persistence.py`, which also carry the 17 lint findings). Alok's line goes in a separate formatting-only PR (AGENTS §G).

**CFG and v1.3 dependencies (updated 2026-12-22), for the co-owners. Not Alok's code; listed so they are not lost:**
- **Done on `main` (checked 2026-12-22 at `6f81990`, read in the code and covered by the passing suites in [TEST_REPORT_v1.3.md](docs/ai/TEST_REPORT_v1.3.md) §5):**
  - Vishal: `price_unit` on `Product` and `BuyerRequirement` (CFG-07); the product archive state `record_status` (CFG-05); `ConfirmedEvidenceFailure` storage (CFG-01); `MatchRun`, `MatchResult` and `MatchDisposition` with `DjangoMatchRunPersister`, storing `excluded_candidates` and `supplier_status_mapping_version` (DEP-04); `seed_demo`.
  - Abhishek: `POST /api/v1/matching/runs/`, which loads each product's assessments with `linked_products` and calls `run_matching(assessments_by_product=…, persister=…)`; the authorised retry `/{id}/retry/`; the disposition API; the demand Ready gate for evidence assurance levels (NEW-33); the Reviewer action `POST /api/v1/evidence/{id}/confirm-failure/` (CFG-01); the `EMBEDDING_*` lines removed from `.env.example` and `docker-compose.yml`.
  - Priyanka: the assurance-level input on the demand form (CFG-01, v1.3).
- **Still open:**
  - **Vishal:** canonical units and ISO country defaults at the source (CFG-03, CFG-09, CFG-12: `BOXES`, `CONTAINERS`, `WEEKS`, `MONTHS`, "India", "China"; NEW-04).
  - **Priyanka:** run the `/matching` page against the real API. (The Reviewer "confirm evidence failure" control for NEW-28 is on `main`, checked 2026-12-24.)
  - **Aryan, with Adrika:** CFG-01 policy check: does a Reviewer-confirmed failure apply to the whole evidence item (as built, contract `0.4.0`) or only to the criterion it was confirmed for? Raised by Abhishek, 2026-12-22. No change until it is decided.
- **Adrika:**
  - the final controlled copy of configuration v1.3;
  - the CFG-06/CFG-11 dictionary for cumin seeds and black pepper with Alok (`docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md`, stable-ID skeleton ready), submitted separately to BNCS;
  - the closure package with the D-02/CRQ-001 source.
- **Aryan:** record the BNCS directions, D-25 and the v1.3 approval date and reference in the decision register.

**GitHub issues #119 and #120 (raised by Harish, 2026-12-04):** both fixed on the PR #116 branch on 2026-12-04 (`run_matching()` checks the response against the request; malformed `warnings`/`run_warnings` raise `InvalidMatchingPayloadError`), and present in this branch's code. Tests: `test_views.py` (`test_response_*_fails_the_run`) and `test_contract.py` (`test_malformed_*`, `ResponseMatchesRequestTests`), passing on 2026-12-11 and again on 2026-12-16 (post-merge, 14 named tests passed). PR #116 merged on 8 Dec, so both can be closed on GitHub.

---

## Harish Pal

QA and Test Automation Engineer. Area: `docs/qa/`, `e2e/`, test jobs in `.github/workflows/`.

### [Medium] ISSUE-045: CI skips most backend suites, Ruff and the OpenAPI drift check

**Status:** Open — fix proposed in open PR #121 (not merged on 8 Dec). `pytest apps` now collects readiness and demand (NEW-10, closed in PR #118), but `ci.yml` on `main` still runs a fixed list. Coordinator review of 8 Dec: mark the known failures as expected (strict xfail) so `main` stays green, and rebase `test_week5_matching.py` on #116, which removed names it imports.
**Labels:** `ci` `testing` `severity:medium` `owner:harish` · **Co-owners:** Alok, Abhishek · **Refs:** AUD-05, ARCHITECTURE §8

**Description.** `ci.yml` runs only `apps/accounts/tests`, `apps/registry/tests`, `apps/dashboard/tests` and `apps/audit/tests` (the last two added by PR #110, 1 Dec), `e2e/backend/test_controls.py` and the `database/` demand tests. Not run: `apps/matching/tests`, `backend/ai_matching/tests` (148 tests), the readiness and demand tests (NEW-10), Ruff, and an OpenAPI drift check. `REQUIRE_ENGINE_TESTS=1` is not set.

**Fix.** Install `backend/ai_matching/requirements-dev.txt`, set `REQUIRE_ENGINE_TESTS=1`, run `pytest apps` in full and the engine suite; add `ruff check` and `manage.py spectacular` with `git diff --exit-code docs/api/openapi.yaml`. Add the D-26 failed-run case to the matching tests once NEW-01 lands.

**Acceptance**
- [ ] All suites run on every PR; a drifted schema fails CI.

---

### [Low] ISSUE-038: QA defect register and `e2e/README.md` are out of date

**Status:** Open — fix proposed in open PR #121 (not merged on 8 Dec)
**Labels:** `qa` `docs` `severity:low` `owner:harish`

**Description.** `docs/qa/defects.md` still lists QA-001 to QA-006 as open. Known state: QA-001 fixed for the 401 case (superseded by ISSUE-022/023); QA-003 fixed but caused ISSUE-009; QA-004 (= AUD-01) fixed in #83; QA-005 partly fixed (ISSUE-011); QA-006 fixed. `e2e/README.md` still says `npm ci` is blocked and that the M4 API is missing.

**Fix.** Retest QA-001 to QA-006, record results and follow-up links; refresh `e2e/README.md`.

**Acceptance**
- [ ] Each QA defect has a retest result and current status.

---

### [Low] NEW-22: v2.2 AC and SEC IDs not traced; Week 1 QA file misplaced

**Status:** Open — fix proposed in open PR #121 (not merged on 8 Dec)
**Labels:** `qa` `docs` `severity:low` `owner:harish` · **Refs:** AUD-12

**Description.** `docs/qa/traceability.md` contains no v2.2 `AC-xx` or `SEC-xx` IDs (0 matches on 30 Nov). `docs/w1.md` (Harish's Week 1 QA deliverables) sits at the `docs/` root instead of `docs/qa/`.

**Fix.** Map AC-01–AC-25 and SEC-01–SEC-06 to `M#-AC#` and tests; move `docs/w1.md` into `docs/qa/` and fix links.

**Acceptance**
- [ ] Every v2.2 AC and SEC ID appears in the traceability matrix with a coverage status.

**Also co-owner of:** ISSUE-045 now covers running the readiness and demand tests in CI (NEW-10 closed), NEW-28 (tests for a Reviewer-confirmed evidence failure), NEW-30 and NEW-31 (rule and prefilter tests for each CFG direction and the 14 Dec conditions; the post-merge regression evidence BNCS asked for, v1.3-C8), NEW-33 (Ready-gate tests), ISSUE-043 (no-hidden-records test), ISSUE-029 (seed verification).

---

## Closed log

Resolved issues, newest first. Each was re-verified on the date shown.

| ID | Owner | Issue | Resolved in | Verified |
|---|---|---|---|---|
| NEW-02 (AUD-03, AUD-04) | Priyanka | UI showed "Verified" labels and percentage scores that v2.2 forbids | PRs #113 and #126 (merged 8 and 11 Dec) | 14 Dec: search of `frontend/src` finds no rendered "Verified" badge, readiness percentage or "% Match" (the only "Verified" is a backend status value in the `EvidenceReviewStatus` type); `safeguards.test.ts` in the Vitest run, 83 passed |
| ISSUE-022/023 | Priyanka | "Demo session" fallback faked a logged-in workspace | PR #126 (merged 11 Dec) | 14 Dec: no `FALLBACK_DEMO_USER`, `NEXT_PUBLIC_DEMO_MODE` or `demo-session` in `frontend/src`. Ajendra's review to record |
| ISSUE-024 | Priyanka | Unvalidated `next` parameter after login | PR #126 (`fc5dece`, merged 11 Dec) | 14 Dec: `sanitizeNextUrl` accepts only `^/(?![/\\])` paths whose parsed origin stays internal, otherwise `/dashboard`; the coordinator review finding is fixed; `redirect.test.ts` passes. Ajendra's review to record |
| NEW-16 | Priyanka | Requirements page reported success when the server did not save | PR #126 (merged 11 Dec) | 14 Dec: no `localRequirements` in `frontend/src`; transitions use `mark-ready/` and `close/`; `safeguards.test.ts` passes |
| NEW-17 | Priyanka | Matching and requirement copy described weighted and semantic scoring | PR #126 (`850b255`, `fc5dece`, merged 11 Dec) | 14 Dec: no "weighted", "semantic" or "Ranking Preferences" copy; preferences read "Met X of Y ... without weights or ranking"; `schema.d.ts` no longer has `average_readiness` |
| ISSUE-019 | Ajendra | Dependency scanning covered one manifest; no `check --deploy` | PR #108 (merged 9 Dec) | 11 Dec by source reading: `security.yml` audits all six Python manifests and both npm lockfiles and runs `check --deploy`; the scheduled run on `main` passed on 10 Dec. HSTS and SSL-redirect warnings stay tracked as SEC-17 |
| ISSUE-020 | Ajendra | Security register out of date; one document empty | PR #108 (merged 9 Dec) | 11 Dec: AUD-01 and AUD-15 retests are recorded (SEC-10, SEC-11); `SECURITY_HEADERS_AND_CONTAINER_REVIEW.md` is written |
| ISSUE-044 | Abhishek, Ajendra | Example passwords published in `backend/README.md` | PR #118, plus the gitleaks rule in PR #108 | 11 Dec: the literals remain only in text about this finding (this file, the gitleaks rule comment, the security register and a weekly report) and in tests; the rule is in `.gitleaks.toml` and the scheduled scan passed on 10 Dec |
| NEW-01 (AUD-02, QA-008) | Alok | Engine not re-based on the v2.2 deterministic rules engine | PR #116 (merged 8 Dec) | 8 Dec: `pytest ai_matching` → 164 passed, 2 skipped; §9.2 order, §9.3 results, Met X of Y, neutral order, error reference on failure read in source. Follow-ups: NEW-28 (Reviewer-confirmed failure), NEW-29 (semantic module); storage and API in DEP-04 / IF-08 |
| NEW-21 | Alok | `docs/ai/` and ARCHITECTURE §6 described mandatory semantic matching | PR #116 (merged 8 Dec) | 8 Dec: `docs/ai/` and §6.1–§6.3 describe the rules engine; the remaining stale ARCHITECTURE lines (status, layout, §9 D-11, §10) corrected by Aryan in this re-audit |
| NEW-23 | Abhishek | `criteria/` question text did not match v2.2 §6 | PR #118 (merged 8 Dec) | 8 Dec: 18 of 18 questions match Adrika's CR wording sheet word for word; D-03 note updated. CR-05 gate question moved to NEW-15 |
| NEW-10 | Abhishek | Readiness and demand tests never collected | PR #118 (merged 8 Dec) | 8 Dec: `pytest --ds=config.settings apps` → 238 passed, 1 skipped, including `apps/readiness/tests.py`, `apps/demand/tests.py` and the new `test_api.py` files. CI wiring stays in ISSUE-045 |
| ISSUE-006 | Abhishek | Failing audit write still let the change commit | PR #118 | 8 Dec: rollback tests in the 238-pass run |
| ISSUE-007 | Abhishek | Requirement status writable by PATCH; closed requirement could reopen | PR #118 | 8 Dec: `RequirementTransitionTests` pass. Client impact: NEW-16 |
| ISSUE-009 | Abhishek | Product partial update failed with an existing price | PR #118 | 8 Dec: `ProductPricedPartialUpdateTests` pass |
| ISSUE-010 | Abhishek | Admins could not reactivate a user | PR #118 | 8 Dec: `UserReactivationTests` pass (policy UNAPPROVED, D-09) |
| ISSUE-011 | Abhishek | Authenticated CSRF failures returned `permission_denied` | PR #118 | 8 Dec: `CsrfErrorCodeTests` pass. Ajendra's review still to record |
| NEW-24 | Abhishek | Reviewed assessment editable by PATCH | PR #118 | 8 Dec: `AssessmentEditLockTests` pass |
| NEW-25 | Abhishek | Evidence-condition change not audited | PR #118 | 8 Dec: `AssessmentEvidenceAuditTests` pass |
| NEW-27 | Abhishek | Evidence `verify` was Reviewer-only | PR #118 | 8 Dec: registry verify tests pass (Analyst and Admin allowed, Reviewer 403; UNAPPROVED, D-09) |
| ISSUE-041 | Abhishek | Insecure configuration defaults | PR #118 | 8 Dec: `SecureSettingsDefaultsTests` pass; `SECRET_KEY` required, `DEBUG` defaults False, SQLite only with `USE_SQLITE=True`. Ajendra's review still to record |
| ISSUE-015 | Abhishek | OpenAPI schema and Swagger UI public | PR #118, plus IMPLEMENTATION.md note in this re-audit | 8 Dec: `SchemaAccessTests` pass |
| NEW-26 | Abhishek | Decimal-string `version` caused a 500 | PR #118 | 8 Dec: version tests pass |
| NEW-07 (AUD-11) | Priyanka | `middleware.ts` route guard vs TD-10 | PR #113 (merged 8 Dec) | 8 Dec: `frontend/src/middleware.ts` absent; TD-10 updated |
| ISSUE-025 | Priyanka | Dashboard counts wrong beyond 25 records; errors shown as 0 | PR #113 (merged 8 Dec) | 8 Dec by source reading: `dashboard/page.tsx` reads `total_*` counts and the work queue from `/api/v1/dashboard/summary/`, shows "—" while loading or on error and an error banner on failure. Not run against a 30-record seed |
| ISSUE-018 (AUD-06) | Abhishek | Committed OpenAPI schema stale; regeneration went to a duplicate file | PR #110 (`e5f9297`, merged 1 Dec) | 2 Dec: fresh `manage.py spectacular` matches `docs/api/openapi.yaml` (assessment, dashboard and audit paths present; removed auth paths gone); `backend/openapi-schema.yaml` deleted. Frontend types still to regenerate (NEW-17); CI drift check still open (ISSUE-045) |
| ISSUE-001 (AUD-01, QA-004) | Abhishek | Anonymous onboarding routes allowed privilege escalation | PR #83 (merged via #109, 29 Nov) | 30 Nov: routes absent from `accounts/urls.py`; Ajendra's retest record pending (ISSUE-020) |
| ISSUE-014 | Abhishek | Anonymous account enumeration via `verify/status/` | PR #83 | 30 Nov: route removed |
| ISSUE-003 (AUD-15) | Abhishek | Django admin stored plaintext passwords; superuser grantable | PR #84, `084eff8` | 30 Nov: `UserAdmin` subclasses Django's; `test_security_posture.py` passes |
| ISSUE-002 | Abhishek | `DELETE /auth/users/{id}/` hard-deleted accounts | PR #85 | 30 Nov: DELETE → 405, row kept |
| ISSUE-005 | Abhishek | Analysts could mark evidence verified | PR #86, `d427a9f` | 30 Nov: registry verify tests pass. **Note (2 Dec):** the reason and audit event are correct, but restricting `verify` to Reviewers does not follow v2.2 §4.2 and §7.1 (Analyst or Administrator). Reopened as NEW-27. |
| ISSUE-004 | Abhishek | Material actions not audited; empty `changes` | PR #87, `da011e7` | 30 Nov: evidence create writes 1 event; supplier update diff populated |
| ISSUE-013 | Abhishek | No readiness or demand tests | #101, #104 | 30 Nov: 16 tests pass when run explicitly; collection gap is NEW-10 |
| NEW-09 | Aryan | Public exploit detail for open AUD-01 / AUD-15 | Fixes merged (#83, #84) | 30 Nov: both defects closed; README and IMPLEMENTATION warnings updated |

Closed or merged in the 21 Nov triage of the 19 Nov audit: ISSUE-026 (preview fallback removed), 027 (Next.js patched), 033 (matching pipeline merged, #72), 034 and 035 (#72), 039 and 040 (governance registers); ISSUE-012 merged into 041, 036 into NEW-01, 037 into 048; 047 tracked in the [integration plan](docs/governance/INTEGRATION_PLAN.md).
