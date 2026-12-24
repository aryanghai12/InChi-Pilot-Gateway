# Backup and restore evidence: application database

| | |
|---|---|
| **Performed by** | Vishal Chauhan, 24 December 2026 |
| **Requirements** | ISSUE-032, ISSUE-042 step 4a, TD-03 |
| **Code tested** | `main` at `adc8a1b` with the changes in this pull request. The separate-server test below used the PR #174 code (`3d42d7c`); the database structure is the same |
| **Database** | PostgreSQL 17.11, image `pgvector/pgvector:0.8.6-pg17-bookworm`, the same image as the `db` service |
| **Data** | Synthetic only: `seed_demo`, then one requirement edit and one mark-ready through the API |
| **To verify** | Ajendra (security), Harish (QA) |

**Result: passed.** The restored database matched the original, and audit events and requirement versions still could not be changed or deleted.

## Repeat the test

From the repository root, in Git Bash, macOS or Linux, with the `db` service running and nobody using the application:

```bash
tr -d '\r' < docs/data/check-backup-restore.sh | docker compose exec -T db bash -s
```

The [script](check-backup-restore.sh) only reads from the application database. It restores into a new temporary database, then removes that database and the backup file. The database needs at least one audit event and one requirement version; `seed_demo` creates both.

## Results

| Check | Result |
|---|---|
| `pg_restore --exit-on-error` into an empty database | Passed |
| All 24 tables: same row count and same checksum of every row | Passed |
| Sequences continue from the same numbers | Passed |
| Same tables, constraints, indexes, triggers and extensions | Passed |
| `UPDATE` and `DELETE` on `audit_auditevent` | Refused by the trigger |
| `UPDATE` and `DELETE` on `demand_buyerrequirementversion` | Refused by the trigger |
| Both tables still accept new rows | Passed |
| Backup file readable only by its owner (permissions `600`) | Passed |

**Restored on a separate PostgreSQL server, then used by the application:**

| Check | Result |
|---|---|
| `manage.py migrate --check` | No pending migrations |
| Edit a requirement and mark it ready through the API | Both returned 200. Two new versions and two new audit events were recorded |
| `seed_demo` | Completed |

**The script also reports real faults.** It failed, as it should, for each of these: audit trigger removed, version trigger disabled, protected table empty, one value changed, one index missing, a `CHECK` rule with different values, and a sequence reset.

## Limits

- The data is small (a 108 KB backup), so this says nothing about how long a large restore takes.
- The test used temporary containers, not a deployed or shared database.
- As recorded for TD-03, the triggers do not block `TRUNCATE`, and a database owner can remove them.
- PostgreSQL rewrites the casts and brackets of some `CHECK` rules during a restore. The script ignores those two differences and compares the allowed values.
- Database roles and passwords are not part of the backup. They come from the environment settings.
