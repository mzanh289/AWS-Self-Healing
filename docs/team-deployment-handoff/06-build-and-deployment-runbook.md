# 06 — Build and deployment runbook

> **Every Terraform/cloud command below is an example for a future authorized operator.** This handoff did not run `terraform init`, `plan`, `apply`, AWS CLI, GitHub or Bedrock operations. Do not execute a gated command until its approval, source revision, state path and change window are recorded.

## Stage 0 — authorize exact scope

Complete [03 — preflight](03-preflight-checklist.md) and [04 — state/backend](04-terraform-state-and-backend.md). Confirm the current change record authorizes only the requested phase (bootstrap, state migration, application plan, apply, or live tests). Plan review is not apply authorization. No `-auto-approve` on initial deployment.

## Stage 1 — clean source/toolchain

1. Use a controlled, access-restricted fresh checkout/worktree of the approved SHA. Do not modify/reset this repository worktree; it contains older modifications and ignored archives.
2. Record SHA, branch, `git status`, Terraform/Python/AWS CLI versions, and lock-file hashes in the restricted evidence system. Do not run remote Git operations in this handoff.
3. Review app and bootstrap `.terraform.lock.hcl` selections/checksums. Maintain exact reviewed lock files; do not run `terraform init -upgrade` or refresh provider selections during deployment without an independently reviewed source change.
4. Local-only checks from repo root (these do not deploy; use only approved local toolchain):

   ```powershell
   $env:PYTHONDONTWRITEBYTECODE = '1'
   .\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
   terraform -chdir=terraform fmt -check -recursive
   terraform -chdir=terraform validate
   terraform -chdir=terraform/bootstrap fmt -check -recursive
   ```

   Bootstrap `validate` requires provider initialization in that root. It is not covered here; after an authorized/approved provider-preparation step, initialize with `-backend=false`, then validate. Never initialize the app root before the approved backend/state procedure.

## Stage 2 — build Lambda packages safely

` scripts/build_lambda_packages.py` is the source-of-truth package builder. It uses only Python standard library; packages Python source only, parses syntax, excludes `__pycache__`, rejects symlink/non-Python files, produces deterministic ZIPs, uses atomic publication and refuses to overwrite existing artifacts unless `--force` is explicitly supplied. Do not use `--force` for normal deployment.

Terraform archive data sources are fixed to:

- `terraform/.builds/phase-l/demo_lambda.zip` from `lambda/demo/`
- `terraform/.builds/phase-l/orchestrator_lambda.zip` from `lambda/orchestrator/`

The current checkout already has ignored ZIPs in `terraform/.builds/`, `phase-k/` and `phase-l/`. Their contents were not inspected for this task. **Do not regenerate over them.** Use the reviewed clean source checkout where the target Phase L ZIPs do not exist, or ask the artifact custodian to resolve provenance. If a target exists, builder will stop with `FileExistsError`; preserve it. A custom `--output-dir` does not change Terraform’s archive data-source path, so it is not by itself a valid plan package substitution.

In the authorized clean checkout, after verifying the output paths are empty:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe scripts/build_lambda_packages.py
if ($LASTEXITCODE -ne 0) { throw 'Package builder failed; stop.' }
```

Offline verify archive members/CRC/source parity and calculate hashes. This does not upload/deploy or prove Lambda runtime compatibility:

```powershell
@'
from pathlib import Path
import hashlib, zipfile
items = {
    "demo_lambda": (Path("lambda/demo"), Path("terraform/.builds/phase-l/demo_lambda.zip")),
    "orchestrator_lambda": (Path("lambda/orchestrator"), Path("terraform/.builds/phase-l/orchestrator_lambda.zip")),
}
for name, (source, archive_path) in items.items():
    expected = sorted(p.relative_to(source).as_posix() for p in source.rglob("*.py") if "__pycache__" not in p.parts)
    with zipfile.ZipFile(archive_path) as archive:
        actual = sorted(archive.namelist())
        assert archive.testzip() is None, f"CRC failure: {name}"
        assert actual == expected, f"member mismatch: {name}: {actual} != {expected}"
        for member in actual:
            assert archive.read(member) == (source / Path(member)).read_bytes(), f"source mismatch: {name}/{member}"
    print(f"{name}: SHA256={hashlib.sha256(archive_path.read_bytes()).hexdigest()} members={len(expected)} CRC/source parity PASS")
