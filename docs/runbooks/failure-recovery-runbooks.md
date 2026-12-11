# AWS Self-Healing — Failure Recovery Runbooks

**Status:** Operational procedures prepared offline; none executed against AWS, GitHub or Bedrock. All diagnostics require an approved operator identity and incident/change authority. Do not paste state, queue bodies, logs, secrets, prompts or unredacted GitHub content into tickets or chat.

> [!IMPORTANT]
> Two independent event-loss boundaries exist. EventBridge target delivery failures go to the EventBridge SQS DLQ. Lambda asynchronous handler failures are retried according to the function invoke configuration and then sent to the separate Lambda on-failure SQS destination. A failure to write to either destination is monitored separately by service metrics; it does **not** prove the event was durably queued. Neither queue has an automatic consumer or replay path.

## Common evidence and authority

Before operating, record the approved change/incident ID, account and Region (verified through an approved identity process), operator and approver, event/alarm name, sanitized incident/correlation ID, timestamps, function/rule name, current PR status, relevant metric/alarm state and action taken. Store evidence in the approved restricted system. Do not record token values, decrypted SSM values, raw queue bodies, Terraform state, plans or full evidence prompts.

Read-only AWS checks must be run only by an approved operator after access authorization. `ReceiveMessage` is not purely observational: it changes visibility and can affect redrive/retention timing. Never use it casually. No recovery procedure here authorizes `terraform init/plan/apply/destroy`, state mutation, AWS writes, queue redrive, GitHub writes or spending.

| # | Scenario | Safe recovery summary |
|---|---|---|
| 1 | EventBridge delivery DLQ | Preserve and inspect individually; reconcile incident/lease/PR; no blind replay |
| 2 | Lambda async failure destination | Distinguish handler error from destination failure; reconcile before any new invocation |
| 3 | DynamoDB lease stale/expired | Compare owner/lease timestamp; wait for expiry; never delete manually |
| 4 | Ambiguous GitHub PR create | Keep `pr_create_pending`; compare deterministic branch/base/current SHA and PR state |
| 5 | Bedrock failure | Stop unapproved repeated spend; verify model/Region/quotas under approved procedure |
| 6 | Invalid model output | Confirm validation stopped GitHub writes; preserve sanitized failure evidence |
| 7 | Duplicate alarm/event | Check deterministic incident and active lease; deduplicate by reconciliation, not deletion |
| 8 | Partial external side effect | Inspect branch/commit/PR; rely only on validated provenance; stop on ambiguity |
| 9 | Terraform state lock contention | Identify owner run; never delete `.tflock`; release only through separate approved stale-lock process |
| 10 | Backend/state recovery | Preserve all versions/copies; state custodian chooses authoritative lineage; no force-copy |
| 11 | Cost threshold exceeded | Stop new triggers through approved change; budget is alert-only; review posted charges |
| 12 | Emergency stop | Approved incident commander pauses event source; preserve state/evidence; rollback separately approved |

## 1. EventBridge target-delivery DLQ

**Symptoms:** EventBridge `FailedInvocations`, queue visible messages, or the EventBridge DLQ-delivery-failure alarm. The original target invocation may or may not have reached Lambda; reconcile before any replay.

**Preconditions:** Named incident/change owner and approved read access to the target rule, alarm history, queue metadata and GitHub repository. No queue message read/receive until its visibility and evidence implications are accepted.

**Evidence:** Rule/target ARN and timestamps; `InvocationsSentToDLQ` / `InvocationsFailedToBeSentToDLQ`; SQS visible/not-visible/oldest-age metrics; queue encryption/retention/policy metadata; sanitized incident ID; DynamoDB phase/lease timestamp; GitHub branch and PR state.

**Safe diagnostics:** Review CloudWatch metrics/alarms and EventBridge target configuration read-only. Confirm the SQS policy permits only `events.amazonaws.com` for the exact rule ARN and that the target has the intended DLQ. Do not copy message bodies into logs.

