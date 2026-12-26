# Week 6 — Database Index Review

Date: 26 November 2026

## Review outcome

The existing models already covered most lookup fields. After PostgreSQL
became available, representative recent-first list and audit-history queries
were run with `EXPLAIN (ANALYZE, BUFFERS)`. Added composite indexes for the
common filter-plus-order patterns:

- Supplier status and most-recent update.
- Product category and unit, then most-recent update.
- Buyer requirement status and matching readiness, then most-recent update.
- Assessment workflow state, then most-recent update.
- Audit object type and ID, then most-recent event.

These are workload-shaped indexes, not a claim that the currently small demo
dataset has measurable latency problems. The indexes in this package apply to
`database/apps/`; they do not add indexes to the live API's
`backend/apps/` models or migrations.

## Existing model indexes

| Area | Indexed fields | Expected lookup |
|---|---|---|
| Suppliers | `legal_name`; `supplier_type, record_status`; `updated_at` descending | Search/list, type/status filtering and recent updates |
| Products | `supplier, category_code`; `category_code, unit_of_measure`; `supplier, updated_at` descending | Supplier catalogue, category/unit filtering and recent supplier products |
| Buyer requirements | `requirement_status`; `completeness_status`; `matching_ready`; `owner_user`; `target_market`; `product_category_id`; `updated_at` descending | Status, owner, market, category, readiness and recent-update filters |
| Requirement versions | `requirement, version`; `created_at` descending | Requirement history and recent version lookup |
| Readiness assessments | `supplier, workflow_state`; `workflow_state, readiness_outcome`; `updated_at` descending | Supplier assessment history and review/outcome filtering |
| Questionnaire responses | `assessment, criterion_id`; `response_state` | Assessment detail and response-state filtering |
| Evidence | `assessment, criterion_id`; `evidence_condition`; `expiry_date` | Assessment evidence, condition and expiration queries |
| Readiness blockers | `assessment, active` | Active blockers for an assessment |
| Audit events | `object_type, object_id`; `occurred_at` descending | Object history and recent audit events |

### Week 6 composite indexes added

| Model/table | Index | Intended query shape |
|---|---|---|
| `Supplier` / `supplier` | `record_status, updated_at DESC` | Status-filtered supplier list ordered newest first |
| `Product` / `product` | `category_code, unit_of_measure, updated_at DESC` | Category/unit-filtered product list ordered newest first |
| `BuyerRequirement` / `buyer_requirement` | `requirement_status, matching_ready, updated_at DESC` | Buyer readiness queue ordered newest first |
| `ReadinessAssessment` / `readiness_assessment` | `workflow_state, updated_at DESC` | Review queue ordered newest first |
| `ReadinessAuditEvent` / `readiness_audit_event` | `object_type, object_id, occurred_at DESC` | Recent audit history for an object |

Definitions are in:

- `apps/registry/models.py`
- `apps/demand/models.py`
- `apps/readiness/models.py`

PostgreSQL also creates indexes for primary keys, foreign keys and unique
constraints; these are not repeated in the table above.

## PostgreSQL plan validation

Migrations applied:

- `demand.0005_buyerrequirement_buyer_status_ready_upd_idx`
- `registry.0004_product_prod_cat_unit_upd_idx_and_more`
- `readiness.0003_readinessassessment_assess_state_updated_idx_and_more`

Representative queries were checked before and after the migration:

| Query shape | Before | After | Notes |
|---|---|---|---|
| Supplier status list | Sequential scan and sort | Sequential scan and sort | Only 3 supplier rows; planner correctly prefers scanning the tiny table |
| Product category/unit list | Existing category/unit index, then sort | Sequential scan and sort | Only 6 product rows; too small to prove an index benefit |
| Buyer readiness queue | Sequential scan and sort | Sequential scan and sort | Only 20 buyer requirement rows |
| Assessment review queue | Existing workflow index with bitmap scan, then sort | Sequential scan and sort | Only 3 assessment rows |
| Audit history by object | Existing object index, then sort | Composite audit index; no explicit sort | Query returned no matching sample object rows |

