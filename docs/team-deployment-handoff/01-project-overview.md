# 01 — Project overview and verified boundaries

## Goal

AWS Self-Healing is a small event-driven demonstration that detects a controlled Lambda configuration failure, gathers bounded evidence, asks Amazon Bedrock for a structured remediation proposal, validates it, then creates a GitHub branch/commit/Pull Request for human review. It is a **proposal workflow**, not autonomous production repair.

## Repository source facts at handoff

- Branch `main`, HEAD `57acd8772f0a5e8e670f81998013bfe99c3002aa`; worktree has existing modified/untracked Phase A–O material and ignored ZIPs. Do not treat it as a clean release source.
- Application root is `terraform/`; bootstrap root is `terraform/bootstrap/`. Both require Terraform `>=1.10.0`; both have **no backend stanza** and thus use local state by default. State existence/ownership/lineage is unknown and no state was inspected.
- Application provider constraints: AWS `~>5.0`, Archive `~>2.4`; lock file selects AWS `5.100.0` and Archive `2.8.1`. Bootstrap requires AWS `~>5.0`, but its lock file also selects Archive `2.8.1` despite no Archive requirement there. Independent maintainer should review this unused lock entry; do not silently refresh either lock.
- Package builder is `scripts/build_lambda_packages.py`; Terraform archive paths are `terraform/.builds/phase-l/demo_lambda.zip` and `orchestrator_lambda.zip`. Existing ignored root/Phase K/Phase L ZIPs are present; their contents were not inspected in this task. Builder refuses existing target overwrite by default.
- Local Phase M/O baseline: 225 tests passed across 19 pytest modules; app Terraform format/validate passed and bootstrap format check passed. No live deployment/effective IAM/state/cost/model/GitHub behavior is verified.

## End-to-end flow

1. Demo Lambda (`lambda/demo/handler.py`) reads `REQUIRED_BUCKET`; Terraform intentionally declares misspelled `REQUIRED_BUKET`, so the expected test invocation fails with `KeyError`.
2. CloudWatch Logs records the function output; the `AWS/Lambda` `Errors` metric drives the Demo alarm.
3. EventBridge matches the specific alarm’s transition to `ALARM` and invokes the Orchestrator asynchronously.
4. EventBridge target-delivery failures route to an EventBridge SQS DLQ. This only covers EventBridge failing to deliver the target invocation.
5. The Orchestrator validates the event and acquires a conditional per-incident DynamoDB lease. It reads bounded Demo logs and allowlisted GitHub files, redacts recognized secret patterns, frames evidence as untrusted input, calls Bedrock Converse, and validates the structured response and tightly scoped Terraform environment-variable patch.
6. The GitHub client creates or reuses a deterministic branch, commits the permitted file change, stores a durable `pr_create_pending` marker before the non-idempotent PR request, reconciles PR state, and returns a PR proposal for human review.
7. A handler failure (including lease contention) fails the asynchronous Lambda invocation. Terraform configures up to 2 retries and a maximum event age of 3600 seconds; exhausted events go to a separate Lambda asynchronous on-failure SQS destination. This is not the EventBridge DLQ.
8. Both queue paths have service-side destination-delivery-failure alarms. A delivery-failure alarm may mean the service failed to place the event in its queue. Neither queue has an automated consumer/replayer; each needs manual, per-event reconciliation.

```mermaid
flowchart LR
  Demo["Demo Lambda — intentional env typo"] --> Logs["CloudWatch Logs and Errors metric"]
  Logs --> Alarm["Demo CloudWatch Alarm"]
  Alarm --> EB["EventBridge — exact alarm + ALARM"]
  EB --> Orch["Orchestrator Lambda"]
  EB -. "target delivery failed" .-> EBDLQ["EventBridge SQS DLQ"]
  Orch --> Lease["DynamoDB conditional lease / PR intent"]
  Orch --> Evidence["Bounded logs + allowlisted GitHub files"]
  Evidence --> Redact["Heuristic redaction / untrusted input"]
  Redact --> Model["Bedrock Converse"]
  Model --> Validate["Schema + Terraform patch validation"]
  Validate --> GH["GitHub branch / commit / PR"]
  GH --> Human["Human reviewer"]
  Orch -. "async handler failure after retry/age limit" .-> AsyncDLQ["Lambda on-failure SQS destination"]
```

