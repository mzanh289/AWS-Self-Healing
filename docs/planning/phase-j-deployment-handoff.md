# Phase J — Approved Deployment and Live Validation Handoff

**Status:** `BLOCKED — OWNER APPROVALS / FCAJ INPUTS OPEN`; no deployment is authorized or performed.  
**Inputs:** [`Phase I approval checklist`](phase-i-approved-deployment-checklist.md), [`Phase H owner decision register`](phase-h-owner-decisions.md), [`Terraform gate review`](../reports/phase-i-terraform-deployment-gate-review.md), [`state backend design`](terraform-state-backend.md).

> [!CAUTION]
> Do not run Terraform init/plan/apply/destroy, inspect/migrate state, provision resources, call AWS/GitHub/Bedrock, enter token values into files, or remove `prevent_destroy` under this handoff. Each future action requires explicit owner authorization for its exact scope and time window.

## 1. Entry gates (all required)

| Gate | Status now | Required proof before Phase J |
|---|---|---|
| Target/authority | **PENDING** | Account, Region, deployment operator, independent approver, change window, incident contact, stop/rollback authority and expiry in an approved record. |
| Cost | **PENDING** | Positive budget, Bedrock usage bound, lab lifetime, alert recipient and billing-response owner; approved cost estimate. |
| Risk/maintainer | **PENDING** | R1-1 maintainer review and named-owner dispositions for all residual risks; no inferred acceptance. |
| Backend/state | **PENDING** | Approved bucket/key/roles/retention/recovery; state custodian identifies existing-state status through secret-safe approved procedure; explicit migrate vs empty-key decision and rollback. |
| GitHub | **PENDING** | Isolated test repo/base branch, fine-grained PAT permission/expiry/rotation/revocation plan, protected base branch and named reviewers; token entered only through an approved secret channel. |
| Bedrock/data | **PENDING** | Exact model ID and Region, account entitlement/quota evidence, approved data class/retention/residency and usage/latency cap. |
| Cleanup | **PENDING** | Protected table/DLQ/state retention or separate reviewed retirement plan; manual recovery and billing owners named. |
| FCAJ | **SEPARATE BLOCKER** | Full official requirements, verified template provenance/revision and stamp/submission date. This does not grant deployment approval. |

## 2. Ordered execution plan (not executed)

Every gate-changing action needs explicit authorization. If any identity/state/plan result is ambiguous, stop rather than continuing with a guessed value.

1. **Confirm account and operator.** Named operator confirms target account/Region through approved workflow; independent approver verifies the change record, role and stop/rollback contacts.
2. **Approve backend architecture.** Decide bucket name/Region, encryption, version retention, restore path, bootstrap/deploy IAM, exact state keys and cost. Keep bootstrap bucket separate from application resources and protected.
3. **Bootstrap backend (separate approved change).** Use the isolated backendless bootstrap root, reviewed full plan, protected encrypted local bootstrap state, and separate approval for apply. No `-target` or `-auto-approve` for initial creation.
4. **Verify backend controls.** Read-only authorized check for versioning, SSE, Block Public Access, owner-enforced ownership, HTTPS-only policy, `prevent_destroy`, account/Region and state-object permissions. Capture sanitized output only.
5. **Resolve state provenance.** State custodian attests whether any matching local/external stack state exists, ownership/lineage and historical sensitive state risk using approved secret-safe process. Do not inspect or publish state body.
6. **Choose path, then migrate or initialize.** If matching state exists, back it up encrypted and migrate only under explicit state-change approval. If the custodian confirms there is no managed stack, approve a new empty key and verify it is empty. If uncertain, block. Never overwrite/populate a key by assumption.
7. **Rehearse backend recovery.** Before production-state migration, owner approves an isolated synthetic state/root test for version restore and lock contention. Set test cost cap and clean up only under the same approval.
8. **Prepare application configuration.** Populate only approved non-secret `tfvars` under the protected/ignored path; provision SSM SecureString out of band. Confirm no real token is in state/plan/logs. Confirm approved model and exact IAM ARN.
9. **Generate and review plan.** Authorized operator validates the selected backend and app config, creates plan, and stores it in an approved restricted location. Independent reviewer checks account, Region, key/lineage, all resources, IAM/PassRole, Bedrock model, SSM parameter, event pattern, queue/table safeguards, SNS/Budget, replacements/deletions and cost.
10. **Approve exact plan.** The named approver authorizes that plan hash/artifact, operator, action scope and change window separately. Any change invalidates the approval and requires a new review.
11. **Apply.** Only the named operator may apply the exact approved plan in the approved window. This step is not authorized by Phase I documents alone.
12. **Verify installed configuration.** Confirm Lambda runtime/handler/env key names (not secret values), package hash, IAM intent, SNS subscription, alarms, EventBridge target, DLQ encryption, DynamoDB SSE/TTL, Bedrock route and Budget. Capture sanitized, timestamped evidence.
13. **Run controlled validation.** Use an isolated test repo and one approved alarm at a time. Follow matrix in section 3. Any unexpected resource/PR/cost or sensitive data exposure stops the test.
14. **Review rollback/cleanup disposition.** Preserve required logs/state/versions/markers/PR evidence; revoke token separately; reconcile DLQ per message; evaluate posted billing. Do not remove `prevent_destroy` without a separate reviewed retirement change and explicit approval.

## 3. Live validation matrix

All entries start `NOT STARTED`. Mark `LIVE VERIFIED` only with direct timestamped evidence from an authorized target. Fixture/fake results remain `TESTED OFFLINE`.

