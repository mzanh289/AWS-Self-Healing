---
title: "Bootstrap S3 Remote State"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.3.1. </b> "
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

#### 3. Connect the application root to the S3 backend (`M-02`)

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