**Recovery:** Preserve each message and correlate it with DynamoDB/GitHub. If already processed, document duplicate disposition. If unprocessed and safe, obtain explicit per-event replay authorization and use an approved, reviewed mechanism; this repo does not provide a replay tool. Prefer a controlled new test event only after owner approval and after proving it cannot create duplicate side effects.

**Stop/escalate:** Any unknown PR/write outcome, missing marker, cross-repository head, wrong account/Region, unexpected queue policy or inability to prove whether Lambda ran. Contact the incident commander and repository owner.

**Verify:** A human reviewer confirms final queue disposition, incident state and no unexpected branch/commit/PR. Never purge as cleanup.

## 2. Lambda asynchronous failure destination

**Symptoms:** Messages visible in the Lambda async failure SQS queue or the queue-depth alarm. The handler returned an error through the configured retry/age policy; this is separate from EventBridge failing to deliver to Lambda.

**Evidence:** Lambda `Errors`, `Throttles`, `Duration`, `AsyncEventsReceived`, `AsyncEventAge`, `AsyncEventsDropped`, `DestinationDeliveryFailures`; CloudWatch logs by request ID; function invoke configuration; queue metrics; sanitized event/incident ID; DynamoDB and GitHub state. Confirm actual metric dimensions for the deployed function before interpreting them.

**Safe diagnostics:** Verify the function invoke configuration (retry attempts, max event age, on-failure destination ARN), runtime role exact `sqs:SendMessage` scope, queue standard type/SSE/retention and visible/not-visible/oldest-age metrics. The configuration is not proof delivery succeeded.

**Recovery:** Classify the handler failure. Reconcile DynamoDB lease/pending marker and GitHub state before deciding a new invocation is safe. Do not replay the SQS record blindly; this project intentionally has no consumer/replayer. If manual recovery chooses a new event, record exactly how duplicate branch, commit and PR creation are prevented and obtain separate approval.

**Stop/escalate:** Destination delivery failures, malformed/secret-bearing event, unknown side effect, unresolved `pr_create_pending`, or repeated exhaustion. Preserve the queue record and seek AWS/Lambda and security-owner review.

**Verify:** Record per-message reconciliation decision, queue age/depth before/after and independent PR state. Do not label as recovered until the application health criterion is separately met.

## 3. DynamoDB lease stuck, busy or expired

**Symptoms:** `LeaseBusyError`, repeated async retries, manual recovery response, or a coordination row that remains after an invocation ends.

**Evidence:** Read the exact row with an approved consistent-read workflow: incident ID, owner identifier, `lease_until`, phase, `expires_at` presence. Never expose the raw row. Correlate with Lambda request IDs and timestamps.

**Safe diagnostics:** Compare current UTC epoch seconds to `lease_until`; confirm configured Lambda timeout and lease duration (Terraform sets timeout + 60 seconds). DynamoDB TTL deletion is asynchronous and is only garbage collection; acquisition uses a conditional write and the lease time, not TTL deletion.

**Recovery:** If lease is still valid, wait and observe the bounded Lambda retry/failure destination; do not alter the row. If expired and phase is `active`, normal conditional acquisition may replace it. If `pr_create_pending`, preserve the marker and reconcile GitHub before clearing it through the supported application path. No manual `DeleteItem` or TTL edit.

**Stop/escalate:** Clock/timestamp inconsistency, row owner still executing, unknown phase, `pr_create_pending` with no conclusive GitHub result, or coordination service errors. The owner/maintainer authorizes any exceptional manual intervention.

**Verify:** New owner has a strictly conditional lease and no stale process is permitted to perform a later external write; confirm through sanitized logs and GitHub state.

## 4. Ambiguous GitHub PR creation

**Symptoms:** PR-create request timed out, returned an ambiguous error, or the pipeline returned `manual_recovery_required`.

**Evidence:** Deterministic incident ID, expected branch, configured base repository/branch, target file set and expected commit SHA; GitHub PR state (open/closed/merged); DynamoDB phase. Do not include token or raw model prompt.

