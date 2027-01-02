# Known limitations

| | |
|---|---|
| **Owner** | Aryan Ghai, with input from the owner of each item |
| **State** | 2 January 2027, code of PR #220. **Not reviewed by BNCS yet** (M11-AC5, APR-39). |
| **Classification** | Partial, supervised, non-production technical prototype (BNCS, 23 Dec 2026; unchanged on 30 Dec) |

## What the pilot is not

- It is not a production system. It has had no penetration test or certification (R1).
- Results support a decision. They are not legal, customs, regulatory or commercial approval.
- It uses synthetic data only. Results say nothing about performance with real data.

## Limits of what works today

| ID | Limitation | Effect | Until |
|---|---|---|---|
| L-01 | The four approved product attributes are built but switched off. Specifications are compared only through them | Specifications stay Unknown. A live run cannot give *Eligible*, no match can be accepted, and preferences are not shown | BNCS activates the dictionary (APR-14, NEW-54) |
| L-02 | No product has an approved list of mandatory documents | Ready for Matching checks the evidence linked to CR-14, not a list per product | BNCS confirms the evidence mappings (NEW-49) |
| L-03 | No buyer criterion asks for a laboratory report by itself. The user has to add it | The 90-day and lot rule works only for a report that the requirement names | Same as L-02 |
| L-06 | Matching compares evidence by document type, not by a controlled code | Different spellings of a document type may not match | Controlled evidence types |
| L-07 | Older unit, category and country values are kept and flagged | A user has to correct them. The system never converts | — (as decided) |
| L-08 | Only Agriculture & Food, with cumin seeds and black pepper, is active | Other categories cannot be matched | Phase 2 |
| L-09 | Evidence is a description only. Files cannot be uploaded | Documents are kept elsewhere | Phase 2 (D-10) |
| L-10 | The opportunity pipeline is not built. A labelled screen exists without an API | An accepted match is not followed up in the system | Phase 2 (D-24) |
| L-11 | English only, with fields for Chinese names and descriptions | No translation in the system | Phase 2 (D-28) |
| L-12 | The demo data is small: 3 suppliers, 6 products, 3 requirements | It shows the workflow, not performance | — (BNCS set no quota, DS-32) |
| L-13 | Versions of suppliers and products are kept from 31 December 2026. Runs made before that have no link to them | An older run shows its findings, but not the full supplier and product data | — (history is not invented) |
| L-14 | If the dictionary switch is changed, runs made before the change cannot be accepted | Run matching again | — (as intended) |
| L-15 | Archiving has no button for a single product. Only a supplier can be archived on the screens | A product that is no longer sold stays visible | Phase 2, or a small fix if BNCS asks |
| L-16 | Grades cannot be compared. Dictionary §5.2 has two editorial errors in its reference values | No rule uses these values | BNCS confirms the standard (APR-14) |

## Accepted security risks

BNCS accepted R1, R2, R3, R4, R6 and R11 for the supervised pilot on 23 December 2026. Details are in the [residual-risk statement](../security/RESIDUAL_RISK_STATEMENT.md). In short: no HTTPS on the local stack, a content policy that allows inline scripts, a short sign-in lock, and no limit on how often a signed-in user starts a run.

BNCS also **conditionally accepted** four findings in development tools (R8) on 30 December 2026, for the supervised, non-production pilot only. They must stay out of the runtime, and have to be fixed and retested before any production use. Albert still validates the assessment.

**Not closed yet:** the restore evidence (R10). Harish and Ajendra checked it on 25 December. Albert reviews it after the handover.

## Not shown yet

- The journey done by a person on the screens, and a recording of it. An automated browser test does the full journey, and a script does both products. Both passed on the Compose stack on 2 January ([audit](AUDIT_2027-01-02.md)).
- UAT, and a full regression on the final commit.
- A clean start by someone new to the project.

## Process limits

- The `database/` folder is an early prototype, kept as a project record. The application does not use it (TD-14).
