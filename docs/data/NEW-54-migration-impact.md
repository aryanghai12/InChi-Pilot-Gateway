# Migration impact: declared product attributes (NEW-54)

| | |
|---|---|
| **Migration** | `registry.0009_product_declared_attributes` (PR #220) |
| **Basis** | APR-14, conditionally approved by BNCS on 31 December 2026 |
| **Written by** | Aryan Ghai. Vishal owns this area and has to review it |
| **Reviewers** | Vishal, Abhishek (API), Alok (engine input), Harish (tests), Ajendra |

**Change.** One new column, `registry_product.declared_attributes` (JSON, default `{}`). No row is changed and no value is filled in.

**Who is affected**

| Area | Effect |
|---|---|
| API | The product has the new field. While the switch is off, any value is refused with 400. `GET /api/v1/dictionary-attributes/` returns the switch and the approved attributes |
| Matching | While the switch is off, nothing is sent to the engine and results stay the same |
| Product versions | New versions contain the field. Older versions stay as they are |
| Backup | No new table |

**Roll back.** Removing the migration drops the column. No other data is affected.

**Limits.** Only the four non-grade attributes are accepted. Grade, reference limits and evidence mappings are not built, because BNCS has not approved them.