The observed execution times were sub-millisecond and varied with cache state;
they are not used as a performance claim. PostgreSQL connected to
`inchi_db` on host port `5434`.

## Workload evidence and limitations

- This package does not own the live dashboard API or its ORM queries.
- The backend owner has supplied the current `backend/apps/` query shapes and
  index gaps below. Those details are owner-confirmed, not independently
  verified against the backend source in this database-only review.
- The available seed data is small; planner choices against a few dozen rows
  do not represent production-scale performance.

## Live backend alignment — owner confirmations

Abhishek (backend) and Priyanka (frontend) confirmed the following on
7 December 2026. These are integration findings and recommendations for the
live backend; no `backend/` files or migrations were changed as part of this
database-package review.

### Schema and API mapping

- The live API uses `backend/apps/`; this package's `database/apps/` schema is
  not the live API schema. Do not copy its field names, indexes, or migrations
  into the backend without explicit mapping.
- Live supplier fields include `trade_name`, `country_of_registration`, and
  `address`; product fields include `product_name` and `product_category`;
  audit uses `timestamp`. The buyer serializer's `product_category_id` is an
  API alias; the backend database column is `product_category`.
- Live supplier statuses are `draft`, `complete`, and `archived`. The
  frontend confirms there is no supplier-level `Pending Review`; that label
  applies to child evidence review status.
- Live buyer requirement statuses are `draft`, `ready_for_matching`, and
  `closed`. The backend's read-only `matching_ready` serializer value is
  derived from `requirement_status`; filter on `requirement_status` alone.
- Supplier country filtering means `country_of_registration`; product
  `origin_country` is a separate field.

### Backend-owned index follow-up

The backend owner reports that these composite indexes are absent from
`backend/apps/` and should be considered there against the stated live queries:

| Backend model | Candidate index | Query shape |
|---|---|---|
| `ReadinessAssessment` | `workflow_state, -updated_at` | Dashboard work queue and review ordering |
| `BuyerRequirement` | `requirement_status, -updated_at` | Dashboard work queue and open-requirement ordering |
| `AuditEvent` | `-timestamp, -id` | Stable newest-first audit listing |
| `AuditEvent` | `object_type, object_id, -timestamp, -id` | Per-record history |

These are not migrations for this package. The backend owner also noted that
product list queries filter on supplier, category, and translation status and
order by `-created_at`, while the live backend currently lacks indexes on
`translation_status` and `created_at`. The exact composite index should be
chosen only after checking the final query plan and representative-volume
data; this review does not prescribe a speculative index for that query.

### Matching and dashboard scope

- The backend owner supplied a proposed M6/M7 contract for immutable
  `MatchRun` and `MatchResult` records and append-only `MatchDisposition`
  history, including deterministic eligibility values
  (`ELIGIBLE`, `INFORMATION_REQUIRED`, `NOT_ELIGIBLE`) and superseding prior
  active dispositions after a completed rerun. These models and migrations
  belong to `backend/apps/matching/`, not this package.
- The frontend confirms the current dashboard binds to the existing summary
  metrics and work queue. Candidate-match counts and recent-match activity
  are deferred until the M6 contract is finalized.
- The active commercial opportunity metric and M8 `Opportunity` model are
  deferred pending BNCS decisions D-24 and D-07.

## Follow-up: live application checked (25 December 2026)

Step 2 below is done for the live application. The four suggested indexes were
tested with up to 10,000 products and 100,000 audit events. Three were not used
and the audit date index helped only the last audit page, so no index was added
to `backend/`. Results: [performance check](../../docs/data/performance-check.md).

## Next validation

1. Backend owners implement approved index/model changes in `backend/apps/`
   and confirm the resulting migrations with the API team.
2. Benchmark the exact live ORM queries on PostgreSQL with representative
   data using `EXPLAIN (ANALYZE, BUFFERS)`.
3. Check both query plans and API behavior after backend migrations; do not
   use this package's plans as evidence for the live API schema.
4. Revisit this database package only if the team explicitly chooses it as a
   shared schema source or requests corresponding package changes.
