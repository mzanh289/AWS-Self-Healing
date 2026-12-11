# Safe Cleanup and Decommissioning — AWS Self-Healing

**Status:** Procedure design only. No AWS resource was created, inspected or deleted in this task. This is not an instruction to run `terraform destroy`.

> [!CAUTION]
> The DynamoDB `${project_name}-incident-coordination` table and two SQS failure queues (EventBridge target-delivery DLQ and Lambda async failure destination) have `lifecycle.prevent_destroy = true`. A normal stack destroy cannot delete these protected resources while the guard remains. **Do not remove the guard, delete the table/queues, delete incident items, or replay/delete queue messages to make cleanup succeed.** A failed/blocked destroy may leave billable resources. Cleanup requires a separate reviewed lifecycle change and explicit owner authorization after all state/evidence has been preserved.

## Resource lifecycle inventory

| Class | Resources | Current protection / retention |
|---|---|---|
| Application | Demo Lambda, Orchestrator Lambda, two CloudWatch log groups | Managed by project Terraform; logs retain configured days (default 7). Preserve incident evidence before any separately approved deletion. |
| Event/control | EventBridge rule/target/Lambda invoke permission, eight CloudWatch alarms (one Demo alarm + seven operations alarms), operations SNS topic/subscription, AWS Budget | Managed by project Terraform. SNS email confirmation and actual notifications are not live verified. |
| Durable incident state | DynamoDB coordination table with lease/pending PR-create markers | `prevent_destroy = true`; SSE/TTL. Unresolved `pr_create_pending` markers can have no TTL and must not be deleted or expired manually. |
| Delivery recovery | EventBridge target-delivery SQS DLQ and Lambda asynchronous failure-destination SQS queue, both SSE enabled with 14-day retention | Both have `prevent_destroy = true`; inspect each message and reconcile DynamoDB/GitHub before any separately authorized redrive or disposition. No automatic consumer/replay is configured. |
| External credentials/repository | SSM SecureString GitHub token (out-of-band), GitHub branches/PRs | Not Terraform-managed. Token is not revoked by a stack cleanup; PRs/branches require repository owner disposition. |
| State backend proposal | `terraform/bootstrap/` S3 bucket configuration | **Not deployed.** If later created, state bucket is protected with `prevent_destroy`; separate decommission and state-retention approval is required. |

## Safe temporary stop (not resource deletion)

When an approved operator must stop new incident processing, use the account's approved change/incident process to disable the EventBridge rule/target. That is a live AWS mutation and is **not authorized or performed here**. Before stopping delivery, coordinate with the incident owner; preserve current logs, rule configuration, deployment plan and all pending coordination records. Do not change the Terraform source to silently disable the rule.

## Pre-decommission checklist

The owner/operator must complete and record each item before requesting a decommission change:

- [ ] Confirm target AWS account, Region, stack identity and responsible owner.
- [ ] Stop/disable incoming event delivery using an approved change; verify no in-flight Orchestrator execution remains.
- [ ] Export/retain required sanitized evidence and logs under the approved retention policy.
- [ ] Inspect every coordination item, especially active leases and `pr_create_pending` markers, through an approved procedure that does not expose secrets; reconcile each incident against GitHub open/closed/merged PR state and branch SHA.
- [ ] Inspect both failure queues. For each message, determine whether its side effect already occurred; do not bulk replay or purge.
- [ ] Obtain the repository owner's disposition of all generated branches and PRs. Do not merge, close, reopen or delete them automatically.
- [ ] Revoke/rotate the dedicated GitHub token separately through GitHub's authorized secret process; verify revocation without copying the value.
- [ ] Confirm SSM parameter, KMS key and any historical Terraform state implications with the credential/state owner. Do not print or put a decrypted value in logs.
- [ ] Review state bucket and every version/backup. Preserve required versions and lock/state recovery artifacts under approved retention. Never delete the bucket while it contains recoverable project state.
- [ ] Review current AWS cost/billing after charges have posted. The AWS Budget is an alert, not a spending cap.
- [ ] Get explicit approval for the exact resources/state versions to retain or retire, the reviewed Terraform change/plan, and the rollback/restore path.

## Protected-resource decommission workflow (future, separately approved)

1. Keep the current `prevent_destroy` guards in place while the event path can run or any incident record remains unresolved.
2. After the checklist is complete, prepare a separately reviewed Terraform lifecycle change. The change must identify the exact table/queue/state object version to retain or delete, explain data-loss consequences, and preserve a recoverable backup.
3. Have an independent reviewer inspect the exact deployment plan in the approved account/Region. Reject any unexpected replacement/deletion, broad IAM change, state migration or removal of evidence.
4. Execute only under a separately authorized change window by the named owner/operator. This repository task does not authorize that execution and does not remove lifecycle protections.
5. Verify the approved residual resources, GitHub token revocation, remaining logs/state versions and billing. Record the actual evidence; do not claim cleanup from a successful Terraform command alone.

## Recovery references

For incident-by-incident procedures covering EventBridge DLQ messages, Lambda async failures, coordination leases, ambiguous GitHub PR creation, state locks and emergency stop, see [Failure Recovery Runbooks](../docs/runbooks/failure-recovery-runbooks.md). Those procedures are operational guidance only; follow them only under a separately approved live change and never purge/replay messages or remove protected resources without explicit approval.

## Local files and credentials

Do not commit `terraform.tfvars`, any state, plan, `.builds` ZIP, CLI response file, token or secret. A local `terraform destroy` or deleting the local checkout does **not** revoke the GitHub token, delete SSM data, or remove persistent AWS resources. Do not delete local state until the approved state owner confirms remote state and backup/recovery.
