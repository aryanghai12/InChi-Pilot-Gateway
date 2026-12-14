# InChi Pilot Gateway — Open Issues by Member

| | |
|---|---|
| **Re-verified on** | 30 November 2026 (start of Week 6), on branch `governance/week5-audit-and-bncs-decisions` from `origin/main` at `61d99ae` (merge of PR #109). **Updated 2 December 2026** after merging `origin/main` at `d841195` (PR #110: dashboard and audit read APIs, OpenAPI regenerated) and the PR #111 review: ISSUE-018 closed, NEW-23 to NEW-27 added, ISSUE-005 note corrected. Later on 2 December: the three BNCS-approved field dictionaries (`.xlsx`) added to `docs/source-documents/`; ISSUE-021 partly resolved; D-27, DS-23 and DS-24 raised. |
| **Maintained by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1). Re-verified at least weekly. |
| **How verified** | Backend: `pytest --ds=config.settings apps` (SQLite) → 114 passed, 1 skipped; `pytest apps/readiness/tests.py apps/demand/tests.py` → 16 passed; `ai_matching` tests → 148 passed, 2 skipped; `ruff check .` → 138 errors; `ruff format --check .` → 86 files to reformat; `makemigrations --check` → no changes; `manage.py spectacular` compared with `docs/api/openapi.yaml`. Frontend: `npm run typecheck` → clean, `npm run lint` → clean, `vitest run` → 42 passed. Plus 16 scratch reproduction tests (Django test client, outside the repository) and source reading. **2 Dec re-run:** `pytest --ds=config.settings apps` → 137 passed, 6 skipped; readiness and demand `tests.py` → 16 passed; `apps/dashboard/tests apps/audit/tests` → 28 passed; `ai_matching` → 148 passed, 2 skipped; `ruff check .` → 146 errors, `ruff format --check .` → 93 files (Ruff 0.17.5); fresh `manage.py spectacular` matches `docs/api/openapi.yaml`; frontend lint and typecheck clean, 42 tests passed; 4 scratch reproductions for NEW-24 to NEW-27 (deleted after the run). **Not run:** the Docker Compose stack, PostgreSQL-only behaviour (audit trigger) and the Playwright E2E suite (Docker unavailable). |
| **Severity** | Build manual §9: **Critical** must close before acceptance. **High** must close or have an approved, documented workaround. **Medium/Low** stay visible. |
| **Governing baseline** | [Baseline v2.2](docs/source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) for readiness, matching, disposition and permissions, plus BNCS decisions D-01, D-02, D-19, D-21 and D-26 (recorded 30 Nov 2026, [decision register](docs/governance/REGISTERS.md#11-business-decisions)). |
| **GitHub Issues tab** | Not read for this audit. Fixes were traced through merged PRs (#83–#87, #101, #104 via #109) and confirmed against the code. Close any GitHub issue whose entry below is in the [closed log](#closed-log). |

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
| [Ajendra Nath Tripathi](#ajendra-nath-tripathi) | ISSUE-019 (Medium), ISSUE-020, NEW-06 (Low) |
| [Adrika T Kumar](#adrika-t-kumar) | ISSUE-021, ISSUE-046, NEW-15 (Medium) |
| [Priyanka Singh](#priyanka-singh) | NEW-02 (High), ISSUE-022/023, ISSUE-024, ISSUE-025, ISSUE-043, NEW-16 (Medium), NEW-07, NEW-17, ISSUE-028 (Low) |
| [Abhishek Kumar](#abhishek-kumar) | NEW-10 (High), NEW-23, NEW-24, NEW-25, NEW-27, ISSUE-006, ISSUE-007, ISSUE-009, ISSUE-010, ISSUE-011, ISSUE-041, ISSUE-044, NEW-05 (Medium, blocked), ISSUE-015, ISSUE-016, ISSUE-017, NEW-19, NEW-26 (Low) |
| [Vishal Chauhan](#vishal-chauhan) | ISSUE-042 (High), ISSUE-008, ISSUE-029, ISSUE-030, NEW-04 (Medium, categories now unblocked), ISSUE-031, ISSUE-032 (Low) |
| [Alok Tiwari](#alok-tiwari) | NEW-01 (High), ISSUE-048, NEW-21 (Medium) |
| [Harish Pal](#harish-pal) | ISSUE-045 (Medium), ISSUE-038, NEW-22 (Low) |

No Critical issue is open. NEW-05 is blocked on D-22; the non-category part of NEW-04 is blocked on D-27, then D-23.

---

## Aryan Ghai

Technical Project Coordinator, Product Operations and Integration Governance. Area: `docs/governance/`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `ISSUES.md`, the weekly-report process, ARCHITECTURE §9–§10 records.

### [High] NEW-03: Record the remaining BNCS decisions and the Gate outcomes

**Status:** Partly resolved (30 Nov 2026, governance re-audit): D-01, D-02, D-19, D-21 and D-26 recorded with approver (BNCS) and date; the product shortlist report added as the final category source.
**Labels:** `governance` `severity:high` `owner:aryan` · **Refs:** [REGISTERS §1.3](docs/governance/REGISTERS.md#13-pending-decisions--escalation-list), [§7](docs/governance/REGISTERS.md#7-gate-register)

**Description.** Still open on 30 Nov:
- **D-22** (roles), **D-23** (controlled values other than category, and Buyer Organisation), **D-24** (is M8 in scope?) and **D-25** (approver of record, CRQ process). All were due 23–25 Nov.
- **D-27** (new, 2 Dec): the three field dictionaries are recorded as BNCS-approved on the coordinator's statement, but the **approval date and approver name are not yet recorded**, and BNCS must say whether v2.2 or the dictionary governs each DS-23 conflict.
- **Gate 2** (20 Nov) outcome, approver and conditions are not recorded. Gate 1 has no signed record.
- Gate 3 is Fri 4 Dec: the feature-freeze decision pack is due.

**Fix.** Escalate D-22 to D-25 to BNCS now. Record each outcome with approver and date in REGISTERS.md, MVP_FEATURES §12 and ARCHITECTURE §9/§10. Raise a `CRQ-###` wherever BNCS keeps current behaviour. Add Gate 1 and Gate 2 records.

**Acceptance**
- [x] D-01, D-02, D-19, D-21, D-26 recorded with approver and date.
- [ ] D-22, D-23, D-24 and D-25 recorded with approver and date.
- [x] Three BNCS-approved field dictionaries added to `docs/source-documents/` and indexed (2 Dec 2026, PR #111).
- [ ] Field-dictionary approval date and approver added; D-27 decided with approver and date.
- [ ] Gate 1 and Gate 2 records exist in `docs/governance/`.
- [ ] Feature-freeze decision pack published for Gate 3.

---

### [Low] NEW-08: Missing or non-template weekly reports

**Status:** Open (Adrika Weeks 1–4, Harish Week 4 and Vishal Week 4 now filed)
**Labels:** `governance` `weekly-report` `severity:low` `owner:aryan`

**Description.** Checked 30 Nov against `docs/daily-reports/`:
- **Ajendra:** Weeks 3 and 4 missing.
- **Alok:** Weeks 1 and 3 missing; Week 2 is a daily entry, not the weekly template.
- **Priyanka:** Weeks 1–4 exist but not in the weekly template (`## Week N - dates` with the six headings).
- **Week 5 (23–27 Nov):** due today (next working day after the Friday review) for every member. Aryan's is filed in this audit.

**Fix.** Remind each member in the team channel. Only that member writes their report (late ones carry `_Recorded late on YYYY-MM-DD._`). List any still missing at the next weekly check in the BNCS weekly report.

**Acceptance**
- [ ] All Week 1–5 reports present in the template.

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

**Also co-owner of:** ISSUE-048 (D-11 review, engine service auth), NEW-05 (access matrix), ISSUE-044 (gitleaks rule). **Reviewer of:** ISSUE-011, 015, 017, 022/023, 024, 028, 041, NEW-07, NEW-25 (audit), NEW-27 (policy change); confirm the PR #110 audit-history role scoping in `policy.py` (`AUDIT_FULL_VISIBILITY_ROLES`).

---

## Adrika T Kumar

Product UX and Commercial Workflow Analyst. Area: `docs/product/` and the requirement content of `docs/MVP_FEATURES.md`.

### [Medium] ISSUE-021: Product artefacts missing from the repository

**Status:** Partly resolved (2 Dec 2026): the three BNCS-approved field dictionaries, including the "Buyer Requirement Field Dictionary v1.4" cited by `backend/apps/demand`, are now in `docs/source-documents/` (PR #111). Weekly reports for Weeks 1–4 filed (#88).
**Labels:** `docs` `product` `severity:medium` `owner:adrika` · **Refs:** AGENTS §C3, AUD-13, D-27, DS-23, DS-24

**Description.** The approved source workbooks are now in the repository, but they predate Baseline v2.2 and differ from it on the points in [DS-23](docs/governance/REGISTERS.md#8-source-discrepancy-register). Their open-decision IDs (`D-01`…, `BUY-D01`…) are local and collide with repository IDs (DS-24). `docs/product/` still does not exist: there is no working dictionary that maps the approved field IDs (SUP-01…, PRD-01…, BUY-001…) to v2.2 field IDs (SUP-001…, PRD-001…, BYR, REQ, ASM, EVD, MCH, DSP), no workflow state maps and no criteria drafts.

**Fix.** For D-27, prepare a one-page comparison for BNCS: each DS-23 item, the dictionary rule, the v2.2 rule, what is built and a recommendation. Then commit to `docs/product/`: a Markdown field dictionary that maps the approved dictionaries to v2.2 IDs, with conflicts marked "pending D-27"; the workflow state maps; the criteria vocabulary (ISSUE-046); and the v2.2 AC mapping for the MVP_FEATURES modules. Leave the source `.xlsx` files unedited.

**Acceptance**
- [x] Approved source dictionaries are in the repository (`docs/source-documents/`, 2 Dec 2026).
- [ ] D-27 comparison given to Aryan for BNCS.
- [ ] `docs/product/` exists with versioned artefacts linked from MVP_FEATURES.

---

### [Medium] ISSUE-046: Requirement criteria format not agreed (UI free text, API any JSON, engine structured)

**Status:** Open (now unblocked: D-21 fixes the engine as the v2.2 rules engine)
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

**Fix.** Rewrite M6-AC3, M6-AC6, M11-AC8 and §7 to v2.2 §9 (Pass / Unknown / Fail, Met X of Y, rules version, `Failed` run per D-26), using the D-02 categories in examples.

**Acceptance**
- [ ] No acceptance criterion requires weights, semantic scoring or a fallback engine.
- [ ] Requirement examples use the five D-02 categories.

---

## Priyanka Singh

Frontend Web and Client-Side Integration Engineer. Area: `frontend/`.

### [High] NEW-02: UI shows "Verified" labels and percentage scores that v2.2 forbids

**Status:** Open
**Labels:** `frontend` `v2.2` `severity:high` `owner:priyanka` · **Reviewers:** Adrika, Ajendra · **Refs:** AUD-03, AUD-04, v2.2 §3.1, §7.1, §9.4, CR-16, AC-09

**Description** (re-checked 30 Nov)
- `documents/page.tsx`: labels a record **"Verified"** whenever its supplier is `Complete`; shows a "Verified Compliance" count and a "Verified" filter.
- `dashboard/page.tsx`: renders `average_readiness` as a **percentage**, `"{score}% Match"` bars, and the copy "verified Chinese demand".
- `products/page.tsx`: a "Mandarin Translation Verified" card. v2.2 CR-16 allows only Not Available / Draft / Human Reviewed.

**Fix.** Use v2.2 evidence-condition labels (for example "Document Received (Unverified)"); remove readiness percentages and match-score bars (show SCR-01 counts when the API exists); use the CR-16 values; don't rely on colour alone (AC-24).

**Acceptance**
- [ ] No "Verified" badge, readiness percentage or match percentage anywhere in the UI.
- [ ] Vitest assertions added.

---

### [Medium] ISSUE-022/023: "Demo session" fallback still fakes a logged-in workspace

**Status:** Partly resolved (login-page demo button and credentials removed, commit `2214651`, 21 Nov)
**Labels:** `security` `frontend` `M1` `severity:medium` `owner:priyanka` · **Reviewer:** Ajendra · **Refs:** ARCHITECTURE §7, TD-10

**Description.** `(workspace)/layout.tsx` still returns the hard-coded `FALLBACK_DEMO_USER` when `/auth/me/` fails and either `NEXT_PUBLIC_DEMO_MODE=true` or a `sessionid=demo-session` cookie is present. The same cookie satisfies `middleware.ts`. The backend still rejects data calls, but the UI renders a convincing fake session and hides outages.

**Fix.** Remove `FALLBACK_DEMO_USER`, the demo-cookie checks and `NEXT_PUBLIC_DEMO_MODE`. Show an error or retry state for non-401 failures of `/auth/me/`.

**Acceptance**
- [ ] With the backend down, `/dashboard` shows an error or the login page, never a workspace.
- [ ] No hard-coded user remains in `src/`.

---

### [Medium] ISSUE-024: Unvalidated `next` parameter after login

**Status:** Open (the demo `window.location.href` path is gone; `router.push(nextUrl)` remains)
**Labels:** `security` `frontend` `M1` `severity:medium` `owner:priyanka` · **Reviewer:** Ajendra

**Description.** `login/page.tsx` line 21 reads `searchParams.get("next") || "/dashboard"` and passes it to `router.push` without validation.

**Fix.** Accept only values matching `^/(?!/)`; otherwise use `/dashboard`.

**Acceptance**
- [ ] `/login?next=https://example.org` lands on `/dashboard`.
- [ ] Unit test for the sanitiser.

---

### [Medium] ISSUE-025: Dashboard counts are wrong beyond 25 records, and errors show as zero

**Status:** Open
**Labels:** `frontend` `M9` `severity:medium` `owner:priyanka` · **Refs:** v2.2 SCR-01, D-08

**Description.** *Updated 2 Dec:* `GET /api/v1/dashboard/summary/` now exists (PR #110) and returns the SCR-01 fields `total_suppliers`, `total_products`, `assessments_needing_review`, `open_requirements` and a `work_queue` (see `backend/FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md`). `dashboard/page.tsx` does not use them: it reads `average_readiness` (not in the response) and counts page 1 of suppliers and products (page size 25). Query errors become `[]`, so a failure shows 0.

**Fix.** Read the SCR-01 fields and the work queue from `/api/v1/dashboard/summary/`; drop the page-1 counting fallback and `average_readiness`; show an error state on failure and "—" for unknown values.

**Acceptance**
- [ ] With 30 seeded products the dashboard shows 30.
- [ ] A failed request shows an error, not 0.

---

### [Medium] ISSUE-043: List pages silently hide records beyond the first 25

**Status:** Open
**Labels:** `frontend` `api` `M2` `M3` `severity:medium` `owner:priyanka` · **Co-owner:** Abhishek (page size) · **Tester:** Harish

**Description.** Re-verified 30 Nov: with 30 suppliers, `GET /api/v1/suppliers/` returns `count=30` and 25 results. The suppliers, products and requirements pages read only page 1.

**Fix.** Pagination controls (Priyanka), or a list page size that covers the seed, for example 100 (Abhishek), with a test (Harish).

**Acceptance**
- [ ] Every seeded record is reachable in each list.

---

### [Medium] NEW-16: Requirements page reports success when the server did not save

**Status:** Open
**Labels:** `frontend` `M5` `severity:medium` `owner:priyanka` · **Refs:** AGENTS §C4 DoD ("success only after the server confirms"), ARCHITECTURE §7, ISSUE-007

**Description.** In `requirements/page.tsx`, when create or update returns **404**, the page stores the record in component state (`localRequirements`) and shows "Requirement saved successfully in your active workspace session" / "Status updated successfully". Nothing reached the backend, and the record disappears on reload. Status changes are also sent as a plain `PATCH requirement_status`, not through the `mark-ready` and `close` actions.

**Fix.** Remove the local fallback; show an error on every failed save. Use `POST {id}/mark-ready/` and `POST {id}/close/` for transitions.

**Acceptance**
- [ ] A failed save never shows a success message or a client-only record.
- [ ] Transitions use the action endpoints; Vitest test added.

---

### [Low] NEW-17: Matching and requirement copy still describe weighted and semantic scoring

**Status:** Open
**Labels:** `frontend` `M6` `v2.2` `severity:low` `owner:priyanka` · **Refs:** D-21

**Description.** `matching/page.tsx` says "weighted scoring, and bounded semantic similarity signals"; `requirements/page.tsx` (line ~1175) says preferences are used "to compute weighted similarity and fit ranking". Under D-21 the MVP shows Pass / Unknown / Fail and "Met X of Y" with no weights.

**Fix.** Align the copy with v2.2 §9.4. Run `npm run generate-types`: `docs/api/openapi.yaml` was regenerated in PR #110 (ISSUE-018 closed), but `src/lib/api/schema.d.ts` still holds the old schema (`average_readiness` on 2 Dec).

**Acceptance**
- [ ] No UI copy promises weights, scores or semantic matching.

---

### [Low] NEW-07: `middleware.ts` route guard vs the TD-10 rendering boundary

**Status:** Open
**Labels:** `frontend` `architecture` `severity:low` `owner:priyanka` · **Reviewer:** Ajendra · **Refs:** AUD-11, TD-10

**Description.** `middleware.ts` redirects to `/login` when no `sessionid` cookie is present. Any value passes, including the demo cookie. ARCHITECTURE §7 says no Next.js middleware makes authorisation decisions.

**Fix.** Record it in ARCHITECTURE §9 as an accepted UX-only redirect (with Ajendra's review), or remove it.

**Acceptance**
- [ ] A recorded decision, and code that matches it.

---

### [Low] ISSUE-028: No Content-Security-Policy header (due this week)

**Status:** Open
**Labels:** `security` `frontend` `severity:low` `owner:priyanka` · **Reviewer:** Ajendra

**Description.** `next.config.ts` sets four security headers but no CSP. ARCHITECTURE §7 requires one in Week 6.

**Acceptance**
- [ ] CSP added and reviewed by Ajendra; no console CSP errors on the main pages.

**Also co-owner of:** ISSUE-046 (structured criteria inputs). Wire the `/audit` page (SCR-07) to `GET /api/v1/audit/events/` (PR #110, IF-06).

---

## Abhishek Kumar

Application Backend and Access-Control Engineer. Area: `backend/config/`, serializers, views, permissions, services and URLs, `docs/api/openapi.yaml`, `requirements*.txt`, `.env.example`, `backend/README.md`.

### [High] NEW-10: Readiness and demand tests are never collected or run

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `backend/pytest.ini` adds `tests.py` to pytest's pattern; `pytest --ds=config.settings apps` now collects `apps/readiness/tests.py` and `apps/demand/tests.py`. New `apps/readiness/test_api.py` and `apps/demand/test_api.py` cover anonymous 401 and per-role allow/deny on every endpoint, transition negatives, version conflicts and audit assertions. CI wiring of the folders stays with Harish (ISSUE-045).
**Labels:** `testing` `M4` `M5` `severity:high` `owner:abhishek` · **Co-owner:** Harish (CI) · **Refs:** AUD-05, ISSUE-013 (closed), AGENTS §B rule 6

**Description.** The tests added in #101 and #104 live in `apps/readiness/tests.py` and `apps/demand/tests.py`. pytest's default pattern (`test_*.py`) does not match `tests.py`, and there is no `pytest.ini`/`pyproject` setting. So `pytest apps` reports 114 passed without running them, and CI's `apps/accounts/tests apps/registry/tests` never touches them. Run explicitly on 30 Nov they pass (16 passed). Coverage is thin for two live modules: no per-role denial tests for every endpoint, no version-conflict or invalid-transition tests for demand.

**Fix.** Move them into `apps/readiness/tests/` and `apps/demand/tests/` packages (`test_*.py`), or add `python_files = tests.py test_*.py` to a pytest config. Add allowed and denied tests per role and endpoint, transition tests and audit assertions.

**Acceptance**
- [x] `pytest --ds=config.settings apps` collects the readiness and demand tests.
- [x] Per-role allow/deny tests exist for every readiness and demand endpoint.

---

### [Medium] ISSUE-006: A failing audit write still lets the change commit

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `AtomicMutationMixin` wraps create/update/destroy of suppliers, products, evidence, assessments, assessment evidence, requirements and users in `transaction.atomic()`; custom actions are atomic too. `record_event()` now raises inside a transaction (savepoint per insert). Rollback tests: supplier, product, requirement, assessment, evidence and user activation (SQLite locally; CI runs PostgreSQL).
**Labels:** `audit` `M10` `severity:medium` `owner:abhishek` · **Refs:** ARCHITECTURE §5, TD-03

**Description.** Re-verified 30 Nov: with the audit insert forced to fail, `POST /api/v1/suppliers/` returns **201** and the supplier persists with no audit event. Most callers still use the default `raise_on_error=False` outside `transaction.atomic()`.

**Fix.** Wrap every material save and its audit call in `transaction.atomic()` with `raise_on_error=True` (or enable `ATOMIC_REQUESTS`).

**Acceptance**
- [x] A test proves a failing audit insert rolls back supplier, product, requirement and assessment changes.

---

### [Medium] ISSUE-007: Requirement status is still writable; a closed requirement can reopen

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `apps/demand/services.py` holds the allowed-transition table (Draft to Ready; Ready to Closed). A PATCH that changes `requirement_status` returns 400 `invalid_transition`; the unchanged value is ignored. Closed is final. Ready to Draft waits for version history (ISSUE-008). Client impact for NEW-16 noted in `FRONTEND_INTEGRATION_M5_DEMAND.md`.
**Labels:** `workflow` `M5` `severity:medium` `owner:abhishek` · **Refs:** v2.2 §8.2, AC-11, AC-12

**Description.** `requirement_status` is still writable in `BuyerRequirementSerializer` and there is no allowed-transition table, so by source reading a PATCH can move a **closed** requirement back to `draft`. The frontend uses this PATCH path (NEW-16).

**Fix.** Make `requirement_status` read-only; route transitions through `mark_ready` and `close` services with an allowed-transition table (Draft → Ready; Ready → Draft on material edit; Ready → Closed).

**Acceptance**
- [x] A direct status PATCH is rejected or ignored.
- [x] A closed requirement cannot reopen; negative tests added.

---

### [Medium] ISSUE-009: Product partial update fails when the product already has a price

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). Currency is required in the body only on create or when a price field changes; otherwise the stored currency is used.
**Labels:** `bug` `M3` `severity:medium` `owner:abhishek` · **Refs:** QA-003 regression

**Description.** Re-verified 30 Nov: PATCH `{"product_name": "Renamed"}` on a priced USD product returns **400** `currency: Currency is required…`. `ProductSerializer.validate` reads `self.initial_data["currency"]` instead of the effective value.

**Fix.** Use `attrs.get("currency", getattr(self.instance, "currency", None))`; require it in the body only on create or when price fields change.

**Acceptance**
- [x] A partial name update on a priced product returns 200; test covers this and QA-003.

---

### [Medium] ISSUE-010: Admins cannot reactivate a user

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `user.activate` added to `policy.py` (Platform Admin, UNAPPROVED D-09); activation is atomic and audited.
**Labels:** `bug` `M1` `severity:medium` `owner:abhishek` · **Refs:** ARCHITECTURE §5, D-12

**Description.** Re-verified 30 Nov: an admin `POST /api/v1/auth/users/{id}/activate/` returns **403**, because `accounts/policy.py` has no `user.activate` entry.

**Fix.** Add `"activate": [Role.PLATFORM_ADMIN]` to the `user` policy (marked UNAPPROVED like the rest).

**Acceptance**
- [x] Admin reactivation returns 200 and writes an audit event; test added.

---

### [Medium] ISSUE-011: CSRF failures on authenticated calls return `permission_denied`, not `csrf_failed`

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `config.authentication.CsrfAwareSessionAuthentication` raises `CsrfFailed`, mapped to 403 `csrf_failed`. Ajendra to review; Priyanka to confirm the client retry.
**Labels:** `api` `security` `M1` `severity:medium` `owner:abhishek` · **Reviewer:** Ajendra · **Refs:** ARCHITECTURE §5/§7, TD-06

**Description.** Re-verified 30 Nov: a logged-in POST to `/api/v1/suppliers/` without `X-CSRFToken` returns `403 {"code": "permission_denied", "message": "CSRF Failed: CSRF cookie not set."}`. The frontend's refresh-and-retry only fires on `csrf_failed`.

**Fix.** Map DRF CSRF denials to `csrf_failed` in `custom_exception_handler` (or a `SessionAuthentication` subclass), then confirm the client retry with Priyanka.

**Acceptance**
- [x] An authenticated POST without the token returns `csrf_failed`; test added.

---

### [Medium] NEW-23: Readiness question text served by `criteria/` is not the v2.2 §6 questionnaire

**Status:** Partly resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `criteria/` now serves the 18 v2.2 §6 questions verbatim (text, response, response type, required flag, evidence rule, §6.1 gate flag); test added. Remaining: Adrika confirms the wording and the CR-05 gate question; Aryan updates the REGISTERS D-03 note.
**Labels:** `api` `M4` `v2.2` `severity:medium` `owner:abhishek` · **Reviewer:** Adrika · **Refs:** v2.2 §6, D-03, AC-10, R-03

**Description.** `CRITERIA_METADATA` in `apps/readiness/views.py` (served by `GET /api/v1/assessments/criteria/`) uses the right IDs but mostly different questions. Only CR-03 (GSTIN), CR-04 (IEC), CR-18 (limitation confirmation) and part of CR-01 (legal identity) match v2.2 §6. The others ask about CIN, facility verification, GACC registration, CIQ, GB labelling, traceability, food-safety certificates, cold chain, shelf life, export experience, Mandarin capability, L/C settlement, CIETAC and sanctions, instead of v2.2's supplier type, export countries, linked product, category and HS code, specification completeness, capacity, MOQ and lead time, price, packaging, certificates, expired or discrepant documents, China-specific requirements, Mandarin-ready fields and logistics. The `mandatory` flags differ too (v2.2 marks CR-05 Required). The frontend already uses the §6 wording, so API and UI disagree.

**Fix.** Replace the question titles, descriptions, response types and required flags with v2.2 §6 (pp. 11–12), keeping the IDs. Add a test that checks each ID's text and required flag against the baseline. Adrika confirms the wording.

**Acceptance**
- [x] `criteria/` returns the 18 v2.2 §6 questions with their response types and required flags; test added.
- [ ] REGISTERS D-03 gap note updated to "implemented".

---

### [Medium] NEW-24: A reviewed assessment can still be edited by PATCH

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). PATCH/PUT allowed only in Draft and Information Required; otherwise 400 `invalid_transition`, checked on a locked row.
**Labels:** `workflow` `M4` `v2.2` `severity:medium` `owner:abhishek` · **Refs:** v2.2 §8.1 ("Lock assessment version"), §4.2 Reviewer boundary, AC-10

**Description.** Reproduced 2 Dec: an Analyst `PATCH /api/v1/assessments/{id}/` with new `answers` on a `review_complete` assessment returns **200**. `ReadinessAssessmentViewSet.perform_update` and `ReadinessAssessmentSerializer.validate` have no workflow-state guard, and `answers` is writable. v2.2 §8.1 locks the assessment version at Review Complete; reassessment creates a new version (Administrator, approved trigger).

**Fix.** Allow PATCH/PUT only in `draft` and `information_required`; return 400 `invalid_transition` (or 409) otherwise. Reassessment, if needed, creates a new assessment version.

**Acceptance**
- [x] PATCH on `submitted`, `under_review` and `review_complete` assessments is rejected and the record is unchanged; tests added.

---

### [Medium] NEW-25: Changing an assessment evidence condition is not audited

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `AssessmentEvidenceViewSet.perform_update` writes one audit event with a before/after diff (atomic, `raise_on_error=True`); a changed `evidence_condition` needs `change_reason` (400 otherwise), stored as the event reason. DELETE is not allowed (405). Ajendra to review.
**Labels:** `audit` `M4` `M10` `v2.2` `severity:medium` `owner:abhishek` · **Reviewer:** Ajendra · **Refs:** v2.2 §7.1, §14.1, AC-23, ISSUE-006

**Description.** Reproduced 2 Dec: `PATCH /api/v1/assessment-evidence/{id}/` changing `evidence_condition` to `expired` returns **200** and writes **0** audit events. `AssessmentEvidenceViewSet` overrides only `perform_create`. v2.2 §7.1: "Changing an evidence condition creates a new audit event with actor, timestamp and reason." Delete is also unaudited.

**Fix.** Add `perform_update` (and `perform_destroy`, or disallow delete) that records an audit event with a before/after diff inside `transaction.atomic()` with `raise_on_error=True`; require a reason when `evidence_condition` changes.

**Acceptance**
- [x] Each evidence-condition change writes one audit event with actor, before/after and reason; test added.

---

### [Medium] NEW-27: Evidence condition recording (`verify`) is Reviewer-only; v2.2 gives it to the Analyst or Administrator

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `evidence.verify` is now Commercial Analyst and Platform Admin (UNAPPROVED, D-09); Reviewer gets 403. Reason and atomic audit kept; schema description updated. Ajendra to review; five-role split stays with NEW-05.
**Labels:** `security` `M2` `v2.2` `severity:medium` `owner:abhishek` · **Reviewer:** Ajendra (permission change) · **Refs:** v2.2 §4.2, §7.1, AC-10, ISSUE-005 (closed log), D-09, D-22

**Description.** `policy.py` sets `"evidence": {"verify": [Role.REVIEWER]}`; reproduced 2 Dec, an Analyst `POST /api/v1/evidence/{id}/verify/` returns **403**. v2.2 §4.2 lets the Analyst "record evidence conditions" and §7.1 says "Only an authorised Analyst or Administrator may record Official Source Checked". ISSUE-005 (PR #86) moved this permission away from the Analyst; that change does not follow v2.2.

**Fix.** Set `verify` to `[Role.COMMERCIAL_ANALYST, Role.PLATFORM_ADMIN]` (still marked UNAPPROVED under D-09; full five-role alignment stays with NEW-05 and D-22). Keep the mandatory reason and audit event. Update the tests and the `verify` schema description. Ajendra reviews.

**Acceptance**
- [x] Analyst and Admin can record an evidence condition with a reason and an audit event; Reviewer is denied; tests updated.

---

### [Medium] ISSUE-041: Insecure configuration defaults

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). No fallback `SECRET_KEY` (ImproperlyConfigured); `DEBUG` defaults to False; SQLite only with `USE_SQLITE=True`, otherwise `DATABASE_URL` is required; both `.env.example` files set DEBUG False. `check --deploy` with production-like values: no W018 or W009 (W004 HSTS and W008 SSL redirect remain, a proxy decision for Ajendra). Ajendra to review.
**Labels:** `security` `config` `severity:medium` `owner:abhishek` · **Reviewer:** Ajendra

**Description** (re-checked 30 Nov)
- `SECRET_KEY` falls back to a hard-coded public default (`config/settings.py` line 10).
- `DEBUG` defaults to `True` (line 11).
- Without `DATABASE_URL`, Django silently uses SQLite, where the audit trigger (TD-03) does not exist.
- Root `.env.example` sets `DJANGO_DEBUG=True`; `backend/.env.example` sets `DEBUG=True`.

**Fix.** Raise `ImproperlyConfigured` when `SECRET_KEY` is unset outside an explicit dev flag; default `DEBUG` to `False`; make SQLite opt-in; set the examples to `False` with a comment.

**Acceptance**
- [x] Django refuses to start without `SECRET_KEY`; `check --deploy` shows no DEBUG or secret warnings with production-like values.

---

### [Medium] ISSUE-044: Example passwords still published in `backend/README.md`

**Status:** Partly resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `backend/README.md` now uses `<your password>` placeholders and lists no shared credentials. The grep below now matches only this issue's own text in ISSUES.md. Remaining: Ajendra's gitleaks rule for the literals.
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

### [Low] ISSUE-015: OpenAPI schema and Swagger UI are public

**Status:** Partly resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `SERVE_PERMISSIONS` requires a signed-in session; anonymous `/api/schema/` and `/api/docs/` return 401 (test added); `backend/README.md` and `docs/api/README.md` say so. Remaining: Aryan adds the same note to `docs/IMPLEMENTATION.md`.
**Labels:** `security` `api` `severity:low` `owner:abhishek` · **Reviewer:** Ajendra

**Description.** Re-verified 30 Nov: anonymous `GET /api/schema/` and `/api/docs/` both return **200**. `SPECTACULAR_SETTINGS` has no `SERVE_PERMISSIONS`.

**Fix.** Set `"SERVE_PERMISSIONS": ["rest_framework.permissions.IsAuthenticated"]`, or mount the routes only when `DEBUG` is on.

**Acceptance**
- [ ] Anonymous requests return 401; IMPLEMENTATION.md notes a login is needed.

---

### [Low] ISSUE-016: Evidence can be created without a supplier or product

**Status:** Partly resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). Serializer requires exactly one parent (supplier or product); orphan and double-parent creates return 400; test added. Remaining: Vishal's `CheckConstraint` migration.
**Labels:** `validation` `M2` `severity:low` `owner:abhishek` · **Co-owner:** Vishal (constraint)

**Description.** Re-verified 30 Nov: `POST /api/v1/evidence/ {"document_type": "X", "evidence_reference": "SYN-2"}` returns **201** with both foreign keys null.

**Fix.** Serializer validation requiring exactly one parent (Abhishek); a `CheckConstraint` in a new migration (Vishal).

**Acceptance**
- [x] An orphan create returns 400; test added.

---

### [Low] ISSUE-017: Credentialed CORS still installed, contrary to TD-09

**Status:** Partly resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). `django-cors-headers`, its app, middleware and settings, and `CORS_ALLOWED_ORIGINS` in `backend/.env.example` removed; test confirms no CORS headers. Not run here: the Playwright proxy smoke test (Docker unavailable). `docker-compose.yml` still sets an unused empty `CORS_ALLOWED_ORIGINS`.
**Labels:** `security` `config` `severity:low` `owner:abhishek` · **Reviewer:** Ajendra

**Description.** `config/settings.py` installs `corsheaders` with `CORS_ALLOW_CREDENTIALS = True` and default origins `localhost:3000`; `backend/.env.example` sets `CORS_ALLOWED_ORIGINS`. The single-origin design needs no CORS.

**Fix.** Remove `django-cors-headers`, its middleware and settings, and the `CORS_ALLOWED_ORIGINS` entries.

**Acceptance**
- [ ] No CORS headers are returned; the proxy smoke test still passes.

---

### [Low] NEW-19: Backend lint and format are not clean; Django range allows 5.1

**Status:** Open
**Labels:** `tooling` `severity:low` `owner:abhishek` · **Co-owner:** Alok (`ai_matching`, `apps/matching`: 7 errors) · **Refs:** AGENTS §C5 evidence, ARCHITECTURE §1

**Description.** On 30 Nov `ruff check .` in `backend/` reported **138 errors** (registry 39, accounts 33, demand 21, readiness 18, config 9, audit 8, matching and engine 7, others 3) and `ruff format --check .` would reformat **86 files**. Re-run on 2 Dec after PR #110 (Ruff 0.17.5): **146 errors, 93 files**. CI does not run Ruff (ISSUE-045). `requirements.txt` pins `Django>=5.1,<5.3`, while the stack is Django 5.2 LTS.

**Fix.** Run `ruff check --fix` and `ruff format` in a **separate formatting-only PR** (AGENTS.md §G exception; §B rule 5), after the logic fixes in this section merge, fix the rest by hand, and pin `Django>=5.2,<5.3`.

**Acceptance**
- [ ] `ruff check .` and `ruff format --check .` are clean in `backend/`.

---

### [Low] NEW-26: A decimal-string `version` crashes assessment updates with 500

**Status:** Resolved in this PR (branch `api/issues-abhishek-2026-12-03`, 2026-12-03). All four versioned serializers compare the validated integer through `config.exceptions.ensure_version_current`: "1.0" equal to the current version is accepted, stale gives 409, "abc"/"1.5" give 400.
**Labels:** `bug` `api` `M4` `severity:low` `owner:abhishek` · **Refs:** ARCHITECTURE §5 (structured errors)

**Description.** `ReadinessAssessmentSerializer.validate` calls `int(self.initial_data["version"])`. Reproduced 2 Dec: `"version": "abc"` returns 400 `validation_error` (the `IntegerField` rejects it first), but `"version": "1.0"` passes the field and then raises `ValueError`, returning **500** `internal_error`.

**Fix.** Compare against the validated value (`attrs.get("version")`) instead of `int(initial_data[...])`. (The registry and demand serializers compare `initial_data["version"]` without `int()`, so they do not crash; using the validated value there too would keep the four consistent.)

**Acceptance**
- [x] `"version": "1.0"` returns 400 or 409, never 500; test added.

**Also co-owner of:** ISSUE-043 (page size), ISSUE-046 (criteria validation), NEW-06 (throttle implementation), ISSUE-042 (schema choice), ISSUE-048 (service auth), NEW-01 (match orchestration with D-26: run `Failed`, versions, audit event with error reference, authorised retry).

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

**Also co-owner of:** NEW-05 (role migration), ISSUE-016 (evidence parent constraint), NEW-01 (`MatchRun`/`MatchResult` storing input version, rules version and error reference for D-26).

---

## Alok Tiwari

AI Matching and Data Intelligence Engineer. Area: `backend/apps/matching/`, `backend/ai_matching/`, `docs/ai/`.

> **Message from Aryan (BNCS decisions recorded 30 Nov 2026).** **M6-AC5** must be read as prohibiting a *secondary* "rules-only fallback". It no longer says the MVP cannot use a rules-only engine: that wording conflicted with the approved Baseline v2.2 and has been corrected. Under **D-21** the MVP engine **is** the v2.2 deterministic rules engine. Under **D-26**, if the engine cannot complete deterministic rule evaluation, the run is `Failed`, the input and rules versions are preserved, an audit event with an error reference is recorded, a safe failure message is shown and an authorised retry is allowed. The engine must not produce an eligibility result, bypass a mandatory rule, invoke an alternative engine (semantic or otherwise), or record a disposition. NEW-01 and NEW-21 below are now unblocked.

### [High] NEW-01: Re-base the matching engine on the v2.2 deterministic rules engine

**Status:** Resolved in PR #116 (2026-12-03), engine and Django matching services. Still open with the co-owners: Vishal's `MatchRun`/`MatchResult` storage and persister (DEP-04), and Abhishek's endpoint and authorised retry, which are needed to store a `Failed` run end to end (D-26).
**Labels:** `ai-matching` `M6` `v2.2` `severity:high` `owner:alok` · **Co-owners:** Abhishek (orchestration), Vishal (storage) · **Refs:** AUD-02, QA-008, v2.2 §9.2–§9.4, §11, AC-13–AC-18, D-21, D-26

**Description.** The engine still makes semantic matching mandatory, computes a weighted hybrid score from `criteria/v0-UNAPPROVED.json`, refuses to score with unapproved weights (QA-008), and evaluates category only when supplied as a criterion.

**Fix**
- Implement the §9.2 sequence with category fit always evaluated; §9.3 results (NOT_ELIGIBLE on any confirmed Fail, else INFORMATION_REQUIRED on any Unknown, else ELIGIBLE).
- Return per-criterion Pass / Unknown / Fail, preferences Met / Not Met / Unknown ("Met X of Y"), the rules version and input versions, and a deterministic explanation (§9.4). No weights, scores or percentages; no invented unit or currency conversion (AC-16, AC-17).
- D-26: on failure return an error with a reference and **no** results; no fallback or alternative engine.
- Semantic provider off and not required; bump the contract version.

**Acceptance**
- [x] AC-13 to AC-18 pass as unit tests; v2.2 worked examples A, B and C reproduce exactly.
- [x] A forced engine failure returns an error with a reference and no partial results.

**Evidence (2026-12-03, PR #116 tree, local SQLite):** `pytest ai_matching` (from `backend/`) → 164 passed, 2 skipped (opt-in real-model tests), including `test_pipeline.py` (worked examples A–C, AC-12 to AC-18, forced failure) and `test_api.py` (error envelope with `error_reference`). `REQUIRE_ENGINE_TESTS=1 pytest --ds=config.settings apps` → 155 passed. Contract `0.3.0-proposed`, rules `v2.2-rules-r1`. Not run: PostgreSQL, Docker Compose.

**Follow-up (2026-12-11, branch `fix/alok-week-7-bncs-alignment`, now PR #130):** the rules were updated to the BNCS CFG directions ([docs/ai/BNCS_CFG_DIRECTIONS.md](docs/ai/BNCS_CFG_DIRECTIONS.md)): rules `v2.2-rules-r2-proposed`, contract `0.4.0-proposed`. Evidence per CFG-01, units per CFG-03, CFG-05 candidate prefilter with a not-included report, price range per CFG-07, monthly capacity per CFG-08, lead time in days per CFG-09, no mandatory export or language criterion per CFG-10, ISO alpha-2 countries per CFG-12. Worked examples A–C still reproduce. `pytest ai_matching/tests` → 188 passed, 2 skipped; `REQUIRE_ENGINE_TESTS=1 pytest --ds=config.settings apps/matching` → 101 passed; `pytest --ds=config.settings apps` → 276 passed (SQLite). Not run: PostgreSQL, Docker Compose. The new data fields CFG needs belong to the co-owners (see "CFG dependencies" below).

**v1.3 follow-up (2026-12-14, PR #130):** BNCS confirmed Configuration Request v1.3 with comments ([docs/ai/BNCS_CFG_DIRECTIONS.md](docs/ai/BNCS_CFG_DIRECTIONS.md) §1A, verbatim). The conditions in Alok's code are implemented:
- Agriculture & Food (`AGRICULTURE_FOOD`) is the only active category. A Phase 2 requirement is blocked before a run; a Phase 2 candidate is reported as not included with a reason, never a Category Fail.
- Readiness comes from the latest Review Complete assessment linked to the exact product.
- A mandatory evidence criterion with no assurance level gives Unknown.
- Complete = Active through the versioned `SUPPLIER_STATUS_MAPPING` (`mvp-supplier-status-v1`), stored on every run.
- A pre-merge test report is in `docs/ai/TEST_REPORT_v1.3.md`.

Checks (SQLite):
- `pytest ai_matching/tests` → 195 passed, 2 skipped;
- `REQUIRE_ENGINE_TESTS=1 pytest --ds=config.settings apps/matching` → 114 passed;
- `pytest --ds=config.settings apps` → 289 passed;
- `ruff check ai_matching apps/matching` → All checks passed.

Final acceptance per v1.3 still needs PR #130 merged, the versions finalised and the post-merge regression.

---

### [Medium] ISSUE-048: Unrecorded embedding model in committed defaults; no engine service auth

**Status:** Partly resolved in PR #116 (2026-12-03). Done: `.env.example` sets `EMBEDDING_PROVIDER=none` with an empty `EMBEDDING_MODEL_NAME` and no "semantic matching is mandatory" comment; `GET /health` reports `semantic_required: false` and `semantic_library_available` (checked with `importlib.util.find_spec`, covered by `test_api.py`). Remaining: the service-auth decision. A shared-secret header is proposed in `docs/ai/MATCHING_CONTRACT.md` O-3; Ajendra and Abhishek decide, and Aryan records it in ARCHITECTURE §9.
**Labels:** `ai-matching` `config` `security` `severity:medium` `owner:alok` · **Co-owners:** Ajendra, Abhishek · **Refs:** AUD-07, D-11, D-21

**Description.** Root `.env.example` still sets `EMBEDDING_PROVIDER=sentence_transformers` and `EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2` (lines 80–81), with the comment "semantic matching is mandatory". The `matching` image does not install the library. The engine accepts any caller on the Docker network.

**Fix.** Set `EMBEDDING_PROVIDER=none` and leave `EMBEDDING_MODEL_NAME` empty (not needed after D-21); fix the comment; make `/health` report whether the library is importable; Ajendra and Abhishek decide on a shared-secret header for engine calls (ARCHITECTURE §9).

**Acceptance**
- [ ] No model name in committed defaults; `/health` reflects reality; service-auth decision recorded.

**Re-checked 2026-12-11:** `.env.example` lines 80–85 and `docker-compose.yml` lines 52–53 default to `EMBEDDING_PROVIDER=none` with an empty model name; `GET /health` reports `semantic_required: false` and `semantic_library_available` (`test_api.py` passes). The box stays unticked only because the service-auth decision (Ajendra, Abhishek; recorded by Aryan) is still not recorded. Alok's part is done; nothing more can be implemented until that decision exists.

---

### [Medium] NEW-21: `docs/ai/` and ARCHITECTURE §6 still describe mandatory semantic matching

**Status:** Resolved in PR #116 (2026-12-03)
**Labels:** `ai-matching` `docs` `severity:medium` `owner:alok` · **Refs:** D-21, D-26

**Description.** `docs/ai/README.md`, `EVALUATION_AND_FALLBACK_DESIGN.md`, `MATCHING_CONTRACT.md` and ARCHITECTURE §6.1–§6.3 (Alok's section) still say "semantic matching is mandatory" and describe hybrid scoring and ranking by score. Aryan added a decision banner to ARCHITECTURE §6 on 30 Nov; the content is Alok's to rewrite.

**Fix.** Rewrite them to the v2.2 rules engine and the D-26 failure behaviour; keep any semantic material as the optional v2.2 §3 *Could*, clearly out of MVP scope.

**Acceptance**
- [x] No document in `docs/ai/` or ARCHITECTURE §6 requires semantic matching or describes a fallback engine.

**Evidence (2026-12-03):** `docs/ai/` (README, MATCHING_CONTRACT v0.3, EVALUATION_AND_FALLBACK_DESIGN, EMBEDDING_MODEL_SELECTION, PREPROCESSING) and ARCHITECTURE §6.1–§6.3 rewritten for the v2.2 rules engine and D-26. A search of `docs/ai/` for "semantic matching is mandatory", "mandatory semantic", "hybrid score" and "weighted score" finds no requirement; the only matches state that there is no hybrid score and no fallback. Outside §6.1–§6.3, ARCHITECTURE still has stale lines (status line 5, layout lines 166–169, the §9 D-11 row, the §10 matching row, and the §6 banner sentence "The pipeline text below still describes the engine as built"); these are coordinator-maintained and flagged for Aryan to update.

**Docs follow-up (2026-12-11, branch `fix/alok-week-7-bncs-alignment`):** `docs/ai/README.md`, `MATCHING_CONTRACT.md` (contract 0.4.0, §6 rules and vocabulary), `PREPROCESSING.md` and ARCHITECTURE §6.1–§6.3 updated for the BNCS CFG directions; the BNCS text is kept verbatim in `docs/ai/BNCS_CFG_DIRECTIONS.md`. Still no requirement for semantic matching, weights or a fallback engine.

**Also co-owner of:** ISSUE-046 (engine criteria contract), NEW-19 (7 Ruff errors in matching code).
- ISSUE-046, Alok's part (2026-12-03, PR #116; updated 2026-12-11): the engine's configured-criterion vocabulary is documented in `docs/ai/MATCHING_CONTRACT.md` §6 and now follows CFG-03, CFG-07, CFG-08, CFG-09, CFG-10 and CFG-12; the engine rejects unknown keys, operators, non-day lead times, non-monthly capacity, price criteria without basis or price unit, and mandatory export or language criteria with 422. The CFG-06/CFG-11 attribute dictionary is a proposal with Adrika (`docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md`, not approved). The shared schema, API validation and UI remain with Adrika, Abhishek, Priyanka and Aryan.
- NEW-19, Alok's part (re-checked 2026-12-14, Ruff 0.17.7): `ruff check ai_matching apps/matching` → All checks passed. **Open:** `ruff format`. AGENTS §G requires a separate formatting-only PR, raised after PR #130 merges, so the two do not conflict.

**CFG and v1.3 dependencies (updated 2026-12-14), for the co-owners. Not Alok's code; listed so they are not lost:**
- **Vishal:**
  - a price-unit field on `Product` and `BuyerRequirement` (CFG-07; until then a target price is always Unknown);
  - a product archive state (CFG-05). A supplier "Active" state is no longer needed for the MVP: v1.3 confirmed Complete = Active as a versioned mapping;
  - canonical units and ISO country defaults at the source (CFG-03, CFG-12: `BOXES`, `CONTAINERS`, "India", "China");
  - storage for a Reviewer-confirmed evidence failure (CFG-01);
  - `MatchRun`/`MatchResult` storage including `excluded_candidates` and `supplier_status_mapping_version` (DEP-04).
- **Abhishek:**
  - the matching endpoint that loads each product's assessments with `linked_products` (v1.3: readiness per exact product) and calls `run_matching(assessments_by_product=…)`;
  - the authorised retry;
  - the demand readiness gate (`BuyerRequirement.evaluate_readiness` / mark-ready) must refuse a mandatory evidence criterion without an assurance level (v1.3; with Vishal);
  - a Reviewer action that records a confirmed evidence failure with reason and audit event (CFG-01).
- **Priyanka:** evidence `verification` (assurance level) and `declaration_permitted` inputs on the demand form (CFG-01, v1.3).
- **Adrika:**
  - the final controlled copy of configuration v1.3;
  - the CFG-06/CFG-11 dictionary for cumin seeds and black pepper with Alok (`docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md`, stable-ID skeleton ready), submitted separately to BNCS;
  - the closure package with the D-02/CRQ-001 source.
- **Aryan:** record the BNCS directions, D-25 and the v1.3 approval date and reference in the decision register.

**GitHub issues #119 and #120 (raised by Harish, 2026-12-04):** both fixed on the PR #116 branch on 2026-12-04 (`run_matching()` checks the response against the request; malformed `warnings`/`run_warnings` raise `InvalidMatchingPayloadError`), and present in this branch's code. Tests: `test_views.py` (`test_response_*_fails_the_run`) and `test_contract.py` (`test_malformed_*`, `ResponseMatchesRequestTests`), passing on 2026-12-11. Close them on GitHub once PR #116 is merged.

---

## Harish Pal

QA and Test Automation Engineer. Area: `docs/qa/`, `e2e/`, test jobs in `.github/workflows/`.

### [Medium] ISSUE-045: CI skips most backend suites, Ruff and the OpenAPI drift check

**Status:** Open
**Labels:** `ci` `testing` `severity:medium` `owner:harish` · **Co-owners:** Alok, Abhishek · **Refs:** AUD-05, ARCHITECTURE §8

**Description.** `ci.yml` runs only `apps/accounts/tests`, `apps/registry/tests`, `apps/dashboard/tests` and `apps/audit/tests` (the last two added by PR #110, 1 Dec), `e2e/backend/test_controls.py` and the `database/` demand tests. Not run: `apps/matching/tests`, `backend/ai_matching/tests` (148 tests), the readiness and demand tests (NEW-10), Ruff, and an OpenAPI drift check. `REQUIRE_ENGINE_TESTS=1` is not set.

**Fix.** Install `backend/ai_matching/requirements-dev.txt`, set `REQUIRE_ENGINE_TESTS=1`, run `pytest apps` in full and the engine suite; add `ruff check` and `manage.py spectacular` with `git diff --exit-code docs/api/openapi.yaml`. Add the D-26 failed-run case to the matching tests once NEW-01 lands.

**Acceptance**
- [ ] All suites run on every PR; a drifted schema fails CI.

---

### [Low] ISSUE-038: QA defect register and `e2e/README.md` are out of date

**Status:** Open
**Labels:** `qa` `docs` `severity:low` `owner:harish`

**Description.** `docs/qa/defects.md` still lists QA-001 to QA-006 as open. Known state: QA-001 fixed for the 401 case (superseded by ISSUE-022/023); QA-003 fixed but caused ISSUE-009; QA-004 (= AUD-01) fixed in #83; QA-005 partly fixed (ISSUE-011); QA-006 fixed. `e2e/README.md` still says `npm ci` is blocked and that the M4 API is missing.

**Fix.** Retest QA-001 to QA-006, record results and follow-up links; refresh `e2e/README.md`.

**Acceptance**
- [ ] Each QA defect has a retest result and current status.

---

### [Low] NEW-22: v2.2 AC and SEC IDs not traced; Week 1 QA file misplaced

**Status:** Open
**Labels:** `qa` `docs` `severity:low` `owner:harish` · **Refs:** AUD-12

**Description.** `docs/qa/traceability.md` contains no v2.2 `AC-xx` or `SEC-xx` IDs (0 matches on 30 Nov). `docs/w1.md` (Harish's Week 1 QA deliverables) sits at the `docs/` root instead of `docs/qa/`.

**Fix.** Map AC-01–AC-25 and SEC-01–SEC-06 to `M#-AC#` and tests; move `docs/w1.md` into `docs/qa/` and fix links.

**Acceptance**
- [ ] Every v2.2 AC and SEC ID appears in the traceability matrix with a coverage status.

**Also co-owner of:** NEW-10 (run the readiness and demand tests in CI), ISSUE-043 (no-hidden-records test), ISSUE-029 (seed verification).

---

## Closed log

Resolved issues, newest first. Each was re-verified on the date shown.

| ID | Owner | Issue | Resolved in | Verified |
|---|---|---|---|---|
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
