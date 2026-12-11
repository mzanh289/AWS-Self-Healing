# 03 — Preflight checklist

Use this checklist before requesting authorization. Filling it in is preparation, not approval. The current working tree is dirty, ignored ZIPs exist, and state provenance is unresolved; first build an approved release revision without damaging this worktree.

## A. Handoff and source integrity (offline)

- [ ] Incoming executor has read [01](01-project-overview.md), [02](02-roles-and-approvals.md), state/backend guide [04](04-terraform-state-and-backend.md), deployment runbook [06](06-build-and-deployment-runbook.md) and recovery [08](08-recovery-and-rollback.md).
- [ ] Owner has selected the precise source revision/branch for the change. Record commit SHA and any authorized patch set; do not use an unreviewed dirty workspace as release source.
- [ ] Preserve existing modified, untracked and ignored files. Do not reset/clean/stash/checkout over this worktree. Use an approved fresh clone/worktree only after identifying its source and protecting any local state.
- [ ] Independent maintainer records MAINT-01 review of `.terraform.lock.hcl` files, provider checksums/selections, Terraform constraints, package source, IAM-to-API mapping and runtime contract.
- [ ] Review package artifact locations. If the target ZIP already exists, stop rather than use `--force`; use an approved fresh workspace or have the artifact owner resolve provenance.
- [ ] Confirm fixtures and live-test data are synthetic. If any other data class is proposed, stop until security/data owner approves it.

Offline checks that do not initialize Terraform or contact AWS (run only in an approved local environment):

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
```

The bootstrap root has not been initialized/validated in the current baseline. Do not add `terraform init` or `plan` to this offline checklist. `terraform validate` passed for the app root previously on the inspected workspace; a fresh checkout may lack downloaded provider plugins, so `validate` can stop for missing initialization. Do not silently initialize either root to make the check pass. If independent maintainer authorizes provider-only offline preparation, the exact backend-disabled initialization procedure must be separately documented and must not access/alter remote state; do not initialize the application backend before STATE-01 closure.

## B. Decisions and people (all before any AWS operation)

- [ ] GOV-01 closed: approved account/environment, Region, named executor, separate plan approver, scoped window, incident contact, stop authority, rollback authority.
- [ ] COST-01 closed: positive monthly budget and usage assumptions, Bedrock/test cap, lab lifetime/end date and billing responder. A Budget is not a cap.
- [ ] STATE-01 closed: named state custodian attests state/resource provenance using sanctioned secret-safe process; exact migrate vs new-key decision; backend bucket/account/Region/keys/IAM/encryption/versioning/retention/backup/restore plan.
- [ ] RISK-01 closed for intended scope: explicit dispositions for every unresolved reliability, data, human-review, recovery and lifecycle risk.
- [ ] GH-01 closed: isolated repository/base branch, exact minimum endpoint permission set approved by repository owner, credential custodian and expiry/rotation/revocation process, protected base and human reviewer, ambiguous-PR recovery owner.
- [ ] BR-01 closed: exact direct model ID/Region, entitlement/quota, evidence class/residency, token/request/latency bounds and stop procedure approved.
- [ ] MAINT-01 independent review recorded for exact revision. `READY_FOR_REVIEW` is not approval.
- [ ] Incident/change record identifies allowed operations and prohibits out-of-scope changes; separate authorization exists for bootstrap/state migration, application plan, apply and live test as applicable.

## C. Required toolchain and operator workspace

Record versions and provenance; do not copy credentials into this document.

| Tool / input | Requirement | Current fact / action |
|---|---|---|
| Terraform CLI | `>=1.10.0` in both roots (native S3 lockfile support); use the owner-pinned version. | Constraints source-verified; exact operator version for deployment unknown. |
| Terraform providers | App AWS `~>5.0`, Archive `~>2.4`; bootstrap AWS `~>5.0`. | Both lock files select AWS `5.100.0` and Archive `2.8.1`; bootstrap does not require Archive though its lock includes it. Independent reviewer assesses exact version/checksum/provenance; do not refresh silently. |
| Python | Python 3.12 target/runtime; repository venv for offline tests. | Existing local venv was used for prior offline tests; clean executor environment must verify its own version. |
| AWS CLI | v2, approved identity flow only after approval. | No AWS identity/account was checked. |
| Git | Organization-approved client and repository permissions. | No remote operations performed for this handoff. |
| Test data | Synthetic alarm/log/repository fixtures unless a different class is formally approved. | Fixture-driven offline behavior exists. |
| Evidence store | Restricted organizational change/evidence system; no raw plans/state/secrets in repo. | Destination to be supplied by organization; none inferred. |

## D. Hold point before state/backend work

**STOP** unless State custodian supplies an attestation that resolves (without exposing state body):

- Which application/bootstrap states and already-managed resources exist, their custodian and authoritative lineage/key.
- Whether a historical state may contain a secret/PAT; if so, invoke the organization’s secret incident/rotation path before migration.
- Whether migration or confirmed empty-key adoption is correct; name exact destination account/Region/bucket/key and backup/recovery plan.

An ignored or absent state file in Git is not proof state is absent. Never place state in this repository, chat, or evidence package.

## E. Hold point before any live trigger or spend

- [ ] Approved account and Region confirmed through the operator’s sanctioned identity workflow; do not share credentials in chat.
- [ ] Cost owner has set the positive budget and responder; owner understands charges may post after use and Budget alerts do not stop services.
- [ ] SSM token provisioned out-of-band under approved secret procedure, but only after exact repo and permission approval. Never print/decrypt it for evidence.
- [ ] Branch protection/review policy active and repo owner/recovery contact on call.
- [ ] Exact direct model/Region/data class is permitted and quotas/stop caps are approved.
- [ ] Named stop authority can contain the exact EventBridge source via approved procedure.
- [ ] SNS email subscription recipient is owner-approved and available to confirm.
- [ ] Rollback and evidence preservation are ready; no destructive fallback depends on removing `prevent_destroy`.

## F. Separate workshop preflight

- [ ] FCAJ contact supplies official full requirements, required template URL/revision/license/build/hosting, attachment limits and official submission/stamp date.
- [ ] Human bilingual editorial reviewer is assigned.
- [ ] Current local preview is treated as template-independent and unpublished; it does not block independent offline AWS preparation but blocks any FCAJ compliance claim/publication.

## Stop immediately if

Account/Region, state provenance, change authority, cost limit, data policy, repo owner, model route, rollback authority, provider provenance or source revision is unknown; if a secret/PII exposure is suspected; or if a generated plan proposes unreviewed replacement/deletion, public exposure, broadened IAM or removal of protected resources.

