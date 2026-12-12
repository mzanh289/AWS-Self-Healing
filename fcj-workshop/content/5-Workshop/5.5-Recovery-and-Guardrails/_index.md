---
title: "Recovery & Guardrails"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

## Operational Safety & Failure Recovery

### 1. Two Distinct Failure Queues (Never Confuse)

| Queue | Purpose | Alarm | Recovery Action |
|---|---|---|---|
| `...-eventbridge-dlq` | EventBridge failed to deliver invocation to Orchestrator Lambda | `eventbridge-dlq-messages` + `eventbridge-dlq-delivery-failures` | Verify EventBridge rule/permission; reconcile against DynamoDB & GitHub before any per-event replay. |
| `...-async-failure-dlq` | Orchestrator Lambda handler failed after exhausting 2 async retries | `orchestrator-async-failures` + `lambda-destination-delivery-failures` | Inspect Orchestrator CloudWatch Logs, reconcile DynamoDB lease/PR marker, and resolve root cause before re-triggering. |

### 2. DynamoDB Lease & Ambiguous GitHub PR Handling

- **`LeaseBusyError`** propagates as an invocation failure so Lambda async retries can take over after expiry; never manually delete rows from `aws-self-healing-agent-incident-coordination`.
- **`pr_create_pending`** is stored **without TTL** before the non-idempotent GitHub PR creation call. If a timeout occurs, the operator reconciles existing open/closed/merged PRs on GitHub instead of blindly retrying `POST /pulls`.

### 3. Security & Rollback Boundaries

- Secrets (`GitHub PAT`, `AWS Access Keys`, raw `tfstate`) must never be committed to Git, printed in logs, or pasted into chat/reports.
- Rollback infrastructure changes via a reviewed Terraform plan—never use `terraform destroy` as an emergency troubleshooting shortcut.
