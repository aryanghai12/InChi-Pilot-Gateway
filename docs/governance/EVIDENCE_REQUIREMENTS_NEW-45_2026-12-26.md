# Evidence requirements for readiness criteria (NEW-45)

| | |
|---|---|
| **From** | Adrika T Kumar, Product UX and Commercial Workflow Analyst |
| **Received** | 26 December 2026, recorded by Aryan Ghai |
| **Basis** | [Baseline v2.2](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §§6 and 7 |
| **Status** | **Complete.** Clarification of the approved baseline, confirmed by Adrika on 26 December 2026 (§4). **Not a new BNCS decision**, and it needs none. It adds no blocking rule. |
| **Used by** | [ISSUES.md](../../ISSUES.md) NEW-45 (closed) and NEW-49 (rule approved 30 Dec 2026, APR-47; to build), item 4 of the [decision request](BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md) |

## 1. Text as received

Only the layout is changed.

> **NEW-45 — Baseline Evidence Requirement Clarification**
>
> Owner: Product/UX
> Reference: Baseline v2.2, Sections 6–7
> Status: Product/UX clarification based on existing approved baseline.

**1. Criterion-wise requirements**

| Criterion | Requirement to record |
|---|---|
| CR-01 | Supplier identity information must be recorded. No universal supporting document is specified. |
| CR-02 | Where the supplier is not the manufacturer, record the supplier's authorisation or supply relationship. |
| CR-03 | GSTIN is conditional on legal applicability. |
| CR-04 | IEC is required when export is proposed. Missing IEC blocks Ready for Matching in that situation. |
| CR-05 | Export history may be self-declared, including a declaration of no export history. A supporting document reference is optional. |
| CR-06 | At least one product record must be linked. |
| CR-07 | Record product category and HS code as specified by the baseline; preserve Unknown where permitted. |
| CR-08 | Record the technical specifications required by the baseline for buyer comparison. |
| CR-09 | Record capacity, quantity, unit and period. |
| CR-10 | Record MOQ and lead time using the applicable units and values. |
| CR-11 | Record indicative price, currency and basis where required by the buyer requirement. |
| CR-12 | Record packaging information, including applicable pack size and shipping unit. |
| CR-13 | Record referenced certificates, reports and product documents. Each referenced document must have an evidence condition. An explicit declaration of none must be preserved. |
| CR-14 | Record identified expiry, inconsistency or discrepancy and the applicable evidence condition. |
| CR-15 | Record relevant China-specific declarations. |
| CR-16 | Record English and Mandarin information status. Machine-generated translation alone must not be represented as Human Reviewed. |
| CR-17 | Record the logistics information required by the baseline, including route, dispatch point and Incoterm. |
| CR-18 | Record declared limitations and discrepancies with explanatory notes where applicable. |

**2. Baseline evidence conditions**

Use the existing evidence-condition vocabulary:

- NOT_PROVIDED
- SELF_DECLARED
- DOCUMENT_RECEIVED_UNVERIFIED
- OFFICIAL_SOURCE_CHECKED
- THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED
- THIRD_PARTY_REPORT_SOURCE_CHECKED
- EXPIRED
- DISCREPANCY
- NOT_APPLICABLE

**3. Recording rules**

1. Preserve the distinction between declarations, received documents and source-checked documents.
2. Link referenced certificates and reports to their EvidenceItem records.
3. Record the applicable evidence condition for each referenced document.
4. Preserve conditional requirements rather than treating them as universally mandatory.
5. Do not make optional supporting documents mandatory.
6. Do not introduce new documentary requirements beyond Baseline v2.2.

**4. Scope boundary**

This entry documents existing Baseline v2.2 requirements for traceability. It does not introduce new BNCS policy or independently establish additional readiness-blocking rules.

Decision status: Existing baseline clarification; no new policy approval requested.

## 2. Check against Baseline v2.2

Read by Aryan on 26 December. The 18 rows and the nine conditions agree with §§6 and 7. The baseline is more specific in three rows, and its text applies:

| Criterion | Baseline v2.2 §6 also says |
|---|---|
| CR-08 | The answer No or Partial gives Information Required |
| CR-17 | Unknown is allowed, but may block a requirement with mandatory delivery terms |
| CR-18 | Submission is blocked until the contributor confirms it |

## 3. What this settles, and what is a separate decision

**Settled:** no criterion needs a document in every case. CR-02, CR-03, CR-04 and CR-11 depend on a condition. The document for CR-05 is optional.

**Separate decision (APR-47, approved 30 December 2026):** when an expired or disputed document stops Ready for Matching. AC-07 speaks of "an expired mandatory document", and §6.2 of an "unresolved mandatory discrepancy", but v2.2 does not say when a document is mandatory. BNCS decided this on 30 December ([record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §4). The backend check is not built yet (NEW-49). Until then the Reviewer checks expiry dates and discrepancies by hand.

> **Update, 30 December 2026.** BNCS approved APR-47 ([record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §4): missing, expired or disputed **mandatory** evidence blocks supplier-product readiness, enforced in the backend. BNCS did not approve commodity evidence mappings or a list of mandatory evidence. This list therefore stays a clarification of v2.2, and adds no evidence requirement.

## 4. Confirmation by Adrika, 26 December 2026

Received by Aryan. Text as received; the recommendation for item 4 is quoted in full in the decision request.

> I confirm the revised Annex A wording for APR-20. It reflects the approved matching direction, including deterministic mandatory checks, neutral ordering, no scoring or ranking, and human Reviewer authority.
>
> I also confirm that the NEW-45 criterion-wise evidence list recorded in the repository accurately represents my Product/UX clarification based on Baseline v2.2.
>
> For Item 4 (APR-47), please use my recommendation above as the proposed decision wording for BNCS confirmation.
>
> My confirmation covers the wording and evidence clarification, not acceptance of the implemented build or UAT.
