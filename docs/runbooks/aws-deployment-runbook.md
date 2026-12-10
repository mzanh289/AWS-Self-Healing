# AWS Self-Healing — Controlled Deployment Runbook

**Execution status:** Documentation only. No AWS API calls or deployment were performed. Follow this runbook only after owner/maintainer gates are approved and a deployment change is authorized.

## 0. Stop gates

Do not continue unless all are true:

- The project owner has approved the AWS account, Region, cost limit, operations email, GitHub target/token scope, Bedrock model access and deployment window.
- R1-1 maintainer review and R1-5 owner risk disposition are recorded; this runbook does not accept risks.
- A secure Terraform state backend and locking approach are approved. The repository currently uses the default local backend; **do not run apply using unmanaged local state**. Configure/migrate to the approved backend in a separately reviewed change before deployment.
- The final offline report states **OFFLINE VERIFICATION COMPLETE**; the retained `terraform/.builds` ZIP hashes match the reviewed source snapshot and any regenerated deployment package.
- A rollback owner, stop conditions and incident contact are available.

## 1. Prepare the deployment workspace

Use a clean, access-controlled checkout of the reviewed revision. Do not use a shared or personal workstation with unprotected Terraform state. Set the approved working directory and version variables:

```powershell
Set-Location 'D:\CODE\AWS\AWS Self-Healing'
terraform version
aws --version
```

Prepare `terraform/terraform.tfvars` from the example. It is ignored by Git; do not commit it. Set actual values for account-specific variables, `operations_email`, `monthly_budget_limit_usd` (positive owner-approved USD limit), actual GitHub owner/repository/base branch, model Region and allowed files. The example's zero budget is an intentional invalid sentinel.

Verify the intended identity and Region through an approved operator session:

```powershell
aws sts get-caller-identity
$env:AWS_REGION = '<approved-region>'
```

Stop if the returned account is not the approved target. Never put token values in command history or Terraform variables.

## 2. Provision the GitHub token out of band

Before Terraform apply, create the configured SSM parameter as a `SecureString` through the approved AWS console/secret-provisioning process:

- Name: the `github_token_parameter_name` in the reviewed tfvars.
- Scope: the exact target repository and minimum permissions required for contents/branch/PR operations; no admin or workflow permissions unless separately justified.
- Value: fine-grained token, not a placeholder, not stored in source or Terraform state.
- Record token owner, expiry, rotation/revocation process and recovery contact, never the token itself.
- If a customer-managed KMS key is selected, separately review whether the runtime role needs exact-key `kms:Decrypt`; current IAM is designed for the default SSM key path and does not grant a CMK wildcard.

Do not use `aws ssm put-parameter --value <secret>` with the secret literal in a shell command. Confirm effective retrieval only during an authorized post-deployment check without printing the returned value.

## 3. Initialize and review Terraform (first apply not yet authorized by this runbook)

After the secure backend has been configured and reviewed, execute from `terraform/` in the approved workspace:

```powershell
terraform -chdir=terraform init
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform plan -out=deployment.tfplan
terraform -chdir=terraform show deployment.tfplan
```

`init`, `plan`, and `show` are deployment operations and were **not run** during offline finalization. Inspect the saved plan with a second reviewer. Confirm account/Region, SSM path only (no secret value), exact Bedrock ARN, DynamoDB table, encrypted EventBridge SQS DLQ and scoped queue policy, SNS topic/email subscription, CloudWatch alarms, monthly budget and all IAM actions. Reject unexpected replacement/deletion, public exposure, broader IAM, or missing budget/monitoring.

> [!CAUTION]
> The coordination DynamoDB table has `prevent_destroy = true`. Do not remove this guard to get a plan through. A table replacement/deletion can discard active leases and unresolved PR-create markers and re-enable duplicate side effects.

## 4. Apply only after separate approval

Apply the reviewed saved plan only after an explicit deployment approval from the authorized owner:

```powershell
terraform -chdir=terraform apply deployment.tfplan
```

No apply is authorized or performed by this offline task. Do not add `-auto-approve` to the first deployment. Save the plan summary and apply result in the approved change record, not in a public report.

After Terraform creates the SNS email subscription, confirm the AWS subscription email. A pending/unconfirmed subscription will not deliver operational notifications.

## 5. Cost, monitoring and initial readiness

- Confirm the AWS Budget resource exists with the owner-specified limit and both alert thresholds; confirm notification delivery to the approved mailbox.
- Confirm SNS subscription state is `Confirmed`.
- Verify CloudWatch operational alarms exist and point to the SNS topic.
- Check Lambda log group retention, Orchestrator errors/throttles/duration, EventBridge failed invocations, DLQ depth/alarm and DynamoDB throttling. Any DLQ event requires inspection and state reconciliation; do not bulk-redrive.
- Verify coordination table encryption/TTL and that its name matches the Lambda environment variable.
- Check the deployed Lambda package hashes against the reviewed ZIP evidence.
- Proceed to the [post-deployment verification runbook](aws-post-deployment-verification.md); do not trigger a real demo incident until its synthetic test is separately approved.

## 6. Stop, rollback and cleanup

**Stop immediately** on wrong account/Region, unexpected plan drift, missing SSM parameter, SNS confirmation failure, Bedrock access/quota denial, coordination-store errors, nonzero duplicate/recovery ambiguity, an EventBridge DLQ alarm without an approved recovery decision, or cost-budget misconfiguration. Do not manually delete a coordination row or table to clear a stuck lock.

For rollback, first disable/contain the EventBridge target using the approved incident procedure, preserve DynamoDB state and logs, inspect the active branch/PR, then revert the reviewed Terraform/source revision through a separately reviewed plan. Do not auto-merge, auto-close PRs, delete branches, or delete coordination markers.

Cleanup is a separate approved operation. Review any pending `pr_create_pending` record and all open/closed/merged PRs before modifying the table. `prevent_destroy` must remain enabled while the workflow can receive events. Only after event delivery is disabled, all workflows are quiescent, PRs are dispositioned, evidence/state is backed up, and the owner approves may a separate change remove the guard and plan cleanup. Never run `terraform destroy` as a troubleshooting shortcut.
