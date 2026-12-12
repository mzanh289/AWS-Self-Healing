---
title: "Workshop Overview"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

#### Architecture

![AWS Self-Healing Architecture](/images/5-workshop/my_aws_architecture.png)

*Editable source diagram: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml)*

#### How the workflow runs

1. **Test Caller → Demo Lambda (`Invoke demo`):** We invoke `Demo Lambda` manually to simulate an incident. The Python handler reads `os.environ["REQUIRED_BUCKET"]`, while Terraform intentionally sets `REQUIRED_BUKET`, causing a predictable `KeyError`.
2. **IAM Roles (`Demo Lambda Role` & `Orchestrator Role`):**
   + `Demo Lambda Role` only allows `logs:PutLogEvents` to its own log group.
   + `Orchestrator Role` only allows reading Demo logs, reading the configured SSM parameter, calling `bedrock:InvokeModel`, and writing its own audit logs.
3. **Demo Lambda → CloudWatch Logs (Demo) & CloudWatch Alarm:**
   + `Exception logs`: writes the `KeyError` traceback to `CloudWatch Logs (Demo)`.
   + `Lambda Errors metric`: when `Errors >= 1`, `CloudWatch Alarm` switches to `ALARM`.
4. **CloudWatch Alarm → EventBridge Rule → Orchestrator Lambda:**
   + `State change ALARM`: `EventBridge Rule` matches only this specific alarm entering `ALARM`.
   + `Invoke orchestrator`: invokes `Orchestrator Lambda` asynchronously.
5. **Orchestrator Lambda collects evidence:**
   + `Read incident logs`: queries recent error lines from `CloudWatch Logs (Demo)` via `logs:FilterLogEvents`.
   + `Read token / GetParameter`: reads the GitHub token from `SSM Parameter Store` (`SecureString`, decrypted in memory and never logged).
6. **Orchestrator Lambda → Amazon Bedrock & CloudWatch Logs (Orch):**
   + `Structured prompt`: sends the redacted logs and source files to `Amazon Bedrock` via `client.converse` to get a JSON remediation proposal.
   + `Audit logs`: writes structured JSON logs with a correlation ID to `CloudWatch Logs (Orch)`.
7. **External Zone (`Orchestrator Lambda` ↔ `GitHub Repository` → `Human Reviewer`):**
   + `Read allowlist + Branch + commit + PR`: reads only the 3 allowlisted files (`lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`), validates the patch, creates a new branch, commits the fix, and opens a Pull Request.
   + `Manual review`: a human reviewer checks the diff and test plan before merging. Auto-merge and auto-deploy are disabled.

#### Additional resources deployed by Terraform

Alongside the core flow in the diagram, the Terraform stack (`us-east-1`, 27 resources) also creates the operational safeguards verified in sections `5.3` and `5.4`:
+ **DynamoDB table** (`aws-self-healing-agent-incident-coordination`, `prevent_destroy = true`) to prevent duplicate runs with conditional leases and `pr_create_pending` markers.
+ **Two separate SQS queues** (`eventbridge-dlq` and `async-failure-dlq`, both SSE-SQS encrypted) paired with **8 CloudWatch Alarms**, confirmed **SNS email alerts**, and a **`$10/month` AWS Budget**.
+ **S3 remote state bucket** (`terraform/bootstrap/`) with versioning, AES256 encryption, Public Access Block, TLS-only policy, and native S3 lockfile (`use_lockfile = true`).
