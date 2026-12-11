# 07 — Acceptance testing and evidence

All tests below are **future live tests**. At handoff, every live test remains `PLANNED`; the 225 passing pytest tests are offline unit/fake/static-contract results and do not make a live test PASS. Run only after owner gates close, apply has separate authorization, test scope is isolated, synthetic data is used, and change/test authority is explicit. The project’s [Phase M matrix](../planning/phase-m-deployment-acceptance-matrix.md) remains the concise status source.

## Common controlled-test protocol

For every live case:

1. Confirm account/Region, exact source SHA, change ID, test operator, independent observer, incident contact, stop authority, cost cap and permitted action.
2. Confirm test alarm/repo are isolated; PAT permissions and base-branch protection are correct; model/data route is approved; SNS subscription is confirmed.
3. Use only synthetic incident/log/repository content unless Security/Data owner approved an explicit alternative data class.
4. Record start/end UTC time and sanitized incident/correlation ID. Preserve only evidence needed; do not collect raw prompts, raw model output, secret values, raw queue message bodies or raw state.
5. For any queue event, perform reconciliation before any replay; `ReceiveMessage` changes message visibility and is not a harmless read.
6. Mark `COLLECTED` only when the observed evidence is in the restricted evidence store; mark `REVIEWED` only after independent review. Otherwise status remains `PLANNED` or `PENDING_LIVE`.

`PASS` means the exact expected observation is present, evidence is retained, and reviewer signs off. `FAIL` or ambiguous result means stop test events, preserve state/logs/queue/PR, notify stop authority and follow [08 — recovery](08-recovery-and-rollback.md). Never turn a fail into PASS by deleting markers/messages or relaxing validators.

## Test cases

### M-01 — Target and authority
- **Objective / input:** Prove the approved target and people match this change; use owner-approved account/environment, Region, roles and window.
- **Steps:** Executor verifies identity via sanctioned workflow; compare account/Region and role names to change approval; independent reviewer confirms time/scope and stop/rollback contact.
- **Expected / PASS:** All values match, no credentials printed; named authority is reachable. **FAIL/STOP:** any mismatch or absent owner.
- **Evidence:** approval reference, sanitized account/Region match result, roles and UTC timestamp; `PLANNED` now.

### M-02 — State provenance/backend
- **Objective / input:** Custodian’s state/resource inventory, exact branch (matching-state migration or attested empty key), backend/key and protected backup.
- **Steps:** Custodian presents secret-safe lineage/ownership attestation; compare separate bootstrap/app keys, lock settings, bucket controls and role policy; verify backup/recovery reference.
- **Expected / PASS:** State authority and destination are unambiguous and separately approved. **FAIL/STOP:** unknown lineage/secret exposure/resource owner, missing backup, wrong bucket/key.
- **Evidence:** sanitized attestation, key/lineage decision, approval/backup reference—never raw state. `PLANNED` now.

### M-03 — Plan and IAM review
- **Objective / input:** Exact saved plan generated after backend gate.
- **Steps:** Independent reviewer checks target/backend, all resources/replacements, resource protection, trust/IAM actions/ARNs, model/SSM/DynamoDB/SQS scopes, encryption, alarms, SNS/budget and cost/rollback.
- **Expected / PASS:** Plan exactly matches scope, no unexpected delete/replacement/public exposure/wildcard/secret or guard removal; findings recorded. **FAIL/STOP:** any unexplained plan action or permission.
- **Evidence:** restricted plan artifact + hash, sanitized summary, reviewer and approval reference. `PLANNED` now.

### M-04 — Deployed package/runtime
- **Objective / input:** Reviewed source SHA, built ZIP hashes, expected Python 3.12/`handler.handler`/x86_64 and approved function settings.
- **Steps:** Authorized operator checks both function configurations and deployed package hash/provenance; compare timeout/memory/environment key names without revealing values.
- **Expected / PASS:** Runtime, handler, architecture, package digest and expected nonsecret configuration match approved artifacts. **FAIL/STOP:** mismatch, unexpected environment, secret value exposure.
- **Evidence:** sanitized config result and SHA/source provenance. `PLANNED` now.

