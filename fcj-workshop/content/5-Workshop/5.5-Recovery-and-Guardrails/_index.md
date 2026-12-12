---
title: "Recovery & Guardrails"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

#### 1. Two separate SQS failure queues

| Queue | When it receives a message | Alarms | How to handle |
|---|---|---|---|
| `...-eventbridge-dlq` | EventBridge fails to invoke Orchestrator Lambda | `eventbridge-dlq-messages`, `eventbridge-dlq-delivery-failures` | Check EventBridge rule, target, and Lambda invoke permission; check DynamoDB & GitHub before replaying any event. |
| `...-async-failure-dlq` | Orchestrator Lambda fails after 2 async retries (max event age `3600s`) | `orchestrator-async-failures`, `lambda-destination-delivery-failures` | Read Orchestrator CloudWatch logs, fix the root cause (for example Bedrock quota or GitHub timeout), reconcile DynamoDB/GitHub, then re-test. |

{{% notice warning %}}
Do not purge queues in bulk or call `sqs:ReceiveMessage` casually. `ReceiveMessage` changes message visibility timeout, and replaying without checking DynamoDB and GitHub first can cause duplicate work.
{{% /notice %}}

---

#### 2. DynamoDB leases and GitHub PR timeouts

Because DynamoDB and GitHub cannot share a single transaction, Orchestrator uses two safeguards:
1. **Conditional lease (`LeaseBusyError`):** Each incident holds a lease (`lambda_timeout + 60s`). If a duplicate event arrives while a run is active, Lambda fails with `LeaseBusyError` so async retry tries again later. Do not manually delete active rows in DynamoDB.
2. **`pr_create_pending` marker (no TTL):** Right before calling GitHub `POST /pulls`, Orchestrator writes `pr_create_pending` without TTL. If the request times out, the next run checks existing open, closed, or merged PRs on the branch (`agent/incident-lambda-env-...`) instead of creating a duplicate PR.

![AWS DynamoDB Console Showing Active On-Demand Coordination Table](/images/5-workshop/H-LIVE-11_M-11_aws-console-dynamodb-table.png)

---

#### 3. Security and rollback rules

+ **Redaction & patch validation:** Logs and repo files are treated as untrusted input; secret patterns are redacted before prompting, and schema + allowlist + exact Terraform env-var validation run before any GitHub write.
+ **No secrets in Git or reports:** Never commit AWS access keys, GitHub PATs, decrypted SSM values, raw `tfstate`, or unredacted Account IDs.
+ **Safe rollback:** Never delete `.tflock` files manually or run `-lock=false`. Roll back changes through a reviewed `terraform plan` instead of running `terraform destroy` during an incident.
