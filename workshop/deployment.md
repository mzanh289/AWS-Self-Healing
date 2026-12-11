# Controlled Deployment Preparation — AWS Self-Healing

**Status:** Instructions prepared only. No project deployment, AWS API call, credential use, Terraform initialization, plan, apply or state migration was executed for this document.

> [!CAUTION]
> The project stack currently has **no remote backend stanza** and therefore defaults to local state. Do not run `terraform init`, `plan`, `apply` or `destroy` against the project root until the owner approves the account, Region, identity, budget, backend/state plan and change window; the S3 backend is configured in a separately reviewed change. Do not deploy with unmanaged local state. Backend bootstrap is a separate root with its own approval gates.

## 1. Gate and approvals

Before any AWS operation, the authorized owner/operator must record:

- Target AWS account ID and Region; named deployer, approver, stop/rollback owner and incident contact.
- Positive monthly cost limit, acceptable Bedrock spend, notification endpoint and response owner.
- Approved S3 state bucket/backend, Terraform version >= 1.10 for native S3 lockfile, state retention/backup/recovery and state migration procedure.
- Exact GitHub test repository/base branch, fine-grained token permissions, expiry/rotation owner and required reviewers/branch protection.
- Direct Bedrock model ID, Region entitlement/quota, data governance and exact IAM policy review.
- R1-1 provider-lock maintainer review, R1-5 owner risk disposition, change window and rollback authority.

Use [the Phase A–G tracker](../docs/planning/end-to-end-completion-tracker.md) and [state backend design](../docs/planning/terraform-state-backend.md). Blank decisions remain pending; this workshop does not create approvals.

## 2. Verify local toolchain without AWS

These are offline checks, not a deployment. Do not run `init` here until the reviewed backend configuration and authorization gates are complete.

```powershell
terraform version
aws --version
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
```

The bootstrap root is prepared separately; its configuration has not been initialized or validated against AWS. Do not run its plan/apply unless its own account/bucket/state approvals are recorded. Terraform `validate`/static tests do not prove AWS service availability, effective IAM, live state behavior or cost.

## 3. Configuration inventory (20 variables)

| # | Variable | Default/requirement | Owner decision / purpose |
|---:|---|---|---|
| 1 | `project_name` | `aws-self-healing-agent` | Resource prefix |
| 2 | `aws_region` | `us-east-1` example only | Choose approved deployment Region; confirm Bedrock support |
| 3 | `github_owner` | Required | Approved GitHub user/org |
| 4 | `github_repository` | Required | Dedicated authorized test repository preferred |
| 5 | `github_base_branch` | `main` | Approved PR base |
| 6 | `github_token_parameter_name` | `/aws-self-healing-agent/github-token` | SSM name only; no token value in tfvars |
| 7 | `bedrock_model_id` | `amazon.nova-lite-v1:0` example only | Confirm direct model entitlement/quota/Region |
| 8 | `enable_nova_pro_fallback` | `false` | Manual IAM opt-in only; not automatic fallback |
| 9 | `operations_email` | Required | Owner-approved alert recipient |
| 10 | `monthly_budget_limit_usd` | Required, positive | Owner-approved threshold; alert is not spending cap |
| 11 | `log_retention_days` | `7` | Approved log retention |
| 12 | `demo_lambda_memory_size` | `128` | Demo Lambda memory MB |
| 13 | `demo_lambda_timeout` | `10` | Demo timeout seconds |
| 14 | `orchestrator_lambda_memory_size` | `256` | Orchestrator memory MB |
| 15 | `orchestrator_lambda_timeout` | `120` | Orchestrator hard timeout seconds |
| 16 | `log_lookback_minutes` | `15` | Incident evidence window |
| 17 | `max_log_lines` | `50` | Log input bound |
| 18 | `max_input_chars` | `12000` | Prompt input budget (also bounded by UTF-8 bytes) |
| 19 | `max_output_tokens` | `1500` | Bedrock output-token cap |
| 20 | `allowed_files` | Demo handler and Terraform sample files | Evidence-read allowlist; patch validation is narrower |

