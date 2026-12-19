# Delivery Governance

**Owner:** Aryan Ghai, Technical Project Coordinator, Product Operations and Integration Governance (AGENTS.md §C1).
**Scope:** sprint cadence, backlog, registers, decisions, interface coordination, integration evidence and review packs.

## Documents

| Document | Purpose | Last updated |
|---|---|---|
| [`REGISTERS.md`](REGISTERS.md) | Decision register (business and technical, with the **pending-decision escalation list**), risks, issues, dependencies, interface contracts, change-request log (`CRQ-###`, v2.2 §15.3; CRQ-002 and CRQ-003 approved 17 Dec), gate register and source discrepancies DS-17+. Includes the v1.3 confirmation conditions (§1.1b). | 17 Dec 2026 |
| [`INTEGRATION_PLAN.md`](INTEGRATION_PLAN.md) | Components, the eight interface contracts with their verified endpoints and wiring status, gate content, the Week 6 integration sequence (replanned after Week 5), the Week 7 sequence and the Week 8 sequence after the v1.3 confirmation. | 14 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md`](BNCS_DECISIONS_2026-12-17_DECISION_AND_GATE_CLOSURE.md) | Decision and gate closure (reviewer Aryan Ghai). It logs Adrika's 17 Dec *BNCS Decision & Gate Closure* draft in full and closes the decisions that were built but not logged, as BNCS decisions from meetings or calls: D-22 (three roles, build manual; CRQ-002), D-09, D-23, D-27 and D-14 (as built; CRQ-003), D-16, D-20 and the D-03 CR-05 point. It closes D-24 (M8 to Phase 2, later source governs) and defers D-07. It also records the source-document audit, corrections to the draft, the CFG and gate status on `main` at `19e0e7b`, and the merged-main regression. | 17 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md`](BNCS_DECISIONS_2026-12-14_CONFIG_v1.3_CONFIRMATION.md) | BNCS confirmation of Configuration Request v1.3, **confirmed with comments** by Mohan Das (reference `CFG-v1.3-CONF-01`). Active category Agriculture & Food (`AGRICULTURE_FOOD`) with `CUMIN_SEEDS` and `BLACK_PEPPER`; v1.3 §5 readings confirmed with amendments; final conditions v1.3-C1 to C8; closure status, code check, actions and closure package. | 14 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md`](BNCS_DECISIONS_2026-12-11_MATCHING_CONFIG.md) | BNCS directions on the v1.2 matching configuration request: CFG-01 to CFG-12, D-25 (approver of record) and the corrections required in v1.3. Message text, changes against the earlier record, code check, team readings, actions and evidence for v1.3. **Followed by the 14 Dec confirmation.** | 11 Dec 2026 |
| [`BNCS_DECISIONS_2026-12-08_MATCHING.md`](BNCS_DECISIONS_2026-12-08_MATCHING.md) | BNCS response on AI matching, recorded 8 Dec 2026: D-04 (Reviewer-confirmed failure), D-05 (neutral ordering), D-21/D-26 reconfirmed, AI boundary (D-28), attribute configuration (D-29). **Amended 11 Dec 2026.** Message text, changes against the earlier record, verification against the code and actions. | 8 Dec 2026 |
| [`AUDIT_2026-11-21.md`](AUDIT_2026-11-21.md) | End-of-Week-4 repository and documentation audit: checks run, Baseline v2.2 gap analysis, findings AUD-01 to AUD-15, document-by-document status, weekly-report verification. **Historical:** its open findings were re-verified on 30 Nov 2026 and now live in the root [`ISSUES.md`](../../ISSUES.md). | 21 Nov 2026 |
| [`../daily-reports/README.md`](../daily-reports/README.md) | Weekly-report process, template and missing-report rules. | 30 Nov 2026 |
| [`../../ISSUES.md`](../../ISSUES.md) | Verified open issues, grouped by member, with the fix-and-mark workflow for agents (AGENTS.md §G). Re-audited 8 Dec 2026 after PRs #113, #116 and #118; updated 11 Dec for the BNCS directions; updated 14 Dec for the v1.3 confirmation and the merge of PRs #126, #131 and #132. | 14 Dec 2026 |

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

- Gate 1 and Gate 2 review records (outcome, approver, conditions, evidence links).
- Gate 3 feature-freeze decision record. The decisions it waited for (D-22, D-23, D-24, D-27) were decided on 17 Dec 2026; the freeze itself is still to be recorded with an approver.
- Gate 4 review record (11 Dec 2026) and Gate 5 record (18 Dec 2026).
- The final controlled copy of the configuration request with the 14 Dec comments, approval date and reference (NEW-32), and the closure package (v1.3-C7): the original D-02/CRQ-001 approval source, the test report (now [`docs/ai/TEST_REPORT_v1.3.md`](../ai/TEST_REPORT_v1.3.md), with the merged-main re-run in the 17 Dec record) and the fixed technical documents (PRs #130 and #140 merged).
- BNCS approval of the cumin seeds and black pepper attribute dictionary (D-29, v1.3-C6).
- BNCS answer to the 17 Dec closure draft §9 (confirm the decision directions, the items that can be formally closed, and the remaining owners), and final BNCS acceptance at Gate 5.
- Weekly BNCS report copies or links.
