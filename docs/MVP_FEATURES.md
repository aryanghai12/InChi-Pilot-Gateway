# InChi Pilot Gateway v0.1 — MVP Feature Specification

| | |
|---|---|
| **Status** | Working baseline, status checked on 2 Jan 2027 at `b1220f8` plus PR #220. **Matching acceptance criteria approved by BNCS on 30 Dec 2026** (APR-20, [30 Dec record](governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)). **For the China-readiness and matching portion, [Baseline v2.2](source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) (BNCS, 16 Nov 2026) governs and overrides this document where they conflict.** On `main` with automated tests: M1 to M7, M9 and M10. M8 has no backend and is Phase 2 (D-24, approved 23 Dec). Live demonstration and UAT are outstanding, and BNCS has not accepted the MVP (Gate 5). Decisions: [§12](#12-open-decisions) and [`governance/REGISTERS.md`](governance/REGISTERS.md). Dates follow the revised timeline, approved by BNCS (D-19, recorded 30 Nov 2026). Matching follows the v2.2 deterministic rules engine (D-21) and the match-run failure rule D-26 (recorded 30 Nov 2026), as clarified by BNCS on 8 Dec 2026 (neutral deterministic ordering, no semantic similarity; [record](governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)) and 11 Dec 2026 (configuration directions CFG-01 to CFG-12; [record](governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)), and by the v1.3 confirmation of 14 Dec 2026 (Agriculture & Food only, with cumin seeds and black pepper; conditions v1.3-C1 to C8; [record](governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md)). |
| **Prepared** | 28 October 2026 (revised Week 1). Scope alignment: 3 November 2026. Week 4 audit and Baseline v2.2 alignment of status, sources and decisions: 21 November 2026 ([audit](governance/AUDIT_2026-11-21.md)). BNCS decisions D-19, D-21 and D-26, and the M6-AC5 correction: 30 November 2026. BNCS matching decisions (D-04, D-05, D-21, D-26 reconfirmed; D-28 AI boundary; D-29 opened) and the banners in M6 and §7: 8 December 2026 (Aryan, change record). BNCS matching-configuration directions, D-25 and the D-02 approval date (19 November 2026): 11 December 2026 (Aryan, change record). BNCS confirmation of Configuration Request v1.3 (active category, product types, conditions v1.3-C1 to C8) and the M6 banner: 14 December 2026 (Aryan, change record). Decision closure draft, 17 December 2026 (Aryan, change record; [record](governance/BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md)): D-22, D-09, D-23, D-27, D-14, D-16, D-20, D-24, D-07 and the D-03 CR-05 point as built. **BNCS response of 23 December 2026** (Aryan, change record; [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)): those points are approved through request v1.2; decisions on APR-15, 17, 18, 19, 42, 43 and 45 and gate outcomes added. **BNCS response of 30 December 2026** (Aryan, change record; [30 Dec record](governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md)): M6, M7, M9, M11-AC4, M11-AC8, §1 to §3, §6 and §7 now carry the approved Annex A as amended (APR-20, NEW-15); D-30 and the appointments recorded. |
| **Product documents** | [User guide, workflow states and field dictionary](product/README.md) (drafts, 2 Jan 2027) |
| **Maintained by** | Aryan Ghai (coordination and change record). Requirement content: Adrika T Kumar. Material changes need BNCS approval. |
| **Applies to** | Every contributor and every AI coding agent working in this repository. See [`../AGENTS.md`](../AGENTS.md). |

## How to read this document

Every statement is one of four kinds. Where it matters, it is tagged:

