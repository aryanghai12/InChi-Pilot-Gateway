# Handover index

| | |
|---|---|
| **Owner** | Aryan Ghai, Technical Project Coordinator |
| **State** | **Interim, 30 December 2026**, `main` at `296d2a2`. No pack is complete or accepted. |
| **Requirement** | M11-AC6 to M11-AC11; closure conditions 12 and 14 ([23 Dec record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) §5) |
| **Deadline** | **3 January 2027**, one submission to the BNCS Product Authority ([30 Dec record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §10, D-30, NEW-53) |
| **Final version** | After the final commit. The build is then tagged `v0.1-pilot`; the tag does not exist yet. |

**States:** *Filed* = the document is in the repository. *Update* = filed, but it does not match `main` yet. *Missing* = not written. Filed does not mean verified or accepted.

## Final status list

BNCS asked for one list with three states. This is the position on 30 December 2026, with the BNCS direction of 31 December added. It is updated on the final commit before submission. After the handover, open items belong to BNCS.

**Completed and verified** (checked by someone other than the author)

| Item | Version and evidence | Owner → verified by |
|---|---|---|
| Restore and concurrency on PostgreSQL (R10) | PRs #176, #190; [evidence](../data/application-restore-evidence.md), [QA record](../qa/closure-2026-12-25.md) | Vishal → Harish, Ajendra (25 Dec). Albert still reviews it |
| Engine token (TD-13) | PRs #180, #181; [register §7](../security/REMEDIATION_REGISTER.md) | Abhishek, Alok → Ajendra (25 Dec) |
| Merge rule on `main` (APR-40) | Ruleset `26029548` | Aryan → Ajendra (26 Dec) |
| Confirmed evidence failure for one requirement (APR-43) | PRs #178, #182, #185; [QA record](../qa/closure-2026-12-25.md). The tested lot is missing (NEW-40) | Abhishek, Alok → Harish, Ajendra (25 Dec) |

**Completed but unverified**

| Item | Version and evidence | Owner | What is missing |
|---|---|---|---|
| Journey from sign-in to audit history (M1 to M7, M9, M10) | `296d2a2`; CI of 30 Dec: backend 535, engine 206, QA 308 passed and 5 skipped, frontend 108 | All | Run by hand on the screens, UAT. CI alone is not acceptance evidence |
| Matching engine (APR-27) | Contract `0.5.0`, rules `v2.2-rules-r5`; [test report](../ai/TEST_REPORT_v1.3.md) | Alok | Run on the final commit; BNCS acceptance |
| Dictionary v0.9.2 compatibility review | [Review](../source-documents/InChi_Alok_Technical_SignOff_Dictionary_v0.9.2_2026-12-24.pdf) | Alok | Signature and date fields are blank |
| R8: development tools outside the runtime image | `frontend/Dockerfile`; [register §6](../security/REMEDIATION_REGISTER.md) | Priyanka, Ajendra | Check of the built image; Albert's validation |
| Known limitations, Phase 2 backlog (APR-39) | [Limitations](known-limitations.md), [backlog](phase-2-backlog.md) | Aryan | BNCS review |

**Outstanding**

| Item | Impact | Exact next action | Owner now | Proposed BNCS owner |
|---|---|---|---|---|
| Attribute dictionary v0.9.2 (APR-14, NEW-54): conditionally approved 31 December, not built, not active | No live *Eligible* result, so no accepted match can be shown | Build the four non-grade attributes, switched off, with tests. BNCS verifies the two files and confirms definitions and evidence mappings ([record](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) §1) | Alok, Vishal, Abhishek | Mohan Das |
| Grade and grade scheme (APR-14) | Grade cannot be compared | BNCS confirms standard code, edition, amendment, effective date and source | — | Mohan Das |
| Supplier and product version history (APR-46, NEW-50): storage on `main` (PR #204), not used by the API or by new runs yet | The exact input of an old match cannot be shown after an edit | Write a version on every create, edit, complete and archive (Abhishek). Fill versions, links and evidence state on each run (PR #207, Alok). Demonstrate it, also after a restore | Abhishek, Alok, Vishal | Albert |
| Checks before Ready for Matching (APR-47, NEW-44, NEW-49) | A Reviewer has to check CR-05 and evidence by hand | Build the check in `complete-review/` and test it | Abhishek, Harish | Albert |
| Laboratory report age and lot (APR-48, NEW-40): test date and lot stored (PR #204), rule not built | An old report or another lot is not detected | Add the two fields to the evidence API (Abhishek). Build the rule and codes (Alok). Test day 90 and 91, another lot and missing evidence (Harish) | Alok, Abhishek, Harish | Albert |
| Product-type reason codes (APR-42, NEW-51) | The result is right, the code is missing | Add a reason code to each finding | Alok | Albert |
| Current evaluation before Accept (APR-20, NEW-52) | A match could be accepted on old data | Compare versions before Accept | Abhishek | Albert |
| Edit that breaks the Ready gate (NEW-46) | The user must correct the edit first | Save the edit and return to Draft | Abhishek | Albert |
| Matching Rules Evaluation Pack (APR-35, NEW-42) | No final evidence for the rules | Run on the final commit; Harish checks | Alok | Mohan Das |
| Live demonstration (APR-36, 37) | The journey has not been shown live for either product | Run the [runbook](demo-runbook.md) by hand for cumin seeds and for black pepper, and record it | Harish, Aryan | Mohan Das |
| UAT and final regression | No acceptance basis | Run both on the final commit | Harish, Adrika | Albert |
| Product and UX pack, user guide (APR-38, ISSUE-021) | No user documentation | Create `docs/product/` | Adrika | Mohan Das |
| Final security scans and attestation | The risk statement is unsigned | Scan the final commit | Ajendra | Albert |
| Historical records (APR-21) | Configuration is not closed | On file: the [approved shortlist](../source-documents/InChi_India_China_Product_Shortlist_BNCS_Approved_2026-11-19.pdf) and the three dictionaries (29 Oct, 4 Nov, v1.4 of 11 to 13 Nov). Missing: the approval message of 19 Nov, the approval dates of the dictionaries | Aryan | BNCS |
| Archived products in the dashboard's readiness counts (APR-49, NEW-35) | A reviewed product that is archived is still counted | Leave archived products out of both counts, with a test | Abhishek, Vishal | Albert |
| Description of the synthetic data (APR-36, DS-32) | BNCS set no quota, but wants size, version, origin and coverage | Write it down, with the cases not covered. Do not add bulk data | Vishal, Harish | Mohan Das |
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
| Migration notes | [docs/data](../data/) | Filed |
| Backup and restore guide, with evidence | [guide](../data/backup-and-restore.md), [evidence](../data/application-restore-evidence.md) | Filed. Harish and Ajendra checked it on 25 December. Albert reviews it (R10) |
| Seed data | `python manage.py seed_demo` ([IMPLEMENTATION §3.8](../IMPLEMENTATION.md#38-seed-the-synthetic-issue-029-demo-dataset)) | Filed |
| Dependency inventory | `backend/requirements*.txt`, `frontend/package-lock.json`, `e2e/package-lock.json` | Filed as lists; no licence summary |
| Staging guide | [STAGING_CHECKLIST](../security/STAGING_CHECKLIST.md) | Filed. No hosted staging (D-16) |
| Tagged final build | — | Missing: waits for the final commit |

## Pack 2. Product and UX (Adrika; verified by Aryan and Priyanka)

| Artefact | Where | State |
|---|---|---|
| Approved field dictionaries and UX workbook | [source documents](../source-documents/README.md) | Filed as source files |
| User journeys, workflow states, working dictionary | `docs/product/` | Missing (ISSUE-021) |
| User guide | — | Missing |
| Usability, accessibility and speed findings | — | Missing |
| UX limitations and Phase 2 recommendations | — | Missing |

## Pack 3. Matching evaluation (Alok; verified by Adrika, Harish and Ajendra)

| Artefact | Where | State |
|---|---|---|
| Matching contract | [MATCHING_CONTRACT](../ai/MATCHING_CONTRACT.md) | Filed |
| Matching Rules Evaluation Pack | [EVALUATION_PACK](../ai/EVALUATION_PACK.md) | Interim. Final run on the final commit; cases that need the dictionary stay open for BNCS (NEW-42) |
| Test report | [TEST_REPORT_v1.3](../ai/TEST_REPORT_v1.3.md) | Filed |
| Handover notes and limitations | [HANDOVER](../ai/HANDOVER.md) | Filed (updated in PR #196) |
| Attribute dictionary | [v0.9.2](../source-documents/InChi_Attribute_Dictionary_v0.9.2_FINAL.pdf), [approval sheet](../source-documents/InChi_BNCS_Approval_Sheet_v0.9.2_FINAL.pdf), [technical review](../source-documents/InChi_Alok_Technical_SignOff_Dictionary_v0.9.2_2026-12-24.pdf) | Filed 30 December. **Conditionally approved** 31 December, not active (APR-14). Hashes match the approval |

## Pack 4. Security (Ajendra; verified by Abhishek, Vishal and Aryan)

| Artefact | Where | State |
|---|---|---|
| Index of the pack | [docs/security](../security/README.md) | Filed |
| Threat model and data flow | [THREAT_MODEL](../security/THREAT_MODEL.md) | Filed |
| Data classification | [DATA_CLASSIFICATION](../security/DATA_CLASSIFICATION.md) | Filed |
| Access matrix | [ACCESS_CONTROL_MATRIX](../security/ACCESS_CONTROL_MATRIX.md) | Filed (updated in PR #195) |
| Remediation register | [REMEDIATION_REGISTER](../security/REMEDIATION_REGISTER.md) | Filed (PR #195). To add: the final R8 entry with target date |
| Residual-risk statement | [RESIDUAL_RISK_STATEMENT](../security/RESIDUAL_RISK_STATEMENT.md) | Filed (PR #195; R8 decision added 30 December). Not signed |
| Final scans and attestation | — | Missing: wait for the final commit |

## Pack 5. QA and UAT (Harish; verified by Aryan and Adrika)

| Artefact | Where | State |
|---|---|---|
| Strategy and defect register | [test-strategy](../qa/test-strategy.md), [defects](../qa/defects.md) | Filed |
| Traceability | [traceability](../qa/traceability.md) | Updated 25 December (PR #190). Update the M9 row: the history section is now on the screen (PR #193) |
| Interim closure review, with demonstration steps and UAT form | [closure-2026-12-24](../qa/closure-2026-12-24.md) | Interim |
| Independent QA record of 25 December, with evidence | [closure-2026-12-25](../qa/closure-2026-12-25.md) | Interim: for `da3e179`, not the final commit |
| Regression on the final commit | — | Missing |
| UAT record and final QA recommendation | — | Missing: UAT has not run |

## Pack 6. Programme governance (Aryan; verified by all members)

| Artefact | Where | State |
|---|---|---|
| Decisions, risks, issues, dependencies, change requests, gates | [REGISTERS](REGISTERS.md) | Filed |
| Open issues by member | [ISSUES](../../ISSUES.md) | Filed |
| Integration plan and next steps | [INTEGRATION_PLAN](INTEGRATION_PLAN.md) | Filed |
| BNCS decision records | [governance README](README.md) | Filed |
| Last request to BNCS and its answer | [request](../source-documents/InChi_BNCS_Consolidated_Decision_Request_REVISED_2026-12-25.pdf), [response](../source-documents/InChi_BNCS_Consolidated_Decision_Response_FINAL.pdf), [record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) | Filed. No further requests |
| Final submission to BNCS and its answer | [NEW-32 pack](../source-documents/NEW32_APR14_Attribute_Dictionary_v0.9.2_DRAFT.pdf), [submission](../source-documents/InChi_BNCS_Final_Handover_and_Acceptance_Submission.pdf), [direction](../source-documents/InChi_BNCS_Final_Approval_and_Handover_Direction.pdf), [record](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md) | Filed 31 December. The ZIP is not in the repository; record its transfer and receipt |
| Demonstration runbook | [demo-runbook](demo-runbook.md) | Filed. Covers both products since 31 December. Automated rehearsals passed; not yet done by hand |
| Known limitations | [known-limitations](known-limitations.md) | Filed; not reviewed by BNCS |
| Phase 2 backlog | [phase-2-backlog](phase-2-backlog.md) | Filed; proposed |
| Final report | [final-report](final-report.md) | Interim |
| Weekly reports | [daily-reports](../daily-reports/README.md) | Incomplete (NEW-08) |

## Attestations (closure condition 13)

Technical, QA and security attestations are not signed. They follow the final regression and UAT.
