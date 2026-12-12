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

#### 3. AI prompt security, patch validation, and rollback rules

Because logs and repository files are untrusted inputs to a Large Language Model, the Orchestrator enforces four deterministic defense layers before any GitHub write is permitted:

1. **Prompt Boundary & Secret Redaction (`redact_text()`):** Separates immutable `SYSTEM POLICY` instructions from untrusted `INCIDENT DATA` to defend against prompt injection, while stripping AWS keys, GitHub tokens, and authorization headers before calling Amazon Bedrock or writing structured logs.
2. **Strict 7-Field Response Schema (`response_validation.py`):** Rejects any Bedrock response that omits required fields, contains malformed JSON, or sets `requires_human_approval` to anything other than `true`.
3. **Allowlist & Terraform Patch Guardrails (`patch_validation.py`):**
   + Restricts modifications exclusively to allowlisted `.tf` files (`terraform/demo_lambda.tf`) and blocks path traversal (`..`).
   + Rejects patches that attempt to alter IAM policies, add unrelated AWS resources, inject shell commands, or exceed maximum diff size limits.
   + Checks existing branches and open Pull Requests (`branch_exists`, `find_open_pull_request`) to prevent duplicate PRs.
4. **Human-in-the-Loop & Safe Rollback:**
   + The Orchestrator has zero merge or deployment API methods; GitHub branch protection enforces `Review required` on `main`.
   + Never commit AWS access keys, GitHub PATs, decrypted SSM values, raw `tfstate`, or unredacted Account IDs.
   + Never delete `.tflock` files manually or run `-lock=false`. Roll back infrastructure changes through a reviewed `terraform plan` rather than running `terraform destroy` during an incident.
