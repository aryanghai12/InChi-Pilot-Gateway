# BNCS decision and gate closure — recorded 17 December 2026

> [!IMPORTANT]
> **Corrected on 23 December 2026: the rows in §1 are not signed BNCS decisions.** They rest on a BNCS meeting or call, as reported by the coordinator, with no written record on file. Approval request v1.2 (23 December) has since submitted the same points to BNCS for signature, and BNCS has not answered them individually. Read every "Decided" in §1 as **"Proposed as built, submitted to BNCS"**, and CRQ-002 and CRQ-003 as **submitted, not approved**, until the signed schedule is on file. The [23 December record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) §4 maps each one to its APR item. The build status in §2 to §6 is as of `main` at `19e0e7b` (17 December); the [registers](REGISTERS.md) hold the current state.

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Reviewer** | **Aryan Ghai** |
| **Recorded on** | 17 December 2026 (Thursday, Week 8; the day before Gate 5) |
| **Source draft** | [`InChi_BNCS_Decision_and_Gate_Closure_Draft_17_Dec_2026.pdf`](../source-documents/InChi_BNCS_Decision_and_Gate_Closure_Draft_17_Dec_2026.pdf): *BNCS Decision & Gate Closure Register*, consolidated working draft, 17 Dec 2026, 3 pages. Shared by Adrika T Kumar. Filed 17 Dec 2026. |
| **What this record does** | (1) Logs every decision, gate and CFG direction in the draft against the repository. (2) Closes the decisions that are **already implemented** but were not yet logged. BNCS took these decisions in meetings or by call, as communicated by the coordinator, so this record cites no separate message or document for them. (3) Closes the open decisions that a **source document** already settles, after an audit of every file in `docs/source-documents/`. Where sources conflict, the **later** document governs, with one exception: the role model follows the build manual (§3, D-22). (4) Records the state of `main` at `19e0e7b` (PR #140 merged). |
| **Registered in** | [REGISTERS §1, §6, §7, §8](REGISTERS.md), [MVP_FEATURES §5, §11, §12](../MVP_FEATURES.md#12-open-decisions), [ARCHITECTURE §9, §10](../ARCHITECTURE.md#9-technical-decision-record), [source-documents/README.md](../source-documents/README.md), [ISSUES.md](../../ISSUES.md) (NEW-03, NEW-04, NEW-05) |

> **Governance note (from the draft).** Recording or implementing a decision does not by itself constitute formal BNCS acceptance. On 17 December the decisions below were recorded as **Decided**; since 23 December they are **Proposed as built** (see the note above). **Final acceptance of the MVP stays with BNCS** at Gate 5 (§6).

---

## 1. Decisions proposed as built (closed here on 17 December, reopened for signature on 23 December)

Approver needed for every row: **Mohan Das**, VBD and CPO (D-25). For "as built" rows, the coordinator reported that BNCS confirmed the decision in a meeting or call. Every row: recorded 17 Dec 2026 · reviewer **Aryan Ghai**.

| ID | Decision | Decided value | Basis | Change request |
|---|---|---|---|---|
| **D-22** | Role model | **Three roles:** Platform Administrator (`platform_admin`), Commercial Analyst (`commercial_analyst`) and Reviewer / Approver (`reviewer`). These are the prototype users in the BNCS build manual §2. They are already implemented (`backend/apps/accounts/models.py`). The v2.2 §4 five-role model is **not adopted** for the MVP. Mapping of v2.2 functions: Administrator → Platform Administrator; Data Contributor and Analyst → Commercial Analyst; Reviewer → Reviewer / Approver; Viewer → no MVP role. No Read-only Auditor (DS-05). | Build manual §2 (BNCS). As built. | **CRQ-002** (submitted, APR-12) |
| **D-09** | Permission matrix | The **three-role matrix as implemented** in `backend/apps/accounts/policy.py` (MVP_FEATURES §5), deny by default, enforced in the backend. The choices already built stand: only a Reviewer starts a review, requests information, records a readiness outcome or records a match disposition (this replaces "Reviewer or Administrator" in D-06); the Commercial Analyst creates and edits records, marks them ready and runs matching (with the Reviewer); the Analyst or Administrator records evidence conditions; the Administrator manages users, has no commercial edits and is the only role that sees all audit events (the others see business-record events only). The `opportunity` entries are inactive while M8 is Phase 2 (D-24). | Follows D-22. As built. | CRQ-002 |
| **D-23** | Controlled values and Buyer Organisation | **Supplier types:** Manufacturer, Merchant Exporter, Trader / Aggregator, as in the M2/M3 dictionary and the code. **Buyer Organisation:** stored as `buyer_organisation_name` on the requirement, with no separate entity (v1.4 BUY-D01, BUY-D17; D-13). Units, lead time, countries and price were already decided on 11 Dec (CFG-03, 07, 09, 12); aligning the code with them stays open under NEW-04. | As built. | **CRQ-003** (submitted, APR-13) |
| **D-27** | Approved field dictionaries vs Baseline v2.2 (DS-23) | **What is built governs.** DS-23 items (1) to (7) follow the BNCS-approved dictionaries as implemented: (1) supplier status Draft / Complete / Archived, with Complete read as Active for matching through the versioned mapping `mvp-supplier-status-v1` (v1.3-C5); (2) the supplier Complete gate is legal name, country of registration and supplier type; (3) supplier types as in D-23; (4) Mandarin fields `product_name_zh` and `short_description_zh`, with `translation_status` Not provided / Provided – unreviewed / Reviewed; (5) buyer organisation stored as a string; (6) the Ready-for-matching gate is the v1.4 gate **plus product specifications**, as built, with the v1.3-C3 and C4 additions still to be built (NEW-33); (7) target market is kept, default `China`. Items (9) and (10) are already built to **v2.2**: at least one product per assessment (ASM-003) and the nine evidence conditions (§7). Item (8) was already resolved by D-21 and D-26, and item (11) by D-02. The dictionaries' approval is recorded as given by BNCS and communicated by the coordinator (recorded 2 Dec 2026). | As built. | CRQ-003 |
| **D-14** | Mandarin-ready fields | As in D-27 item (4): `product_name_zh`, `short_description_zh` and the dictionary's three `translation_status` labels. These are human-entered drafts, not certified translations, and no machine translation is used (D-28). | As built. | CRQ-003 |
| **D-03** (open point) | Is CR-05 part of the §6.1 submission gate? | **No.** The gate follows v2.2 §6.1 as built: CR-01, CR-02, CR-04 and CR-06 to CR-18, plus a linked supplier, at least one product and the CR-18 confirmation. CR-05 is asked but does not block submission. | v2.2 §6.1. As built. | — |
| **D-24** | Opportunity pipeline (M8) in MVP scope | **Not in the MVP. Moved to Phase 2.** The MVP journey ends at the human disposition (M7), the dashboard (M9) and the audit history (M10). The `/opportunities` screen from PR #113 must not be shown as a working MVP feature (Priyanka). `apps/opportunities/` stays an empty shell. | **Later source governs:** Baseline v2.2 (16 Nov) §3 Must scope and §15.2 build order end at "Reviewer disposition and history", and the 17 Dec draft scopes the MVP to the M7 review step. These replace the build manual (Oct), the user journey and the timeline (26 Oct). Not built. | — (v2.2 already governs) |
| **D-07** | Opportunity stages | **Deferred to Phase 2** with M8 (D-24). No stages are approved for the MVP. | Follows D-24. | — |
| **D-16** | Staging | **No hosted staging for the pilot.** The Docker Compose reference environment (`db`, `matching`, `backend`, `frontend`) is the demonstration and UAT environment. | As built. Also covers build manual §7 "non-production staging" (ARCHITECTURE §10). | — |
| **D-20** | LLM provider and model | **None in v0.1.** No LLM SDK, configuration, prompt or key. A future draft Mandarin translation experiment (D-28) would need a new decision. | As built (D-28). | — |

**Change requests (v2.2 §15.3).** Both are logged as **submitted, not signed** (APR-12, APR-13) in [REGISTERS §6](REGISTERS.md#6-change-request-log-v22-153):
- **CRQ-002** keeps the build manual's three roles in place of v2.2 §4. It affects AC-06, AC-22 and SEC-01/02: Harish re-scopes AC-22 ("Viewer denied") to the three roles.
- **CRQ-003** keeps the dictionary values as built for DS-23 items (1) to (7).

Neither CRQ changes the matching rules.

## 2. Decisions already logged that the draft lists (no change of status)

The draft's §2 decision directions agree with the register. They are confirmed here, and their implementation status is brought up to date for `main` at `19e0e7b`.

| Draft row | Register | Status on `main` (17 Dec) |
|---|---|---|
| D-04 Mandatory eligibility | Decided (16 Nov; refined 8 Dec, amended 11 Dec, conditions 14 Dec) | Engine: Pass / Unknown / Fail, mandatory before preferences, any Fail → NOT_ELIGIBLE (PR #116, #130, #140). Reviewer evidence-failure action not built (NEW-28). |
| D-05 Preference weights | Decided (16 Nov; confirmed 8 Dec) | Met X of Y, neutral deterministic order, no score fields. |
| D-21 Matching engine | Decided (30 Nov; reconfirmed 8 Dec) | Rules `v2.2-rules-r2`, contract `0.4.0`, **final** (PR #140 merged 17 Dec). The draft says "PR #140 remains open": that was overtaken the same day (§5). |
| D-25 Approver of record | Decided (11 Dec; reconfirmed 14 Dec) | Mohan Das. |
| D-26 Failure handling | Decided (30 Nov; reconfirmed 8 Dec) | Engine and Django service: run marked failed, versions kept, `MRD-` error reference, no partial result. **Not built end to end:** no `MatchRun` storage, no API, no authorised retry (DEP-04, IF-08). |
| D-28 Semantic similarity | Decided (8 Dec) | Semantic module removed from the engine (PR #140). Remaining NEW-29 clean-up is outside the engine (Ajendra's `test_sec_19/21/32/33`, Abhishek's `.env.example` and `docker-compose.yml` lines). |

## 3. Matching behaviour gates in the draft (G-01 to G-06)

The draft's `G-xx` IDs are **local to the draft**. They are not the programme gates Gate 1 to Gate 5 in [REGISTERS §7](REGISTERS.md#7-gate-register) (DS-26). Each maps to a decision already logged:

| Draft gate | Repository decision | Rule decided? | Built on `main` (17 Dec) |
|---|---|---|---|
| G-01 Mandatory eligibility | D-04, v2.2 §9.3 | Yes | Engine yes. Integration (run storage, API) no. |
| G-02 Preference evaluation | D-05 | Yes | Engine yes. Integration no. |
| G-03 Evidence assurance | CFG-01, v1.3-C3 | Yes | Engine yes: no default level, `declaration_permitted` explicit, undefined → Unknown. Ready-gate check (NEW-33) and Reviewer action (NEW-28) no. |
| G-04 Candidate inclusion | CFG-05, D-29 inclusion, v1.3-C1/C4/C5 | Yes | Service level yes (NEW-31 resolved in PR #130): per-product readiness, Phase 2 categories excluded with `category_not_active`, versioned Complete→Active mapping. The registry and demand still use legacy category values (NEW-04). |
| G-05 Technical failure | D-26 | Yes | Engine and service yes. End to end no (DEP-04, IF-08). |
| G-06 Human review | D-06, D-15, v2.2 §8.3 | Yes | Disposition API and UI integration not built (M7). |

## 4. CFG directions in the draft

The draft lists CFG-01 to CFG-12, with CFG-06 and CFG-11 as separate rows. They are one direction, merged in the register as "CFG-06 (with CFG-11)". All the directions were already recorded on 11 and 14 Dec, and none changes here. Their "Built?" column in [REGISTERS §1.1a](REGISTERS.md#11a-matching-configuration-directions-cfg) is updated to `main` at `19e0e7b`. In short:
- **Engine (`v2.2-rules-r2`):** CFG-01, 02, 03, 04, 05, 07, 08, 09, 10 and 12 are implemented.
- **Data model:** the approved codes and the price unit are still missing in `registry` and `demand` (NEW-04).
- **Attribute dictionary:** CFG-06/11 is still **not approved**. The skeleton proposal is in [`docs/ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md`](../ai/ATTRIBUTE_DICTIONARY_PROPOSAL.md) (NEW-32).

## 5. Corrections to the draft against the repository

| # | Draft says | Repository on 17 Dec | Action |
|---|---|---|---|
| 1 | PR #140 is open and not merged (§2, §6, §7 item 1, §8) | **PR #140 merged on 17 Dec 2026** (`19e0e7b`). PR #130 merged on 14 Dec (`92346b1`); post-merge evidence at `379b814`. | Closure item 1 becomes "merged-main regression", recorded in §7. |
| 2 | §9 numbers its requests 12 to 16 | Numbering continues from §7. Formatting only. | Read as items 1 to 5. |
| 3 | CFG-06 and CFG-11 as separate rows | One direction (register "CFG-06 (with CFG-11)") | None. |
| 4 | D-21 "without semantic-matching fallback" | D-21 and D-26 prohibit **any** fallback: semantic, AI, alternative engine or simplified rules | The register wording stands. |
| 5 | G-01 to G-06 | Local IDs, not Gates 1–5 | DS-26. |
| 6 | §6.1 test counts from Alok's PR branch | Re-run on merged `main` (§7) | Recorded in §7. |

## 6. Still open after this record

These stay open because the draft itself says not to close them, or because they are not built:

| Item | Owner | Tracked in |
|---|---|---|
| Attribute dictionary for cumin seeds and black pepper (CFG-06/11, D-29, v1.3-C6): BNCS approval **before** any attribute is implemented | Adrika, Alok → BNCS | NEW-32, DEP-10 |
| `MatchRun` / `MatchResult` storage, DRF matching API, engine service authentication | Vishal, Abhishek, Alok, Ajendra | DEP-04, IF-08, ISSUE-048 |
| End-to-end D-26 workflow: failed-run persistence, error reference, authorised independent retry | Abhishek, Vishal, Priyanka, Harish | D-26, DEP-04 |
| M6-AC6 run and audit fields: actor, status, `supplier_status_mapping_version` (the service already cites `mvp-supplier-status-v1`) | Abhishek, Vishal | NEW-15, DEP-04 |
| Ready gate: assurance level and inactive category (v1.3-C3, C4) | Abhishek | NEW-33 |
| Reviewer-confirmed evidence failure | Abhishek, Vishal, Priyanka | NEW-28 |
| Price unit stored and validated; approved unit, day, country and category codes in `registry` and `demand` | Vishal | NEW-04 |
| M7 disposition workflow integrated | Abhishek, Priyanka | M7, IF-08 |
| Remaining NEW-29 clean-up outside the engine | Ajendra, Abhishek | NEW-29 |
| Policy module: remove the `UNAPPROVED` marker for the entries D-09 now decides | Abhishek, reviewed by Ajendra | NEW-05 |
| Closure package (v1.3-C7) and implementation acceptance (v1.3-C8) | Aryan → BNCS | NEW-03 |
| Gate 2, 3 and 4 outcomes and Gate 5 record | Aryan records; BNCS confirms | REGISTERS §7 |
| **Final BNCS acceptance of the completed MVP scope** | BNCS | Gate 5, 18 Dec |

## 7. Regression evidence on merged `main`

Run by Aryan on 17 Dec 2026 against `main` at **`19e0e7b`** (after PRs #130 and #140), on SQLite (`USE_SQLITE=True`) with Python 3.14 locally. This answers the draft's closure item 1 ("confirm the merged-main regression results").

| Command | Actual result | Draft (PR branch, reported by Alok) |
|---|---|---|
| `pytest --ds=config.settings apps` | **294 passed, 1 skipped** | Full application tests: 295 passed |
| `pytest --ds=config.settings apps/matching` | **114 passed, 1 skipped** | Matching application tests: 115 passed |
| `pytest` in `backend/ai_matching` | **158 passed**, 0 skipped | 158 passed, 0 skipped |
| `ruff check ai_matching apps/matching` | **All checks passed** | Ruff passed |
| `ruff check .` (whole `backend/`) | **161 errors** (Ruff 0.17.5) | Not reported: the draft's "passed" applies to the matching files only. Backend-wide lint stays open (NEW-19, ISSUE-045) |
| `manage.py makemigrations --check --dry-run` | No changes detected | — |

Alok's test report [`docs/ai/TEST_REPORT_v1.3.md`](../ai/TEST_REPORT_v1.3.md) maps the PASS, FAIL, UNKNOWN and D-26 paths to named tests (pre-merge on 14 Dec, post-merge on 16 Dec at `379b814`). It is the referenced test report for the closure package (v1.3-C7). The one skipped test accounts for the difference from the draft (295 → 294 + 1 skipped; 115 → 114 + 1 skipped). No test failed.

**Not run:** PostgreSQL-only behaviour, Docker Compose, Playwright E2E, frontend checks, and the persistent `MatchRun`/`MatchResult` and API workflow (not built). This is engine and service-level evidence for v1.3-C8. It does not accept the implementation, which is BNCS's decision.

## 8. Source-document audit (17 Dec 2026)

Every file in `docs/source-documents/` was read again for decisions that were still open in the register. **Precedence:**
- Where sources conflict, the later document governs.
- Roles follow the build manual (D-22).
- Implemented behaviour that BNCS confirmed governs as built (CRQ-002, CRQ-003).

| Document (date) | Decisions it settles | Status after this record |
|---|---|---|
| Build manual (Oct 2026; calendar 19 Oct – 11 Dec) | Three prototype users (§2) → **D-22**, D-09; DS-05 (no auditor role). Non-production staging (§7) → **D-16**. Opportunity pipeline (§1) → replaced by v2.2 for scope (**D-24**). Roles table swapped and calendar superseded (DS-01, DS-02). | Logged |
| Internship programme brief | Buyer profiles, verification status, one sector, bilingual preview, multilingual matching, staging in Week 2 (DS-04, DS-08 to DS-13) | All superseded by later decisions: D-23, D-13, D-02, D-14/D-28, D-21/D-28, D-16 |
| Feature blueprint v1.0 (27 Oct) | Read-only Auditor (DS-05); five opportunity stages (DS-07); disposition labels (DS-06) | D-22 (no auditor), D-24 (Phase 2), D-06 (v2.2 labels) |
| User journey, ownership, timeline (26 Oct) | Journey stages (DS-14: treated as current); roles (AGENTS §C); dates and gates (D-19); stage 7 opportunity | DS-14 closed. M8 replaced by v2.2 scope (D-24). Weighted scoring and semantic comparison in stage 5 replaced by D-21 and D-05 |
| Field dictionary v1 (29 Oct) | Historical | Superseded by the 4 Nov and v1.4 dictionaries |
| M2/M3 dictionary (4 Nov) | Supplier status, Complete gate, supplier types, Mandarin fields, `version` | **D-27**, D-23, D-14 (as built). Its Matching sheet score and fallback fields stay inactive (D-21, D-26) |
| Buyer Requirement v1.4 (11–13 Nov) | String buyer organisation, Ready gate, target market, no reviewer gate, no verification | **D-27**, D-23 (as built); D-15, D-13 already decided. Its seven working categories are superseded by D-02 |
| Baseline v2.2 (16 Nov) | D-03, D-04, D-05, D-06, D-08, D-13, D-15; Must scope without M8 (**D-24**); §6.1 gate without CR-05 (**D-03**) | Logged. Its five roles (§4) are replaced by CRQ-002, and its controlled values where they differ from what is built by CRQ-003 |
| Product shortlist, approved 19 Nov (and the research-report copy) | D-02, CRQ-001 | Already logged. The original 19 Nov approval message is still wanted for the closure package (v1.3-C7) |
| Product UX workbook PR #111 (2 Dec) | Recommendation pack for D-27, not a decision | D-27 is now decided as built. The workbook recommended v2.2 for items 1 to 10, so it is history for those items (DS-25) |
| Configuration Request v1.3 (11 Dec; confirmed 14 Dec) | CFG-01 to CFG-12, D-25, v1.3-C1 to C8 | Already logged. C6, C7 and C8 still open |
| Decision and gate closure draft (17 Dec) | This record | Logged |

**Not in the repository:** `InChi_Internship_Role_Assignment_Brief.pdf` (DS-16). It is no longer needed: the revised ownership governs people, and D-22 governs roles. DS-16 is closed.
