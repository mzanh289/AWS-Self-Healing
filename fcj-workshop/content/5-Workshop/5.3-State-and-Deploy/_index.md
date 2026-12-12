---
title: "State & AWS Deployment"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

#### 1. Prepare local `.tfvars` files

Create two local variable files (both stay out of Git):

1. `terraform/bootstrap/bootstrap.tfvars`:

```hcl
aws_region        = "us-east-1"
state_bucket_name = "sh-tfstate-phuctien-us-east-1-2026"
```

2. `terraform/terraform.tfvars` (copied from `terraform.tfvars.example` with real values; `monthly_budget_limit_usd` must be `> 0`):

| Variable | Lab Value | Description |
|---|---|---|
| `project_name` | `aws-self-healing-agent` | Resource prefix |
| `aws_region` | `us-east-1` | Target AWS region |
| `github_owner` / `github_repository` | `PhucTien2103` / `AWS-Self-Healing` | Isolated test repo |
| `github_base_branch` | `main` | Protected base branch |
| `github_token_parameter_name` | `/self-healing-agent/github-token` | SSM parameter path (no secret value) |
| `operations_email` | Approved email | Receives SNS & budget notifications |
| `monthly_budget_limit_usd` | `10` | Monthly alert threshold (USD) |
| `bedrock_model_id` | `amazon.nova-lite-v1:0` | Direct Bedrock model ID |
| `allowed_files` | `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf` | Read allowlist |

---

#### 2. Bootstrap the S3 remote state bucket (`M-02`)

1. Run `terraform/bootstrap/` to create the S3 bucket with versioning, AES256 encryption, Public Access Block, BucketOwnerEnforced, TLS-only policy, `force_destroy = false`, and `prevent_destroy = true`:

```powershell
terraform -chdir=terraform/bootstrap init -backend=false
terraform -chdir=terraform/bootstrap validate
terraform -chdir=terraform/bootstrap plan -var-file="bootstrap.tfvars" -out="bootstrap.tfplan"
terraform -chdir=terraform/bootstrap apply "bootstrap.tfplan"
```

{{% notice tip %}}
On Windows PowerShell 5.1, wrap `"bootstrap.tfvars"` and `"bootstrap.tfplan"` in quotes so PowerShell does not split on the dot (`.`). If provider download drops over IPv6 while `terraform/.terraform/providers` is already cached locally, add `-plugin-dir="../.terraform/providers"` to `init`.
{{% /notice %}}

Confirm the output shows `Apply complete! Resources: 6 added, 0 changed, 0 destroyed.` along with the bucket outputs:

![Bootstrap S3 State Bucket Created (6 Resources)](/images/5-workshop/H-LIVE-02_M-02_state-bucket-bootstrap.png)

2. Open **Amazon S3 → Buckets** in the AWS Console and verify that `sh-tfstate-phuctien-us-east-1-2026` is created in `US East (N. Virginia) us-east-1`:

![AWS S3 Console Showing Remote State Bucket](/images/5-workshop/H-LIVE-02_M-02_aws-console-s3-bucket.png)

---

#### 3. Connect S3 backend and review the plan (`M-02`, `M-03`)

1. Create `terraform/backend.tf` with a partial S3 backend block:

```hcl
terraform {
  backend "s3" {}
}
```

2. Run `terraform init` with S3 encryption and native lockfile (`use_lockfile=true`):

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=sh-tfstate-phuctien-us-east-1-2026" `
  -backend-config="key=aws-self-healing/lab/terraform.tfstate" `
  -backend-config="region=us-east-1" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
```

Confirm Terraform reports `Successfully configured the backend "s3"!`:

![Terraform App S3 Backend Initialized](/images/5-workshop/H-STATE-01_M-02_app-backend-s3-init.jpg)

3. Generate a saved execution plan for review:

```powershell
terraform -chdir=terraform plan -out="deployment-lab.tfplan"
```

Verify the summary shows `Plan: 27 to add, 0 to change, 0 to destroy.`, no secret values appear in outputs, and the state lock releases cleanly:

![Saved Terraform Plan Summary (27 to add)](/images/5-workshop/H-PLAN-01_M-03_terraform-plan.png)

---

#### 4. Apply 27 resources and verify in AWS Console (`H-APPLY-01`, `M-03`, `M-04`, `M-19`)

1. Apply the reviewed plan:

```powershell
terraform -chdir=terraform apply "deployment-lab.tfplan"
```

| Group | Deployed Resources |
|---|---|
| Compute & IAM | 2 Python 3.12 Lambdas (`demo`, `orchestrator`), 2 IAM roles/policies, async invoke config (2 retries, 3600s), EventBridge invoke permission |
| Monitoring & Cost | 2 CloudWatch Log Groups (7-day retention), 8 CloudWatch Metric Alarms, 1 SNS Topic + Email subscription, 1 Monthly AWS Budget (`$10`) |
| Events & Queues | 1 EventBridge Rule + Target, 2 encrypted SQS queues (`eventbridge-dlq`, `async-failure-dlq`, `prevent_destroy = true`), SQS queue policy |
| Coordination | 1 DynamoDB on-demand table (`aws-self-healing-agent-incident-coordination`, SSE, TTL, `prevent_destroy = true`) |

Confirm the terminal prints `Apply complete! Resources: 27 added, 0 changed, 0 destroyed.`:

![Terraform Apply Complete — 27 Resources Added (Account IDs Redacted)](/images/5-workshop/H-APPLY-01_terraform-apply.png)

2. Open your operations email inbox, locate **AWS Notification - Subscription Confirmation**, and click **Confirm subscription** until you see `Subscription confirmed!`:

![SNS Email Subscription Confirmed](/images/5-workshop/H-LIVE-19_M-19_sns-confirmed.png)

3. Open **AWS Console → Lambda → Functions (`us-east-1`)** and verify both Python 3.12 functions (`aws-self-healing-agent-demo` and `aws-self-healing-agent-orchestrator`) are deployed and active:

![AWS Lambda Console Showing Both Deployed Python 3.12 Functions](/images/5-workshop/H-LIVE-04_M-04_aws-console-lambdas.png)

4. Open **AWS Console → IAM → Roles** and confirm both least-privilege Lambda execution roles (`aws-self-healing-agent-demo-role` and `aws-self-healing-agent-orchestrator-role`) exist with `AWS Service: lambda` as trusted entity:

![AWS IAM Console Showing Demo and Orchestrator Execution Roles](/images/5-workshop/H-LIVE-03_M-03_aws-console-iam-roles.png)
