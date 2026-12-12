---
title: "Prerequisites"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

## 1. Local Toolchain & Offline Verification

Verify local tools (`Python 3.12`, `Terraform >= 1.10.0`, `AWS CLI v2`), run the offline test suite, and build deterministic Lambda ZIP packages without touching AWS:

```powershell
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
.\.venv\Scripts\python.exe scripts/build_lambda_packages.py
```

**Verified Offline Evidence (`H-OFF-01`, `H-OFF-02`, `H-PKG-01`):**

![Offline Pytest 225/225 Passed](/images/5-workshop/H-OFF-01_pytest-pass.png)
![Terraform Offline Format and Validate](/images/5-workshop/H-OFF-02_terraform-validate.png)
![Deterministic Lambda ZIP SHA-256](/images/5-workshop/H-PKG-01_lambda-zip-sha256.png)

---

## 2. Isolated GitHub Repository & Fine-Grained PAT (`M-16`)

1. Fork or create an isolated test repository (e.g., `PhucTien2103/AWS-Self-Healing`) and enable **Branch protection** on `main` requiring Pull Requests and at least 1 reviewer approval.
2. Create a **Fine-grained Personal Access Token** scoped to that single repository with minimum permissions: `Contents (Read and write)`, `Pull requests (Read and write)`, `Metadata (Read-only)`.

![GitHub Branch Protection Rule](/images/5-workshop/H-LIVE-16_M-16_github-branch-protection.png)
![GitHub Fine-Grained PAT Minimum Permissions](/images/5-workshop/H-LIVE-16_M-16_github-token-permissions.png)

---

## 3. Store GitHub Token in AWS SSM Parameter Store (`H-GH-01`)

{{% notice warning %}}
**Real-World AWS Catch:** AWS SSM Parameter Store reserves any parameter prefix starting with `aws` or `ssm`—even with a leading slash (`/aws-...`). Use `/self-healing-agent/github-token` as a `SecureString` in `us-east-1` and set `github_token_parameter_name = "/self-healing-agent/github-token"` in `terraform/terraform.tfvars`.
{{% /notice %}}

![SSM Parameter Store SecureString Created](/images/5-workshop/H-GH-01_ssm-github-token-securestring.png)

---

## 4. Dedicated IAM Deployer Identity (`M-01`)

Create a dedicated IAM user (`terraform-deployer`) instead of using root access keys, configure `aws configure` for `us-east-1`, and verify identity:

```powershell
aws sts get-caller-identity; aws configure get region
```

![AWS CLI Identity Verification (Account ID Redacted)](/images/5-workshop/H-LIVE-01_M-01_aws-identity.png)
