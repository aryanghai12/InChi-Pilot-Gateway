# BNCS final approval and handover direction — 31 December 2026

| | |
|---|---|
| **Recorded by** | Aryan Ghai, Technical Project Coordinator (AGENTS.md §C1) |
| **Decided / recorded** | 31 December 2026 |
| **From** | Mohan Das, Programme Sponsor, Venture Build Director, Chief Product Officer, BNCS Product Authority and approver of record (D-25) |
| **Answers** | [NEW-32 dictionary approval pack](../source-documents/NEW32_APR14_Attribute_Dictionary_v0.9.2_DRAFT.pdf) (7 pages, Adrika) and the [final handover and acceptance submission](../source-documents/InChi_BNCS_Final_Handover_and_Acceptance_Submission.pdf) (4 pages) |
| **Source** | [Direction PDF, 3 pages](../source-documents/InChi_BNCS_Final_Approval_and_Handover_Direction.pdf). **If this record and the PDF differ, the PDF governs.** |
| **Outcome** | **Approved with limited conditions.** It supplements the [response of 30 December](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md). No further decision request or revised approval document may be sent. The deadline stays **3 January 2027** |
| **What this is not** | Not engine acceptance, UAT, security certification, Gate 5 acceptance, production readiness or a completed MVP |
| **Tracked in** | [REGISTERS §1.1e](REGISTERS.md#11e-bncs-final-direction-of-31-december-2026), [ISSUES.md](../../ISSUES.md), [handover index](handover-index.md) |

## 1. Attribute dictionary (APR-14, D-29, NEW-32): conditional approval

**Accepted:** the Agriculture & Food dictionary for cumin seeds and black pepper only, rows AGF-A-002 to AGF-A-006. Product type stays a separate mandatory exact-match registry field. AGF-A-001 and AGF-A-007 stay withdrawn. Foreign matter and factory audits are excluded.

**The approval covers only these two files:**

| File | SHA-256 |
|---|---|
| [`InChi_Attribute_Dictionary_v0.9.2_FINAL.pdf`](../source-documents/InChi_Attribute_Dictionary_v0.9.2_FINAL.pdf) | `f5f9d4f11fda27ca21117356265015f88c71358e66ff1de0ec5357055a5941b8` |
| [`InChi_BNCS_Approval_Sheet_v0.9.2_FINAL.pdf`](../source-documents/InChi_BNCS_Approval_Sheet_v0.9.2_FINAL.pdf) | `cf2405d92d18abbeb72a0dbd753e20981942e9081c61e8b27629e055b2253728` |

The copies in this repository have exactly these hashes (`sha256sum`, 31 December 2026). BNCS states that it has not inspected the files yet, so this team check does not replace its own.

| Question | Answer |
|---|---|
| What may be built now? | The four non-grade attributes (`spec.product_form`, `spec.moisture_content`, `spec.extraneous_matter`, `spec.packaging_type`) and their technical controls |
| May they be used in matching? | **Not yet.** They stay switched off until all three conditions below are met |
| Condition 1 | BNCS verifies the exact files and hashes |
| Condition 2 | The BNCS Product Authority confirms the attribute definitions and the mandatory evidence mappings from those files |
| Condition 3 | The required controls are built and their tests pass |
| Grade and grade scheme | **Inactive** until BNCS confirms the standard code, edition, amendment, effective date and source |
| Statutory or reference limits | Not to be used as matching rules while unverified |
| Editorial errors in dictionary §5.2 | Known limitation, reference only. No reissue and no new sign-off |

Conditions 1 and 2 belong to BNCS. No new approval pack is needed from the team.

## 2. Binding clarifications

**Evidence reason codes (APR-48, APR-45).** This settles the open question in NEW-32 §5.

| Condition | Outcome | Code |
|---|---|---|
| Required evidence is missing | UNKNOWN | `MISSING_EVIDENCE` |
| Evidence has expired | UNKNOWN | `EVIDENCE_EXPIRED` |
| Wrong lot or wrong subject | UNKNOWN | `EVIDENCE_SCOPE_MISMATCH` |

A report is current from day 0 to day 90, counted from the test date to the evaluation date (at the readiness gate: the date of that check). A future test date is invalid. The submission date is audit data only.

**Confirmed evidence failure (APR-43).** The rule of 30 December applies. A failure is limited to the named evidence record, subject, lot, buyer requirement and criterion. It does not spread, and it does not lapse on expiry or a date correction. Valid replacement evidence may satisfy the criterion, and the failure history is kept. Without qualifying evidence the result is FAIL only if there is applicable evidence and a Reviewer has confirmed a failure on all of it. Otherwise it is UNKNOWN.

**Technical controls (APR-46; A1 to A7, B5 and C6 in NEW-32 §6).**

- Use approved keys and operators, stable evidence identifiers, generic reason codes, and separate assurance, declaration and verification fields.
- Validate numbers. Never round or convert them implicitly.
- **Keep immutable dictionary, rules and input versions for every evaluation**, directly or through an immutable link to the batch.
- An invalid historical candidate value is UNKNOWN unless an approved rule requires FAIL. An invalid buyer input blocks readiness.
- No cosmetic refactors.

## 3. The three open policy points

| Point | Decision |
|---|---|
| **APR-49**, earlier readiness results (NEW-35) | Count only the latest Review Complete assessment, once per exact product, for current readiness and matching. Earlier results are separate audit history. **Exclude archived suppliers and archived products.** No backfill |
| **DS-32**, size of the demonstration data | **No numerical quota.** Use the existing synthetic data. Record its size, version, origin and coverage, and disclose the cases it does not cover. No bulk data creation |
| **DS-35**, evidence below the required assurance level | It cannot satisfy the criterion: UNKNOWN, unless a confirmed failure applies separately. Qualifying replacement evidence may satisfy it. A mandatory UNKNOWN gives `INFORMATION_REQUIRED` when there is no mandatory FAIL. A self-declaration counts only if explicitly permitted, and never satisfies `source_check` |

## 4. Handover

The submission is accepted as the **final close-out framework**. BNCS notes that its status table discloses gaps and does not prove that all deliverables are complete. Receipt and verification of the indexed ZIP are recorded when it is actually transferred.

**One submission by 3 January 2027:**

- **Build and tests (APR-27, APR-35):** finish the approved changes; give the final commit, setup instructions and the tests that were actually run.
- **Presentation (APR-36, APR-37):** the working journey for **both products** with existing synthetic data: findings, disposition, audit history, and a controlled failure with retry. If BNCS cannot attend, a recording of live interface actions. No stored fixtures.
- **Evidence:** the six packs (APR-38), limitations, Phase 2 backlog and remediation register (APR-39, R8), the available R7, R10 and UAT evidence, the exact dictionary pair and the master index.
- **Outstanding items:** one list with status, impact, evidence or gap, next action and proposed BNCS owner. Failed and unexecuted tests are named.

**After the handover, BNCS** reviews evidence, risk and UAT (Albert), reconciles APR-21 and the v1.2 signature records, verifies the dictionary pair, and settles deferred standards and configuration. Unfinished work passes to BNCS. No further extension and no Phase 2 work is authorised.

**Gate 5 does not change:** partial, supervised, non-production technical prototype, until BNCS verifies the prerequisites and records a new review and closure decision.

## 5. State of the build against these decisions

Read in the code on `main` at `25e94b5` on 31 December 2026. This is a source check, not a test run.

| Decision | On `main`? | Issue |
|---|---|---|
| Dictionary attributes, built but switched off | **No** | NEW-54 |
| Three evidence codes, day 0 to 90, lot and subject | **No.** Test date and lot are stored (PR #204); the rule and codes are missing | NEW-40 |
| APR-43 rule | **Yes** for record, subject and requirement. The model limits a failure to its lot (PR #204). The engine matches evidence by type | NEW-39 |
| Dictionary, rules and input versions for every evaluation | **Partly.** The storage exists (PR #204). Runs do not fill it yet; PR #207 is open | NEW-50 |
| APR-49: latest review once per product; history separate | **Yes** | NEW-35 |
| APR-49: archived suppliers excluded | **Yes** | NEW-35 |
| APR-49: archived **products** excluded | **Matching: yes. Dashboard: no.** `apps/dashboard/queries.py` leaves out archived suppliers only | NEW-35 |
| DS-35: evidence below the level, self-declaration | **Yes** (`satisfies()` and `assess_evidence()` in the engine) | — |
| DS-32: data size | `seed_demo` creates 3 suppliers, 6 products, 3 requirements and 7 stored runs. Version, origin and coverage still to be written down | NEW-53 |

**Update, 2 January 2027:** everything in this table that can be built without a further BNCS decision is now built; the table above is the earlier state. Current state: [register](REGISTERS.md#11-business-decisions) and [audit](AUDIT_2027-01-02.md).

## 6. Notes for the record

- **What changes from 30 December.** APR-14 moves from "not approved" to "conditionally approved, not active". APR-49, DS-32 and DS-35 are answered. The instruction to correct the dictionary is withdrawn: the v0.9.2 files must stay exactly as they are, because a changed file has another hash.
- **A live *Eligible* result** still needs active attributes, so it depends on BNCS conditions 1 and 2 and on NEW-54.
- **NEW-32 pack.** Its status line says "Draft, not yet BNCS-approved" and its §7 names rules `v2.2-rules-r3`. That was the position when it was written. `main` has rules `v2.2-rules-r5`.
- **File name.** The pack arrived as `NEW32_APR14_Attribute_Dictionary_v0.9.2_DRAFT (1).pdf`. It is filed without the " (1)"; the content is unchanged.
- **The ZIP** named in the submission is not in this repository. Its transfer to BNCS is not confirmed here.

| Filed PDF | SHA-256 |
|---|---|
| `InChi_BNCS_Final_Approval_and_Handover_Direction.pdf` | `1d842e119060bc2cd3cdb27fe81cd580fd4af9f127474605f566b46ced946e70` |
| `InChi_BNCS_Final_Handover_and_Acceptance_Submission.pdf` | `2b3f261fafc924c9f75b41dc9510b34c32195bafbf83b76971a2fca8252f95f5` |
| `NEW32_APR14_Attribute_Dictionary_v0.9.2_DRAFT.pdf` | `ca7d30e8ba5f62bd87805c105a0075e509752fea9a075c755e34575a36dc0c5c` |
