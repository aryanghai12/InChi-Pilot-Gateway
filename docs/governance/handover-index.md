# Handover index

| | |
|---|---|
| **Owner** | Aryan Ghai, Technical Project Coordinator |
| **State** | **Interim, 25 December 2026**, `main` at `14980b1`. No pack is complete or accepted. |
| **Requirement** | M11-AC6 to M11-AC11; closure conditions 12 and 14 ([23 Dec record](BNCS_DECISIONS_2026-12-23_APPROVAL_REQUEST_v1.2.md) §5) |
| **Final version** | After the final commit, the live demonstration and UAT. The build is then tagged `v0.1-pilot`. The tag does not exist yet. |

**States:** *Filed* = the document is in the repository. *Update* = filed, but it does not match `main` yet. *Missing* = not written. Filed does not mean verified or accepted.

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
| Backup and restore guide, with evidence | [guide](../data/backup-and-restore.md), [evidence](../data/application-restore-evidence.md) | Filed. Harish and Ajendra checked it on 25 December. BNCS decides on R10 |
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
| Evaluation pack | [EVALUATION_PACK](../ai/EVALUATION_PACK.md) | Interim. Final version waits for APR-14 and the final commit (NEW-42) |
| Test report | [TEST_REPORT_v1.3](../ai/TEST_REPORT_v1.3.md) | Filed |
| Handover notes and limitations | [HANDOVER](../ai/HANDOVER.md) | Update: §6 and §8 describe the APR-43 rule before it was built |
| Attribute dictionary | [v0.9](../source-documents/InChi_Attribute_Dictionary_v0.9_REVISED.pdf), [v0.9.2 technical sign-off](../ai/TECHNICAL_SIGNOFF_DICTIONARY_v0.9.2.md) | Not approved (APR-14). The v0.9.2 file is missing |

## Pack 4. Security (Ajendra; verified by Abhishek, Vishal and Aryan)

| Artefact | Where | State |
|---|---|---|
| Index of the pack | [docs/security](../security/README.md) | Filed |
| Threat model and data flow | [THREAT_MODEL](../security/THREAT_MODEL.md) | Filed |
| Data classification | [DATA_CLASSIFICATION](../security/DATA_CLASSIFICATION.md) | Filed |
| Access matrix | [ACCESS_CONTROL_MATRIX](../security/ACCESS_CONTROL_MATRIX.md) | Update: some text still calls D-22 open |
| Remediation register | [REMEDIATION_REGISTER](../security/REMEDIATION_REGISTER.md) | Update for the engine token is in PR #195 |
| Residual-risk statement | [RESIDUAL_RISK_STATEMENT](../security/RESIDUAL_RISK_STATEMENT.md) | R6 and R10 updates are in PR #195; the R10 text needs a correction. Not signed |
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
| Next request to BNCS | [draft](BNCS_DECISION_REQUEST_DRAFT_2026-12-25.md) | Draft, not sent |
| Demonstration runbook | [demo-runbook](demo-runbook.md) | Filed; automated rehearsal passed, not yet done by hand |
| Known limitations | [known-limitations](known-limitations.md) | Filed; not reviewed by BNCS |
| Phase 2 backlog | [phase-2-backlog](phase-2-backlog.md) | Filed; proposed |
| Final report | [final-report](final-report.md) | Interim |
| Weekly reports | [daily-reports](../daily-reports/README.md) | Incomplete (NEW-08) |

## Attestations (closure condition 13)

Technical, QA and security attestations are not signed. They follow the final regression and UAT.
