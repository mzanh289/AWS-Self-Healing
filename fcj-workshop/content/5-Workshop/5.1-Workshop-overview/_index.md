---
title: "Workshop Overview"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

#### Architecture

![AWS Self-Healing Architecture](/images/5-workshop/my_aws_architecture.png)

*Editable source diagram: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml) | Live Demo Video: [Watch End-to-End Demo on YouTube](https://youtu.be/ckeLggEkzhs)*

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

---

#### AWS Well-Architected Framework Alignment (5 Pillars)

| Pillar | Concrete Implementation in AWS Self-Healing Agent |
|---|---|
| **1. Operational Excellence** | 100% Infrastructure-as-Code (`terraform/` + `terraform/bootstrap/`), deterministic Lambda ZIP packaging, structured JSON audit logs with `correlation_id` across all 8 lifecycle stages, 8 CloudWatch Metric Alarms + SNS email alerts, and 225 automated `pytest` tests. |
| **2. Security** | Dedicated least-privilege IAM roles (`Demo Lambda Role` vs. `Orchestrator Role`), GitHub PAT encrypted in SSM `SecureString` (decrypted in memory only), automatic secret redaction before Bedrock prompts/logs, prompt-injection boundary separation, strict 3-file allowlist, and protected GitHub `main` branch (`Review required`, no auto-merge). |
| **3. Reliability** | Event-driven decoupling via EventBridge, atomic conditional leases and `pr_create_pending` markers in DynamoDB (`prevent_destroy = true`), and two isolated SSE-SQS Dead-Letter Queues (`eventbridge-dlq` vs. `async-failure-dlq`) to separate delivery failures from handler failures. |
| **4. Performance Efficiency** | 100% serverless compute (`AWS Lambda`, Python 3.12) scaling automatically from zero with event-driven invocation (`CloudWatch Alarm → EventBridge → Lambda`) and end-to-end remediation PR creation verified in **11.5 seconds** using `amazon.nova-lite-v1:0`. |
| **5. Cost Optimization** | Zero always-on infrastructure (no EC2, NAT Gateway, or ALB), `7-day` CloudWatch Log retention, `PAY_PER_REQUEST` DynamoDB On-Demand billing, estimated workshop cost of `~$0.03/month`, and a `$10.00/month` AWS Budget alert ceiling (`$0.00` actual spend observed). |
