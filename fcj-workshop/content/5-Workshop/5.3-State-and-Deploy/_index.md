---
title: "State & AWS Deployment"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

## 1. Bootstrap S3 Remote State Bucket (`M-02`)

Deploy `terraform/bootstrap/` first to create a private, versioned, AES256-encrypted S3 bucket with Public Access Block, BucketOwnerEnforced, TLS-only policy, and `prevent_destroy = true`:

```powershell
terraform -chdir=terraform/bootstrap init -backend=false
terraform -chdir=terraform/bootstrap validate
terraform -chdir=terraform/bootstrap plan -var-file="bootstrap.tfvars" -out="bootstrap.tfplan"
terraform -chdir=terraform/bootstrap apply "bootstrap.tfplan"
```

![Bootstrap S3 State Bucket Created (6 Resources)](/images/5-workshop/H-LIVE-02_M-02_state-bucket-bootstrap.png)

---

## 2. Configure App S3 Backend & Review Plan (`M-02`, `M-03`)

Add `terraform/backend.tf` with `backend "s3" {}`, initialize with native S3 lockfile (`use_lockfile=true`), and save the reviewed plan (`deployment-lab.tfplan`):

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=sh-tfstate-phuctien-us-east-1-2026" `
  -backend-config="key=aws-self-healing/lab/terraform.tfstate" `
  -backend-config="region=us-east-1" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
terraform -chdir=terraform plan -out="deployment-lab.tfplan"
```

![Terraform App S3 Backend Initialized](/images/5-workshop/H-STATE-01_M-02_app-backend-s3-init.jpg)
![Saved Terraform Plan Summary (27 to add)](/images/5-workshop/H-PLAN-01_M-03_terraform-plan.png)

---

## 3. Apply 27 Application Resources & Confirm SNS Email (`H-APPLY-01`, `M-04`, `M-19`)

```powershell
terraform -chdir=terraform apply "deployment-lab.tfplan"
```

After `apply` completes, open the AWS Notifications email and click **Confirm subscription** so operational alarms deliver to your mailbox.

![Terraform Apply Complete — 27 Resources Added (Account IDs Redacted)](/images/5-workshop/H-APPLY-01_terraform-apply.png)
![SNS Email Subscription Confirmed](/images/5-workshop/H-LIVE-19_M-19_sns-confirmed.png)
![AWS Lambda Console Showing Both Deployed Python 3.12 Functions](/images/5-workshop/H-LIVE-04_M-04_aws-console-lambdas.png)
