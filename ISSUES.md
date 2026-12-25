# InChi Pilot Gateway — Open Issues by Member

| | |
|---|---|
| **Re-verified on** | **25 December 2026**, `main` at `14980b1` (after PRs #188 to #191 and #193): every open issue checked against the code. Closed today: NEW-05, NEW-36, NEW-37, NEW-43, ISSUE-008, ISSUE-031, ISSUE-042, ISSUE-043 and ISSUE-048. Added: NEW-45 to NEW-48. **PR #192 (NEW-19) is open:** approved, with the requested fixes made; it waits for Vishal's approval and CI. Merge dates use Indian time. Earlier audits: 24, 23, 17, 14, 11, 8 and 2 December and 30 November 2026 (see the Git history of this file). |
| **Maintained by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1). Re-verified at least weekly. |
| **How verified** | Run on 25 December on `14980b1` (Windows, SQLite, Python 3.14, `REQUIRE_ENGINE_TESTS=1`): every backend app → **518 passed, 14 skipped**; `ai_matching` → **204 passed**; QA suites → **306 passed, 7 skipped**; Vitest → **108 passed**; frontend typecheck and lint → clean; `manage.py check` → no issues; `makemigrations --check --dry-run` → no changes; `ruff check .` in `backend/` (0.17.3) → **92 errors**; `ruff format --check .` → **27 files** (both fixed in PR #192). CI and Security CI passed on `14980b1`, including PostgreSQL. **Not run by Aryan:** the Docker Compose stack, Playwright and the live screens. Harish ran the first two on `da3e179` ([QA record](docs/qa/closure-2026-12-25.md)). |
| **Severity** | Build manual §9: **Critical** must close before acceptance. **High** must close or have an approved, documented workaround. **Medium/Low** stay visible. |
| **Governing baseline** | [Baseline v2.2](docs/source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) with the dated BNCS decisions of 30 Nov and 8, 11 and 14 Dec 2026, and the BNCS decisions of 23 Dec 2026 ([record](docs/governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)). BNCS approved request v1.2 on 23 Dec, so the APR items in it are decided, except APR-14, APR-21 and APR-44. The three clarifications of APR-43 were approved on 25 Dec ([25 Dec record](docs/governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)). See the [decision register](docs/governance/REGISTERS.md#11-business-decisions). |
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
| [Aryan Ghai](#aryan-ghai) | NEW-03, NEW-41 (High), NEW-08 (Low) |
| [Ajendra Nath Tripathi](#ajendra-nath-tripathi) | None as primary owner; reviews and retests listed in the section |
| [Adrika T Kumar](#adrika-t-kumar) | NEW-32, **NEW-45** (High), ISSUE-021, ISSUE-046, NEW-15, NEW-44 (Medium) |
| [Priyanka Singh](#priyanka-singh) | **NEW-48** (Medium), ISSUE-028 (Low) |
| [Abhishek Kumar](#abhishek-kumar) | NEW-39 (High), NEW-34, NEW-35, **NEW-46** (Medium), NEW-19, **NEW-47** (Low) |
| [Vishal Chauhan](#vishal-chauhan) | NEW-40, ISSUE-030, NEW-04 (Medium), ISSUE-032 (Low) |
| [Alok Tiwari](#alok-tiwari) | NEW-42 (Medium) |
| [Harish Pal](#harish-pal) | ISSUE-045 (Low) |

**Bold** marks issues added on 25 December. No Critical issue is open.

**Blocked by BNCS:** NEW-32, NEW-40, NEW-42 and ISSUE-046 wait for the attribute dictionary (APR-14). NEW-03 waits for the extension, the Programme Sponsor and the missing records. NEW-15, NEW-44 and the counting rule in NEW-35 need a BNCS answer. NEW-45 waits for Adrika's list. Everything else can be done now. The order of work per member is in [INTEGRATION_PLAN §9](docs/governance/INTEGRATION_PLAN.md#9-what-each-member-does-next).

---

## Aryan Ghai

Technical Project Coordinator, Product Operations and Integration Governance. Area: `docs/governance/`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `ISSUES.md`, the weekly-report process, ARCHITECTURE §9–§10 records.

### [High] NEW-03: Get the remaining BNCS answers

**Status:** Partly resolved. The BNCS responses of 21, 23 and 25 Dec are recorded ([21 Dec](docs/governance/BNCS_DECISIONS_2026-12-21_EVALUATION_PACK_AND_DICTIONARY.md), [23 Dec](docs/governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md), [25 Dec record](docs/governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)). The [final decision record v1.2](docs/source-documents/InChi_BNCS_Decision_and_Approval_Record_v1.2_FINAL_2026-12-23.pdf) is filed. **25 Dec:** the next request to BNCS is prepared ([draft](docs/governance/BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md)). It is not sent, and nothing in it is approved. Remaining: every unticked box below.
**Labels:** `governance` `severity:high` `owner:aryan` · **Approver:** Mohan Das (D-25) · **Refs:** [REGISTERS §1.1c](docs/governance/REGISTERS.md#11c-approval-request-v12-items-apr), [REGISTERS §7](docs/governance/REGISTERS.md#7-gate-register)

**Description.** BNCS approved request v1.2 subject to six corrections. The corrections are made and the record is final ([basis](docs/governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md#4-approval-status-of-every-item)). The items below still need an answer from BNCS.

**Fix**
- Done 23 Dec: the six corrections in the [23 Dec record](docs/governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) §2 (APR-07, APR-43, APR-44, APR-40, the cover wording, and the request for the Programme Sponsor and end date). APR-43 is added to the closure conditions.
- Done 23 Dec: final record filed and the registers updated. No signature is required, as reported by the coordinator.
- Send the [decision request](docs/governance/BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md) once Adrika gives a final yes to Annex A and sends the list for NEW-45. Done 25 Dec: Adrika's comments on item 4 and Annex A are applied, and the readiness-history counting rule is added as item 9.
- Ask BNCS for a written decision on the extension (D-30).
- File the original D-02/CRQ-001 approval message of 19 Nov (v1.3-C7).

**Acceptance**
- [x] D-01, D-02, D-19, D-21, D-25 and D-26, and the BNCS directions of 8, 11 and 14 Dec, recorded with approver and date.
- [x] BNCS messages of 21 and 23 Dec recorded word for word, with the reviewed documents filed (23 Dec 2026).
- [x] Gate 2 to Gate 5 directions recorded in the gate register (23 Dec 2026).
- [x] Six corrections made in request v1.2 and the corrected copy filed (23 Dec 2026).
- [x] Final decision record filed; each APR item marked with its outcome, approver and date (23 Dec 2026).
- [x] APR-43 clarifications recorded with approver and date (25 Dec 2026).
- [ ] One-line written confirmation from Mohan Das that no signature is needed, filed with the record.
- [ ] D-30 (extension, end date, Programme Sponsor) answered in writing.
- [ ] D-29 dictionary decision recorded (APR-14, NEW-32).
- [ ] Counting rule for readiness history answered (NEW-35; item 9 of the request).
- [ ] Original D-02 approval source filed.
- [ ] Implementation acceptance (v1.3-C8) and the Final Closure Confirmation recorded.

---

### [High] NEW-41: `main` can be merged without passing CI or an independent approval

**Status:** Open. The rule is followed by hand. GitHub does not enforce it. The exact settings are in the [integration plan §10](docs/governance/INTEGRATION_PLAN.md#10-main-branch-settings-to-apply-new-41).
**Labels:** `governance` `ci` `severity:high` `owner:aryan` · **Verifier:** Ajendra · **Refs:** APR-40, RSK-04, [record](docs/governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) §3

**Description.** The ruleset on `main` requires a pull request and blocks force pushes. It does not require an approval, passing CI or an up-to-date branch. On 22 Dec PRs #158 and #160 each passed alone and broke `main` together; PR #163 repaired it. PR #121 was merged by its author.

**Fix.** Aryan sets the ruleset: at least one approval from someone other than the author, required CI checks, and the branch up to date with `main` before merge. Until then the person merging checks all three (AGENTS.md §B). Someone other than Harish reviews PR #121 after the fact.

**Acceptance**
- [x] The rule is written in AGENTS.md §B (23 Dec 2026).
- [ ] The ruleset enforces the three conditions; Ajendra confirms it. Checked 25 Dec: not enforced (0 approvals required, no required checks).
- [ ] PR #121 has an independent review on record.

---

### [Low] NEW-08: Missing or non-template weekly reports

**Status:** Open (re-checked 25 Dec 2026; no change). Only the two members can write these reports.
**Labels:** `governance` `weekly-report` `severity:low` `owner:aryan`

**Description.** State of `docs/daily-reports/`:
- **Complete, Weeks 1 to 8:** Abhishek, Ajendra, Alok, Aryan (Week 8 added late on 23 Dec), Harish, Vishal.
- **Adrika:** Weeks 5 to 8 missing.
- **Priyanka:** Week 8 missing; Weeks 1 to 7 are filed without the template headings.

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

**To do now, no blocker:**
- Verify Vishal's [restore evidence](docs/data/application-restore-evidence.md) (R10, ISSUE-032). Harish's part passed on 25 Dec ([QA record](docs/qa/closure-2026-12-25.md)); yours is the last check.
- Post a written review of the engine token (PRs #180 and #181, TD-13) and of the `policy.py` change (PR #179). Alok reports that you have reviewed the token, but no note from you is on GitHub.
- Update R6, F3 and SEC-14 in `docs/security/`: the engine token is built (PRs #180, #181).
- Retest NEW-39 on `main`: permission, mandatory reason, stored scope and audit event.
- In `ACCESS_CONTROL_MATRIX.md` §1 and §5, remove the text that still calls D-22 open. BNCS decided it on 23 Dec.
- Review the CSP (ISSUE-028).

**Later:** confirm the `main` ruleset after it is set (NEW-41); final scans and the security attestation on the final commit.

---

## Adrika T Kumar

Product UX and Commercial Workflow Analyst. Area: `docs/product/` and the requirement content of `docs/MVP_FEATURES.md`.

### [High] NEW-32: Issue v1.3 of the configuration document and propose the attribute dictionary

**Status:** Partly resolved (23 Dec 2026). v1.3 confirmed with comments (14 Dec). **Dictionary v0.9 and its approval sheet are submitted and filed** in `docs/source-documents/`, with Alok's technical compatibility sign-off of 23 Dec. They are with BNCS for approval: **APR-14 is not approved yet**, and nothing in the dictionary may be built. **25 Dec:** Alok's technical sign-off covers a v0.9.2 ([sign-off](docs/ai/TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md)). **To do now:** add the v0.9.2 dictionary, its approval sheet and the BNCS message that returned v0.9 to `docs/source-documents/`. They are still not on file. Also remaining: the final controlled copy of v1.3 with the comments, approval date and reference `CFG-v1.3-CONF-01`.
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
- [ ] BNCS approves the dictionary, with approver and date (APR-14, APR-45).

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

### [Medium] NEW-15: Re-base the matching acceptance criteria on D-21 and D-26

**Status:** Partly resolved. The wording is drafted (Annex A of the [decision request](docs/governance/BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md), from Adrika's Revision 1.2 with the changes since then). **25 Dec:** Adrika reviewed item 6 on PR #184 and asked that the withdrawn ideas are removed everywhere. Annex A now also lists the other MVP_FEATURES lines that still mention them. **To do now:** Adrika gives a final yes. It stays open until BNCS approves the wording. Approval of the wording is separate from acceptance of the build. **23 Dec:** the wording is APR-20 in request v1.2, listed there as not ready for approval. Write it with the 23 Dec directions included: product type gate (APR-42), assurance level (APR-15), reach of a confirmed failure (APR-43) and laboratory-report validity (APR-45). M8 is Phase 2 (D-24, approved).
**Labels:** `product` `M6` `M11` `v2.2` `severity:medium` `owner:adrika` · **Approver:** BNCS · **Refs:** D-21, D-26, D-02

**Description.** On 30 Nov Aryan corrected **M6-AC5** to the BNCS wording (D-26) and annotated the criteria that still assume weighted or semantic scoring. The requirement text itself is Adrika's:
- **M6-AC3** still mentions "weighted contributions" and a "semantic signal"; **M6-AC6** "criteria/weights version" and a model ID; **M11-AC8** a "deterministic rules-only fallback" evidence item (withdrawn); MVP_FEATURES §7 pipeline steps 3–6 and the journey table row 5 ("weighted scoring, bounded semantic comparison").
- Category references: use the five categories approved under D-02/CRQ-001 (19 Nov 2026), and only Agriculture & Food, with cumin seeds and black pepper, in the demonstration (CFG-04, 14 Dec).

- **BNCS, 8 Dec 2026** ([record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)): partial specifications are Unknown; eligible results are in **neutral deterministic order** with no ranking by preference count; semantic similarity is **not approved** (so the v2.2 §3 *Could* drops out of the criteria). M6-AC1 ("never ranked as eligible ... whatever its preference or semantic score") drops the score wording.
- **BNCS, 11 Dec 2026** ([record](docs/governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)): comparable contradictions give Fail automatically (CFG-02); only missing, expired or discrepant mandatory evidence needs a Reviewer-confirmed failure (CFG-01); only candidates that pass the prefilter get a result (CFG-05); Requirement Not Ready is a blocked precondition, not a failed result.
- **BNCS, 14 Dec 2026** ([record](docs/governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)): Agriculture & Food is the only active category, with cumin seeds and black pepper. Readiness is checked per candidate product (C1). Any requirement that is not Ready for Matching is blocked before a run, with no "Not Ready" status (C2). A mandatory evidence criterion with no assurance level blocks Ready (C3). Inactive categories are excluded with a reason, never failed (C4).
- **CR-05 gate question** (moved here from NEW-23, closed 8 Dec): v2.2 §6 marks CR-05 Required but §6.1 does not list it in the submission gate. The API follows §6.1; the readiness screen still blocks Submit (NEW-43). Decided (APR-07): CR-05 does not block submission.

**Fix.** Rewrite M6-AC1, M6-AC3, M6-AC6, M6-AC7 ("expected positions or bands"), M7 ("each ranked candidate", older disposition labels), M11-AC8 and §7 to v2.2 §9 as clarified on 8 and 11 Dec (Pass / Unknown / Fail, Reviewer-confirmed evidence failure, prefilter, Met X of Y, neutral order, rules version, `Failed` run per D-26).

**Acceptance**
- [ ] No acceptance criterion requires ranking, weights, semantic scoring or a fallback engine.
- [ ] BNCS approves the revised wording (APR-20), with approver and date.
- [ ] Requirement examples use only Agriculture & Food, cumin seeds or black pepper (CFG-04, 14 Dec).
- [ ] M6/M7 criteria state when Fail is automatic, when a Reviewer confirms an evidence failure, what the prefilter excludes, and that eligible results have a neutral order.

### [Medium] NEW-44: No rule for complete answers before Ready for Matching

**Status:** Open. It is item 4 of the [decision request](docs/governance/BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md), which recommends option (a). Confirmed by a test run on 25 Dec: `complete-review/` returns 200 with CR-05 blank.
**Labels:** `product` `api` `M4` `severity:medium` `owner:adrika` · **Co-owner:** Abhishek (if it becomes a backend check) · **Tester:** Harish · **Refs:** APR-07, v2.2 §6, §6.1, §6.2, D-03, NEW-43

**Description.** NEW-43 covers submission only. APR-07 also says that v2.2 §6.2 expects complete answers for Ready for Matching, that the system does not enforce this, and that the Reviewer should obtain a missing CR-05 answer during review. On `main`, `complete-review/` accepts `READY_FOR_MATCHING` with CR-05 blank (`complete_review` in `backend/apps/readiness/views.py`; read in the code, not run). No document tells the Reviewer what to do.

**Fix.** Adrika chooses and records one of these. If the choice goes beyond APR-07, BNCS approves it first.
- **(a) Backend check:** `complete-review/` refuses `READY_FOR_MATCHING` while a required answer is blank (Abhishek).
- **(b) Reviewer procedure:** a written step in the user guide: check CR-05, and request information if it is blank. The API stays as it is.

**Test expectations (Harish)**

| Stage | CR-05 blank, everything else complete | CR-05 answered, including "None" |
|---|---|---|
| Submission (NEW-43) | Allowed by API and screen | Allowed |
| Readiness approval, option (a) | `READY_FOR_MATCHING` is refused with a clear error and nothing is stored; `INFORMATION_REQUIRED` is allowed | `READY_FOR_MATCHING` is allowed |
| Readiness approval, option (b) | The API accepts it; a manual test shows the Reviewer following the written step and requesting the answer | `READY_FOR_MATCHING` is allowed |

**Acceptance**
- [ ] Option (a) or (b) is recorded, with who decided and the date.
- [ ] The backend check or the written procedure exists.
- [ ] Submission and readiness approval have separate tests or manual checks with recorded results.

---

### [High] NEW-45: Expired or disputed evidence does not stop Ready for Matching (AC-07, AC-08)

**Status:** Open (raised 25 Dec 2026). **25 Dec:** Adrika will supply the list from v2.2 §§6 and 7 (comment on PR #184). It separates three kinds: required declarations, documents required under a condition, and evidence that only has to be recorded.
**Labels:** `product` `api` `M4` `v2.2` `severity:high` `owner:adrika` · **Co-owner:** Abhishek (backend check) · **Tester:** Harish (W4-04) · **Refs:** v2.2 AC-07, AC-08, §7; NEW-44; `docs/qa/traceability.md`

**Description.** Baseline v2.2 AC-07 says an expired mandatory document blocks Ready for Matching. AC-08 says a discrepancy is carried into the outcome or resolved with a reason. A test run on 25 Dec (SQLite) showed that `complete-review/` accepts `READY_FOR_MATCHING` when the linked evidence is `expired` or has a `discrepancy`. QA lists both criteria as Blocked (W4-04), because no document says which criteria have **mandatory** evidence.

**Adrika's guidance (25 Dec).** Do not treat every criterion as needing a document:
- CR-02 depends on the supplier status.
- CR-03 depends on whether a GSTIN is legally required.
- CR-04 needs an IEC when export is proposed.
- CR-05 accepts a self-declaration.

**Fix.** Adrika lists the readiness criteria whose evidence is mandatory, and when. Anything beyond v2.2 needs BNCS approval before it is built. Abhishek then adds the check, together with NEW-44. The Reviewer can still choose Information Required.

**Acceptance**
- [ ] The list of criteria is recorded, with who decided and the date.
- [ ] Ready for Matching is refused, with a clear reason, while mandatory evidence is expired or has an unresolved discrepancy.
- [ ] A discrepancy resolved with a recorded reason does not block. Tests cover all three cases.

---

## Priyanka Singh

Frontend Web and Client-Side Integration Engineer. Area: `frontend/`.

### [Medium] NEW-48: Screens still show old approval labels, and one text is wrong

**Status:** Open (raised 25 Dec 2026). No blocker.
**Labels:** `frontend` `M5` `M9` `severity:medium` `owner:priyanka` · **Refs:** APR-15, NEW-34

**Description.** Read in the code at `da3e179`:
- `requirements/page.tsx` (line 1073) tells the user that `declaration_permitted` is an assurance level. BNCS decided it is a separate Yes or No. The form itself has two inputs, and the engine and the Ready gate treat them separately.
- The comment above `EvidenceAssuranceVerification` in `lib/api/types.ts` says the same.
- `requirements/page.tsx` (line 1069) and `suppliers/page.tsx` still show or cite `UNAPPROVED` for rules that BNCS approved.

**Acceptance**
- [ ] The text names two levels (`presence`, `source_check`) and a separate Yes or No.
- [ ] No screen shows `UNAPPROVED` for an approved rule. Phase 2 labels on `/opportunities` stay.

---

### [Low] ISSUE-028: Content-Security-Policy header needs security review

**Status:** Partly resolved in PR #113 (2026-12-08): `next.config.ts` sets a Content-Security-Policy (`script-src 'self' 'unsafe-inline'`, plus `'unsafe-eval'` outside production), `Cross-Origin-Opener-Policy` and `X-DNS-Prefetch-Control`. Remaining: Ajendra's review and a console check on the main pages (not run: no browser session).
**Labels:** `security` `frontend` `severity:low` `owner:priyanka` · **Reviewer:** Ajendra

**Description.** `next.config.ts` sets four security headers but no CSP. ARCHITECTURE §7 requires one in Week 6.

**Acceptance**
- [ ] CSP added and reviewed by Ajendra; no console CSP errors on the main pages.

**Also co-owner of:** ISSUE-046 (structured criteria inputs, after APR-14). Done: the readiness history section on the dashboard (NEW-35, PR #193); the two assurance inputs, evidence picker, confirmed-failure scope and approved code pickers (PRs #178, #187). **To do now:** a live check of the disposition screen on the Compose stack (closure condition 6). **Later:** the four development-only npm findings, if BNCS does not accept them (R8).

---

## Abhishek Kumar

Application Backend and Access-Control Engineer. Area: `backend/config/`, serializers, views, permissions, services and URLs, `docs/api/openapi.yaml`, `requirements*.txt`, `.env.example`, `backend/README.md`.

### [High] NEW-39: A Reviewer-confirmed evidence failure reaches too many requirements

**Status:** Partly resolved. Built and on `main`: each confirmation applies to the one requirement the Reviewer names, and the failure stays when dates change (PR #182); a document with a confirmed failure never satisfies, and the result is Fail only when every document of that type has one (PR #185, rules r4); the screen asks for the requirement (PR #178). Harish's independent tests passed (PR #190). Remaining: Ajendra's retest now; the tested lot with NEW-40, after APR-14.
**Labels:** `api` `ai-matching` `M6` `M7` `severity:high` `owner:abhishek` · **Co-owners:** Alok (selector, contract), Vishal (stored scope), Priyanka (UI) · **Tester:** Harish · **Refs:** APR-43, CFG-01, RSK-16

**Description (as raised on 23 Dec, before the fix).** The latest confirmed failure of an evidence item applied to every requirement that asks for that evidence type. A failure confirmed for one buyer's need can therefore make the supplier `NOT_ELIGIBLE` for another. BNCS amended the rule on 23 Dec: it applies to the specific evidence record, the relevant supplier or product, the tested lot where applicable, the validity period, and the requirements that rely on that evidence.

**Fix.** Store the scope with the confirmation, apply it only where it matches, and show the scope to the Reviewer before confirming. The tested lot depends on NEW-40.

**BNCS clarification (Mohan Das, 25 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)).** (1) With several documents of one type, a document with a confirmed failure in scope cannot satisfy the criterion; the result is FAIL only when every one has such a failure, and otherwise UNKNOWN if none satisfies it. Built in PR #185. (2) The failure stays with the evidence record after expiry or a date correction; a renewed document is a new record. PR #182 was corrected before it merged: a date change no longer ends the failure. (3) Each confirmation applies to the one requirement the Reviewer names.

**Acceptance**
- [x] A confirmed failure changes only the requirement the Reviewer names (`test_another_requirement_for_the_same_evidence_type_is_not_affected`, run 25 Dec).
- [x] The failure follows its evidence record and its supplier or product, and stays after expiry or a date correction ([25 Dec record](docs/governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md); `test_correcting_the_dates_does_not_remove_the_failure`, run 25 Dec).
- [ ] The tested lot is added with NEW-40.
- [x] Reviewer only, reason mandatory, audit event written.

---

### [Medium] NEW-34: Assurance level and self-declaration are one setting

**Status:** Partly resolved. The Ready gate needs a level and an explicit Yes or No (PR #183), the engine no longer reads the permission as a level (PR #186, rules r5), and the form has two inputs (PR #178). The stored key stays `verification`; a rename waits for the dictionary. Harish's independent tests passed (PR #190). Remaining: one wrong sentence on the form (NEW-48, Priyanka).
**Labels:** `api` `M5` `severity:medium` `owner:abhishek` · **Co-owners:** Alok (engine input), Priyanka (form) · **Tester:** Harish · **Refs:** APR-15, CFG-01, v1.3-C3

**Description (as raised on 23 Dec, before the fix).** The Ready gate accepted `declaration_permitted: true` with no assurance level, and the requirement form offered it as a third level. BNCS wants `assurance_level` (`presence` or `source_check`) always stated, and `declaration_permitted` as a separate Yes or No.

**Acceptance**
- [x] A mandatory evidence criterion without `assurance_level` is refused at the Ready gate, with no default. `test_mandatory_evidence_without_valid_assurance_level_is_blocked` (cases "declaration true without verification", "missing assurance level").
- [x] `declaration_permitted` is an explicit Yes or No and never replaces the level. Same test: omitted, `null`, `"yes"` and `1` are refused.
- [x] `source_check` with Yes is refused; the form shows two separate inputs (PRs #183, #178; checked in the code 25 Dec).
- [ ] The help text on the form matches (NEW-48).

---

### [Medium] NEW-35: Dashboard readiness status counts every reviewed assessment

**Status:** Partly resolved; the build is complete. Current status counts each product once, by its latest Review Complete assessment (PR #182). Earlier outcomes are a separate API field (PR #189, tests in PR #191) and a separate, labelled section on the screen (PR #193). Remaining: BNCS confirms how history is counted (item 9 of the [decision request](docs/governance/BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md)), and Harish checks the screen with real history data. The demo data has one review per product, so its history shows 0.
**Labels:** `api` `M9` `severity:medium` `owner:abhishek` · **Co-owners:** Vishal (query), Priyanka (labels) · **Tester:** Harish · **Refs:** APR-17, D-08

**Description.** BNCS confirmed that current status counts only the latest Review Complete assessment, once **per product**, with history shown separately and labelled. Outcomes counted every reviewed assessment when this was raised. Archived suppliers are already excluded, and the queue already shows 20 rows, newest first.

**Acceptance**
- [x] A product with two reviewed assessments is counted once, by the latest (`test_each_product_counts_once_by_its_latest_completed_review`, run 25 Dec).
- [x] Historical counts are shown in a separate, labelled section and never added to current status (`dashboard-history.test.tsx`, in the 108-test run of 25 Dec).
- [ ] BNCS confirms the counting rule: once per product and earlier review. It is UNAPPROVED until then.
- [ ] The screen is checked with real history data, and the M9 row in `docs/qa/traceability.md` is updated.

---

### [Medium] NEW-46: An edit that breaks the Ready gate is refused instead of returning to Draft

**Status:** Open. **Adrika confirmed the behaviour on 25 Dec** (comment on PR #184): save the edit and return the requirement to Draft. Abhishek can build it now; no blocker.
**Labels:** `api` `M5` `severity:medium` `owner:abhishek` · **Co-owner:** Adrika (confirms the behaviour) · **Tester:** Harish · **Refs:** TD-14, ISSUE-008

**Description.** TD-14 says that a material edit of a Ready requirement returns it to Draft. `BuyerRequirementSerializer.validate()` runs the full Ready gate on the edit first. An edit that no longer meets the gate, for example removing the delivery location, gets 400 and is not saved.

**Acceptance**
- [x] Adrika confirms: save the edit and return the requirement to Draft (25 Dec 2026).
- [ ] An edit that breaks the gate is saved and the requirement returns to Draft; a test covers it.
- [ ] The previous version is kept, and the audit event records the user, time and status change.
- [ ] Matching stays blocked until the requirement passes the Ready gate again.

---

### [Low] NEW-19: Backend lint and format are not clean; Django range allows 5.1

**Status:** Fixed in PR #192 (approved by Aryan and Harish on 25 Dec; still open when this was written). At `9875f9b` the requested fixes are in: `backend/manage.py` is executable, the test result is in the description, and `main` at `14980b1` is merged. Checked there on 25 Dec: `ruff check .` and `ruff format --check .` → clean (0.17.3); backend apps → 518 passed, 14 skipped. Waiting for Vishal's approval and CI on the new commit. It pins Ruff `0.17.3` and leaves migrations out. Without it, `main` has 92 errors and 27 files to format. `Django>=5.2,<5.3` was pinned in PR #156 (21 Dec).
**Labels:** `tooling` `severity:low` `owner:abhishek` · **Co-owner:** Alok (`ai_matching`, `apps/matching`: 7 errors) · **Refs:** AGENTS §C5 evidence, ARCHITECTURE §1

**Description.** On 30 Nov `ruff check .` in `backend/` reported **138 errors** (registry 39, accounts 33, demand 21, readiness 18, config 9, audit 8, matching and engine 7, others 3) and `ruff format --check .` would reformat **86 files**. Re-run on 2 Dec after PR #110 (Ruff 0.17.5): **146 errors, 93 files**. CI does not run Ruff (ISSUE-045). `requirements.txt` pins `Django>=5.1,<5.3`, while the stack is Django 5.2 LTS.

**Fix.** Run `ruff check --fix` and `ruff format` in a **separate formatting-only PR** (AGENTS.md §G exception; §B rule 5), after the logic fixes in this section merge, fix the rest by hand, and pin `Django>=5.2,<5.3`.

**Acceptance**
- [ ] `ruff check .` and `ruff format --check .` are clean in `backend/`.

---

### [Low] NEW-47: Old wording and labels in the backend

**Status:** Partly resolved in PR #188 (25 Dec): approved text in both Django messages, old labels removed, the two settings in the template, `BACKEND_HANDOVER.md` updated. Remaining: the engine still says "Product category … is not active for the MVP (Phase 2); not evaluated." for a candidate left out (`ai_matching/services/matching_pipeline.py`, line 211; Alok).
**Labels:** `api` `docs` `severity:low` `owner:abhishek` · **Co-owner:** Alok (engine text) · **Refs:** APR-16, APR-01, APR-02, D-06, D-08

**Description (as raised, before PR #188)**
- **Inactive category (APR-16):** the approved text is "Category is not active for the MVP demonstration (Phase 2)." `apps/demand/services.py` and `apps/matching/services/matching_service.py` use other wording, and the first still says `UNAPPROVED`.
- **Old labels:** comments in the audit, dashboard, matching, readiness and registry apps still mark approved decisions as `UNAPPROVED`.
- **Settings template:** `backend/.env.example` lacks `FASTAPI_MATCHING_URL` and `MATCHING_INTERNAL_TOKEN` (placeholder values only).
- `backend/BACKEND_HANDOVER.md` describes the state of 21 December.

**Acceptance**
- [ ] The approved text is used everywhere, with its test updated.
- [x] No `UNAPPROVED` note remains in the backend on a decision that BNCS approved (searched 25 Dec).
- [x] The two variables are in the template, and the handover document is updated.

---

**Also co-owner of:** NEW-45 and NEW-44 (review-stage check, after the rule is recorded), ISSUE-046 (criteria validation, after APR-14), NEW-04 (serializers).

---

## Vishal Chauhan

Data and Platform Services Engineer. Area: `models.py` and `migrations/` in every app, `backend/seed/`, `docs/data/`, the `db` service.

### [Medium] NEW-40: Laboratory reports have no test date, lot number or 90-day limit

**Status:** Blocked — BNCS approval of the dictionary (APR-14). APR-45 itself is decided (23 Dec).
**Labels:** `database` `M6` `severity:medium` `blocked` `owner:vishal` · **Co-owners:** Alok (rule), Adrika (wording) · **Tester:** Harish · **Refs:** APR-45, D-29, NEW-32

**Description.** A laboratory report counts for 90 calendar days from its test date, for the tested lot only, measured to the **matching evaluation date**. After that the result is Unknown with `MISSING_EVIDENCE`. Evidence stores neither a test date nor a lot number.

**Acceptance**
- [ ] Test date and lot number stored after approval; migration with an impact note.
- [ ] Tests at day 90 and day 91 against the run's evaluation date, and for a different lot.

---

### [Medium] ISSUE-030: Product origin defaults to "India"; no certifications field

**Status:** Partly resolved in PRs #173 and #178. A blank origin is stored as blank and shown as "Not provided". Remaining: Adrika and Alok agree how certificates are stored. No blocker.
**Labels:** `database` `M3` `severity:medium` `owner:vishal` · **Co-owners:** Adrika, Alok · **Refs:** v2.2 PRD-016, §10.1

**Description.** Re-verified 30 Nov: a product created without `origin` reads back as `India` (`registry/models.py` line 132); `currency` defaults to USD. A mandatory origin rule could see a false Pass. Certifications exist only in evidence text.

**Note (2 Dec).** v2.2 PRD field `origin_country` is required with the rule "India for pilot products", and the BNCS-approved M2/M3 dictionary (PRD-07) makes origin conditional with granularity to be defined. A silent default still hides "not entered". **11 Dec (CFG-12):** the stored code is `IN`, and existing free-text values are flagged, not mapped. Whether `IN` may be pre-filled visibly is part of D-27.

**Fix.** Migration making `origin` blank by default (set it explicitly at creation, or pre-fill India visibly if D-27 allows); agree the certificate representation with Adrika and Alok.

**Acceptance**
- [ ] Unknown origin is stored and shown as unknown; migration plus impact note.

---

### [Medium] NEW-04: Align category and other controlled values; add the Buyer Organisation entity

**Status:** Partly resolved in PRs #173, #178 and #179. Approved unit, day, country and category codes are in the backend and the forms; older values are kept and flagged, never converted. Remaining: Alok confirms the codes of the four inactive categories. No blocker.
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
- [ ] The five approved categories (D-02) shared by all three; only `AGRICULTURE_FOOD` active and offered in the demonstration; `CUMIN_SEEDS` and `BLACK_PEPPER` stored as product types.
- [x] Supplier types and Buyer Organisation as built: approved by BNCS (APR-04, APR-13, 23 Dec 2026).

---

### [Low] ISSUE-032: Database integration and backup notes are stale

**Status:** Partly resolved in PR #176 (2026-12-24). `docs/data/backup-and-restore.md` was followed command by command and works. The older notes in `database/docs/` are kept as a record. The [data dictionary](docs/data/data-dictionary.md) for the application database is filed. Harish verified the restore and concurrency evidence on PostgreSQL on 25 Dec ([QA record](docs/qa/closure-2026-12-25.md)). Remaining: Ajendra's check. No blocker.
**Labels:** `docs` `severity:low` `owner:vishal`

**Description.** `database/docs/backend-integration-notes.md` refers to `database_backup_temp/` and `DB_PORT=5433`; `backup-recovery.md` and `test-evidence.md` also cite port 5433. The package is `database/` and Compose uses 5432.

**Acceptance**
- [ ] The notes work when followed literally.

**Also co-owner of:** NEW-35 (counting rule, waits for BNCS), NEW-39 (tested lot, with NEW-40).

**The `database/` folder is kept as a project record** of the database work (TD-14, changed on 25 Dec at Vishal's request). The application does not use it, its [README](database/README.md) says so, and CI still runs its buyer-requirement tests. Nothing needs to be removed.

**Done on 25 Dec:** seed rule code and history counts (PR #189); performance check, database diagram and history tests (PR #191).

**To do now, no blocker:** review PR #192, which changes your models, seed command and tests. The seed size (3 suppliers, 6 products, 3 requirements, 7 runs) meets v2.2 §3.2; M11-AC3 asks for more, which is a wording conflict for BNCS (DS-32), not a defect.

---

## Alok Tiwari

AI Matching and Data Intelligence Engineer. Area: `backend/apps/matching/`, `backend/ai_matching/`, `docs/ai/`.

> **25 Dec (Aryan).** Your engine parts of NEW-34 and NEW-39 are on `main` (PRs #185, #186; contract `0.5.0`, rules `v2.2-rules-r5`), and ISSUE-048 is closed. **To do now, no blocker:** update `docs/ai/HANDOVER.md` §6 and §8, which still say a confirmed failure reaches too far; use the approved APR-16 text for candidates left out (`matching_pipeline.py`, line 211; NEW-47); confirm the codes of the four inactive categories (NEW-04); agree certificate storage with Adrika (ISSUE-030). The notes below are kept as evidence.

### [Medium] NEW-42: Evaluation pack must be corrected and resubmitted

**Status:** Blocked for the final version: it needs the approved dictionary (APR-14) and the final commit. The interim corrections are done (PRs #158, #165, #186).
**Labels:** `ai-matching` `docs` `severity:medium` `owner:alok` · **Verifier:** Harish · **Refs:** v1.3-C8, [21 Dec record](docs/governance/BNCS_DECISIONS_2026-12-21_EVALUATION_PACK_AND_DICTIONARY.md)

**Description.** BNCS reviewed the evaluation pack on 21 Dec and asked for changes. PR #158 (22 Dec) renamed it and applied the corrections possible then. The product-type gate (EV-18) is included since PR #165. The results must come from the fixed final commit.

**Acceptance**
- [ ] The items the pack still lists as pending (its §1 and §6) are closed, including live evidence for D-26 and AC-25.
- [ ] The pack is rerun on the final commit, verified by Harish, and returned to BNCS.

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

**Also co-owner of:** NEW-34 (engine input for the assurance level), NEW-39 (selector and contract), NEW-40 (90-day rule), NEW-32 (dictionary).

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

### [Low] ISSUE-045: Backend Ruff is not checked in CI

**Status:** Partly resolved in PR #121 (merged 18 Dec 2026). CI runs `pytest apps`, the engine suite, the QA suites and an OpenAPI drift check on every PR. Severity lowered from Medium. Remaining: Ruff on `backend/`. Harish adds it as soon as PR #192 (NEW-19) merges.
**Labels:** `ci` `severity:low` `owner:harish` · **Co-owner:** Abhishek · **Refs:** AUD-05, ARCHITECTURE §8

**Acceptance**
- [x] All suites run on every PR; a drifted schema fails CI (`ci.yml`, checked 23 Dec).
- [ ] `ruff check` and `ruff format --check` run on `backend/`.

**Done on 25 Dec (PR #190, [QA record](docs/qa/closure-2026-12-25.md)):**
- Restore and concurrency evidence verified on PostgreSQL (R10): 35 focused tests passed.
- Independent tests for NEW-34 to NEW-39, including NEW-38 (product type), and for NEW-43.
- ISSUE-043 checked on the Compose stack; `traceability.md` updated; the 12 skipped QA cases settled or explained.
- Automated rehearsal of the journey on Compose, with an engine failure and a retry.

**To do now, no blocker:**
- Check the dashboard history section with real history data, and update the M9 row in `docs/qa/traceability.md`. It still records the screen as FAIL, from before PR #193 (NEW-35).
- Walk through the [runbook](docs/governance/demo-runbook.md) by hand on the screens and report defects.
- Add backend Ruff to CI after PR #192 merges (ISSUE-045).

**After the build:** tests for NEW-46 (behaviour confirmed), NEW-44 and NEW-45. **After APR-14:** NEW-40, full regression on the final commit with PostgreSQL and Compose, then UAT with Adrika.

---

## Closed log

Resolved issues, newest first. Each was re-verified on the date shown.

| ID | Owner | Issue | Resolved in | Verified |
|---|---|---|---|---|
| ISSUE-042 | Vishal | Two divergent buyer-requirement schemas; `database/` not integrated | PRs #172, #174, #177, #182; TD-14 | 25 Dec: `backend/apps/demand` holds the one schema, with version history and tests in CI. `database/` is **kept as a project record** (TD-14, changed at Vishal's request); its README says the application does not use it |
| ISSUE-043 | Priyanka, Harish | List pages hid records beyond the first 25 | PR #126 (11 Dec); check in PR #190 | 25 Dec, by Harish on the Compose stack: all 90 records in three lists of 30 were shown, each once ([QA record](docs/qa/closure-2026-12-25.md)) |
| ISSUE-048 | Alok, Abhishek | No engine service authentication; model named in defaults | PRs #116, #180, #181 (25 Dec) | 25 Dec: `X-Engine-Token` checked on `POST /match`; missing or wrong token gives 401 and a Failed run; tests in the 204 and 510 runs. Closed for the code; Ajendra's written review is still to be added |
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
