# 08 — Recovery, stop, and rollback playbooks

**Authority:** These playbooks are not permission to call AWS/GitHub, read queues, mutate state, modify GitHub or roll back infrastructure. An authorized incident/change owner must approve the operation and name executor/approver. Preserve logs, state versions, queue records and GitHub audit evidence in restricted systems; never copy raw bodies/state/secrets into chat or this repository.

## Universal first response

1. Stop new test events and planned deployments. Do not retry/replay until state is known.
2. Confirm the incident/change ID, authorized account/Region/operator, source revision and incident commander/stop authority. If account/Region is wrong or unknown, stop.
3. Preserve sanitized metrics, alarm transitions, timestamps, request IDs, resource identifiers and current GitHub PR/branch status. Do not dump raw logs, prompt/model response, SQS bodies, decrypted SSM values, state or plan into evidence.
4. Identify whether EventBridge failed to deliver the target, Lambda handler failed after invocation, or writing either queue failed. The mechanisms and delivery-failure alarms are separate.
5. Reconcile same incident against DynamoDB marker/lease and GitHub branch/commit/PR before any repeat invocation. A lease or queue message is not proof of side effect absence.
6. Notify the named recovery owner. Require independent approval for replay, state mutation, Terraform rollback, GitHub write, cleanup or re-enable.

## A. EventBridge target-delivery DLQ has a message

1. Stop additional triggers if incident owner directs; preserve message/metrics. Do not run SQS `ReceiveMessage` casually—it changes visibility and timing.
2. Authorized operator verifies exact EventBridge rule, target, `FailedInvocations`, `InvocationsSentToDLQ`/`InvocationsFailedToBeSentToDLQ`, queue attributes and alarm history.
3. Determine if Lambda may have been invoked anyway. Correlate sanitized EventBridge event ID/time, Lambda request logs, DynamoDB incident state and GitHub branch/PR status.
4. If side effect is unknown, stop and escalate. Do not replay.
5. Per-event replay requires named owner approval, a reviewed safe mechanism (repository provides no replay consumer/tool), duplicate-prevention reasoning, and an independent reviewer. After replay, verify resulting incident/queue/PR state.

**STOP:** Cannot establish whether Lambda ran; queue write delivery failed; marker missing; PR outcome ambiguous; wrong rule/account; unknown policy.

## B. Lambda async failure destination has a message

1. Distinguish handler failure/exhausted async policy from EventBridge target failure; inspect only sanitized Lambda errors/retries/event age/destination metrics and queue metadata through approved process.
2. Correlate request IDs/incident with DynamoDB lease/phase, pending PR marker and GitHub branch/PR state.
3. Classify source error (configuration, lease busy/lost, DynamoDB, GitHub partial side effect, Bedrock, validation, timeout). Do not assume on-failure destination delivery proves queue has record; `DestinationDeliveryFailures` may mean it did not arrive.
4. Reconcile every message with GitHub and coordination state before any separately approved new event. Do not receive/delete/replay/purge in bulk.

**STOP:** Destination-delivery failure, possible secret in event, unknown write, unresolved `pr_create_pending`, repeated retry or no recovery owner.

## C. Duplicate event or unknown processing state

1. Stop further triggers for the same test incident.
2. Compare deterministic incident ID, event/alarm timestamps, request IDs and currently valid lease owner/expiry with the approved read procedure.
3. Inspect branch provenance, commit SHA/changed files, PR repository/head/base/current head SHA and state. A matching existing PR may be open, closed or merged; do not reopen/replace it.
4. If side effect known, document disposition; if unknown, keep marker/evidence and escalate. Do not create a new incident ID to evade duplicate checks.

## D. DynamoDB lease busy, stale, or expired

1. `LeaseBusyError` is expected to propagate as invocation failure so Lambda async retry policy can act; do not acknowledge as success or manually delete the row.
2. Authorized custodian/operator checks sanitized incident key, owner, `lease_until`, phase, and presence/absence of TTL attribute; correlate with Lambda invocation time. TTL is asynchronous cleanup only, not lock correctness.
3. If valid lease/current owner is executing, wait within approved event age; no mutation. If lease expired with ordinary `active` phase, normal conditional acquisition can replace it only after verifying no old writer can perform external writes.
4. If phase is `pr_create_pending`, preserve marker without TTL and reconcile GitHub before application-supported clearing. No manual `DeleteItem` or TTL edits.
5. If time/owner/phase is inconsistent, stop and escalate to state/service owner.

## E. GitHub PR-create timeout or ambiguous result

1. Stop same-incident retriggers; do not send another PR-create POST.
2. Preserve `pr_create_pending`; compare exact repo, deterministic branch, base branch, current branch SHA, changed paths/expected content, open/closed/merged PR history.
3. A temporarily absent PR is not proof creation failed. Wait for approved visibility/settling period; ask repository owner to verify.
4. Positive verified matching PR can be reconciled through supported application path. If still uncertain, return manual recovery status and retain marker. No reopen, replace, branch deletion, marker clearing or blind retry.
5. Repository owner decides final PR disposition. A PR is not proof of production recovery.

