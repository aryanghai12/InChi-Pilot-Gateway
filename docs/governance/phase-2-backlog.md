# Phase 2 backlog

| | |
|---|---|
| **Owner** | Aryan Ghai |
| **State** | **Proposed, 30 December 2026, checked on 2 January 2027.** Not reviewed by BNCS. Nothing here is approved for building, and no Phase 2 work is allowed in the current week (BNCS, 30 Dec). |
| **Rule** | Each item needs BNCS approval, an owner and an effort estimate first. |

Work that belongs to the current pilot is not listed here. It is in [ISSUES.md](../../ISSUES.md). What is unfinished on 3 January 2027 passes to BNCS through the [final status list](handover-index.md#final-status-list).

## Moved to Phase 2 by BNCS

BNCS approved these deferrals on 23 December 2026.

| ID | Item | Basis | Needs first |
|---|---|---|---|
| P2-01 | Opportunity pipeline with stages, owner and next action | D-24, D-07 (APR-10, 11, 34) | Approved stages. The team's proposal: Initiated, Discovery, Negotiation, Closed |
| P2-02 | The other four categories: Minerals & Metals, Marine Products, Chemicals, Petroleum Products | CFG-04 (APR-34) | Product types and an attribute dictionary for each |
| P2-03 | Draft Mandarin translation, with human confirmation | D-28, D-20 (APR-34) | A model decision, a security review and BNCS approval |
| P2-04 | Full Mandarin interface | APR-34 | User research with Mandarin-speaking users |

## Proposed by the team

| ID | Item | Why | Needs first |
|---|---|---|---|
| P2-05 | Evidence file upload | Reviewers see the document itself | Secure storage, malware scanning, access rules |
| P2-06 | Controlled evidence types used in matching | Removes the comparison by document name (L-06) | An approved code list |
| P2-07 | Structured supplier specifications for more products. The storage and forms of the first four attributes can be reused (NEW-54) | More comparisons without free text | Approved attributes |
| P2-08 | Reminders for expiring evidence and waiting reviews | Less manual checking | Notification rules |
| P2-09 | Side-by-side comparison of candidates | Faster review | UX design |
| P2-10 | Trends and approved exports | Reporting to management | Metric definitions |
| P2-11 | Read-only auditor role | Independent review of history | A change to the approved role matrix |
| P2-12 | Second reviewer for selected decisions | More control over important decisions | A BNCS rule on when it applies |
| P2-13 | Supplier self-service entry | Less data entry for BNCS | A new security and privacy assessment |
| P2-21 | Archive and restore a single product on the screens | The API does not offer it (L-15) | — |
| P2-14 | Trade, customs, logistics or CRM connections | Fewer manual checks | Data-governance review |

## Technical work before any hosted use

| ID | Item | Basis |
|---|---|---|
| P2-15 | HTTPS, HSTS and secure cookies | R2, [staging checklist](../security/STAGING_CHECKLIST.md) |
| P2-16 | Content policy without inline scripts | R3 |
| P2-17 | Limit on how often a user can start a run | R11, F4 |
| P2-18 | Independent penetration test | R1 |
| P2-19 | Upgrade `jsdom` (with `parse5`) and `vitest` (with `@vitest/mocker`), then retest. **Owner:** Priyanka until the handover, then BNCS. **Target date:** before any production use; BNCS sets the date. **Status:** open, conditionally accepted for the pilot on 30 Dec 2026; not retested | R8 |
| P2-20 | Monitoring, scheduled backups and a timed restore with realistic data volume | R10 limits |

Earlier ideas are in [MVP_FEATURES §10](../MVP_FEATURES.md#10-phase-2-candidates). Semantic similarity is not on this list, because BNCS did not approve it (D-11, D-28).
