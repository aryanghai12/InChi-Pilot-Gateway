# InChi Pilot Gateway — Open Issues by Member

| | |
|---|---|
| **Re-verified on** | **2 January 2027**, `main` at `b1220f8` (PRs #201 to #218) plus PR #220. Every open issue was checked against the code. Closed: NEW-35, NEW-39, NEW-40, NEW-44, NEW-46, NEW-51 and NEW-52. Added and closed: NEW-55 to NEW-58. **Later on 2 January:** PRs #194, #219, #222 and #223 merged. ISSUE-046 was closed too early and is open again: Harish found a gap, which PR #224 fixes. Earlier audits: 30, 26, 25, 24, 23, 17, 14, 11, 8 and 2 December and 30 November 2026 (see the Git history of this file). |
| **Maintained by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1). Re-verified at least weekly. |
| **How verified** | Run on 2 January 2027 on the code of PR #224, PostgreSQL 17: backend apps **643 passed**, `ai_matching` **221 passed**, QA suites **308 passed, 5 skipped**, Vitest **123 passed**, Playwright **53 and 6 passed**. The four Compose services were built and started for the code of PR #220, and the journey was run on them for both products; this was not repeated since. Details and limits: [audit of 2 January](docs/governance/AUDIT_2027-01-02.md). **Not done:** a walkthrough by hand, UAT, and the regression on the final commit. |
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
| [Aryan Ghai](#aryan-ghai) | NEW-53 (High), NEW-08 (Low) |
| [Ajendra Nath Tripathi](#ajendra-nath-tripathi) | None as primary owner; reviews and retests listed in the section |
| [Adrika T Kumar](#adrika-t-kumar) | NEW-32 (High), ISSUE-021 (Medium) |
| [Priyanka Singh](#priyanka-singh) | None as primary owner; checks listed in the section |
| [Abhishek Kumar](#abhishek-kumar) | NEW-49 (High, waits for BNCS), ISSUE-046 (Medium, fixed in PR #224, waits for Harish's retest) |
| [Vishal Chauhan](#vishal-chauhan) | NEW-50 (High), ISSUE-030, NEW-04 (Medium); only checks by others remain |
| [Alok Tiwari](#alok-tiwari) | NEW-54 (High), NEW-42 (Medium) |
| [Harish Pal](#harish-pal) | None as primary owner; checks listed in the section |

No Critical issue is open. After PR #224, no issue needs more code before the handover, unless a check finds a defect.

**Deadline: 3 January 2027** for the build, the tests and the handover (D-30). No Phase 2 work and no added scope. What is not finished is handed to BNCS as outstanding.

**Left before the handover:** Harish's retest of ISSUE-046, Adrika's review of the drafts, Alok's demonstration, UAT, and the regression on the final commit.

**Waiting for BNCS (activation of the dictionary, APR-14):** NEW-54, NEW-49, and cases P-01 and P-02 of NEW-42. The order of work per member is in [INTEGRATION_PLAN §9](docs/governance/INTEGRATION_PLAN.md#9-what-each-member-does-next).

---

## Aryan Ghai

Technical Project Coordinator, Product Operations and Integration Governance. Area: `docs/governance/`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `ISSUES.md`, the weekly-report process, ARCHITECTURE §9–§10 records.

### [High] NEW-53: One final handover to BNCS by 3 January 2027

**Status:** Open (raised 30 Dec 2026). Status list, packs, registers and runbook updated on 2 Jan 2027 for the code of PR #220. **Remaining:** merge the open PRs (#203, #221, #224), name the final commit, run the regression, the demonstration and UAT on it, and send the submission. Replaces the open part of NEW-03.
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
- [x] Every item in §10 of the record is in the [status list](docs/governance/handover-index.md#final-status-list) with version, owner, status and evidence (2 Jan 2027; update it on the final commit).
- [ ] Final commit named, with test results that were actually run on it.
- [x] Six packs indexed; missing parts listed as outstanding (2 Jan 2027).
- [ ] Submission sent by 3 January 2027 and its date recorded.

---

### [Low] NEW-08: Missing or non-template weekly reports

**Status:** Open (re-checked 2 Jan 2027). Only the members can write the missing reports.
**Labels:** `governance` `weekly-report` `severity:low` `owner:aryan`

**Description.** State of `docs/daily-reports/`:
- **Complete, Weeks 1 to 8:** Abhishek, Ajendra, Alok, Aryan (Week 8 added late on 23 Dec), Harish, Vishal.
- **Adrika:** Weeks 5 to 8 missing.
- **Priyanka:** Week 8 filed in the template (26 Dec, PRs #199 and #200); Weeks 1 to 7 are filed without the template headings.
- **After Week 8 (optional, BNCS did not ask for it):** Aryan filed 21 Dec to 2 Jan. Vishal's is merged (PR #194). Abhishek's is in open PR #203.

**Fix.** Remind each member. Only that member writes the report (late ones carry `_Recorded late on YYYY-MM-DD._`). List what is still missing in the BNCS report.

**Acceptance**
- [ ] All Week 1 to 8 reports present in the template.

**Done outside the issues above:** the [audit of 2 January](docs/governance/AUDIT_2027-01-02.md), and updated versions of the [handover index](docs/governance/handover-index.md), [runbook](docs/governance/demo-runbook.md), [known limitations](docs/governance/known-limitations.md), [Phase 2 backlog](docs/governance/phase-2-backlog.md) and [final report](docs/governance/final-report.md). They become final after the demonstration and UAT.

**Also co-owner of:** none. The criteria contract (ISSUE-046) is recorded in IF-04 and IF-05.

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

**To do now, by 3 January:**
- PR #219 (R8 entry, sign-off names, retests of the new checks) merged on 2 Jan.
- PR #222 merged on 2 Jan. Record the four npm findings outside R8 as fixed (`REMEDIATION_REGISTER.md`, `RESIDUAL_RISK_STATEMENT.md`). Only the four R8 findings then remain.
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

**Status:** Partly resolved in PR #220 (2 Jan 2027). Aryan wrote [drafts](docs/product/README.md) of the user guide, the workflow states and the field dictionary, taken from the code and the approved sources. **Remaining:** Adrika checks and owns them, and adds usability and accessibility findings from UAT.
**Labels:** `docs` `product` `severity:medium` `owner:adrika` · **Refs:** AGENTS §C3, AUD-13, D-27, DS-23, DS-24

**Description.** The approved source workbooks are now in the repository, but they predate Baseline v2.2 and differ from it on the points in [DS-23](docs/governance/REGISTERS.md#8-source-discrepancy-register). Their open-decision IDs (`D-01`…, `BUY-D01`…) are local and collide with repository IDs (DS-24). `docs/product/` still does not exist: there is no working dictionary that maps the approved field IDs (SUP-01…, PRD-01…, BUY-001…) to v2.2 field IDs (SUP-001…, PRD-001…, BYR, REQ, ASM, EVD, MCH, DSP), no workflow state maps and no criteria drafts.

**Fix.** For D-27, prepare a one-page comparison for BNCS: each DS-23 item, the dictionary rule, the v2.2 rule, what is built and a recommendation. Then commit to `docs/product/`: a Markdown field dictionary that maps the approved dictionaries to v2.2 IDs, with conflicts marked "pending D-27"; the workflow state maps; the criteria vocabulary (ISSUE-046); and the v2.2 AC mapping for the MVP_FEATURES modules. Leave the source `.xlsx` files unedited.

**Acceptance**
- [x] Approved source dictionaries are in the repository (`docs/source-documents/`, 2 Dec 2026).
- [x] D-27 comparison given to Aryan for BNCS (workbook sheet *D-27 Comparison*, added 8 Dec 2026).
- [ ] Carried-over v1.4 sheets in the workbook marked superseded (seven categories, `target_market` gate, string-only buyer, preference ranking; DS-25).
- [x] `docs/product/` exists with versioned artefacts linked from MVP_FEATURES (drafts, 2 Jan 2027).
- [ ] Adrika confirms the drafts.

---

**Done:** NEW-15 is closed. BNCS approved the acceptance wording as amended on 30 Dec, and it is in [MVP_FEATURES](docs/MVP_FEATURES.md#m6--explainable-matching). NEW-44 moved to Abhishek, because BNCS chose the backend check.

**To do now, by 3 January:** correct and confirm the [drafts in `docs/product/`](docs/product/README.md) (ISSUE-021). Issue the final controlled copy of v1.3 (NEW-32). Run UAT with Harish. Write the reports for Weeks 5 to 8.

---

## Priyanka Singh

Frontend Web and Client-Side Integration Engineer. Area: `frontend/`.

No open issue as primary owner (NEW-48 closed 30 Dec, PR #199).

**To do now, by 3 January:** get PR #221 (weekly reports) approved and merged. PR #222, which fixes the four development findings outside R8, merged on 2 Jan. R8: the built image contains no `jsdom`, `parse5` or `vitest` (checked 2 Jan). No major upgrades this week.

---

## Abhishek Kumar

Application Backend and Access-Control Engineer. Area: `backend/config/`, serializers, views, permissions, services and URLs, `docs/api/openapi.yaml`, `requirements*.txt`, `.env.example`, `backend/README.md`.

### [High] NEW-49: Expired or disputed evidence does not stop Ready for Matching (AC-07, AC-08)

**Status:** Blocked — APR-14. The approved part is built and tested (PR #202, verified by Harish on 1 Jan, [record](docs/qa/closure-2027-01-01.md)): missing, expired or disputed evidence linked to CR-14 blocks Ready for Matching, and optional expired evidence gives a warning. Since PR #215 a laboratory report older than 90 days counts as expired here too. **Remaining:** the list of mandatory evidence per product, which only BNCS can confirm. Do not invent it.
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

### [Medium] ISSUE-046: Invalid values and repeated keys in requirement criteria reach Ready for Matching

**Status:** Partly resolved in PR #224 (2027-01-02). Built and tested. **Remaining:** Harish's retest, and Alok's confirmation that the rules equal the engine's. Aryan closed this issue after PR #220 too early.
**Labels:** `api` `M5` `severity:medium` `owner:abhishek` · **Co-owners:** Adrika (meaning), Alok (engine rules) · **Fixed by:** Aryan, in Abhishek's area; Abhishek reviews · **Tester:** Harish · **Refs:** [2 Jan QA record](docs/qa/closure-2027-01-02.md), [MATCHING_CONTRACT §6](docs/ai/MATCHING_CONTRACT.md), CFG-03, CFG-07 to CFG-10, CFG-12, IF-04; earlier parts in PRs #116, #138, #220

**Description.** PR #220 checked the key and the operator of a criterion, but not the contents of `value` or repeated keys. Harish saved a lead time in `WEEKS` and the same key twice: both reached Ready for Matching, and then the match run failed with zero results. The review found the same for a missing unit, a value that is not a number, a price without currency, basis or price unit, and a yearly capacity. The screens send criteria as plain text, so this happened only through the API. No run gave a wrong result. In the review of PR #224, Harish found two more cases: a unit sent as a list or an object (server error), and a preference with the same key as a preferred document (failed run).

**Fix.** `criteria_errors()` in `backend/apps/demand/services.py` applies the rules of MATCHING_CONTRACT §6 to the value, refuses repeated keys, and uses the engine's size limits. `evidence_preference_errors()` refuses a preference that repeats a preferred document, also when the two arrive in different edits.

**Acceptance**
- [x] Harish's first two cases and the two from the review give 400 on save, and no requirement is stored (`CriteriaApiTests`; repeated over HTTP on a running stack, 2 Jan).
- [x] The other cases are refused by the same function (`CriteriaValueTests`).
- [x] A requirement stored earlier with such a criterion is refused at the Ready gate and stays Draft (`CriteriaApiTests`).
- [x] A valid criterion in `DAYS` is saved, reaches Ready and completes a run (running stack, 2 Jan).
- [x] Django and the engine's own parser agree on every test case (`CriteriaValueTests`).
- [ ] Harish retests on `main`.

---

**Done:** the API parts of NEW-50, NEW-40 and NEW-51 (PR #214), NEW-52 (PR #211) and the readiness limit of 90 days (PR #215).

**To do now, by 3 January:** review PR #224 (ISSUE-046). Update PR #203 from `main` and get it approved.

---

## Vishal Chauhan

Data and Platform Services Engineer. Area: `models.py` and `migrations/` in every app, `backend/seed/`, `docs/data/`, the `db` service.

### [High] NEW-50: Old supplier and product versions cannot be retrieved

**Status:** Partly resolved in PRs #204, #207, #214 and #216. Built: every create, edit, complete and archive stores a version; every run stores the versions, evidence state, contract and rules. Checked by Harish on 1 Jan, also after a restore, and by Aryan on Compose on 2 Jan ([audit](docs/governance/AUDIT_2027-01-02.md)). **Remaining:** Alok demonstrates it, and Albert records the verification.
**Labels:** `database` `M6` `M10` `severity:high` `owner:vishal` · **Co-owners:** Abhishek (write a version on edit), Alok (run records, demonstration) · **Verifier:** Albert (BNCS) · **Tester:** Harish · **Refs:** APR-46, M6-AC6, RSK-18, [record](docs/governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §3

**Description.** BNCS accepts references to supplier and product versions only if those versions cannot be overwritten and stay retrievable. PR #204 added the storage: `SupplierVersion`, `ProductVersion`, the contract and dictionary versions on `MatchRun`, the version links and evidence state on `MatchResult`, and the guards against later changes. PRs #207 and #214 added the two missing parts: the API writes a version on every change, and each run fills the links.

**Fix.** Done. Old rows stay marked as not recorded; do not invent their content.

**Acceptance**
- [x] After an edit or archive, an old result still shows the exact supplier, product and evidence it used (Harish, 1 Jan; Compose, 2 Jan).
- [x] New runs store contract, dictionary and rules versions. The dictionary version is empty while the switch is off.
- [x] Runs and results cannot be changed after they are saved (`MatchRunAndResultImmutabilityTests`; PostgreSQL triggers).
- [x] Version links survive a backup and restore on PostgreSQL ([evidence](docs/data/application-restore-evidence.md)).
- [ ] Alok demonstrates the model; Albert's verification is recorded.

---

### [Medium] ISSUE-030: Product origin defaults to "India"; no certifications field

**Status:** Partly resolved in PRs #173 and #178. A blank origin stays blank and is shown as "Not provided"; certificates are evidence of the product. Aryan checked both on the Compose stack on 2 Jan ([audit](docs/governance/AUDIT_2027-01-02.md)), and Harish confirmed them on the screens ([2 Jan QA record](docs/qa/closure-2027-01-02.md)). **Remaining:** Harish's smoke check on the final commit.
**Labels:** `database` `M3` `severity:medium` `owner:vishal` · **Co-owners:** Adrika, Alok · **Refs:** v2.2 PRD-016, §10.1

**Description.** Re-verified 30 Nov: a product created without `origin` reads back as `India` (`registry/models.py` line 132); `currency` defaults to USD. A mandatory origin rule could see a false Pass. Certifications exist only in evidence text.

**Note (2 Dec).** v2.2 PRD field `origin_country` is required with the rule "India for pilot products", and the BNCS-approved M2/M3 dictionary (PRD-07) makes origin conditional with granularity to be defined. A silent default still hides "not entered". **11 Dec (CFG-12):** the stored code is `IN`, and existing free-text values are flagged, not mapped. Whether `IN` may be pre-filled visibly is part of D-27.

**Fix.** Migration making `origin` blank by default (set it explicitly at creation, or pre-fill India visibly if D-27 allows); agree the certificate representation with Adrika and Alok.

**Acceptance**
- [ ] Unknown origin is stored and shown as unknown; migration plus impact note.

---

### [Medium] NEW-04: Align category and other controlled values; add the Buyer Organisation entity

**Status:** Partly resolved in PRs #173, #178, #179 and #196. All forms, the API and the engine use the approved codes; older values are kept and flagged, never converted. The full journey with these codes passed on the Compose screens on 2 Jan ([audit](docs/governance/AUDIT_2027-01-02.md)), and Harish confirmed the codes on the screens ([2 Jan QA record](docs/qa/closure-2027-01-02.md)). **Remaining:** Harish's smoke check on the final commit.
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

**Done on 1 and 2 Jan (PR #216):** archived products left out of the counts, versions checked after a restore, and the [description of the demo data](docs/data/demo-data-summary.md) (DS-32).

**The `database/` folder is kept as a project record** of the database work (TD-14, changed on 25 Dec at Vishal's request). The application does not use it, its [README](database/README.md) says so, and CI still runs its buyer-requirement tests. Nothing needs to be removed.

**Done on 25 Dec:** seed rule code and history counts (PR #189); performance check, database diagram and history tests (PR #191).

**Done on 26 Dec:** certificate storage and category codes recorded; the dashboard and matching always pick the same latest review, also on a tie (PR #198).

**Done on 2 Jan:** approved PR #220 with migration `0009_product_declared_attributes`; PR #194 merged. Nothing else to do before 3 January, unless a check finds a defect.

---

## Alok Tiwari

AI Matching and Data Intelligence Engineer. Area: `backend/apps/matching/`, `backend/ai_matching/`, `docs/ai/`.

> **2 Jan (Aryan).** By 3 January: demonstrate the run records for Albert (NEW-50), and run the evaluation pack on the final commit (NEW-42). Confirm in PR #224 that the criteria rules equal the engine's (ISSUE-046).
>
> **31 Dec – 1 Jan (Alok).** Engine + integration parts of NEW-50 (PR #207), NEW-51 (PR #206), and NEW-40 (`matching/new-40-lab-validity`, contract `0.7.0`, rules `v2.2-rules-r7`) are implemented. NEW-34 and NEW-39 engine changes are already on `main` (PRs #185, #186). Remaining for C7: final evaluation pack rerun and handover (NEW-42).

### [High] NEW-54: Dictionary attributes are not built

**Status:** Partly resolved in PRs #212 (engine) and #220 (storage, API, forms; 2 Jan 2027). Everything is **switched off**: with `MATCHING_DICTIONARY_ENABLED=false` the API refuses the attributes, the forms hide them and results do not change. Harish tested it on 2 Jan with the switch off and, in scoped tests, on ([2 Jan QA record](docs/qa/closure-2027-01-02.md)). **Remaining:** Adrika checks the labels. Activation belongs to BNCS (APR-14).
**Labels:** `ai-matching` `M3` `M5` `M6` `severity:high` `owner:alok` · **Co-owners:** Vishal (storage), Abhishek (API), Priyanka (forms), Adrika (meaning) · **Tester:** Harish · **Refs:** APR-14, D-29, ISSUE-046, NEW-40, NEW-51, [record](docs/governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) §1 and §2, [NEW-32 pack](docs/source-documents/NEW32_APR14_Attribute_Dictionary_v0.9.2_DRAFT.pdf) §6

**Description.** BNCS conditionally approved dictionary v0.9.2 on 31 December. The four non-grade attributes and their controls may be built: `spec.product_form`, `spec.moisture_content`, `spec.extraneous_matter`, `spec.packaging_type`. While they are off, every specification stays Unknown and no live result can be *Eligible*.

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

**Status:** Partly resolved in PR #218 (merged 2 Jan 2027). The pack describes contract `0.8.0` and rules `v2.2-rules-r8`. **Remaining:** the run on the final commit and Harish's check. Cases P-01 and P-02 need the active dictionary (BNCS, APR-14).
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

**Also co-owner of:** NEW-50 (demonstration), NEW-32 (dictionary).
- ISSUE-046, Alok's part (2026-12-03, PR #116; updated 2026-12-11): the engine's configured-criterion vocabulary is documented in `docs/ai/MATCHING_CONTRACT.md` §6 and now follows CFG-03, CFG-07, CFG-08, CFG-09, CFG-10 and CFG-12; the engine rejects unknown keys, operators, non-day lead times, non-monthly capacity, price criteria without basis or price unit, and mandatory export or language criteria with 422. The CFG-06/CFG-11 attribute dictionary is a proposal with Adrika (`docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md`, not approved). The shared schema, API validation and UI remain with Adrika, Abhishek, Priyanka and Aryan.
- NEW-19, Alok's part: **Resolved in the formatting-only PR from `chore/new-19-ruff-format` (2026-12-17)**, raised after PR #140 merged (AGENTS §G). Ruff 0.17.7, default settings (the repository has no Ruff configuration), from `backend/`:
  - `ruff format ai_matching apps/matching` → 36 files reformatted, 18 unchanged; no logic change, line endings kept.
  - `ruff format --check ai_matching apps/matching` → 54 files already formatted; `ruff check ai_matching apps/matching` → All checks passed.
  - Tests unchanged before and after: `pytest ai_matching/tests` → 158 passed; `pytest --ds=config.settings apps/matching apps/accounts/tests/test_security_posture.py` → 177 passed; `pytest --ds=config.settings apps` → 295 passed (SQLite, `REQUIRE_ENGINE_TESTS=1`).
  - The rest of NEW-19 (the other backend apps and the `Django>=5.2,<5.3` pin) stays with Abhishek.
  - **Re-checked 2026-12-22** on `main` at `6f81990` (Ruff 0.17.8): `ruff check` on Alok's matching code (`ai_matching`, `apps/matching/services`, `schemas`, `integrations`) → All checks passed. `ruff format --check ai_matching apps/matching` → 6 files would be reformatted: one is Alok's (`apps/matching/tests/test_services.py`, one line added with the `price_unit` change), the other five are Vishal's (`models.py`, `migrations/0001_initial.py`, `migrations/0002_matchdisposition.py`, `management/commands/seed_demo.py`, `tests/test_persistence.py`, which also carry the 17 lint findings). Alok's line goes in a separate formatting-only PR (AGENTS §G).
  - **2026-12-24, formatting-only PR from `chore/alok-test-services-format`:** `ruff format apps/matching/tests/test_services.py` → 1 file reformatted (one call wrapped, no logic change); `ruff format --check` and `ruff check` on the file → passed; `pytest --ds=config.settings apps/matching/tests/test_services.py` → 14 passed. Alok's part of NEW-19 is complete again; the other five files are Vishal's.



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

**Done on 1 Jan (PR #217, [QA record](docs/qa/closure-2027-01-01.md)):** full regression, the new checks of 30 December, restore, and a scripted demonstration for both products. It found the preference defect NEW-55.

**Done on 2 Jan (PR #223, [2 Jan QA record](docs/qa/closure-2027-01-02.md)):** full regression on the merge of PR #220; retests of NEW-54 to NEW-58, NEW-04 and ISSUE-030; demo data confirmed; restore and both scripted demonstrations. It found the gap in ISSUE-046.

**To do now, by 3 January:**
- Retest ISSUE-046 after PR #224 is merged.
- Walk through the [runbook](docs/governance/demo-runbook.md) by hand on Compose, once for cumin seeds and once for black pepper.
- Run the full regression on the final commit, and UAT with Adrika. Albert records the BNCS UAT findings separately. Report failed and unexecuted tests as they are.

---

## Closed log

Resolved issues, newest first. Each was re-verified on the date shown.

| ID | Owner | Issue | Resolved in | Verified |
|---|---|---|---|---|
| NEW-55 | Priyanka | "Met 0 of 0 Preferences" was shown for candidates that are not Eligible (found by Harish, [1 Jan record](docs/qa/closure-2027-01-01.md)) | PR #220 | 2 Jan: shown only for Eligible; checked in Vitest and on the Compose screens. Retested by Harish on 2 Jan ([2 Jan QA record](docs/qa/closure-2027-01-02.md)) |
| NEW-56 | Priyanka | Screens: main buttons missing because of letter case, no editing, no input for price unit, test date and lot, parts of IDs instead of names, form rules different from the server | PR #220 | 2 Jan: `record-screens.test.tsx` and `e2e/seeded/journey.spec.ts` pass, also on Compose ([2 Jan audit](docs/governance/AUDIT_2027-01-02.md)) |
| NEW-57 | Priyanka | The Documents and readiness pages showed invented sample records as if they were stored | PR #220 | 2 Jan: both show only records from the API, or an error. Tests pass |
| NEW-58 | Priyanka | The report export stopped at the first `#`, and a cell could start a spreadsheet formula | PR #220 | 2 Jan: read in the code and tested in the browser |
| NEW-35 | Abhishek, Vishal | Dashboard readiness counted every review and archived products | PRs #182, #189, #193, #211, #216 | 1 Jan by Harish; 2 Jan: the history section shown with real data on Compose ([2 Jan audit](docs/governance/AUDIT_2027-01-02.md)) |
| NEW-39 | Abhishek, Alok | A confirmed evidence failure reached too many requirements | PRs #178, #182, #185, #214 | 1 Jan by Harish: one requirement and one lot. Ajendra's retest passed on 25 Dec |
| NEW-40 | Vishal, Alok, Abhishek | The 90-day and lot rule for laboratory reports was missing | PRs #204, #210, #214, #215; form in #220 | 1 Jan by Harish: engine, API and readiness, days 0, 90 and 91. 2 Jan: test date and lot entered on the screens. Which attributes need a report is for BNCS (APR-14) |
| NEW-44 | Abhishek | Ready for Matching was accepted with CR-05 blank | PR #202 | 1 Jan by Harish ([1 Jan record](docs/qa/closure-2027-01-01.md)); 2 Jan on Compose |
| NEW-46 | Abhishek | An edit that broke the Ready gate was refused | PR #202 | 1 Jan by Harish: saved as Draft, earlier version kept |
| NEW-51 | Alok | The product-type rule had no reason codes | PRs #206, #209, #214 | 1 Jan by Harish: engine, storage and API. 2 Jan: `PRODUCT_TYPE_MISMATCH` returned on Compose |
| NEW-52 | Abhishek | A match could be accepted on old data | PR #211 | 1 Jan by Harish, with a fixture. A live Accept needs an Eligible result (APR-14) |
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