**Safe diagnostics:** Use the approved GitHub UI/repository audit view to inspect PRs and branch commit history. Validate repository owner/repo, head branch, base, current head SHA, expected files and commit ancestry. A short-term absence from a list response is not proof the create failed.

**Recovery:** Keep `pr_create_pending` and no TTL until a positive reconciliation. The application may clear the marker after finding a matching PR. If none is visible, wait for the request to settle and escalate to repository owner; do not issue another POST, reopen or replace a closed PR, delete the marker or delete a branch.

**Verify:** Repository owner records the PR identity/state and approves any disposition. A PR is a proposed remediation, not proof of service recovery.

## 5. Bedrock failure

**Symptoms:** AccessDenied, model/Region unavailable, quota/throttle, timeout, or schema-invalid response.

**Evidence:** Sanitized request ID, selected model ID/Region, error class/code, invocation duration, token-usage metadata when available, budget state, and exact account-approved route. Never collect prompt or raw model response as routine evidence.

**Safe diagnostics:** Confirm model ID matches exact IAM ARN, account/Region entitlement and quota through approved account administration. Inspect bounded retry settings in source. Do not switch to an inference profile, cross-Region route or alternate model without security/data approval.

**Recovery:** Stop repeated invocations if errors or token usage threaten approved cost/data limits. Fix configuration only through reviewed source and plan. Retry a synthetic, low-token test only after explicit live test authorization; do not use customer logs.

**Verify:** Approved model/Region, spend boundary and data handling confirmed; test response passes local schema/patch validators. This still does not verify service recovery.

## 6. Invalid or unsafe model output

**Symptoms:** `parse_and_validate_response` or patch validation rejects output; no valid change is produced.

**Evidence:** Error code/stage, model ID, response length and sanitized validator category. Do not log raw response/prompt.

**Safe diagnostics:** Verify schema/parser and allowed-file/patch constraints with offline fixtures. Confirm GitHub write methods occur only after both validators pass.

**Recovery:** Treat as failed execution. Do not relax validators or widen allowlists to make output pass. Repeated deterministic invalid output should be stopped after the configured bounded retries and reconciled through the failure destination.

**Verify:** No branch/commit/PR was created for an invalid proposal; use offline regression fixtures for the validator defect.

## 7. Duplicate alarm/event

**Symptoms:** Repeated CloudWatch alarm transitions, EventBridge duplicate delivery or same deterministic incident in concurrent Lambda invocations.

**Evidence:** Alarm state/history, EventBridge event IDs/timestamps, deterministic incident ID, lease outcome, branch/PR state.

**Safe diagnostics:** Confirm the incident key is derived from stable alarm/function/time context and inspect active lease/phase. A lease is per-incident, not global, and does not create cross-service exactly-once semantics.

**Recovery:** Allow one valid lease owner to process. Busy failures follow Lambda retry policy; exhausted records go to its failure destination. Reconcile duplicates manually. Do not create a second branch/PR, delete an active lease or assume multiple distinct alarm windows are the same incident.

**Verify:** One expected branch/commit/PR per incident and clear queue/retry evidence; all live behavior remains subject to authorized test proof.

## 8. Partial failure after a GitHub side effect

**Symptoms:** Branch or commit exists but function failed before the next stage, or a write may have applied despite timeout.

**Evidence:** Branch SHA, changed-file list, commit ancestry, PR state, deterministic incident ID, lease and marker phase.

**Safe diagnostics:** Use GitHub UI/API through authorized process to compare the existing branch to base and expected patch. Existing-branch provenance is required; unrecognized content fails closed.

**Recovery:** Branch and commit retries are guarded by provenance/content comparisons; PR create has a durable marker before its non-idempotent POST. For ambiguous branch/commit outcomes, inspect before any retrigger. For ambiguous PR create, follow Runbook 4. Never overwrite an unexpected branch, force-push or blindly repeat a POST.