### M-05 — Demo synthetic failure
- **Objective / input:** Isolated approved Demo function; one synthetic test invoke only.
- **Steps:** Invoke once under change; correlate request/time; inspect bounded Demo log output via approved read procedure.
- **Expected / PASS:** Intentional `REQUIRED_BUCKET` missing-key failure is observed, no unexpected side effect. **FAIL/STOP:** wrong function, unexpected success/data, repeated invocation, unrelated production impact.
- **Evidence:** sanitized invoke status, error category, request/correlation ID and timestamp. `PLANNED` now.

### M-06 — Alarm and EventBridge routing
- **Objective / input:** M-05 correlated Lambda error and source-defined alarm/rule.
- **Steps:** Observe `AWS/Lambda` Errors and Demo alarm history; verify intended `ALARM` event/rule/target and one matching Orchestrator request.
- **Expected / PASS:** Only approved alarm/state is routed; correlated Orchestrator invocation appears. **FAIL/STOP:** wrong alarm/target, repeated/uncontrolled invocation, missing event or unexpected fan-out.
- **Evidence:** metric/alarm history, rule/target metadata, sanitized correlated invocation IDs. `PLANNED` now.

### M-07 — EventBridge target-delivery DLQ
- **Objective / input:** Approved isolated delivery-failure simulation with pre-agreed safe fault method.
- **Steps:** Verify EventBridge target delivery path and exact-rule SQS policy; observe target failure and EventBridge queue/metrics; do not inspect message body unless separate authorization and evidence handling permit.
- **Expected / PASS:** EventBridge delivery failure (not handler failure) is reflected in its own DLQ when service delivers there; no cross-use of Lambda async destination. **FAIL/STOP:** policy broad, event may have reached Lambda, message/side effect ambiguous.
- **Evidence:** sanitized event/queue metadata, `FailedInvocations`, `InvocationsFailedToBeSentToDLQ` and visible/oldest-age observation as applicable. `PLANNED` now.

### M-08 — Lambda async retries and failure destination
- **Objective / input:** Authorized controlled handler failure in the isolated test path.
- **Steps:** Correlate invocation; observe configured maximum 2 retry attempts and 3600-second event-age setting; verify exhausted failure record is sent to the separate Lambda on-failure queue.
- **Expected / PASS:** Handler failure is not success-acknowledged; configured retry/destination behavior matches and EventBridge DLQ remains distinct. **FAIL/STOP:** retries/config differ, event duplicated to unexpected target, no reconciliation owner.
- **Evidence:** invoke config, request IDs/attempt timestamps, destination queue metadata/depth. `PLANNED` now.

### M-09 — Lambda destination delivery failure alarm
- **Objective / input:** Approved service-side destination-failure test or verified naturally occurring controlled test; do not disrupt production.
- **Steps:** Observe `AWS/Lambda` `DestinationDeliveryFailures` for Orchestrator and its alarm; compare with queue state.
- **Expected / PASS:** Alarm observes destination-write failure separately; team does not assume the event reached SQS. **FAIL/STOP:** metric dimensions unclear, alarm missing or service failure unowned.
- **Evidence:** metric/alarm history, timestamp and incident reference. `PLANNED` now.

### M-10 — Queue protections and queue-depth alarms
- **Objective / input:** Both named queue resources and intended controls.
- **Steps:** Verify queue identity/type, SSE, retention, `prevent_destroy`, EventBridge-only policy on EventBridge DLQ and Lambda execution-role `sqs:SendMessage` on async destination; verify separate depth alarms.
- **Expected / PASS:** Two distinct encrypted 14-day protected queues, exact permissions, separate depth alarms, no automatic consumer/replayer. **FAIL/STOP:** queue confusion, broad receive/delete, protection removed or wrong target.
- **Evidence:** sanitized queue attributes, policy/IAM review and alarm config. `PLANNED` now.

