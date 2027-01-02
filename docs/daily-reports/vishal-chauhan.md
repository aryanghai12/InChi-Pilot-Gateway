# Weekly reports — Vishal Chauhan

Data and Platform Services Engineer


## After Week 8 - 21 December-25 December 2026

_This week follows the approved eight-week programme. The extension is requested, not confirmed. Some items finish live-application work planned for Weeks 4 to 6._

**Completed** (all merged)
- Reviewer-decision and confirmed-evidence storage, merged Saturday 19 December, after the Week 8 report - [PR #151](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/151)
- Product type codes, and evidence linked to its supplier or product - [PR #159](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/159)
- ISSUE-008: append-only version history for buyer requirements; a material edit of a Ready requirement returns it to Draft - [PR #172](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/172), [PR #174](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/174)
- NEW-04 and ISSUE-030, database part: approved unit, day, country and category codes; a blank origin stays blank - [PR #173](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/173)
- ISSUE-032: tested backup and restore guide, live data dictionary, and a fix for simultaneous edits overwriting each other - [PR #176](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/176)
- NEW-36, NEW-39, NEW-35 and ISSUE-031: evidence linked by ID, limited scope for confirmed failures, corrected readiness count, and a rules-engine test on the seed data - [PR #182](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/182)
- NEW-35: separate history counts in the dashboard API, and the corrected seed rule code - [PR #189](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/189)
- Performance check, database diagram and more history tests; no new index is needed at pilot size - [PR #191](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/191)

**Meetings, reviews and coordination**
- Coordinated the week's work with the team through messages and pull requests; there are no meeting minutes to link.
- Adrika: agreed when an edited requirement returns to Draft (24 December), and the proposed way to count readiness history (25 December) - PRs #174, #189
- Priyanka: checked the screens against the API and agreed the merge order with #182 - reviews on [PR #178](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/178); approved [PR #193](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/193)
- Alok: approved the match-run version link - [PR #177](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/177); applied the BNCS clarification on confirmed failures (APR-43) in #182
- Harish: approved the QA closure checks - [PR #190](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/190); made the changes from his reviews of #176 and #191
- Abhishek: reviewed the Ruff clean-up and asked for two fixes - [PR #192](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/192); he approved #182 and #191
- Aryan: updated my `ISSUES.md` section, and followed his review and merge conditions on my PRs

**In progress**
- None. I have no open pull requests.

**Tests and validation** (PostgreSQL 17)
- PR #189: `pytest apps` -> 528 passed; `pytest ai_matching/tests` -> 204 passed; `pytest e2e/backend` -> 279 passed, 10 skipped; `database/` tests -> 11 passed; `makemigrations --check` -> no changes
- PR #191: dashboard tests -> 19 passed; audit API tests -> 18 passed; `docs/data/check_performance.py` run at three data sizes. The slowest list took about 21 ms at pilot size
- `docs/data/check-backup-restore.sh` -> passed (PR #176)
- Not run by me: browser tests

**Blocked, dependencies and decisions needed**
- None of the earlier blockers listed here remain open on the data side (updated 1 January 2027):
  - **NEW-40** (`test_date` and `lot_number` schema): unblocked by APR-45 / APR-48 and merged in [PR #204](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/204); only which commodity attributes require a laboratory report remains subject to APR-14.
  - **Readiness history counting rule (NEW-35):** approved by BNCS on 31 December 2026 (**APR-49**); `dashboard/queries.py` updated to exclude archived products and remove the old `UNAPPROVED` note.
  - **ISSUE-042 (`database/` folder decision):** closed on 25 December 2026 (`TD-14` keeps `database/` as a project record).
  - **ISSUE-030 (certificate storage):** resolved on 25 December 2026 ([PR #196](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/196), [PR #198](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/198) — certificates stay as evidence items linked to the product).
  - **NEW-04 (inactive category codes):** resolved on 26 December 2026 ([PR #196](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/196), [PR #198](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/198) — engine shares the registry category codes).

**Next**
- Completed after 25 December: NEW-50 and NEW-40 database layer merged in [PR #204](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/204) (31 Dec 2026); NEW-50 backup/restore version-link proof, `dashboard/queries.py` APR-49 cleanup, and demo data summary opened in [PR #216](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/216) (1 Jan 2027).
- Pending final handover: get [PR #216](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/216) merged, and review demo data coverage with Harish.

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

_Correction 2026-12-25: this report left out the week's main delivery. The backend demo seed (ISSUE-029) and the storage for match runs and results were merged on 18 December in [PR #141](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/141). The two documentation items above are no longer drafts: they were merged on 18 December in [PR #147](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/147)._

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

_Correction 2026-12-25: two checks listed above as not evidenced were done later, for the live application. Performance was checked in [PR #191](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/191), and a database built from empty was compared with the data dictionary in [PR #176](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/176). A schema freeze has not been declared._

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

_Correction 2026-12-25: the main buyer-demand tables were built in Week 3 ([PR #46](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/46)). The gate, append-only protection, role accounts and categories were committed on Saturday 21 November and merged on 26 November in [PR #80](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/80). The test results above are from 21 November._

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

_Correction 2026-12-25: this report left out the buyer-requirement tables, 20 synthetic requirements, 5 passing database tests and a first backup and restore check. They were committed on 12 November and merged on 14 November in [PR #46](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/46). The readiness and evidence work above was committed, and its tests run, on 21 November, after this week; it was merged on 26 November in [PR #80](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/80)._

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

_Correction 2026-12-25: the database configuration was submitted on 6 November and merged on 8 November in [PR #19](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/19). The supplier and product tables, seed data and tests above were committed, and their tests run, on 21 November, after this week; they were merged on 26 November in [PR #80](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/80)._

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

_Correction 2026-12-25: this report left out two proposals submitted this week: the data workflow ([PR #1](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/1), 28 October) and the supplier and product schema ([PR #5](https://github.com/aryanghai12/InChi-Pilot-Gateway/pull/5), 29 October). Both were closed without merging. The documents linked above were committed later: the buyer-requirement mapping and data dictionary on 12 November, and the gap analysis on 21 November._
