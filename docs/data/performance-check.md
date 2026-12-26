# Performance check: application database

| | |
|---|---|
| **Owner** | Vishal Chauhan (Data and Platform Services) |
| **Requirement** | AGENTS.md §C6 Weeks 3 and 7 (indexes, performance on seed volume); follows the [Week 6 index review](../../database/docs/week6-index-review.md) |
| **Checked** | 25 December 2026, `main` at `c6f0c5c` |
| **Script** | [`check_performance.py`](check_performance.py); see [Run it again](#run-it-again) |
| **Result** | Every screen measured is fast at pilot size. No index was added. Two slow spots appear only far above pilot size. |

## What was measured

The real API endpoints were called through Django's test client against PostgreSQL 17 (`pgvector/pgvector:0.8.6-pg17-bookworm`) in a temporary container that was removed afterwards. All data was synthetic. Each call ran six times; the first was ignored and the median of the others is shown. Total time and database time come from the same calls, so database time is always part of the total.

| Size | Suppliers | Products | Requirements | Assessments | Evidence items | Audit events | Match runs |
|---|---|---|---|---|---|---|---|
| Pilot target | 15 | 30 | 10 | 20 | 40 | 300 | 10 |
| 10 times pilot | 150 | 300 | 100 | 300 | 600 | 5,000 | 50 |
| Very large | 2,015 | 10,030 | 2,010 | 10,020 | 20,040 | 100,300 | 510 |

## Results

Total response time, in milliseconds. "Lists and filters" covers suppliers, products, evidence, requirements, assessments, match runs and dispositions, with their main filters.

| Screen | Pilot target | 10 times pilot | Very large |
|---|---|---|---|
| Lists and filters (slowest one) | 21 | 52 | 59 |
| Audit history, first page | 6 | 7 | 15 |
| Audit history, last page | 6 | 8 | 120 |
| Dashboard | 19 | 26 | **498** |
| Loading products for a match run | 17 | 191 | **6,472** |

The slowest list is match runs, because it returns every result of each run.

## Indexes tried

Twelve indexes were created in the temporary database only. Database time at the very large size, in milliseconds (median of three rounds; "with" means only these four indexes):

| Index | Helps | Without | With |
|---|---|---|---|
| `registry_product (created_at DESC)` | Product list | 12.9 | 1.5 |
| `registry_evidenceitem (created_at DESC)` | Evidence list | 9.6 | 1.6 |
| `readiness_readinessassessment (created_at DESC)` | Assessment list | 21.4 | 4.9 |
| `registry_evidenceitem (subject_type, subject_id)` | Evidence of one supplier or product | 4.8 | 0.7 |

The four live indexes suggested in the Week 6 review:

| Suggested index | Finding |
|---|---|
| `ReadinessAssessment (workflow_state, -updated_at)` | Not used by any measured query |
| `BuyerRequirement (requirement_status, -updated_at)` | Not used by any measured query |
| `AuditEvent (object_type, object_id, -timestamp, -id)` | Not used; the existing index on `object_id` is enough |
| `AuditEvent (-timestamp, -id)` | Used. The last audit page went from 114 to 71 with all twelve indexes on; the first page did not change |

The other four gave no clear gain: supplier, requirement and match-run lists by date, and products by translation status and date.

**Decision: add no index now.** The gain is a few milliseconds, and only at more than 300 times the pilot's products. Every index also makes saving slower and needs a migration. If the data grows to thousands of records, start with the four indexes in the first table.

## Slow spots that indexes do not fix

1. **Dashboard, very large size.** About half of the database time is PostgreSQL compiling the query (its JIT feature), not reading data. With JIT turned off for the session, database time fell from 477 and 628 ms (two tries) to 255 and 270 ms. No setting was changed.
2. **Starting a match run, very large size.** `_candidate_products()` in `backend/apps/matching/views.py` loads every product with its evidence and assessments before the candidate filter runs. About 0.7 seconds is database time; the other 5.7 are Python building the objects. Before the system holds thousands of products, filter by category and product type in the query. The change must still record the candidates that are left out, with their reasons. Owners: Abhishek and Alok, with Vishal for the query.

## Run it again

You need Docker. Run these commands from the repository root, in Git Bash or a Linux or macOS terminal. They use a temporary database, and the script refuses any database that is not empty and named `perfcheck`.

```bash
export MSYS_NO_PATHCONV=1   # Git Bash on Windows only
SIZE=pilot                  # pilot, ten or large
docker network create perfcheck
docker run -d --name perfcheck-db --network perfcheck -e POSTGRES_HOST_AUTH_METHOD=trust \
  -e POSTGRES_USER=inchi -e POSTGRES_DB=perfcheck pgvector/pgvector:0.8.6-pg17-bookworm
docker run --rm --network perfcheck -v "$(pwd -W 2>/dev/null || pwd):/repo:ro" -w /repo/backend \
  -e PYTHONDONTWRITEBYTECODE=1 -e DJANGO_SETTINGS_MODULE=config.settings \
  -e SECRET_KEY=temporary-key-for-this-check-only-0000000000000000 -e ALLOWED_HOSTS=testserver \
  -e DATABASE_URL=postgres://inchi@perfcheck-db:5432/perfcheck python:3.12-slim \
  sh -c "pip install -q -r requirements-dev.txt && python manage.py migrate -v 0 && python ../docs/data/check_performance.py $SIZE"
docker rm -f -v perfcheck-db
docker network rm perfcheck
```

Run all the commands again for each size. `pilot` and `ten` take about 25 seconds and `large` about 2 minutes; the first run also downloads the images.

## Not covered

- The matching engine itself, and the time to save a run.
- Several users at the same time.
- The browser and the Next.js server.
- Times depend on the computer used. Compare the columns with each other rather than treating them as limits.
