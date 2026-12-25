# Performance check: application database

| | |
|---|---|
| **Owner** | Vishal Chauhan (Data and Platform Services) |
| **Requirement** | AGENTS.md §C6 Weeks 3 and 7 (indexes, performance on seed volume); follows the [Week 6 index review](../../database/docs/week6-index-review.md) |
| **Checked** | 25 December 2026, `main` at `8c168e7` |
| **Result** | Every screen measured is fast at pilot size. No index was added. Two slow spots appear only far above pilot size. |

## What was measured

The real API endpoints were called through Django's test client against PostgreSQL 17 (`pgvector/pgvector:0.8.6-pg17-bookworm`) in a temporary container that was removed afterwards. All data was synthetic. Each call ran six times; the first was ignored and the median of the other five is shown.

| Size | Suppliers | Products | Requirements | Assessments | Evidence items | Audit events | Match runs |
|---|---|---|---|---|---|---|---|
| Pilot target | 15 | 30 | 10 | 20 | 40 | 300 | 10 |
| 10 times pilot | 150 | 300 | 100 | 300 | 600 | 5,000 | 50 |
| Very large | 2,015 | 10,030 | 2,010 | 10,020 | 20,040 | 100,300 | 510 |

## Results

Total response time, in milliseconds. "Lists and filters" covers suppliers, products, evidence, requirements, assessments, match runs and dispositions, with their main filters.

| Screen | Pilot target | 10 times pilot | Very large |
|---|---|---|---|
| Lists and filters (slowest one) | 24 | 73 | 47 |
| Audit history, first page | 5 | 8 | 15 |
| Audit history, last page | 4 | 10 | 117 |
| Dashboard | 18 | 31 | **534** |
| Loading products for a match run | 16 | 183 | **7,078** |

The slowest list is match runs, because it returns every result of each run.

## Indexes tried

Twelve indexes were created in the temporary database only. Database time at the very large size, in milliseconds (median of four rounds, with and without the indexes):

| Index | Helps | Without | With |
|---|---|---|---|
| `registry_product (created_at DESC)` | Product list | 12.2 | 1.7 |
| `registry_evidenceitem (created_at DESC)` | Evidence list | 10.4 | 1.6 |
| `readiness_readinessassessment (created_at DESC)` | Assessment list | 22.6 | 5.9 |
| `registry_evidenceitem (subject_type, subject_id)` | Evidence of one supplier or product | 5.4 | 0.9 |

The four live indexes suggested in the Week 6 review:

| Suggested index | Finding |
|---|---|
| `ReadinessAssessment (workflow_state, -updated_at)` | Not used by any measured query |
| `BuyerRequirement (requirement_status, -updated_at)` | Not used by any measured query |
| `AuditEvent (object_type, object_id, -timestamp, -id)` | Not used; the existing index on `object_id` is enough |
| `AuditEvent (-timestamp, -id)` | Used. The last audit page went from 124 to 77 with all twelve indexes on; the first page did not change |

The other four gave no clear gain: supplier, requirement and match-run lists by date, and products by translation status and date.

**Decision: add no index now.** The gain is a few milliseconds, and only at more than 300 times the pilot's products. Every index also makes saving slower and needs a migration. If the data grows to thousands of records, start with the four indexes in the first table.

## Slow spots that indexes do not fix

1. **Dashboard, very large size.** About half of the database time is PostgreSQL compiling the query (its JIT feature), not reading data. With JIT turned off for the session, database time fell from about 560 to 260 ms. No setting was changed.
2. **Starting a match run, very large size.** `_candidate_products()` in `backend/apps/matching/views.py` loads every product with its evidence and assessments before the candidate filter runs. About 1 second is database time and the other 6 are Python building the objects. Before the system holds thousands of products, filter by category and product type in the query. The change must still record the candidates that are left out, with their reasons. Owners: Abhishek and Alok, with Vishal for the query.

## Not covered

- The matching engine itself, and the time to save a run.
- Several users at the same time.
- The browser and the Next.js server.
- Times depend on the computer used. Compare the columns with each other rather than treating them as limits.
