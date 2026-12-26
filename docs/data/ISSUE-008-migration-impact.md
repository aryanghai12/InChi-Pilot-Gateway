# Migration impact: requirement version history (ISSUE-008, ISSUE-042)

| | |
|---|---|
| **Owner** | Vishal Chauhan |
| **Migrations** | `demand.0005`, `demand.0006`, `matching.0003`, `matching.0004` |
| **Depends on** | NEW-04 (`demand.0004`), which must merge first |
| **Reviewers** | Abhishek (or the reviewer Aryan names), Alok, Harish, Ajendra |

**The database part and the API part are separate pull requests.** Merge the API part directly after the database part: an edit made in between has a version number but no stored copy. ISSUE-008 stays open until the step under "Still to do" is also merged.

## What changes

| Item | Detail |
|---|---|
| New table `demand_buyerrequirementversion` | One full copy of a requirement per version number, unique on requirement and version |
| `content` | Every requirement field as JSON, except `id`, `version` and `updated_at`. A field added later is included automatically |
| Append-only protection | The model refuses updates and deletes. On PostgreSQL a trigger also blocks them in direct SQL and bulk queries, as for `audit_auditevent` |
| `MatchRun.requirement_snapshot` | New optional link to the version row a run used. `requirement_version` stays |
| Link check | Saving a run with a link to another requirement or version is refused. Bulk writes skip this check |
| `seed_demo` | Records version rows. If a demo requirement was edited, restoring it adds a new version instead of resetting it to version 1 |

One line is added to the audit-visibility list in `accounts/policy.py` (Abhishek, reviewed by Ajendra). An existing test requires every business model to be listed. No audit event uses the new name today.

The matching contract does not change.

## API behaviour (API part)

- Each create, edit and status change stores a version row in the same transaction. If that fails, the change is rolled back.
- Changing any field of a Ready requirement, except `owner` or `requirement_notes`, returns it to Draft. The audit event shows the status change. Saving the same values again does not.
- An edit that would not pass the Ready gate is still refused, as before.
- Two edits at the same time: the second waits for the first. If it sent the old version number, it gets a 409.
- No fields or endpoints change. There is no endpoint for reading old versions; they are available in the database.

## What happens to existing data

- Each requirement gets one row, for its **current** version, marked `backfilled`. Older content is already lost.
- A run is linked only if it used that version number **and** the requirement has not been saved since the run started. Other runs keep an empty link.
- The copy is taken after NEW-04 corrects unit spellings, so a linked older run may show `METRIC_TONNE` where the user typed `MT`.
- A requirement that has version rows can no longer be deleted. No role can delete requirements through the API today.
- **Reversing** `demand.0005` deletes the table and its history. Take a backup first.

## Still to do

| Step | Owner |
|---|---|
| Set `requirement_snapshot` when a run is saved | Alok |
| Confirm whether a Closed requirement may still be edited. The API allows it today, and this change does not alter that | Adrika |

## For the security review

- As with `audit_auditevent`, the trigger does not block `TRUNCATE`, and a database owner can remove it.
- Version rows hold the same buyer data as the requirement. There is no API that reads them yet.
- Who made a change is in the audit event, not in the version row.
