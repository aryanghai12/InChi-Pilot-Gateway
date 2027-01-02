# Handover index

| | |
|---|---|
| **Owner** | Aryan Ghai, Technical Project Coordinator |
| **State** | **Interim, 2 January 2027**, code of PR #224. No pack is complete or accepted. |
| **Requirement** | M11-AC6 to M11-AC11; closure conditions 12 and 14 ([23 Dec record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) §5) |
| **Deadline** | **3 January 2027**, one submission to the BNCS Product Authority ([30 Dec record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §10, D-30, NEW-53) |
| **Final version** | After the final commit. The build is then tagged `v0.1-pilot`; the tag does not exist yet. |

**States:** *Filed* = the document is in the repository. *Update* = filed, but it does not match `main` yet. *Missing* = not written. Filed does not mean verified or accepted.

## Final status list

BNCS asked for one list with three states. This is the position on 2 January 2027. It is updated on the final commit before submission. After the handover, open items belong to BNCS.

**Completed and verified** (checked by someone other than the author)

| Item | Version and evidence | Owner → verified by |
|---|---|---|
| Restore and concurrency on PostgreSQL (R10) | PRs #176, #190; [evidence](../data/application-restore-evidence.md), [QA record](../qa/closure-2026-12-25.md) | Vishal → Harish, Ajendra (25 Dec). Albert still reviews it |
| Engine token (TD-13) | PRs #180, #181; [register §7](../security/REMEDIATION_REGISTER.md) | Abhishek, Alok → Ajendra (25 Dec) |
| Merge rule on `main` (APR-40) | Ruleset `26029548` | Aryan → Ajendra (26 Dec) |
| Confirmed evidence failure for one requirement (APR-43) | PRs #178, #182, #185; the tested lot in PR #214; [QA record](../qa/closure-2027-01-01.md) | Abhishek, Alok → Harish, Ajendra (25 Dec); lot: Harish (1 Jan) |
| Checks before Ready for Matching (APR-47): CR-05 and the evidence of CR-14 | PR #202; [QA record](../qa/closure-2027-01-01.md). A list of mandatory documents per product is outstanding | Abhishek → Harish (1 Jan) |
| Edit that breaks the Ready gate goes back to Draft (NEW-46) | PR #202; same record | Abhishek → Harish (1 Jan) |
| Version history and match-run model (APR-46, NEW-50) | PRs #204, #207, #214, #216; same record and [restore evidence](../data/application-restore-evidence.md) | Vishal, Abhishek, Alok → Harish (1 Jan). Albert's verification is outstanding |
| Laboratory report age and lot (APR-45, APR-48, NEW-40): engine and evidence API | PRs #210, #214; same record. The readiness check (PR #215) was tested on its branch | Alok, Abhishek → Harish (1 Jan) |
| Product-type reason codes (APR-42, NEW-51): engine, storage and API | PRs #206, #214; same record | Alok → Harish (1 Jan) |
| Current evaluation before Accept (APR-20, NEW-52) | PR #211; same record, with a fixture | Abhishek → Harish (1 Jan) |
| Dashboard readiness counts (APR-17, APR-49, NEW-35) | PRs #182, #189, #193, #211, #216; same record | Abhishek, Vishal → Harish (1 Jan) |
| Corrections of the screens (NEW-55 to NEW-58) | PR #220; [QA record](../qa/closure-2027-01-02.md) on native services | Priyanka, Aryan → Harish (2 Jan) |
| Description of the synthetic data (APR-36, DS-32) | [Summary](../data/demo-data-summary.md): size, version, origin, coverage and gaps (PR #216); same record | Vishal → Harish (2 Jan) |
| Four non-grade product attributes, **switched off** (APR-14, NEW-54) | PRs #212, #220; same record, with the switch off, and on in scoped tests | Alok, Vishal, Abhishek, Aryan → Harish (2 Jan). Activation is outstanding |

**Completed but unverified**

| Item | Version and evidence | Owner | What is missing |
|---|---|---|---|
| Journey from sign-in to audit history (M1 to M7, M9, M10) on the screens | PRs #220, #224; backend 643, engine 221, QA 308, frontend 123, browser 59 tests passed ([audit](AUDIT_2027-01-02.md)); Compose run for both products on the code of PR #220; Harish's [scripted runs](../qa/closure-2027-01-02.md) | All | Walkthrough by hand on the final commit, UAT. Automated tests alone are not acceptance evidence |
| Validation of buyer criteria (ISSUE-046) | PRs #220, #224 ([audit](AUDIT_2027-01-02.md#correction-after-harishs-test)) | Abhishek, Aryan | Harish's retest |
| Matching engine (APR-27) | Contract `0.8.0`, rules `v2.2-rules-r8`; [test report](../ai/TEST_REPORT_v1.3.md) | Alok | Run on the final commit; BNCS acceptance |
| Product and UX pack, user guide (APR-38, ISSUE-021) | [Drafts](../product/README.md) by Aryan, PR #220 | Adrika | Adrika's confirmation; UAT findings |
| Dictionary v0.9.2 compatibility review | [Review](../source-documents/InChi_Alok_Technical_SignOff_Dictionary_v0.9.2_2026-12-24.pdf) | Alok | Signature and date fields are blank |
| R8: development tools outside the runtime image | `frontend/Dockerfile`; [register §6](../security/REMEDIATION_REGISTER.md) | Priyanka, Ajendra | The built image was checked on 2 January: no `jsdom`, `parse5` or `vitest` ([audit](AUDIT_2027-01-02.md)). Albert's validation is missing |
| Known limitations, Phase 2 backlog (APR-39) | [Limitations](known-limitations.md), [backlog](phase-2-backlog.md) | Aryan | BNCS review |

**Outstanding**

| Item | Impact | Exact next action | Owner now | Proposed BNCS owner |
|---|---|---|---|---|
| Activation of dictionary v0.9.2 (APR-14) | No live *Eligible* result, so no accepted match can be shown | BNCS verifies the two files and confirms definitions and evidence mappings ([record](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) §1). Then set `MATCHING_DICTIONARY_ENABLED=true` and repeat the tests | — | Mohan Das |
| Mandatory documents per product (NEW-49) | Ready for Matching checks only the evidence linked to CR-14 | BNCS confirms the list; then build and test it | Abhishek, Adrika | Mohan Das |
| Grade and grade scheme (APR-14) | Grade cannot be compared | BNCS confirms standard code, edition, amendment, effective date and source | — | Mohan Das |
| Verification of the match-run model (APR-46) | A binding condition of BNCS is not confirmed | Alok demonstrates it; Albert records the result | Alok | Albert |
| Matching Rules Evaluation Pack (APR-35, NEW-42) | Updated for `0.8.0` (PR #218), but no run on the final commit | Run on the final commit; Harish checks | Alok | Mohan Das |
| Live demonstration (APR-36, 37) | No person has shown the journey for either product | Run the [runbook](demo-runbook.md) by hand for cumin seeds and for black pepper, and record it | Harish, Aryan | Mohan Das |
| UAT and final regression | No acceptance basis | Run both on the final commit | Harish, Adrika | Albert |
| Final security scans and attestation | The risk statement is unsigned | Scan the final commit | Ajendra | Albert |
| Historical records (APR-21) | Configuration is not closed | On file: the [approved shortlist](../source-documents/InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf) and the three dictionaries (29 Oct, 4 Nov, v1.4 of 11 to 13 Nov). Missing: the approval message of 19 Nov, the approval dates of the dictionaries | Aryan | BNCS |
| Final demonstration, Gate 5 review, Final Closure Confirmation | The project is not closed | BNCS names its representatives and holds the review | — | Mohan Das |

## Pack 1. Technical handover (Abhishek, Priyanka, Vishal; verified by Ajendra and Aryan)

| Artefact | Where | State |
|---|---|---|
| Overview and quick start | [README](../../README.md) | Filed |
| Setup, tests, environment variables, troubleshooting | [IMPLEMENTATION](../IMPLEMENTATION.md) | Filed. A clean-start check by a new person is not on record (M11-AC3) |
| Architecture, service boundaries, technical decisions | [ARCHITECTURE](../ARCHITECTURE.md) | Filed |
| API specification | [openapi.yaml](../api/openapi.yaml) | Filed; CI checks it against the code |
| Interface contracts | [INTEGRATION_PLAN](INTEGRATION_PLAN.md) | Filed |
| Backend handover, sign-in and role notes | [BACKEND_HANDOVER](../../backend/BACKEND_HANDOVER.md) | Filed (updated in PR #188) |
| Frontend guide | [FRONTEND_GUIDE](../../frontend/FRONTEND_GUIDE.md) | Filed |
| Data dictionary and database diagram | [data-dictionary](../data/data-dictionary.md), [erd](../data/erd.md) | Filed |
| Performance check, with script | [performance-check](../data/performance-check.md) | Filed. Pilot size is fast; no index added |
| Early database prototype | [database/](../../database/README.md) | Kept as a project record; not used by the application (TD-14) |
| Migration notes | [docs/data](../data/) | Filed, including [NEW-54](../data/NEW-54-migration-impact.md) |
| Backup and restore guide, with evidence | [guide](../data/backup-and-restore.md), [evidence](../data/application-restore-evidence.md) | Filed. Harish and Ajendra checked it on 25 December. Albert reviews it (R10) |
| Seed data, with [description](../data/demo-data-summary.md) | `python manage.py seed_demo` ([IMPLEMENTATION §3.8](../IMPLEMENTATION.md#38-seed-the-synthetic-issue-029-demo-dataset)) | Filed |
| Dependency inventory | `backend/requirements*.txt`, `frontend/package-lock.json`, `e2e/package-lock.json` | Filed as lists; no licence summary |
| Staging guide | [STAGING_CHECKLIST](../security/STAGING_CHECKLIST.md) | Filed. No hosted staging (D-16) |
| Tagged final build | — | Missing: waits for the final commit |

## Pack 2. Product and UX (Adrika; verified by Aryan and Priyanka)

| Artefact | Where | State |
|---|---|---|
| Approved field dictionaries and UX workbook | [source documents](../source-documents/README.md) | Filed as source files |
| Workflow states, working dictionary | [states](../product/workflow-states.md), [dictionary](../product/field-dictionary.md) | Draft, not confirmed by Adrika (ISSUE-021) |
| User guide with the journey | [user guide](../product/user-guide.md) | Draft, not confirmed by Adrika |
| Usability, accessibility and speed findings | — | Missing |
| UX limitations and Phase 2 recommendations | — | Missing |

## Pack 3. Matching evaluation (Alok; verified by Adrika, Harish and Ajendra)

| Artefact | Where | State |
|---|---|---|
| Matching contract | [MATCHING_CONTRACT](../ai/MATCHING_CONTRACT.md) | Filed |
| Matching Rules Evaluation Pack | [EVALUATION_PACK](../ai/EVALUATION_PACK.md) | Updated 2 January (PR #218). Final run on the final commit; cases that need the dictionary stay open for BNCS (NEW-42) |
| Test report | [TEST_REPORT_v1.3](../ai/TEST_REPORT_v1.3.md) | Filed |
| Handover notes and limitations | [HANDOVER](../ai/HANDOVER.md) | Filed (updated in PR #218) |
| Attribute dictionary | [v0.9.2](../source-documents/InChi_Attribute_Dictionary_v0.9.2_FINAL.pdf), [approval sheet](../source-documents/InChi_BNCS_Approval_Sheet_v0.9.2_FINAL.pdf), [technical review](../source-documents/InChi_Alok_Technical_SignOff_Dictionary_v0.9.2_2026-12-24.pdf) | Filed 30 December. **Conditionally approved** 31 December, not active (APR-14). Hashes match the approval |

## Pack 4. Security (Ajendra; verified by Abhishek, Vishal and Aryan)

| Artefact | Where | State |
|---|---|---|
| Index of the pack | [docs/security](../security/README.md) | Filed |
| Threat model and data flow | [THREAT_MODEL](../security/THREAT_MODEL.md) | Filed |
| Data classification | [DATA_CLASSIFICATION](../security/DATA_CLASSIFICATION.md) | Filed |
| Access matrix | [ACCESS_CONTROL_MATRIX](../security/ACCESS_CONTROL_MATRIX.md) | Filed (updated in PR #195) |
| Remediation register | [REMEDIATION_REGISTER](../security/REMEDIATION_REGISTER.md) | Filed (PRs #195, #219), with the final R8 entry |
| Residual-risk statement | [RESIDUAL_RISK_STATEMENT](../security/RESIDUAL_RISK_STATEMENT.md) | Filed (PRs #195, #219), with the sign-off names. Not signed |
| Final scans and attestation | — | Missing: wait for the final commit |

## Pack 5. QA and UAT (Harish; verified by Aryan and Adrika)

| Artefact | Where | State |
|---|---|---|
| Strategy and defect register | [test-strategy](../qa/test-strategy.md), [defects](../qa/defects.md) | Filed |
| Traceability | [traceability](../qa/traceability.md) | Updated 1 January (PR #217) |
| Interim closure review, with demonstration steps and UAT form | [closure-2026-12-24](../qa/closure-2026-12-24.md) | Interim |
| Independent QA record of 25 December, with evidence | [closure-2026-12-25](../qa/closure-2026-12-25.md) | Interim: for `da3e179`, not the final commit |
| QA record of 1 January, with the state of each requirement | [closure-2027-01-01](../qa/closure-2027-01-01.md) | Interim: for `bf73822` and PostgreSQL 16, not the final commit |
| Regression on the final commit | — | Missing |
| UAT record and final QA recommendation | — | Missing: UAT has not run |

## Pack 6. Programme governance (Aryan; verified by all members)

| Artefact | Where | State |
|---|---|---|
| Decisions, risks, issues, dependencies, change requests, gates | [REGISTERS](REGISTERS.md) | Filed |
| Open issues by member | [ISSUES](../../ISSUES.md) | Filed |
| Repository audit and Compose check of 2 January | [audit](AUDIT_2027-01-02.md) | Filed |
| Integration plan and next steps | [INTEGRATION_PLAN](INTEGRATION_PLAN.md) | Filed |
| BNCS decision records | [governance README](README.md) | Filed |
| Last request to BNCS and its answer | [request](../source-documents/InChi_BNCS_Consolidated_Decision_Request_REVISED_2026-12-25.pdf), [response](../source-documents/InChi_BNCS_Consolidated_Decision_Response_FINAL.pdf), [record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) | Filed. No further requests |
| Final submission to BNCS and its answer | [NEW-32 pack](../source-documents/NEW32_APR14_Attribute_Dictionary_v0.9.2_DRAFT.pdf), [submission](../source-documents/InChi_BNCS_Final_Handover_and_Acceptance_Submission.pdf), [direction](../source-documents/InChi_BNCS_Final_Approval_and_Handover_Direction.pdf), [record](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) | Filed 31 December. The ZIP is not in the repository; record its transfer and receipt |
| Demonstration runbook | [demo-runbook](demo-runbook.md) | Filed, updated 2 January. Automated checks passed for both products; not yet done by hand |
| Known limitations | [known-limitations](known-limitations.md) | Filed; not reviewed by BNCS |
| Phase 2 backlog | [phase-2-backlog](phase-2-backlog.md) | Filed; proposed |
| Final report | [final-report](final-report.md) | Interim |
| Weekly reports | [daily-reports](../daily-reports/README.md) | Incomplete (NEW-08) |

## Attestations (closure condition 13)

Technical, QA and security attestations are not signed. They follow the final regression and UAT.
