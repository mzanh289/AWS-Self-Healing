# 04 — Terraform state and backend procedure

> [!CAUTION]
> **State provenance is unknown. If the state custodian cannot identify the authoritative state and managed-resource owner, STOP. Do not run Terraform `init`, plan, apply, migrate, import, destroy, inspect state body, or create an empty key. Never infer state absence from Git ignore or a missing file in this checkout.**

## What source establishes — and does not establish

| Fact | Source-backed result |
|---|---|
| Application root | `terraform/` has no `backend` block; absent a reviewed backend change it defaults to the local backend. |
| Bootstrap root | `terraform/bootstrap/` is separate and has no `backend` block; initial bootstrap therefore uses local state. |
| Terraform floor | Both roots declare `required_version = ">= 1.10.0"`; application S3 backend locking can use native `use_lockfile = true` under this floor. |
| Proposed bucket | Bootstrap HCL declares a single S3 bucket with versioning, SSE-S3/AES256, all Block Public Access flags, BucketOwnerEnforced ownership, TLS-only bucket policy, `force_destroy = false`, `prevent_destroy = true`. |
| IAM roles/keys | Bootstrap HCL does not create IAM roles/users/keys or backend configuration. Operators/permissions must be approved and provisioned separately. |
| Unknown | Whether any local or remote state exists; lineage/serial; existing AWS resources; state custodian; whether state contains a legacy PAT; object versions, locks and authoritative key. No state was inspected. |

## Target design (requires owner approval)

- Private owner-selected S3 bucket in an approved account/Region.
- Versioning enabled; no automatic noncurrent-version expiration until retention is approved.
- SSE-S3 baseline; use CMK only if policy requires and key policy/permissions/recovery are reviewed.
- All four Block Public Access settings; BucketOwnerEnforced; deny insecure transport.
- `force_destroy = false`, `prevent_destroy = true` retained.
- Native S3 lockfile: `use_lockfile = true`, Terraform `>=1.10.0`.
- Separate keys/workspaces for bootstrap and application, e.g. `bootstrap/terraform.tfstate` and `aws-self-healing/<APPROVED_ENV>/terraform.tfstate` only after owner confirms names.
- Bootstrap operator is separate from routine app deployer. Application deploy role may read/write only its exact state and `.tflock` object as required; it must not modify bucket controls or delete the bucket.
- Do not embed backend credentials or secrets in configuration/CLI. Use the organization’s approved identity chain.

## State decision tree

1. Appoint the Terraform state custodian (STATE-01). Stop concurrent Terraform operators.
2. Custodian checks approved CI/team inventories and approved state metadata/provenance procedure. The handoff team must not print or copy raw state.
3. Apply exactly one branch:
   - **Matching authoritative state found:** preserve an encrypted access-controlled backup; confirm lineage/serial and resource ownership through approved sanitized metadata. Owner and independent approver authorize migration of that exact state to exact key with rollback and interruption procedure. Do not select an empty key.
   - **Custodian attests no state and no already-managed project resources:** owner records a new-empty-key decision and exact backend key, explicitly confirming no other state/resource owner. Use an approved reviewed initialization procedure for the empty key; do not force-copy/migrate.
   - **Unknown, conflict, or possible secret-bearing historical state:** **STOP** all init/migration/deployment. Resolve ownership; if secret exposure possible, use security incident/rotation process. Never “test” by initializing a fresh key or applying to see what happens.
4. Record the decision, provenance reference, backup confirmation, operators and approver in the restricted change system. Do not record raw state, backend credentials or secret values.

## Bootstrap lifecycle (future, separately authorized)

Bootstrap runs before app backend adoption and has its own local state. It is a distinct cloud change and cannot be implicitly authorized by an app deployment approval.

