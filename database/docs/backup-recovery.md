# PostgreSQL Backup and Recovery Guide

## Reference environment

- Compose service: `db`
- Container: `inchi_postgres`
- PostgreSQL image: `pgvector/pgvector:pg17`
- Example database/user: `inchi_db` / `inchi_user`
- `database/.env.example` sets the host port to `5434`; Compose's fallback is
  `5432`. The currently running container maps host port `5434` to container
  port `5432`.
- The commands below run `pg_dump` and `pg_restore` inside the container, so
  they do not depend on the host port.

The database name and user above are the example/default values. If the
unshared local `.env` overrides `DB_NAME` or `DB_USER`, use those values in the
commands instead. Never copy `.env` contents into tickets, chat, backups stored
in the repository, or other shared documents.

Backups can contain supplier contact and other sensitive business data. Store
them only in an access-controlled, encrypted backup location outside the
repository, and follow the team's retention policy. Use synthetic data for
local restore drills.

## Create and copy a backup to the host

This creates a PostgreSQL custom-format archive in the container, copies it to
the host, lists the archive contents, then removes only the temporary
container-side copy. Replace the example host directory with the approved
secure backup location if needed.

```powershell
$backupDirectory = Join-Path $env:USERPROFILE "inchi-backups"
New-Item -ItemType Directory -Force -Path $backupDirectory | Out-Null

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$archiveName = "inchi_db_$timestamp.dump"
$containerArchive = "/tmp/$archiveName"
$backupFile = Join-Path $backupDirectory $archiveName

docker exec inchi_postgres pg_dump `
  -U inchi_user `
  -d inchi_db `
  -Fc `
  -f $containerArchive
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed; do not use this archive." }

docker cp ("inchi_postgres:" + $containerArchive) $backupFile
if ($LASTEXITCODE -ne 0) { throw "Copying the archive to the host failed." }

docker exec inchi_postgres pg_restore -l $containerArchive
if ($LASTEXITCODE -ne 0) { throw "The archive listing check failed." }

docker exec inchi_postgres rm -f -- $containerArchive
if ($LASTEXITCODE -ne 0) { throw "Could not remove the temporary container archive." }

Get-Item -LiteralPath $backupFile | Select-Object FullName, Length
```

Keep the host archive according to the retention policy. The temporary
container archive is not a substitute for a backup stored outside the
container.

## Restore to a new temporary database

This is a non-destructive restore drill: it creates a uniquely named database
and does not drop or overwrite the active database. Run it against a local
development container with synthetic data.

```powershell
$backupFile = Read-Host "Enter the full path to the custom-format backup"
if (-not (Test-Path -LiteralPath $backupFile)) {
  throw "Backup file not found."
}

$restoreDb = "inchi_restore_test_$(Get-Date -Format 'yyyyMMdd_HHmmssfff')"
$containerArchive = "/tmp/$restoreDb.dump"

docker cp $backupFile ("inchi_postgres:" + $containerArchive)
if ($LASTEXITCODE -ne 0) { throw "Copying the archive into the container failed." }

docker exec inchi_postgres pg_restore -l $containerArchive
if ($LASTEXITCODE -ne 0) { throw "The archive listing check failed." }

docker exec inchi_postgres psql `
  -U inchi_user `
  -d postgres `
  -v ON_ERROR_STOP=1 `
  -c "CREATE DATABASE $restoreDb;"
if ($LASTEXITCODE -ne 0) { throw "Creating the temporary restore database failed." }

docker exec inchi_postgres pg_restore `
  -U inchi_user `
  -d $restoreDb `
  --exit-on-error `
  --no-owner `
  --no-acl `
  $containerArchive
if ($LASTEXITCODE -ne 0) { throw "Restore failed; keep the temporary database for diagnosis." }
```

Verify that expected tables and records are present:

```powershell
docker exec inchi_postgres psql `
  -U inchi_user `
  -d $restoreDb `
  -v ON_ERROR_STOP=1 `
  -c "SELECT 'supplier' AS table_name, COUNT(*) AS row_count FROM supplier
      UNION ALL SELECT 'product', COUNT(*) FROM product
      UNION ALL SELECT 'buyer_requirement', COUNT(*) FROM buyer_requirement
      UNION ALL SELECT 'buyer_requirement_version', COUNT(*) FROM buyer_requirement_version
      UNION ALL SELECT 'readiness_assessment', COUNT(*) FROM readiness_assessment
      UNION ALL SELECT 'readiness_audit_event', COUNT(*) FROM readiness_audit_event;"
if ($LASTEXITCODE -ne 0) { throw "Restored-data verification failed." }
```

Compare these results with the source database before declaring the drill
successful. Once verified, remove only the temporary database created in this
PowerShell session and its named container archive:

```powershell
docker exec inchi_postgres psql `
  -U inchi_user `
  -d postgres `
  -v ON_ERROR_STOP=1 `
  -c "DROP DATABASE $restoreDb;"
if ($LASTEXITCODE -ne 0) { throw "Could not remove the temporary restore database." }

docker exec inchi_postgres rm -f -- $containerArchive
if ($LASTEXITCODE -ne 0) { throw "Could not remove the temporary container archive." }
```

Do not run a `DROP DATABASE` command against the active database. For an
operational recovery, restore to a new database name, verify it, and have the
database owner approve switching the application's `DB_NAME` to that database.
Keep the original database and backup until recovery is confirmed.

## Historical verification evidence

The records below document earlier restore drills; they were not re-run as
part of this documentation update. Run the procedure above and record fresh
results before relying on a particular backup.

Verified on 12 November 2026 against PostgreSQL 17.11:

| Check | Result |
|---|---|
| Custom-format backup created | Passed |
| Backup archive inspected with `pg_restore -l` | Passed |
| Temporary restore database created | Passed |
| Backup restored with `--exit-on-error` | Passed |
| `buyer_requirement` rows after restore | 20 |
| `buyer_requirement_version` rows after restore | 20 |
| `requirement_quantity` rows after restore | 20 |
| `requirement_commercial_terms` rows after restore | 20 |
| `requirement_delivery` rows after restore | 20 |
| `matching_readiness_blocker` rows after restore | 15 |
| Temporary restore database removed | Passed |

### Week 6 restore verification

Verified on 4 December 2026 against the running PostgreSQL 17.11 container
(`inchi_postgres`, host port `5434`). The custom-format archive was created
and inspected, then restored into the unused temporary database
`inchi_restore_vishal_20261204` with `--exit-on-error`.

| Table | Source rows | Restored rows |
|---|---:|---:|
| `supplier` | 3 | 3 |
| `product` | 6 | 6 |
| `buyer_requirement` | 20 | 20 |
| `buyer_requirement_version` | 20 | 20 |
| `readiness_assessment` | 3 | 3 |
| `readiness_audit_event` | 0 | 0 |

The restore retained two non-internal triggers on each of
`buyer_requirement_version` and `readiness_audit_event`. The temporary
database and the archive created for this verification were removed after
the checks passed.

Production credentials and `.env` files must never be included in a committed
backup or documentation artifact.
