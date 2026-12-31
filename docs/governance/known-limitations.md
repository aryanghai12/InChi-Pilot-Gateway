# Known limitations

| | |
|---|---|
| **Owner** | Aryan Ghai, with input from the owner of each item |
| **State** | 30 December 2026, `main` at `296d2a2`. **Not reviewed by BNCS yet** (M11-AC5, APR-39). |
| **Classification** | Partial, supervised, non-production technical prototype (BNCS, 23 Dec 2026; unchanged on 30 Dec) |

## What the pilot is not

- It is not a production system. It has had no penetration test or certification (R1).
- Results support a decision. They are not legal, customs, regulatory or commercial approval.
- It uses synthetic data only. Results say nothing about performance with real data.

## Limits of what works today

| ID | Limitation | Effect | Until |
|---|---|---|---|
| L-01 | The attribute dictionary is conditionally approved, but not built and not active | Specifications stay Unknown, so a live run cannot give *Eligible* and no match can be accepted | NEW-54, then activation by BNCS (APR-14) |
| L-02 | The test date and lot of a laboratory report can be stored, but not entered through the application, and no rule uses them | The 90-day limit and the tested lot are not checked | NEW-40 is built (rule and codes approved 30 Dec) |
| L-03 | Ready for Matching is accepted with CR-05 blank, or with missing, expired or disputed evidence | A Reviewer has to check this by hand | NEW-44 and NEW-49 are built (approved 30 Dec, APR-47) |
| L-04 | An edit that breaks the Ready gate is refused, not saved as Draft | The user has to correct the edit first | NEW-46 is built: the edit is then saved and the requirement returns to Draft |
| L-05 | The dashboard counts archived products | Readiness counts can include a product that is archived. Archived suppliers are left out | NEW-35 (APR-49, 31 Dec) |
| L-06 | Matching compares evidence by document type, not by a controlled code | Different spellings of a document type may not match | Controlled evidence types |
| L-07 | Older unit, category and country values are kept and flagged | A user has to correct them. The system never converts | — (as decided) |
| L-08 | Only Agriculture & Food, with cumin seeds and black pepper, is active | Other categories cannot be matched | Phase 2 |
| L-09 | Evidence is a description only. Files cannot be uploaded | Documents are kept elsewhere | Phase 2 (D-10) |
| L-10 | The opportunity pipeline is not built. A labelled screen exists without an API | An accepted match is not followed up in the system | Phase 2 (D-24) |
| L-11 | English only, with fields for Chinese names and descriptions | No translation in the system | Phase 2 (D-28) |
| L-12 | The demo data is small: 3 suppliers, 6 products, 3 requirements | It shows the workflow, not performance | — (BNCS set no quota, DS-32) |
| L-13 | The database can keep old versions of a supplier or product, but an edit in the application does not store one yet, and match runs do not link to them | An old match result shows its findings, but not the full supplier or product data it used | NEW-50 (APR-46) |
| L-14 | A match can be accepted although its data has changed since the run | A Reviewer should run matching again before accepting | NEW-52 |
| L-15 | Findings have a text, but no reason code | Reports cannot group findings by code | NEW-51, NEW-40 |
| L-16 | Grades cannot be compared. Dictionary §5.2 has two editorial errors in its reference values | No rule uses these values | BNCS confirms the standard (APR-14) |

## Accepted security risks

BNCS accepted R1, R2, R3, R4, R6 and R11 for the supervised pilot on 23 December 2026. Details are in the [residual-risk statement](../security/RESIDUAL_RISK_STATEMENT.md). In short: no HTTPS on the local stack, a content policy that allows inline scripts, a short sign-in lock, and no limit on how often a signed-in user starts a run.

BNCS also **conditionally accepted** four findings in development tools (R8) on 30 December 2026, for the supervised, non-production pilot only. They must stay out of the runtime, and have to be fixed and retested before any production use. Albert still validates the assessment.

**Not closed yet:** the restore evidence (R10). Harish and Ajendra checked it on 25 December. Albert reviews it after the handover.

## Not shown yet

- The full journey by hand on the screens. An automated rehearsal through the API passed on the Compose stack on 25 December ([QA record](../qa/closure-2026-12-25.md)).
- UAT, and a full regression on one final commit.
- A clean start by someone new to the project.

## Process limits

- The `database/` folder is an early prototype, kept as a project record. The application does not use it (TD-14).