Diagram reflects current source configuration only. It is not proof that AWS resources exist or behave this way in an account.

## Resource inventory declared in application Terraform

| Component | Declared role/function | Verification state |
|---|---|---|
| Demo Lambda + execution role | Controlled failure; logging only to its log group | HCL/source only; not deployed/live verified |
| Orchestrator Lambda + execution role | Bounded evidence → model proposal → validated GitHub PR | HCL/source only; no live IAM/runtime proof |
| CloudWatch Logs | One log group per Lambda; configured retention variable (example default 7 days) | Defined; no live logs/retention proof |
| CloudWatch alarms | Eight metric alarms: Demo `Errors` + seven operational alarms (Orchestrator errors, EventBridge failed invocations, EventBridge DLQ delivery failures, EventBridge DLQ depth, Lambda async destination depth, Lambda destination delivery failures, DynamoDB throttles) | HCL only; alarm dimensions/delivery not live tested |
| EventBridge | One rule, Lambda target, scoped Lambda permission, and rule-scoped SQS send queue policy | HCL only; live event delivery unverified |
| SQS | Two queues with SQS-managed SSE, 14-day retention, `prevent_destroy`; one target-delivery DLQ, one Lambda async failure destination | HCL only; do not confuse; no automatic replay |
| DynamoDB | One on-demand coordination table with SSE and TTL; lease/PR-intent data; `prevent_destroy` | HCL/fake tests; no real table/TTL/effective IAM verification |
| SNS | Operations topic and email subscription for alarms | HCL only; email confirmation/delivery unknown |
| AWS Budget | Monthly cost budget with 80% actual and 100% forecast notifications | HCL only; owner value is required; alert is not a spending cap |
| SSM Parameter Store | Runtime reference to a `SecureString` GitHub token; Terraform does not manage token value | Out-of-band value/policy not configured or verified |
| Amazon Bedrock | Direct model ID configured by Terraform; `bedrock:InvokeModel` exact model ARN scope | No account/Region entitlement, quota, data approval or live invocation evidence |
| GitHub | External service; source reads files/ref/compare/PR, creates ref, updates file, creates PR | No repository, token, permissions or branch rules approved/verified |
| Bootstrap S3 state bucket | Separate `terraform/bootstrap/` proposes private versioned SSE-S3 bucket, Block Public Access, TLS-only policy, owner enforced, force_destroy false, prevent_destroy true | Not created. Not part of runtime stack. |

The application root has no backend stanza and currently defaults to local state. Bootstrap also has no backend stanza and its initial local state must be protected. Existing state/resource ownership is unknown; do not assume no state exists.

## What it does not do

- Does **not** auto-merge a PR, run Terraform, apply a patch, deploy a fix, or perform a post-remediation health check.
- Does **not** guarantee exactly-once processing. DynamoDB and GitHub have no shared transaction; lease semantics and the durable pending marker reduce duplicate work but cannot remove external races or ambiguous side effects.
- Does **not** make model output, collected logs or repository contents trusted. Prompt injection defenses are not a security boundary; schema/patch validation and mandatory human review remain important.
- Does **not** provide automatic DLQ replay, queue consumption, state recovery, cost enforcement or production recovery.

A PR is only a proposal. A PR created successfully is not proof that any incident was fixed or that production recovered.

## Evidence labels for team use

- **Source/config verified:** static code/HCL inspection; says only what is declared.
- **Tested offline:** local tests/fakes/static contracts; no AWS/GitHub/Bedrock behavior proven.
- **Planned/live pending:** future controlled test is specified but not run.
- **Live verified:** only with timestamped, sanitized direct evidence and independent review; none exists at handoff.

Current offline baseline: 225 tests passed / 19 modules in Phase M/O; application Terraform format/validate passed; bootstrap format check passed only. The live AWS deployment status, effective IAM, package deployed runtime and cost remain `NOT VERIFIED`.
