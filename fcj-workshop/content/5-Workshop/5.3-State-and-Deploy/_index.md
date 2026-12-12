---
title: "State & AWS Deployment"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

### Learning Objectives

By the end of this section, you will have:
- Provisioned a hardened **S3 Remote State Bucket** using `terraform/bootstrap/`.
- Connected the main application root (`terraform/`) to S3 remote state with native S3 lockfile (`use_lockfile = true`).
- Reviewed a saved execution plan (`27 to add, 0 to change, 0 to destroy`) and deployed all **27 AWS serverless resources** into `us-east-1`.
- Confirmed the **SNS email subscription** so operational alarms deliver immediately.

---

## 1. Prepare Local Variable Files (Never Committed to Git)

### Step 1.1 — Bootstrap Variables (`terraform/bootstrap/bootstrap.tfvars`)

```hcl
aws_region        = "us-east-1"
state_bucket_name = "sh-tfstate-phuctien-us-east-1-2026"
```

### Step 1.2 — Application Variables (`terraform/terraform.tfvars`)

Copy `terraform/terraform.tfvars.example` to `terraform/terraform.tfvars` (ignored by Git) and replace placeholder values. Never leave `monthly_budget_limit_usd = 0` (intentionally invalid sentinel).

| Variable | Value Used in Lab | Purpose |
|---|---|---|
| `project_name` | `aws-self-healing-agent` | Resource naming prefix |
| `aws_region` | `us-east-1` | Target AWS Region |
| `github_owner` / `github_repository` | `PhucTien2103` / `AWS-Self-Healing` | Isolated test repo |
| `github_base_branch` | `main` | Protected base branch |
| `github_token_parameter_name` | `/self-healing-agent/github-token` | SSM `SecureString` path only |
| `operations_email` | Approved mailbox | Receives SNS alarm & budget notices |
| `monthly_budget_limit_usd` | `10` | Positive monthly budget alert (USD) |
| `bedrock_model_id` | `amazon.nova-lite-v1:0` | Direct Bedrock foundation model ID |
| `allowed_files` | `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf` | Strict read allowlist |

---

## 2. Bootstrap S3 Remote State Bucket (`M-02`)

Deploy `terraform/bootstrap/` first. It creates 6 resources: the S3 bucket, Ownership Controls (`BucketOwnerEnforced`), Public Access Block (all 4 flags `true`), Server-Side Encryption (`AES256`), Versioning (`Enabled`), and a TLS-only bucket policy—with `force_destroy = false` and `prevent_destroy = true`.

```powershell
terraform -chdir=terraform/bootstrap init -backend=false
terraform -chdir=terraform/bootstrap validate
terraform -chdir=terraform/bootstrap plan -var-file="bootstrap.tfvars" -out="bootstrap.tfplan"
terraform -chdir=terraform/bootstrap apply "bootstrap.tfplan"
```

{{% notice tip %}}
**Windows PowerShell Tips:**
1. Always wrap `-var-file="bootstrap.tfvars"` and `-out="bootstrap.tfplan"` in double quotes so PowerShell 5.1 does not split arguments on the dot (`.`).
2. If downloading providers over IPv6 drops while `terraform/.terraform/providers` is already cached locally, pass `-plugin-dir="../.terraform/providers"` to `init`.
{{% /notice %}}

**Expected output:** `Apply complete! Resources: 6 added, 0 changed, 0 destroyed.`

![Bootstrap S3 State Bucket Created (6 Resources)](/images/5-workshop/H-LIVE-02_M-02_state-bucket-bootstrap.png)

---

## 3. Configure App S3 Backend & Review Plan (`M-02`, `M-03`)

Create `terraform/backend.tf` with a partial backend declaration:

```hcl
terraform {
  backend "s3" {}
}
```

Initialize the application root against the S3 bucket with encryption and native S3 lockfile (`Terraform >= 1.10.0`), then generate a saved plan for review:

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=sh-tfstate-phuctien-us-east-1-2026" `
  -backend-config="key=aws-self-healing/lab/terraform.tfstate" `
  -backend-config="region=us-east-1" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
terraform -chdir=terraform plan -out="deployment-lab.tfplan"
```

**Plan Review Checklist (`M-03`):**
- Confirm `Plan: 27 to add, 0 to change, 0 to destroy.` (no unexpected deletions or replacements).
- Confirm `github_token_parameter_name` outputs the SSM **path only** (no secret value).
- Confirm S3 state lock acquires and releases cleanly (`Releasing state lock...`).

![Terraform App S3 Backend Initialized](/images/5-workshop/H-STATE-01_M-02_app-backend-s3-init.jpg)
![Saved Terraform Plan Summary (27 to add)](/images/5-workshop/H-PLAN-01_M-03_terraform-plan.png)

---

## 4. Apply 27 Application Resources & Confirm SNS Email (`H-APPLY-01`, `M-04`, `M-19`)

Apply the exact reviewed plan (never use `-auto-approve` on initial deployment):

```powershell
terraform -chdir=terraform apply "deployment-lab.tfplan"
```

### Deployed Resource Inventory (27 Resources)

| Layer | AWS Resources Created |
|---|---|
| **Compute & IAM** | `aws-self-healing-agent-demo` & `aws-self-healing-agent-orchestrator` (Python 3.12), 2 least-privilege IAM roles & inline policies, Lambda async invoke config (2 retries, 3600s max age), EventBridge invoke permission |
| **Monitoring & Alerts** | 2 CloudWatch Log Groups (7-day retention), **8 CloudWatch Metric Alarms**, 1 SNS Topic + Email Subscription, 1 Monthly AWS Budget (`$10 USD`) |
| **Event & Resilience** | 1 EventBridge Rule + Target, **2 encrypted SQS queues** (`eventbridge-dlq` + `async-failure-dlq`, `prevent_destroy = true`), rule-scoped SQS queue policy |
| **State & Coordination** | 1 DynamoDB on-demand table (`aws-self-healing-agent-incident-coordination`, SSE enabled, TTL enabled, `prevent_destroy = true`) |

![Terraform Apply Complete — 27 Resources Added (Account IDs Redacted)](/images/5-workshop/H-APPLY-01_terraform-apply.png)

### Confirm SNS Email Subscription & Inspect AWS Console

Open your operations email inbox, find **AWS Notification - Subscription Confirmation**, and click **Confirm subscription**. Then open **AWS Console → Lambda → Functions (`us-east-1`)** to confirm both functions are `Active`.

![SNS Email Subscription Confirmed](/images/5-workshop/H-LIVE-19_M-19_sns-confirmed.png)
![AWS Lambda Console Showing Both Deployed Python 3.12 Functions](/images/5-workshop/H-LIVE-04_M-04_aws-console-lambdas.png)
