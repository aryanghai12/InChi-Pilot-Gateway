# InChi Pilot Gateway — Open Issues by Member

| | |
|---|---|
| **Re-verified on** | **30 December 2026**, `main` at `296d2a2`: open issues checked against the code and the [BNCS response of 30 December](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md). Closed: NEW-03, NEW-15, NEW-34, NEW-48. Added: NEW-50 to NEW-53. Unblocked: NEW-44, NEW-49, NEW-40. Before that: **25 December 2026**, `main` at `14980b1` (after PRs #188 to #191 and #193): every open issue checked against the code. Closed today: NEW-05, NEW-36, NEW-37, NEW-43, ISSUE-008, ISSUE-031, ISSUE-042, ISSUE-043 and ISSUE-048. Added: NEW-45 to NEW-48. **Updated 26 December** for `main` at `1311507`: PR #192 merged. Closed: NEW-19, ISSUE-028 and ISSUE-032. NEW-45, NEW-41 and NEW-39 updated. **Updated again 26 December** for `main` at `6a9f4a4`: PRs #196, #197 and #198 merged. Closed: NEW-41, NEW-47 and ISSUE-045. NEW-04, NEW-15 and ISSUE-030 updated. NEW-45 (evidence clarification) closed after Adrika's review of PR #184; the policy question it contained is now NEW-49. Merge dates use Indian time. Earlier audits: 24, 23, 17, 14, 11, 8 and 2 December and 30 November 2026 (see the Git history of this file). |
| **Maintained by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1). Re-verified at least weekly. |
| **How verified** | Run on 25 December on `14980b1` (Windows, SQLite, Python 3.14, `REQUIRE_ENGINE_TESTS=1`): every backend app → **518 passed, 14 skipped**; `ai_matching` → **204 passed**; QA suites → **306 passed, 7 skipped**; Vitest → **108 passed**; frontend typecheck and lint → clean; `manage.py check` → no issues; `makemigrations --check --dry-run` → no changes; CI and Security CI passed on `14980b1`. **26 December, `1311507`:** `ruff check .` and `ruff format --check .` in `backend/` (0.17.3) → clean. CI on that commit (PostgreSQL 17): backend apps → **532 passed**, `ai_matching` → **204 passed**, QA suites → **308 passed, 5 skipped**. **26 December, `6a9f4a4`:** CI (PostgreSQL 17) → backend apps **535 passed**, `ai_matching` **206 passed**, QA suites **308 passed, 5 skipped**, Vitest **108 passed**, backend Ruff clean. The same backend code on Windows with SQLite → **521 passed, 14 skipped**; **206 passed**; **306 passed, 7 skipped**. **30 December, `296d2a2`:** the scheduled CI run (PostgreSQL 17) → backend apps **535 passed**, `ai_matching` **206 passed**, QA suites **308 passed, 5 skipped**, Vitest **108 passed**, Playwright smoke **12 passed**, Ruff clean; Security CI passed. No test was run locally for this update. **Not run by Aryan:** the Docker Compose stack, Playwright and the live screens. Harish ran the first two on `da3e179` ([QA record](docs/qa/closure-2026-12-25.md)). |
| **Severity** | Build manual §9: **Critical** must close before acceptance. **High** must close or have an approved, documented workaround. **Medium/Low** stay visible. |
| **Governing baseline** | [Baseline v2.2](docs/source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) with the dated BNCS decisions of 30 Nov and 8, 11 and 14 Dec 2026, and the BNCS decisions of 23 Dec 2026 ([record](docs/governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)). BNCS approved request v1.2 on 23 Dec, so the APR items in it are decided, except APR-14, APR-21 and APR-44. The three clarifications of APR-43 were approved on 25 Dec ([25 Dec record](docs/governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)). **The response of 30 Dec 2026 ([record](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)) is final for the close-out** and approves APR-20 and APR-46 to APR-48. **The final direction of 31 Dec 2026 ([record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md))** conditionally approves the dictionary (APR-14) and decides APR-49, DS-32 and DS-35. See the [decision register](docs/governance/REGISTERS.md#11-business-decisions). |
| **GitHub Issues tab** | Not read for this audit. Fixes were traced through merged PRs and confirmed in the code. Open PRs are noted on their issues but not counted as fixes. Close any GitHub issue whose entry below is in the [closed log](#closed-log). |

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
| [Aryan Ghai](#aryan-ghai) | **NEW-53** (High), NEW-08 (Low) |
| [Ajendra Nath Tripathi](#ajendra-nath-tripathi) | None as primary owner; reviews and retests listed in the section |
| [Adrika T Kumar](#adrika-t-kumar) | NEW-32 (High), ISSUE-021, ISSUE-046 (Medium) |
| [Priyanka Singh](#priyanka-singh) | None as primary owner; checks listed in the section |
| [Abhishek Kumar](#abhishek-kumar) | NEW-39, NEW-49 (High), NEW-35, NEW-44, NEW-46, **NEW-52** (Medium) |
| [Vishal Chauhan](#vishal-chauhan) | **NEW-50** (High), NEW-40, ISSUE-030, NEW-04 (Medium) |
| [Alok Tiwari](#alok-tiwari) | **NEW-54** (High), NEW-42, **NEW-51** (Medium) |
| [Harish Pal](#harish-pal) | None as primary owner; checks listed in the section |

**Bold** marks issues added on 30 and 31 December. No Critical issue is open.

**Deadline: 3 January 2027** for the build, the tests and the handover (D-30). No Phase 2 work and no added scope. What is not finished is handed to BNCS as outstanding.

**To build now (decided by BNCS on 30 Dec):** NEW-44, NEW-49, NEW-50, NEW-51, NEW-52 and the rule in NEW-40. NEW-46 was decided on 25 Dec. **31 Dec:** also NEW-54 and the archived-product part of NEW-35.

**Waiting for BNCS (activation of the dictionary, APR-14):** the parts of ISSUE-046, NEW-42 and NEW-49 that need active attributes or commodity evidence mappings. Building the attributes switched off is allowed (NEW-54). The order of work per member is in [INTEGRATION_PLAN §9](docs/governance/INTEGRATION_PLAN.md#9-what-each-member-does-next).

---

## Aryan Ghai

Technical Project Coordinator, Product Operations and Integration Governance. Area: `docs/governance/`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `ISSUES.md`, the weekly-report process, ARCHITECTURE §9–§10 records.

### [High] NEW-53: One final handover to BNCS by 3 January 2027

**Status:** Open (raised 30 Dec 2026). Replaces the open part of NEW-03.
**Labels:** `governance` `M11` `severity:high` `owner:aryan` · **Co-owners:** all pack owners · **Recipient:** BNCS Product Authority (Mohan Das) · **Refs:** [30 Dec record](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §10, D-30, APR-14, 21, 27, 35 to 39, R8, R10

**Description.** BNCS wants one indexed submission and no further revision requests. Each item needs a version or repository reference, an owner, a status and a link to evidence. There is one final status list: completed and verified; completed but unverified; outstanding, with impact, next action, evidence and proposed BNCS owner.

**Fix**
- Keep the [final status list](docs/governance/handover-index.md#final-status-list) current, and fix the final commit.
- Collect the final packs from their owners and name every gap.
- APR-21: hand over the filed shortlist and the versions and dates of the three field dictionaries. Record the missing originals. Do not backdate anything.
- Record the transfer and receipt of the indexed ZIP. Describe the synthetic data: size, version, origin, coverage and cases not covered (DS-32, no quota).
- Give Albert what is needed to check APR-46, R8, R10 and UAT.

**Acceptance**
- [x] BNCS response of 30 Dec recorded and filed; registers and acceptance criteria updated.
- [x] BNCS final direction of 31 Dec, the NEW-32 pack and the submission recorded and filed ([record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md)).
- [ ] Every item in §10 of the record is in the status list with version, owner, status and evidence.
- [ ] Final commit named, with test results that were actually run on it.
- [ ] Six packs indexed; missing parts listed as outstanding.
- [ ] Submission sent by 3 January 2027 and its date recorded.

---

### [Low] NEW-08: Missing or non-template weekly reports

**Status:** Open (re-checked 30 Dec 2026). Priyanka filed Week 8. Only the members can write the rest.
**Labels:** `governance` `weekly-report` `severity:low` `owner:aryan`

**Description.** State of `docs/daily-reports/`:
- **Complete, Weeks 1 to 8:** Abhishek, Ajendra, Alok, Aryan (Week 8 added late on 23 Dec), Harish, Vishal.
- **Adrika:** Weeks 5 to 8 missing.
- **Priyanka:** Week 8 filed in the template (26 Dec, PRs #199 and #200); Weeks 1 to 7 are filed without the template headings.
- **Vishal:** a report for Week 9 is in open PR #194.

**Fix.** Remind each member. Only that member writes the report (late ones carry `_Recorded late on YYYY-MM-DD._`). List what is still missing in the BNCS report.

**Acceptance**
- [ ] All Week 1 to 8 reports present in the template.

**Done outside the issues above (25 Dec):** the [handover index](docs/governance/handover-index.md), [demonstration runbook](docs/governance/demo-runbook.md), [known limitations](docs/governance/known-limitations.md), [Phase 2 backlog](docs/governance/phase-2-backlog.md) and the [final report](docs/governance/final-report.md) (interim) are written. They are not final until the build, the live demonstration and UAT are complete.

**Also co-owner of:** ISSUE-046 (record the criteria contract as IF-04/IF-05).

---

## Ajendra Nath Tripathi

Cybersecurity and DevSecOps Engineer. Area: `docs/security/`, security jobs in `.github/workflows/`, `.gitignore`, security test cases.

No open issue as primary owner (NEW-06 closed 23 Dec).

**Done:** three-role access matrix, closure conditions 7 and 8 (PR #170, 24 Dec); reviews of PRs #172, #173 and #174.

**Done 25 and 26 Dec** ([comment on PR #184](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/184#issuecomment-8067882598); register entries in PR #195, [register §7](docs/security/REMEDIATION_REGISTER.md#7-follow-up-retests-25-dec-2026-main-14980b1)):
- Engine token (ISSUE-048, TD-13; PRs #180, #181): meets every TD-13 condition. Low note: replace the placeholder token in any shared environment. R6, F3 and SEC-14 updated in `docs/security/`.
- NEW-39: permission, mandatory reason, scope and audit retested (PRs #182, #185); passed. Low note for Vishal: `registry_confirmedevidencefailure` has no database trigger (optional hardening).
- Role policy (NEW-05, PR #179): the access matrix matches `policy.py`. `ACCESS_CONTROL_MATRIX.md` §1 and §5 no longer call D-22 open (PR #195).
- Restore evidence (R10, ISSUE-032; PRs #176, #190): restore and triggers after restore confirmed. `F2` rollback shown on PostgreSQL in CI (`test_requirement_snapshot.py::test_audit_failure_stores_neither_the_run_nor_its_link`; corrected 26 Dec after Aryan's review). Closure is for BNCS.
- TD-14: `database/` is kept. `test_sec_36` now checks the live application restore evidence in `docs/data/`; `database/requirements.txt` stays in the `pip-audit` loop.
- ISSUE-028: security review and browser CSP check complete (register §5, 21 Dec); the checkbox in Priyanka's section is for her or Aryan to tick.
- `main` ruleset (NEW-41): retested 26 Dec, enforced (1 approval, stale approvals dismissed, branch up to date, nine required CI and security checks, no force push or deletion). Bypass list empty (confirmed by Aryan, 26 Dec).

PR #195 merged on 26 Dec.

**To do now, by 3 January (BNCS, 30 Dec):**
- Record in the remediation register and the residual-risk statement that BNCS conditionally accepted R8 for the supervised pilot, with owner, target date and retest status for the four findings. Albert validates the assessment.
- Update the sign-off line of the residual-risk statement: the Programme Sponsor is Mohan Das, the Senior Technical Mentor is Albert.
- Review the new backend checks (NEW-44, NEW-49, NEW-52) and the version tables (NEW-50).
- Final scans and the security attestation on the final commit.

---

## Adrika T Kumar

Product UX and Commercial Workflow Analyst. Area: `docs/product/` and the requirement content of `docs/MVP_FEATURES.md`.

### [High] NEW-32: Issue v1.3 of the configuration document and propose the attribute dictionary

**Status:** Partly resolved. **31 Dec 2026: BNCS conditionally approved v0.9.2** ([record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) §1). **Do not correct or reissue the dictionary or the approval sheet:** the approval is tied to their hashes, and the two errors in §5.2 stay as a known limitation. Activation and the standard for grade belong to BNCS; the build is NEW-54. **Remaining for Adrika:** the final controlled copy of v1.3. *Earlier status (23 and 30 Dec; its corrections are no longer needed):* v1.3 confirmed with comments (14 Dec). **Dictionary v0.9 and its approval sheet are submitted and filed** in `docs/source-documents/`, with Alok's technical compatibility sign-off of 23 Dec. They are with BNCS for approval: **APR-14 is not approved yet**, and nothing in the dictionary may be built. **30 Dec:** v0.9.2, its approval sheet and Alok's review are filed ([source documents](docs/source-documents/README.md)). BNCS keeps the business approval separate and has **not** given it. Commodity evidence mappings, mandatory evidence, sources and limits are not approved either. **To do now, by 3 January:** correct only the remaining inconsistencies BNCS lists: version and sign-off status (the sheet still says that Alok's review is pending), Q5 to Q7 shown as open although they are decided, the exact product-type rule with its two codes, and the reason codes. In the dictionary, also the cell "3%5%" and the open §13.12 review table. A corrected file is a new version, so Alok has to confirm it. No new research. Also remaining: the final controlled copy of v1.3 with the comments, approval date and reference `CFG-v1.3-CONF-01`.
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
- [x] The cumin seeds and black pepper dictionary is proposed (v0.9, filed 23 Dec 2026).
- [x] BNCS approves the dictionary, with approver and date (Mohan Das, 31 Dec 2026, with conditions; not active).

---

### [Medium] ISSUE-021: Product artefacts missing from the repository

**Status:** **Re-checked 25 Dec:** `docs/product/` still does not exist, and there is no user guide. Neither waits for BNCS. D-27 is decided as built (APR-05, 23 Dec). Partly resolved (8 Dec 2026): your PR #111 Product UX workbook (D-27 comparison, CR wording, v2.2 crosswalk and reconciliation) is in `docs/source-documents/` and indexed; its D-27 recommendations accompany the D-27 request to BNCS. Earlier: the three BNCS-approved dictionaries added on 2 Dec (PR #111); weekly reports for Weeks 1–4 filed (#88).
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

**Status:** Open. **23 Dec:** the vocabulary is in dictionary v0.9, which waits for BNCS (APR-14). The assurance-level part moved to NEW-34. **14 Dec:** the dictionary is for cumin seeds and black pepper. A mandatory evidence criterion must state its accepted assurance level, or the requirement cannot reach Ready (v1.3-C3; Ready-gate check built in PR #138). Alok's part done in PR #116 (engine vocabulary in `docs/ai/MATCHING_CONTRACT.md` §6; unknown operators and bare prefixes → 422). **11 Dec:** BNCS merged CFG-06 and CFG-11 into one item. Adrika and Alok propose the dictionary and vocabulary for one or two product types (cumin seeds and black pepper, chosen 14 Dec), and BNCS approves it (NEW-32). Do not implement unspecified attributes.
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

**Done:** NEW-15 is closed. BNCS approved the acceptance wording as amended on 30 Dec, and it is in [MVP_FEATURES](docs/MVP_FEATURES.md#m6--explainable-matching). NEW-44 moved to Abhishek, because BNCS chose the backend check.

**To do now, by 3 January:** check the applied wording in MVP_FEATURES against the response. Create the Product and UX pack with the user guide (ISSUE-021). Support Harish in UAT.

---

## Priyanka Singh

Frontend Web and Client-Side Integration Engineer. Area: `frontend/`.

No open issue as primary owner (NEW-48 closed 30 Dec, PR #199).

**Also co-owner of:** ISSUE-046 (structured criteria inputs, after APR-14). Done: the readiness history section on the dashboard (NEW-35, PR #193); the two assurance inputs, evidence picker, confirmed-failure scope and approved code pickers (PRs #178, #187). **To do now, by 3 January:** a live check of the disposition screen on the Compose stack (closure condition 6). Show the server's messages for the new checks (NEW-44, NEW-49, NEW-52), and flag expired optional evidence without blocking. Confirm that the built runtime image contains no `jsdom`, `parse5` or `vitest` (R8). No major upgrades this week: BNCS accepted the four findings with conditions.

---

## Abhishek Kumar

Application Backend and Access-Control Engineer. Area: `backend/config/`, serializers, views, permissions, services and URLs, `docs/api/openapi.yaml`, `requirements*.txt`, `.env.example`, `backend/README.md`.

### [High] NEW-39: A Reviewer-confirmed evidence failure reaches too many requirements

**Status:** Partly resolved. Built and on `main`: each confirmation applies to the one requirement the Reviewer names, and the failure stays when dates change (PR #182); a document with a confirmed failure never satisfies, and the result is Fail only when every document of that type has one (PR #185, rules r4); the screen asks for the requirement (PR #178). Harish's independent tests passed (PR #190). Ajendra's retest passed on 25 Dec. Remaining: only the tested lot, with NEW-40. **30 Dec:** BNCS confirmed the rule and added that it is scoped to the named criterion (M6-AC1). The stored record has the criterion; the engine matches by evidence type, of which a requirement has one entry each.
**Labels:** `api` `ai-matching` `M6` `M7` `severity:high` `owner:abhishek` · **Co-owners:** Alok (selector, contract), Vishal (stored scope), Priyanka (UI) · **Tester:** Harish · **Refs:** APR-43, CFG-01, RSK-16

**Description (as raised on 23 Dec, before the fix).** The latest confirmed failure of an evidence item applied to every requirement that asks for that evidence type. A failure confirmed for one buyer's need can therefore make the supplier `NOT_ELIGIBLE` for another. BNCS amended the rule on 23 Dec: it applies to the specific evidence record, the relevant supplier or product, the tested lot where applicable, the validity period, and the requirements that rely on that evidence.

**Fix.** Store the scope with the confirmation, apply it only where it matches, and show the scope to the Reviewer before confirming. The model has the tested lot since PR #204; the API does not fill it yet (NEW-40).

**BNCS clarification (Mohan Das, 25 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)).** (1) With several documents of one type, a document with a confirmed failure in scope cannot satisfy the criterion; the result is FAIL only when every one has such a failure, and otherwise UNKNOWN if none satisfies it. Built in PR #185. (2) The failure stays with the evidence record after expiry or a date correction; a renewed document is a new record. PR #182 was corrected before it merged: a date change no longer ends the failure. (3) Each confirmation applies to the one requirement the Reviewer names.

**Acceptance**
- [x] A confirmed failure changes only the requirement the Reviewer names (`test_another_requirement_for_the_same_evidence_type_is_not_affected`, run 25 Dec).
- [x] The failure follows its evidence record and its supplier or product, and stays after expiry or a date correction ([25 Dec record](docs/governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md); `test_correcting_the_dates_does_not_remove_the_failure`, run 25 Dec).
- [ ] The tested lot is added with NEW-40.
- [x] Reviewer only, reason mandatory, audit event written.

---

### [High] NEW-49: Expired or disputed evidence does not stop Ready for Matching (AC-07, AC-08)

**Status:** Partly resolved in PR #202 (30 Dec 2026). **Decided by BNCS on 30 Dec 2026 (APR-47, [record](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §4).** Commodity evidence mappings are not approved, so no commodity mandatory-evidence list is invented. `complete-review/` enforces `ready_for_matching_errors()` (`apps/readiness/services.py`): evidence linked to `CR-14` (`_cr14_open_defects()`) that is currently `expired`, `discrepancy`, or `not_provided` (`NOT_PROVIDED` never clears CR-14) blocks `ready_for_matching` (`400 validation_error`, `field_errors.CR-14`) regardless of whether `CR-14` is answered `"Yes"`, `"No"`, or `"Unknown"`. An open discrepancy on any CR-14 record blocks even when the answer names another record; an expired or missing one can be replaced by naming a renewed record that is also linked to `CR-14`. An answer that names evidence of another criterion or assessment is refused. While `CR-14 == "Yes"`, `ready_for_matching` also requires a reasoned audit event that resolved a `discrepancy` or `expired` condition to an acceptable one via either `PATCH /api/v1/assessment-evidence/{id}/` (`assessmentevidence` / `update`) or `POST /api/v1/evidence/{id}/verify/` (`evidenceitem` / `verify`); `information_required` and `not_currently_eligible` remain allowed. `evidence_warnings` (`ReadinessAssessmentSerializer` and `submission-gate/`) flags expired and discrepant evidence (the message says when the CR-14 gate blocks on the record) while distinguishing explicitly optional criteria (`CR-01`, `CR-05` -> `mandatory: false`, `mandatory_status: "optional"`) from unmapped criteria awaiting `APR-14` (`mandatory: null`, `mandatory_status: "undetermined_pending_apr14"`). Remaining: per-commodity mandatory-evidence expiry/missing blocking awaits `APR-14` mappings and C6 schema support (`e2e` `W4-04` stays skipped; until then the Reviewer checks commodity applicability by hand, RSK-17).
**Labels:** `api` `M4` `v2.2` `severity:high` `owner:abhishek` · **Co-owner:** Adrika (review; which evidence v2.2 makes mandatory) · **Tester:** Harish (W4-04) · **Refs:** v2.2 AC-07, AC-08, §6.2, §7; NEW-44; APR-47; [evidence list](docs/governance/EVIDENCE_REQUIREMENTS_NEW-45_2026-12-26.md); `docs/qa/traceability.md`

**Description.** Baseline v2.2 AC-07 says an expired mandatory document blocks Ready for Matching. AC-08 says a discrepancy is carried into the outcome or resolved with a reason. A test run on 25 Dec (SQLite) showed that `complete-review/` accepts `READY_FOR_MATCHING` when the linked evidence is `expired` or has a `discrepancy`. It also accepts missing evidence.

**Decided rule**
- Missing or expired **mandatory** evidence blocks supplier-product readiness. Expired optional evidence is flagged and does not block.
- A mandatory discrepancy blocks, unless it is reflected in the outcome, or resolved with a recorded reason and an audit event.
- The Reviewer can still choose Information Required.
- A supplier evidence defect never blocks a valid buyer requirement.
- Age of a laboratory report is measured to the date of the readiness check (NEW-40).

**Fix (within 30 Dec 2026 BNCS APR-47 / APR-14 boundaries).** Enforced in `complete-review/`, together with NEW-44, without inventing unapproved commodity mappings (`docs/governance/EVIDENCE_REQUIREMENTS_NEW-45_2026-12-26.md` stays non-approved guidance until `APR-14`).

**Acceptance**
- [x] APR-47 is decided and recorded, with approver and date (Mohan Das, 30 Dec 2026).
- [x] Ready for Matching is refused when evidence linked to CR-14 is currently missing (`not_provided`), expired, or discrepant regardless of `"Yes"`/`"No"`/`"Unknown"` answer (`test_open_cr14_defect_blocks_ready_for_matching_even_when_cr14_is_no_or_unknown`, `test_changing_cr14_discrepancy_to_not_provided_still_blocks_ready_for_matching`), while `evidence_warnings` non-blockingly distinguishes `optional` (`mandatory: false`) vs `undetermined_pending_apr14` (`mandatory: null`).
- [x] A discrepancy resolved with a recorded reason and audit event on the responsible CR-14 evidence record (via `PATCH /assessment-evidence/{id}/` or `POST /evidence/{id}/verify/`) allows Ready for Matching, and unrelated evidence audit events neither clear nor falsely block CR-14 (`test_cr14_yes_blocks_ready_for_matching_unless_discrepancy_resolved_by_audit`, `test_cr14_discrepancy_resolved_via_registry_verify_clears_ready_for_matching`, `test_unrelated_evidence_audit_event_does_not_clear_cr14_block`, `test_resolved_cr14_evidence_allows_ready_despite_unrelated_discrepancy`, `Cr14EvidenceGateTests`).
- [ ] Per-commodity mandatory evidence expiry/missing/discrepancy blocking after `APR-14` approves commodity evidence mappings and C6 adds mandatory-evidence schema support.

---

### [Medium] NEW-44: Ready for Matching is accepted with CR-05 blank

**Status:** Resolved in PR #202 (30 Dec 2026). **Decided by BNCS on 30 Dec 2026 (APR-47): backend check.** `complete-review/` (`ready_for_matching_errors()` in `apps/readiness/services.py`) refuses `ready_for_matching` (`400 validation_error`, `field_errors.CR-05`) while `CR-05` is blank and stores nothing; `"None"` is valid, `information_required` stays allowed, and `submit/` / `submission-gate/` keep `CR-05` unblocked (`APR-07`).
**Labels:** `api` `M4` `severity:medium` `owner:abhishek` · **Tester:** Harish · **Refs:** APR-07, APR-47, v2.2 §6, §6.2, M4-AC7, NEW-49

**Description.** `complete_review` in `backend/apps/readiness/views.py` accepts `READY_FOR_MATCHING` with CR-05 blank (read again on 30 Dec). Submission with CR-05 blank stays allowed.

**Acceptance**
- [x] `complete-review/` refuses `READY_FOR_MATCHING` while CR-05 is unanswered, with a clear error, and stores nothing (`test_submit_permits_blank_cr05_but_ready_for_matching_blocks_until_answered`).
- [x] An explicit "None" is accepted. `INFORMATION_REQUIRED` is allowed with CR-05 blank (`test_submit_permits_blank_cr05_but_ready_for_matching_blocks_until_answered`).
- [x] Submission with CR-05 blank still works, with its own test (`test_submit_permits_blank_cr05_but_ready_for_matching_blocks_until_answered`).

---

### [Medium] NEW-52: A match can be accepted although its inputs or rules have changed

**Status:** Resolved on branch `fix/c5-new52-apr49` (1 Jan 2027). `MatchDispositionCreateSerializer.validate()` now enforces a current evaluation before `ACCEPT_FOR_FOLLOW_UP`, returning `400 validation_error` (`field_errors.outcome`) asking to run matching again whenever the matching rules (`RULES_VERSION`, `contract_version`, or `SUPPLIER_STATUS_MAPPING_VERSION`), buyer requirement version/status, supplier version/active status, product version/active status, latest Review Complete readiness assessment, or supporting evidence (`EvidenceItem` updates/adds/moves, `AssessmentEvidence` updates, or in-scope `ConfirmedEvidenceFailure`) changed since `run.started_at`. `HOLD_FOR_INFORMATION` and `REJECT` remain available. Verified in `apps/matching/tests/test_dispositions_api.py` (`DispositionStalenessTests`, SQLite) and regenerated `docs/api/openapi.yaml` on PostgreSQL.
**Labels:** `api` `M7` `severity:medium` `owner:abhishek` · **Co-owners:** Alok (which inputs are material), Priyanka (message) · **Tester:** Harish · **Refs:** APR-20 (A6), M7-AC5, D-06

**Description.** BNCS requires a current evaluation before a positive follow-up when material inputs or rules have changed. `MatchDispositionCreateSerializer.validate()` checks only that the run is completed and the result is `ELIGIBLE`. It does not compare the stored versions with the current ones.

**Fix.** Before `ACCEPT_FOR_FOLLOW_UP`, compare the requirement, supplier, product and assessment versions and the rules version of the result with the current ones, and check whether its evidence has changed. If anything differs, refuse and ask for a new run. `HOLD_FOR_INFORMATION` and `REJECT` stay available.

**Acceptance**
- [x] Accept is refused after a change to the requirement, supplier, product, assessment, evidence or rules version, one test each (`DispositionStalenessTests` in `apps/matching/tests/test_dispositions_api.py`).
- [x] Accept works after a new run. Hold and Reject are not affected (`test_accept_works_on_new_run_after_input_update`, `_assert_stale_blocks_accept_only`).

---

### [Medium] NEW-35: Dashboard readiness status counts every reviewed assessment

**Status:** Partly resolved; the build is complete. Current status counts each product once, by its latest Review Complete assessment (PR #182). Earlier outcomes are a separate API field (PR #189, tests in PR #191) and a separate, labelled section on the screen (PR #193). **31 Dec: BNCS decided the rule (APR-49, [record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) §3):** latest Review Complete once per product, earlier results as separate history, **no archived suppliers or products**, no backfill. On `fix/c5-new52-apr49` (`1 Jan 2027`), `backend/apps/dashboard/views.py` now excludes `ProductStatus.ARCHIVED` on `readiness_outcomes` and `readiness_outcomes_history` (`test_archived_product_is_excluded_from_readiness_and_history`) and clears the stale `UNAPPROVED` note. Remaining: `products_with_current_outcome()` and `earlier_completed_reviews()` in `backend/apps/dashboard/queries.py` (Vishal, C6) still need the archived-product filter and `UNAPPROVED` note cleanup in `queries.py` itself, and Harish checks the screen with real history data. The demo data has one review per product, so its history shows 0.
**Labels:** `api` `M9` `severity:medium` `owner:abhishek` · **Co-owners:** Vishal (query), Priyanka (labels) · **Tester:** Harish · **Refs:** APR-17, APR-49, D-08

**Description.** BNCS confirmed that current status counts only the latest Review Complete assessment, once **per product**, with history shown separately and labelled. Outcomes counted every reviewed assessment when this was raised. Archived suppliers and archived products are excluded (`APR-49`), and the queue already shows 20 rows, newest first.

**Acceptance**
- [x] A product with two reviewed assessments is counted once, by the latest (`test_each_product_counts_once_by_its_latest_completed_review`, run 25 Dec; re-verified 1 Jan 2027).
- [x] Historical counts are shown in a separate, labelled section and never added to current status (`dashboard-history.test.tsx`, in the 108-test run of 25 Dec).
- [x] BNCS confirms the counting rule (APR-49, Mohan Das, 31 Dec 2026).
- [ ] An archived product is in neither count, with a test. *(API-side exclusion & `test_archived_product_is_excluded_from_readiness_and_history` added in `dashboard/views.py` on `fix/c5-new52-apr49`; `dashboard/queries.py` remains for Vishal C6.)*
- [ ] The screen is checked with real history data, and the M9 row in `docs/qa/traceability.md` is updated.

---

### [Medium] NEW-46: An edit that breaks the Ready gate is refused instead of returning to Draft

**Status:** Resolved in PR #202 (30 Dec 2026). `BuyerRequirementSerializer.validate()` now lets a material edit (`edit_returns_to_draft(self.instance, attrs)`) on an existing `READY_FOR_MATCHING` requirement target `DRAFT` and bypass the Ready gate while still enforcing the Ready gate on create-as-Ready, explicit status `PATCH`, and non-material `owner`/`notes` edits. Evidence: `pytest --ds=config.settings apps` → `525 passed, 14 skipped` (SQLite, 30 Dec 2026); `pytest ../e2e/backend/...` → `306 passed, 7 skipped`.
**Labels:** `api` `M5` `severity:medium` `owner:abhishek` · **Co-owner:** Adrika (confirms the behaviour) · **Tester:** Harish · **Refs:** TD-14, ISSUE-008

**Description.** TD-14 says that a material edit of a Ready requirement returns it to Draft. `BuyerRequirementSerializer.validate()` runs the full Ready gate on the edit first. An edit that no longer meets the gate, for example removing the delivery location, gets 400 and is not saved.

**Acceptance**
- [x] Adrika confirms: save the edit and return the requirement to Draft (25 Dec 2026).
- [x] An edit that breaks the gate is saved and the requirement returns to Draft; a test covers it (`test_gate_breaking_patch_of_ready_requirement_returns_to_draft_while_note_keeps_ready`).
- [x] The previous version is kept, and the audit event records the user, time and status change (`test_gate_breaking_edit_saves_as_draft_keeps_history_and_blocks_matching`).
- [x] Matching stays blocked until the requirement passes the Ready gate again (`test_gate_breaking_edit_saves_as_draft_keeps_history_and_blocks_matching`).

---

**Also co-owner of:** NEW-50 (API `SupplierVersion.record()` / `ProductVersion.record()` on create, edit, complete and archive + snapshot/`contract_version`/`dictionary_version` API exposure done in PR #214), NEW-40 (API `test_date` incl. future-date rejection + `lot_number` on `/evidence/` and `confirm-failure/` done in PR #214; readiness 90-day lab report `test_date` check done on `fix/c5-readiness-90day-compose-dict`), NEW-51 (`MandatoryFindingSerializer.reason_code` API exposure done in PR #214), NEW-54 (`MATCHING_DICTIONARY_ENABLED` passed through `docker-compose.yml` defaulting to `false` in `.env.example`; attribute forms/API/storage handed over as outstanding per 1 Jan close-out), ISSUE-046 (criteria validation, after APR-14), NEW-04 (serializers).

---

## Vishal Chauhan

Data and Platform Services Engineer. Area: `models.py` and `migrations/` in every app, `backend/seed/`, `docs/data/`, the `db` service.

### [High] NEW-50: Old supplier and product versions cannot be retrieved

**Status:** Partly resolved in PR #204 (31 Dec 2026). A binding condition of BNCS (APR-46). Built: the version tables, the run and result fields, the guards and PostgreSQL triggers, and one version row for each existing supplier and product. **PR #207 (31 Dec):** the persister fills the contract version, both version links and the evidence state; it stores a current version that was never recorded, and refuses the run (409, nothing saved) if the version used cannot be found. Remaining: Abhishek calls `record()` on every supplier and product create, edit, complete and archive, so that versions no run has used are kept too, and shows the stored input of a result in the API; Alok's demonstration and Albert's verification.
**Labels:** `database` `M6` `M10` `severity:high` `owner:vishal` · **Co-owners:** Abhishek (write a version on edit), Alok (run records, demonstration) · **Verifier:** Albert (BNCS) · **Tester:** Harish · **Refs:** APR-46, M6-AC6, RSK-18, [record](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §3

**Description.** BNCS accepts references to supplier and product versions only if those versions cannot be overwritten and stay retrievable. PR #204 added the storage: `SupplierVersion`, `ProductVersion`, the contract and dictionary versions on `MatchRun`, the version links and evidence state on `MatchResult`, and the guards against later changes. On `main` two parts are still missing:
- The API does not write a version row when a supplier or product is created, edited, completed or archived. Only the migration and `seed_demo` do. The content before such an edit can still be lost.
- Runs do not fill the new fields yet, so a result has no link to the exact supplier, product and evidence state (PR #207, open).

**Fix.** Storage: done (PR #204). Still to do: write the version row in the same transaction as each create, edit, complete and archive, and fill the contract version, dictionary version (empty until one is active), version links and evidence state on every new run. Old rows stay marked as not recorded; do not invent their content.

**Acceptance**
- [ ] After an edit or archive, an old result still shows the exact supplier, product and evidence it used.
- [ ] New runs store contract, dictionary and rules versions.
- [x] Runs and results cannot be changed after they are saved (`MatchRunAndResultImmutabilityTests`; PostgreSQL triggers).
- [ ] Version links survive a backup and restore on PostgreSQL.
- [ ] Alok demonstrates the model; Albert's verification is recorded.

---

### [Medium] NEW-40: The 90-day and lot rule for laboratory reports is not built

**Status:** Partly resolved in PR #204 (31 Dec 2026): the test date and lot are stored, and the model limits a confirmed failure to its lot. Remaining: the API fields (Abhishek), and the 90-day and lot rule with its codes and tests (Alok, Harish). **The rule and its codes are decided** (APR-45 on 23 Dec; APR-48 on 30 Dec). **Final codes, 31 Dec ([record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) §2):** missing `MISSING_EVIDENCE`, expired `EVIDENCE_EXPIRED`, wrong lot **or subject** `EVIDENCE_SCOPE_MISMATCH`; day 0 to 90; a future test date is invalid. Which commodity attributes need a laboratory report still needs BNCS confirmation (APR-14): do not activate any.
**Labels:** `database` `M6` `severity:medium` `owner:vishal` · **Co-owners:** Alok (rule), Adrika (wording) · **Tester:** Harish · **Refs:** APR-45, D-29, NEW-32

**Description.** A laboratory report counts for 90 calendar days from its test date, for the tested lot only, measured to the **matching evaluation date**. An older report gives Unknown with `EVIDENCE_EXPIRED`, a different lot gives Unknown with `EVIDENCE_SCOPE_MISMATCH`, and missing evidence keeps its own code (APR-48, which replaces the `MISSING_EVIDENCE` code of APR-45). At the readiness check, the age is measured to the date of that check. The submission date is audit data only. The test date and lot are stored since PR #204, but the evidence API does not accept or return them, and the engine does not check them.

**Acceptance**
- [x] Test date and lot number stored; migration with an impact note ([note](docs/data/NEW-50-NEW-40-migration-impact.md)).
- [ ] Tests at day 90 and day 91 against the run's evaluation date, for a different lot, and for missing evidence, each with its own code.
- [ ] A confirmed failure is limited to the tested lot (NEW-39).

---

### [Medium] ISSUE-030: Product origin defaults to "India"; no certifications field

**Status:** Partly resolved in PRs #173 and #178. A blank origin is stored as blank and shown as "Not provided". Certificates are evidence items linked to the product, with no product field (agreed by Adrika and Alok on 25 Dec, as recorded in PRs #196 and #198). Remaining: Harish checks it end to end on the screens, as asked in the review of PR #173. No blocker.
**Labels:** `database` `M3` `severity:medium` `owner:vishal` · **Co-owners:** Adrika, Alok · **Refs:** v2.2 PRD-016, §10.1

**Description.** Re-verified 30 Nov: a product created without `origin` reads back as `India` (`registry/models.py` line 132); `currency` defaults to USD. A mandatory origin rule could see a false Pass. Certifications exist only in evidence text.

**Note (2 Dec).** v2.2 PRD field `origin_country` is required with the rule "India for pilot products", and the BNCS-approved M2/M3 dictionary (PRD-07) makes origin conditional with granularity to be defined. A silent default still hides "not entered". **11 Dec (CFG-12):** the stored code is `IN`, and existing free-text values are flagged, not mapped. Whether `IN` may be pre-filled visibly is part of D-27.

**Fix.** Migration making `origin` blank by default (set it explicitly at creation, or pre-fill India visibly if D-27 allows); agree the certificate representation with Adrika and Alok.

**Acceptance**
- [ ] Unknown origin is stored and shown as unknown; migration plus impact note.

---

### [Medium] NEW-04: Align category and other controlled values; add the Buyer Organisation entity

**Status:** Partly resolved in PRs #173, #178 and #179. Approved unit, day, country and category codes are in the backend and the forms; older values are kept and flagged, never converted. Alok confirmed the four inactive category codes, and the engine now uses the registry codes (PRs #196, #198). Remaining: Harish checks it end to end on the screens, as asked in the review of PR #173. No blocker.
**Labels:** `database` `v2.2` `severity:medium` `owner:vishal` · **Co-owners:** Abhishek (serializers), Alok (engine category rule), Priyanka (pickers) · **Refs:** D-02, CRQ-001, v2.2 §5.1, BYR-001–003, D-23

**Description**
- **Categories (D-02, CRQ-001):** BNCS approved five shortlist categories on 19 Nov 2026, replacing the v2.2 codes (`ENG_COMPONENT`, `INDUSTRIAL_INPUT`, `SHELF_STABLE_FOOD`): **Agriculture & Food, Minerals & Metals, Marine Products, Chemicals, Petroleum Products**. `demand.ProductCategory` has seven values (includes Textiles, Engineering Goods, Electronic Goods; no Petroleum Products), taken from the v1.4 buyer dictionary's seven *working* groups. That dictionary is now in `docs/source-documents/`; under D-02 its categories are superseded, and its own Product Scope sheet marks them "pending finalisation". Update the model docstring that cites v1.4. `registry.Product.product_category` is free text. Matching rule 2 (category fit) needs one shared list.
- **Units (CFG-03):** `registry.QuantityUnit` is `MT`, `KG`, `PIECES`, `BOXES`, `CONTAINERS`; BNCS approved only `PIECE`, `KILOGRAM`, `METRIC_TONNE`, `LITRE`, `CARTON`. `demand.quantity_unit` is free text.
- **Lead time (CFG-09):** whole calendar days only. `LeadTimeUnit` allows weeks and months, and `demand.required_lead_time_unit` is free text.
- **Countries (CFG-12):** ISO 3166-1 alpha-2. `Product.origin` and `demand.target_market` are free text, and the registry serializer silently maps "India" and "China" to codes.
- **Price unit (CFG-07):** unit must match exactly. Stored since PR #141 (18 Dec).
- **Other code lists (decided as built, D-23 and D-27, CRQ-003):** supplier types and the Buyer Organisation name field stay **as built**, following the BNCS-approved M2/M3 and v1.4 dictionaries. Do not add a `BuyerOrganisation` entity or change supplier types.

**Fix.** Now: approved unit, day and country codes and a price unit in `registry` and `demand`, with a migration and impact note. Spelling variants of an approved unit may be normalised. Flag `BOXES`, `CONTAINERS`, weeks, months and free-text countries for the user to correct; do not convert or map them. Also now: one shared list of the five approved categories using stable codes, with `AGRICULTURE_FOOD` the only active one, and a product-type code (`CUMIN_SEEDS`, `BLACK_PEPPER`) on products and requirements. Flag legacy and free-text categories for correction rather than mapping them. Inactive categories stay storable but are excluded from matching (v1.3-C4, NEW-31, NEW-33). Supplier types and Buyer Organisation: no change (D-23 as built).

**Acceptance**
- [ ] Registry, demand and engine share the approved unit, lead-time and country codes; migration plus impact note reviewed by Abhishek, Alok and Harish.
- [x] Legacy values are flagged, and a test proves none is converted or silently mapped.
- [x] Price unit stored on products and requirements (checked 23 Dec).
- [x] The five approved categories (D-02) shared by all three (`test_registry_category_codes_are_the_engine_codes`, run 26 Dec); only `AGRICULTURE_FOOD` active and offered in the demonstration; `CUMIN_SEEDS` and `BLACK_PEPPER` stored as product types.
- [x] Supplier types and Buyer Organisation as built: approved by BNCS (APR-04, APR-13, 23 Dec 2026).

---

**Also co-owner of:** NEW-35 (leave archived products out of the counts), NEW-39 (tested lot, with NEW-40).

**The `database/` folder is kept as a project record** of the database work (TD-14, changed on 25 Dec at Vishal's request). The application does not use it, its [README](database/README.md) says so, and CI still runs its buyer-requirement tests. Nothing needs to be removed.

**Done on 25 Dec:** seed rule code and history counts (PR #189); performance check, database diagram and history tests (PR #191).

**Done on 26 Dec:** certificate storage and category codes recorded; the dashboard and matching always pick the same latest review, also on a tie (PR #198).

**To do now, by 3 January:** your storage for NEW-50 and NEW-40 is on `main` (PR #204). Support Abhishek and Alok with the remaining parts, and check that the version links survive a backup and restore. PR #194 (your Week 9 report) is open and needs a review. **Demonstration data (DS-32, decided 31 Dec):** BNCS set no quota, so keep the 3 suppliers, 6 products, 3 requirements and 7 runs. With Harish, write down their size, version, origin and coverage, and the cases not covered.

---

## Alok Tiwari

AI Matching and Data Intelligence Engineer. Area: `backend/apps/matching/`, `backend/ai_matching/`, `docs/ai/`.

> **30 Dec (Aryan).** By 3 January: NEW-51, the engine side of NEW-40, the run records in NEW-50 with a demonstration for Albert, and the final Matching Rules Evaluation Pack (NEW-42).
>
> **31 Dec – 1 Jan (Alok).** Engine + integration parts of NEW-50 (PR #207), NEW-51 (PR #206), and NEW-40 (`matching/new-40-lab-validity`, contract `0.7.0`, rules `v2.2-rules-r7`) are implemented. NEW-34 and NEW-39 engine changes are already on `main` (PRs #185, #186). Remaining for C7: final evaluation pack rerun and handover (NEW-42).

### [High] NEW-54: Dictionary attributes are not built

**Status:** Partly resolved on `matching/new-54-dictionary-attributes` (1 Jan 2027). Engine allowlist, `PCT_MASS` validation, `MATCHING_DICTIONARY_ENABLED` switch (OFF by default), `dictionary_version` response field, and contract `0.8.0` / `v2.2-rules-r8` are implemented. Remaining: form/API input validation and attribute UI/storage (Priyanka, Abhishek, Vishal); **activation stays OFF** until BNCS verifies and confirms the files.
**Labels:** `ai-matching` `M3` `M5` `M6` `severity:high` `owner:alok` · **Co-owners:** Vishal (storage), Abhishek (API), Priyanka (forms), Adrika (meaning) · **Tester:** Harish · **Refs:** APR-14, D-29, ISSUE-046, NEW-40, NEW-51, [record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) §1 and §2, [NEW-32 pack](docs/source-documents/NEW32_APR14_Attribute_Dictionary_v0.9.2_DRAFT.pdf) §6

**Description.** BNCS conditionally approved dictionary v0.9.2 on 31 December. The four non-grade attributes and their controls may be built: `spec.product_form`, `spec.moisture_content`, `spec.extraneous_matter`, `spec.packaging_type`. Nothing of this exists in the code, so every specification stays Unknown and no live result can be *Eligible*.

**Fix**
- Accept only these keys and the operators in the dictionary. Refuse everything else.
- Percentages: 0.0 to 100.0, at most one decimal, checked in the form, the API and the engine. Never round or convert.
- An invalid stored candidate value gives UNKNOWN. An invalid buyer input blocks readiness.
- One switch, **off by default**, that only BNCS confirmation turns on. While it is off, results do not change and `dictionary_version` on a run stays empty.
- When it is on, each run stores the dictionary version or hash.
- Do not build grade, foreign matter, AGF-A-001 or AGF-A-007. Do not use a reference limit as a rule.

**Acceptance**
- [x] With the switch off, a run gives the same results as before (`test_switch_is_off_by_default_and_preserves_existing_behaviour`, `test_dictionary_switch_off_by_default_and_stores_version_only_when_on`).
- [x] With the switch on in a test: positive, negative, missing, invalid and wrong-unit cases for each attribute (`DictionaryAttributeTests`).
- [x] Grade and unknown keys are refused (`test_grade_and_unknown_keys_are_refused_when_dictionary_enabled`).
- [x] Contract and rules versions raised (`0.8.0` / `v2.2-rules-r8`), and the consumers told.

---

### [Medium] NEW-42: Evaluation pack must be corrected and resubmitted

**Status:** Docs updated on `docs/alok-new-42-evaluation-handover` (2 Jan 2027) for `main` at `bf73822` (contract `0.8.0`, rules `v2.2-rules-r8`; `EVALUATION_PACK.md`, `HANDOVER.md`, `README.md`, `TEST_REPORT_v1.3.md`). Cases that need dictionary activation (APR-14: `P-01`, `P-02`) stay open for BNCS; awaiting CI and Harish's verification on this PR.
**Labels:** `ai-matching` `docs` `severity:medium` `owner:alok` · **Verifier:** Harish · **Refs:** v1.3-C8, [21 Dec record](docs/governance/BNCS_DECISIONS_2026-12-21_EVALUATION_PACK_AND_DICTIONARY.md)

**Description.** BNCS reviewed the evaluation pack on 21 Dec and asked for changes. PR #158 (22 Dec) renamed it and applied the corrections possible then. The product-type gate (EV-18) is included since PR #165. The results must come from the fixed final commit.

**Acceptance**
- [ ] The items the pack still lists as pending (its §1 and §6) are closed, including live evidence for D-26 and AC-25.
- [ ] The pack is rerun on the final commit, verified by Harish, and returned to BNCS.

---

### [Medium] NEW-51: The product-type rule has no reason codes

**Status:** Partly resolved in PR #206 (31 Dec 2026). Built: the engine, contract `0.6.0` / rules `v2.2-rules-r6`, the Django response check and the stored finding. Remaining: Abhishek returns `reason_code` from `MandatoryFindingSerializer` and regenerates `docs/api/openapi.yaml`; Priyanka reads it in `frontend/src/lib/matching/adapter.ts`, which now looks for the codes in `rule`.
**Labels:** `ai-matching` `M6` `severity:medium` `owner:alok` · **Co-owners:** Abhishek (API), Priyanka (display) · **Tester:** Harish · **Refs:** APR-42, APR-20 (A7), CRQ-004, IF-05

**Description.** BNCS set two codes: a missing candidate product type gives `PRODUCT_TYPE_MISSING`; an invalid or different one gives `PRODUCT_TYPE_MISMATCH`. The engine already returns FAIL and `NOT_ELIGIBLE` in these cases, but the finding has only a text (`_product_type` in `ai_matching/services/eligibility.py`). There is no reason-code field in the contract. NEW-40 needs one too, so add it once.

**Acceptance**
- [x] Each finding can carry a reason code, separate from the outcome; the contract and rules versions are updated on both sides (`test_product_type_reason_codes_round_trip_through_real_engine`, run 31 Dec on PostgreSQL).
- [ ] Missing, invalid and different product types return the right code, with tests in the engine and through the API. *(The engine tests and the stored-result tests pass, 31 Dec. The API response does not return the code yet.)*
- [x] A candidate is still never left out because of its product type (`test_ev18_*`, engine and API, run 31 Dec).

---

**Product type gate and APR-19 (2026-12-23, PR #165 from branch `fix/alok-product-type-gate`; merged on `main`, merge commit `50006af`). Recorded by Aryan as NEW-38, closed (see the [closed log](#closed-log)); kept here for the evidence:**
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
- **Post-merge regression on `main` at `c54f264` (2026-12-24, contract O-10):** see [TEST_REPORT_v1.3.md](docs/ai/TEST_REPORT_v1.3.md) §6. The other two items of that day: the technical sign-off on Adrika's attribute dictionary and approval sheet v0.9.2 (APPROVED WITH CONDITIONS, technical compatibility only; not BNCS approval), copy in [TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md](docs/ai/TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md) and recorded in [ATTRIBUTE_DICTIONARY_PROPOSAL.md](docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md); and the handover notes with the carry-forward list, [HANDOVER.md](docs/ai/HANDOVER.md).
- **What the co-owners had to change before the PR could pass CI (their files; all done before the merge, kept for the record):**
  - **Abhishek:** `apps/matching/tests/test_api.py` `MatchRunApiBase` — `product_type_code="CUMIN_SEEDS"` on the `Product` in `make_candidate()` and in `make_requirement()` (the Ready gate already requires it); `apps/matching/tests/test_confirmed_failure_flow.py` `EvidencePayloadConfirmedFailureTests.item()` — `review_status="document_received_unverified"` instead of `"unreviewed"`, so the line-188 assertion holds with APR-19. **Done in this PR with Abhishek's approval (2026-12-23); fixture lines only.** After it: `pytest --ds=config.settings apps/matching` → 179 passed, 0 failed.
  - **Harish:** `e2e/backend/test_week5_matching.py` `market` fixture — `product_type_code="CUMIN_SEEDS"` on the three products and the requirement. **Done in this PR with Harish's approval (2026-12-23); fixture lines only.** After it: `test_week5_matching.py` → 90 passed, 4 skipped, 1 failed (`[unreachable]`: timeout instead of unavailable on the local Windows machine; the engine is never reached, so not related to this change). The PR #165 review confirmed it also fails on `main` on Windows without this PR, and CI on Linux passed.
  - **Priyanka:** **Done on `main` (checked 2026-12-24 at `c54f264`).** The product and requirement forms ask for `product_type_code` (PR #155). The "Record Condition" modal on `/suppliers` calls `POST /api/v1/evidence/{id}/verify/` (`frontend/src/app/(workspace)/suppliers/page.tsx`, test `evidence-verify.test.tsx`; PR #166, merged straight after PR #165), so a user can record an evidence condition and APR-19 no longer leaves form-added evidence without a way to satisfy a criterion. The matching screen shows each finding's `criterion_name` from the API, which the engine sends as "Product type" for the product type rule.
  - **Vishal:** `seed_demo`'s synthetic mismatch run stores the rule as `PRODUCT_TYPE_MISMATCH`; the engine's rule code is `PRODUCT_TYPE` (criterion key `product_type_code`). Align it if the demo should match the live engine. **Done in PR #189 (25 Dec 2026).**
  - **Aryan:** **Done (24 Dec):** BNCS Q5 (CRQ-004), APR-19 and contract `0.5.0` (IF-05) are recorded in the registers.

**Also co-owner of:** ISSUE-046 (engine criteria contract), NEW-19 (Ruff lint and format in matching code; Alok's part resolved 17 Dec).
- ISSUE-046, Alok's part (2026-12-03, PR #116; updated 2026-12-11): the engine's configured-criterion vocabulary is documented in `docs/ai/MATCHING_CONTRACT.md` §6 and now follows CFG-03, CFG-07, CFG-08, CFG-09, CFG-10 and CFG-12; the engine rejects unknown keys, operators, non-day lead times, non-monthly capacity, price criteria without basis or price unit, and mandatory export or language criteria with 422. The CFG-06/CFG-11 attribute dictionary is a proposal with Adrika (`docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md`, not approved). The shared schema, API validation and UI remain with Adrika, Abhishek, Priyanka and Aryan.
- NEW-19, Alok's part: **Resolved in the formatting-only PR from `chore/new-19-ruff-format` (2026-12-17)**, raised after PR #140 merged (AGENTS §G). Ruff 0.17.7, default settings (the repository has no Ruff configuration), from `backend/`:
  - `ruff format ai_matching apps/matching` → 36 files reformatted, 18 unchanged; no logic change, line endings kept.
  - `ruff format --check ai_matching apps/matching` → 54 files already formatted; `ruff check ai_matching apps/matching` → All checks passed.
  - Tests unchanged before and after: `pytest ai_matching/tests` → 158 passed; `pytest --ds=config.settings apps/matching apps/accounts/tests/test_security_posture.py` → 177 passed; `pytest --ds=config.settings apps` → 295 passed (SQLite, `REQUIRE_ENGINE_TESTS=1`).
  - The rest of NEW-19 (the other backend apps and the `Django>=5.2,<5.3` pin) stays with Abhishek.
  - **Re-checked 2026-12-22** on `main` at `6f81990` (Ruff 0.17.8): `ruff check` on Alok's matching code (`ai_matching`, `apps/matching/services`, `schemas`, `integrations`) → All checks passed. `ruff format --check ai_matching apps/matching` → 6 files would be reformatted: one is Alok's (`apps/matching/tests/test_services.py`, one line added with the `price_unit` change), the other five are Vishal's (`models.py`, `migrations/0001_initial.py`, `migrations/0002_matchdisposition.py`, `management/commands/seed_demo.py`, `tests/test_persistence.py`, which also carry the 17 lint findings). Alok's line goes in a separate formatting-only PR (AGENTS §G).
  - **2026-12-24, formatting-only PR from `chore/alok-test-services-format`:** `ruff format apps/matching/tests/test_services.py` → 1 file reformatted (one call wrapped, no logic change); `ruff format --check` and `ruff check` on the file → passed; `pytest --ds=config.settings apps/matching/tests/test_services.py` → 14 passed. Alok's part of NEW-19 is complete again; the other five files are Vishal's.

**Also co-owner of:** NEW-39 (selector and contract), NEW-40 (90-day rule), NEW-32 (dictionary).

**NEW-39 / APR-43, Alok's engine part (clarification 1, approved by BNCS on 25 Dec 2026; Aryan records it):** done in the PR from branch `fix/alok-apr43-evidence-outcome` (2026-12-25, from `main` at `feb4c57`). `eligibility.assess_evidence()`: a document with a Reviewer-confirmed failure never satisfies an evidence criterion, whatever its condition; another satisfying document still gives PASS; FAIL only when every document of that type has a confirmed failure; otherwise UNKNOWN, with the confirmed failures' audit events in the detail. Preferred evidence uses the same function, so it follows the same rule (MET, NOT_MET, UNKNOWN). Rules `v2.2-rules-r4` on both sides; contract `0.5.0` unchanged. One assertion in Abhishek's `apps/matching/tests/test_confirmed_failure_flow.py` changed with his approval: the source-checked document with a confirmed failure now expects FAIL with the reason and audit event (test renamed); nothing else in the file changed. Clarifications 2 and 3 (the failure stays with its record past expiry; each confirmation applies to the one requirement the Reviewer names) are the stored scope and API in NEW-39 (Abhishek, PR #182; Vishal for storage). Evidence (local Windows, SQLite, `REQUIRE_ENGINE_TESTS=1`):
- `pytest ai_matching/tests` → 201 passed (8 new: a confirmed document never satisfies, for source-checked and presence criteria; another satisfying document passes; one failed plus one unverified, expired, discrepant or missing document gives UNKNOWN; order does not matter; FAIL only when every document has a failure; documents of another type are not counted; a missing assurance level stays UNKNOWN; preferred evidence follows the same rule). The existing cases EV-07 and "a satisfying item outweighs a confirmed failure" are unchanged and pass.
- `pytest --ds=config.settings apps/matching apps/accounts/tests/test_security_posture.py` → 257 passed; `pytest --ds=config.settings apps` → 474 passed, 13 skipped, 0 failed; CI QA suites → 277 passed, 12 skipped, 0 failed.
- `ruff check` and `ruff format --check` on every changed file → passed; `makemigrations --check` → no changes; `manage.py check` → no issues. Not run: PostgreSQL, Docker Compose, a negative check with the old rule restored.

**NEW-34 / APR-15, Alok's engine part (BNCS, 23 Dec 2026):** done in the PR from branch `fix/alok-new34-assurance-input` (2026-12-25), built on the rules r4 branch above; to merge after that PR and Abhishek's Ready gate PR #183. `preprocessing._evidence_requirements()` no longer reads `declaration_permitted: true` without `verification` as the `presence` level: such a criterion has no level, so `assess_evidence()` gives UNKNOWN, and its detail says that permitting a declaration does not set the level. Required and preferred evidence alike. `request_builder` already sent the two as separate inputs; only its docstring changed. Rules `v2.2-rules-r5` on both sides; contract `0.5.0` unchanged. Evaluation pack EV-14 now states the presence level as well as the declaration (result still PASS). A requirement made Ready before #183 with only `declaration_permitted` now gives INFORMATION_REQUIRED until its level is stated. No other member's file changed. Evidence (local Windows, SQLite, `REQUIRE_ENGINE_TESTS=1`):
- `pytest ai_matching/tests` → 204 passed: `test_pipeline.test_declaration_permitted_alone_is_not_an_assurance_level` (was `..._is_itself_a_defined_assurance_level`, which expected PASS); new `test_presence_level_with_a_declaration_permitted_accepts_a_self_declaration`, `test_a_declaration_permission_never_sets_the_assurance_level` (required and preferred), `test_presence_without_a_declaration_permission_rejects_a_self_declaration`.
- `pytest --ds=config.settings apps` → 474 passed, 13 skipped, 0 failed; CI QA suites → 277 passed, 12 skipped, 0 failed.
- `ruff check` and `ruff format` on every changed file → passed (formatting touched only the new lines). Not run: PostgreSQL, Docker Compose. Tested without #183 on the branch; the Ready gate side was run separately on #183 (527 passed, 16 skipped).

**ISSUE-008 / ISSUE-042, Alok's part (runs linked to their requirement version):** done in PR #177 from branch `fix/alok-run-requirement-snapshot` (2026-12-24, merged), as Aryan asked in his review of PR #174. `DjangoMatchRunPersister.save_run()` (`apps/matching/services/persister.py`, Vishal's file, changed with his approval) sets `MatchRun.requirement_snapshot` to the `BuyerRequirementVersion` row with the run's own `requirement_version`, inside the same transaction as the run, its results and its audit event. Completed and failed runs are both linked; with no recorded row (data from before version history) the link stays empty and the run is still stored. No model, migration or contract change. Evidence (local Windows, SQLite, `REQUIRE_ENGINE_TESTS=1`):
- `apps/matching/tests/test_requirement_snapshot.py` → 7 passed: completed run linked; failed run linked (D-26); no recorded row gives an empty link; a newer unrecorded version is never linked to an older row; after an edit each run keeps its own version and content; a retry links the new run and leaves the failed run unchanged; an audit failure stores neither the run nor its link.
- Negative check: with the link line set to `None`, 4 of the 7 fail (the four that expect a link); restored, 7 passed.
- `pytest --ds=config.settings apps` → 462 passed, 3 skipped, 1 failed: `apps/demand/test_versions.py::BackfillTests` (Vishal's), which calls `connection.schema_editor()` inside a `TestCase` transaction; SQLite refuses that ("SQLite schema editor cannot be used while foreign key constraint checks are enabled"), before any persister code runs. The test does not use the persister; CI runs it on PostgreSQL.
- `pytest ai_matching/tests` → 180 passed; CI QA suites → 275 passed, 12 skipped, 0 failed; `ruff check` and `ruff format --check` on both files → passed; `makemigrations --check` → no changes; `manage.py check` → no issues.
- Not run: PostgreSQL. The other parts of ISSUE-008 (a material edit to a Ready requirement returning it to Draft) and ISSUE-042 (the `database/` decision) stay with Vishal, Abhishek and Aryan. *(Both closed on 25 Dec 2026; see the closed log.)*

**GitHub issues #119 and #120 (raised by Harish, 2026-12-04):** both fixed on the PR #116 branch on 2026-12-04 (`run_matching()` checks the response against the request; malformed `warnings`/`run_warnings` raise `InvalidMatchingPayloadError`), and present in this branch's code. Tests: `test_views.py` (`test_response_*_fails_the_run`) and `test_contract.py` (`test_malformed_*`, `ResponseMatchesRequestTests`), passing on 2026-12-11 and again on 2026-12-16 (post-merge, 14 named tests passed). PR #116 merged on 8 Dec, so both can be closed on GitHub.

---

## Harish Pal

QA and Test Automation Engineer. Area: `docs/qa/`, `e2e/`, test jobs in `.github/workflows/`.

No open issue as primary owner (ISSUE-045 closed 26 Dec).

**Done on 25 Dec (PR #190, [QA record](docs/qa/closure-2026-12-25.md)):**
- Restore and concurrency evidence verified on PostgreSQL (R10): 35 focused tests passed.
- Independent tests for NEW-34 to NEW-39, including NEW-38 (product type), and for NEW-43.
- ISSUE-043 checked on the Compose stack; `traceability.md` updated; the 12 skipped QA cases settled or explained.
- Automated rehearsal of the journey on Compose, with an engine failure and a retry.

**To do now, no blocker:**
- Check the dashboard history section with real history data, and update the M9 row in `docs/qa/traceability.md`. It still records the screen as FAIL, from before PR #193 (NEW-35).
- Walk through the [runbook](docs/governance/demo-runbook.md) by hand on the screens, once for cumin seeds and once for black pepper, and report defects.
- Check approved codes, a blank origin and a product certificate end to end on the screens (NEW-04, ISSUE-030).
- Update the AC-07 and AC-08 rows in `traceability.md`: BNCS decided the rule on 30 Dec (APR-47), and it waits for the build (NEW-44, NEW-49), not for a decision. In the M5 row, NEW-46 is no longer a separate decision.

**After each build, by 3 January:** tests for NEW-40, NEW-44, NEW-46, NEW-49, NEW-50, NEW-51 and NEW-52. Then the full regression on the final commit with PostgreSQL and Compose, the live demonstration (M11-AC4) and UAT with Adrika. Albert records the BNCS UAT findings separately. Report failed and unexecuted tests as they are. A live *Eligible* result is not possible until APR-14.

---

## Closed log

Resolved issues, newest first. Each was re-verified on the date shown.

| ID | Owner | Issue | Resolved in | Verified |
|---|---|---|---|---|
| NEW-03 | Aryan | Remaining BNCS answers | [BNCS response, 30 Dec](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) | 30 Dec: extension, Sponsor, run model, readiness checks, reason codes, wording and R8 answered. Records are reconciled by BNCS (APR-21). The dictionary is still not approved (NEW-32). Handover, historical records and unanswered points continue in NEW-53 |
| NEW-15 | Adrika | Matching acceptance criteria still mentioned ranking, weights and semantic scores | APR-20, approved as amended by Mohan Das, 30 Dec | 30 Dec: the approved wording is in MVP_FEATURES §1 to §3, M4 to M7, M9, M11, §6 and §7. Approval of the wording is not acceptance of the build |
| NEW-34 | Abhishek | Assurance level and self-declaration were one setting | PRs #178, #183, #186, #199 | 30 Dec: last open point, the help text on the form, is corrected in `requirements/page.tsx`. Harish's independent tests passed on 25 Dec (PR #190) |
| NEW-48 | Priyanka | Old approval labels and one wrong text on the screens | PR #199 (`a393363`, 26 Dec) | 30 Dec, by reading the code: the form names two levels and a separate Yes or No; `UNAPPROVED` remains only on the Phase 2 `/opportunities` screen and in the generated API types. CI passed on `296d2a2` (108 frontend tests) |
| NEW-45 | Adrika | No document said which readiness criteria need evidence | [Evidence list](docs/governance/EVIDENCE_REQUIREMENTS_NEW-45_2026-12-26.md) for CR-01 to CR-18 (26 Dec) | 26 Dec: confirmed by Adrika and checked against v2.2 §§6 and 7. It clarifies the approved baseline and adds no blocking rule. When an expired or disputed document blocks Ready for Matching is a separate BNCS decision: NEW-49, APR-47 (proposed) |
| NEW-41 | Aryan | `main` could be merged without passing CI or an independent approval | Ruleset `26029548`, set 26 Dec | 26 Dec: active, one approval, nine required checks, up-to-date branch, stale approvals dismissed, empty bypass list (GitHub API). Ajendra retested it the same day: enforced ([comment](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/184), register entry in PR #195). No separate test pull request was opened; PRs #196 to #198 merged under the rule, each with an approval on its last commit. PR #121 has an independent approval |
| NEW-47 | Abhishek, Alok | Old wording and labels in the backend | PRs #188 (25 Dec), #196 (26 Dec) | 26 Dec: the approved APR-16 text is used in Django and in both engine places; `test_inactive_category_uses_the_approved_apr16_text` passes |
| ISSUE-045 | Harish | Backend Ruff was not checked in CI | PRs #121 (18 Dec), #197 (26 Dec) | 26 Dec: `ruff check .` and `ruff format --check .` run and pass in the `backend` job on `main` at `6a9f4a4`; an unused import or a badly formatted file makes them fail |
| NEW-19 | Abhishek | Backend lint and format not clean; Django range allowed 5.1 | PRs #156 (Django pin), #192 (25 Dec) | 26 Dec, `main` at `1311507`: `ruff check .` and `ruff format --check .` in `backend/` are clean (0.17.3, 163 files). In CI since PR #197 (ISSUE-045) |
| ISSUE-028 | Priyanka | Content-Security-Policy needed a security review | PRs #113, #155 | 26 Dec: Ajendra's review of 21 Dec found no CSP errors on the main pages in Chromium and Firefox ([register §5](docs/security/REMEDIATION_REGISTER.md)). Inline scripts stay as accepted risk R3 |
| ISSUE-032 | Vishal | Backup and database notes were stale | PR #176 (24 Dec) | 26 Dec: Vishal followed the new guide step by step, Harish repeated the restore on PostgreSQL (PR #190), and Ajendra reviewed the evidence on 25 Dec. BNCS decides whether risk R10 closes |
| ISSUE-042 | Vishal | Two divergent buyer-requirement schemas; `database/` not integrated | PRs #172, #174, #177, #182; TD-14 | 25 Dec: `backend/apps/demand` holds the one schema, with version history and tests in CI. `database/` is **kept as a project record** (TD-14, changed at Vishal's request); its README says the application does not use it |
| ISSUE-043 | Priyanka, Harish | List pages hid records beyond the first 25 | PR #126 (11 Dec); check in PR #190 | 25 Dec, by Harish on the Compose stack: all 90 records in three lists of 30 were shown, each once ([QA record](docs/qa/closure-2026-12-25.md)) |
| ISSUE-048 | Alok, Abhishek | No engine service authentication; model named in defaults | PRs #116, #180, #181 (25 Dec) | 25 Dec: `X-Engine-Token` checked on `POST /match`; missing or wrong token gives 401 and a Failed run; tests in the 204 and 510 runs. Reviewed by Ajendra on 25 Dec: meets every TD-13 condition |
| NEW-37 | Abhishek | The verify action had a default evidence condition | PR #179 (25 Dec) | 25 Dec: `test_condition_is_required_with_no_default` passes |
| NEW-05 | Abhishek | `UNAPPROVED` marker in the role policy | PR #179 (25 Dec); access matrix PR #170 | 25 Dec: `policy.py` has no marker on an approved entry; `opportunity` is marked inactive. Old notes in other files: NEW-47, NEW-48 |
| NEW-36 | Vishal | Readiness evidence matched by document name | PRs #182, #178 (25 Dec) | 25 Dec: `test_evidence_links.py` passes (each of the four IDs refused when different; renaming changes nothing); the screen picks a stored record |
| NEW-43 | Priyanka | Readiness screen blocked Submit on a blank CR-05 | PR #167 (24 Dec) | 25 Dec: `evaluation.test.ts` passes for CR-05 blank (allowed) and CR-11 blank (blocked) |
| ISSUE-008 | Vishal | Editing a ready requirement overwrote it | PRs #172, #174, #177 (24 Dec) | 25 Dec: `apps/demand` and `test_requirement_snapshot.py` pass. One edge case is NEW-46 |
| ISSUE-031 | Vishal | Seed criteria did not follow v2.2 unknown handling | PRs #141, #182 | 25 Dec: the seed test with the real rules engine passes |
| NEW-38 | Alok | Product type not checked by the matching rules | PRs #159, #160, #155, #165 (23 Dec) | 24 Dec: contract `0.5.0`, rules `v2.2-rules-r3` on both sides; EV-18 tests pass at engine and API level; a requirement without a code cannot become Ready |
| NEW-33 | Abhishek | Ready gate accepted evidence with no setting and inactive categories | PRs #138 (18 Dec), #145 (fixture), #160 (product type) | 23 Dec: `ready_gate_errors` in `apps/demand/services.py`; tests in the 416-test run. The stricter wording is NEW-34 |
| NEW-31 | Alok | No candidate prefilter | PRs #130, #140, #148, #151 | 23 Dec: candidates left out are stored with reasons and returned by the run API |
| NEW-30 | Alok | Engine rules differed from the BNCS configuration directions | PRs #130 (14 Dec), #140 (17 Dec) | 23 Dec: rules `v2.2-rules-r2`; 171 engine tests passed |
| NEW-28 | Alok | No way for a Reviewer to confirm an evidence failure | PRs #130, #151, #153, #155 | 23 Dec: API, storage, engine input and UI control on `main`. How far the failure reaches is NEW-39 |
| NEW-29 | Alok | Unapproved semantic-similarity module shipped with the engine | PRs #140, #150, #157, #164 | 23 Dec: no `providers/`, no semantic service and no `EMBEDDING_*` or `HF_*` setting. Ajendra to verify (closure condition 7) |
| NEW-06 | Ajendra | Login throttling not implemented | PRs #108 (9 Dec), #150 (19 Dec) | 23 Dec: limit shared through the database cache; ARCHITECTURE §9 TD-04 corrected; the login page shows the server's 429 message (by source reading) |
| NEW-22 | Harish | v2.2 AC and SEC IDs not traced; Week 1 file misplaced | PR #121 (18 Dec) | 23 Dec: AC-01 to AC-25 and SEC-01 to SEC-06 are in `docs/qa/traceability.md`; `w1.md` is in `docs/qa/` |
| ISSUE-029 | Vishal | No demo seed in `backend/` | PR #141 (18 Dec) | 23 Dec: `seed_demo` in `apps/matching/management/commands/`, documented in IMPLEMENTATION §3.8 |
| ISSUE-038 | Harish | QA defect register and `e2e/README.md` out of date | PR #121 (18 Dec) | 23 Dec: QA-001 to QA-006 have a retest result and status; the stale `npm ci` note is gone |
| ISSUE-017 | Abhishek | Credentialed CORS still installed | PRs #118, #161, #164 | 23 Dec: no `corsheaders` and no `CORS_*` setting in Compose or `.env.example` |
| ISSUE-016 | Abhishek | Evidence could be created without a parent | PRs #118, #151 | 23 Dec: serializer check and constraint `registry_evidence_exactly_one_parent` (migration `0003`) |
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
