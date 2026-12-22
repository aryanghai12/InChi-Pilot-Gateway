# Weekly reports — Vishal Chauhan

Data and Platform Services Engineer


## Week 8 - 14 December-18 December 2026

**Completed**
- Reviewed the Matching Engine Contract 0.4.0 and documented the database-package field crosswalk and unresolved implementation gaps — drafted; no model or migration changes — [data dictionary](../../database/docs/data-dictionary.md)
- Added a field-level inventory for the implemented database schema and updated the PostgreSQL backup/recovery instructions — drafted locally on 18 December; not committed or pushed — [data dictionary](../../database/docs/data-dictionary.md) and [backup and recovery guide](../../database/docs/backup-recovery.md)

**Tests and validation**
- `git diff --check -- docs/daily-reports/vishal-chauhan.md database/docs/data-dictionary.md database/docs/backup-recovery.md` → passed
- Read-only comparison of current PostgreSQL `public` columns with the model inventory; PostgreSQL, `pg_dump` and `pg_restore` reported version 17.11.
- No backup or restore was run for this update. The 4 December restore drill remains historical evidence.

**Blocked, dependencies and decisions needed**
- Contract-dependent live-backend fields remain pending owner/approval decisions; changes in `database/` alone do not update `backend/apps/`.

**Next**
- Review the documentation changes and decide when to commit and push the `DATABASE` branch; no push was made as part of this work.

## Week 7 - 07 December-11 December 2026

**Completed**
- Updated the database-package index review with the backend and frontend owners' confirmations; the review keeps live-backend recommendations separate from this package — merged in [PR #123](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/123) — [Week 6 index review](../../database/docs/week6-index-review.md)
- Reran database validation on 7 December: Django system check passed, migration check found no changes, and all 28 database tests passed — [database test evidence](../../database/docs/test-evidence.md)
- Reviewed ISSUE-029's `seed_demo` request and clarified that implementation and its acceptance test belong in the live backend; no backend code was changed in the database package.

**Pending / not verified**
- The Week 7 schema-freeze and migration-from-empty checks, and performance verification at the assigned seed volume, are not evidenced in the database-package reports reviewed here.
- Available records do not establish day-by-day activity for every date in this week; this summary does not claim that unrecorded days were `No update`.

**Next**
- Week 8: finalize the data dictionary and backup/recovery guide, keeping unresolved live-backend contract items clearly marked as pending.

## Week 6 - 30 November-04 December 2026

**Completed**
- Completed PostgreSQL backup and restore verification on 4 December. Counts matched for supplier, product, buyer requirement and version, readiness assessment, and readiness audit-event tables; append-only triggers were restored, and temporary verification artifacts were removed - [backup and recovery evidence](../../database/docs/backup-recovery.md)
- Consolidated the database-package M9 index, plan-review and recovery evidence - [Week 6 index review](../../database/docs/week6-index-review.md) and [database test evidence](../../database/docs/test-evidence.md)

**Pending / not verified**
- The Week 6 index review and representative query plans were run on 26 November, before the revised timeline's Week 6 dates; the dated work is recorded under Week 5 below.
- The live API reporting queries and any approved live-backend indexes belong to `backend/apps/` and were not implemented or independently verified in this database-only work.
- The full opportunity/dashboard/audit journey, staging, regression baseline and feature freeze are team-level outputs not verified by the database package evidence. Candidate-match dashboard metrics and the Opportunity model/metric remain deferred pending the matching contract and BNCS decisions D-24 and D-07.

**Next**
- Week 7: verify integrity, migrations, performance, audit and recovery, then freeze the schema. Backend owners need to validate final live ORM queries and plans separately.

## Week 5 - 23 November-27 November 2026

**Completed**
- Reviewed and applied the database-package composite indexes for supplier status/recent updates, product category and unit/recent updates, buyer requirement status/readiness/recent updates, readiness workflow/recent updates, and audit object/recent history - [Week 6 index review](../../database/docs/week6-index-review.md)
- Inspected representative PostgreSQL query plans with `EXPLAIN (ANALYZE, BUFFERS)`. The audit-history plan used the composite index without an explicit sort; other plans selected sequential scans on the small synthetic data set. These results do not prove production-scale performance - [database test evidence](../../database/docs/test-evidence.md)
- The index review and query-plan run are dated 26 November, within this revised Week 5 period, although they support the Week 6 M9 assignment.

**Week 5 matching status**
- The matching assignment was not completed in this database package: no `MatchRun`, `MatchResult` or `MatchDisposition` models or migrations were added, and matching was not verified end to end.
- On 7 December, the backend owner confirmed that the proposed matching models belong in `backend/apps/matching/`. Shared ownership and the final contract must be settled before adding matching tables to this package - [Week 6 index review](../../database/docs/week6-index-review.md)

**Tests and validation**
- Week 5 index migrations applied:
  - `demand.0005_buyerrequirement_buyer_status_ready_upd_idx`
  - `registry.0004_product_prod_cat_unit_upd_idx_and_more`
  - `readiness.0003_readinessassessment_assess_state_updated_idx_and_more`
- The inspected synthetic tables contained 3 suppliers, 6 products, 20 buyer requirements and 3 readiness assessments. Planner choices on these small tables are not production performance evidence.

**Pending / dependencies**
- Final live-backend query shapes and representative-volume plans are needed before choosing backend indexes. The backend owner reports candidate index gaps in `backend/apps/`; they are not migrations for this database package.

**Next**
- Week 6: consolidate reporting/index review and backup/restore evidence for supplier, product, readiness, buyer-demand and audit data.

