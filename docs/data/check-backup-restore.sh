#!/bin/bash
# Backup and restore check for the application database (ISSUE-032, ISSUE-042 step 4a).
#
# Backs up the database, restores it into a new temporary database on the same server, and
# checks that the copy is identical and still protected. It only reads from the original.
# The backup and the temporary database are removed at the end.
#
# Run from the repository root, while nobody is using the application:
#   tr -d '\r' < docs/data/check-backup-restore.sh | docker compose exec -T db bash -s
set -euo pipefail
umask 077

export PGUSER="${POSTGRES_USER:?Run this inside the db container}"
source_db="${POSTGRES_DB:-$PGUSER}"
restored_db="restore_check_$(date +%Y%m%d%H%M%S)_$$"
work="$(mktemp -d)"
failures=0

cleanup() {
  dropdb --if-exists "$restored_db" || echo "WARNING: remove database $restored_db by hand"
  rm -rf "$work"
}
trap cleanup EXIT

query() { psql -X -q -A -t -v ON_ERROR_STOP=1 -d "$1" -c "$2"; }
pass() { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; failures=$((failures + 1)); }

# One line per table: name, row count and a checksum of every row.
table_checksums() {
  local tables table
  tables="$(query "$1" "SELECT format('%I', tablename) FROM pg_tables WHERE schemaname = 'public' ORDER BY 1")"
  for table in $tables; do
    query "$1" "SELECT '$table', count(*), md5(coalesce(string_agg(t::text, E'\n' ORDER BY t::text COLLATE \"C\"), '')) FROM public.$table t"
  done
}
sequences() { query "$1" "SELECT sequencename, last_value FROM pg_sequences WHERE schemaname = 'public' ORDER BY 1"; }
# \restrict lines hold a random token in newer pg_dump versions. PostgreSQL also rewrites the casts
# and brackets of a CHECK rule when it restores one, so those are ignored; its values are compared.
schema() {
  pg_dump --schema-only "$1" | grep -vE '^\\(un)?restrict ' |
    sed -E '/CHECK \(/ { s/::(character varying|text)(\[\])?//g; s/[()]//g; }'
}

compare() {
  "$2" "$source_db" > "$work/source"
  "$2" "$restored_db" > "$work/restored"
  if [ ! -s "$work/source" ]; then
    fail "$1: nothing to compare"
  elif diff "$work/source" "$work/restored" > "$work/diff"; then
    pass "$1"
  else
    fail "$1"
    head -20 "$work/diff"
  fi
}

# The restored table must hold rows, refuse UPDATE and DELETE, and still accept new rows.
check_append_only() {
  local table="$1" new_row="$2" before statement output
  before="$(query "$restored_db" "SELECT count(*) FROM $table")"
  if [ "$before" -eq 0 ]; then
    fail "$table has no rows, so its protection was not tested"
    return
  fi
  for statement in "UPDATE $table SET id = id" "DELETE FROM $table"; do
    if output="$(query "$restored_db" "$statement" 2>&1)"; then
      fail "accepted: $statement"
    elif [[ "$output" == *"prohibited on table $table"* ]]; then
      pass "refused: $statement"
    else
      fail "unexpected error for: $statement: $output"
    fi
  done
  if output="$(query "$restored_db" "BEGIN; $new_row; ROLLBACK" 2>&1)"; then
    pass "$table still accepts new rows"
  else
    fail "$table refused a new row: $output"
  fi
  if [ "$(query "$restored_db" "SELECT count(*) FROM $table")" != "$before" ]; then
    fail "$table row count changed"
  fi
}

echo "Source: $source_db, $(psql --version)"
pg_dump -Fc -f "$work/backup.dump" "$source_db"
echo "Backup: $(stat -c '%s bytes, permissions %a' "$work/backup.dump")"

createdb --template=template0 "$restored_db"
pg_restore --exit-on-error -d "$restored_db" "$work/backup.dump"
pass "restored into an empty database without errors"

compare "every table has the same rows ($(query "$source_db" "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'") tables)" table_checksums
compare "sequences continue from the same numbers" sequences
compare "schema is identical (tables, constraints, indexes, triggers, extensions)" schema

check_append_only audit_auditevent \
  "INSERT INTO audit_auditevent SELECT (jsonb_populate_record(a, jsonb_build_object('id', gen_random_uuid()))).* FROM audit_auditevent a LIMIT 1"
check_append_only demand_buyerrequirementversion \
  "INSERT INTO demand_buyerrequirementversion SELECT (jsonb_populate_record(v, jsonb_build_object('id', gen_random_uuid(), 'version', 2147483647))).* FROM demand_buyerrequirementversion v LIMIT 1"
check_append_only registry_supplierversion \
  "INSERT INTO registry_supplierversion SELECT (jsonb_populate_record(v, jsonb_build_object('id', gen_random_uuid(), 'version', 2147483647))).* FROM registry_supplierversion v LIMIT 1"
check_append_only registry_productversion \
  "INSERT INTO registry_productversion SELECT (jsonb_populate_record(v, jsonb_build_object('id', gen_random_uuid(), 'version', 2147483647))).* FROM registry_productversion v LIMIT 1"
check_append_only matching_matchrun \
  "INSERT INTO matching_matchrun SELECT (jsonb_populate_record(v, jsonb_build_object('id', gen_random_uuid()))).* FROM matching_matchrun v LIMIT 1"
check_append_only matching_matchresult \
  "INSERT INTO matching_matchresult SELECT (jsonb_populate_record(v, jsonb_build_object('id', gen_random_uuid(), 'candidate_id', 'restore-check'))).* FROM matching_matchresult v LIMIT 1"

if [ "$failures" -gt 0 ]; then
  echo "RESULT: $failures check(s) failed"
  exit 1
fi
echo "RESULT: all checks passed"
