# AWS Self-Healing — Cost Model and Budget Controls

**Status:** Static service inventory and cost drivers only. Actual account/Region prices, usage and billing are `NOT VERIFIED`; no AWS Pricing Calculator estimate or AWS billing data was accessed in this task.

> [!IMPORTANT]
> AWS Budget notifications are alerts, **not a spending cap** and do not stop Lambda, Bedrock, EventBridge, DynamoDB, SQS or other usage. Never present this workshop as guaranteed Free Tier or zero cost. Obtain an owner-approved positive monthly limit and a response owner before deployment.

## Current Terraform cost-bearing inventory (defined, not deployed)

Terraform currently defines 2 Lambda functions, 2 CloudWatch Log Groups, **8 CloudWatch metric alarms** (1 Demo alarm + 7 operational alarms), 1 EventBridge rule/target, 1 on-demand DynamoDB coordination table, 2 encrypted SQS failure queues (EventBridge target-delivery DLQ and Lambda asynchronous execution-failure destination), 1 SNS topic/email subscription, 1 AWS Budget, and an out-of-band SSM SecureString reference. GitHub and Amazon Bedrock are external services used at runtime. The proposed S3 state bucket in `terraform/bootstrap/` has **not** been created and is excluded from current stack inventory.

| Service/resource | Main cost driver | Current code controls | Remaining cost/verification caveat |
|---|---|---|---|
| AWS Lambda (2 functions) | Requests and GB-seconds; billed duration/memory/Region/account pricing | Demo defaults 128 MB/10 s; Orchestrator 256 MB/120 seconds; no configured reserved concurrency | Real runtime and invocation count unknown; event storms/failed work can repeat costs; free usage depends on account/offer/Region |
| CloudWatch Logs (2 groups) | Ingestion, archived storage, read/filter APIs | Retention variable default 7 days; log evidence read bounded by time/lines/chars | Real volume, archive/restore and pricing not measured |
| CloudWatch alarms (8) | Standard metric alarms by Region/plan | 1 Demo Errors alarm + Orchestrator Errors, EventBridge FailedInvocations, EventBridge DLQ delivery failure, EventBridge DLQ depth, Lambda async failure-destination delivery failure, Lambda failure-queue depth and DynamoDB throttle alarms | Billing/free quota changes by account/Region and alarm type; do not estimate as one alarm |
| EventBridge | Rules, event processing and retries; some service events may have different pricing | 1 alarm-name/state-filtered rule, Lambda target, target DLQ | Retry delivery and event volume not measured; default retry policy is AWS-managed because no explicit retry policy is set in HCL |
| DynamoDB | On-demand reads/writes, stored data/backup | Single small coordination table; PAY_PER_REQUEST, SSE, TTL; no provisioned table capacity | Usage depends on delivery/retries; TTL cleanup is asynchronous; backup/restore not configured |
| SQS failure queues (2) | Requests, retained message storage and KMS/SSE behavior per service pricing | EventBridge delivery DLQ and Lambda async failure destination both use SQS-managed SSE, 14-day retention and `prevent_destroy` | No consumer/automatic replay; messages may remain and incur storage. Reconcile each event against incident/PR state; separately approve any redrive or disposition |
| SNS | Notifications and email delivery | One operations topic/subscription for seven operational alarm families | Confirmation and delivery not live verified; notification volume/pricing depends on service/Region |
| AWS Budgets (one monthly budget) | Budget configuration/notifications and account plan | Actual 80% and forecast 100% notifications | Alerts do not enforce a hard cap; notification delay and charged services may outpace response |
| SSM Parameter Store | Parameter tier/API use and any selected KMS key | One SecureString is referenced but not Terraform-managed | Standard vs advanced tier and CMK selection are owner inputs; KMS charges/policy depend on choice |
| Amazon Bedrock | Input/output tokens and selected model/Region | Nova Lite default model ID, one bounded app-level retry, max output tokens and prompt/evidence bounds; no auto fallback | Highest variable runtime driver; actual tokenization, entitlement, quota and per-model price are not verified |
| GitHub API | API usage, repository plan/organizational controls | Reads allowlisted files and creates branch/commit/PR; GET retry bounded, write POST not replayed automatically | Rate limits/account/repository plans are external; token does not create AWS charges |
| Proposed S3 backend | Object versions, requests, data transfer, optional KMS | Not provisioned; bootstrap proposal uses versioning, SSE-S3, native lockfile | Add to estimate only after owner chooses Region/retention; version retention policy remains to be approved |

## Cost estimate inputs (must be owner supplied)

The previous example assumptions (`us-east-1`, seven-day workshop, 20 demo invocations, five orchestrations, five model calls) are not evidence of selected deployment settings and are not retained as a cost forecast. Before estimating, set:

- Approved AWS account plan and Region (currently `us-east-1` is only a Terraform/example default).
- Workshop lifetime and log retention.
- Expected and peak Demo/EventBridge/Orchestrator invocations including retries and test runs.
- Lambda memory/runtime duration under real test workload.
- Selected Bedrock model, actual input/output token usage from controlled authorized tests, and expected calls.
- DynamoDB read/write volume, SQS DLQ message retention and SNS notification volume.
- SSM tier/KMS key and S3 state version retention if the backend is later approved.
- Other account-wide AWS usage that can affect budget alerts/free-tier availability.

Use the [AWS Pricing Calculator](https://calculator.aws/) with the approved Region and actual usage estimates. Record calculator date, inputs, assumptions and owner. Do not substitute character counts for actual Bedrock token counts.

## Guardrails and monitoring

1. Choose a positive owner-approved monthly budget threshold in `monthly_budget_limit_usd`; the example's zero sentinel is invalid by design. Confirm the notification email is correct and SNS is confirmed.
2. Select a lower warning threshold/response process if needed. Existing budget notifies at 80% actual and 100% forecasted; that does not stop charges.
3. Bound demo/test duration. Observe Lambda requests/duration/errors/throttles, Bedrock token usage, CloudWatch log ingestion/storage, EventBridge failed delivery, SQS visible messages, DynamoDB capacity/throttles, SNS and Budget notifications.
4. Stop tests when the approved cap/stop condition is reached. Stop/rollback is an authorized operator action, not an automatic budget behavior.
5. Inspect AWS Billing after the normal posting delay and reconcile actual usage against the calculator; do not claim live cost until a real billing observation exists.
6. Cleanup is not a one-command `terraform destroy`: the DynamoDB coordination table and both SQS failure queues (EventBridge target-delivery DLQ and Lambda async failure destination) have `prevent_destroy = true`. Follow [Safe Cleanup](../workshop/cleanup.md), preserve incident data, and use a separately approved decommission change.

## Readiness status

- Terraform budget and alarm definitions: `IMPLEMENTED` in source.
- Owner budget/email values: `NOT VERIFIED` / absent from approved deployment inputs.
- AWS price calculation, free-tier eligibility, real spend, Bedrock token cost and alert delivery: `NOT VERIFIED` and not live verified.
- S3 state backend and associated cost: proposed only; bucket not deployed.
