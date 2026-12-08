# InChi Pilot Gateway — Delivery Registers

| | |
|---|---|
| **Maintained by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Last updated** | 30 November 2026 (start of Week 6), after the Week 5 repository re-audit ([ISSUES.md](../../ISSUES.md)) and recording of the BNCS decisions on D-01, D-02 (final product categories), D-19, D-21 and D-26. Updated 2 December 2026 for PR #110 (dashboard and audit read APIs, OpenAPI regenerated) and the PR #111 review (D-03 gap, new readiness findings NEW-23 to NEW-27). Updated again on 2 December 2026: the three BNCS-approved field dictionaries were added to `docs/source-documents/`, with open decision D-27 and discrepancies DS-23 and DS-24. |
| **Status rule** | Nothing is marked **Approved** or **Decided** without a named approver and a date (AGENTS.md §C1). Values that are only the team's working assumption are marked **Proposed** or **Open**. |

**Governing sources, in order of precedence**

1. [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) (16 Nov 2026, Product Authority: Venture Build Director and Chief Product Officer, BNCS) governs the **China-readiness and supplier–demand matching portion** of the MVP. Its final authority statement: when an earlier framework, note, spreadsheet or verbal instruction conflicts, v2.2 governs unless the VBD and CPO approve a documented change (`CRQ-###`, §15.3).
2. The revised ownership, journey and timeline PDFs (26 Oct 2026) govern roles, stage owners and dates. The revised timeline is **approved by BNCS** (D-19).
3. The [India → China product shortlist research report](../source-documents/InChi_India_China_Product_Shortlist_Research_Report.pdf) (drafted by Adrika, **approved by BNCS**) is the **final** pilot product and category list (D-02, CRQ-001). It replaces the v2.2 §5.1 category codes and the seven working categories of the v1.4 buyer dictionary.
4. The **BNCS-approved field dictionaries** ([M2/M3 dictionary, 4 Nov](../source-documents/DOC-20261104-WA0000.xlsx); [Buyer Requirement v1.4, 11–13 Nov](../source-documents/InChi_Buyer_Requirement_Field_Dictionary_v1.4_MVP_Aligned.xlsx); [v1, 29 Oct](../source-documents/InChi_Pilot_Gateway_Field_Dictionary_v1.xlsx), historical) govern field names, validation and gates **where v2.2 is silent**. Approval as communicated by the coordinator, recorded 2 Dec 2026. They predate v2.2; where they conflict (DS-23), v2.2 governs until **D-27** is decided.
5. The build manual governs everything else (scope outside v2.2, gates, governance, severity, AI and security rules).

