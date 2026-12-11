# 09 — Cost, lab lifetime, and cleanup

## Cost facts and guardrails

There is no account/Region selection, pricing-calculator result, budget, billing data or live usage evidence in this repository. The `us-east-1` and model defaults are examples only. Never call the project free-tier/zero-cost. Owner must produce a Region/account-specific estimate and positive monthly budget.

The application Terraform currently declares these cost-bearing items (source inventory, not deployed proof):

- 2 Lambda functions (requests, GB-seconds, retries, duration/memory).
- 2 CloudWatch log groups (ingestion, retention/storage, queries); retention is variable, example default 7 days.
- 8 CloudWatch metric alarms.
- 1 EventBridge rule/target (events/retries/delivery).
- 1 on-demand DynamoDB coordination table (reads/writes/storage; TTL cleanup is asynchronous).
- 2 SQS queues (requests/retention; 14-day configured retention; messages and retry accumulation may incur cost).
- 1 SNS topic/email subscription; confirmation/delivery.
- 1 AWS Budget configuration/notifications.
- Out-of-band SSM SecureString; tier/API usage and optional CMK costs.
- External Amazon Bedrock variable input/output token charges and GitHub service/account plan constraints.
- Proposed state S3 bucket is a separate unprovisioned bootstrap design; include storage/versioned-object/request/KMS charges if approved. Do not count as existing.

Actual price, free usage eligibility, service-specific metering, request/token volume, log volume, queue retention, version count, SNS delivery and Bedrock route remain unknown. Budget alerts at configured thresholds notify; **they do not stop spend** and can arrive after consumption.

## COST-01 owner inputs

Before a live operation, Cost owner records:

- Account plan and approved Region; calculator date/reference and assumptions.
- Lab start/end, whether resources may persist after event, expected event counts/retries and peak tests.
- Bedrock exact model, expected calls, max input/output tokens, per-test and cumulative usage/cost stop criteria.
- Lambda expected duration/memory/retries; log retention/volume; DynamoDB/SQS/SNS usage; state bucket version retention if applicable.
- Positive `monthly_budget_limit_usd`, alert thresholds/recipient, named billing responder and escalation procedure.
- How to inspect posted charges and billing lag after the lab; budget alerts are advisory, not a hard limit.

Do not invent a numeric limit. The existing example uses zero only as an intentionally invalid sentinel.

## Live cost monitoring (authorized operator only)

- Review AWS Budget actual/forecast notices and confirm the notification recipient.
- Monitor Lambda invocations, `Duration`, `Errors`, `Throttles`, retries, Orchestrator timeout; Bedrock token/use/latency metadata; CloudWatch ingestion/storage; EventBridge failed delivery; SQS visible/not-visible/oldest age on both queues; DynamoDB capacity/throttling; SNS delivery.
- Stop triggers/model calls at owner-defined thresholds; invoke stop authority. Do not assume an alarm auto-throttles or stops a service.
- Reconcile posted service costs after normal propagation and record estimate-vs-actual. No data access outside approved billing role.

## Lab lifetime checklist

- [ ] COST-01 defines start/end time, named owner and extension process.
- [ ] Exact account, Region, resources and notification contacts match approval.
- [ ] Synthetic test volume and Bedrock call/token limits set before enabling event source.
- [ ] Named person monitors alarms, DLQs, spend and on-call/stop channel during each test window.
- [ ] At scheduled end, stop new test events, reconcile all incidents/queues/PRs/state, then decide whether to retain protected resources or plan a decommission.
- [ ] If owner is unavailable or alert delivery/response uncertain, do not start or continue usage.

## Cleanup is a separate change, not a destroy command

The DynamoDB coordination table and both SQS queues have `prevent_destroy=true`. Proposed state bucket has `prevent_destroy=true` and `force_destroy=false`. These safeguards protect leases, unresolved `pr_create_pending` records, queued failure evidence and Terraform ownership; do not remove them to make a plan pass or reduce cost quickly.

Before any decommission request:

1. Stop/disable future event delivery using owner-authorized change; confirm there are no active invocations.
2. Reconcile both queues independently. Any message requires per-event correlation with Lambda/EventBridge metrics, DynamoDB marker and GitHub branch/PR; no bulk replay or purge.
3. Resolve all active/stale leases and pending PR-create markers through supported workflow; do not manually delete rows.
4. Repository owner disposition every branch/commit/PR; rotate/revoke GitHub token separately and handle SSM/KMS lifecycle without exposing value.
5. State custodian backs up/retains state and every S3 version under approved policy; confirm no state consumer/backend depends on bucket. Never remove active lock manually.
6. Preserve logs/alarms/required evidence until retention date. Check posted cost and owner retention obligation.
7. Decommissioner drafts resource-by-resource Terraform plan; independent reviewer verifies no state/backend or protected data loss. Separate owner approves any change to protections. Keep `prevent_destroy` unless a formal resource retirement decision explicitly authorizes a reviewed change.
8. Execute only the exact approved plan in its change window and verify residual resources/billing. Never run `terraform destroy` as a troubleshooting shortcut.

## Cleanup STOP conditions

Any unresolved queue message, active workflow, unknown PR, pending marker, uncertain state owner/key/version, active Terraform lock, retention/legal hold, missing backup, unknown cost owner, wrong account/Region, or plan deleting protected resources without explicit lifecycle approval. Escalate to the named state, service, security and cost owners.
