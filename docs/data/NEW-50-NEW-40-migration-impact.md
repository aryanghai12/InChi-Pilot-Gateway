# Migration impact: supplier/product version history, run/result immutability (NEW-50) and lab report fields (NEW-40)

| | |
|---|---|
| **Owner of this change** | Vishal Chauhan (`data` / `db`) |
| **Migrations** | `registry.0007_productversion_supplierversion_and_more`, `registry.0008_backfill_supplier_product_versions`, `matching.0005_matchresult_evidence_snapshot`, `matching.0006_matchresult_product_snapshot_and_more` |
| **Basis** | BNCS decisions APR-45 (23 Dec 2026), APR-46 and APR-48 (30 Dec 2026); `ISSUES.md` NEW-50 and NEW-40 |
| **Reviewers** | Abhishek (API / `persister.py` wiring), Alok (matching engine rule & demo), Harish (tests), Albert (BNCS verification for NEW-50) |

## What changes

### NEW-50 — Append-only supplier/product versions and immutable match records

| Area | Change |
|---|---|
| `registry.SupplierVersion` | New append-only table storing a full JSON copy (`content`) of a `Supplier` at each `version`, unique per `(supplier, version)`, `on_delete=PROTECT`. Mirrors `demand.BuyerRequirementVersion`. |
| `registry.ProductVersion` | New append-only table storing a full JSON copy (`content`) of a `Product` at each `version`, unique per `(product, version)`, `on_delete=PROTECT`. Mirrors `demand.BuyerRequirementVersion`. |
| `matching.MatchRun` | Adds `contract_version` and `dictionary_version` (blank until APR-14 dictionary is approved). Adds `save()` / `delete()` immutability guards. |
| `matching.MatchResult` | Adds nullable `PROTECT` FKs `supplier_snapshot` and `product_snapshot`, plus `evidence_snapshot` (`JSONField`, default `[]`). Validates snapshot IDs and versions in `save()`. Adds `save()` / `delete()` immutability guards. |
| PostgreSQL triggers | Adds `BEFORE UPDATE OR DELETE` triggers on `registry_supplierversion`, `registry_productversion`, `matching_matchrun`, and `matching_matchresult`. |
| `registry.0008` backfill | Copies one current-version row per existing `Supplier` and `Product` (with `backfilled=True`), mirroring `demand.0006_backfill_requirement_versions`. Older overwritten content is not invented. |

### NEW-40 — Laboratory report test date and lot number

| Area | Change |
|---|---|
| `registry.EvidenceItem` | Adds `test_date` (`DateField`, nullable) and `lot_number` (`CharField`, blank default `""`). No default date or lot is invented. |
| `registry.ConfirmedEvidenceFailure` | Adds `lot_number` (`CharField`, blank default `""`). Updates `registry_confirmed_failure_scope_complete` so pre-NEW-39 empty rows keep `lot_number=""`. Updates `applies_to()` so a confirmed failure with a `lot_number` applies only to evidence with the same tested lot. |
| APR-14 boundary | **No** commodity attributes requiring laboratory reports are configured, because dictionary v0.9.2 (APR-14) is still not approved. |

## What happens to existing data

- `registry.0008_backfill_supplier_product_versions` copies one row for each existing `Supplier` and `Product` at its current version (`backfilled=True`), so new runs linked by `persister.py` immediately receive non-null `supplier_snapshot`/`product_snapshot` links. `seed_demo` also records initial v1 rows idempotently.
- All migrations are additive only. No existing rows are dropped or rewritten.
- Existing `MatchRun` rows keep `contract_version=""` and `dictionary_version=""`.
- Existing `MatchResult` rows keep `supplier_snapshot=NULL`, `product_snapshot=NULL`, and `evidence_snapshot=[]` (not recorded; no history is fabricated).
- Existing `EvidenceItem` and `ConfirmedEvidenceFailure` rows keep `test_date=NULL` and `lot_number=""`.
- **Reversibility:** Rolling back removes the triggers, new columns, and `SupplierVersion`/`ProductVersion` tables without touching existing `Supplier`, `Product`, `MatchRun`, `MatchResult`, or `EvidenceItem` data.
- **Note for `seed_demo`:** On PostgreSQL, the new triggers block raw SQL `UPDATE`/`DELETE` on `matching_matchrun` and `matching_matchresult`. If a demo database still holds a legacy fixture (the Phase 2 product, a Phase 2 run or the old product-type rule code), `seed_demo` stops with a message that asks you to reset the demo database. The Phase 2 product is refused on every database, because `registry.0008` gives it a stored version.

## Who else is affected

| Area | Required follow-up | Owner |
|---|---|---|
| Supplier/Product edit & archive views | Call `SupplierVersion.record()` / `ProductVersion.record()` inside the same transaction as each edit/archive. **Done in PR #214.** | Abhishek |
| Evidence serializers & API | Expose `test_date` and `lot_number` on `EvidenceItem` and `lot_number` on `confirm-failure`. **Done in PR #214;** the form in PR #220. | Abhishek |
| `matching/services/persister.py` | Populate `contract_version`, `dictionary_version` (empty until APR-14), `supplier_snapshot`, `product_snapshot`, and `evidence_snapshot`. **Done in PR #207.** If the current version of a supplier or product was never stored, the persister stores it with the run. If the record changed during the run and the used version was never stored, the API answers 409 and nothing is saved. | Alok |
| Matching engine (NEW-40) | Apply 90-calendar-day check from `test_date` to the evaluation date (`EVIDENCE_EXPIRED`), lot check (`EVIDENCE_SCOPE_MISMATCH`), and missing-evidence code (APR-48). **Done in PR #210;** at readiness in PR #215. | Alok |
| Verification | Day 90 / day 91 / different-lot / missing-evidence tests (NEW-40); PostgreSQL trigger and backup/restore verification + Albert demo (NEW-50). **Tests and restore done on 1 Jan 2027** (PRs #216, #217). The demonstration for Albert is open. | Harish / Alok / Albert |
