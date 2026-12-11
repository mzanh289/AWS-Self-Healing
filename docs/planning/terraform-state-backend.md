# Terraform State Backend — Design and Controlled Bootstrap

**Status:** `DESIGN IMPLEMENTED / AWS NOT VERIFIED / NOT APPROVED FOR EXECUTION`  
**Scope:** Remote state design for the Self-Healing stack. No AWS account, bucket, state, credential or AWS API was accessed. No Terraform initialization, plan or apply was run for this design.

## Recommendation

Use one private, versioned S3 bucket in the approved deployment Region with Terraform's native S3 lockfile (`use_lockfile = true`). This keeps state and the lock object in one managed service and avoids a separate DynamoDB lock table. Require Terraform **1.10 or newer** when this backend is adopted. SSE-S3, bucket-owner-enforced ownership, all S3 Block Public Access flags, HTTPS-only bucket policy, versioning, and `prevent_destroy` on the bucket are included in the bootstrap configuration at [`../../terraform/bootstrap/`](../../terraform/bootstrap/).

Keep the bootstrap root separate from the application root. It has **no remote backend during initial creation**; its local state is an explicitly protected bootstrap artifact. After the bucket exists and owner approval is granted, migrate bootstrap state to a separate key within the same bucket. This avoids circular dependency (the bucket cannot be used as backend before it exists) and leaves an audited recovery path. Project state uses a different key.

> [!WARNING]
> This repository intentionally does not enable the S3 backend in `terraform/`: the bucket name, account, Region, state history and migration approval are not supplied. Do not copy a backend example, migrate state, bootstrap the bucket, or run `terraform init`, `plan`, `apply` or `destroy` against either root until the owner approves the target and exact state procedure.

## Architecture and object layout

```text
Approved AWS account / one approved Region
└── private versioned S3 bucket (bootstrap module; prevent_destroy)
    ├── bootstrap/terraform.tfstate          # optional migrated bootstrap state
    ├── bootstrap/terraform.tfstate.tflock   # native lock, transient
    ├── aws-self-healing/<environment>/terraform.tfstate
    └── aws-self-healing/<environment>/terraform.tfstate.tflock
```

The actual environment name, bucket name, key, Region and account are owner-supplied. The layout above is a proposal only; no production environment or account is inferred.

## Controls

- **Durability:** S3 versioning preserves prior state object versions. Do not set lifecycle expiration for noncurrent state versions until the owner sets retention and recovery requirements. S3 durability is not a substitute for a documented restore test.
- **Locking:** Terraform S3 backend native lockfile, `use_lockfile = true`; concurrent operations must fail to acquire the lock. No DynamoDB lock resource is required by this design.
- **Confidentiality:** SSE-S3 at rest, public access block, bucket owner enforced, HTTPS-only bucket policy, and a dedicated deployment role with access to only the necessary state key and `.tflock` key. Never publish state, plans, backend credentials or state backup.
- **Recovery:** keep a protected, versioned S3 history; document owner-authorized recovery from a known-good version. Recover by creating a reviewed version/object restore, preserving the previous current version first. Do not manually delete lock files to bypass an active operation.
- **Bootstrap state:** initial bootstrap uses local state in an encrypted, access-controlled operator workspace outside the repo. Do not commit or copy it to an unprotected location. Once bucket creation is approved and verified, migrate this state to `bootstrap/terraform.tfstate` with the same S3 backend; preserve a protected pre-migration backup until restore is proven.
- **Cost:** one versioned S3 bucket is expected to be low cost for small state objects, but the actual price depends on Region, request volume, retention and account pricing. Estimate via the AWS Pricing Calculator after Region selection. Do not claim zero cost.
- **IAM:** separate bootstrap permissions (bucket configuration and policy operations) from normal deployment permissions. The application deploy role should not be able to change bucket public-access/encryption/versioning or destroy the backend. Exact permissions and role trust depend on the account and must be reviewed by its administrator.

## Bootstrap procedure (future, approval required)

The Terraform configuration is prepared under `terraform/bootstrap/`; it has not been initialized or executed.