**Verify:** Repository owner approves the exact diff and records one PR state. Recovery is not application recovery until a separate merge/deploy and health check.

## 9. Terraform state lock contention

**Symptoms:** Terraform reports an existing S3 `.tflock` or cannot obtain the state lock.

**Evidence:** State key/workspace, lock ID and metadata through approved Terraform output; owning pipeline/operator, start time and run status. Do not copy state contents.

**Safe diagnostics:** Contact the named state custodian and confirm whether an apply/plan is active. Wait if ownership is unknown. Do not manually delete the lock object, use `-lock=false`, force-copy or run concurrent Terraform commands.

**Recovery:** Only after custodian proves the owning operation terminated, the state owner identifies an actually stale lock and an independent approver authorizes release, use Terraform's supported force-unlock procedure with the exact lock ID in the approved incident window. This is a state mutation and is prohibited unless separately authorized.

**Verify:** State lock is reacquired/released normally, lineage and state version are preserved, and no concurrent job is active.

## 10. Backend or state recovery

**Symptoms:** Backend unavailable, state object missing/corrupt, unexpected lineage, migration error or recovery from an S3 version.

**Evidence:** Backend key, workspace, state lineage/serial metadata through approved secret-safe process, S3 object version IDs, backup evidence, operator/action log. Never attach state to tickets or chat.

**Safe diagnostics:** Stop all Terraform operators. State custodian identifies authoritative source, current versions and whether any apply was in flight. Preserve source and every destination version; do not migrate/reinitialize again to another key.

**Recovery:** State owner and independent approver select restore/migration path. Restore a known-good version only through reviewed change, preserving the current version first. For local bootstrap state, retain approved encrypted backup and use separate bootstrap/application keys. No backend bucket deletion, force migration or manual lock deletion.

**Verify:** `lineage`, workspace, resource ownership and state serial are reconciled by custodian; run only an approved refresh/plan after authorization. No state inspection or migration in this Phase K task.

## 11. Cost threshold exceeded

**Symptoms:** AWS Budget actual/forecast alert, Bedrock token spend, unusual Lambda duration/request volume, CloudWatch ingestion or SQS retention growth.

**Evidence:** Budget threshold/time period, posted costs, service/Region, request/token metrics, resource inventory and alert delivery. A Budget alert is not a hard cap and may arrive after usage.

**Safe diagnostics:** Review billing/usage through approved account role. Do not assume estimates are actual prices or zero-cost/free-tier.

**Recovery:** Billing-response owner decides an approved containment change, such as disabling the event source or reducing test frequency. Containment is a live AWS mutation and must have an incident/change record. Do not remove durable state/queue controls or destroy resources to reduce cost without a separate lifecycle plan.

**Verify:** Actual posted billing and resource use reviewed after propagation; owner records new threshold and monitoring recipient.

## 12. Emergency stop

**Symptoms:** Wrong AWS account/Region, secret exposure, unsafe model route, unexpected IAM/public exposure, unknown GitHub write, sustained errors, destination delivery failures or approved budget threshold reached.

**Authority:** Incident commander or designated stop authority must be named before deployment. An operator without authority halts planned actions and escalates; no credentials needed in this runbook.

**Safe action:** Do not start new test events or deployment commands. Through an approved incident change, disable/pause the exact EventBridge rule/target or otherwise contain invocation. This is a live mutation; no AWS call is authorized by this document. Preserve queue contents, logs, state versions, DynamoDB marker status and GitHub PR/branch evidence.

**Stop conditions:** Unknown account/Region, uncertain state ownership, active operator lock, unresolved PR-create marker, possible customer-data exposure, inability to preserve evidence or any plan to remove `prevent_destroy` for convenience.

**Escalation and verification:** Notify security, AWS account, repository and state owners. Re-enable only after root cause, residual risk, state/queue reconciliation, cost boundary, test evidence and a separately approved change are recorded. Confirm no duplicate write and perform application health verification independently.
