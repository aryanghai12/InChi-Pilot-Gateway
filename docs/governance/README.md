# Delivery Governance

**Owner:** Aryan Ghai, Technical Project Coordinator, Product Operations and Integration Governance (AGENTS.md §C1).
**Scope:** sprint cadence, backlog, registers, decisions, interface coordination, integration evidence and review packs.

## Documents

| Document | Purpose | Last updated |
|---|---|---|
| [`REGISTERS.md`](REGISTERS.md) | Decision register (business and technical, with the **pending-decision escalation list**), matching directions (§1.1a, §1.1b), approval request items `APR-xx` (§1.1c), the BNCS decisions of 30 and 31 December (§1.1d, §1.1e), risks, issues, dependencies, interface contracts, change-request log (`CRQ-001` approved 19 Nov; `CRQ-002` to `CRQ-004` approved 23 Dec), gate register and source discrepancies DS-17+. | 2 Jan 2027 |
| [`INTEGRATION_PLAN.md`](INTEGRATION_PLAN.md) | Components, the eight interface contracts with their verified endpoints and wiring status, gate content, the Week 6 integration sequence (replanned after Week 5), the Week 7 sequence and the Week 8 sequence after the v1.3 confirmation, the closure sequence after 18 December (§8), what each member does next (§9) and the `main` branch settings (§10). | 2 Jan 2027 |
| [`BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md`](BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md) | Repository draft of the last request to BNCS. **History.** BNCS received and answered the [PDF version](../source-documents/InChi_BNCS_Consolidated_Decision_Request_REVISED_2026-12-25.pdf) (DS-33). | 30 Dec 2026 |
| [`handover-index.md`](handover-index.md) | Every artefact of the six handover packs, with its state, and the **final status list** for BNCS. **Interim.** | 2 Jan 2027 |
| [`demo-runbook.md`](demo-runbook.md) | How to run the demonstration, with the denied-access case and the controlled failure. **Automated checks passed for both products; not yet done by hand.** | 2 Jan 2027 |
| [`known-limitations.md`](known-limitations.md) | Known limitations of the pilot. **Not reviewed by BNCS.** | 2 Jan 2027 |
| [`phase-2-backlog.md`](phase-2-backlog.md) | Work left for Phase 2. **Proposed.** | 2 Jan 2027 |
| [`final-report.md`](final-report.md) | Final report, **interim version**. | 2 Jan 2027 |
| [`AUDIT_2027-01-02.md`](AUDIT_2027-01-02.md) | Audit of the whole repository before the handover: what was wrong and is fixed in PR #220, the checks run, and the Compose check for both products. | 2 Jan 2027 |
| [`EVIDENCE_REQUIREMENTS_NEW-45_2026-12-26.md`](EVIDENCE_REQUIREMENTS_NEW-45_2026-12-26.md) | Adrika's list of what Baseline v2.2 asks for in CR-01 to CR-18, with a check against the baseline and Adrika's confirmation (NEW-45, clarification complete). Not a new BNCS decision. | 26 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md`](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) | **Latest BNCS decision** (Mohan Das): dictionary v0.9.2 conditionally approved but not active, final evidence reason codes, APR-49, DS-32 and DS-35 answered, handover framework accepted. With the build state of each point. | 31 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md`](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) | BNCS response of 30 December (Mohan Das): end date 3 January 2027, appointments, APR-20, APR-46 to APR-48, R8 and APR-21, with the build state of each point. Supplemented on 31 December. | 30 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md`](BNCS_DECISIONS_2026-12-25_APR-43_CLARIFICATIONS.md) | Three clarifications of APR-43 (reach of a Reviewer-confirmed evidence failure), **approved** by Mohan Das: several documents of one type, the meaning of "validity period", and one requirement per confirmation. Request and reply text, and build status. | 25 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md`](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) | BNCS response to approval request v1.2, **approved with targeted mandatory corrections** (Mohan Das). Message text, the final record, status and basis of every APR item with build status, items still open, Gates 2 to 5, closure sequence, and the check of `main` at `d3f38d5`. Not final acceptance. | 23 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-21_EVALUATION_PACK_AND_DICTIONARY.md`](BNCS_DECISIONS_2026-12-21_EVALUATION_PACK_AND_DICTIONARY.md) | BNCS reviews received 21 Dec: evaluation pack (**changes required**; interim evidence only) and attribute dictionary (**not approved**; Q5 to Q7 decided). Message text and state of each correction. | 23 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md`](BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md) | Log of Adrika's 17 Dec closure draft, the source-document audit, and D-22, D-09, D-23, D-27, D-14, D-16, D-20, D-24, D-07 and the CR-05 point. **Approved 23 Dec through request v1.2.** Build status is as of `19e0e7b`. | 17 Dec 2026, corrected 23 Dec |
| [`BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md`](BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md) | BNCS confirmation of Configuration Request v1.3, **confirmed with comments** by Mohan Das (reference `CFG-v1.3-CONF-01`). Active category Agriculture & Food (`AGRICULTURE_FOOD`) with `CUMIN_SEEDS` and `BLACK_PEPPER`; v1.3 §5 readings confirmed with amendments; final conditions v1.3-C1 to C8; closure status, code check, actions and closure package. | 14 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md`](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md) | BNCS directions on the v1.2 matching configuration request: CFG-01 to CFG-12, D-25 (approver of record) and the corrections required in v1.3. Message text, changes against the earlier record, code check, team readings, actions and evidence for v1.3. **Followed by the 14 Dec confirmation.** | 11 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-08_MATCHING.md`](BNCS_DECISIONS_2026-12-08_MATCHING.md) | BNCS response on AI matching, recorded 8 Dec 2026: D-04 (Reviewer-confirmed failure), D-05 (neutral ordering), D-21/D-26 reconfirmed, AI boundary (D-28), attribute configuration (D-29). **Amended 11 Dec 2026.** Message text, changes against the earlier record, verification against the code and actions. | 8 Dec 2026 |
| [`AUDIT_2026-11-21.md`](AUDIT_2026-11-21.md) | End-of-Week-4 repository and documentation audit: checks run, Baseline v2.2 gap analysis, findings AUD-01 to AUD-15, document-by-document status, weekly-report verification. **Historical:** its open findings were re-verified on 30 Nov 2026 and now live in the root [`ISSUES.md`](../../ISSUES.md). | 21 Nov 2026 |
| [`../daily-reports/README.md`](../daily-reports/README.md) | Weekly-report process, template and missing-report rules. | 30 Nov 2026 |
| [`../../ISSUES.md`](../../ISSUES.md) | Verified open issues, grouped by member, with the fix-and-mark workflow for agents (AGENTS.md §G). Re-audited 2 Jan 2027. | 2 Jan 2027 |

