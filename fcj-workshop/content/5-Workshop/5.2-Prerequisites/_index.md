---
title: "Prerequisites"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

### Learning Objectives

By the end of this section, you will have:
- Verified your local development toolchain (`Python 3.12`, `Terraform >= 1.10.0`, `AWS CLI v2`) and passed all **225 offline unit/contract tests**.
- Built deterministic, source-only **Lambda ZIP packages** and verified their `SHA-256` digests.
- Configured an **isolated GitHub test repository** with branch protection on `main` and a least-privilege **Fine-Grained Personal Access Token (PAT)**.
- Stored the GitHub PAT securely in **AWS SSM Parameter Store (`SecureString`)** and authenticated locally using a dedicated **IAM deployer user**.

---

## 1. Local Toolchain & Offline Verification (`H-OFF-01`, `H-OFF-02`)

Before touching any AWS resource, validate your local environment against the project requirements:

| Tool / Input | Minimum Requirement | Verified Lab Baseline |
|---|---|---|
| **Python** | `3.12` (matches Lambda runtime) | `Python 3.12.5` (`.venv`) |
| **Terraform CLI** | `>= 1.10.0` (required for native S3 lockfile) | `Terraform v1.17.3` |
| **AWS CLI** | `v2` | `aws-cli/2.42.2` |
| **Git** | Clean `main` checkout | Branch `main` |

### Step 1.1 — Run the Offline Test Suite (`pytest`)

Run the full offline test suite without writing `.pyc` bytecode or cache files:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
```

**Expected output:** `225 passed` across all 19 test modules (`test_coordination.py`, `test_patch_validation.py`, `test_redaction.py`, `test_pipeline.py`, `test_infrastructure_contract.py`, etc.).

![Offline Pytest 225/225 Passed](/images/5-workshop/H-OFF-01_pytest-pass.png)

### Step 1.2 — Static Terraform Format & Validation Checks

Verify formatting and syntax across both Terraform roots (`terraform/` and `terraform/bootstrap/`) without initializing remote state:

```powershell
terraform version
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
```

**Expected output:** `Success! The configuration is valid.` and exit code `0` for all formatting checks.

![Terraform Offline Format and Validate](/images/5-workshop/H-OFF-02_terraform-validate.png)

---

## 2. Build Deterministic Lambda ZIP Packages (`H-PKG-01`)

The repository uses a stdlib-only packaging script (`scripts/build_lambda_packages.py`) that parses Python syntax, excludes `__pycache__`, rejects symlinks/non-Python files, and refuses to overwrite existing ZIPs unless `--force` is explicitly passed.

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe scripts/build_lambda_packages.py
Get-FileHash terraform/.builds/phase-l/demo_lambda.zip, terraform/.builds/phase-l/orchestrator_lambda.zip -Algorithm SHA256 |
  Select-Object @{N='File';E={Split-Path $_.Path -Leaf}}, Algorithm, Hash | Format-Table -AutoSize
```

| Artifact | Source Directory | Files | Verified SHA-256 |
|---|---|---|---|
| `demo_lambda.zip` | `lambda/demo/` | `1` | `92CD5EA2390FBA342E59B062F3E0B088C77C258B44B7D7E4522B621F6862BACE` |
| `orchestrator_lambda.zip` | `lambda/orchestrator/` | `13` | `8153805E3589740D64E2795EB990006B19793E34754F3CCC3ECE690A6BB7C131` |

![Deterministic Lambda ZIP SHA-256](/images/5-workshop/H-PKG-01_lambda-zip-sha256.png)

---

## 3. Isolated GitHub Repository & Fine-Grained PAT (`M-16`)

Never test automated PR creation directly against a production or shared primary repository.

### Step 3.1 — Fork & Protect `main`

1. Fork `mzanh289/AWS-Self-Healing` into an isolated test repository (e.g., `PhucTien2103/AWS-Self-Healing`, copying the `main` branch only).
2. Navigate to **Settings → Branches → Add classic branch protection rule**.
3. Set **Branch name pattern** to `main`.
4. Enable **Require a pull request before merging** and **Require approvals** (`1` required approval).
5. Click **Create / Save changes**.

![GitHub Branch Protection Rule](/images/5-workshop/H-LIVE-16_M-16_github-branch-protection.png)

### Step 3.2 — Create a Least-Privilege Fine-Grained PAT

1. Open GitHub **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Set a short expiration (e.g., `7–30 days`) and select **Only select repositories** → choose **only** your isolated test repository.
3. Under **Repository permissions**, grant strictly the 3 minimum permissions required by `lambda/orchestrator/github_client.py`:
   - **Contents:** `Read and write` *(read allowlisted files, create branch & commit)*
   - **Pull requests:** `Read and write` *(reconcile existing PRs & open new PR)*
   - **Metadata:** `Read-only` *(required by GitHub)*
4. Leave **Account permissions** at `0` (no Admin, Actions, Workflows, or Merge permissions).
5. Click **Generate token** and copy the generated token into a temporary local note—**never screenshot or commit the token value**.

![GitHub Fine-Grained PAT Minimum Permissions](/images/5-workshop/H-LIVE-16_M-16_github-token-permissions.png)

---

## 4. Store GitHub Token in AWS SSM Parameter Store (`H-GH-01`)

Terraform intentionally receives only the **SSM parameter path**, never the secret token itself.

1. Sign in to the **AWS Console** and switch the Region selector (top right) to **`US East (N. Virginia) us-east-1`**.
2. Open **Systems Manager → Parameter Store → Create parameter**.
3. Configure:
   - **Name:** `/self-healing-agent/github-token`
   - **Tier:** `Standard`
   - **Type:** `SecureString` *(uses default AWS-managed key `alias/aws/ssm`)*
   - **Value:** Paste your fine-grained GitHub PAT token.
4. Click **Create parameter**.

{{% notice warning %}}
**Troubleshooting — `No access to reserved parameter name`:** AWS SSM Parameter Store strictly reserves any name prefixed with `aws` or `ssm`—**even with a leading slash** (e.g., `/aws-self-healing-agent/github-token` is rejected by AWS). Use `/self-healing-agent/github-token` and set `github_token_parameter_name = "/self-healing-agent/github-token"` in `terraform/terraform.tfvars`.
{{% /notice %}}

![SSM Parameter Store SecureString Created](/images/5-workshop/H-GH-01_ssm-github-token-securestring.png)

---

## 5. Dedicated IAM Deployer Identity (`M-01`)

Never create or use **root user access keys** for CLI or Terraform automation.

1. Open **IAM → Users → Create user** and name it `terraform-deployer`.
2. Attach the required deployment permissions for the lab (`PowerUserAccess` + `IAMFullAccess`, or an organization-approved scoped deployer role).
3. Under **Security credentials → Access keys → Create access key (CLI)**, generate credentials and configure your local workstation:
   ```powershell
   aws configure
   # Default region name: us-east-1
   # Default output format: json
   ```
4. Verify your active identity and region (always redact the 12-digit Account ID before sharing evidence):
   ```powershell
   aws sts get-caller-identity; aws configure get region
   ```

![AWS CLI Identity Verification (Account ID Redacted)](/images/5-workshop/H-LIVE-01_M-01_aws-identity.png)