Defaults in HCL and `terraform.tfvars.example` are samples, not approved account choices. Do not put credentials, PAT values, state, or decrypted parameters in the variables file.

## 4. Backend and state preparation

The proposed state architecture is a private versioned S3 bucket with SSE-S3, full public-access blocking, owner-enforced ownership, TLS-only bucket policy, `prevent_destroy`, and Terraform native S3 lockfile. The project root **does not yet activate this backend**, because no target account/bucket or state migration approval exists. The bootstrap root is prepared in `terraform/bootstrap/`; it is not deployed.

After the owner approves the design, an independently reviewed change may add a partial `backend "s3" {}` stanza to the project root and pass static validation; the root currently requires Terraform `>= 1.10.0`. The command below is a future example only; no bucket/key/Region is selected here:

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=<approved-state-bucket>" `
  -backend-config="key=aws-self-healing/<approved-environment>/terraform.tfstate" `
  -backend-config="region=<approved-region>" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
```

Use `-migrate-state` only if an approved existing local state is verified and a protected backup/rollback is ready. If the approved key is empty and the owner confirms there is no existing managed stack, initialize without migration. Never migrate unidentified state, overwrite a populated backend or put backend credentials in command arguments. `terraform init` may write S3 state/lock objects; execution requires explicit authorization.

For bootstrap bucket creation and bootstrap-state migration steps, see the backend guide. The initial bootstrap root deliberately starts with protected local state; treat that state as sensitive, keep it outside the repository, and migrate only after approval.

## 5. Secret and GitHub preparation

- Provision the fine-grained GitHub token as an SSM `SecureString` out-of-band through an approved secret-handling process.
- Scope access to the named repository and minimum branch/contents/PR operations; set expiry/rotation/revocation owner.
- Do not use a command-line `--value` containing the PAT; never paste it into chat, source, tfvars, shell history, plan, state or logs.
- Confirm whether the SSM AWS-managed key or a customer-managed key is used. A CMK requires reviewed key policy and exact decrypt permissions if needed.
- Confirm required branch protection and human reviewers in GitHub. Terraform does not enforce these repository rules.

## 6. Future reviewed deployment sequence (not authorized here)

1. Use the approved clean revision/workspace and verify the intended AWS identity/Region using the authorized operator process. Do not print secrets or state.
2. Bootstrap the backend only after its own approval. Verify encryption, versioning, public access block, ownership, TLS policy and bucket protection.
3. Configure/migrate project state only after provenance review, protected backup and explicit state-migration approval.
4. Provision/verify SSM metadata and GitHub permissions without revealing the token. Confirm Bedrock model entitlement/quota.
5. Run backend initialization in the approved workspace, then `fmt`, `validate`, and produce a plan. Plan operations may read/write remote state locks and contact AWS; use only the approved identity.
6. Have an independent reviewer inspect account/Region, all resources, model ARN, IAM, budget/email, protected table/DLQ and replacement/deletion actions. Save only sanitized evidence.
7. Apply only the exact reviewed plan after a separate owner approval. Do not use `-auto-approve` for initial deployment.
8. Confirm SNS subscription and verify Lambda runtime/config/package, alarms, DLQ, DynamoDB TTL/encryption, budget and actual alerts.
9. Run the controlled integration matrix only in the approved test account/repository; record actual evidence and cost.

No step above is marked completed until its live evidence exists. See the [post-deployment verification runbook](../docs/runbooks/aws-post-deployment-verification.md).

## 7. Rollback and stop conditions

Stop on wrong identity/Region, unexpected plan changes, missing parameter, Bedrock authorization/quota failure, coordination store error, PR ambiguity, DLQ delivery, SNS unconfirmed, budget mismatch, or any secret exposure. Preserve logs, state versions, table items and PR status. Disable event delivery only through an approved change, then recover with the account/repository owners. Do not delete the DynamoDB table, DLQ, lease or pending PR-create marker to recover.

Any rollback is a separately reviewed Terraform/source change and plan; this guide and the current task do not authorize an AWS operation.