| ID | Test | Expected success criteria | Evidence (sanitized) | Stop/failure rule |
|---|---|---|---|---|
| J-01 | Lambda invocation | Demo produces intended `KeyError`; Orchestrator receives only expected alarm event. | Invoke/status and correlation/request IDs; redacted logs. | Stop if wrong account/function or unexpected event. |
| J-02 | CloudWatch alarm | Demo Errors metric observed and project alarm transitions to `ALARM`. | Timestamped metric/alarm history. | Stop if alarm dimensions/threshold are unexpected. |
| J-03 | EventBridge delivery | Exact rule invokes Orchestrator; event identity validated; no unintended target. | Rule/target/permission config and correlated Orchestrator stage logs. | Stop on wrong rule/target or unexpected delivery. |
| J-04 | SQS DLQ behavior | In separate approved fault injection, failed event delivery appears in encrypted DLQ; no consumer silently replays it. | Queue metadata, message count and controlled test record; no raw sensitive body in report. | Do not purge/replay; preserve message and stop for recovery owner. |
| J-05 | DynamoDB coordination | Same incident obtains conditional lease once; concurrent duplicate returns in-progress/reconciles; pending PR intent persists on ambiguity. | Sanitized outcome/timestamps and approved metadata. | Never delete/rewrite a lease/marker to make test pass. |
| J-06 | Evidence and redaction | Only bounded logs and allowlisted source reach model; approved synthetic data class; known test secrets absent. | Sanitized payload inspection or test harness evidence, no raw prompt/token. | Stop on suspected secret/PII exposure; invoke data incident process. |
| J-07 | Bedrock invocation | Exact approved direct model/Region responds under caps and schema/patch validation passes. | Model ID, status, duration/token metadata only. | Stop on unapproved route, throttling beyond limit or unexpected spend. |
| J-08 | GitHub PR creation | Expected test-repo branch/commit/diff/PR; required human reviewer; no merge/deploy. | PR URL/state and reviewed diff under repository policy. | Stop on wrong repo/base/diff or unexpected PR. |
| J-09 | Duplicate event | Repeated incident does not create an unintended duplicate branch/PR; behavior matches lease and current PR history. | Sanitized event correlation and repo result. | Fail closed; no blind retry. |
| J-10 | Retry and timeout | Bounded model retry and service/client timeouts fit approved end-to-end objective; EventBridge defaults documented. | Attempt counts, durations/status codes without content. | Stop on repeated side effect or approaching Lambda timeout. |
| J-11 | Ambiguous PR create | Simulated response-loss path reconciles visible open/closed PR or returns manual-recovery-required with durable marker. | Sanitized PR lifecycle state and marker status. | Never clear marker or send a second create when outcome is unknown. |
| J-12 | Human review | Protected base branch enforces required reviewer; generated PR cannot auto-merge under approved policy. | Sanitized settings and PR review status. | No evidence of enforcement means no claim human gate is enforced. |
| J-13 | Manual recovery | Recovery owner reconciles a DLQ message/marker to GitHub before any approved redrive or disposition. | Per-message incident record, decision and approver. | No bulk replay/purge/delete. |
| J-14 | Health recovery | Only after separately approved human merge/deploy, independent application check proves expected health. | Change reference and independent metrics/health result. | PR creation alone is not recovery. |
| J-15 | Cost/alerts | SNS/Budget/operational notices reach named responder; actual charges reviewed after posting. | Sanitized notification acknowledgement and billing summary. | Budget is not hard cap; stop trigger if approved threshold reached. |

## 4. Stop and rollback procedure

- Stop new triggers using only a separately authorized change; disabling EventBridge is itself a live AWS mutation.
- Preserve plan, state versions, logs, DLQ metadata, DynamoDB marker status and GitHub PR evidence under approved retention; do not disclose their sensitive bodies.
- Wrong identity/Region, state ambiguity, unexpected replacement/deletion, unapproved model, data exposure, duplicate/unknown PR, DLQ event or cost threshold → halt and contact named stop/incident authority.
- No manual `.tflock` deletion. A confirmed stale lock may only be released using the supported backend procedure after the owning run is confirmed terminated, exact lock ID is checked by a second person, and a separate incident approval is recorded.
- State migration failure: stop all operators; preserve source state backup and every destination version; identify authoritative lineage through approved custodian workflow; restore only after approval. Do not repeat migration to another key.
- Recovery of service requires separate change approval; recovery of IaC state does not prove application health.

## 5. Cleanup and lifecycle

- **Ephemeral app resources:** Lambda functions, CloudWatch groups/alarms, EventBridge route/permission, SNS, Budget. Decide log/evidence retention before retiring.
- **Protected durable app resources:** DynamoDB coordination table and SQS DLQ keep `prevent_destroy=true`. Reconcile active leases, `pr_create_pending`, and every DLQ message before separate retirement approval.
- **Persistent state:** proposed S3 bucket and all versions/backup are not app-stack cleanup targets. Preserve if any root state remains; state bucket requires separate state-retention decision.
- **External:** revoke PAT through approved GitHub secret process; disposition branches/PRs and confirm SSM/KMS separately.
- A generic destroy plan may fail because protected resources are in the same root; do not remove guards. Prepare a reviewed staged retirement change and explicitly state which protected data/resources will remain.
- Verify actual posted billing after resource changes; account for versioned state, retained logs and non-AWS GitHub credential lifecycle.

## 6. Phase J exit criteria

Phase J closes only when each required live test has its own evidence/status, effective IAM/model/GitHub behavior is verified, incident/DLQ recovery is evidenced, a human-approved remediation has an independent health check if service recovery is claimed, owner risk dispositions and actual cost are recorded, and cleanup/retention decisions are approved. Any missing evidence remains `PARTIAL` or `BLOCKED`.
