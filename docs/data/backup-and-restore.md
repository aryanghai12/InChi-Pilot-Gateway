# Back up and restore the application database

| | |
|---|---|
| **Owner** | Vishal Chauhan (Data and Platform Services) |
| **Requirement** | ISSUE-032 |
| **Applies to** | The `db` service in `docker-compose.yml`: PostgreSQL 17 with the default database `inchi_pilot` |
| **Test results** | [application-restore-evidence.md](application-restore-evidence.md) |

**The rule:** restore into a new database, check it, then switch the application to it. Do not restore over the database in use. If the restore fails, the original is still there.

## Before you start

- Run everything from the repository root, in Git Bash on Windows or a terminal on macOS or Linux. **Do not use PowerShell**: its `>` can damage the backup file.
- Use the same terminal for all steps, because step 1 sets a name that later steps use.
- `.env` must exist and the `db` service must be running: `docker compose up -d --wait db`.
- A backup contains everything, including password hashes and signed-in sessions. Treat it as Confidential (Tier 3). Do not commit it, email it or put it in a shared folder.

## 1. Back up

Stop the application first, so that nothing changes after the backup:

```bash
docker compose stop frontend backend
```

Create the backup in a private folder outside the repository:

```bash
umask 077
mkdir -p ~/inchi-backups
backup=~/inchi-backups/inchi_$(date +%Y%m%d_%H%M%S).dump
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > "$backup"
```

Check that the file can be read:

```bash
docker compose exec -T db pg_restore --list < "$backup" | grep -c "TABLE DATA"
```

This prints the number of tables in the backup, currently `26`. An error or `0` means the backup is not usable.

On macOS and Linux, `umask 077` makes the file readable only by you. On Windows it has no effect, and the file is protected by the permissions of your user folder.

If you only wanted a backup, start the application again with `docker compose up -d` and stop here.

## 2. Restore into a new database

To restore an older backup, set its name first: `backup=~/inchi-backups/<file>.dump`.

```bash
docker compose exec -T db sh -c 'createdb -U "$POSTGRES_USER" --template=template0 inchi_restored'
docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" --exit-on-error -d inchi_restored' < "$backup"
```

No output means it worked. `--exit-on-error` stops at the first problem instead of leaving a partly restored database.

If the restore fails, remove the new database and try again. The original is not affected:

```bash
docker compose exec -T db sh -c 'dropdb -U "$POSTGRES_USER" inchi_restored'
```

## 3. Check the restored database

**Row counts.** Run this for the restored database:

```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d inchi_restored' <<'SQL'
SELECT 'users' AS records, count(*) FROM accounts_user
UNION ALL SELECT 'suppliers', count(*) FROM registry_supplier
UNION ALL SELECT 'products', count(*) FROM registry_product
UNION ALL SELECT 'assessments', count(*) FROM readiness_readinessassessment
UNION ALL SELECT 'requirements', count(*) FROM demand_buyerrequirement
UNION ALL SELECT 'requirement versions', count(*) FROM demand_buyerrequirementversion
UNION ALL SELECT 'match runs', count(*) FROM matching_matchrun
UNION ALL SELECT 'audit events', count(*) FROM audit_auditevent;
SQL
```

If you have just made the backup, run it again with `-d "$POSTGRES_DB"` in place of `-d inchi_restored`. The numbers must be the same. For an older backup, check that they are what you expect for that date.

**Protection of the history.** Audit events, versions, match runs and results must still refuse changes:

```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d inchi_restored' <<'SQL'
SELECT tgrelid::regclass AS table_name, tgname AS trigger_name, tgenabled AS enabled
FROM pg_trigger WHERE NOT tgisinternal ORDER BY 1;
UPDATE audit_auditevent SET id = id;
UPDATE demand_buyerrequirementversion SET id = id;
SQL
```

You should see six triggers, all with `O` (on): on the audit events, the requirement, supplier and product versions, the match runs and the match results, and then an error containing `prohibited` for each `UPDATE`. `UPDATE 0` means that the table is empty, so there was nothing to refuse.

**Do not continue if any of these checks is wrong.**

## 4. Switch the application to it

1. In `.env`, change `POSTGRES_DB` to `inchi_restored`.
2. Start the application:

   ```bash
   docker compose up -d
   ```

   At start-up the backend applies any migration that is newer than the backup.
3. Check that no migration is waiting. This prints nothing when all is well:

   ```bash
   docker compose exec -T backend python manage.py migrate --check
   ```
4. Sign in and open a supplier, a requirement and the audit history.
5. If the backup is old, review the user list. Accounts deactivated after the backup are active again, and passwords are those from the backup date.

**To go back**, set `POSTGRES_DB` to its earlier value and run `docker compose up -d` again. Changes made in the restored database stay there.

## 5. Clean up

Do this only when everyone agrees that the restored database is right.

```bash
rm "$backup"
```

Keep the original database until you are sure that you do not need it. Removing it cannot be undone, so check the name before you run this:

```bash
docker compose exec -T db sh -c 'dropdb -U "$POSTGRES_USER" inchi_pilot'
```

`inchi_restored` is now the application's database. Use a different name in step 2 next time.

## Restore on a new computer, or after losing the data

`docker compose down -v` deletes the database. To recover, copy the backup file to the computer, create `.env` with `POSTGRES_DB=inchi_pilot`, run `docker compose up -d --wait db`, and follow steps 2 to 4. If `.env` already exists and names `inchi_restored`, change it back to `inchi_pilot` first. The passwords in `.env` are not in the backup, so set them again.

## Test the whole process

This script makes a backup, restores it into a temporary database, compares every row and tests the history protection. It then removes the temporary database and backup. It only reads from the original.

```bash
tr -d '\r' < docs/data/check-backup-restore.sh | docker compose exec -T db bash -s
```

Run it while nobody is using the application. The last line should be `RESULT: all checks passed`.

## Not covered

- **Automatic backups.** Nothing runs on a schedule. Someone has to follow step 1.
- **Encryption and storage elsewhere.** Backups stay on the same computer, unencrypted. If BNCS provides hosted staging, backups need encrypted storage on another machine ([security review, §4.2](../security/WEEK6_CONFIG_LOCK_AND_BACKUP_REVIEW.md)).
- **Restoring to an exact moment.** You can only return to the time of a backup.
