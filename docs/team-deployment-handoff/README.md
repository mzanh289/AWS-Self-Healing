# AWS Self-Healing — Team Deployment Handoff

**Purpose:** Independent, source-aligned handoff for a qualified team to prepare and execute AWS deployment only after the organization’s authorized owners approve each gate. This folder is operational documentation, not a deployment authorization.

> [!CAUTION]
> **Current state is not deployment-ready.** The repository’s application and bootstrap Terraform roots have no remote backend stanza. The existence/ownership of any local or remote state and managed AWS resources is unknown. If a state custodian cannot positively resolve provenance, **STOP all Terraform initialization, migration, plan, and deployment**. Never use a new empty state key to work around uncertainty.
>
> This agent did not run cloud commands, read Terraform state, use credentials, contact AWS/GitHub/Bedrock, or publish the workshop. The live state is `NOT VERIFIED`.

## Start here — read in order

1. [01 — Project overview](01-project-overview.md): what the system does, architecture/resources, operational boundaries, and verified vs unverified facts.
2. [02 — Roles and approvals](02-roles-and-approvals.md): role-based responsibilities, current owner decision status, evidence rules, and hard gates.
3. [03 — Preflight checklist](03-preflight-checklist.md): local/source preparation and requirements to close before any cloud operation.
4. [04 — Terraform state and backend](04-terraform-state-and-backend.md): state provenance STOP rule, conditional migrate/new-key path, S3 backend design, bootstrap and recovery procedure.
5. [05 — Configuration and IAM](05-configuration-and-iam.md): variables, runtime/deployer/bootstrap identity separation, GitHub permissions, SSM secrets and least-privilege review.
6. [06 — Build and deployment runbook](06-build-and-deployment-runbook.md): approved package build, artifact provenance, state/backend gating, plan review and separately authorized apply.
7. [07 — Acceptance testing](07-acceptance-testing.md): 22 test cases with preconditions, execution guidance, pass/fail and evidence. All live tests are currently `PLANNED`.
8. [08 — Recovery and rollback](08-recovery-and-rollback.md): dual-queue reconciliation, leases, ambiguous GitHub effects, backend/state incidents, stop and rollback paths.
9. [09 — Cost and cleanup](09-cost-and-cleanup.md): cost drivers, budget limitations, lab expiry, protected resources and decommission gates.
10. [10 — Evidence and handover](10-evidence-and-handover.md): evidence register, custody/review workflow, completion criteria and operational ownership handoff.

## Current repository baseline (verified by local inspection)

- Branch `main`; HEAD `57acd8772f0a5e8e670f81998013bfe99c3002aa`.
- Worktree is substantially modified and contains many untracked files from prior phases. No staged changes were present at inspection. Existing work must be reviewed and preserved; do not treat the dirty tree as a clean release revision.
- Ignored Lambda ZIP artifacts exist under `terraform/.builds/` including root, Phase K and Phase L paths. Their contents were not inspected or modified during this handoff. The packaging builder refuses to overwrite existing files by default.
- Application root: `terraform/`; separate bootstrap root: `terraform/bootstrap/`. Both declare Terraform `>=1.10.0`; application providers are AWS `~>5.0` and Archive `~>2.4`; bootstrap AWS `~>5.0`. Both have lock files. Neither root currently contains a backend stanza; both default to local state.
- Source declares Python `3.12` Lambdas (`handler.handler`); the Orchestrator package is built from `lambda/orchestrator/`, Demo from `lambda/demo/`.
- Latest recorded offline suite at Phase M/O: 225 tests passed across 19 modules. Application Terraform `fmt -check -recursive` and `validate` passed; bootstrap format check passed only. These are local/static results, not AWS integration proof.
- No AWS stack, effective IAM, state lineage/provenance, actual cost, account/Region, SNS delivery, Bedrock entitlement, GitHub token/repository authorization, Lambda managed runtime behavior, or live acceptance result is verified.

## What can be done now without cloud access

- Read and review this handoff and linked source/docs.
- Assign/confirm people through the organization’s approved process; owners can fill decision records in restricted change/evidence systems without returning to the prior project requester.
- Obtain FCAJ official source/template materials and conduct offline bilingual editorial review independently of AWS work.
- Review current source and lock files offline; run local Python tests and Terraform format/validate checks only where allowed by team policy.
- Prepare a clean, access-controlled checkout of the exact source revision intended for release—but do not discard, reset or overwrite this existing worktree.

## What is gated

Any access to AWS, SSM secret provisioning, backend bootstrap, state discovery/migration, Terraform `init`/`plan`/`apply`, GitHub writes, Bedrock calls, live event triggering, DLQ `ReceiveMessage`/redrive, cleanup, or publication requires the corresponding named owner approval, authorized identity, change/incident record, and explicit action scope. A review of a saved plan and a separate approval to apply are distinct gates.

## Related source-of-truth references

These existing project files remain authoritative technical references; this handoff summarizes them and links them rather than replacing them:

- [Phase M/O completion report](../reports/phase-m-o-completion-report.md)
- [Phase M acceptance matrix](../planning/phase-m-deployment-acceptance-matrix.md)
- [Owner decision register](../planning/phase-h-owner-decisions.md)
- [State backend design](../planning/terraform-state-backend.md)
- [Controlled deployment runbook](../runbooks/aws-deployment-runbook.md)
- [Post-deployment verification runbook](../runbooks/aws-post-deployment-verification.md)
- [Failure recovery runbooks](../runbooks/failure-recovery-runbooks.md)
- [Cost model](../cost-estimation.md)
- [Security guide](../security.md)
- [Workshop local preview](../../workshop/site/index.html) — local preview only, not FCAJ template/published site.

## Current independent track disposition

- **AWS deployment:** `BLOCKED` by owner approvals, state provenance/backend decision, independent review and separate execution authorization. Live state is `NOT VERIFIED`.
- **FCAJ workshop:** `BLOCKED` by unavailable official requirements/template/revision/license/build/hosting instructions and submission date. The local preview is not an FCAJ-compliant deliverable.
- FCAJ readiness does not inherently block offline AWS preparation. Conversely, AWS readiness does not satisfy FCAJ publication requirements.