1. Close GOV-01/COST-01/STATE-01/MAINT-01; approve exact bucket name/account/Region, bootstrap identity, IAM policy, backup location, window and cost cap.
2. Use a protected clean revision/workspace. Prepare `terraform/bootstrap/bootstrap.tfvars` (ignored by Git) with only `aws_region` and `state_bucket_name`. Do not put credentials there.
3. Only after a bootstrap execution approval, initialize provider-only metadata with backend disabled. This command still may download provider packages and writes local `.terraform` metadata; it is not an AWS resource creation command:

   ```powershell
   terraform -chdir=terraform/bootstrap init -backend=false
   terraform -chdir=terraform/bootstrap fmt -check -recursive
   terraform -chdir=terraform/bootstrap validate
   ```

4. Create a saved bootstrap plan and have independent approver inspect exact bucket name, account/Region, encryption, versioning, public access, ownership, TLS policy, lifecycle guards, provider actions and IAM. Save artifacts only in restricted location.

   ```powershell
   terraform -chdir=terraform/bootstrap plan -var-file=bootstrap.tfvars -out=bootstrap.tfplan
   terraform -chdir=terraform/bootstrap show bootstrap.tfplan
   ```

5. Apply only the exact reviewed plan after a separate explicit bootstrap apply authorization:

   ```powershell
   terraform -chdir=terraform/bootstrap apply bootstrap.tfplan
   ```

6. Verify bucket controls through the approved operator workflow. Do not put state object bodies in evidence. Confirm the bootstrap local-state backup is protected.
7. Migrating bootstrap state to its own S3 key is a **separate explicit state migration**, after bucket verification, backup and owner approval. The bucket’s existence does not imply migration is safe or complete.

Commands above are gated examples, not permission to run them. The current handoff did not execute any of them.

## Application backend adoption / migration

This requires a separate reviewed source/configuration change adding a partial backend declaration in the app root, conceptually:

```hcl
terraform {
  backend "s3" {}
}
```

The bucket, key, Region and native lockfile are supplied by the reviewed backend configuration, not hard-coded from guesses. Backend block is not currently present.

Before the first app `init`:

- State custodian has selected and documented matching-state migration or attested-empty-key branch.
- Bootstrap bucket controls are verified; exact app key is owner-approved and not assumed empty.
- Backup exists and recovery procedure is approved if migrating.
- State and lock IAM are least-privilege and reviewed; app deploy identity cannot change bucket protections/delete bucket.
- Everyone stops concurrent Terraform operations; exact source revision/backend diff passes independent review.

After a separate explicit init/migration authorization, operator uses only the exact reviewed account/Region/bucket/key config. Do not reuse `-migrate-state`, `-reconfigure`, `-force-copy`, `-lock=false` or alternative keys without a written branch-specific procedure. If Terraform proposes ambiguous migration or reports mismatch, stop and preserve all copies/versions; do not retry with another key. Never run a plan/apply concurrently with migration.

## Lock and backend incident handling

- **Lock held:** stop; identify owner/run from approved change records and wait. Never delete a `.tflock`, use `-lock=false`, or start a second operation.
- **Potential stale lock:** only named state custodian proves owner operation is terminated; incident owner and independent approver authorize supported Terraform `force-unlock` for the exact lock ID, with second-person check. This mutates coordination state; not a routine fix.
- **Backend unreachable or state missing/corrupt:** stop all Terraform users; preserve local copy, remote versions and locks; custodian identifies authoritative lineage with secret-safe metadata. No new key, force-copy, reinit or restore until state owner/approver approves exact recovery.
- **Restore:** preserve current object version first, restore an approved known-good version through reviewed incident procedure; record version IDs and sanitized lineage/serial only. Validate ownership before any refresh/plan.
- **Protect lifecycle:** keep bucket `prevent_destroy` and `force_destroy=false`; do not expire versions or remove protections for convenience.

## STOP conditions

Unknown provenance/lineage, conflicting state owners, possible legacy PAT in state, missing backup, unexpected resource inventory, unknown lock owner, wrong identity/Region/key, uncertain migration result, or plan proposing replacement/deletion of bucket/state/coordination table/queues. Escalate to state custodian and infrastructure/security owner; do not ask for raw state in chat.
