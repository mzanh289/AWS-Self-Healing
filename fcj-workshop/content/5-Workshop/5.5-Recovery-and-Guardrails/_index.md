---
title: "Recovery & Guardrails"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

### Learning Objectives

By the end of this section, you will understand how the system handles failures safely without creating duplicate PRs, leaking secrets, or corrupting Terraform state.

---

## 1. Two Distinct Failure Queues (Never Confuse)

| Queue Name | Trigger Condition | Monitoring Alarms | Manual Reconciliation Rule |
|---|---|---|---|
| `...-eventbridge-dlq` | EventBridge failed to deliver the target invocation to Orchestrator Lambda | `eventbridge-dlq-messages` + `eventbridge-dlq-delivery-failures` | Verify EventBridge rule, target, and Lambda permission; correlate with DynamoDB & GitHub before any per-event replay. |
| `...-async-failure-dlq` | Orchestrator Lambda threw an unhandled error after exhausting **2 async retries** (max event age `3600s`) | `orchestrator-async-failures` + `lambda-destination-delivery-failures` | Inspect Orchestrator CloudWatch Logs, classify root cause (e.g., Bedrock quota, GitHub timeout, lease contention), reconcile DynamoDB/GitHub, then re-trigger only after root cause is fixed. |

{{% notice warning %}}
**Never bulk-purge or casually call `sqs:ReceiveMessage`** on either queue: `ReceiveMessage` mutates message visibility timers, and bulk replay without DynamoDB/GitHub reconciliation can trigger duplicate side effects.
{{% /notice %}}

---

## 2. DynamoDB Leases & Ambiguous GitHub PR Reconciliation

Because DynamoDB and GitHub do not share an atomic distributed transaction, the Orchestrator enforces two durable safety guards:

1. **Conditional Incident Lease (`LeaseBusyError`):**
   - Each incident acquires a conditional lease (`lease_until = lambda_timeout + 60s`).
   - Concurrent invocations fail with `LeaseBusyError` (propagated as an async error so Lambda retries safely after expiry—never acknowledged as success).
   - DynamoDB TTL is for asynchronous cleanup only, **not** lock correctness. Never manually delete active lease items.
2. **Durable `pr_create_pending` Marker (No TTL):**
   - Immediately before the non-idempotent `POST /pulls` GitHub API call, the Orchestrator writes a `pr_create_pending` marker **without TTL**.
   - If a network timeout produces an ambiguous response, the system reconciles existing **open, closed, or merged** PRs on the deterministic branch (`agent/incident-lambda-env-...`) instead of blindly sending a second `POST /pulls`.
   - If absence cannot be confirmed, the handler returns `manual_recovery_required` and preserves the marker for repository owner inspection.

![AWS DynamoDB Console Showing Active On-Demand Coordination Table](/images/5-workshop/H-LIVE-11_M-11_aws-console-dynamodb-table.png)

---

## 3. Defense-in-Depth Security Guardrails

- **Untrusted Input Framing & Heuristic Secret Redaction:** CloudWatch Logs and repository contents are treated as untrusted input; recognized secret patterns are redacted before prompt construction, and strict JSON schema + allowlist + exact Terraform environment-variable assignment validation executes **before** any GitHub write boundary.
- **Zero-Secret Evidence Policy:** Never place AWS credentials, GitHub PATs, decrypted SSM values, raw `terraform.tfstate`, or unredacted Account IDs into Git repositories, logs, chat, or public workshops.
- **Safe Rollback & State Lock Rules:**
  - Never delete `.tflock` objects manually or run Terraform with `-lock=false`.
  - Roll back code or infrastructure only through a separately reviewed Terraform `plan` and `apply`—never use `terraform destroy` as an emergency troubleshooting shortcut.