Contents: [1 Decisions](#1-decision-register) · [2 Risks](#2-risk-register) · [3 Issues](#3-issue-register) · [4 Dependencies](#4-dependency-register) · [5 Interfaces](#5-interface-contract-register) · [6 Change requests](#6-change-request-log-v22-153) · [7 Gates](#7-gate-register) · [8 Source discrepancies](#8-source-discrepancy-register)

---

## 1. Decision register

**Approver abbreviations.** *BNCS-PA*: BNCS Product Authority named in v2.2 (Venture Build Director and Chief Product Officer). *BNCS-PS*: BNCS Programme Sponsor. *BNCS-PVL*: BNCS Product and Venture Lead. *Mentor*: Senior Technical Mentor.

### 1.1 Business decisions

| ID | Decision | Status | Decided value / working assumption | Approver · date · record | Implementation gap |
|---|---|---|---|---|---|
| D-02 | Pilot sector and category list | **Decided (final)** | Five pilot categories from the BNCS-approved [India → China product shortlist](../source-documents/InChi_India_China_Product_Shortlist_Research_Report.pdf), drafted by Adrika: **Agriculture & Food, Minerals & Metals, Marine Products, Chemicals, Petroleum Products**, with the 25 shortlisted products. Direction: Indian suppliers matched to Chinese buyer demand (v2.2 §1). Replaces the v2.2 §5.1 category codes (`ENG_COMPONENT`, `INDUSTRIAL_INPUT`, `SHELF_STABLE_FOOD`) through CRQ-001. | BNCS · recorded 30 Nov 2026 · shortlist report; CRQ-001 | `demand` has seven categories, taken from the v1.4 buyer dictionary's working groups, which D-02 supersedes (adds Textiles, Engineering Goods, Electronic Goods; lacks Petroleum Products); `registry` stores free text. Align both and the engine to the five categories (ISSUES.md NEW-04). |
| D-03 | Readiness questions, criteria, outcomes | **Decided** | 18 questions CR-01–CR-18, submission gate §6.1, outcomes READY_FOR_MATCHING / INFORMATION_REQUIRED / NOT_CURRENTLY_ELIGIBLE (§6.2), nine evidence conditions (§7), no numeric readiness score. | BNCS-PA · 16 Nov 2026 · v2.2 §6, §7 | **Partly implemented.** The CR-01–CR-18 IDs, the §6.1 submission gate, the six workflow states, the three outcomes and the nine evidence conditions are in M4. **Gap:** the question text served by `GET /api/v1/assessments/criteria/` does not match v2.2 §6; only CR-03, CR-04, CR-18 and part of CR-01 match (the rest are GACC, CIQ, GB labelling, cold-chain, CIETAC, sanctions and similar questions). Re-verified 2 Dec 2026; tracked as ISSUES.md NEW-23 (Abhishek). Backend tests exist but are not collected by default (NEW-10). |
| D-04 | Mandatory eligibility and unknown handling | **Decided** | Deterministic sequence v2.2 §9.2 (requirement gate → category → specification → quantity/capacity → MOQ → lead time → evidence → commercial → export/language). Result logic §9.3: any confirmed Fail → NOT_ELIGIBLE; else any Unknown → INFORMATION_REQUIRED; else ELIGIBLE. No unit or currency conversion is invented (AC-16, AC-17). | BNCS-PA · 16 Nov 2026 · v2.2 §9 | Engine uses its own criteria model; must be aligned after D-21. |
| D-05 | Preference criteria, weights, semantic weight | **Decided** | **No weights.** Preferences evaluated for eligible candidates only, shown as "Met X of Y / Not Met / Unknown". No hidden weights, no confidence percentage (§9.2 rule 10, §9.4). Semantic similarity is a *Could* with explicit human confirmation (§3). | BNCS-PA · 16 Nov 2026 · v2.2 §3, §9 | **Conflicts** with the hybrid-scoring architecture and the "working weights 30/30/20/20" previously recorded here (withdrawn). **D-21.** |
| D-06 | Disposition vocabulary, deciding role, reason | **Decided** | `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION`, `REJECT`, plus `Superseded` when a new run replaces the input (§8.3). Reason mandatory (DSP-002, AC-19). Recorded by Reviewer or Administrator (§4.2). A rejection applies to one requirement only (AC-20). | BNCS-PA · 16 Nov 2026 · v2.2 §5, §8.3 | Not built yet (Week 5). The earlier "Accepted / Rejected / On hold, Approved for Pilot" entry is withdrawn. |
| D-07 | Opportunity stages, transitions, closure | **Open** | Proposed: Initiated, Discovery, Negotiation, Closed; created only from an accepted disposition. | BNCS-PVL · — | Depends on **D-24** (is M8 in scope?). |
| D-08 | Dashboard metric definitions | **Decided** | SCR-01: counts of Suppliers, Products, Assessments needing review, Open buyer requirements; work queue (Record ID, Type, State, Owner, Age, Action). Computed from stored records. | BNCS-PA · 16 Nov 2026 · v2.2 SCR-01 | API implemented to SCR-01 in PR #110 (`/api/v1/dashboard/summary/`, 1 Dec). The frontend still expects different fields (AUD-04, ISSUE-025). |
| D-09 | Permission matrix and separation of duties | **Decided** | Five roles (Administrator, Data Contributor, Analyst, Reviewer, Viewer) and the §4.2 matrix. Backend enforcement, deny by default (§14.1). | BNCS-PA · 16 Nov 2026 · v2.2 §4, §4.2 | Code has three roles. **D-22.** `policy.py` must stay marked `UNAPPROVED` until it matches the decided matrix or a CRQ is approved. |
| D-13 | Meaning of buyer "verification status" | **Decided (not in baseline)** | v2.2 defines no buyer verification field. Buyer Organisation is a minimal profile (BYR-001–003). Do not implement a verification status. | BNCS-PA · 16 Nov 2026 · v2.2 §5 | Consistent with the BNCS-approved v1.4 buyer dictionary (BUY-027 excluded, BUY-D02), and the code has no verification field. Buyer Organisation: v2.2 wants an entity (BYR-001–003), v1.4 stores `buyer_organisation_name` on the requirement as built (**D-23, D-27**). |
| D-14 | Mandarin-ready fields | **Decided (partly)** | `product_name_zh_draft` (PRD-004), human-reviewed draft, not a certified translation. CR-16 status: Not Available / Draft / Human Reviewed; machine output alone is Draft. | BNCS-PA · 16 Nov 2026 · v2.2 PRD-004, CR-16 | Registry has `product_name_zh`, `short_description_zh` and `translation_status` Not provided / Provided – unreviewed / Reviewed, exactly as in the BNCS-approved M2/M3 dictionary (PRD-13–15). v2.2 CR-16 uses Not Available / Draft / Human Reviewed. Which applies: **D-27** (then D-23). |
| D-15 | Does a Reviewer approve a requirement before matching? | **Decided** | No. An **Analyst** moves Draft → Ready for Matching when category, specification, quantity/unit and mandatory criteria are complete (§8.2). | BNCS-PA · 16 Nov 2026 · v2.2 §8.2 | No reviewer gate: matches the code and the v1.4 buyer dictionary (BUY-D15, BUY-T25, BUY-T34). The **gate fields differ**: the code implements the v1.4 gate (buyer organisation name, target market, product category, quantity > 0 with unit, delivery location, conditional price), while v2.2 §8.2 names category, specification, quantity/unit and mandatory criteria (DS-23, **D-27**). Role check to be aligned under D-22. *This ID is the business decision only; the FastAPI runtime decision is now TD-11.* |
| D-19 | Revised programme dates and final acceptance date | **Decided** | The revised Build Sequence Timeline is approved: 26 Oct – 18 Dec 2026, gates on 6 Nov, 20 Nov, 4 Dec, 11 Dec and 18 Dec 2026, final demonstration and handover in Week 8 (14–18 Dec). | BNCS · decision communicated to the coordinator, recorded 30 Nov 2026 · [timeline PDF](../source-documents/InChi_Pilot_Build%20Sequence%20Timeline%20(revised).pdf) | None. The build manual calendar (19 Oct – 11 Dec) is superseded (DS-02). |
| **D-21** | **Matching approach for the MVP** | **Decided** | **Option (a): the MVP matching engine is the v2.2 deterministic rules engine** (§9.2 sequence, §9.3 result logic, preferences as Met X of Y, no hidden weights, no confidence percentage). The requirement "semantic matching is mandatory" is **withdrawn** because it conflicts with v2.2. Semantic similarity stays only what v2.2 §3 allows: an optional *Could* with explicit human confirmation, after Must scope, never a gate and never a substitute engine. M6-AC5 now prohibits a secondary "rules-only fallback" (see D-26); it no longer forbids a rules-only engine. | BNCS · decision communicated to the coordinator, recorded 30 Nov 2026 (BNCS instruction on M6-AC5 and failure handling). Where the FastAPI engine is hosted (TD-11) still needs mentor confirmation. | AUD-02 / ISSUE NEW-01 (Alok, now unblocked). Engine, contract, `docs/ai/` and ARCHITECTURE §6 still describe mandatory semantic hybrid scoring. |
| **D-26** | **Technical failure during a match run** | **Decided** | When the engine cannot complete deterministic rule evaluation, the system (1) marks the run `Failed`; (2) preserves the requirement input version and rules version; (3) records an audit event with an error reference; (4) shows a safe failure message (no stack trace or internal detail); (5) allows an **authorised** retry (roles under `match_run.create`). It must **not** generate any eligibility result, bypass any mandatory rule, invoke an alternative matching engine (including a semantic or "rules-only fallback" engine), or record a disposition. | BNCS · decision communicated to the coordinator, recorded 30 Nov 2026 | Not built (M6 API absent). Owners: Alok (engine raises, no partial output), Abhishek (run status, audit, retry permission), Vishal (run model stores versions and error reference), Priyanka (failure message, retry control), Harish (failure tests). |
| **D-22** | **Role model** | **Open** | Adopt the v2.2 five-role matrix (migration: add `data_contributor`, `viewer`; map `commercial_analyst` → `analyst`), or CRQ to keep three roles. | BNCS-PA · — | Ajendra reviews; Abhishek and Vishal implement. |
| **D-23** | **Controlled reference values and Buyer Organisation** | **Open** | Adopt v2.2 §5.1 codes (supplier type, unit, outcome, eligibility, disposition; **category is decided separately under D-02**), capacity period week/month/quarter, and a separate Buyer Organisation object, or CRQ. | BNCS-PA · — | Vishal (models and migration), Abhishek (serializers), Adrika (field dictionary). The built values follow the BNCS-approved M2/M3 and v1.4 dictionaries, so decide **D-27** first (DS-23). |
| **D-24** | **Opportunity pipeline (M8) in MVP scope** | **Open** | v2.2 Must scope and build order stop at disposition and history; the build manual and MVP_FEATURES include M8 and Gate 3 requires it. Confirm whether M8 stays. | BNCS-PVL · — | Affects Gate 3 content and Week 6 plan. |
| **D-25** | **Approver of record and change control** | **Open** | Confirm that the v2.2 Product Authority (VBD + CPO) is the approver for scope and business rules, and adopt the CRQ process (§15.3) for every deviation. | BNCS-PS · — | Needed so D-21 to D-24 can be closed. |
| **D-27** | **Approved field dictionaries vs Baseline v2.2** | **Open** | BNCS has approved the three field dictionaries (recorded 2 Dec 2026, as communicated by the coordinator; approval date to be added). They were written before v2.2 and differ from it on the points in DS-23. Question for BNCS: for each DS-23 item, does **v2.2** govern (code and dictionaries change), or does the **dictionary** govern (raise a CRQ under v2.2 §15.3)? **Coordinator recommendation:** keep v2.2 for matching-relevant rules (Ready gate must include specification and mandatory criteria; no score or fallback fields; at least one product per assessment); accept the dictionary where it matches what is built and v2.2 is only a label difference (supplier "Complete" vs "Active"; translation labels), through one CRQ. Not decided. | BNCS-PA (per D-25) · — | Blocks the non-category part of NEW-04, ISSUE-030 and the D-23 code alignment. Adrika maps the dictionaries to v2.2 field IDs (ISSUE-021). |

### 1.2 Technical decisions

Full reasoning is in [ARCHITECTURE.md §9](../ARCHITECTURE.md#9-technical-decision-record); build-manual deviations awaiting approval are in [§10](../ARCHITECTURE.md#10-build-manual-deviations-and-pending-approvals).

| ID | Decision | Status | Note |
|---|---|---|---|
| D-01 | Stack: Next.js + Django/DRF + PostgreSQL 17/pgvector + FastAPI engine + Compose | **Approved** | BNCS · recorded 30 Nov 2026. Includes Django instead of Spring Boot and the FastAPI engine as a separate Compose service (ARCHITECTURE §10). |
| D-10 | Evidence uploads | Resolved | Metadata only; upload is a *Should* only if secure storage is approved (v2.2 §3). |
| D-11 | Embedding library and model | **Open — not needed for the MVP** | Library: `sentence-transformers` (optional install). Model: **not recorded.** `.env.example` still names one (AUD-07, ISSUE-048). With D-21 decided, no embedding model is required for Must scope; remove the default rather than record it unless the v2.2 *Could* is scheduled. |
| D-12 | Authentication and provisioning | Resolved | Session auth + CSRF; admin-provisioned accounts; no self-registration. AUD-01 (anonymous `register/`) and AUD-15 (plaintext admin passwords) fixed in PRs #83 and #84 (merged via #109, 29 Nov 2026); re-verified 30 Nov. Ajendra's retest record pending (ISSUE-020). |
| D-16 | Staging | Selected; BNCS confirmation pending | Compose is the demo and UAT environment. |
| D-17 | Results after data changes | Resolved | Runs immutable; matches v2.2 AC-18, AC-21. Not built yet. |
| D-18 | Tracking tool | Resolved | GitHub Issues + Projects. |
| D-20 | LLM | **None in v0.1** | Any future use is the optional, isolated §14.2 experiment after Must scope passes, with a §9 entry, Ajendra's review and BNCS approval. |
| TD-01 | Vector storage | Resolved (design); not built | pgvector column added only after D-11. This replaces the "D-12 vector storage" label once used in ARCHITECTURE §6.3. |
| TD-02 | Matching boundary | Resolved | Django owns data and persistence; the engine never touches the database. |
| TD-03 | Audit immutability | Resolved, implemented | App has no update/delete path; migration `audit/0002_enforce_audit_immutability.py` adds the trigger. |
| TD-12 | Dependabot | **Removed (coordinator decision)** | `.github/dependabot.yml` removed on 23 Nov 2026 by Aryan (commit `64f34e2`). No approval needed. Dependency vulnerabilities stay covered by `pip-audit` and `npm audit` in `security.yml`; upgrades are made by owner PRs. |
| TD-04 | Login throttling | **Open** | Previously recorded as "baseline throttling applied". No throttle settings exist in `config/settings.py`. Ajendra to decide. |
| TD-05 | Login CSRF | Resolved, implemented | Verified in the audit smoke test. |
| TD-06 | 401 vs 403 | Resolved, implemented | Verified: anonymous `/auth/me/` → 401 `not_authenticated`. |
| TD-07 | SPA catch-all | Superseded by TD-09 | |
| TD-08 | First administrator | Resolved, implemented | `create_platform_admin`; Compose bootstrap from `INITIAL_ADMIN_*`. Verified. |
| TD-09 | Single origin through Next.js | Resolved, implemented | Verified: `/api/*`, admin and static proxied; unknown `/api/*` returns Django JSON 404. |
| TD-10 | Next.js rendering boundary | Resolved — **check AUD-11** | `middleware.ts` cookie-presence redirect to be accepted as UX-only or removed. |
| **TD-11** | **FastAPI engine runtime** | **Implemented; approved with D-01 (BNCS, 30 Nov 2026)** | Separate `matching` Compose service on the internal network (`http://matching:8001`). Previously mislabelled "D-15" in AGENTS, ARCHITECTURE and this register. |

### 1.3 Pending decisions — escalation list

This is the list Aryan takes to BNCS. Order = urgency.

| # | ID | Question | Approver | Needed by | Blocks |
|---|---|---|---|---|---|
| 1 | D-25 | Confirm VBD + CPO as approver of record; adopt CRQ process | BNCS-PS | Overdue (was 23 Nov) | Closing D-22 to D-24 formally |
| 1a | D-27 | Approved field dictionaries vs v2.2: which governs for each DS-23 item? Also confirm the approval date of the three dictionaries | BNCS-PA | Before Gate 3 (Fri 4 Dec) | D-23 code alignment, NEW-04, ISSUE-030, Ready-gate fields for matching |
| 2 | D-22 | Five roles per v2.2, or CRQ for three? | BNCS-PA | Overdue (was 23 Nov) | Disposition permissions, AC-06, AC-22, SEC-01/02 |
| 3 | D-23 | v2.2 controlled values (other than category, now D-02) and Buyer Organisation, or CRQ? | BNCS-PA | Overdue (was 24 Nov) | Units, supplier types, demo dataset |
| 4 | D-24 | Opportunity pipeline (M8) in or out of MVP? | BNCS-PVL | Overdue (was 25 Nov); Gate 3 is 4 Dec | Week 6, Gate 3 |
| 5 | Gate 2 | Record the 20 Nov Gate 2 outcome, approver and conditions | Aryan records; BNCS confirms | Overdue | Gate evidence trail |
| 6 | TD-04 | Login throttling | Ajendra | Week 6 | Gate 4 security evidence |
| 7 | D-16 | Hosted staging optional | BNCS | Week 6 | — |
| 8 | D-07 | Opportunity stages (if M8 stays) | BNCS-PVL | Week 6 | M8 |
| 9 | D-11 | Remove the unrecorded embedding model default (not needed after D-21) | Alok + Ajendra | Week 6 | — |
| 10 | D-20 | LLM / optional AI experiment | BNCS | Week 7 at earliest | — |

**Decided since the last update (recorded 30 Nov 2026):** D-01 (stack approved by BNCS), D-02 (final five product categories from the BNCS-approved shortlist; CRQ-001), D-19 (revised timeline approved), D-21 (v2.2 deterministic rules engine; "semantic matching is mandatory" withdrawn), D-26 (match-run technical failure handling). TD-12: Dependabot removed by coordinator decision.

---

## 2. Risk register

| ID | Category | Risk | Impact | Likelihood | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|
| RSK-01 | Governance | Revised timeline (D-19) never formally approved | High | Medium | BNCS approved the revised timeline (recorded 30 Nov 2026) | Aryan | **Closed** |
| RSK-02 | Scope | v2.2 conflicts with the built architecture (matching, roles, values) cause rework; Week 5 ended with no match-run API and an engine still built around mandatory semantic scoring | **High** | **High** | D-21 decided (rules engine); D-22 and D-23 still open. Rules engine first, semantic code paths off | Aryan, Alok, Abhishek | Open |
| RSK-03 | Security | Anonymous privilege escalation through `register/` (AUD-01); plaintext passwords for admin-created users (AUD-15) | **Critical** | Was confirmed | Fixed in PRs #83 and #84 (merged via #109, 29 Nov); re-verified 30 Nov. Ajendra's formal retest record still to be added to the remediation register | Abhishek, Ajendra | **Mitigated** (retest record pending) |
| RSK-04 | Quality | Readiness and demand tests now exist (16 tests) but sit in `tests.py` files that `pytest` does not collect and CI does not run; CI also skips matching, engine and Ruff; 138 Ruff errors | High | High | Collect and run every suite in CI (ISSUE-045, NEW-10) | Abhishek, Harish, Alok | Open |
| RSK-05 | Integration | M6–M8 APIs still not built in Week 6 (M9 dashboard and M10 audit read APIs delivered in PR #110 on 1 Dec); Gate 3 is 4 Dec | **Critical** | High | Weekly integration plan ([INTEGRATION_PLAN §4](INTEGRATION_PLAN.md#4-week-6-integration-sequence-replanned-30-nov-2026)); D-24 to trim scope | Aryan | Open |
| RSK-06 | Demo | No reproducible synthetic demo dataset (v2.2 §3.2, AC-25) | High | Medium | `seed_demo` in `backend/` by Week 6 | Vishal, Harish | Open |
| RSK-07 | AI / data | Embedding model named in config without D-11 review; library missing from the image | Medium | Confirmed | D-21 decided: remove the default; semantic is not required | Alok, Ajendra | Open |
| RSK-08 | Architecture | CSRF/proxy breakage in demos | High | Low | Single-origin proxy verified on 21 Nov | Priyanka, Abhishek | Mitigated |
| RSK-09 | Contract | Stale OpenAPI and generated frontend types | Medium | Was confirmed 30 Nov | PR #110 regenerated `docs/api/openapi.yaml` and deleted `backend/openapi-schema.yaml`; on 2 Dec a fresh `manage.py spectacular` matches the committed file. Remaining: Priyanka regenerates `schema.d.ts` (NEW-17); Harish adds the CI drift check (ISSUE-045) | Abhishek, Harish, Priyanka | **Mitigated** |
| RSK-10 | Compliance UX | UI shows "Verified" and percentage scores that v2.2 forbids | High | Confirmed 30 Nov | Remove before Gate 3 | Priyanka | Open |
| RSK-11 | Data | Vishal's schema, seed and index work continues in the standalone `database/` project, which the running backend does not use | High | Confirmed 30 Nov | Fold one schema into `backend/` (ISSUE-042) | Vishal, Abhishek | Open |

---

## 3. Issue register

QA defects keep their QA IDs (`docs/qa/defects.md`). Audit findings use `AUD-xx` (details in the [audit](AUDIT_2026-11-21.md#4-findings-register)).

| ID | Sev. | Module | Issue | Owner | Raised | Resolved in | Status |
|---|---|---|---|---|---|---|---|
| QA-001 | High | M1 | Unauthenticated workspace rendered an empty shell before redirecting | Priyanka | Week 3 | PR #75 (`middleware.ts` 307 redirect) | Closed (retest by Harish pending) |
| QA-003 | Medium | M3 | Product price accepted without currency | Abhishek | Week 3 | PR #70 | Closed |
| QA-005 | Medium | M1 | CSRF failure returned HTML instead of JSON 403 | Abhishek | Week 4 | PR #70 | Closed |
| QA-006 | Medium | API | Unmatched `/api/` returned HTML 404 | Abhishek | Week 4 | PR #70; verified 21 Nov | Closed |
| QA-007 | Low | M4 | `status` / `workflow_state` aliasing for the frontend | Abhishek, Priyanka | Week 4 | PR #77 | Closed |
| QA-008 | Medium | M6 | Engine `/match` refuses to score with `v0-UNAPPROVED` criteria | Alok | Week 4 | — | Open (depends on D-21) |
| AUD-01 | Critical | M1 | Anonymous self-registration as `platform_admin` | Abhishek | 21 Nov | PR #83 (via #109, 29 Nov) | Closed; re-verified 30 Nov (routes absent). Ajendra retest record pending |
| AUD-15 | High | M1 | Django admin "Add user" stores plaintext passwords; `is_superuser` editable | Abhishek | 21 Nov | PR #84 (via #109, 29 Nov) | Closed; covered by `test_security_posture.py`. Ajendra retest record pending |
| AUD-02 | High | M6 | Matching architecture conflicts with v2.2 | Alok, Abhishek | 21 Nov | — | Open; **unblocked** by D-21 (30 Nov) |
| AUD-03 | High | M2 UI | "Verified" labels on Documents page (AC-09) | Priyanka | 21 Nov | — | Open |
| AUD-04 | Medium | M9 UI | Readiness % and "% Match" on dashboard | Priyanka | 21 Nov | — | Open |
| AUD-05 | High | QA | No readiness/demand backend tests; CI gaps | Abhishek, Harish, Alok | 21 Nov | Tests added in #101, #104 (via #109) | Partly fixed: tests exist but are not collected or run in CI (NEW-10) |
| AUD-06 | Medium | API | Stale `docs/api/openapi.yaml`; duplicate `backend/openapi-schema.yaml` | Abhishek | 21 Nov | PR #110 (`e5f9297`, merged 1 Dec) | Closed; re-verified 2 Dec (`spectacular` output matches `docs/api/openapi.yaml`; duplicate deleted). ISSUES.md ISSUE-018 |
| AUD-07 | Medium | M6 | Model named in `.env.example`; library not in image | Alok | 21 Nov | — | Open |
| AUD-08 | Medium | Data | No demo dataset / `seed_demo` in `backend/` | Vishal | 21 Nov | — | Open |
| AUD-09 | Medium | M6–M9 | Matching, audit, dashboard, opportunity APIs absent | Vishal, Abhishek, Alok | 21 Nov | PR #110 (audit and dashboard APIs) | Partly fixed (1 Dec): audit and dashboard APIs live; matching and opportunity APIs absent |
| AUD-10 | Low | Docs | Stale owner documents | Owners | 21 Nov | — | Open |
| AUD-11 | Low | Frontend | `middleware.ts` vs TD-10 | Priyanka | 21 Nov | — | Open |
| AUD-12 | Low | QA | v2.2 AC/SEC IDs not mapped | Harish | 21 Nov | — | Open |
| AUD-13 | Low | Product | `docs/product/` and Field Dictionary v1.4 missing | Adrika | 21 Nov | — | Open |
| AUD-14 | Low | Reports | Missing weekly reports | Members | 21 Nov | — | Open (see NEW-08) |

From 30 Nov 2026, new findings are raised and tracked per member in the root [`ISSUES.md`](../../ISSUES.md) (AGENTS.md §G). This table keeps the QA and AUD history.

---

## 4. Dependency register

| ID | Consumer → Provider | What is needed | Needed by | Status |
|---|---|---|---|---|
| DEP-01 | All matching work → BNCS | D-21 decision | 23 Nov | **Done** (recorded 30 Nov) |
| DEP-02 | Abhishek (role model) → BNCS | D-22 decision | 23 Nov | Waiting |
| DEP-03 | Vishal (models) → BNCS / Adrika | D-23 decision; field dictionary in `docs/product/` | 24 Nov | Waiting |
| DEP-04 | Abhishek (match orchestration) → Vishal | `MatchRun`, `MatchResult`, disposition models in `backend/` storing exact input and rules versions (AC-18) and a failure error reference (D-26) | 2 Dec | Not started (overdue) |
| DEP-05 | Abhishek → Alok | Engine request/response contract aligned to v2.2 §9 (Pass/Unknown/Fail, Met X of Y) and the D-26 failure contract (error reference, no partial output) | 2 Dec | Contract `0.2.0-proposed`; D-21 decided, rework not started |
| DEP-06 | Priyanka (matching, review, dashboard, audit screens) → Abhishek | Matching, disposition, dashboard (SCR-01) and audit-history APIs plus regenerated OpenAPI | 26 Nov – 1 Dec | **Partly done:** dashboard, audit-history and OpenAPI delivered in PR #110 (1 Dec); matching and disposition not started |
| DEP-07 | Harish (E2E, AC-25) → Vishal | Synthetic demo dataset and `seed_demo` in `backend/` | 2 Dec | Not started |
| DEP-08 | Gate 4 → Ajendra | AUD-01 retest; TD-04 decision; access matrix updated for D-22 | 9 Dec | Open |
| DEP-09 | Docs → Adrika | `docs/product/` field dictionary and workflow maps aligned to v2.2 | 27 Nov | Not started |

---

## 5. Interface contract register

| ID | Contract | Consumer ↔ Provider | Real endpoints (verified 21 Nov) | Status |
|---|---|---|---|---|
| IF-01 | Auth and session | Frontend ↔ Django (`accounts`) | `GET /api/v1/auth/csrf/`, `POST /login/` (429 `throttled` + `Retry-After` on >5 failed attempts/min per worker, up to `15/min` across 3 Gunicorn workers under `LocMemCache` pending shared `CACHES`; `TD-04`), `POST /logout/`, `GET /me/`, `/api/v1/auth/users/` (admin). The anonymous `register/`, `verify/` and `verify/status/` routes were removed in PR #83. | Active (429 in PR #108, pending Abhishek) |
| IF-02 | Supplier, product, evidence | Frontend ↔ Django (`registry`) | `/api/v1/suppliers/` (+ `{id}/complete/`, `{id}/archive/`), `/api/v1/products/`, `/api/v1/evidence/` | Active |
| IF-03 | China-readiness assessment | Frontend ↔ Django (`readiness`) | `/api/v1/assessments/` (+ `criteria/`, `{id}/submission-gate/`, `{id}/submit/`, `{id}/start-review/`, `{id}/request-information/`, `{id}/complete-review/`), `/api/v1/assessment-evidence/` | Active; in `docs/api/openapi.yaml` since PR #110. Question text not v2.2 §6 (NEW-23) |
| IF-04 | Buyer requirement | Frontend ↔ Django (`demand`) | `/api/v1/requirements/` (+ `{id}/mark-ready/`, `{id}/close/`) | Active; categories to align with D-02, other values under D-23 |
| IF-05 | Matching engine | Django (`apps/matching/integrations/ai_engine_client.py`) ↔ FastAPI (`ai_matching`) | `GET http://matching:8001/health`, `POST http://matching:8001/match` | Engine contract `0.2.0-proposed`; Django side has no API yet. Must move to the v2.2 rules contract (D-21) with the D-26 failure behaviour; bump the contract version |
| IF-06 | Audit events | Django apps ↔ `audit` | `apps.audit.services.record_event()` (internal); `GET /api/v1/audit/events/`, `GET /api/v1/audit/events/{id}/` (read, PR #110) | Active (write and read). `/audit` page (SCR-07) not yet wired |
| IF-07 | Dashboard | Frontend ↔ Django (`dashboard`) | `GET /api/v1/dashboard/summary/` (SCR-01 counts and work queue, PR #110) | Active (API). Frontend still reads `average_readiness` (ISSUE-025, NEW-02) |
| IF-08 | Match run, results, disposition | Frontend ↔ Django (`matching`) | Planned per SCR-05, SCR-06 | Not built |

---

## 6. Change request log (v2.2 §15.3)

A change request states the problem, proposed change, affected requirements, fields, screens, tests, security impact, effort and sprint impact. Aryan records it here. **No one implements it until the Product Authority marks it Approved.** Rejected or deferred requests stay in this log.

| ID | Raised | Title | Affects | Decision | Authority · date |
|---|---|---|---|---|---|
| CRQ-001 | 30 Nov 2026 | Pilot product categories | v2.2 §5.1 `category_code`; REQ and PRD category fields; §9.2 rule 2 (category fit); demo dataset | **Approved.** Category codes are the five shortlist categories (Agriculture & Food, Minerals & Metals, Marine Products, Chemicals, Petroleum Products), drafted by Adrika in the product shortlist research report. | BNCS · recorded 30 Nov 2026 |

---

## 7. Gate register

Gate dates follow the BNCS-approved revised timeline (D-19).

| Gate | Date (revised) | Exit focus | Evidence in repo | Recorded outcome |
|---|---|---|---|---|
| Gate 1 | Fri 6 Nov 2026 | Authorised user signs in, creates and retrieves a supplier and product end-to-end | Backend accounts/registry tests; [QA integrated execution, 16 Nov](../qa/execution-2026-11-16-integrated.md); audit smoke test 21 Nov | Demonstrated. **No signed gate record in `docs/governance/`**; to be added with approver. |
| Gate 2 | Fri 20 Nov 2026 | Fields, rules, criteria and interfaces approved before AI integration | v2.2 (16 Nov) supplies the rule baseline; M4 and M5 APIs live; review held 20 Nov (Aryan's report) | **Outcome not recorded.** Open conditions: D-21 to D-25, AUD-01. |
| Gate 3 | Fri 4 Dec 2026 | Priority journey works from access through audit review; feature freeze | — | Scheduled. **At risk:** no match-run or disposition API yet (RSK-05). Dashboard and audit-history APIs delivered in PR #110 (1 Dec) |
| Gate 4 | Fri 11 Dec 2026 | Critical issues closed; UAT, regression and residual-risk evidence | — | Scheduled. AUD-01 fixed (29 Nov); Ajendra's retest record needed. |
| Gate 5 | Fri 18 Dec 2026 | BNCS can run the demo, review evidence and continue the build | — | Scheduled |

---

## 8. Source discrepancy register

**DS-01 to DS-16 are defined in [MVP_FEATURES.md §11](../MVP_FEATURES.md#11-source-document-discrepancies)** and are not repeated here. The previous version of this register carried a different, conflicting DS list (for example its DS-03 and DS-05 had no basis in §11); that list is withdrawn. Discrepancies introduced by Baseline v2.2:

| ID | Documents | Discrepancy | Resolution |
|---|---|---|---|
| DS-17 | v2.2 §1, §3, §9 vs build manual §7 / ARCHITECTURE §6 | Rules-only, no weights, AI optional vs "bounded semantic signal" and mandatory semantic hybrid scoring | v2.2 governs its portion. Decide under D-21. |
| DS-18 | v2.2 §4 vs build manual §2 | Five roles vs three | v2.2 governs. D-22. |
| DS-19 | v2.2 §3, §15.2 vs build manual / MVP_FEATURES M8 | No opportunity pipeline in v2.2 Must scope | v2.2 is silent; D-24. |
| DS-20 | v2.2 §4.1 role names vs revised ownership | v2.2 names generic intern functions ("Project Manager Intern", "Data and AI Intern", "QA and Integration Intern"), not people | Revised ownership PDF governs people and roles (AGENTS.md §C). Map: Project Manager → Aryan; Product UX → Adrika; Frontend → Priyanka; Backend → Abhishek **and** Vishal (data model); Data and AI → Alok; Cybersecurity → Ajendra; QA and Integration → Harish. |
| DS-21 | v2.2 §2.2 vs `demand` model | Buyer Organisation as its own versioned-independently object vs a name field on the requirement | v2.2 governs. D-23. |
| DS-22 | Product shortlist research report vs v2.2 §5.1 and the `demand` code | The shortlist uses five categories (Agriculture & Food, Minerals & Metals, Marine Products, Chemicals, Petroleum Products); v2.2 §5.1 used three codes; `demand` uses seven. | **Resolved:** the shortlist is final (D-02, CRQ-001, BNCS). Code to be aligned (ISSUES.md NEW-04). |
| DS-23 | BNCS-approved field dictionaries (M2/M3 4 Nov; Buyer Requirement v1.4 11–13 Nov) vs Baseline v2.2 (16 Nov) | (1) **Supplier status:** Draft / Complete / Archived (dictionary, code) vs Draft / Active / Archived (SUP-012). (2) **Supplier Complete gate:** legal name, country, supplier type (dictionary, code) vs v2.2 required SUP fields that also include registered address, state/country, primary contact and contact email. (3) **Supplier type values:** open in the dictionary; code uses manufacturer / merchant exporter / trader; v2.2 §5.1 MANUFACTURER / TRADER / DISTRIBUTOR / AGENT / HYBRID. (4) **Mandarin:** `product_name_zh` + `short_description_zh` and Not provided / Provided – unreviewed / Reviewed (dictionary, code) vs `product_name_zh_draft` and CR-16 Not Available / Draft / Human Reviewed. (5) **Buyer organisation:** string on the requirement, no profile (v1.4 BUY-D01/D17, code) vs Buyer Organisation entity BYR-001–003 and REQ `buyer_id`. (6) **Ready for matching gate:** buyer name, target market, category, quantity + unit, delivery location, conditional price (v1.4 BUY-032, code) vs category, specification, quantity/unit and mandatory criteria (v2.2 §8.2). (7) **Target market** (v1.4 BUY-005, required for Ready) has no v2.2 field; v2.2 treats all demand as Chinese buyer demand (§1, BYR-003, REQ-015). (8) **Weights and scores:** `priority_weights` (v1.4 BUY-024, inactive until approved) and the M2/M3 Matching sheet's `match_score` and rules-only `fallback_used` (MAT-06, MAT-09) vs no weights (D-05), D-21 and D-26. (9) **Assessment product link:** optional/OPEN (M2/M3 REA-03) vs at least one product (ASM-003). (10) **Evidence:** presence and review status (EVD-08/09) vs nine evidence conditions (§7). (11) **Categories:** seven working groups (v1.4) vs five shortlist categories (D-02). | (11) **resolved** by D-02. (8) **resolved** by D-21 and D-26: the weight, score and fallback fields stay inactive. (1)–(7), (9), (10): **D-27** (BNCS), then D-23 for code values. Until decided, v2.2 governs new work; existing code is not changed before the decision. |
| DS-24 | Open-decision IDs inside the three workbooks vs the repository register | The workbooks number their own open decisions `D-01`… and `BUY-D01`…, which collide with repository `D-xx` IDs (for example workbook D-11 "Architecture/API contract" vs repository D-11 "embedding model"). | Workbook IDs are local. Cite them with the file name. Only REGISTERS §1 defines repository `D-xx`. Noted in [source-documents/README.md](../source-documents/README.md). |
