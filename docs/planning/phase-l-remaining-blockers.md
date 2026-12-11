# Phase L — Remaining Blockers

**Status:** Offline remediation is complete for Phase L. The items below cannot be safely decided or evidenced from this repository. Blank/unknown means blocked; this document is not authorization.

## Owner inputs required before AWS deployment

| ID | Needed from owner / designated custodian | Minimum closure evidence | Current status |
|---|---|---|---|
| AWS-01 — Target and authority | AWS account/environment and Region; named operator, independent approver, incident/stop/rollback contacts; authorized change window and scope. | Approved change/authorization record and identity verification through the sanctioned operator workflow; no credentials in chat. | `BLOCKED — OWNER INPUT` |
| COST-01 — Budget and lifecycle | Positive monthly limit, approved workload/Bedrock usage assumptions, deployment start/end, log/evidence retention and billing-response owner. | Account/Region-aware estimate, notification recipient and named responder; acknowledge Budget is not a hard cap. | `BLOCKED — OWNER INPUT` |
| STATE-01 — Terraform provenance/backend | State custodian; whether matching local/external/remote state or managed resources already exist; explicit migrate-vs-empty-key decision; approved bucket/key/account/Region/roles/retention/backup/restore. | Secret-safe provenance attestation, exact key/lineage decision, protected backup and reviewed rollback/recovery plan. Never attach raw state. | `BLOCKED — OWNER INPUT` |
| RISK-01 — Residual reliability/data risk | Disposition for cross-service GitHub/DynamoDB race, heuristic redaction and prompt injection, cumulative timeout/lease behavior, manual DLQ recovery and protected-resource lifecycle. | Named risk owner/approver, accept/mitigate/block decision, compensating control, date and expiry where applicable. | `BLOCKED — OWNER INPUT` |
| GH-01 — GitHub integration | Isolated test repository/base branch, least-privilege token scope/expiry/rotation custodian, required reviewers/branch protection and ambiguous-PR recovery owner. | Repository-owner approval and verified policy evidence; token value must remain in approved secret manager, not chat or repository. | `BLOCKED — OWNER INPUT` |
| BR-01 — Bedrock/data governance | Exact direct model and Region, entitlement/quota, evidence classification/retention, usage cap and fallback choice. | Security/data owner approval and authorized test plan using synthetic or explicitly approved data. | `BLOCKED — OWNER INPUT` |

## External FCAJ evidence required before website/submission

| ID | Missing primary evidence | Minimum closure evidence | Current status |
|---|---|---|---|
| FCAJ-01 — Requirements | Full official Project and Project Requirements text/PDF/export, including linked criteria/attachments. | FCAJ-hosted primary content or an official project-owner-provided complete export. | `BLOCKED — EXTERNAL SOURCE` |
| FCAJ-02 — Template | Canonical required `FCAJ-workshop-template` URL, owner/provenance, exact revision/tag, license/attribution, build/preview/hosting conventions and attachment limits. | Official FCAJ source or written confirmation from authorized FCAJ contact. Do not clone/fork until verified. | `BLOCKED — EXTERNAL SOURCE` |
| FCAJ-03 — Deadline | Official stamp date, submission deadline and confirmation of the 15-day lead-time requirement. | Official date/source with internal review/submission milestones. | `BLOCKED — EXTERNAL SOURCE` |

## Do not request in chat

AWS credentials, GitHub tokens, raw Terraform state/plan contents, decrypted parameter values, raw production logs, personal data or secret-bearing screenshots. Use owner-approved secret/state handling channels and attach only sanitized evidence references.

## Next actions once blockers close

1. Close the AWS approval and state gates independently; review exact saved plan in the authorized account before a separate apply authorization.
2. Run the approved live validation matrix in an isolated account/repository, including both failure queues, failed-to-destination alarms, effective IAM, timeout/lease behavior, recovery and cost.
3. In parallel, verify FCAJ requirements/template/date, then build the website only on that authorized template and complete bilingual editorial review, approved diagrams/illustrations and attachments.
4. Publish/submit only after explicit owner/FCAJ approvals and evidence review. A GitHub PR or successful Terraform operation alone is not proof of production recovery.