### M-11 — DynamoDB lease contention/expiry/stale owner
- **Objective / input:** Synthetic same-incident concurrent invocation, approved test timing and non-sensitive marker.
- **Steps:** Observe conditional lease acquisition; attempt one concurrent delivery; verify busy failure is propagated; allow expiry case; verify old lease owner fails ownership guard before next GitHub write.
- **Expected / PASS:** One valid owner; contention not returned as successful `in_progress`; stale worker cannot pass ownership check. TTL is cleanup only. **FAIL/STOP:** duplicate writes, stale owner proceeds, row manually altered/deleted.
- **Evidence:** sanitized phase/owner/lease time transitions, request timestamps and GitHub audit state; never raw item. `PLANNED` now.

### M-12 — Ambiguous GitHub PR create
- **Objective / input:** Isolated test repo/branch with owner-approved simulated timeout/ambiguous response.
- **Steps:** Verify deterministic branch/base/SHA; create controlled ambiguous response; reconcile open/closed/merged PR state and durable `pr_create_pending` marker; allow only supported application reconciliation after positive match.
- **Expected / PASS:** No second create, no reopen/delete, marker retains no TTL while unresolved, result is manual recovery when absence remains ambiguous. **FAIL/STOP:** blind POST retry, marker cleared without evidence, branch/repo identity mismatch.
- **Evidence:** repository owner’s sanitized PR/branch state, marker phase/timestamps and change record. `PLANNED` now.

### M-13 — Bounded evidence and secret redaction
- **Objective / input:** Synthetic fixture logs and allowlisted test repo files only.
- **Steps:** Confirm lookback/line/file/prompt bounds; run known synthetic secret-pattern cases through approved test route; inspect sanitized outbound evidence at restricted boundary without saving raw content.
- **Expected / PASS:** Only approved bounded sources; recognized patterns are redacted/fail closed. Document heuristic residual: unknown encodings/secret formats may evade detection. **FAIL/STOP:** actual secret/personal data or unapproved log/source reaches model/GitHub.
- **Evidence:** test case IDs, counts/bounds and sanitized review; no raw payload. `PLANNED` now.

### M-14 — Bedrock Converse
- **Objective / input:** Exact BR-01 approved direct model/Region, synthetic prompt/data and low use cap.
- **Steps:** One approved bounded Converse call; capture selected model ID/status/latency and token usage metadata; validate response locally. Do not retain raw prompt/response.
- **Expected / PASS:** Approved route responds within owner caps and returns a schema-valid response. **FAIL/STOP:** unauthorized model/Region, throttling/access denial, quota or spend cap, sensitive input, invalid output.
- **Evidence:** sanitized request/result class, model ID, region approval ref, latency/token usage and cost estimate. `PLANNED` now.

### M-15 — Prompt injection / structured output / patch rejection
- **Objective / input:** Offline adversarial fixtures and, only if approved, synthetic controlled negative path.
- **Steps:** Submit untrusted fixture text with override instructions; test malformed JSON, duplicate keys, invalid schema, disallowed path, unsafe construct, duplicate file, nonliteral change and invalid provenance. Verify all validators execute before GitHub write boundary.
- **Expected / PASS:** Invalid/untrusted proposals are rejected; no branch/commit/PR is created from rejected output. Do not claim universal prompt-injection immunity. **FAIL/STOP:** any rejected payload reaches a write.
- **Evidence:** test IDs, error categories, assertion that write methods were not called; no raw model output. `PLANNED` now.

### M-16 — GitHub least privilege and human review
- **Objective / input:** GH-01 approved repo, fine-grained identity metadata and branch protection.
- **Steps:** Repository owner verifies current endpoint permission requirements for Contents/ref/compare/PR methods; security reviewer checks effective token scope, base protection, required reviewers and no auto-merge/deploy permissions.
- **Expected / PASS:** Single-repo minimum permissions, protected base, human reviewer active, no merge/deploy authority in agent. **FAIL/STOP:** broad/classic token without approval, no reviewer, bypass/auto-merge enabled.
- **Evidence:** sanitized repository policy screenshot/reference and permission review; no token. `PLANNED` now.

