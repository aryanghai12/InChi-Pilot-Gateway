# Demo Data Summary (`seed_demo`) — Size, Version, Origin, Coverage and Gaps

| | |
|---|---|
| **Prepared by** | Vishal Chauhan (`data` / `db`) for review with Harish Pal (`qa`) |
| **Date** | 1 January 2027 |
| **Command** | `backend/apps/matching/management/commands/seed_demo.py` |
| **Rule / engine tag** | `engine = "issue_029_synthetic_fixture"`, `rules_version = "issue-029-fixture-v1"` |
| **Origin** | 100% synthetic, deterministic UUID fixture data created inside `seed_demo.py`. **No** real supplier, buyer, personal, or confidential data is used. |

---

## 1. Size & Initial Versions

| Record type | Count | Initial version | Notes |
|---|---|---|---|
| Demo user accounts | 3 | n/a | `demo-platform-admin@bncs.local`, `demo-commercial-analyst@bncs.local`, `demo-reviewer@bncs.local` (password from `DEMO_USER_PASSWORD`; unusable password if unset) |
| Suppliers (`registry.Supplier`) | 3 | v1 (`SupplierVersion` v1 recorded idempotently) | All `COMPLETE`, country `IN`, type `MANUFACTURER` |
| Products (`registry.Product`) | 6 | v1 (`ProductVersion` v1 recorded idempotently) | 3 `CUMIN_SEEDS` + 3 `BLACK_PEPPER`, all `AGRICULTURE_FOOD`, `ACTIVE`, origin `IN`, `USD`/`FOB`/`METRIC_TONNE`, lead time `15 DAYS` |
| Buyer requirements (`demand.BuyerRequirement`) | 3 | v1 (`BuyerRequirementVersion` v1 recorded idempotently) | 2 `READY_FOR_MATCHING` (1 cumin seeds, 1 black pepper), 1 `DRAFT` (incomplete evidence criteria) |
| Readiness assessments (`readiness.ReadinessAssessment`) | 5 | v1 | Linked to 5 of the 6 products (`20000000-0000-4000-8000-000000000002` intentionally has no Review Complete assessment) |
| Evidence items (`registry.EvidenceItem`) | 4 | n/a | Metadata-only synthetic evidence records linked to products |
| Assessment evidence links (`readiness.AssessmentEvidence`) | 2 | n/a | Links evidence records to readiness assessments |
| Match runs (`matching.MatchRun`) | 7 | Linked to v1 inputs | Deterministic UUIDs `50000000-...-01` through `50000000-...-07`, `supplier_status_mapping_version = "mvp-supplier-status-v1"` |
| Match results (`matching.MatchResult`) | 7 | 1 result per run | Synthetic findings using engine rule codes (`REQUIRED_EVIDENCE`, `COMMERCIAL_FIT`, `PRODUCT_TYPE`, etc.) |
| Audit events (`audit.AuditEvent`) | 7+ | Immutable | One `match_run` audit event per seeded run (plus any subsequent API actions) |

**Reseed behaviour (NEW-50, PR #204):** Reseeding **does not** reset existing `Supplier`, `Product`, or `BuyerRequirement` version numbers back to `1`. If a record was edited after seeding, restoring its demo content writes a **new append-only version** (`max(latest, current) + 1`), while historical seeded `MatchRun` / `MatchResult` rows stay untouched and immutable on PostgreSQL.

---

## 2. Coverage

What the seeded dataset **does** cover:
- All 3 implemented RBAC roles (`platform_admin`, `commercial_analyst`, `reviewer`) with safe password handling (`DEMO_USER_PASSWORD` or unusable password).
- Active MVP category (`AGRICULTURE_FOOD`) and both approved pilot product types (`CUMIN_SEEDS`, `BLACK_PEPPER`).
- Controlled units (`METRIC_TONNE`), lead-time unit (`DAYS`), and ISO country code (`IN`).
- Matching outcomes across `ELIGIBLE`, `INFORMATION_REQUIRED`, and `NOT_ELIGIBLE`, including:
  - Product excluded due to missing Review Complete assessment (`20000000-...-02`).
  - Product-type mismatch (`PRODUCT_TYPE` rule, run `50000000-...-07`).
  - Commercial-fit / price mismatch (`20000000-...-05`, price `1500–1800` vs requirement max `1200`).
  - Draft requirement with incomplete evidence criteria (`30000000-...-03`).
- Evidence scenarios referenced by the seeded requirements (`PHYTOSANITARY_CERTIFICATE`, `QUALITY_CERTIFICATE`, `ORGANIC_CERTIFICATE`).
- Append-only version history for `SupplierVersion`, `ProductVersion`, and `BuyerRequirementVersion`, plus immutable `MatchRun` / `MatchResult` / `AuditEvent` records.

---

## 3. Known Gaps & Limits

- **Dataset size (`DS-32`, decided 31 Dec 2026):** BNCS confirmed there is **no numerical quota** ([final direction](../governance/BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md)). Use the existing synthetic dataset (3 suppliers, 6 products, 3 requirements, 7 runs) with no bulk data creation; this document records its size, version, origin, coverage, and the cases it does not cover.
- **No inactive Phase 2 categories seeded:** Legacy Phase 2 fixture (`20000000-...-07`, `Textiles`) was removed so all seeded products sit in the active `AGRICULTURE_FOOD` category.
- **No archived suppliers or archived products seeded:** Dashboard exclusion of archived suppliers and archived products (APR-49, NEW-35) is verified by unit/API tests rather than the default seed dataset.
- **No pre-seeded `LAB_REPORT` lot/date fixtures (`NEW-40`):** `test_date` and `lot_number` columns exist on `EvidenceItem` and `ConfirmedEvidenceFailure`, but `seed_demo` does not yet seed 90-day boundary (day 90 vs day 91) or cross-lot lab-report records.
- **Historical `seed_demo` runs use `issue_029_synthetic_fixture`:** They are synthetic fixture records for demo/UI display, not live runs executed through the FastAPI matching engine. On a fresh seed, `seed_demo` saves through `DjangoMatchRunPersister`, so all 7 runs store `contract_version = "0.8.0"` and version links, and 6 of the 7 results store a populated `evidence_snapshot` (product `20000000-0000-4000-8000-000000000005` has no evidence). Only `dictionary_version` stays blank; runs seeded before PR #207 may lack these fields.
- **No real/personal data, no binary uploads, and no embeddings:** Evidence is metadata-only (D-10); embedding model is **closed, not approved** (D-11); no LLM is used (D-20).