## F. Bedrock throttling/access/model error or unsafe output

1. Stop repeated calls if request/token/cost cap or data policy is threatened.
2. Preserve sanitized request ID, model ID/Region, error class, duration, token-usage metadata if available and alarm state; never capture raw prompt/model text routinely.
3. Verify exact BR-01 model, IAM ARN, account entitlement, Region/quota and permitted data class through authorized model owner.
4. Invalid schema/duplicate JSON keys/unsafe or disallowed patch must fail closed before GitHub writes. Do not relax schema, path, patch or secret validators to make the run pass.
5. Correct source/config only through independent review and new approved plan/change; retry synthetic low-token test only after separate approval.

## G. Lambda timeout / cumulative workflow exceeds lease margin

1. Stop new synthetic events. Correlate duration, stage timestamps, attempts and lease expiry. One SDK call timeout does not prove the entire multi-call invocation is bounded below Lambda timeout.
2. Reconcile whether each GitHub branch/commit/PR write applied despite timeout; inspect coordination marker before retrigger.
3. Review bounded boto SDK settings, GitHub timeout/retry behavior, Bedrock timeouts and cumulative sequential calls against configured Lambda timeout (default example 120 sec) and lease timeout+60 sec.
4. Any timeout after external write can be ambiguous; follow C/E. Adjust timeouts/lease/IaC only with reviewed source and separate change plan; do not extend lease blindly.

## H. Terraform state lock or backend failure

1. Stop all Terraform commands/CI using the same state. Record backend key/workspace/lock ID metadata via approved tool output; do not copy state contents.
2. Contact state custodian and identify owning operator/run. Wait if ownership is active/unknown. Never manually delete `.tflock`, use `-lock=false`, force-copy, reinitialize to alternate key or start concurrent plan/apply.
3. For a proven stale lock only: state custodian and independent approver authorize supported Terraform unlock with exact lock ID and second-person check. This is a state mutation, not routine remediation.
4. For missing/corrupt/unreachable state: preserve local copies and every S3 version; custodian chooses authoritative lineage/serial through secret-safe process. Restore/migrate only via reviewed, explicitly approved recovery procedure.
5. If bootstrap creation fails, preserve bootstrap local state/plan and account resources; do not re-run against a new bucket or key until owner confirms whether bucket/state was partially created and identifies authoritative copy.

## I. Terraform apply fails or partially completes

1. Stop immediately; do not rerun apply, regenerate state, import/delete resources, or “rollback” automatically.
2. Preserve exact reviewed plan hash, apply output in restricted store, Terraform exit/operation metadata, backend lock, and resource change summary. Never publish state or sensitive plan output.
3. State custodian/infra owner determines whether state was persisted and which resources were created/changed; use approved provider console/operator process only.
4. Independent reviewer compares actual post-failure resource inventory to saved plan and approved change. Select forward-fix vs revert through a separate reviewed Terraform change/plan. Protect state bucket/table/queues and evidence.
5. Explicit apply authorization required for any corrective plan. `terraform destroy` is not default rollback.

## J. Cost warning or limit reached

1. Stop additional test triggers and Bedrock invocations; notify named billing responder and stop authority.
2. Review owner-approved Budget actual/forecast, service usage/token counters and posted charges through authorized account process. Budgets notify only and may lag; do not assume a hard cap or zero cost.
3. Any live containment (disable exact trigger, adjust service configuration, revoke token, etc.) is a separately authorized change/incident action. Do not delete state/table/queues or remove `prevent_destroy` to reduce spend.
4. Reconcile actual charges after normal billing delay and approve any further test budget before resumption.

## K. Emergency stop, rollback, or lab end

- Stop new invocations and planned Terraform commands; named authority may authorize pausing the exact EventBridge source/target through the approved incident procedure.
- Preserve state and backend, DynamoDB marker/lease data, both SQS queues and alarm/log evidence, current branch/commit/PR, plan/apply/change IDs and budget notices.
- **Application rollback:** change source to reviewed prior code, produce new plan and independently review; this is not proof cloud/runtime is rolled back until approved apply and verification.
- **Infrastructure rollback:** separately review a Terraform plan; no default `destroy`; preserve persistent/protected resources and state.
- **Data/state recovery:** state custodian owns restore/migration; retain versions and verify lineage/resource ownership before future plan.
- **GitHub rollback:** repository owner handles PR/branch/commit disposition; no automatic merge/close/reopen/delete or token exposure.
- Re-enable only when root cause, residual risk, queue/marker reconciliation, budget, security and new change authorization are reviewed.

## L. References

For detailed per-scenario diagnostics see [project failure recovery runbooks](../runbooks/failure-recovery-runbooks.md), [post-deployment verification](../runbooks/aws-post-deployment-verification.md), [state/backend guide](04-terraform-state-and-backend.md), and [acceptance testing](07-acceptance-testing.md). These documents also do not authorize live actions.