'@ | .\.venv\Scripts\python.exe -
if ($LASTEXITCODE -ne 0) { throw 'Package parity check failed; stop.' }
Get-FileHash terraform/.builds/phase-l/demo_lambda.zip -Algorithm SHA256
Get-FileHash terraform/.builds/phase-l/orchestrator_lambda.zip -Algorithm SHA256
```

Record builder revision, source SHA, artifact SHA256, member list, CRC result and custodian in restricted change evidence. Do not publish ZIPs or hash values alongside sensitive account metadata. Preserve old artifacts. The repo’s `tests/test_packaging.py` verifies builder behavior on temporary fixtures; it does not validate deployed Lambda SDK/runtime behavior.

## Stage 3 — bootstrap (only if separately approved)

Follow 04. Use `terraform/bootstrap/bootstrap.tfvars` (ignored, local only) and only a separately authorized bootstrap plan/apply. Protect bootstrap local state before/after. Confirm S3 settings and recovery procedure before deciding on separate bootstrap state migration.

## Stage 4 — application backend configuration

This repository currently lacks an app backend block. Only after state provenance is resolved, create/review a source change adding the approved S3 backend config and backend IAM. Preserve app-specific provider lock. Independent reviewer reviews source before any app backend `init`. See 04; do not improvise `-migrate-state`, `-reconfigure` or key names.

## Stage 5 — account identity and configuration (authorized operator only)

After GOV-01 and backend gates close, operator verifies identity in the approved session. These commands perform AWS identity/config read requests; do not run until permitted:

```powershell
aws --version
aws sts get-caller-identity
$env:AWS_REGION = '<APPROVED_AWS_REGION>'
```

Compare returned account and Region to approved change record; stop on any mismatch. Do not copy credential environment, tokens, state or raw plans into evidence. Create `terraform/terraform.tfvars` in secure ignored location from reviewed values; never include secrets. Never commit `.tfvars`.

## Stage 6 — app initialize/validate/plan (only after state/backend approvals)

Before command: backend stanza and exact bucket/key/Region reviewed; state branch confirmed; backup if migrating; all operators stopped; authorized app role established; change record explicitly permits initialization/plan. `init` may access provider registry and backend; `plan` can refresh/read state, acquire remote lock, and call AWS APIs. These are live/change operations, not local-only tests.

Commands are placeholders; use team-approved backend-config delivery and approved file storage. Do not put credentials in arguments. For a matching existing state, only use reviewed migration arguments documented in the signed migration procedure. For an attested empty key, follow approved new-key init path. Never copy/paste this generic sample over the branch-specific state decision.

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=<APPROVED_STATE_BUCKET>" `
  -backend-config="key=<APPROVED_APP_STATE_KEY>" `
  -backend-config="region=<APPROVED_AWS_REGION>" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
if ($LASTEXITCODE -ne 0) { throw 'Terraform init failed or was ambiguous; stop and contact state custodian.' }

terraform -chdir=terraform fmt -check -recursive
if ($LASTEXITCODE -ne 0) { throw 'Formatting gate failed.' }
terraform -chdir=terraform validate
if ($LASTEXITCODE -ne 0) { throw 'Validation gate failed.' }

$plan = 'deployment-<CHANGE_ID>.tfplan'
terraform -chdir=terraform plan -out=$plan
if ($LASTEXITCODE -ne 0) { throw 'Plan failed; preserve state and stop.' }
terraform -chdir=terraform show $plan
if ($LASTEXITCODE -ne 0) { throw 'Plan inspection failed; stop.' }
```

The exact backend config syntax and init migration options depend on the approved source change and branch. If Terraform says it needs migration unexpectedly, stop; do not answer interactively or guess. Plan file is sensitive: store in approved restricted artifact storage, not repository/public report/chat. Generate a sanitized summary only for broad handover.

## Stage 7 — independent plan review and apply gate

Independent reviewer inspects the exact plan artifact and its source revision. Require sign-off for:

- Account/Region/backend/key/lineage and lock strategy.
- All resource additions/updates/deletions/replacements; no unexpected delete/replace, no weakening `prevent_destroy` for DynamoDB table or queues, no bucket protection removal.
- IAM role actions/resources/trust, PassRole, EventBridge source scoping, exact Bedrock ARN, SSM ARN and queue send target.
- Lambda runtimes/handlers/timeouts/async retry-age-destination, package source hashes.
- Two different SQS queues; queue policies/encryption/retention; 8 alarms; SNS recipient; budget limit/notifications.
- Encryption/public access/log retention/SSM **path only**; no secret values in plan/output.
- Cost assumption, data classification, rollback and exact operation scope.

Reject/stop on unknown changes, wrong identity or key, wildcard permissions/public exposure, state migration ambiguity, missing alarms/budget, secret material, removal of protection, or unreviewed cost impact. Reviewer records findings/disposition against plan hash in approved change system.

**Apply requires separate explicit authorization** specifying exact plan hash, source SHA, account/Region, permitted operations, executor, window and rollback authority. If approved and still current:

```powershell
terraform -chdir=terraform apply deployment-<CHANGE_ID>.tfplan
if ($LASTEXITCODE -ne 0) { throw 'Apply failed or partially completed; stop, preserve state and follow recovery plan.' }
```

No `-auto-approve`. Do not regenerate/change the plan after approval; any source/state drift requires new plan and independent review/authorization.

## Stage 8 — immediate post-apply checks

Only authorized operator. Record sanitized outputs/resource metadata, never generic output if it could reveal sensitive values. Verify target account/Region and approved identifiers; Lambda config/runtime/handler/package hashes; roles/resource policies; DynamoDB encryption/TTL; each SQS queue attributes; EventBridge rule/target/permission; all eight alarm definitions/actions; SNS subscription is `Confirmed`; budget and notifications. Then follow [07](07-acceptance-testing.md) and [10](10-evidence-and-handover.md). Do not trigger Demo Lambda until live test approval is separately recorded.

## Runtime caveat

Lambda HCL uses Python 3.12 and `handler.handler`. The Orchestrator source imports `boto3`/`botocore` from the Lambda managed runtime rather than vendoring them into the Python-only package. The actual managed SDK versions and behavior are not verified by a ZIP/hash or local test; verify only after authorized deployment and keep SDK/runtime compatibility as an acceptance item. A passing local suite does not prove service APIs or an AWS deployment succeeded.