## How decisions are recorded

1. Business rules, scope and permissions are decided by BNCS. For the China-readiness and matching portion, Baseline v2.2 (16 Nov 2026) is the BNCS decision of record. Any deviation needs a change request approved by Mohan Das, Venture Build Director and CPO, the approver of record (D-25, v2.2 §15.3).
2. Technical decisions are recorded in [ARCHITECTURE.md §9](../ARCHITECTURE.md#9-technical-decision-record), and build-manual deviations awaiting approval in [§10](../ARCHITECTURE.md#10-build-manual-deviations-and-pending-approvals).
3. A decision is marked **Decided** or **Approved** only with an approver, a date and a pointer to the record. Everything else is **Proposed** or **Open**.

## Weekly cadence

| When | Ritual | Output |
|---|---|---|
| Monday | Sprint Start (chaired by Aryan) | Week target against the revised timeline, owners, blockers, decisions to escalate |
| Tuesday – Thursday | Weekly sprint meetings and integration check-ins (chaired by Aryan) | Contract changes agreed; blockers older than 24 hours raised (AGENTS.md §B rule 14) |
| Friday | Sprint Review and gate demo (chaired by Aryan) | Demo against the exit review; evidence linked; weekly reports submitted; review record added here |

## Still to add

Due by **3 January 2027**, in one handover ([final status list](handover-index.md#final-status-list)):

- Final versions of the handover index, runbook, limitations, Phase 2 backlog and final report.
- The final controlled copy of configuration request v1.3 with the 14 Dec comments (NEW-32).
- Weekly BNCS report copies or links.

From BNCS, when available: the verification that activates the dictionary (APR-14), the names for the final demonstration, and the historical approval records (APR-21).