| Tag | Meaning |
|---|---|
| **[SRC]** | Set by the project source documents listed below. |
| **[REC]** | Recommended by the feature audit (28 Oct 2026). Recommendations that touch scope or business rules need BNCS confirmation. Purely technical recommendations are decided in [ARCHITECTURE.md](ARCHITECTURE.md). |
| **[REPO]** | Checked against this repository. |
| **[OPEN]** | Needs a business decision from BNCS. Each one has a `D-xx` reference in [§12](#12-open-decisions). Technical decisions and their status are recorded in [ARCHITECTURE.md §9](ARCHITECTURE.md#9-technical-decision-record). |

**Source documents reviewed** (all located in [`docs/source-documents/`](source-documents/)):

| File | Used for | Notes |
|---|---|---|
| [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) | **Governing BNCS decisions** for readiness, evidence, buyer requirements, matching rules, explanation, disposition, roles and permissions, acceptance criteria AC-01–AC-25, security tests SEC-01–SEC-06, change control | 16 Nov 2026, Product Authority VBD + CPO. Overrides earlier documents for its portion. Conflicts with the built design: DS-17 to DS-21, D-21 to D-25. |
| [`InChi_Pilot_Gateway_Build_Manual.pdf`](source-documents/InChi_Pilot_Gateway_Build_Manual.pdf) | Scope, components, governance, AI and security rules, acceptance gates | Baseline requirements (roles and dates superseded). See [§11](#11-source-document-discrepancies). |
| [`InChi_Pilot_User_Delivery Ownership (revised).pdf`](source-documents/InChi_Pilot_User_Delivery%20Ownership%20(revised).pdf) | **Source of truth for current roles** (effective 26 Oct 2026) | Page 4 of 6 of "User Journey and Build Ownership". |
| [`InChi_Pilot_Build Sequence Timeline (revised).pdf`](source-documents/InChi_Pilot_Build%20Sequence%20Timeline%20(revised).pdf) | **Current week-by-week duties and dates** (26 Oct to 18 Dec 2026) | Pages 5 to 6 of the same document. |
| [`InChi_Pilot_User_Journey_Proposed.pdf`](source-documents/InChi_Pilot_User_Journey_Proposed.pdf) | Eight-stage journey and per-stage owners | Pages 1 to 3 of the same document (effective 26 Oct 2026). |
| [`InChi_University_Collaboration_Internship_Program.pdf`](source-documents/InChi_University_Collaboration_Internship_Program.pdf) | Programme objective, modules, AI framework, success metrics | Internship brief and evaluation standards. |
| [`InChi_Mapped_Website_Feature_Blueprint.pdf`](source-documents/InChi_Mapped_Website_Feature_Blueprint.pdf) | Proposed pages, fields, states and acceptance criteria (v1.0, 27 Oct 2026) | Audited in [§9](#9-feature-blueprint-audit). |

**Not available:** `InChi_Internship_Role_Assignment_Brief.pdf` is not in the repository. The original role assignment was therefore checked only through the build manual's role table, which shows the pre-swap assignments.

**Repository state [REPO] (2 January 2027, `main` at `b1220f8` plus PR #220):** M1 to M5, M6 (match runs with authorised retry), M7 (dispositions), M9 and M10 have APIs, screens and automated tests. M8 has a screen but no API. The engine is the v2.2 rules engine, contract `0.8.0`, rules `v2.2-rules-r8`. The four approved attributes are built but switched off. Until BNCS activates them (D-29, APR-14), every specification criterion is Unknown, so a live run cannot return ELIGIBLE. Test results and open work: [`ISSUES.md`](../ISSUES.md).

---

## 1. Purpose and target users

InChi Pilot Gateway v0.1 is a **private, controlled internal web application** for authorised BNCS Biz N Consumer Solutions Pte Ltd users [SRC]. It helps them:

- organise supplier and product information,
- assess supplier readiness for China-related market development,
- capture buyer requirements,
- get explainable supplier matches, in a neutral order, that a human reviews, and
- follow the recorded decisions with a dashboard and an audit history.

It is a **supervised, demonstrable, non-production pilot**. It is not a public marketplace and not a production trade platform [SRC].

**What the pilot must prove [SRC, build manual §2]:** can an authorised BNCS user create a supplier and product, complete a China-readiness assessment, capture a buyer requirement, receive an explainable match, record a human disposition, view the dashboard and review a reliable audit history, without the platform presenting AI output as an autonomous commercial decision?

**Target users [SRC]:** internal BNCS users only, in three roles: Platform Administrator, Commercial Analyst and Reviewer/Approver. See [§5](#5-user-roles-and-permission-matrix).

**Not a public website.** The blueprint's title says "Website", but its sitemap describes the authenticated application. No public informational website or public marketplace is in scope [REC, consistent with SRC]. The login page is the only screen that unauthenticated visitors can see.

---

## 2. Scope and limitations

### In scope for v0.1 [SRC]

1. Authentication and role-based access control, enforced by the backend.
2. Supplier and product registry, with create, view, edit, search and filter.
3. A structured China-readiness assessment with missing-information indicators and human review.
4. Buyer requirement capture, separating mandatory eligibility criteria from preferences (no weights).
5. Explainable matching: a candidate prefilter, fixed mandatory rules, preferences for eligible candidates, explanations and warnings.
6. Human review and a recorded disposition for each match.
7. An opportunity pipeline with a small set of approved states. **Moved to Phase 2 (D-24, APR-10, approved 23 Dec 2026), and not built:** Baseline v2.2 §3 and §15.2 end MVP scope at disposition and history.
8. A dashboard computed from stored records.
9. Audit history for material changes, reviews and decisions.
10. Security testing, QA, UAT evidence, documentation and a repeatable demo setup.

### Explicitly out of scope [SRC unless marked]

- Public launch, production operation, or any claim of production readiness.
- A public marketplace, public supplier self-registration, external supplier self-service, or external buyer accounts.
- Payments, escrow, transaction settlement, contracting, purchase orders, or automated negotiation.
- Legal, regulatory, tax, customs or market-entry certification or interpretation.
- A complete Mandarin user interface, or machine translation that is not reviewed.
- Real personal data, client-confidential files, production credentials, or third-party data without written approval.
- Unapproved third-party integrations, mobile apps, microservices beyond the approved baseline, or additional product modules.
- Live chat, notifications, logistics booking and marketplace mechanics [REC; blueprint §2 already flags these].

### Limitations to state openly

- Matching output is **decision support only**. A result is not a certainty, a compliance judgement or a guarantee of commercial fit [SRC].
- Readiness criteria, eligibility rules and disposition labels follow Baseline v2.2 and the later BNCS directions (D-03 to D-06). There are no weights. The attribute dictionary (D-29) is **conditionally approved** (31 Dec 2026) and stays inactive until BNCS activates it. Unapproved values stay marked `UNAPPROVED`. The permission matrix as built (D-09) is approved.
- The app uses synthetic data only. Results on synthetic data do not show performance on real data.
- The internship does not provide penetration-test certification or production security assurance [SRC].

### Build risks and required guardrails [SRC, build manual §8]

The Build Manual identifies 13 build risks and mandates specific guardrails for each. This specification embeds these controls directly across its modules, definitions of done, and governance rules:

| # | Build risk [SRC §8] | Required guardrail [SRC §8] | MVP control & evidence mapping |
|---|---|---|---|
| 1 | **Scope creep** | Do not expand into a public platform, supplier self-service, payments, mobile applications or unapproved integrations. Substitute scope rather than stacking it. | Explicitly out-of-scope list (§2); [DEFERRABLE] tags; Phase 2 backlog (§10); PR review rule (AGENTS.md §B rule 2). |
| 2 | **Late integration** | Connect workstreams progressively and demonstrate the integrated product every Friday. Do not wait until Week 8. | Weekly gates (§13); mandatory Friday integrated demonstrations with linked evidence; shared integration ownership (AGENTS.md §C). |
| 3 | **Unclear commercial rules** | Adrika documents proposed rules; BNCS approves material readiness, eligibility, scoring and opportunity policy before implementation. | [OPEN] decision tags (D-03 to D-07 in §12); `UNAPPROVED` configuration placeholders in code; no invented business logic (AGENTS.md §B rule 9). |
| 4 | **Unsupported AI recommendations** | Use approved fields, explanations, warnings, evaluation and human disposition. Fail explicitly on error. | M6 deterministic rules engine (§7, D-21); Python-based explanations (M6-AC3); synthetic evaluation pack (M11-AC8); explicit failure handling with no fallback engine (M6-AC5, D-26). |
| 5 | **Misleading match scores** | Do not present similarity or weighted scores as certainty, legal approval or guaranteed commercial fit. | Clear UI disclosure (M6-AC3); limitations stated openly (§2); no scores, weights or percentages; results labelled as decision support only. |
| 6 | **Weak data quality** | Validate required fields, controlled values, record status and missing information before matching. | Server-side validation gates on supplier (M2-AC2), product (M3-AC2), readiness (M4-AC1), and requirement (M5-AC2). |
| 7 | **Access-control failure** | Design and test least privilege, object-level checks, denied actions, revocation and role-sensitive workflows early. | M1 authentication and RBAC; deny-by-default policy (`accounts/policy.py`); object-level checks; negative permission tests (M11-AC9). |
| 8 | **Audit gaps** | Design audit events with the core workflows; do not bolt them on after feature completion. | M10 append-only audit events emitted within the same atomic transaction as every material create, edit, status change, review and disposition. |
| 9 | **Bilingual-scope drift** | Support approved structured Mandarin-ready fields only. Do not promise a full bilingual product within the internship. | English-first UI; structured Mandarin-ready fields with translation status (M3-AC4, D-14); full bilingual UI deferred (§2, DS-08). |
| 10 | **Late QA** | Acceptance criteria and tests start in Week 1 and grow with every integrated feature. | Traceable test strategy from Week 1 (Harish); test coverage required per PR (AGENTS.md §B rule 6); M11-AC2 traceability matrix. |
| 11 | **Weak documentation** | Update handover artefacts continuously; do not reconstruct them in Week 8. | Mandatory continuous documentation per workstream (§7, M11); five explicit document types updated weekly; six handover packs (§10). |
| 12 | **Blocked work** | Escalate after 24 hours with the dependency owner and decision required clearly named. | 24-hour blocker escalation rule in team channel tagging Aryan and dependency owner (AGENTS.md §B rule 14); stand-up reporting. |
| 13 | **Prototype treated as production** | Use synthetic data, non-production environments and explicit limitation statements. | Strictly synthetic seed data, described and without a numerical quota (DS-32); local Compose reference environment; honest limitations register (§2, M11-AC5). |

**Governance rules explicitly enforced [SRC §6, §8, §11]:**
- **Integrated product demonstration every Friday:** 90-minute Sprint Review and live demonstration against the stated weekly exit focus.
- **Escalation of blockers after 24 hours:** Blockers exceeding 24 hours must be raised in the team channel tagging Aryan Ghai and the dependency owner.
- **Correct escalation of material decisions:** Interns do not decide product policy, scope changes, stack changes, security risk or release alone; business matters escalate to BNCS, technical stack deviations to mentor.
- **Synthetic data and non-production limitations:** No real personal, customer or confidential third-party data; non-production status stated on all screens and documentation.
- **Continuous documentation and QA:** Handover packs and test traceability are maintained every sprint, not reconstructed at the end.

### If delivery gets tight [REC]

This list consolidates the eight-stage journey (§3) into delivery priorities. It does **not** replace the journey, which remains the demo script and the acceptance path.

Protect the central workflow first:

1. Login and backend-enforced permissions.
2. Supplier and product records.
3. Readiness assessment and human review.
4. Buyer requirement capture.
5. Rules-based matching.
6. Human disposition.
7. Basic dashboard, audit history, testing and handover.

Cut extras before any of these. Items tagged **[DEFERRABLE]** in the modules below are the first to cut:

- duplicate warnings (M2-AC4),
- list pagination UI (M2, M3),
- clickable dashboard metrics (M9),
- audit filters by actor and date (M10).

Deferring one of these is recorded in the decision register by Aryan. It does not need BNCS approval, because none of them is a business rule.

Never cut:

- the underlying audit events,
- essential permission checks,
- the matching safeguards (M6-AC1, M6-AC2, M7-AC5),
- human review.

The Phase 2 list (§10) holds ideas for later, not extra obligations.

---

## 3. End-to-end user journey

From the user journey document and build manual [SRC]. Owners come from the revised ownership pages.

| # | Stage | User action | Platform response | Primary build owners | Support and control | Exit evidence |
|---|---|---|---|---|---|---|
| 1 | Access workspace | Sign in and enter a role-aware workspace | Authenticates, applies permissions, records session activity | Abhishek, Priyanka | Ajendra (access risk), Harish (allowed and denied paths) | Approved roles sign in. Denied actions fail safely and leave an audit record. |
| 2 | Register supplier and product | Create supplier and product records with supporting evidence metadata | Validates fields, stores structured data, writes an audit event | Priyanka, Abhishek, Vishal | Adrika (fields, workflow), Ajendra (data protection), Harish (CRUD, permissions) | An authorised user creates, retrieves, edits and searches a valid record. |
| 3 | Assess China readiness | Complete the assessment and resolve missing information | Applies approved rules, shows gaps, routes for review | Adrika, Priyanka, Abhishek | Vishal (evidence storage), Alok (rule design), Harish and Ajendra (quality, control cases) | The assessment produces a traceable status and blocks incomplete progression. |
| 4 | Capture buyer requirement | Record demand, eligibility conditions and priorities | Validates and versions the requirement for matching | Adrika, Priyanka, Abhishek | Vishal (data contracts), Alok (match inputs), Harish (workflow boundaries) | The approved requirement is complete, versioned and ready for matching. |
| 5 | Generate match | Run matching for a ready requirement | Prefilter with exclusion reasons, mandatory rules, preferences for eligible candidates, neutral order, rules version. A technical failure gives a failed run without results | Alok | Vishal (retrieval, storage), Abhishek (orchestration), Adrika, Ajendra, Harish (meaning, risk, quality) | Each candidate has the expected findings and result. A failed run has no results. |
| 6 | Review and decide | Compare candidates, inspect reasons, record a disposition | Shows explanations, warnings and missing data. Captures the human decision and reason. | Adrika, Priyanka, Abhishek | Alok (explanations), Vishal (stores inputs and decisions), Harish and Ajendra (misuse, denied access) | The Reviewer can explain each result and records a traceable decision. |
| 7 | Manage opportunity | Convert an accepted match into an opportunity | Tracks stage, owner, next action, due date and history | Priyanka, Abhishek, Vishal | Adrika (states), Harish (transitions), Aryan (integration governance) | An accepted match becomes an opportunity and moves through approved states. **Phase 2 (D-24, APR-10); not built, so not part of the demonstration.** |
| 8 | Monitor and audit | Review dashboard status, unresolved items and audit trail | Aggregates metrics from stored records, preserves traceability | Vishal, Priyanka | Abhishek (secures queries), Harish (reconciles), Aryan (governance), Ajendra (security evidence) | Dashboard figures match source records. Audit shows who changed what and when. |

**Final demo script [SRC, build manual §10]:** stages 1 to 6 and 8 in order, plus one denied-permission case and one failed match run with an authorised retry (D-26). Stage 7 is Phase 2 (D-24). What must be shown live: M11-AC4.

---

## 4. MVP modules

Module IDs (`M1` to `M11`) and acceptance-criterion IDs (`M2-AC3`) are stable. Use them in issues, PRs, tests and the traceability matrix.

> [!IMPORTANT]
> **Baseline v2.2 alignment pending (owner: Adrika; change record: Aryan).** Baseline v2.2 adds its own acceptance criteria (AC-01–AC-25) and security tests (SEC-01–SEC-06), field IDs (SUP, PRD, BYR, REQ, ASM, EVD, MCH, DSP) and screens (SCR-01–SCR-07). Where a module below conflicts with v2.2, **v2.2 governs**. M6 and M7 carry the wording BNCS approved on 30 Dec 2026. The three-role matrix (CRQ-002) and M8 in Phase 2 (D-24) are approved (BNCS, 23 Dec 2026). See the [gap analysis](governance/AUDIT_2026-11-21.md#3-baseline-v22-gap-analysis). Harish maps AC/SEC IDs to `M#-AC#` in `docs/qa/traceability.md`.

### M1 — Authentication and role-based access

| | |
|---|---|
| **What** | Login and logout, session handling, protected routes and APIs, role-aware navigation, access-denied state, admin-managed internal users, login and denied-access events in the audit log. |
| **Why** | Stage 1. It is a precondition for every other module and for least-privilege access [SRC]. |
| **Owner** | Abhishek (auth, RBAC, object-level checks). Priyanka (login UI, route guards, role-aware navigation). Ajendra (review and negative tests). |
| **Depends on** | Permission matrix (§5, D-09), the custom `User` model with `role` (Vishal, Abhishek). |
| **Decided (D-12)** | Django session auth with CSRF. Three fixed roles today, one role per user (v2.2 defines five; three approved as built, D-22, APR-01). The anonymous self-registration endpoint (AUD-01) and the plaintext-password defect (AUD-15) were fixed on 29 Nov 2026 (PRs #83, #84). A Platform Administrator creates and deactivates users and resets passwords in a restricted Django admin. No self-registration, email password reset or SSO. |

| ID | Acceptance criterion |
|---|---|
| M1-AC1 | A valid user of each role signs in and sees only the navigation and actions their role permits. |
| M1-AC2 | Unauthenticated requests to any protected page or API are rejected. No protected data is returned. |
| M1-AC3 | A permitted UI action that is blocked server-side returns a structured 403. Direct API calls cannot bypass role or object-level checks. |
| M1-AC4 | Deactivating a user ends their access on the next request. |
| M1-AC5 | Successful logins, failed logins and denied actions create audit events, with no passwords or tokens logged. |
| M1-AC6 | No credentials or secrets are in source control. Configuration comes from environment variables. |

**Verify:** automated allowed and denied tests per role and endpoint (Harish), a negative-test pack including object-ID tampering (Ajendra), and the demo's denied-permission case.

### M2 — Supplier registry

| | |
|---|---|
| **What** | Supplier list (search by name, filter by status, country and category, sort), create, edit and save draft, detail page with products, evidence metadata and history. **[DEFERRABLE]** pagination UI and duplicate warning. |
| **Why** | Stage 2 and Component 1 [SRC]. |
| **Owner** | Priyanka (UI), Abhishek (APIs, validation), Vishal (schema, search, constraints), Adrika (fields, required-at-which-step rules). |
| **Depends on** | Field dictionary v1 (Adrika), M1, audit storage (M10). |
| **Simplifications [REC]** | No separate supplier review workflow; review happens in M4. Record status: `Draft`, `Complete` (required fields present, checked by the system) and `Archived`. **[DEFERRABLE]** Duplicate check uses normalised legal name plus country, and warns without blocking or merging. **[DEFERRABLE]** Pagination UI: if deferred, the list endpoints return a page size that covers the whole seed dataset (for example 100), and a test shows no seed records are hidden. Evidence is **metadata only** (type, description or reference, status, expiry date). File uploads are Phase 2 (D-10, resolved). Contact details are synthetic. |

| ID | Acceptance criterion |
|---|---|
| M2-AC1 | An Analyst can save a draft with only the draft-minimum fields. The record gets a stable, immutable ID and appears in the list. |
| M2-AC2 | Marking a supplier `Complete` fails with field-specific messages when required fields are missing. |
| M2-AC3 | Search and filters return the correct records on the seed dataset. An empty result shows guidance, not an error. |
| M2-AC4 **[DEFERRABLE]** | A likely duplicate (same normalised name and country) shows a warning. Nothing is merged or deleted silently. |
| M2-AC5 | Evidence status shows "provided", not "verified", unless a reviewer has recorded verification. |
| M2-AC6 | Each create, edit, status change and archive writes an audit event with actor, time and changed fields. |
| M2-AC7 | Saving over a newer version is rejected with a conflict message. Nothing is silently overwritten. |

**Verify:** API and UI tests on the seed data, plus audit-event assertions.

### M3 — Product catalogue

| | |
|---|---|
| **What** | Products linked to one supplier. List with search and filter. Create, edit, detail. Core commercial fields (category, description, MOQ with unit, indicative price range with currency, capacity with unit, lead time, certifications). |
| **Why** | Stage 2. Products are the matching candidates [SRC]. |
| **Owner** | Same as M2. |
| **Depends on** | M2, pilot sector and category list (D-02). |
| **Simplifications [REC]** | One pilot sector with a small controlled category list. Specifications are a few typed fields plus free text; no per-category dynamic form builder. No product-level review workflow. Optional Mandarin-ready fields (name, short description) with a translation status of `Not provided`, `Provided – unreviewed` or `Reviewed` (D-14). |

| ID | Acceptance criterion |
|---|---|
| M3-AC1 | A product cannot be saved without a link to an existing supplier the user may access. |
| M3-AC2 | Numeric fields need an explicit unit or currency. Unknown values are stored and shown as unknown, never as zero or a default. |
| M3-AC3 | Product search and filters work on the synthetic seed dataset (no numerical quota, DS-32). |
| M3-AC4 | Mandarin-ready fields show their translation status. Unreviewed text is never labelled as verified. |
| M3-AC5 | Material product changes write audit events. |

### M4 — China-readiness assessment

| | |
|---|---|
| **What** | A fixed, versioned question set per supplier. Answers with evidence references. A computed missing-information list with corrective-action text. Submit for review. The reviewer records the outcome and reason, or returns the assessment for more information. History is kept. |
| **Why** | Stage 3 and Component 1 [SRC]. |
| **Owner** | Adrika (questions, missing-info states, criteria draft for BNCS approval), Priyanka (UI), Abhishek (workflow, transitions), Vishal (storage), Alok (rule inputs, normalisation). |
| **Depends on** | Approved readiness questions, criteria and outcome labels (D-03). M2. |
| **Simplifications [REC]** | The question set is versioned seed or configuration data, with no questionnaire-builder UI. States: `Draft`, `Submitted`, `More information required`, `Reviewed` (resubmitting moves the assessment back to `Submitted`). Three separate values: **completeness** (computed), **status** (workflow) and **outcome** (set by a human, from approved labels). No in-app policy register; Adrika keeps that as a document. |

| ID | Acceptance criterion |
|---|---|
| M4-AC1 | Submission is blocked while mandatory questions are unanswered, and the missing items are listed. |
| M4-AC2 | A complete assessment is **not** automatically "China-ready". Only a reviewer sets the outcome. |
| M4-AC3 | Only a Reviewer/Approver can record an outcome or request more information, and a reason is required. The API enforces this. |
| M4-AC4 | Resubmission keeps prior answers, review comments and outcomes in history. |
| M4-AC5 | Submitted-by, submitted-at, reviewed-by, reviewed-at, outcome and reason are stored and audited. |
| M4-AC6 | The assessment records which question-set version it used. |
| M4-AC7 | **(BNCS, 30 Dec 2026, APR-47, AC-07, AC-08.)** The backend refuses `READY_FOR_MATCHING` while CR-05 is unanswered (an explicit "None" is an answer), or while **mandatory** evidence is missing, expired or in an unresolved discrepancy. Submission with CR-05 blank stays allowed. The Reviewer can always choose Information Required. Expired optional evidence is flagged and does not block. A discrepancy does not block when it is reflected in the outcome, or resolved with a recorded reason and an audit event. Only approved evidence mappings are used. *Built for CR-05 and the evidence of CR-14 (PR #202). No mapping per product is approved yet, so none is checked (NEW-49).* |

### M5 — Buyer requirement capture

| | |
|---|---|
| **What** | Requirement form: buyer organisation name and market, product category, specification text, quantity and unit, target price range and currency, required certifications, delivery location and date, lead time, notes. Each criterion is marked **mandatory** or **preference**. A completeness gate before matching. Versioning. |
| **Why** | Stage 4 and Component 2 [SRC]. |
| **Owner** | Adrika (fields, rules draft), Priyanka (UI), Abhishek (APIs, versioning, gate), Vishal (storage), Alok (confirms match inputs). |
| **Depends on** | Approved eligibility criteria (D-04), buyer representation (D-13), requirement approval step (D-15). |
| **Simplifications [REC]** | Buyer details are fields on the requirement, with no buyer accounts or profiles. States: `Draft`, `Ready for matching`, `Closed`. A version number increases on each edit after `Ready for matching`, and each match run stores the version it used. |

| ID | Acceptance criterion |
|---|---|
| M5-AC1 | Mandatory criteria and preferences are visibly and structurally distinct in the UI, API and stored data. |
| M5-AC2 | A requirement cannot be marked ready, or matched, while mandatory inputs are missing. Errors are field-specific. |
| M5-AC3 | Editing a ready requirement creates a new version. Earlier match runs still reference the version they used. |
| M5-AC4 | Only criteria types from the active approved criteria version can be selected. |
| M5-AC5 | Create, edit and status changes are audited. |
| M5-AC6 | **(BNCS, 30 Dec 2026.)** A missing or invalid product type blocks Ready for Matching. A defect in a supplier's evidence never blocks an otherwise valid buyer requirement. |

### M6 — Explainable matching

| | |
|---|---|
| **What** | Run matching for a ready requirement. The process is in [§7](#7-matching-process). Candidates are grouped by result in a neutral order, and each finding has a reason. Candidates left out by the prefilter are listed with the reason. |
| **Why** | Stage 5 and Component 2 [SRC]. |
| **Owner** | Alok (matching workflow services in `apps/matching/`, FastAPI matching engine `ai_matching/`: rules, explanations, evaluation), Abhishek (orchestration API, failure handling), Vishal (database-level candidate queries and optimization, database models, migrations, schemas, and storage of runs, results and versions). |
| **Depends on** | M3, M4, M5, approved criteria (D-04) and the attribute dictionary (D-29, APR-14, **conditionally approved** 31 Dec 2026, not active). |
| **Simplifications [REC]** | Synchronous run with no job queue. Run status: `Completed` or `Failed`. The candidate is a product together with its supplier. |

> **BNCS decisions recorded 8 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-08_MATCHING.md)); change record by Aryan.** Background to the criteria below: (1) *replaced on 11 Dec, see below*; (2) partial supplier specifications are **Unknown**; missing, expired or discrepant evidence stays **Information Required**; (3) eligible results are in **neutral deterministic order**: no weights, hybrid score, ranking by preference count, semantic similarity, derived score or confidence percentage (D-05), so nothing is ranked or scored; (4) **semantic similarity is not approved** and the embedding model (D-11) is closed, so no semantic comparison exists; (5) category-specific technical attributes come only from the **BNCS-approved dictionary** (D-29, not yet approved).
>
> **BNCS directions recorded 11 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md)).** These apply to M6 and M7 now:
> - **Who enters a run (CFG-05):** Active suppliers, non-archived products, and a latest Review Complete assessment with `READY_FOR_MATCHING`. Others are reported as not included and get no eligibility result.
> - **Requirement not ready:** a blocked precondition with no run, not a failed result.
> - **Fail (CFG-02):** automatic for structured, comparable contradictions. Missing data, free text and incompatible values stay Unknown.
> - **Evidence (CFG-01):** Self-Declared passes only where the criterion permits it; unverified documents satisfy presence only; missing, expired or discrepant mandatory evidence is Unknown unless an authorised Reviewer confirms an objective failure with a reason and an audit event.
> - **Price (CFG-07):** supplier minimum above the buyer's maximum is Fail, supplier maximum within it is Pass, overlap is Unknown.
> - **Capacity (CFG-08), units (CFG-03), lead time (CFG-09), countries (CFG-12):** monthly capacity against a one-month quantity; five approved units; whole calendar days; ISO alpha-2 codes; nothing is converted or silently mapped.
> - **Export and language (CFG-10):** no such criterion is mandatory for the MVP.
>
> **BNCS confirmation of v1.3, 14 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md), Mohan Das, confirmed with comments).** It applies to M5, M6 and M7 now:
> - **Demonstration scope (CFG-04):** Agriculture & Food only (`AGRICULTURE_FOOD`), with product types cumin seeds (`CUMIN_SEEDS`) and black pepper (`BLACK_PEPPER`). No second category; the other four approved categories are Phase 2.
> - **Readiness per product (C1):** the candidate's readiness is the latest Review Complete assessment **linked to that product**, not the supplier's latest.
> - **Requirement gate (C2, C3):** there is no "Not Ready" status. Any requirement that is not `READY_FOR_MATCHING` is blocked before a run is created. A mandatory evidence criterion without an accepted assurance level blocks Ready for Matching; if one reaches evaluation it is Unknown.
> - **Inactive categories (C4):** candidates and requirements in Phase 2 categories are excluded or blocked with a recorded reason, never given a Category Fail.
> - **Active supplier (C5):** `Complete` counts as Active for the MVP only, through a versioned mapping.
> - **Attributes (C6):** only after BNCS approves a dictionary with stable IDs for cumin seeds and black pepper.
> - **Acceptance (C8):** PR #130 merged, rules and contract versions finalised, and post-merge regression evidence for PASS, FAIL, UNKNOWN and D-26.

> **BNCS decisions, 23 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)).** They are approved; what is still to build is in ISSUES.md:
>
> - **Built since 14 Dec:** the v1.3 engine rules (PRs #130, #140), the Ready gate (#138), stored runs with candidates left out and authorised retry (#148), and Reviewer-confirmed evidence failure (#151, #153).
> - **Product type (APR-42):** always mandatory and matched exactly; a different, invalid or missing product code gives Fail. Built: on `main` since PR #165 (23 Dec).
> - **Assurance level (APR-15):** `presence` or `source_check` is always required on a mandatory evidence criterion; `declaration_permitted` is a separate Yes or No. Built (PRs #178, #183, #186).
> - **Confirmed evidence failure (APR-43, amended):** it applies only to that evidence record, its supplier or product, tested lot, validity period and the requirements that rely on it. Built (PRs #178, #182, #185; the tested lot in PRs #210 and #214). **Clarified 25 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md)):** with several documents of one type, FAIL only when every one has a confirmed failure in scope; a document with one cannot satisfy the criterion; the failure stays with the record after expiry or a date correction, and a renewed document is a new record; each confirmation applies to the one requirement the Reviewer names.
> - **Laboratory reports (APR-45):** valid for 90 days from the test date, measured to the matching evaluation date. Built (PRs #210, #214, #215). **Final codes, 31 Dec 2026 ([record](governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) §2):** missing gives `MISSING_EVIDENCE`, expired gives `EVIDENCE_EXPIRED`, wrong lot or subject gives `EVIDENCE_SCOPE_MISMATCH`, all UNKNOWN; a future test date is invalid. Which attributes need a report waits for BNCS activation (APR-14).

> **Acceptance wording approved, 30 Dec 2026 (APR-20; [30 Dec record](governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md), Mohan Das).** The criteria below are Annex A as amended by BNCS and replace the earlier text about ranking, weights and semantic scores. They are for the existing build and its test evidence, and add no scope. Approval of the wording is not acceptance of the build.

| ID | Acceptance criterion |
|---|---|
| M6-AC1 | **Ready gate and mandatory evaluation.** An evaluation is created only for a `READY_FOR_MATCHING` requirement; any other status is refused before a run is created. The approved prefilter applies, using the latest Review Complete assessment linked to the exact product. Excluded candidates get an exclusion reason, not a result. Mandatory criteria are evaluated before preferences. Any mandatory FAIL gives `NOT_ELIGIBLE`; no FAIL but at least one UNKNOWN gives `INFORMATION_REQUIRED`; all PASS gives `ELIGIBLE`.<br>**Confirmed evidence failure.** It applies only to the named evidence record, its supplier or product, the tested lot where applicable, and the named buyer requirement and criterion. It does not lapse on expiry or date correction, and its history is kept. The applicable evidence set is defined by matching subject, criterion, evidence type, lot and assurance; documents of the wrong scope are not in it. Valid replacement evidence may satisfy the criterion, unless another independent mandatory rule fails. If nothing satisfies it, the result is FAIL only when the set is not empty and every item in it has a confirmed failure; otherwise it is UNKNOWN. Expired but unconfirmed evidence neither satisfies the criterion nor counts as a confirmed failure. |
| M6-AC2 | An unknown value on a mandatory criterion is **not** a pass. The candidate is `INFORMATION_REQUIRED`, and the missing information is named. |
| M6-AC3 | Each evaluated candidate shows PASS, FAIL or UNKNOWN for every mandatory criterion, the overall result, the reasons and the supplier's readiness status. Preferences are shown only for `ELIGIBLE` candidates, as MET, NOT_MET or UNKNOWN and "Met X of Y". They never change the result or the order. No score, rank or percentage is shown. |
| M6-AC4 | Zero eligible candidates is shown honestly. Other candidates are never promoted to fill the list. |
| M6-AC5 | **(BNCS, D-21 and D-26; confirmed 30 Dec 2026.)** When the engine cannot complete deterministic rule evaluation, the system (1) marks the run `Failed`; (2) preserves the exact input and rules versions; (3) records an audit event with an error reference; (4) shows a safe failure message; and (5) permits an authorised retry. It must not produce a partial or other eligibility result, bypass a mandatory rule, use a fallback or alternative engine, or record a disposition. |
| M6-AC6 | **Traceability (APR-46).** `MatchRun` is the batch and each `MatchResult` is one immutable evaluation, with distinct IDs. Kept: the exact requirement, supplier, product and evidence state; the dictionary, contract and rules versions; timestamps, findings, explanations and disposition history. The full requirement version is stored. References to supplier and product versions are enough only if those versions cannot be overwritten and stay retrievable. Updates, archiving and a database restore do not change historical results. A retry creates a new record and audit event; the failed one stays unchanged. Completed independent evaluations stay intact, and the batch status discloses failures. *Built (PRs #204, #207, #214); Albert's verification is open (NEW-50).* |
| M6-AC7 | **Evaluation evidence.** For each case the evidence records: criterion ID and rule version; the approved expected value or range, vocabulary, operator, unit, precision and tolerance where applicable; the synthetic input and evidence state; the expected finding and overall result; the observed result; and the test reference. No unapproved tolerance, conversion or scoring is introduced. |

### M7 — Human review and disposition

| | |
|---|---|
| **What** | For each evaluated candidate, a Reviewer records a disposition (`ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION` or `REJECT`) with a mandatory reason. |
| **Why** | Stage 6. AI advises and people decide [SRC]. |
| **Owner** | Adrika (vocabulary, result language), Priyanka (UI), Abhishek (disposition API, permissions), Vishal (storage), Alok (explanations shown). |
| **Depends on** | M6. Vocabulary and deciding role are decided (D-06, APR-03). |
| **Simplifications [REC]** | Three outcomes. Until a Reviewer decides, the result has no disposition. No second-reviewer step. A disposition can be changed, but only by a new audited disposition; history is never overwritten. |

| ID | Acceptance criterion |
|---|---|
| M7-AC1 | Only a Reviewer can record a disposition. The interface and the API both enforce this. |
| M7-AC2 | Actor, timestamp, outcome, mandatory reason, batch and result IDs, requirement ID and version, and rules version are recorded and audited. A new disposition supersedes the current one without overwriting history. |
| M7-AC3 | The UI shows success only after the server confirms. A failed save never shows a match as accepted. |
| M7-AC4 | The system never sets a disposition automatically. |
| M7-AC5 | `ACCEPT_FOR_FOLLOW_UP` needs an `ELIGIBLE` candidate from a completed evaluation. **If material inputs or rules have changed since, a current evaluation is required first.** `HOLD_FOR_INFORMATION` and `REJECT` need a human decision and a reason. *Built (PR #211).* |

*Approved by BNCS on 30 Dec 2026 (APR-20, A6).*

### M8 — Opportunity pipeline

> [!IMPORTANT]
> **Phase 2 (D-24, APR-10; approved by BNCS, 23 Dec 2026)** ([record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)). No backend, API or stored data exists for M8. Baseline v2.2 §3 and §15.2 end the Must scope at disposition and history. The opportunity stages (D-07) wait with it. The module text below is kept as the Phase 2 starting point. The `/opportunities` screen must not be presented as a working feature.

| | |
|---|---|
| **What** | Create an opportunity **only** from an `Accepted` disposition. Fields: owner, stage, links to supplier, product, requirement and match, next action, due date, notes and activity entries, closure outcome and reason. List view with stage, owner and blocked filters. |
| **Why** | Stage 7 and Component 3 [SRC]. |
| **Owner** | Priyanka (UI), Abhishek (API, transitions), Vishal (storage), Adrika (stages, rules). |
| **Depends on** | M7, approved stages (D-07). |
| **Simplifications [REC]** | Proposed stages: `Initial contact`, `Clarification`, `Commercial discussion`, `Closed`, plus a `Blocked` flag with reason. Closure outcome: `Won`, `Lost` or `Withdrawn`. No kanban board, RFQ, quotation, sample or PO tracking. |

| ID | Acceptance criterion |
|---|---|
| M8-AC1 | An opportunity cannot be created from a match that is not accepted, through either the UI or the API. |
| M8-AC2 | Only approved stage transitions are allowed. Each records actor and time in history. |
| M8-AC3 | Closing needs an outcome and reason. Open, blocked and closed opportunities are visually distinct. |
| M8-AC4 | The opportunity detail links back to its supplier, product, requirement and match run. |
| M8-AC5 | One accepted disposition creates at most one opportunity [REC, unless BNCS approves otherwise under D-07]. A second create attempt is rejected and points to the existing opportunity. |

### M9 — Dashboard

| | |
|---|---|
| **What** | Counts from stored records: suppliers and products by status, assessments by status and outcome, requirements by status, match runs and dispositions. A "needs attention" list (assessments awaiting review, pending dispositions). **[DEFERRABLE]** Each figure links to the filtered list behind it. |
| **Why** | Stage 8 and Component 3 [SRC]. |
| **Owner** | Vishal (reporting queries), Abhishek (dashboard API, access scoping), Priyanka (UI), Adrika (metric definitions). |
| **Depends on** | M2 to M7, metric definitions (D-08). |
| **Simplifications [REC]** | Current-state counts only. No trend charts, time-series analytics, conversion funnels or exports. |

| ID | Acceptance criterion |
|---|---|
| M9-AC1 | Every figure matches a direct query on the seed dataset (reconciled by Harish). |
| M9-AC2 | Each metric has a written definition (source, filter, exclusions). |
| M9-AC3 | No metric is fabricated or hard-coded. An empty dataset shows zeros with guidance. |
| M9-AC4 | Dashboard data respects the viewer's permissions. |

### M10 — Audit history

| | |
|---|---|
| **What** | An append-only audit event for each material action: actor, timestamp, action, object type and ID, outcome, reason where applicable, and before/after values for changed material fields. History tab on record detail pages, which is mandatory. An audit view filtered by record. **[DEFERRABLE]** Filters by actor and date range. |
| **Why** | Auditable material action is a core principle and is in every component's Definition of Done [SRC]. |
| **Owner** | Vishal (storage, immutability, queries), Abhishek (emits events from every workflow), Priyanka (history and audit views), Ajendra (integrity review). |
| **Depends on** | Built **with** M1 to M8, not afterwards [SRC]. |

| ID | Acceptance criterion |
|---|---|
| M10-AC1 | Every action listed as material in M1 to M8 produces exactly one audit event. |
| M10-AC2 | The application cannot update or delete audit events. |
| M10-AC3 | Audit events never contain passwords, tokens, secrets or unnecessary personal data. |
| M10-AC4 | Audit visibility follows the permission matrix (D-09). |

### M11 — Security, QA, documentation and demo setup

| | |
|---|---|
| **What** | Threat model, data classification, access-control matrix, secrets handling, dependency and configuration checks, negative tests, remediation register (Ajendra). Test strategy, traceability, automated regression, UAT, QA report (Harish). Containerised local setup, synthetic seed data (no numerical quota, DS-32), demo runbook, six complete handover packs (all owners, coordinated by Aryan). |
| **Why** | Component 4 [SRC]. Seed volumes come from the internship brief's success metrics [SRC]. Handover packs and demo script come from Build Manual §10 [SRC]. |
| **Owner** | Ajendra (security pack), Harish (QA and UAT pack), Alok (AI evaluation pack), Adrika (product and UX pack), Abhishek (backend technical handover), Priyanka (frontend technical handover), Vishal (data pack), Aryan (governance pack, demo runbook and handover index). |
| **Depends on** | M1 to M10 complete; all workstream documentation current. |

| ID | Acceptance criterion |
|---|---|
| M11-AC1 | No Critical unresolved defect of any type exists at final acceptance (Build Manual §9). In addition, per Gate 4 criteria, no Critical unresolved access-control defect remains. |
| M11-AC2 | Each M1 to M10 acceptance criterion maps to at least one test or a documented manual check, with recorded results in the QA traceability matrix. |
| M11-AC3 | A new contributor can start the full stack locally and load the synthetic seed data from the README instructions alone. **No numerical quota (BNCS, 31 Dec 2026, DS-32):** record the size, version, origin and coverage of the data, and the cases it does not cover. |
| M11-AC4 | **(BNCS, 30 Dec 2026, APR-20.)** The live demonstration uses live interface actions on synthetic cumin seed and black pepper records. It shows the approved journey end to end, candidate exclusions, **all three eligibility outcomes**, findings, preferences for eligible candidates only, a human disposition and audit retrieval. It also shows a D-26 failure with an authorised retry, one denied-permission case, and retrieval of a historical result after an input update. Stored fixture results and screenshots alone do not count. A recording may accompany the handover while BNCS attendance is pending. *A live `ELIGIBLE` result needs active dictionary attributes (APR-14, conditionally approved 31 Dec 2026, built and switched off; NEW-54).* |
| M11-AC5 | The known-limitations register and the Phase 2 backlog exist, are documented truthfully and are reviewed by BNCS. |
| M11-AC6 | The **Technical Handover pack** is delivered and verified: git repository with all feature branches merged to `main`, tagged final build (`v0.1-pilot`), README setup guide, architecture diagram, service boundaries, environment variable reference (`.env.example`), local and staging run guides, OpenAPI specification (`docs/api/openapi.yaml`), integration contracts, authentication/RBAC notes, database schema, migrations, seed data, data dictionary, verified backup/recovery guide, known limitations, unresolved defects, carry-forward backlog and dependency inventory. |
| M11-AC7 | The **Product and UX Pack** is delivered and verified: approved user journeys, workflow states, field dictionary with validation rules, usability and accessibility audit findings, user guidance, known UX limitations, Phase 2 UX backlog, and weekly review logs of perceived speed and obvious bottlenecks. |
| M11-AC8 | **(BNCS, 30 Dec 2026, APR-20.)** The **Matching Rules Evaluation Pack** is delivered: rules and contract versions, synthetic dataset and its origin, expected and observed findings and outcomes, limitations, and executed tests for: exact match; comparable contradiction; missing, invalid and non-comparable input; unit mismatch; inactive category; product-type failure; missing assurance; scoped confirmed failure; wrong-lot and expired evidence; prefilter exclusion; and D-26 failure with retry. It makes no AI, semantic, weighted-score, ranking, confidence or fallback claims. |
| M11-AC9 | The **Security Pack** is delivered and verified: threat model covering the required attack vectors, data-flow view, data classification, access-control matrix, dependency scan (`pip-audit`, `npm audit`), configuration review, application test evidence, remediation register, secure staging checklist (status marked pending per D-16), and formal residual-risk statement. |
| M11-AC10 | The **QA and UAT Pack** is delivered and verified: requirements-to-test traceability matrix, functional, integration, regression and end-to-end test results, defect status register with severity classifications and retest evidence, formal UAT records, final QA recommendation, and repeatable demonstration script. |
| M11-AC11 | The **Programme Governance Pack** is delivered and verified: sprint backlog and milestone status, risk register, issue register, dependency register, decision register, API contract and integration issue register, weekly reports, evidence index, and Phase 2 backlog. |

**Live pilot demonstration script [SRC, build manual §10].** The 8-step demo is the final acceptance demonstration. It runs stages 1 to 6 and 8 in order, with the cases in M11-AC4. Stage 7 is Phase 2 (D-24), and there is no fallback engine (D-26).

**Handover packs [SRC, build manual §10].** Each pack is a mandatory deliverable. Aryan maintains the master handover index (`docs/governance/handover-index.md`) linking to every artefact:

| Pack [SRC §10] | Required contents | Lead owner | Reviewer |
|---|---|---|---|
| **1. Technical Handover** | Repository with merged branches and tagged final build; setup instructions; architecture diagram, service boundaries, environment variables and local/staging run guide; API documentation, integration contracts and auth/RBAC notes; database schema, migrations, seed data, data dictionary and backup/recovery guide; known limitations, unresolved defects, carry-forward backlog and dependency inventory. | Abhishek (backend), Priyanka (frontend), Vishal (data) | Ajendra, Aryan |
| **2. Product and UX Pack** | Approved user journeys and workflow states; field dictionary and validation rules; usability and accessibility findings; user guidance, known experience limitations and Phase 2 recommendations; weekly perceived speed and obvious bottleneck review records. | Adrika | Aryan, Priyanka |
| **3. Matching Rules Evaluation Pack** | The contents in M11-AC8, plus failure modes and improvement recommendations. (The build manual calls it "AI Evaluation Pack".) | Alok | Adrika, Harish, Ajendra |
| **4. Security Pack** | Threat model and data-flow view; data classification and access-control matrix; dependency, configuration and approved application-test evidence; remediation register, secure staging checklist (status pending per D-16) and residual-risk statement. | Ajendra | Abhishek, Vishal, Aryan |
| **5. QA and UAT Pack** | Requirements-to-test traceability; functional, integration, regression and end-to-end results; defect status, retest evidence and known limitations; UAT record, final QA recommendation and repeatable demonstration script. | Harish | Aryan, Adrika |
| **6. Programme Governance Pack** | Backlog and milestone status; risk, issue, dependency and decision registers; API contract and integration issue register; weekly reports, evidence index and Phase 2 backlog. | Aryan | All members |

**Documentation required per workstream [SRC, build manual §7].** Handover cannot be reconstructed in Week 8. Every workstream must continuously update and maintain:
1. **README, setup or operating note:** Precise setup and operational commands for the workstream's components.
2. **Architecture, workflow, data or design note:** Structural explanation of the models, APIs, flows or rules implemented.
3. **Known limitations, unresolved issues and carry-forward items:** Transparent logging of defects, edge cases and deferred capabilities.
4. **Test, evaluation, review or security evidence:** Verifiable test runs, scan outputs, review logs or evaluation metrics.
5. **Handover notes:** Notes sufficient for an incoming engineer to understand, run, maintain and extend the work.

**Performance, backup and staging verification [SRC §7, §9, §10]:**
- **Perceived speed and bottleneck checks:** Verified during weekly sprint review demonstrations to ensure interactive responsiveness (Build Manual §7).
- **Backup and recovery:** PostgreSQL backup and restore procedure (`pg_dump -Fc` / `pg_restore`) documented and demonstrated on seed data by Vishal in Week 6 (Build Manual §5, §10).
- **Staging and secure staging checklist:** No hosted staging is planned for the pilot (D-16, APR-08, approved). If provided, Ajendra executes the secure staging checklist before staging is used. The containerised Docker Compose stack remains the authoritative reference demo and UAT environment.

---

## 5. User roles and permission matrix

### Roles [SRC: build manual §2]

| Role | Purpose |
|---|---|
| **Platform Administrator** | Manages approved internal users, their roles and the pilot configuration that is needed. |
| **Commercial Analyst** | Creates and maintains supplier, product, readiness and buyer-requirement information, and reviews match results. |
| **Reviewer / Approver** | Reviews material readiness, matching and opportunity decisions within the controlled workflow. |

The blueprint proposes a fourth role, *Read-only Auditor*. It is not in the build manual and is **not included** [REC]. Add it only if BNCS asks. No other roles are planned.

**Authentication** establishes who the user is. **Authorisation** decides what that user may do with a specific record. The **backend is the only authority** for both. The frontend hides actions only for usability.

> [!IMPORTANT]
> **Three roles, approved as built (D-22, D-09; APR-01, APR-02; BNCS, 23 Dec 2026).** The three roles above come from the BNCS build manual §2. Baseline v2.2 §4 has five; the difference is approved as **CRQ-002** (APR-12). v2.2's Data Contributor and Analyst map to the Commercial Analyst, and the Viewer has no MVP role. **The matrix below is approved as implemented in `policy.py`**; the opportunity entries are inactive (Phase 2) ([record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md)).
>
> Where `backend/apps/accounts/policy.py` differs from a cell below, the code shows what is built: only the Reviewer records dispositions; the Analyst or Administrator records evidence conditions; only the Administrator sees the full audit history.

### Permission matrix [approved as built: D-09, APR-02, 23 Dec 2026]

Key: **V** view · **C** create · **E** edit · **S** submit / mark ready · **R** review / decide · **M** manage · — no access

| Object / action | Platform Administrator | Commercial Analyst | Reviewer / Approver |
|---|---|---|---|
| Internal users and role assignment | V C E M (deactivate) | — | — |
| Active criteria / question-set version (read-only in UI) | V | V | V |
| Supplier records | V | V C E S (archive) | V |
| Product records | V | V C E | V |
| Evidence metadata | V | V C E | V, mark verified [OPEN] |
| Readiness assessment | V | V C E S | V R (outcome, request more info) |
| Buyer requirement | V | V C E S, close | V, approve for matching only if D-15 requires it |
| Run matching | — | C (run) | C (run) |
| Match results | V | V | V |
| Match disposition | V | Comment / recommend [OPEN] | R (record disposition) |
| Opportunity (inactive: Phase 2, D-24, no routes) | V | V C E (stage, notes, next action) | V E, close [OPEN] |
| Dashboard | V | V | V |
| Audit history | V (all) | V (on records they can view) [OPEN] | V (all) |

Points covered by D-09, with what is built today:

1. **Separation of duties.** Should a Reviewer be blocked from reviewing an assessment they submitted? Recommended: yes. **Built:** self-review is blocked.
2. **Administrator scope.** Should the Platform Administrator be kept out of commercial edits? Recommended: yes, for least privilege. **Built.**
3. **Disposition authority.** May an Analyst record dispositions, or only a Reviewer? Recommended: only a Reviewer. **Built** (APR-03).
4. **Audit visibility.** Who can see which audit events? **Built:** Administrator all; Analyst and Reviewer business-record events only.

**Implementation rule until D-09 is decided** (in force). The table is a recommendation [REC], and `[OPEN]` marks the entries where the recommendation itself is uncertain.

- Access control is **deny-by-default**: anything not explicitly granted is refused.
- The **entire** matrix is implemented as one policy module (`backend/apps/accounts/policy.py`, ARCHITECTURE.md §5). No role check is hard-coded anywhere else. The `UNAPPROVED` marker was removed in PR #179.
- Entries without `[OPEN]` are implemented as recommended, so the journey can be built and tested. D-09 was recorded on 23 Dec 2026, so they are approved.
- `[OPEN]` entries and the four open points above use the most restrictive reasonable option (for example, only a Reviewer records dispositions, no self-review, Administrator has no commercial edits, Analysts see audit events only on records they can view).
- Every PR that adds or changes a policy entry lists it.
- APR-01 and APR-02 are approved. The `opportunity` entries are marked `INACTIVE: Phase 2 (D-24), no routes`. Harish updates the traceability of AC-22 and SEC-01/02 to three roles.
- The backend enforces the rules regardless of what the frontend shows.

Rules, weights and question sets have no editing UI in the MVP. They change only through versioned configuration, after BNCS approval and a reviewed PR [REC].

---

## 6. Core data entities

Requirements-level only. Vishal owns the physical schema, migrations and data dictionary. Field meanings come from Adrika's field dictionary, and engineers must not invent them [SRC]. The BNCS-approved field dictionaries are in [`source-documents/`](source-documents/README.md): M2/M3 (`DOC-20261104-WA0000.xlsx`, 4 Nov), Buyer Requirement v1.4 (11–13 Nov) and v1 (29 Oct, historical). Where they conflict (DS-23), the values as built are approved under D-27 (APR-05); v2.2 governs any new work beyond them.

| Entity | Key relationships | Notes |
|---|---|---|
| User | has one Role | Internal accounts only. Status active or deactivated. |
| Supplier | 1 → many Product, many EvidenceItem, many ReadinessAssessment | Record status separate from readiness outcome. |
| Product | many → 1 Supplier | Explicit units and currency. Optional Mandarin-ready fields with translation status. |
| EvidenceItem | belongs to a Supplier or Product | Metadata only (D-10). "Provided" is not "verified". |
| ReadinessQuestionSet | versioned; 1 → many questions | Seed or configuration data, approved by BNCS. |
| ReadinessAssessment | many → 1 Supplier; uses one QuestionSet version; 1 → many answers and review records | Completeness, status and outcome kept separate. |
| BuyerRequirement | versioned; 1 → many Criterion; 1 → many MatchRun | Buyer organisation stored as fields (D-13). |
| Criterion | belongs to a BuyerRequirement version | Type `mandatory` or `preference`. References an approved criterion definition. |
| Rules and contract version | recorded with each MatchRun | Versioned rules, no weights. Runs also store the contract version, and the dictionary version while the dictionary is active (PR #207). |
| MatchRun | many → 1 BuyerRequirement version; 1 → many MatchResult | The batch: status, engine, rules version, actor, timestamps, candidates left out. |
| MatchResult | many → 1 MatchRun; references Product and Supplier | One immutable evaluation: findings per criterion, result, preferences, explanation, warnings. |
| MatchDisposition | many → 1 MatchResult (history kept) | Outcome, reason, actor, time. |
| Opportunity (Phase 2, not built) | created from an accepted MatchDisposition | Stage, owner, next action, due date, blocked flag, outcome. |
| OpportunityActivity (Phase 2, not built) | many → 1 Opportunity | Notes, interactions, stage changes. |
| AuditEvent | references any material object | Append-only. |

---

## 7. Matching process

Wording approved by BNCS on 30 December 2026 (APR-20, [30 Dec record](governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §6). It replaces the earlier pipeline with semantic, scoring and ranking steps, which was withdrawn (D-05, D-21, D-28) and is not built. Implementation: [ARCHITECTURE.md §6](ARCHITECTURE.md#6-matching-implementation).

1. **Requirement gate.** Accept only a `READY_FOR_MATCHING` requirement with an active category, a valid `product_type_code` (`CUMIN_SEEDS` or `BLACK_PEPPER`) and an accepted assurance level for each mandatory evidence criterion. Otherwise no run is created.
2. **Prefilter.** Leave out inactive suppliers, products and categories, and products without the required latest Review Complete assessment. Record the reason. An excluded candidate gets no result. **A candidate is never left out only because its product type is missing, invalid or different.**
3. **Product type.** Exact match, always mandatory. Missing gives `PRODUCT_TYPE_MISSING`; invalid or different gives `PRODUCT_TYPE_MISMATCH`; both are FAIL and `NOT_ELIGIBLE`. This is the definitive APR-42 rule. *Built, with both codes (PRs #206, #214).*
4. **Mandatory rules.** Evaluate the approved criteria. A comparable contradiction may FAIL where the approved rule says so. Missing, invalid, expired or non-comparable information is UNKNOWN, unless a Reviewer confirmed a failure in scope (M6-AC1).
5. **Laboratory evidence.** Older than 90 calendar days, counted from the test date to the evaluation date: `EVIDENCE_EXPIRED`. A different tested lot: `EVIDENCE_SCOPE_MISMATCH`. Both are UNKNOWN. Missing evidence keeps its own code. *Built (PRs #210, #214, #215).*
6. **Result.** Any mandatory FAIL gives `NOT_ELIGIBLE`; otherwise any UNKNOWN gives `INFORMATION_REQUIRED`; all PASS gives `ELIGIBLE`.
7. **Preferences.** For `ELIGIBLE` candidates only: MET, NOT_MET or UNKNOWN, and "Met X of Y". They never affect the result or the order.
8. **Order.** `ELIGIBLE`, `INFORMATION_REQUIRED`, `NOT_ELIGIBLE`; within each group by supplier ID, then candidate ID. No scores, ranks or percentages.
9. **Store and audit.** Store the run, results, exact input and rules versions, findings and reasons, and write the audit event (M6-AC6).
10. **Human decision.** A Reviewer records the disposition (M7). No LLM or other AI takes part (D-20, D-21).

**Technical failure (D-26).** The run is marked `Failed` with its versions, an audit event and an error reference; the user sees a safe message, and an authorised user may retry. There is no partial result, rule bypass, fallback engine or disposition (M6-AC5).

**Evaluation [SRC].** Alok and Harish build a synthetic evaluation set with expected outcomes. It covers expected matches, false matches, missed matches, missing data, manipulated input, and explicit service failure. Report results as observed on that set. Do not claim accuracy beyond it.

**Not allowed [SRC].** The engine must not approve suppliers, interpret law or regulation, set commercial policy, or present a result as certainty. Rules are versioned and frozen after Week 7 validation.

---

## 8. Cross-cutting expectations

| Area | Expectation |
|---|---|
| **Validation** | Validate on the server; client-side validation only helps usability. Field-specific messages. Controlled values for enums, units and currency. Draft-minimum and required-at-submission rules come from the field dictionary. |
| **Errors** | One structured error format across the API (code, message, field errors, correlation ID). No stack traces or internal details sent to the client. |
| **UI states** | Every data view handles loading, empty, error, access-denied and success. Workflow views also show conflict and a failed run [SRC; no fallback, D-26]. |
| **Concurrency** | A version check on edits. A stale save returns a conflict and never silently overwrites. |
| **Audit** | Designed with each workflow (M10). Append-only. No secrets in logs. |
| **Security** | Least privilege. Object-level authorisation on every record endpoint. Negative tests from Week 2. Secrets only in environment variables or approved secret storage, with `.env` files git-ignored. Dependency and configuration checks with tracked remediation. The threat model covers broken access control, insecure direct object access, session abuse, unsafe input, prompt or input manipulation, data leakage and insecure configuration [SRC]. |
| **Data** | Synthetic or explicitly approved data only. No real personal data, identity documents or production credentials [SRC]. |
| **Accessibility & Performance** | Keyboard use, labels, contrast, focus, readable responsive layouts [SRC]. Check perceived speed and obvious bottlenecks during weekly demonstrations [SRC, build manual §7]. |
| **Backup & Recovery** | Database backup and restore procedures (`pg_dump -Fc` / `pg_restore`) documented and verified with synthetic data [SRC, build manual §5, §10]. |
| **Testing** | Unit tests next to the code, owned by the component owner. Integration and API tests for every endpoint, including denied paths. A small end-to-end suite for the demo journey. Regression runs before each Friday review. |
| **Development AI** | Contributors stay accountable for AI-generated output. Do not paste confidential material into public AI services [SRC]. |

---

## 9. Feature blueprint audit

Audit of `InChi_Mapped_Website_Feature_Blueprint.pdf` (v1.0, 27 Oct 2026) against the build manual, the internship brief, the revised journey, ownership and timeline, and the repository. All decisions are **[REC]**.

**Overall finding.** The blueprint is careful about scope. It already rules out a public marketplace, checkout, payments, chat and logistics, and it labels unapproved rules as open. Its main risk is **breadth**: nine navigation areas, a seven-state assessment workflow, separate review workflows for suppliers and products, notifications, exports, an in-app policy register, a board view and a fourth role. Together these would roughly double the screens and transitions without adding to what the pilot must prove. It also uses the superseded 19 Oct to 11 Dec dates.

| # | Blueprint feature (section) | Decision | Rationale |
|---|---|---|---|
| 1 | Public informational website (implied by the title) | **REMOVE FROM MVP** | No source requests a public site. The pilot is a private internal application. The only unauthenticated screen is login. |
| 2 | Secure login/logout, role-aware navigation, backend-enforced permissions (§4) | **KEEP** | Stage 1 and a core principle. → M1 |
| 3 | Fourth role "Read-only Auditor" (§4, US-06) | **REMOVE FROM MVP** | Not in the build manual. Reviewer and Admin can view audit history. Add only if BNCS asks. |
| 4 | Nine-section left navigation (§2) | **SIMPLIFY** | Use Dashboard, Suppliers (with products), Readiness, Requirements, Matching, Opportunities, Audit, and Users (Admin only). "Reports" merges into Dashboard. |
| 5 | Top bar notifications and task indicator (§2) | **DEFER TO PHASE 2** | Needs a notification model. The dashboard's "needs attention" list covers the pilot. |
| 6 | Help navigation, Pinduoduo-style rules pages (§2, §17) | **SIMPLIFY** | Inline field guidance and help text only. |
| 7 | Loading, empty, error, denied and success states for every view (§4, §15) | **KEEP** | Required by the build manual's UX section. |
| 8 | Dashboard task queue and metric filters (§4, §12) | **SIMPLIFY** | Current-state counts plus a "needs attention" list. No time windows, trends or charts. → M9 |
| 9 | Supplier list with search, filters, sort and pagination (§5) | **KEEP** (bounded) | Component 1 DoD. Keep the filters few. The pagination UI is deferrable. → M2 |
| 10 | Save draft (§5, US-01) | **KEEP** | Cheap, and stops incomplete data looking complete. |
| 11 | Evidence/documents section with uploads (§5, §6) | **SIMPLIFY** | Metadata only (type, reference, status, expiry). File upload adds storage, malware and access-control risk. Resolved under D-10; uploads are Phase 2. |
| 12 | Separate supplier and product review workflows with review history (§5, §6, §14) | **SIMPLIFY** | Review happens once, at the readiness assessment. Supplier and product use Draft, Complete and Archived. Removes two review queues. |
| 13 | Extended company fields such as address, registration reference and contact (§5, §13) | **SIMPLIFY** | Keep only fields that matching, readiness or the demo need. Contact data stays synthetic. Adrika confirms. |
| 14 | Duplicate warning (§5) | **SIMPLIFY** | Normalised name and country check, warning only. No merge tool. |
| 15 | Category-specific conditional product fields (§6) | **SIMPLIFY** | One pilot sector (D-02), a few typed fields plus text. No dynamic form engine. |
| 16 | Product re-review triggers (§6) | **REMOVE FROM MVP** | There is no product review workflow once #12 is simplified. |
| 17 | Readiness questionnaire, missing-info list, corrective actions (§7) | **KEEP** | Stage 3 and Component 1. → M4 |
| 18 | Seven-state assessment workflow (§7, §14) | **SIMPLIFY** | Four states: Draft, Submitted, More information required, Reviewed. Resubmission returns to Submitted, so "Resubmitted" and "Under review" add nothing. |
| 19 | Four separate concepts: completeness, progress, outcome, review status (§7) | **SIMPLIFY** | Three: completeness (computed), status (workflow), outcome (human). Progress is the status. |
| 20 | "Configurable questionnaire" (journey, stage 3) | **SIMPLIFY** | Versioned seed or configuration data. No builder UI. |
| 21 | In-app China-market policy register (§7, §22) | **DEFER TO PHASE 2** | Valuable, but as a maintained document now (Adrika). Building it in-app is a separate product. |
| 22 | Buyer requirement with mandatory vs preference criteria (§8) | **KEEP** | Component 2 DoD. → M5 |
| 23 | Requirement owner assignment (§8) | **SIMPLIFY** | Owner defaults to the creator and can be edited. No assignment workflow. |
| 24 | Requirement versioning after matching (§8) | **KEEP** (simple) | Needed for traceable runs. A version number plus the stored version on each run. |
| 25 | Matching run status: queued, running, completed, failed, partial, fallback (§9, §14) | **SIMPLIFY** | Run synchronously: Completed or Failed. No fallback status (D-26). A queue is unnecessary at pilot volume. |
| 26 | Ranked candidates with eligibility, score, explanation, evidence links, warnings (§9) | **KEEP** | The core of the pilot. → M6 |
| 27 | Honest zero-results; distinguish ineligible, not assessed, insufficient data (§9) | **KEEP** | Prevents false confidence. → M6-AC2, AC4 |
| 28 | Run record with versions (§9) | **KEEP** | Build manual AI governance. → M6-AC6 |
| 29 | Side-by-side candidate compare view (§2, §10) | **SIMPLIFY** | A score breakdown per candidate in the results view. Multi-select compare goes to Phase 2. |
| 30 | Disposition: accept, reject, hold/defer, request more info (§10) | **SIMPLIFY** | Accepted, Rejected, On hold, each with a reason. "Request info" is On hold with a reason. Vocabulary under D-06. |
| 31 | Confirmation for consequential actions; success only after server confirms (§10) | **KEEP** | Cheap, and prevents false states. |
| 32 | Second reviewer for some transitions (§14 question) | **DEFER TO PHASE 2** | Not required by the sources. |
| 33 | Opportunity only from an approved match; owner, stage, links, next action, outcome (§11) | **KEEP** | Component 3 DoD. → M8 |
| 34 | Interaction history (§11) and the internship brief's RFQ, sample, quotation, negotiation and PO tracking | **SIMPLIFY** | Activity notes (date, type, summary). No commercial-document tracking. |
| 35 | Opportunity board/kanban view (§11) | **SIMPLIFY** | A list with stage and blocked filters. A board is Phase 2. |
| 36 | Audit event with before/after; protected from silent editing (§12) | **KEEP** | Core principle. → M10 |
| 37 | Searchable audit (§12) | **SIMPLIFY** | Filter by record. Actor and date filters are deferrable. |
| 38 | Approved exports (§2) | **DEFER TO PHASE 2** | Not required to prove the journey. Adds data-leakage review. |
| 39 | English and Mandarin-ready fields with translation status (§12) | **SIMPLIFY** | A few optional Mandarin fields on supplier and product, with a status. No machine translation. D-14. |
| 40 | Bilingual "Profile Preview" page (internship brief module; Week 6) | **DEFER TO PHASE 2** | The build manual promises Mandarin-ready fields, not a bilingual presentation. Fields show on the detail page. Discrepancy DS-08. |
| 41 | Admin: users and roles (§12) | **KEEP** | Platform Administrator role. → M1 |
| 42 | Admin: edit reference data and criteria versions (§2, §12) | **SIMPLIFY** | Read-only display of the active version. Changes go through reviewed configuration after approval. |
| 43 | Admin: system status page (§2) | **REMOVE FROM MVP** | A developer health endpoint is enough. Not a user need. |
| 44 | Concurrent-edit warning (§15) | **SIMPLIFY** | Optimistic version check, then a conflict message. |
| 45 | Field dictionary with 18 tracked columns (§13) | **SIMPLIFY** | Start with entity, field, API name, type, required-at, allowed values, validation, sensitivity, owner and approval status. Add columns when needed. |
| 46 | Marketplace inspiration: Alibaba, Tmall Global, Pinduoduo patterns (§17) | **REMOVE FROM MVP** (as features) | Useful only as UX reference. Do not copy marketplace mechanics, fees or trust badges. |
| 47 | Error and exception catalogue (§15) | **KEEP** | Drives UI states and tests. |
| 48 | Sample user stories (§16) and UAT checklist (§21) | **KEEP** | Seed for traceability and UAT. UAT-16 (translation) applies only to the simplified fields. |
| 49 | Containerised local setup and non-production staging (§18) | **KEEP** local; no hosted staging (D-16, APR-08) | A repeatable local setup is required for handover. The Docker Compose reference environment is the demo and UAT environment. Hosted staging is used only if BNCS provides a host. |
| 50 | Phase 2 candidates listed in the blueprint (§23) | **DEFER TO PHASE 2** | Already labelled as post-approval. Carried into §10. |

---

## 10. Phase 2 candidates

Not commitments. Each needs BNCS approval, an owner and an effort trade-off [SRC: build manual §8, §11].

- External supplier self-service onboarding and document submission.
- Public or partner supplier discovery portal; public informational website.
- Evidence file upload with malware scanning and document access control.
- A separate matching service, or an approximate-nearest-neighbour index on pgvector, if candidate volumes grow well beyond pilot scale (ARCHITECTURE.md TD-01, TD-02).
- LLM-assisted features, only after D-20 is decided with security review and BNCS approval.
- In-app China-market policy register with versioned sources.
- Bilingual profile preview, translation management, bilingual or multilingual semantic search.
- Notifications for pending reviews, stale records and document expiry.
- Side-by-side candidate comparison; opportunity board view.
- Second-reviewer approvals; configurable workflow rules.
- Admin UI for question sets, criteria and weights (with approval workflow).
- Trend analytics, conversion funnels and approved exports.
- **Opportunity pipeline (M8) and opportunity stages (D-07)**, moved to Phase 2 under D-24 (APR-10).
- Commercial-document tracking (RFQ, sample, quotation, PO).
- Read-only Auditor role.
- Approved trade, customs, logistics, regulatory, CRM or communication integrations, after security and data-governance review.

---

## 11. Source document discrepancies

| ID | Affected documents | What each says | Practical impact | Recommendation |
|---|---|---|---|---|
| **DS-01** | Build manual §4 to §6 vs revised ownership | The manual makes **Ajendra** the Technical Project Coordinator and **Aryan** the Cybersecurity and DevSecOps Engineer, and names them that way in every weekly duty, the meeting rules and the review process. The revised ownership (effective 26 Oct 2026) **swaps them**. All other roles are unchanged. | Anyone reading the manual's weekly tables gets the wrong owner for coordination and security. | **Resolved by the revised document.** Read the manual's "Ajendra" coordination duties as Aryan's and its "Aryan" security duties as Ajendra's. AGENTS.md uses the revised roles only. Keep the manual unedited as a historical source. |
| **DS-02** | Build manual §5, blueprint §20 vs revised timeline | Manual and blueprint: 19 Oct to 11 Dec 2026 (feature freeze after 27 Nov). Revised timeline document: 26 Oct to 18 Dec 2026 (feature freeze ends 4 Dec). | Gate dates shift by one week. As of 3 Nov 2026, the project is in Week 3 under the original manual calendar, or Week 2 under the revised proposal. | **Resolved:** BNCS approved the revised timeline (D-19, recorded 30 Nov 2026). The revised dates govern; the manual calendar is historical. |
| **DS-03** | Build manual §5 vs revised timeline | Manual: Week 3 is registry and profile quality, Week 4 is readiness plus buyer demand. Revised: Week 3 is registry plus China-readiness, Week 4 is buyer demand plus the rule-approval gate. | Readiness work starts a week earlier relative to the restart. | Follow the revised sequence. |
| **DS-04** | Internship brief vs build manual and revised ownership | The brief has a "Full Stack Integration Engineer" and a "Backend and Data Engineer". The manual and the revised ownership have "Application Backend and Access-Control" and "Data and Platform Services", and state there is no separate full-stack integrator. | Integration ownership is shared, not held by one person. | Follow the revised ownership. Integration responsibilities are set out in AGENTS.md. |
| **DS-05** | Blueprint §4 vs build manual §2 | The blueprint proposes a fourth role, "Read-only Auditor". | Extra RBAC scope. | **Decided (23 Dec 2026):** no auditor role; three roles (D-22, CRQ-002; APR-01, APR-12). |
| **DS-06** | Internship brief, user journey, build manual Week 5, blueprint §10 | Disposition labels differ: approve/reject/defer; accept/hold/reject; approve/reject/defer/request; accept/reject/hold/request info. | Inconsistent UI, API and test vocabulary. | **Resolved:** v2.2 vocabulary `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION`, `REJECT` (D-06). |
| **DS-07** | Internship brief vs blueprint §11 vs manual | The brief lists introductions, meetings, RFQs, samples, quotations, negotiations, POs and outcome. The blueprint has five illustrative stages. The manual says "approved states". | Risk of a long pipeline with document tracking. | **Decided (23 Dec 2026):** M8 and its stages move to Phase 2 (D-24, D-07; APR-10, APR-11). |
| **DS-08** | Internship brief (Profile Preview module; Week 6 "controlled bilingual supplier profile") vs build manual §2 | The brief implies a bilingual presentation. The manual allows only structured Mandarin-ready fields and promises no bilingual interface. | Possible scope creep into translation. | **Resolved:** the manual governs. Mandarin-ready fields only (D-14), and the preview page is Phase 2. |
| **DS-09** | Internship brief Week 4 ("buyer profiles") vs manual and journey | The brief mentions buyer profiles. The manual and journey mention only buyer requirements. | A possible extra entity and screens. | **Decided (23 Dec 2026):** buyer organisation as a name field on the requirement, with no buyer profile (D-23, APR-04). |
| **DS-10** | Internship brief Week 2 ("in staging") vs build manual Week 6 (staging) | Different staging timing. | Infrastructure effort in Week 2. | **Decided (APR-08, 23 Dec 2026):** the Compose reference environment is the demo and UAT environment; no hosted staging (D-16). |
| **DS-11** | Internship brief AI framework ("multilingual terminology") vs build manual ("bounded semantic comparison") | The brief suggests multilingual semantic matching. | Model and evaluation scope. | **Resolved:** no semantic matching in the MVP (D-21, D-28). Multilingual is Phase 2. |
| **DS-12** | Internship brief ("verification status" on buyer requirements) | What is being verified, and by whom, is not defined anywhere. | Unclear field. | **Resolved:** no buyer verification status (D-13). |
| **DS-13** | Internship brief ("one pilot sector") | The sector is never named. | Blocks the category list, seed data and filter design. | **Resolved:** Agriculture & Food, the only active category (D-02, CFG-04). |
| **DS-14** | User journey PDF filename vs footer | The filename says "Proposed". The footer says "Current 26 October 2026", and it shares a page sequence with the revised ownership and timeline. | Status unclear. | **Working position:** the current working journey, except stage 7 (Phase 2, D-24) and the stage 5 scoring and semantic steps (replaced by D-21, D-05). |
| **DS-15** | Build manual §7 | The stack is a "recommended baseline … subject to BNCS and appointed technical-mentor approval". | Engineers cannot be sure which stack to scaffold. | **Stack selected (D-01, revised 28 Oct 2026); approved by BNCS (recorded 30 Nov 2026).** Next.js (App Router) + React + TypeScript; Django 5.2 + DRF; PostgreSQL 17 + pgvector; two-component matching architecture (Django integration layer `apps/matching/` + FastAPI AI matching engine `ai_matching/`). Next.js, PostgreSQL, pgvector, and the FastAPI matching service follow the manual baseline. **Django instead of Spring Boot** and optional hosted staging are deviations; deployment arrangement between Django and FastAPI is implemented as a separate Compose service (TD-11), approved with D-01. |
| **DS-16** | `InChi_Internship_Role_Assignment_Brief.pdf` | Not in the repository. | The original assignment cannot be checked directly. | **Closed 17 Dec 2026:** not needed. The revised ownership governs people, and the role model is D-22. |
| **DS-17** | Baseline v2.2 §1, §3, §9, §14.2 vs build manual §7, ARCHITECTURE §6, M6 | v2.2: rules-only matching, no hidden weights, semantic similarity only a *Could* with human confirmation, journey works with AI disabled. Repository: mandatory semantic matching with weighted hybrid scoring. | Week 5 design depends on it. | **Resolved by D-21 (recorded 30 Nov 2026): v2.2 governs.** Code aligned in PR #116 (NEW-01 closed); rules `v2.2-rules-r2` final in PR #140 (17 Dec 2026); `v2.2-rules-r3` adds the product-type gate (PR #165, 23 Dec 2026). |
| **DS-18** | Baseline v2.2 §4, §4.2 vs build manual §2, §5 above | Five roles vs three. | RBAC model, tests AC-06, AC-22, SEC-01, SEC-02. | **Decided (23 Dec 2026):** the build manual governs roles. Three roles, as built (D-22, CRQ-002; APR-01, APR-12). |
| **DS-19** | Baseline v2.2 §3, §15.2 vs build manual, M8 | v2.2 Must scope and build order end at disposition and history; no opportunity pipeline. | Week 6 and Gate 3 content. | **Decided (23 Dec 2026):** v2.2 is the later source and its Must scope ends at disposition and history, so M8 is Phase 2 (D-24, APR-10). |
| **DS-20** | Baseline v2.2 §4.1 vs revised ownership | v2.2 lists generic intern functions, not people. | Ownership confusion. | Revised ownership governs people. Mapping in [governance/REGISTERS.md §8](governance/REGISTERS.md#8-source-discrepancy-register). |
| **DS-21** | Baseline v2.2 §2.2, §5.1 vs `demand` and `registry` models | Separate Buyer Organisation object and v2.2 controlled codes vs a name field and other code lists. | Category matching, demo dataset. | **Decided (23 Dec 2026):** name field and dictionary codes as built (D-23, CRQ-003; APR-04, APR-13). Categories follow D-02 (code aligned, PRs #173 and #196). |

---

## 12. Open decisions

Aryan records each decision in the decision register ([`governance/REGISTERS.md`](governance/REGISTERS.md)) with its approver, date and record. A decision is **Decided** only with all three. Baseline v2.2 (16 Nov 2026, Product Authority: Venture Build Director and CPO) is the record for every entry marked *v2.2*.

### Business decisions

These are business-owned. Until one is decided, implement only reversible placeholders, clearly labelled `UNAPPROVED`. Where v2.2 decides a value that differs from the code, the code is a gap to close, or a change request must be approved (v2.2 §15.3).

| ID | Decision | Status | Decided value or working assumption | Approver · date |
|---|---|---|---|---|
| D-02 | Pilot sector and category list | **Decided (final)** | Five categories and the 25 shortlisted products in the [approved shortlist](source-documents/InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf): **Agriculture & Food, Minerals & Metals, Marine Products, Chemicals, Petroleum Products**. They replace the v2.2 §5.1 category codes (CRQ-001). **Active in the demonstration (14 Dec 2026, CFG-04):** Agriculture & Food only (`AGRICULTURE_FOOD`), product types `CUMIN_SEEDS` and `BLACK_PEPPER`; the other four are Phase 2. Direction: Indian supply to Chinese demand | BNCS · approved 19 Nov 2026; approved document filed 11 Dec 2026. Active category: Mohan Das · 14 Dec 2026 |
| D-03 | Readiness questions, criteria, outcomes | **Decided (v2.2 §6, §7)** | CR-01–CR-18, submission gate, three categorical outcomes, nine evidence conditions, no numeric score. **Decided (APR-07):** CR-05 is asked but is not part of the §6.1 gate (screen aligned, PR #167). **Decided 30 Dec (APR-47):** the backend blocks Ready for Matching until CR-05 is answered, and for missing, expired or disputed mandatory evidence (built for CR-05 and CR-14, PR #202; the rest is NEW-49) | BNCS-PA · 16 Nov 2026. CR-05 point: BNCS-PA · 23 Dec 2026 · APR-07 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| D-04 | Mandatory eligibility and unknown values | **Decided (v2.2 §9.2, §9.3); refined 8 Dec, amended 11 Dec 2026** | Fixed rule sequence; confirmed fail → NOT_ELIGIBLE; unknown → INFORMATION_REQUIRED; no invented conversions. **8 Dec:** partial supplier specifications are Unknown; missing, expired or discrepant evidence stays Information Required; **11 Dec:** comparable contradictions Fail automatically (CFG-02); only a mandatory-evidence failure needs an authorised Reviewer, a reason and an audit event (CFG-01; built, scope to be narrowed under APR-43, NEW-39); **14 Dec:** any requirement not `READY_FOR_MATCHING` is blocked before a run, with no "Not Ready" status (C2); a mandatory evidence criterion without an assurance level blocks Ready and is Unknown at evaluation (C3; built in PR #138, wording to tighten under APR-15, NEW-34) | BNCS-PA · 16 Nov 2026; refinement BNCS · recorded 8 and 11 Dec 2026; conditions Mohan Das · 14 Dec 2026 |
| D-05 | Preference criteria and weights; semantic weight | **Decided (v2.2 §3, §9.2); confirmed 8 Dec 2026** | No weights. Preferences as Met X of Y for eligible candidates only. **8 Dec:** neutral deterministic ordering of eligible results; no hybrid scoring, no ranking by preference count, no semantic similarity or derived scores, no confidence percentages. The semantic *Could* is not approved | BNCS-PA · 16 Nov 2026; confirmation BNCS · recorded 8 Dec 2026 |
| D-06 | Disposition vocabulary, role, reason | **Decided (v2.2 §5.1, §8.3)** | `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION`, `REJECT` (+ Superseded); reason mandatory; recorded by the **Reviewer only** (APR-03) | BNCS-PA · 16 Nov 2026. Deciding role: BNCS-PA · 23 Dec 2026 · APR-03 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| D-07 | Opportunity stages | **Decided: deferred to Phase 2** | No stages for the MVP; M8 is Phase 2 (D-24). The proposal (Initiated, Discovery, Negotiation, Closed) goes to the Phase 2 backlog | BNCS-PA · 23 Dec 2026 · APR-11 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| D-08 | Dashboard metrics | **Decided (v2.2 SCR-01)** | Suppliers, Products, Assessments needing review, Open buyer requirements; work queue | BNCS-PA · 16 Nov 2026 |
| D-09 | Permission matrix | **Decided as built** | The **three-role matrix as implemented** in `policy.py` (§5). It replaces the v2.2 five-role matrix through CRQ-002. The `UNAPPROVED` marker was removed in PR #179 | v2.2 matrix: BNCS-PA · 16 Nov 2026. Three-role matrix: BNCS-PA · 23 Dec 2026 · APR-02 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| D-13 | Buyer "verification status" | **Decided (not in v2.2)** | No verification field. Buyer organisation is a name field on the requirement (D-23) | BNCS-PA · 16 Nov 2026 |
| D-14 | Mandarin-ready fields | **Decided as built** | `product_name_zh`, `short_description_zh`, `translation_status` Not provided / Provided – unreviewed / Reviewed (M2/M3 dictionary). Human-entered drafts, not certified translations (CRQ-003) | Principle: BNCS-PA · 16 Nov 2026. Fields as built: BNCS-PA · 23 Dec 2026 · APR-06 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| D-15 | Does a Reviewer approve a requirement before matching? | **Decided (v2.2 §8.2)** | No. An Analyst marks it Ready for Matching when complete. | BNCS-PA · 16 Nov 2026 |
| D-19 | Revised programme dates and final acceptance date | **Decided** | Revised timeline 26 Oct – 18 Dec 2026 approved; gates 6 Nov, 20 Nov, 4 Dec, 11 Dec, 18 Dec | BNCS · recorded 30 Nov 2026 |
| **D-21** | Matching approach | **Decided; reconfirmed 8 Dec 2026** | v2.2 deterministic, rules-only engine with **no AI influence**. "Semantic matching is mandatory" withdrawn; the hybrid-scoring proposal superseded; semantic similarity not approved (D-28). Built in PR #116 | BNCS · recorded 30 Nov 2026; reconfirmed 8 Dec 2026 |
| **D-26** | Technical failure during a match run | **Decided** | Run `Failed`; input and rules versions preserved; audit event with error reference; safe failure message; authorised retry. No eligibility result, no rule bypass, no alternative engine, AI fallback or simplified-rules fallback, no disposition (M6-AC5). | BNCS · recorded 30 Nov 2026; reconfirmed 8 Dec 2026 |
| **D-22** | Role model | **Decided as built** | **Three roles:** Platform Administrator, Commercial Analyst, Reviewer / Approver (build manual §2). The v2.2 five roles are not adopted (CRQ-002) | BNCS-PA · 23 Dec 2026 · APR-01 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| **D-23** | Controlled values and Buyer Organisation entity | **Decided** | Supplier types Manufacturer / Merchant Exporter / Trader-Aggregator and buyer organisation as a name field on the requirement, as built (CRQ-003). Units, lead time in days and ISO country codes decided 11 Dec (CFG-03, 09, 12); code alignment NEW-04 | Matching codes: BNCS · 11 Dec 2026. Rest: BNCS-PA · 23 Dec 2026 · APR-04 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| **D-24** | Opportunity pipeline (M8) in MVP scope | **Decided: Phase 2** | Not in the MVP. The later source, v2.2 §3 and §15.2, ends Must scope at disposition and history. Nothing is built | BNCS-PA · 23 Dec 2026 · APR-10 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| **D-25** | Approver of record and change control | **Decided** | Mohan Das, Venture Build Director and Chief Product Officer, is the BNCS Product Authority and approver of record. The technical mentor is advisory | BNCS · recorded 11 Dec 2026; reconfirmed 14 and 30 Dec 2026. Mohan Das is also Programme Sponsor (30 Dec) |
| **D-27** | Approved field dictionaries vs Baseline v2.2 | **Decided as built** | DS-23 items (1)–(7) follow the BNCS-approved dictionaries as implemented: supplier status Draft / Complete / Archived (Complete read as Active for matching, v1.3-C5); Complete gate legal name, country, supplier type; supplier types; Mandarin fields and labels; buyer organisation as a string; Ready gate v1.4 plus specifications (v1.3-C3/C4 built in PR #138; wording to tighten, NEW-34); `target_market` kept. Items (9) and (10) stay on v2.2 as built (at least one product per assessment; nine evidence conditions). (8) and (11) were already resolved (D-21/D-26, D-02). CRQ-003 | BNCS-PA · 23 Dec 2026 · APR-05 · [record](governance/BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) |
| **D-28** | AI boundary for the pilot | **Decided** | Only draft Mandarin translation is a proposed AI experiment (not scheduled); semantic similarity not approved; any AI output kept separate from source data, labelled a suggestion, with recorded human confirmation | BNCS · recorded 8 Dec 2026 |
| **D-29** | Category-specific technical attributes and candidate-inclusion rules | **Partly decided** | Inclusion decided (CFG-05; 14 Dec: readiness per candidate product, inactive categories excluded with a reason, Complete read as Active through a versioned mapping). Attribute dictionary and buyer-criteria vocabulary for **cumin seeds and black pepper**, with stable IDs: **version 0.9.2 conditionally approved (APR-14, 31 Dec 2026)**. The non-grade attributes may be built and stay inactive until BNCS activates them; grade stays inactive. Nothing unspecified is implemented. Product type is a mandatory exact match (BNCS, 23 Dec, APR-42, CRQ-004) | Inclusion: BNCS · recorded 11 Dec 2026; Mohan Das · 14 Dec 2026. Dictionary: BNCS-PA · 31 Dec 2026, conditional · [31 Dec record](governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) |
| **D-30** | Programme extension beyond 18 December 2026 | **Decided** | 31 January 2027 not approved. Current completion week only: final package no later than **3 January 2027**, for completion, testing and handover. No further extension | BNCS-PA · 30 Dec 2026 · APR-44 · [30 Dec record](governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) |

*BNCS-PA = BNCS Product Authority named in v2.2 (Venture Build Director and Chief Product Officer): Mohan Das.* The previous version of this table marked D-02, D-06, D-09, D-13, D-14 and D-15 as approved or resolved with values that had no recorded approver, and D-02 and D-06 values that v2.2 contradicts. Those entries are withdrawn.

### Technical decisions

Full reasoning and status are in [ARCHITECTURE.md §9](ARCHITECTURE.md#9-technical-decision-record). Changes go through a new §9 entry. Build-manual deviations and their approvals are in ARCHITECTURE.md §10. **The stack (D-01), including Django instead of Spring Boot, was approved by BNCS (recorded 30 Nov 2026).**

| ID | Decision | Resolution | Status |
|---|---|---|---|
| D-01 | Technology stack | Next.js (App Router) + React + TypeScript; Python 3.12, Django 5.2 LTS + DRF; PostgreSQL 17 + pgvector with Django migrations; Django matching layer + FastAPI engine; Docker Compose; GitHub Actions | **Approved** (BNCS, recorded 30 Nov 2026) |
| D-10 | Evidence uploads | Metadata only. Upload is a v2.2 *Should*, only if secure storage is approved. | Resolved |
| D-11 | Embedding library and model | Not approved: BNCS did not approve semantic similarity (8 Dec 2026, D-28). No model is selected; the committed default was removed in PR #116. the unapproved module was removed in PR #140 | **Closed — not approved** (8 Dec 2026) |
| D-12 | Authentication and provisioning | Django session auth + CSRF; admin-provisioned accounts; no self-registration | Resolved; defects AUD-01 and AUD-15 fixed in PRs #83 and #84 (29 Nov); Ajendra's retests recorded (SEC-10, SEC-11; PR #108). Three roles as built (D-22, approved) |
| D-16 | Staging | No hosted staging for the pilot; the Compose reference environment is the demo and UAT environment | **Decided** (APR-08, BNCS, 23 Dec 2026) |
| D-17 | Results after data changes | Runs immutable and versioned; matches v2.2 AC-18, AC-21 | Resolved |
| D-18 | Tracking tool | GitHub Issues + Projects | Resolved |
| D-20 | LLM provider and model | None in v0.1: no LLM SDK, configuration, prompts or keys. BNCS (8 Dec 2026, D-28): the only proposed AI experiment is draft Mandarin translation, kept separate, labelled a suggestion and human-confirmed; it would need a new decision, a §9 entry, Ajendra's review and BNCS approval. | **Decided: none in v0.1** (APR-09, BNCS, 23 Dec 2026) |
| TD-11 | FastAPI engine runtime | Separate `matching` Compose service (previously mislabelled D-15) | Implemented; approved with D-01 (BNCS, 30 Nov 2026) |
| TD-13 | Engine authentication | Django sends a shared token to the engine; the engine rejects calls without it | Recorded 23 Dec 2026 from the 21 Dec draft; built in PRs #180 and #181 (merged 25 Dec); reviewed by Ajendra, 25 Dec |
| TD-14 | Requirement schema and the `database/` project | Keep the live `demand` model with append-only version history; keep `database/` as a project record that the application does not use (ISSUE-042, closed) | Decided 24 Dec 2026; amended 25 Dec to keep `database/` |

---

## 13. Timeline and acceptance gates

The Build Manual (§5) established the official programme timeline as **19 October to 11 December 2026** (feature freeze 27 Nov). Following the programme restart, a revised timeline of **26 October to 18 December 2026** was set out in [`source-documents/InChi_Pilot_Build Sequence Timeline (revised).pdf`](source-documents/InChi_Pilot_Build%20Sequence%20Timeline%20(revised).pdf).

> [!IMPORTANT]
> **Approval status and current position (30 Dec 2026):** BNCS has **approved the revised timeline** ([D-19](#12-open-decisions), recorded 30 Nov 2026); the build manual dates below are kept for history only. The approved programme ended on 18 December 2026. BNCS allows completion and handover until **3 January 2027** only (D-30). BNCS recorded the gates on 23 Dec and did not change them on 30 Dec: **Gate 1 Passed, Gate 2 Not Passed, Gate 3 Not Declared, Gate 4 Not Passed, Gate 5 Not accepted as a completed MVP**. ([gate register](governance/REGISTERS.md#7-gate-register)).

### Timeline comparison

| Week | Original Build Manual dates [SRC §5] (superseded) | Approved revised dates [SRC revised, D-19] | Product target (revised sequence) | Acceptance gate (Friday) |
|---|---|---|---|---|
| 1 | 19–23 Oct 2026 | 26–30 Oct 2026 | Definition, architecture and delivery skeleton | — |
| 2 | 26–30 Oct 2026 | 2–6 Nov 2026 | Authenticated supplier-product vertical slice | **Gate 1** (30 Oct manual / 6 Nov approved): Authenticated vertical slice |
| 3 | 2–6 Nov 2026 | 9–13 Nov 2026 | Supplier registry and China-readiness workflow | — |
| 4 | 9–13 Nov 2026 | 16–20 Nov 2026 | Buyer demand and rule-approval gate | **Gate 2** (13 Nov manual / 20 Nov approved): Workflow and rule approval |
| 5 | 16–20 Nov 2026 | 23–27 Nov 2026 | Explainable AI-assisted matching | — |
| 6 | 23–27 Nov 2026 | 30 Nov–4 Dec 2026 | Opportunity, dashboard and **feature freeze** | **Gate 3** (27 Nov manual / 4 Dec approved): Integrated MVP & feature freeze |
| 7 | 30 Nov–4 Dec 2026 | 7–11 Dec 2026 | Hardening, security validation and UAT | **Gate 4** (4 Dec manual / 11 Dec approved): UAT, QA and security readiness |
| 8 | 7–11 Dec 2026 | 14–18 Dec 2026 | Demonstration, handover and Phase 2 backlog | **Gate 5** (11 Dec manual / 18 Dec approved): Demonstration and handover |

**Feature freeze rule [SRC, build manual §5, §11 rule 10]:** Feature freeze applies after the Week 6 review. Weeks 7 and 8 are reserved for validation, fixes, demonstration and handover; new features require written BNCS approval and removal of equal or greater effort.

**Weekly acceptance rule [SRC, build manual §5]:**
> "Work is accepted only when the agreed output is demonstrated, linked to evidence and reviewed against the stated exit focus."
Work is reviewed at the Friday Sprint Review against the Definition of Done (§14). The designated reviewer accepts, rejects, or explicitly carries forward outputs with an updated date.

### Acceptance gates and decision focus [SRC, build manual §9]

| Gate | Timing | Decision focus | Required acceptance evidence [SRC §9] |
|---|---|---|---|
| **Gate 1** | End Week 2 | **Authenticated vertical slice** | An authorised user signs in, creates and retrieves a valid supplier and product record end-to-end; persistence, field validation, and a baseline audit event demonstrated. |
| **Gate 2** | End Week 4 | **Workflow and rule approval** | Readiness assessment and buyer-demand workflows functional; data fields, interfaces, eligibility rules, and scoring criteria formally reviewed and approved before AI integration. |
| **Gate 3** | End Week 6 | **Integrated MVP and feature freeze** | Full priority user journey (stages 1 to 8) operates end-to-end through opportunity tracking, dashboard, and audit history; open defects and limitations visible; feature baseline formally frozen. |
| **Gate 4** | End Week 7 | **UAT, QA and security readiness** | Priority defects closed or have approved workarounds; **no critical unresolved access-control defect**; full UAT results, regression evidence, and residual-risk statement documented. |
| **Gate 5** | End Week 8 | **Demonstration and handover** | Stable repeatable live pilot demonstration, repeatable local containerised setup, all six complete handover packs (§10, M11), known limitations register, and Phase 2 backlog reviewed by BNCS. |

---

## 14. Definition of Done for any deliverable [SRC, build manual §9]

Every deliverable across all workstreams and modules must satisfy these seven universal criteria before it can be accepted as complete:

1. **User story and decision linkage:** The output is explicitly linked to an approved user story, module requirement (`M#-AC#`) or tracked decision (`D-xx` / `DS-xx`).
2. **Acceptance criteria satisfied:** Acceptance criteria are fully satisfied and verifiable evidence is deposited in the agreed repository location.
3. **Peer review completed:** Relevant peer review is complete and all review comments are resolved or recorded. Critical artefacts are never self-approved.
4. **Documentation and tests updated:** Affected automated tests, documentation, interface contracts, and database migration notes are updated with the change.
5. **Cross-functional review:** Security, data, AI, and UX impacts are reviewed where applicable by the designated workstream owners.
6. **Transparent limitations:** Known limitations, unresolved defects, edge cases, and residual risks are explicitly stated, not hidden.
7. **Designated acceptance:** The designated reviewer has accepted the output or explicitly carried it forward with a recorded reason and revised target date.

---

## 15. Defect and risk severity [SRC, build manual §9]

Every defect discovered during development, QA, security scanning or UAT must be classified according to the Build Manual's exact three-tier severity scheme:

| Severity [SRC §9] | Definition and required action [SRC §9] |
|---|---|
| **Critical** | Exposes unauthorised data or action, risks data loss, breaks the priority journey or makes the pilot unsafe to demonstrate. **Must be closed before final acceptance.** At Gate 4, no critical unresolved access-control defect may remain. |
| **High** | Blocks a major MVP function or produces materially incorrect decisions. **Must be closed or have an approved, documented workaround before final review.** |
| **Medium or Low** | Does not block the priority journey but must remain visible in the defect or limitation register with a recommended next action. |

---

## 16. Programme execution rules [SRC, build manual §11]

These ten mandatory execution rules govern all workstream activities and team collaboration:

1. **One team, one product:** Workstreams must converge into the same demonstrable InChi pilot (§1, §3).
2. **Evidence over activity:** Working artefacts, decisions and test evidence matter more than status statements (§13, §14).
3. **Integrate continuously:** Weekly integration is mandatory and shared across roles (§3, §13; AGENTS.md §C).
4. **Protect the MVP:** New ideas do not enter the build without approved trade-off and ownership (§2, §10; AGENTS.md §B rule 2).
5. **AI assists; humans decide:** No autonomous supplier, commercial, legal or regulatory approval (§1, §7, M6, M7).
6. **Security and privacy are designed in:** Access control, secrets handling and negative testing begin early (§8, M1, M11).
7. **QA starts with the requirement:** Acceptance criteria and traceability grow with the build from Week 1 (§4, §13, M11).
8. **Document as you go:** Handover cannot be reconstructed in Week 8 (§4 M11, §14; Build Manual §7).
9. **Escalate authority correctly:** Interns do not approve material policy, scope, architecture, security-risk or release decisions (§5, §12; AGENTS.md §B rule 12).
10. **Feature freeze follows Week 6:** Weeks 7 and 8 are reserved for validation, fixes, demonstration and handover (§13).
