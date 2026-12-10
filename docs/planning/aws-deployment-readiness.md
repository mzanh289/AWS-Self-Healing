# AWS Self-Healing — AWS Deployment Readiness

**Current verdict:** **NOT READY TO DEPLOY.** Offline implementation and verification are complete for the current worktree as recorded in the final offline report. Live AWS/Bedrock/GitHub/IAM/runtime checks have not been performed. This document prepares controlled execution; it does not authorize it.

## Readiness states

| State | Current status | Evidence / gate |
|---|---|---|
| Offline implementation | **COMPLETE** | Source, tests, Terraform, IAM, monitoring, budget configuration and runbooks reconciled. |
| Offline verification | **COMPLETE** | See `docs/reports/offline-finalization-report.md` for test results and final-source package hashes. Re-run after any source/Terraform/packaging change. |
| Ready for AWS deployment | **NO** | R1-1 maintainer review and R1-5 owner disposition remain pending; account, Region, state backend and notification/cost values require authorized owner input. |
| Live AWS verification | **REQUIRED** | Account identity, effective IAM, DynamoDB, Bedrock model access/quota, SSM token lifecycle, EventBridge delivery and Lambda runtime cannot be established offline. |

## Required owner-provided deployment inputs

- Target AWS account ID and Region (current sample uses `us-east-1`, not a verified selection).
- Secure Terraform state location and backend/locking plan. **The repository currently has no remote backend configuration; do not apply from an unmanaged workstation/local state.**
- Actual GitHub owner, repository, base branch, fine-grained token permissions and rotation owner.
- SSM SecureString KMS key choice (default AWS-managed key unless security owner directs otherwise), parameter provisioning and rotation procedure.
- Bedrock direct model entitlement and quota for `amazon.nova-lite-v1:0`; Nova Pro remains manual and requires its explicit opt-in ARN permission.
- A confirmed operations email endpoint and owner-approved positive monthly USD budget. `terraform/terraform.tfvars.example` uses an invalid zero budget sentinel and placeholder email intentionally; replace both before planning.
- Maintainer review of `.terraform.lock.hcl`, R1-1 disposition, R1-5 owner risk disposition, change window, stop/rollback authority and cost cap.

## Offline pre-deployment checklist

- [ ] Confirm final report shows offline implementation and verification complete and final source ZIP hashes.
- [ ] `terraform fmt -check -recursive`, readonly init and validate pass.
- [ ] Full Python suite and compile pass.
- [ ] Review `terraform plan` in the approved account before any apply; ensure only expected resources, including the coordination table, encrypted EventBridge SQS DLQ/policy, SNS topic/subscription, operational alarms and monthly budget.
- [ ] Confirm `prevent_destroy` protects the coordination table and understand explicit table migration/cleanup consequences.
- [ ] Confirm no secrets or production credentials are present in `.tfvars`, source, logs or plan artifacts.
- [ ] Confirm cost budget limit and email alert recipients are owner-approved.
- [ ] Confirm SNS email subscription is confirmed after initial infrastructure creation; CloudWatch alarms do not notify an unconfirmed subscription.

## Monitoring and cost controls in Terraform

- CloudWatch alarms cover Orchestrator Lambda errors, EventBridge failed invocations, EventBridge DLQ depth, and DynamoDB throttles; they publish to the SNS operations topic. The encrypted EventBridge target DLQ captures exhausted delivery attempts; recovery is manual and must not replay events without checking coordination/GitHub state.
- SNS email subscription requires recipient confirmation after apply. Until confirmed, alarm delivery is not operational.
- AWS Budgets is configured at 80% actual and 100% forecasted monthly cost thresholds, using the required owner-supplied email and limit.
- Current Demo Lambda error alarm remains the event source for self-healing; it is separate from operational alarms.
- Review CloudWatch Lambda `Errors`, `Throttles`, `Duration`, EventBridge `FailedInvocations`, SQS DLQ visible messages, DynamoDB `ThrottledRequests`, and monthly cost actual/forecast. Do not rely on absence of alarm data as proof of health.

See the [deployment runbook](../runbooks/aws-deployment-runbook.md) and [post-deployment verification runbook](../runbooks/aws-post-deployment-verification.md). Both contain commands for a future authorized operator; none were executed as part of offline finalization.
