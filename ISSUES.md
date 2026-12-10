# InChi Pilot Gateway — Open Issues by Member

| | |
|---|---|
| **Re-verified on** | **8 December 2026 (start of Week 7)**, on branch `governance/week6-bncs-matching-decisions` from `origin/main` at `4a6bd9c` (after PRs #113, #116 and #118 merged on 8 Dec), and against the BNCS matching decisions recorded the same day ([record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)). Previously: 30 November 2026 (start of Week 6), on branch `governance/week5-audit-and-bncs-decisions` from `origin/main` at `61d99ae` (merge of PR #109). **Updated 2 December 2026** after merging `origin/main` at `d841195` (PR #110: dashboard and audit read APIs, OpenAPI regenerated) and the PR #111 review: ISSUE-018 closed, NEW-23 to NEW-27 added, ISSUE-005 note corrected. Later on 2 December: the three BNCS-approved field dictionaries (`.xlsx`) added to `docs/source-documents/`; ISSUE-021 partly resolved; D-27, DS-23 and DS-24 raised. |
| **Maintained by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1). Re-verified at least weekly. |
| **How verified** | **8 Dec re-run (SQLite, Python 3.14 local):** `pytest --ds=config.settings apps` → 238 passed, 1 skipped (readiness and demand now collected); `pytest ai_matching` → 164 passed, 2 skipped; `makemigrations --check --dry-run` → no changes; `ruff check .` → 149 errors; `ruff format --check .` → 95 files to reformat (Ruff 0.17.5). Frontend: `vitest run` → 64 passed (7 files); `npm run typecheck` and `npm run lint` → no output (clean). Source checks: frontend search for "Verified", percentages, "semantic" and "weighted"; the 18 CR questions served by `criteria/` compared word for word with Adrika's PR #111 workbook (18 of 18 match); engine rule outcomes read in `ai_matching/services/eligibility.py`. **Not run:** Docker Compose, PostgreSQL-only behaviour, Playwright, CI on this branch. **Earlier runs:** Backend: `pytest --ds=config.settings apps` (SQLite) → 114 passed, 1 skipped; `pytest apps/readiness/tests.py apps/demand/tests.py` → 16 passed; `ai_matching` tests → 148 passed, 2 skipped; `ruff check .` → 138 errors; `ruff format --check .` → 86 files to reformat; `makemigrations --check` → no changes; `manage.py spectacular` compared with `docs/api/openapi.yaml`. Frontend: `npm run typecheck` → clean, `npm run lint` → clean, `vitest run` → 42 passed. Plus 16 scratch reproduction tests (Django test client, outside the repository) and source reading. **2 Dec re-run:** `pytest --ds=config.settings apps` → 137 passed, 6 skipped; readiness and demand `tests.py` → 16 passed; `apps/dashboard/tests apps/audit/tests` → 28 passed; `ai_matching` → 148 passed, 2 skipped; `ruff check .` → 146 errors, `ruff format --check .` → 93 files (Ruff 0.17.5); fresh `manage.py spectacular` matches `docs/api/openapi.yaml`; frontend lint and typecheck clean, 42 tests passed; 4 scratch reproductions for NEW-24 to NEW-27 (deleted after the run). **Not run:** the Docker Compose stack, PostgreSQL-only behaviour (audit trigger) and the Playwright E2E suite (Docker unavailable). |
| **Severity** | Build manual §9: **Critical** must close before acceptance. **High** must close or have an approved, documented workaround. **Medium/Low** stay visible. |
| **Governing baseline** | [Baseline v2.2](docs/source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) for readiness, matching, disposition and permissions, plus BNCS decisions D-01, D-02, D-19, D-21 and D-26 (recorded 30 Nov 2026) and D-04, D-05, D-21, D-26 and D-28 (recorded 8 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)); [decision register](docs/governance/REGISTERS.md#11-business-decisions). |
| **GitHub Issues tab** | Not read for this audit. Fixes were traced through merged PRs (#83–#87, #101, #104 via #109; #110; #113, #116, #118) and confirmed against the code. Open PRs #108 (Ajendra), #121 (Harish) and #123 (Vishal) are noted on their issues but not counted as fixes. Close any GitHub issue whose entry below is in the [closed log](#closed-log). |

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
| [Ajendra Nath Tripathi](#ajendra-nath-tripathi) | ISSUE-019 (Medium), ISSUE-020, NEW-06 (Low): fixes proposed in open PR #108 |
| [Adrika T Kumar](#adrika-t-kumar) | ISSUE-021, ISSUE-046, NEW-15 (Medium) |
| [Priyanka Singh](#priyanka-singh) | NEW-02 (High, partly resolved), ISSUE-022/023, ISSUE-024, ISSUE-043, NEW-16 (Medium), NEW-17, ISSUE-028 (Low) |
| [Abhishek Kumar](#abhishek-kumar) | ISSUE-044, NEW-05 (Medium, blocked), ISSUE-016, ISSUE-017, NEW-19 (Low) |
| [Vishal Chauhan](#vishal-chauhan) | ISSUE-042 (High), ISSUE-008, ISSUE-029, ISSUE-030, NEW-04 (Medium, categories now unblocked), ISSUE-031, ISSUE-032 (Low) |
| [Alok Tiwari](#alok-tiwari) | **NEW-28 (High, new 8 Dec)**, **NEW-29 (Medium, new 8 Dec)**, ISSUE-048 (Medium) |
| [Harish Pal](#harish-pal) | ISSUE-045 (Medium), ISSUE-038, NEW-22 (Low): fixes proposed in open PR #121 |

No Critical issue is open. NEW-05 is blocked on D-22; the non-category part of NEW-04 is blocked on D-27, then D-23. **Closed in this re-audit (8 Dec):** 17 issues, fixed by PRs #113, #116 and #118 (see the [closed log](#closed-log)). **New:** NEW-28 and NEW-29 from the BNCS matching decisions of 8 Dec 2026.
---

## Aryan Ghai

Technical Project Coordinator, Product Operations and Integration Governance. Area: `docs/governance/`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `ISSUES.md`, the weekly-report process, ARCHITECTURE §9–§10 records.

### [High] NEW-03: Record the remaining BNCS decisions and the Gate outcomes

**Status:** Partly resolved (8 Dec 2026, Week 7 re-audit): BNCS matching decisions recorded (D-04 refined, D-05 confirmed, D-21 and D-26 reconfirmed, D-28 decided, D-11 closed; [record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)); D-29 opened. Earlier: D-01, D-02, D-19, D-21 and D-26 recorded on 30 Nov.
**Labels:** `governance` `severity:high` `owner:aryan` · **Refs:** [REGISTERS §1.3](docs/governance/REGISTERS.md#13-pending-decisions--escalation-list), [§7](docs/governance/REGISTERS.md#7-gate-register)

**Description.** Still open on 8 Dec:
- **D-22** (roles), **D-23** (controlled values other than category, and Buyer Organisation), **D-24** (is M8 in scope?) and **D-25** (approver of record, CRQ process). All were due 23–25 Nov. BNCS said on 8 Dec that D-25 and the Product Authority structure still need clarification.
- **D-29** (new, 8 Dec): BNCS requires the category-specific technical attributes and candidate-inclusion rules to come from approved BNCS configuration, which has not been supplied.
- **Gate 3 feature freeze** (4 Dec): not declared. The decisions it depends on (D-22, D-23, D-24, D-27) were sent to BNCS and are awaited.
- **D-27** (new, 2 Dec): the three field dictionaries are recorded as BNCS-approved on the coordinator's statement, but the **approval date and approver name are not yet recorded**, and BNCS must say whether v2.2 or the dictionary governs each DS-23 conflict.
- **Gate 2** (20 Nov) outcome, approver and conditions are not recorded. Gate 1 has no signed record.
- Gate 1 and Gate 2 records are still missing.

**Fix.** Escalate D-22 to D-25 to BNCS now. Record each outcome with approver and date in REGISTERS.md, MVP_FEATURES §12 and ARCHITECTURE §9/§10. Raise a `CRQ-###` wherever BNCS keeps current behaviour. Add Gate 1 and Gate 2 records.

**Acceptance**
- [x] D-01, D-02, D-19, D-21, D-26 recorded with approver and date.
- [ ] D-22, D-23, D-24 and D-25 recorded with approver and date.
- [x] Three BNCS-approved field dictionaries added to `docs/source-documents/` and indexed (2 Dec 2026, PR #111).
- [ ] Field-dictionary approval date and approver added; D-27 decided with approver and date.
- [x] BNCS matching decisions of 8 Dec recorded with a verbatim record and code verification (D-04, D-05, D-21, D-26, D-28, D-11).
- [x] Adrika's D-27 recommendation workbook added to `docs/source-documents/` and indexed (8 Dec 2026).
- [ ] D-29 configuration received and recorded.
- [ ] Gate 1 and Gate 2 records exist in `docs/governance/`.
- [ ] Feature-freeze decision pack published for Gate 3, and the freeze recorded with approver and date.

---

### [Low] NEW-08: Missing or non-template weekly reports

**Status:** Open (Adrika Weeks 1–4, Harish Week 4 and Vishal Week 4 now filed)
**Labels:** `governance` `weekly-report` `severity:low` `owner:aryan`

**Description.** Re-checked 8 Dec against `docs/daily-reports/` on `main` (Week 6 reports were due Mon 7 Dec):
- **Week 5 (23–27 Nov) missing:** Abhishek, Adrika, Ajendra, Harish, Priyanka, Vishal. Filed: Alok, Aryan.
- **Week 6 (30 Nov–4 Dec) missing:** everyone except Aryan (filed late in this re-audit). Open PRs carry some: #108 (Ajendra, Week 6), #123 (Vishal, Weeks 5–6); not counted until merged.
- **Ajendra:** Weeks 3 and 4 also missing. **Priyanka:** Weeks 1–4 exist but not in the weekly template (`## Week N - dates` with the six headings); no Week 5 or 6.

**Fix.** Remind each member in the team channel. Only that member writes their report (late ones carry `_Recorded late on YYYY-MM-DD._`). List any still missing at the next weekly check in the BNCS weekly report.

**Acceptance**
- [ ] All Week 1–6 reports present in the template.

**Also co-owner of:** ISSUE-042 (record the decision on the `database/` project), ISSUE-046 (record the criteria contract as IF-04/IF-05).

---

## Ajendra Nath Tripathi

Cybersecurity and DevSecOps Engineer. Area: `docs/security/`, security jobs in `.github/workflows/`, `.gitignore`, security test cases.

### [Medium] ISSUE-019: Dependency scanning covers one manifest; `check --deploy` not run

**Status:** Resolved in PR #108 (2026-12-08). `security.yml` runs `pip-audit` over all six Python manifests, `npm audit` for `frontend/` and `e2e/`, and `manage.py check --deploy` with production-like values (`test_sec_32` passes). Local run on 8 Dec (`DEBUG=False`, secure cookies, generated key): no `W009`/`W012`/`W016`/`W018`; only `security.W004` (HSTS) and `security.W008` (SSL redirect) remain, tracked as SEC-17 in `docs/security/REMEDIATION_REGISTER.md` with acceptance requested from the mentor/BNCS. Not run locally: `pip-audit`/`npm audit` themselves (they run in CI on the PR).
**Labels:** `security` `ci` `severity:medium` `owner:ajendra` · **Refs:** AGENTS §C2, ARCHITECTURE §8

**Description**
- `security.yml` runs `pip-audit -r backend/requirements.txt` only. Not audited: `backend/requirements-dev.txt`, `database/requirements.txt`, `backend/ai_matching/requirements*.txt` and `e2e/package-lock.json`.
- No `manage.py check --deploy` step. With today's defaults (`DEBUG=True`, fallback `SECRET_KEY`, insecure cookies) it would report warnings (see ISSUE-041).

**Fix.** Loop pip-audit over every requirements file and add `npm audit` for `e2e/`; add `check --deploy` with production-like environment values. (Dependabot was removed by coordinator decision, TD-12, so these scans are the dependency control.)

**Acceptance**
- [x] The workflow audits every manifest.
- [x] `check --deploy` passes, or fails only with tracked findings.

---

### [Low] ISSUE-020: Security register out of date; one security-pack document is empty

**Status:** Resolved in PR #108 (2026-12-08). `REMEDIATION_REGISTER.md` synced with `main` at `4a6bd9c`: SEC-02 (TD-12, Dependabot removed), SEC-03, SEC-05 updated; AUD-01 (SEC-10) and AUD-15 (SEC-11) retest results recorded; ISSUE-011, 015, 017, 041, 044 retested on 8 Dec after PR #118 (owner tests `test_week6_fixes.py` and `apps/readiness/test_api.py` → 31 passed); NEW-06 tracked as SEC-07/F4. `SECURITY_HEADERS_AND_CONTAINER_REVIEW.md` written. `ACCESS_CONTROL_MATRIX.md` separates the v2.2 five-role target from the implemented three roles (D-22, NEW-05).
**Labels:** `security` `docs` `severity:low` `owner:ajendra`

**Description** (re-checked 30 Nov; register last changed 9 Nov)
- `REMEDIATION_REGISTER.md` still shows SEC-03 (login CSRF) as "In Progress" and SEC-05 (audit trigger) as "Pending"; both are in the code.
- SEC-02 still lists `.github/dependabot.yml`; it was removed on 23 Nov by coordinator decision (TD-12). Update the entry.
- No entries for AUD-01 / QA-004 and AUD-15, which were fixed on 29 Nov (PRs #83, #84). **Ajendra's retest of both is the formal closure evidence and is not yet recorded.**
- No entries for the open findings ISSUE-011, 015, 017, 041, 044, NEW-06.
- `SECURITY_HEADERS_AND_CONTAINER_REVIEW.md` is 0 bytes. `ACCESS_CONTROL_MATRIX.md` shows three roles (v2.2 has five; NEW-05).

**Fix.** Retest AUD-01 and AUD-15 and record the result; update SEC-02, SEC-03, SEC-05; add the open findings with severity, owner and status; write or remove the empty document.

**Acceptance**
- [x] AUD-01 and AUD-15 retest results recorded.
- [x] The register matches the code and this file.

---

### [Low] NEW-06: Login throttling (TD-04) not implemented

**Status:** Partly resolved in PR #108 (2026-12-08). Policy decided in `docs/security/LOGIN_THROTTLING_DECISION_TD04.md`: `LoginView`-only `FailedLoginRateThrottle`, 5 failed attempts/minute per hashed normalised email (`REMOTE_ADDR` fallback), `NUM_PROXIES=0`, HTTP 429 `throttled`. `test_sec_17`, `test_sec_20`, `test_sec_20b` pass. Remaining: Abhishek's sign-off on the backend files; a shared cache (`DatabaseCache`) so the limit is not per Gunicorn worker (Abhishek, decision asked on PR #108); Aryan records TD-04 in ARCHITECTURE §9; Priyanka's 429 UI handling.
**Labels:** `security` `M1` `severity:low` `owner:ajendra` · **Co-owner:** Abhishek (implements) · **Refs:** TD-04

**Description.** Re-verified 30 Nov: 15 consecutive failed logins all returned **400**; none returned 429. `config/settings.py` has no `DEFAULT_THROTTLE_CLASSES` or rates.

**Fix.** Ajendra decides the policy (for example a DRF `ScopedRateThrottle` on login) and records it in ARCHITECTURE §9 (TD-04). Abhishek implements it.

**Acceptance**
- [x] Repeated failed logins return 429.
- [ ] Test added; TD-04 updated. (Tests added; the ARCHITECTURE §9 TD-04 record is still Open — Aryan.)

**Also co-owner of:** ISSUE-048 (D-11 review, engine service auth), NEW-05 (access matrix), ISSUE-044 (gitleaks rule). **Reviewer of:** ISSUE-011, 015, 017, 041, NEW-25 (audit) and NEW-27 (policy change), all merged in PR #118 on 8 Dec without your recorded review; ISSUE-022/023, 024, 028 (CSP added in PR #113, awaiting your review); NEW-29 (removal of the unapproved semantic module); confirm the PR #110 audit-history role scoping in `policy.py` (`AUDIT_FULL_VISIBILITY_ROLES`).

---

## Adrika T Kumar

Product UX and Commercial Workflow Analyst. Area: `docs/product/` and the requirement content of `docs/MVP_FEATURES.md`.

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

**Status:** Open. Alok's part done in PR #116 (engine vocabulary in `docs/ai/MATCHING_CONTRACT.md` §6; unknown keys or operators → 422). **8 Dec:** the attribute keys inside the vocabulary must come from BNCS configuration (D-29); do not define them.
**Labels:** `integration` `M5` `M6` `severity:medium` `owner:adrika` · **Co-owners:** Abhishek (validation), Priyanka (UI), Alok (engine contract), Aryan (interface register) · **Refs:** v2.2 REQ-014, REQ-015, §9.2

**Description.** The requirements UI saves criteria as free text. Re-verified 30 Nov: the API accepts `mandatory_criteria=[{"anything": "goes"}, 42, "free"]` and `priority_weights={"x": 999}` with **201**. The engine evaluates only structured criteria. Buyer-entered weights contradict v2.2 (no hidden weights; D-05, D-21).

**Fix**
- **Adrika:** define the criteria vocabulary from v2.2 §9.2.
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
- Category references must use the final five categories from your BNCS-approved [product shortlist](docs/source-documents/InChi_India_China_Product_Shortlist_Research_Report.pdf) (D-02), not the v2.2 §5.1 codes.

- **BNCS, 8 Dec 2026** ([record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)): a confirmed failure is recorded **only by an authorised Reviewer** with a reason and audit event; partial specifications are Unknown; eligible results are in **neutral deterministic order** with no ranking by preference count; semantic similarity is **not approved** (so the v2.2 §3 *Could* drops out of the criteria). M6-AC1 ("never ranked as eligible ... whatever its preference or semantic score") and M7 need the Reviewer confirm-failure step.
- **CR-05 gate question** (moved here from NEW-23, closed 8 Dec): v2.2 §6 marks CR-05 Required but §6.1 does not list it in the submission gate. The code follows §6.1. Confirm, or ask BNCS if it changes the gate.

**Fix.** Rewrite M6-AC1, M6-AC3, M6-AC6, M7, M11-AC8 and §7 to v2.2 §9 as clarified on 8 Dec (Pass / Unknown / Fail, Reviewer-confirmed failure, Met X of Y, neutral order, rules version, `Failed` run per D-26), using the D-02 categories in examples. Draft the wording for NEW-28 (how an engine-detected mismatch is shown before a Reviewer confirms it) by Tue 9 Dec.

**Acceptance**
- [ ] No acceptance criterion requires weights, semantic scoring or a fallback engine.
- [ ] Requirement examples use the five D-02 categories.
- [ ] M6/M7 criteria state that only a Reviewer records a confirmed failure, and that eligible results have a neutral order.
- [ ] NEW-28 wording agreed with Alok, Abhishek and Priyanka; sent to BNCS if it changes v2.2 §9.3 labels.

---

## Priyanka Singh

Frontend Web and Client-Side Integration Engineer. Area: `frontend/`.

### [High] NEW-02: UI shows "Verified" labels and percentage scores that v2.2 forbids

**Status:** Resolved in PR #126 (2026-12-09). Vitest safeguard assertions added in `frontend/src/app/(workspace)/requirements/safeguards.test.ts`.
**Labels:** `frontend` `v2.2` `severity:high` `owner:priyanka` · **Reviewers:** Adrika, Ajendra · **Refs:** AUD-03, AUD-04, v2.2 §3.1, §7.1, §9.4, CR-16, AC-09

**Description** (re-checked 30 Nov)
- `documents/page.tsx`: labels a record **"Verified"** whenever its supplier is `Complete`; shows a "Verified Compliance" count and a "Verified" filter.
- `dashboard/page.tsx`: renders `average_readiness` as a **percentage**, `"{score}% Match"` bars, and the copy "verified Chinese demand".
- `products/page.tsx`: a "Mandarin Translation Verified" card. v2.2 CR-16 allows only Not Available / Draft / Human Reviewed.

**Fix.** Use v2.2 evidence-condition labels (for example "Document Received (Unverified)"); remove readiness percentages and match-score bars (show SCR-01 counts when the API exists); use the CR-16 values; don't rely on colour alone (AC-24).

**Acceptance**
- [x] No "Verified" badge, readiness percentage or match percentage anywhere in the UI (search of `frontend/src`, 8 Dec).
- [x] Vitest assertions added.

---

### [Medium] ISSUE-022/023: "Demo session" fallback still fakes a logged-in workspace

**Status:** Resolved in PR #126 (2026-12-09). Removed `FALLBACK_DEMO_USER`, `NEXT_PUBLIC_DEMO_MODE` and `sessionid=demo-session` cookie checks from `(workspace)/layout.tsx`; failed `/auth/me/` checks redirect to `/login`.
**Labels:** `security` `frontend` `M1` `severity:medium` `owner:priyanka` · **Reviewer:** Ajendra · **Refs:** ARCHITECTURE §7, TD-10

**Description.** `(workspace)/layout.tsx` still returns the hard-coded `FALLBACK_DEMO_USER` when `/auth/me/` fails and either `NEXT_PUBLIC_DEMO_MODE=true` or a `sessionid=demo-session` cookie is present. The backend still rejects data calls, but the UI renders a convincing fake session and hides outages.

**Fix.** Remove `FALLBACK_DEMO_USER`, the demo-cookie checks and `NEXT_PUBLIC_DEMO_MODE`. Show an error or retry state for non-401 failures of `/auth/me/`.

**Acceptance**
- [x] With the backend down, `/dashboard` shows an error or the login page, never a workspace.
- [x] No hard-coded user remains in `src/`.

---

### [Medium] ISSUE-024: Unvalidated `next` parameter after login

**Status:** Resolved in PR #126 (2026-12-09). Added `sanitizeNextUrl` (`^/(?![/\\])`) in `frontend/src/lib/auth/redirect.ts`, wired into `login/page.tsx`, with unit tests in `redirect.test.ts`.
**Labels:** `security` `frontend` `M1` `severity:medium` `owner:priyanka` · **Reviewer:** Ajendra

**Description.** `login/page.tsx` line 21 reads `searchParams.get("next") || "/dashboard"` and passes it to `router.push` without validation.

**Fix.** Accept only values matching `^/(?!/)`; otherwise use `/dashboard`.

**Acceptance**
- [x] `/login?next=https://example.org` lands on `/dashboard`.
- [x] Unit test for the sanitiser.

---

### [Medium] ISSUE-043: List pages silently hide records beyond the first 25

**Status:** Partly resolved in PR #126 (2026-12-09) — added `fetchAllPages` (`frontend/src/lib/api/client.ts`) and wired it across Suppliers, Products and Requirements (with unit tests in `client.test.ts`); Harish's E2E test pending.
**Labels:** `frontend` `api` `M2` `M3` `severity:medium` `owner:priyanka` · **Co-owner:** Abhishek (page size) · **Tester:** Harish

**Description.** Re-verified 30 Nov: with 30 suppliers, `GET /api/v1/suppliers/` returns `count=30` and 25 results. The suppliers, products and requirements pages read only page 1.

**Fix.** Pagination controls (Priyanka), or a list page size that covers the seed, for example 100 (Abhishek), with a test (Harish).

**Acceptance**
- [ ] Every seeded record is reachable in each list.

---

### [Medium] NEW-16: Requirements page reports success when the server did not save

**Status:** Resolved in PR #126 (2026-12-09). Removed `localRequirements` 404 fallback in `requirements/page.tsx`; failed saves show errors, transitions use `POST {id}/mark-ready/` and `POST {id}/close/`, and Vitest assertions are added in `requirements/safeguards.test.ts`.
**Labels:** `frontend` `M5` `severity:medium` `owner:priyanka` · **Refs:** AGENTS §C4 DoD ("success only after the server confirms"), ARCHITECTURE §7, ISSUE-007

**Description.** In `requirements/page.tsx`, when create or update returns **404**, the page stores the record in component state (`localRequirements`) and shows "Requirement saved successfully in your active workspace session" / "Status updated successfully". Nothing reached the backend, and the record disappears on reload. Status changes are also sent as a plain `PATCH requirement_status`, not through the `mark-ready` and `close` actions.

**Fix.** Remove the local fallback; show an error on every failed save. Use `POST {id}/mark-ready/` and `POST {id}/close/` for transitions.

**Acceptance**
- [x] A failed save never shows a success message or a client-only record.
- [x] Transitions use the action endpoints; Vitest test added.

---

### [Low] NEW-17: Matching and requirement copy still describe weighted and semantic scoring

**Status:** Resolved in PR #126 (2026-12-09). Updated remaining preference copy in `requirements/page.tsx` (create form and detail view) to `Met X of Y` without weights or ranking, with Vitest assertions in `requirements/safeguards.test.ts`.
**Labels:** `frontend` `M6` `v2.2` `severity:low` `owner:priyanka` · **Refs:** D-21

**Description.** `matching/page.tsx` says "weighted scoring, and bounded semantic similarity signals"; `requirements/page.tsx` (line ~1175) says preferences are used "to compute weighted similarity and fit ranking". Under D-21 the MVP shows Pass / Unknown / Fail and "Met X of Y" with no weights.

**Fix.** Align the copy with v2.2 §9.4. Run `npm run generate-types`: `docs/api/openapi.yaml` was regenerated in PR #110 (ISSUE-018 closed), but `src/lib/api/schema.d.ts` still holds the old schema (`average_readiness` on 2 Dec).

**Acceptance**
- [x] No UI copy promises weights, scores or semantic matching.

---

### [Low] ISSUE-028: Content-Security-Policy header needs security review

**Status:** Partly resolved in PR #113 (2026-12-08): `next.config.ts` sets a Content-Security-Policy (`script-src 'self' 'unsafe-inline'`, plus `'unsafe-eval'` outside production), `Cross-Origin-Opener-Policy` and `X-DNS-Prefetch-Control`. Remaining: Ajendra's review and a console check on the main pages (not run: no browser session).
**Labels:** `security` `frontend` `severity:low` `owner:priyanka` · **Reviewer:** Ajendra

**Description.** `next.config.ts` sets four security headers but no CSP. ARCHITECTURE §7 requires one in Week 6.

**Acceptance**
- [ ] CSP added and reviewed by Ajendra; no console CSP errors on the main pages.

**Also co-owner of:** ISSUE-046 (structured criteria inputs), NEW-28 (show an engine-detected mismatch as awaiting Reviewer confirmation, and the Reviewer confirm-failure control). The `/matching` and `/opportunities` screens (PR #113) call endpoints that do not exist yet; agree the shapes in `types.ts` with Abhishek and Alok (DEP-06, IF-08). Disposition labels in `types.ts` (`Accept for Follow-up` etc.) should be the v2.2 codes `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION`, `REJECT` (D-06) when the API arrives.

---

## Abhishek Kumar

Application Backend and Access-Control Engineer. Area: `backend/config/`, serializers, views, permissions, services and URLs, `docs/api/openapi.yaml`, `requirements*.txt`, `.env.example`, `backend/README.md`.

### [Medium] ISSUE-044: Example passwords still published in `backend/README.md`

**Status:** Partly resolved in PR #118 (2026-12-08). Re-checked 8 Dec: `git grep -n "Pass123!" -- ':!*/tests/*'` matches only this issue's own text in ISSUES.md. Remaining: Ajendra's gitleaks rule (held in PR #108).
**Labels:** `security` `docs` `severity:medium` `owner:abhishek` · **Co-owner:** Ajendra (gitleaks rule) · **Refs:** AGENTS §B rule 7

**Description.** `backend/README.md` lines 119–128 give fixed passwords (`AdminPass123!`, `AnalystPass123!`) as "seeded credentials" and use them in commands. An environment set up from the README is reachable with publicly known passwords.

**Fix.** Replace them with placeholders (`INITIAL_ADMIN_PASSWORD=<your password>`). Ajendra adds a gitleaks rule for the literals.

**Acceptance**
- [ ] `git grep -n "Pass123!" -- ':!*/tests/*'` returns nothing.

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

**Also co-owner of:** ISSUE-043 (page size), ISSUE-046 (criteria validation), NEW-06 (throttle implementation; review the application-layer changes in Ajendra's PR #108), ISSUE-042 (schema choice), ISSUE-048 (service auth), NEW-28 (Reviewer confirm-failure action, permission, reason and audit event). **Week 7 build (not an issue, tracked in [INTEGRATION_PLAN §5](docs/governance/INTEGRATION_PLAN.md#5-week-7-integration-sequence-8-dec-2026)):** match-run API with D-26 failure handling and authorised retry, disposition API, agreement of engine contract `0.3.0-proposed` and of the PR #113 request shapes.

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

**Fix.** Add `seed_demo` to `backend/` meeting v2.2 §3.2 (≥3 suppliers × 2 products, 3 requirements, 6 runs, at least one Eligible, one Information Required, one Not Eligible, one expired document, one discrepancy; one user per role with `DEMO_USER_PASSWORD`). Use the final categories and product names from the BNCS-approved [shortlist](docs/source-documents/InChi_India_China_Product_Shortlist_Research_Report.pdf) (D-02). All data stays synthetic.

**Acceptance**
- [ ] `python manage.py seed_demo` runs on an empty database and is idempotent; documented in IMPLEMENTATION.md.

---

### [Medium] ISSUE-030: Product origin defaults to "India"; no certifications field

**Status:** Open
**Labels:** `database` `M3` `severity:medium` `owner:vishal` · **Co-owners:** Adrika, Alok · **Refs:** v2.2 PRD-016, §10.1

**Description.** Re-verified 30 Nov: a product created without `origin` reads back as `India` (`registry/models.py` line 132); `currency` defaults to USD. A mandatory origin rule could see a false Pass. Certifications exist only in evidence text.

**Note (2 Dec).** v2.2 PRD field `origin_country` is required with the rule "India for pilot products", and the BNCS-approved M2/M3 dictionary (PRD-07) makes origin conditional with granularity to be defined. A silent default still hides "not entered"; whether India may be pre-filled is part of D-27.

**Fix.** Migration making `origin` blank by default (set it explicitly at creation, or pre-fill India visibly if D-27 allows); agree the certificate representation with Adrika and Alok.

**Acceptance**
- [ ] Unknown origin is stored and shown as unknown; migration plus impact note.

---

### [Medium] NEW-04: Align category and other controlled values; add the Buyer Organisation entity

**Status:** Open for categories (D-02 decided). Blocked — D-27 then D-23 for the other code lists and Buyer Organisation.
**Labels:** `database` `v2.2` `severity:medium` `owner:vishal` · **Co-owners:** Abhishek (serializers), Alok (engine category rule), Priyanka (pickers) · **Refs:** D-02, CRQ-001, v2.2 §5.1, BYR-001–003, D-23

**Description**
- **Categories (decided, D-02):** the final list is the five shortlist categories: **Agriculture & Food, Minerals & Metals, Marine Products, Chemicals, Petroleum Products**. `demand.ProductCategory` has seven values (includes Textiles, Engineering Goods, Electronic Goods; no Petroleum Products), taken from the v1.4 buyer dictionary's seven *working* groups. That dictionary is now in `docs/source-documents/`; D-02 supersedes its categories, and its own Product Scope sheet marks them "pending finalisation". Update the model docstring that cites v1.4. `registry.Product.product_category` is free text. Matching rule 2 (category fit) needs one shared list.
- **Other code lists (D-23 open, D-27 first):** supplier types, units and capacity periods differ from v2.2 §5.1; Buyer Organisation is a name field, not an entity. The built values follow the BNCS-approved M2/M3 and v1.4 field dictionaries, so do not change them until D-27 says whether v2.2 or the dictionary governs (DS-23).

**Fix.** Now: one shared category choice list with the five D-02 values in `registry` and `demand` (new migration, data mapping for existing rows, impact note). After D-23: the remaining code lists and `BuyerOrganisation`.

**Acceptance**
- [ ] Registry, demand and engine share the five D-02 categories; migration plus impact note reviewed by Abhishek, Alok and Harish.
- [ ] Remaining code lists aligned after D-23.

---

### [Low] ISSUE-031: Seed criteria use `unknown_policy="exclude"` and inconsistent country codes

**Status:** Open
**Labels:** `database` `severity:low` `owner:vishal` · **Refs:** v2.2 §9.3

**Description.** `database/apps/demand/management/commands/seed_demo.py` (lines 205–206) sets `unknown_policy="exclude"` and compares `"IN"`, while the registry stores "India". Under v2.2 an unknown mandatory value means INFORMATION_REQUIRED.

**Acceptance**
- [ ] Seeded requirements demonstrate v2.2 unknown handling (moot if ISSUE-029 replaces this seed).

---

### [Low] ISSUE-032: Database integration and backup notes are stale

**Status:** Open
**Labels:** `docs` `severity:low` `owner:vishal`

**Description.** `database/docs/backend-integration-notes.md` refers to `database_backup_temp/` and `DB_PORT=5433`; `backup-recovery.md` and `test-evidence.md` also cite port 5433. The package is `database/` and Compose uses 5432.

**Acceptance**
- [ ] The notes work when followed literally.

**Also co-owner of:** NEW-05 (role migration), ISSUE-016 (evidence parent constraint), NEW-28 (store the Reviewer's confirmed-failure decision, reason and actor). **Week 7 build (DEP-04):** `MatchRun`/`MatchResult`/disposition models in `backend/` storing input version, rules version and error reference for D-26 (was a co-owner part of NEW-01, closed 8 Dec). Open PR #123 adds `database/` restore and index evidence (ISSUE-032).

---

## Alok Tiwari

AI Matching and Data Intelligence Engineer. Area: `backend/apps/matching/`, `backend/ai_matching/`, `docs/ai/`.

> **Message from Aryan (BNCS decisions recorded 8 Dec 2026, [record](docs/governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)).** Thank you for #116: neutral ordering, no weights or scores, evidence gaps as Unknown and the D-26 error path all match what BNCS has now confirmed, and the old `/match` 503 tied to D-05 is gone (QA-008 closed). Two follow-ups come from the 8 Dec response: **NEW-28** (only an authorised Reviewer may record a confirmed failure) and **NEW-29** (semantic similarity is not approved). The category attributes and candidate-inclusion rules must come from BNCS configuration (D-29); please do not add attribute lists of your own.
>
> **Earlier message (30 Nov 2026).** **M6-AC5** must be read as prohibiting a *secondary* "rules-only fallback". It no longer says the MVP cannot use a rules-only engine: that wording conflicted with the approved Baseline v2.2 and has been corrected. Under **D-21** the MVP engine **is** the v2.2 deterministic rules engine. Under **D-26**, if the engine cannot complete deterministic rule evaluation, the run is `Failed`, the input and rules versions are preserved, an audit event with an error reference is recorded, a safe failure message is shown and an authorised retry is allowed. The engine must not produce an eligibility result, bypass a mandatory rule, invoke an alternative engine (semantic or otherwise), or record a disposition. NEW-01 and NEW-21 below are now unblocked.

### [High] NEW-28: The engine records confirmed failures itself; BNCS requires a Reviewer to confirm them

**Status:** Open (raised 8 Dec 2026)
**Labels:** `ai-matching` `M6` `M7` `v2.2` `severity:high` `owner:alok` · **Co-owners:** Abhishek (API, permission, audit), Vishal (storage), Priyanka (UI), Adrika (wording, M6/M7 criteria) · **Reviewer:** Ajendra (permission) · **Refs:** D-04 (8 Dec), v2.2 §9.3, §8.3, AC-19

**Description.** BNCS confirmed on 8 Dec 2026 that "a confirmed failure can only be recorded when an authorised Reviewer establishes an objective failure, with a mandatory reason and audit event". In `ai_matching/services/eligibility.py` the engine returns `CriterionOutcome.FAIL` for category, quantity/capacity, MOQ, lead time, commercial fit and configured attribute mismatches (lines 422, 442, 518, 542, 557, 572, 596), and the §9.3 logic then sets the candidate to **NOT_ELIGIBLE** with no Reviewer involved. There is no Reviewer action that confirms a failure. Partial specifications (Unknown) and evidence gaps (Information Required) already follow the decision.

**Fix.** Smallest change that keeps v2.2 §9.2 intact:
- **Adrika:** agree how an engine-detected mismatch is shown before confirmation (for example "Fail – Reviewer confirmation required") and whether that needs BNCS wording approval because it changes the §9.3 labels. Do not invent a new result label without that.
- **Alok:** keep the deterministic rule evaluation, but mark a data mismatch as *awaiting Reviewer confirmation* rather than a confirmed failure; the candidate is never ELIGIBLE while one is pending. Bump the rules version and the contract version; update the worked-example tests.
- **Abhishek:** a Reviewer-only action that confirms (or rejects) the failure with a mandatory reason, writing an audit event in the same transaction; policy entry marked UNAPPROVED until D-22.
- **Vishal:** store the confirmation, reason, actor and time against the run result.
- **Priyanka:** show the pending state and the Reviewer control.

**Acceptance**
- [ ] No candidate becomes NOT_ELIGIBLE without a recorded Reviewer confirmation, reason and audit event.
- [ ] A non-Reviewer gets 403 on the confirm action; a missing reason gets 400.
- [ ] Worked examples A–C still reproduce, with any changed labels approved.

---

### [Medium] NEW-29: Unapproved semantic-similarity module still ships with the engine

**Status:** Open (raised 8 Dec 2026)
**Labels:** `ai-matching` `security` `v2.2` `severity:medium` `owner:alok` · **Reviewer:** Ajendra · **Refs:** D-05, D-11, D-28 (8 Dec)

**Description.** BNCS stated on 8 Dec 2026 that "semantic similarity is not approved". `/match` does not use it, but the engine still contains `services/semantic_matcher.py`, `services/similarity.py`, the `providers/` embedding classes, `requirements-semantic.txt`, the `EMBEDDING_*` settings, `semantic_library_available` in `GET /health`, `test_embeddings.py` and `test_real_model.py`, and `docs/ai/` still describes semantic similarity as an optional v2.2 *Could*. The `.env.example` still lists `EMBEDDING_*` variables.

**Fix.** Remove the module, its settings, health fields, optional requirements file and tests, or, if you want to keep it for Phase 2, move it out of the deployed engine package and state in `docs/ai/` that it is not approved. Ajendra reviews. Do not add any other AI code; the only proposed experiment is draft Mandarin translation (D-28), which is not scheduled.

**Acceptance**
- [ ] The deployed engine has no embedding or similarity code path, setting or dependency.
- [ ] `docs/ai/` and `.env.example` say semantic similarity is not approved (D-28).

---

### [Medium] ISSUE-048: Unrecorded embedding model in committed defaults; no engine service auth

**Status:** Partly resolved in PR #116 (2026-12-08, merged). Done and re-verified 8 Dec: `.env.example` has `EMBEDDING_PROVIDER=none` and an empty `EMBEDDING_MODEL_NAME`; `/health` reports `semantic_required: false`. D-11 is now closed as not approved (BNCS, 8 Dec). Remaining: the engine service-auth decision (proposal in `docs/ai/MATCHING_CONTRACT.md` O-3; Ajendra and Abhishek decide, Aryan records it in ARCHITECTURE §9).
**Labels:** `ai-matching` `config` `security` `severity:medium` `owner:alok` · **Co-owners:** Ajendra, Abhishek · **Refs:** AUD-07, D-11, D-21

**Description.** Root `.env.example` still sets `EMBEDDING_PROVIDER=sentence_transformers` and `EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2` (lines 80–81), with the comment "semantic matching is mandatory". The `matching` image does not install the library. The engine accepts any caller on the Docker network.

**Fix.** Set `EMBEDDING_PROVIDER=none` and leave `EMBEDDING_MODEL_NAME` empty (not needed after D-21); fix the comment; make `/health` report whether the library is importable; Ajendra and Abhishek decide on a shared-secret header for engine calls (ARCHITECTURE §9).

**Acceptance**
- [x] No model name in committed defaults; `/health` reflects reality (8 Dec).
- [ ] Service-auth decision recorded.

---

**Also co-owner of:** ISSUE-046 (engine criteria contract), NEW-19 (7 Ruff errors in matching code).
- ISSUE-046, Alok's part (2026-12-03, PR #116): the engine's configured-criterion vocabulary is documented in `docs/ai/MATCHING_CONTRACT.md` §6, and the engine rejects unknown keys or operators with 422. The shared schema, API validation and UI remain with Adrika, Abhishek, Priyanka and Aryan.
- NEW-19, Alok's part (2026-12-03, PR #116): `ruff check ai_matching apps/matching` → All checks passed. `ruff format --check ai_matching apps/matching` still reports 42 files to reformat; that belongs in the separate formatting-only PR (§G).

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

**Also co-owner of:** ISSUE-045 now covers running the readiness and demand tests in CI (NEW-10 closed), NEW-28 (tests for Reviewer-confirmed failure), ISSUE-043 (no-hidden-records test), ISSUE-029 (seed verification).

---

## Closed log

Resolved issues, newest first. Each was re-verified on the date shown.

| ID | Owner | Issue | Resolved in | Verified |
|---|---|---|---|---|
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
