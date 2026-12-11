# State Bucket Bootstrap — Separate Terraform Root

**Status:** Configuration prepared only. No AWS resources have been created and no Terraform command has been run from this directory.

This root creates the durable storage location for the project Terraform state. It is separate from `terraform/` so the first creation does not depend on a remote backend that does not exist yet. It deliberately uses **local bootstrap state during initial creation**. Protect that local state and later migrate it only with owner approval; see [state backend design and migration guide](../../docs/planning/terraform-state-backend.md).

## Resources and safeguards

- One S3 bucket in the owner-selected Region; globally unique bucket name is owner supplied.
- Versioning enabled; no automatic noncurrent-version expiration is configured.
- SSE-S3 (`AES256`), all four S3 Block Public Access settings enabled, bucket-owner-enforced object ownership, and an HTTPS-only bucket policy.
- `force_destroy = false` and `lifecycle.prevent_destroy = true` on the bucket.
- No application resources, IAM role/user/key, DynamoDB lock table, account values, or secrets.

Native S3 state locking is a Terraform backend behavior (`use_lockfile = true`), not a bucket resource; it requires Terraform 1.10+. Bucket IAM permissions and role trust are not provisioned here; an account administrator must separately approve least-privilege bootstrap and deployment identities.

## Execution boundary

No command below is authorized by this repository change. Do not run `init`, `plan` or `apply` until account, Region, bucket name, bootstrap identity, budget, state backup, and a change window have explicit approval. Initial `init` must explicitly disable backend initialization because the bucket does not exist yet. Do not use `-auto-approve`.

After approval, the operator may use a protected local workspace and a reviewed plan. Keep `terraform.tfvars`, local state and plan artifacts out of Git and public reports. Use an approved encrypted storage location for local bootstrap state. After the bucket is verified, migrating the bootstrap state to its own S3 key is a separate authorized state operation, not an automatic step.

See the central [End-to-End Completion Tracker](../../docs/planning/end-to-end-completion-tracker.md) for owner approvals and current phase status.
