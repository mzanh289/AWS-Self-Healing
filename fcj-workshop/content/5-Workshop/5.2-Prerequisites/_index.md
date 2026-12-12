---
title: "Prerequisites"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

#### 1. Check local tools and run offline tests

Before creating anything on AWS, verify that your workstation has `Python 3.12`, `Terraform >= 1.10.0` (needed for native S3 lockfile), and `AWS CLI v2`.

1. Run the offline Python test suite (`pytest`):

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
```

All **225 tests** across 19 modules should pass.

![Offline Pytest 225/225 Passed](/images/5-workshop/H-OFF-01_pytest-pass.png)

2. Check Terraform version, formatting, and syntax (no remote init yet):

```powershell
terraform version
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
```

![Terraform Offline Format and Validate](/images/5-workshop/H-OFF-02_terraform-validate.png)

3. Build the two Lambda ZIP packages and record their `SHA-256` hashes:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe scripts/build_lambda_packages.py
Get-FileHash terraform/.builds/phase-l/demo_lambda.zip, terraform/.builds/phase-l/orchestrator_lambda.zip -Algorithm SHA256 |
  Select-Object @{N='File';E={Split-Path $_.Path -Leaf}}, Algorithm, Hash | Format-Table -AutoSize
```

| Package | Source | Files | SHA-256 |
|---|---|---|---|
| `demo_lambda.zip` | `lambda/demo/` | `1` | `92CD5EA2390FBA342E59B062F3E0B088C77C258B44B7D7E4522B621F6862BACE` |
| `orchestrator_lambda.zip` | `lambda/orchestrator/` | `13` | `8153805E3589740D64E2795EB990006B19793E34754F3CCC3ECE690A6BB7C131` |

![Deterministic Lambda ZIP SHA-256](/images/5-workshop/H-PKG-01_lambda-zip-sha256.png)

---

#### 2. Set up an isolated GitHub test repo and token (`M-16`)

1. Fork the repository into a separate test repo (for example `PhucTien2103/AWS-Self-Healing`, copying the `main` branch only).
2. In your test repo, go to **Settings → Branches → Add classic branch protection rule**:
   + Branch name pattern: `main`
   + Check **Require a pull request before merging** and **Require approvals** (`1`).
   + Click **Create / Save changes**.

![GitHub Branch Protection Rule](/images/5-workshop/H-LIVE-16_M-16_github-branch-protection.png)

3. Go to GitHub **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**:
   + Set an expiration (e.g., `7–30 days`).
   + Under **Repository access**, select **Only select repositories** and pick only your test repo.
   + Under **Repository permissions**, set **Contents: Read and write**, **Pull requests: Read and write**, and keep **Metadata: Read-only**. Leave all account permissions at `0`.
   + Click **Generate token** and copy it to a temporary local note (do not screenshot or commit the token).

![GitHub Fine-Grained PAT Minimum Permissions](/images/5-workshop/H-LIVE-16_M-16_github-token-permissions.png)

---

#### 3. Store the GitHub token in AWS SSM Parameter Store (`H-GH-01`)

1. Open the **AWS Console** and switch the region at the top right to **US East (N. Virginia) `us-east-1`**.
2. Search for **Parameter Store** (under Systems Manager) and click **Create parameter**:
   + **Name:** `/self-healing-agent/github-token`
   + **Tier:** `Standard`
   + **Type:** `SecureString` (default `alias/aws/ssm`)
   + **Value:** paste your fine-grained GitHub PAT.
3. Click **Create parameter**.

{{% notice warning %}}
AWS SSM Parameter Store blocks any parameter name starting with `aws` or `ssm`, even with a leading slash (for example `/aws-self-healing-agent/github-token` fails with `No access to reserved parameter name`). Use `/self-healing-agent/github-token` and match it in `terraform/terraform.tfvars`.
{{% /notice %}}

![SSM Parameter Store SecureString Created](/images/5-workshop/H-GH-01_ssm-github-token-securestring.png)

---

#### 4. Create an IAM user for CLI deployment (`M-01`)

1. Open **IAM → Users → Create user**, enter `terraform-deployer`, and attach `PowerUserAccess` + `IAMFullAccess` (avoid using root access keys).
2. Under **Security credentials → Access keys**, create a CLI access key and run:

```powershell
aws configure
# Default region name: us-east-1
# Default output format: json
```

3. Verify your active identity and region:

```powershell
aws sts get-caller-identity; aws configure get region
```

![AWS CLI Identity Verification (Account ID Redacted)](/images/5-workshop/H-LIVE-01_M-01_aws-identity.png)
