# AWS Self-Healing — Final R2 Closure Review

> [!WARNING]
> **Historical snapshot — superseded by [`offline-finalization-report.md`](offline-finalization-report.md).** This report's package hashes and implementation status describe an earlier worktree snapshot. Do not use its ZIP hash, test counts, or status as current release evidence; consult the superseding report and current `terraform/.builds` artifacts.

**Status:** Final offline evidence record — R2 closure not recommended  
**Mode:** Offline implementation and verification only. No AWS, Bedrock, or GitHub service calls; no deployment or project Terraform plan/apply/destroy.

## Executive status

This review supersedes the prior post-R2 remediation snapshot for current implementation status. A DynamoDB-backed, per-incident conditional lease has been added to serialize Lambda invocations for the same deterministic incident ID. The Lambda entrypoint now requires the coordination table configuration and fails closed when adapter initialization/acquisition/ownership checks fail. Lease checks are performed before branch, commit, and PR writes.

The lease provides **at most one valid lease owner per incident during the configured lease interval**, not exactly-once cross-service execution. Lease duration is configured to the Lambda timeout plus 60 seconds; expired leases can be reclaimed, and DynamoDB TTL is cleanup only. Different incident IDs use independent partition keys. GitHub APIs do not participate in a transaction with DynamoDB, so external repository actors, clock/runtime assumptions, delayed GitHub visibility after an applied-but-timed-out request, and ambiguous state after process termination remain residual risks. A closed/merged PR found during the serialized workflow is not reopened or replaced; an external actor can still change PR lifecycle between GitHub reads and writes.

**Current determination: R2 closure is not recommended.** Offline implementation and checks passed, but F-07 retains a GitHub final-read/create race, and the lease's production DynamoDB behavior/IAM and clock-skew assumptions are not live-verified. Independent review agrees that F-04 is supported by offline adapter/control-flow tests but not proven against deployed DynamoDB; F-07 remains partial. R1-1 remains pending maintainer review; R1-5 remains pending owner risk disposition. AWS deployment readiness is **NOT READY** and no risk is accepted by this report.

## F-01–F-11 disposition

| Finding | Current disposition | Evidence / residual |
|---|---|---|
| F-01 | Mitigated offline; revalidate | Patch validator rejects unsafe template markers per prior remediation. |
| F-02 | Partially mitigated | Heuristic redaction and fail-closed checks exist; not a proof of complete secret detection. |
| F-03 | Mitigated offline; revalidate | Model-controlled PR content is rendered inert per prior remediation. |
| F-04 | Offline mitigation implemented and tested; service-level verification pending | Conditional per-incident lease, stale-owner checks, same-incident contention test, expiry/reclaim, different-incident independence, and pipeline serialization test. Local-clock/timeout assumptions and real DynamoDB/IAM remain unverified; no exactly-once guarantee. |
| F-05 | Mitigated offline; revalidate | Branch provenance and content validation per prior remediation. |
| F-06 | Mitigated offline; revalidate | Timestamp validation/canonicalization per prior remediation. |
| F-07 | Partially mitigated | Serialized handlers and pre-create closed-PR checks reduce the race; GitHub has no atomic query-and-create/lifecycle transaction. External lifecycle races remain. |
| F-08 | Offline package evidence refreshed | Terraform Archive Provider 2.8.1 built the current Orchestrator source in a disposable archive-only workspace. ZIP SHA-256 `b93b9c1d46039ade554f7befdf12f11a3430ab0dfd3e107016a037917e2fc18c`, 32,947 bytes, 13 Python modules including `coordination.py`; provider output hash matched; CRC, compile, and exclusion checks passed. Workspace was removed. |
| F-09 | Mitigated offline; revalidate | Timeout/partial side-effect recovery fakes from prior remediation; ambiguous GitHub writes still require reconciliation. |
| F-10 | Reconciled offline | Shared contract, security, troubleshooting and remediation plan document the DynamoDB lease, limits, and owner/deployment boundaries. Historical reports remain unchanged. |
| F-11 | Mitigated offline; revalidate | UTF-8 byte prompt bound and response limits per prior remediation. |

## Coordination design and limits

- Store: one on-demand DynamoDB table, partitioned by `incident_id`; TTL attribute `expires_at`; server-side encryption enabled.
- IAM: exact table ARN with only `GetItem`, `PutItem`, and `DeleteItem` for Orchestrator lease handling.
- Atomic acquire: conditional put if no row exists or stored `lease_until` is strictly earlier than current epoch time. A conditional collision returns `in_progress`; other store errors fail closed.
- Stale ownership: consistent read checks owner token and lease timestamp before the pipeline and before external write stages. Release is conditional on owner and lease timestamp.
- Recovery: lease expiry allows a future invocation to reclaim after a crash; GitHub state is checked before new PR work. TTL deletion is asynchronous and is not relied upon for correctness.
- Not guaranteed: exactly-once across DynamoDB and GitHub; atomic exclusion against human/external GitHub actors; recovery certainty if GitHub applied a create request but its result was lost and subsequent reads are stale; live AWS semantics, IAM effectiveness, billing, encryption configuration, or operational alarms.

## Verification evidence

| Check | Result |
|---|---|
| Full Python suite | **171 passed** (Python 3.12.10, pytest 9.2.0), including lease concurrency/reclaim/stale-owner, serialized pipeline control flow, coordination Terraform/IAM contract, and existing F-01–F-11 regressions. |
| Python compilation | `compileall -q lambda tests` — PASS |
| Terraform format | `terraform -chdir=terraform fmt -check -recursive` — PASS |
| Terraform init | `terraform -chdir=terraform init -backend=false -lockfile=readonly` — PASS; providers reused from lockfile |
| Terraform validation | `terraform -chdir=terraform validate` — PASS |
| Diff whitespace | `git diff --check` — PASS; only existing LF/CRLF warnings |
| Current-source Terraform package | Isolated Archive-only config; graph contained no AWS provider/resource; plan/apply reported 0 resources changed; ZIP hash and Terraform output matched; CRC, source compilation, and exclusions passed; disposable workspace removed. |
| Independent read-only review | Confirmed Terraform/IAM/config wiring; identified no static P1 implementation defect. Flagged local-clock assumption, expiry boundary behavior (now tested), exact lease-timestamp release condition (now tested), release-error masking (now handled/logged), and residual F-07 external GitHub race. |

## Remaining closure/deployment gates

1. F-07 remains partial: the final GitHub closed-PR read and PR create are not an atomic API operation; external actors and service-level races cannot be ruled out offline.
2. Verify effective DynamoDB semantics, IAM, clock/lease assumptions, and runtime behavior only in a separately authorized deployment/integration activity.
3. Separate maintainer/owner decisions for R1-1/R1-5 remain pending and are not inferred here.

No AWS deployment, live API check, risk acceptance, commit, or push was performed.