1. Obtain written approval for account, Region, globally unique bucket name, bucket ownership, bootstrap principal, cost, encryption standard, retention, and the bootstrap state location.
2. Verify the selected identity and region using an approved operator session. Do not print credentials. Set `region` and `state_bucket_name` through a protected `*.tfvars` file (ignored by Git); neither is a secret, but account configuration should remain controlled.
3. Review the bootstrap HCL and its plan. Use a protected checkout and encrypted local state storage. The bootstrap configuration uses local state initially and includes `prevent_destroy`; do not use `-target` or `-auto-approve`.
4. Only after separate authorization, initialize **this backend-less bootstrap root** with backend explicitly disabled, validate, review the full plan, and apply interactively. These commands are instructions, not executed by this task:

   ```powershell
   terraform -chdir=terraform/bootstrap init -backend=false -lockfile=readonly
   terraform -chdir=terraform/bootstrap fmt -check -recursive
   terraform -chdir=terraform/bootstrap validate
   terraform -chdir=terraform/bootstrap plan -out=bootstrap.tfplan
   terraform -chdir=terraform/bootstrap show bootstrap.tfplan
   # Apply only after the approved plan has a separate change authorization.
   terraform -chdir=terraform/bootstrap apply bootstrap.tfplan
   ```

   `plan`/`apply` contact AWS and are **not authorized by this guide**. `init -backend=false` prevents remote backend initialization but may need the provider already available locally; no initialization was run here.
5. Read back bucket controls with approved, read-only verification; confirm region, versioning, SSE-S3, public access block, ownership controls, TLS deny, and `prevent_destroy`. Never place state output in a public report.
6. Before migrating the bootstrap root state, back up its local state in approved encrypted storage and obtain explicit state-migration approval. Add an S3 backend block to the bootstrap root and run an approved `terraform init -migrate-state` using the bootstrap key. This writes state to AWS; it is not done here. Retain the original backup and validate the migrated root read-only.
7. Only after backend and state migration are reviewed, configure the application root with its separate key and native lockfile. Verify the root Terraform minimum remains `>= 1.10.0`, add the S3 backend stanza in a reviewed change, and migrate any existing local project state **only after inspecting its provenance and checking for historical SSM secret state without displaying it**. Preserve an encrypted pre-migration backup and obtain explicit approval before any migration.
8. Use backend initialization without migration only when the owner confirms the state key is empty and no prior state must be imported. Never silently initialize a new empty key over a stack managed elsewhere.
9. Verify lock contention with two approved, non-mutating read-only operations or a reviewed test environment; verify state recovery only in an isolated approved test. Do not hold/destroy real resources to test locking.

## Migration and rollback

- **No state was read or migrated.** Current checkout has no tracked backend stanza; ignored local state may exist and was not inspected.
- Before migration, record state lineage/serial and source state path using an approved secret-safe process; do not display resource attributes or serialize state in logs.
- `terraform init -migrate-state` is an AWS write even though it does not create/delete application resources. It must have explicit owner authorization and a saved, encrypted local backup.
- Validate that the destination key contains the expected stack state and that a read-only refresh/plan is separately approved before any apply. A plan can contact AWS and is outside this implementation task.
- Rollback: stop all Terraform operators; preserve both local and all S3 versions; restore the approved known-good object version only under incident/change approval; reconfigure backend deliberately; verify state lineage/serial. Never use `-force-copy`, manually remove locks, or delete the state bucket to recover.
- If a state version includes a secret (including any historical Terraform-managed SSM SecureString), treat it as secret-bearing and follow the credential rotation/incident process; S3 versioning preserves old versions until retention/cleanup is explicitly handled.

## Approval checklist

- [ ] AWS account/Region and state bucket name approved.
- [ ] Bootstrap operator and separate deployment role approved; least-privilege policy reviewed.
- [ ] Encryption standard (SSE-S3 recommended for simple low-cost baseline; CMK only by explicit security requirement) approved.
- [ ] State retention, backup, recovery and restore test approved.
- [ ] Bootstrap local state storage and later migration approved.
- [ ] Existing local/legacy state provenance and potential secret contents reviewed without exposing values.
- [ ] Terraform >=1.10.0 accepted for native S3 lockfile support.
- [ ] Backend bootstrap plan and any migration plan independently reviewed and separately authorized.

All checklist items remain `PENDING OWNER APPROVAL` or `NOT VERIFIED` until evidence is recorded.