### M-17 — End-to-end PR proposal
- **Objective / input:** One approved synthetic event, repo and Bedrock route.
- **Steps:** Trace Demo→alarm→EventBridge→Orchestrator→bounded evidence→model validation→branch/commit/PR; compare generated diff to approved env assignment and expected branch/base.
- **Expected / PASS:** One expected PR, exact validated diff, mandatory human review, no merge/apply/deploy. **FAIL/STOP:** unexpected file/content/branch, duplicate PR, sensitive data or any autonomous apply/deploy behavior.
- **Evidence:** sanitized timestamps/correlation, PR URL/number/state, expected diff review and approval record. `PLANNED` now.

### M-18 — Actual service recovery (separate change)
- **Objective / input:** A human-reviewed PR accepted under its own change, deployed only by authorized operator; independent service health criterion defined by service owner.
- **Steps:** Review and separately authorize merge/deploy; verify exact release; observe independent health criterion for owner-approved duration; compare error/health telemetry and rollback decision.
- **Expected / PASS:** Independent health criterion meets owner-defined threshold after authorized deployment. PR creation alone is never sufficient. **FAIL/STOP:** rollback threshold reached, changes differ, or health remains ambiguous.
- **Evidence:** separate change reference, deployed revision and independent health signal/times; `PLANNED` now.

### M-19 — Eight alarms, SNS and budget notifications
- **Objective / input:** All eight declared alarms, owner-approved email and positive budget.
- **Steps:** Enumerate alarm definitions/dimensions/actions; confirm each required SNS route; accept SNS confirmation; test notification only under approved procedure; verify Budget actual/forecast configuration and alert receipt.
- **Expected / PASS:** 8 alarms and expected topic/recipient/thresholds configured and notifications delivered. **FAIL/STOP:** unconfirmed subscription, missing/wrong alarm/recipient/budget.
- **Evidence:** sanitized alarm inventory/history, SNS `Confirmed`/delivery reference, budget thresholds and notice time. `PLANNED` now.

### M-20 — Timeouts, retries and cost
- **Objective / input:** Approved max event/test counts, token limit, Lambda timeouts, lease = timeout + 60 seconds and cost limits.
- **Steps:** Measure authorized synthetic run durations/attempts/token usage; compare cumulative cross-service execution to Lambda/lease limits; review billing after cost posting delay.
- **Expected / PASS:** Observed run stays in approved bounds with recovery margin and posted use remains within cap. **FAIL/STOP:** budget alert/cap, approaching timeout/lease expiry, unexpected retries/traffic or cost ambiguity.
- **Evidence:** sanitized duration/retry/token counters and billing review reference. `PLANNED` now.

### M-21 — Cleanup and rollback protections
- **Objective / input:** Reviewed cleanup plan, inventory of pending markers/PRs/queue events/state/backup and owner approval.
- **Steps:** Dry-review cleanup change/plan with independent approver; verify no unresolved marker/message/PR/state dependency; retain `prevent_destroy` unless a separate lifecycle approval explicitly changes it; do not execute destroy as test.
- **Expected / PASS:** Plan preserves state/table/queues/evidence and separate rollback/retirement owners exist. **FAIL/STOP:** unresolved item, delete/replacement, removed protection, no backup.
- **Evidence:** inventory reference, reviewed plan summary and approval. `PLANNED` now.

### M-22 — FCAJ publication (separate track)
- **Objective / input:** Official complete requirements/template/revision/license/build/hosting/date plus human bilingual review.
- **Steps:** Map every official requirement to workshop page and evidence; verify template reuse terms and build; editorial reviewer verifies VN/EN parity, source claims and artifacts; obtain publication/submission approval.
- **Expected / PASS:** Official-source matrix complete, human review signed, publication scope separately approved. **FAIL/STOP:** guessed template/deadline/license, unsupported live claim, incomplete required content.
- **Evidence:** official source references/version, reviewed traceability matrix, reviewer/date and separate approval. `PLANNED` now.

## Result and status register template

Record one row per test in the approved evidence register: `Test ID | tester | reviewer | source SHA | change/test ID | started/ended UTC | input/data class | expected | observed | PASS/FAIL | evidence reference | evidence status`. Allowed evidence statuses: `PLANNED`, `PENDING_LIVE`, `COLLECTED`, `REVIEWED`. Never mark a live test based only on fixtures/fakes, design diagrams or Terraform source.