## Week 4 - 16 November-20 November 2026

**Completed**
- Completed buyer-demand database structures and buyer organisation storage - [buyer-demand models](../../database/apps/demand/models.py)
- Added the MVP statuses Draft, Ready for Matching and Closed - [buyer-demand models](../../database/apps/demand/models.py)
- Implemented the Ready-for-Matching database gate and active blocker records - [Week 4 readiness gate](../../database/docs/week4-ready-for-matching-gate.md)
- Added quantity, currency, price-basis and delivery constraints - [buyer-demand models](../../database/apps/demand/models.py)
- Added PostgreSQL append-only protection for buyer requirement versions - [requirement version migration](../../database/apps/demand/migrations/0004_requirement_version_append_only.py)
- Added repeatable role-account seed support and the five product categories - [synthetic demo accounts](../../database/seed/synthetic_demo_accounts.csv)

**Meetings, reviews and coordination**
- Reviewed buyer-demand fields, Ready-for-Matching validation, approved statuses, versioning and criteria storage; no meeting or review record was available to link.

**Tests and validation**
- `python -m django check` -> passed
- `python -m django makemigrations --check --dry-run` -> no changes detected
- `python -m django migrate` -> buyer-demand migrations applied
- `python -m django test apps.demand apps.readiness apps.registry` -> 28 database tests passed against PostgreSQL
- Live PostgreSQL verification -> 20 buyer requirements and 20 requirement versions

**Next**
- Week 5: support matching with candidate queries and storage for matching inputs, versions and human outcomes, subject to the shared matching contract and backend integration.

## Week 3 - 09 November-13 November 2026

**Completed**
- Added readiness assessment models for fields ASM-001 to ASM-006 - [readiness models](../../database/apps/readiness/models.py)
- Added CR-01 to CR-18 questionnaire response storage and evidence records EVD-001 to EVD-009 with controlled evidence conditions - [readiness and evidence schema mapping](../../database/docs/readiness-evidence-schema-mapping.md)
- Added assessment workflow states, readiness outcomes, submission snapshots and criterion-level blockers - [readiness models](../../database/apps/readiness/models.py)
- Added PostgreSQL append-only protection for readiness audit events - [readiness migration](../../database/apps/readiness/migrations/0002_readiness_audit_append_only.py)
- Added repeatable synthetic readiness and evidence seed data - [seed_demo command](../../database/apps/demand/management/commands/seed_demo.py)

**Meetings, reviews and coordination**
- Reviewed readiness assessment, CR-01 to CR-18 response storage, evidence conditions and audit-history requirements; no meeting or review record was available to link.

**Tests and validation**
- `python -m django makemigrations readiness` -> `readiness.0001_initial` created
- `python -m django migrate` -> readiness migrations applied
- `python -m django test apps.readiness apps.registry apps.demand` -> 22 database tests passed against PostgreSQL
- Live PostgreSQL verification -> 3 assessments, 45 responses, 3 evidence records, 2 blockers and 3 submission snapshots

**Next**
- Week 4: complete buyer-demand rules and Ready-for-Matching validation - M5-AC1/M5-AC2 - [buyer-requirement schema mapping](../../database/docs/buyer-requirement-schema-mapping.md)

## Week 2 - 02 November-06 November 2026

**Completed**
- Created the centralized PostgreSQL 17/pgvector database configuration - [database configuration](../../database/config/settings.py)
- Implemented supplier fields SUP-001 to SUP-012 and product fields PRD-001 to PRD-017 - [supplier and product schema mapping](../../database/docs/supplier-product-schema-mapping.md)
- Added supplier-product relationships, database constraints, migrations and search indexes - [registry models](../../database/apps/registry/models.py)
- Added repeatable synthetic supplier and product seed data - [seed_demo command](../../database/apps/demand/management/commands/seed_demo.py)
- Added supplier, product and buyer-demand database tests - [registry tests](../../database/apps/registry/tests.py)

**Meetings, reviews and coordination**
- Reviewed supplier/product fields, supplier-to-product relationships, migration integration and synthetic seed requirements; no meeting or review record was available to link.

**Tests and validation**
- `python -m django makemigrations --check --dry-run` -> no changes detected
- `python -m django migrate` -> migrations applied
- `python -m django test apps.registry apps.demand` -> 14 database tests passed against PostgreSQL
- Live PostgreSQL verification -> 3 suppliers and 6 products

**Next**
- Week 3: complete indexes, integrity rules, search services, migrations and data dictionary.

## Week 1 - 26 October-30 October 2026

**Completed**
- Reviewed the build sequence and Baseline v2.2 to identify database responsibilities - [database gap analysis](../../database/docs/v2-2-week1-schema-gap.md)
- Mapped buyer-demand entities and fields from the field dictionary - [buyer-requirement schema mapping](../../database/docs/buyer-requirement-schema-mapping.md)
- Documented the data dictionary and open database decisions - [data dictionary](../../database/docs/data-dictionary.md)
- Mapped supplier, product, readiness, evidence, match, disposition and audit fields against the implementation baseline - [Baseline v2.2 schema gap](../../database/docs/v2-2-week1-schema-gap.md)

**Meetings, reviews and coordination**
- Discussed database role ownership, the database-only scope and shared schema/migration authority; no meeting or review record was available to link.

**Tests and validation**
- None recorded.

**Next**
- Week 2: prepare the database migrations, tables, constraints, seed data, queries and audit events for the supplier-product vertical slice.
