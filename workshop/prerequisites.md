# Prerequisites and Deployment Gates / Điều kiện tiên quyết và điều kiện triển khai

**Status:** Preparation guide only. AWS account, Region, deployer, GitHub token, model entitlement, and budget are not configured or verified. Do not create credentials or resources as part of offline preparation.

## 1. Local tools / Công cụ local

| Tool | Version | Purpose / notes |
|---|---|---|
| Python | 3.12 recommended | Lambda runtime target and local pytest environment |
| pip/venv | Bundled with Python | Install development requirements; no global install required |
| Terraform | Current root HCL constraint `>= 1.6.0`; proposed S3 native lockfile requires `>= 1.10.0` once adopted | Pin the approved version for the deployment; do not initialize the remote backend before approval |
| AWS CLI | v2 | Only for a separately authorized account/Region workflow; no AWS identity is assumed here |
| Git | Approved version | Read/test a repository and inspect changes; this task does not push or modify remotes |

The application root currently defaults to local state. The proposed S3 state configuration is not active. Review the [state backend design](../docs/planning/terraform-state-backend.md) and completion [tracker](../docs/planning/end-to-end-completion-tracker.md) first.

## 2. AWS account, identity and deployment permissions / Tài khoản và quyền

A project owner must approve the AWS account ID, Region, deployment identity, approver, change window, stop/rollback owner, budget and incident contact. None is inferred from the `us-east-1` example default. Prefer the organization's approved IAM Identity Center/SSO flow. Never store access keys in the repo, `.tfvars`, shell scripts or logs.

If deployment is later approved, review deployer permissions against the actual provider APIs/resources. The Terraform stack defines:

- Two Lambda functions and two execution roles with inline policies; `iam:PassRole` only for those roles to `lambda.amazonaws.com` with the approved condition.
- Two CloudWatch log groups and eight metric alarms (one demo alarm plus seven operational alarms).
- One EventBridge rule/target and scoped Lambda invoke permission.
- Two encrypted SQS failure queues: EventBridge target-delivery DLQ (with queue policy) and Lambda asynchronous failure destination; one DynamoDB coordination table.
- One SNS topic/email subscription and one AWS monthly cost budget.
- An out-of-band SSM parameter **reference** only; Terraform does not create/manage the PAT value.
- A separate S3 state-bucket bootstrap root, if approved. Bootstrap permissions must not be bundled into ordinary deployment permissions; routine stack roles should not change backend security controls.

Do not grant blanket `AdministratorAccess`, wildcard service actions or broad `iam:PassRole` as a default. Some AWS create/describe APIs do not support resource ARN scoping; justify only those exact actions and review SCPs, permission boundaries and session policy with the account administrator. Lambda execution roles are distinct from the deployer role. Exact effective IAM is account-specific and currently `NOT VERIFIED`.

## 3. Budget, email and state / Ngân sách, email và state

The project Terraform defines an AWS Budget with 80% actual and 100% forecast notifications and requires `operations_email` plus a positive `monthly_budget_limit_usd`. These values must be owner-approved. AWS Budget alerts are **not** a hard spending cap. SNS email subscription must be confirmed after any authorized deployment; notification delivery is not verified.

For Terraform state, first approve the private versioned S3 design, native lockfile, state retention, backup and recovery. Bootstrap is a separate root and must not be run until approved. No state was read/migrated; local or historical state may exist and must be handled by its owner. Do not use unmanaged local state for an authorized AWS deployment.

## 4. GitHub repository and PAT / Repository và token

The owner should select a dedicated test repository/base branch, required reviewers and branch protection. The Orchestrator reads only configured allowlisted files, then can create a branch, commit and Pull Request; it cannot merge or deploy.

If live use is authorized, provision a fine-grained GitHub PAT restricted to that repository and only the permissions required for contents/branch and pull-request operations. Record token owner, expiry, rotation/revocation and recovery contact, but never record the token itself. Provision its SSM `SecureString` out-of-band **before enabling an invocation path**. Do not put the token in Terraform, `.tfvars`, CLI arguments, command history, plan, state, chat, logs or evidence. SSM parameter/KMS configuration and effective permissions remain `NOT VERIFIED`.

## 5. Amazon Bedrock / Quyền model

Terraform defaults to the direct model ID `amazon.nova-lite-v1:0` and scopes `bedrock:InvokeModel` to its direct foundation-model ARN; Nova Pro is a manual opt-in only. This is a code default, not an approved model or evidence of Region entitlement, quota, pricing, effective IAM, Converse availability or model behavior. An authorized model/account owner must approve the exact model/Region and data-governance policy before any live invocation. No inference-profile/cross-region route is assumed.

## 6. Stop conditions / Điều kiện dừng

Do not initialize the project with remote backend, run a Terraform plan/apply, create the token, invoke Lambda, call Bedrock, or trigger GitHub writes until the approval gates in the [deployment preparation](deployment.md) and [backend design](../docs/planning/terraform-state-backend.md) are satisfied. Approval and account values are pending; all live checks remain `NOT VERIFIED`.
