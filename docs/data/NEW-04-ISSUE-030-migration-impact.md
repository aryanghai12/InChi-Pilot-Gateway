# Migration impact: approved codes and unknown origin (NEW-04, ISSUE-030)

| | |
|---|---|
| **Owner** | Vishal Chauhan |
| **Migrations** | `registry.0005_controlled_values`, `demand.0004_controlled_values` |
| **Basis** | CFG-03 (units), CFG-04 and D-02 (categories), CFG-09 (lead time), CFG-12 (countries) |
| **Reviewers** | Abhishek, Alok, Harish, Ajendra; Priyanka for the screens |

## What changes

| Field | Before | After |
|---|---|---|
| `Product.origin` | Silently defaulted to `India` | Blank when not entered |
| Units on products and requirements | `MT`, `KG`, `PIECES` | `METRIC_TONNE`, `KILOGRAM`, `PIECE`, plus `LITRE` and `CARTON` |
| Requirement category | Seven v1.4 values | The five approved codes, plus the seven older values |
| Requirement lead-time unit | Defaulted to `days` | Defaults to `DAYS` |
| API responses for products and requirements | — | New read-only list `legacy_fields`, naming fields that need correcting |

## What happens to existing data

- **Spelling only.** `MT`, `tonnes`, `KG`, `PIECES` and similar become the approved code. `days` becomes `DAYS`.
- **Everything else is kept exactly as entered:** `BOXES`, `CONTAINERS`, weeks, months, free-text countries and older categories. The API flags them.
- **Stored `India` is not cleared.** Nobody can tell whether a user entered it or the old default did. It is flagged so that a user can confirm it.
- `version` and `updated_at` do not change, and no audit event is written, because the meaning of the value is the same.
- **Reversing** the migrations restores the old field definitions but leaves the approved spellings in place.

## Who is affected

| Area | Effect | Owner |
|---|---|---|
| API | Old spellings are still accepted, but **responses now return the approved code**. The allowed-values lists in `openapi.yaml` changed | Abhishek |
| Matching | No contract change. The engine already recognises every new code. A blank origin is unknown to the engine, where `India` was an unrecognised value | Alok |
| Screens | See below | Priyanka |
| Seed | `seed_demo` uses the approved codes | Vishal |
| Tests | One seed assertion updated. New tests in `registry/tests/test_controlled_values.py` | Harish |

## Not done here

| Item | Owner |
|---|---|
| Screens show and send `India` when the origin is empty, so an unknown origin is **not yet shown as unknown** (ISSUE-030) | Priyanka |
| Pickers for the approved units, days, countries and categories. Until then, edit forms may not show a stored `METRIC_TONNE` as the selected option | Priyanka |
| Show `legacy_fields` to users | Priyanka |
| Stop converting `India` to `IN` and `China` to `CN` for the supplier's country (CFG-12) | Abhishek |
| Reject older values for new entries, once the pickers are live | Abhishek |
| `BuyerRequirement.target_market` still defaults to `China`, and is flagged. A blank default would stop requirements that omit it from reaching Ready | Adrika, Abhishek |

There is no database constraint on these fields yet, because the older values must stay storable.

## Settled after the migration (25 December 2026)

| Item | Decision | Agreed by |
|---|---|---|
| Codes `MINERALS_METALS`, `MARINE_PRODUCTS`, `CHEMICALS` and `PETROLEUM_PRODUCTS` (NEW-04) | Confirmed as stored | Alok |
| How to record product certificates (ISSUE-030) | As evidence linked to the product, with no separate product field. See [`registry_evidenceitem`](data-dictionary.md#registry_evidenceitem). No migration is needed | Adrika, Alok |
