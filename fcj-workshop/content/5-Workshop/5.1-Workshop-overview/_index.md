---
title: "Workshop Overview"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

## Architecture Overview

![AWS Self-Healing Architecture (from my_aws_architecture.xml)](/images/5-workshop/architecture-overview.svg)

*Source diagram: [Download editable draw.io XML (`my_aws_architecture.xml`)](/images/5-workshop/my_aws_architecture.xml)*

### Core End-to-End Flow (Matching the Architecture Diagram)

1. **Test Trigger (`Test Caller` → `Demo Lambda` — *Invoke demo*):** A controlled test call invokes `Demo Lambda`, which reads `os.environ["REQUIRED_BUCKET"]` while Terraform intentionally sets `REQUIRED_BUKET`, producing a deterministic `KeyError`.
2. **Least-Privilege Identity (`IAM Roles` → `Demo Lambda Role` & `Orchestrator Role`):**
   - `Demo Lambda Role` is restricted strictly to `logs:PutLogEvents` (no Bedrock, SSM, or GitHub access).
   - `Orchestrator Role` is scoped only to project CloudWatch log groups, the exact SSM parameter ARN, and `bedrock:InvokeModel`.
3. **Observability & Detection (`Demo Lambda` → `CloudWatch Logs (Demo)` & `CloudWatch Alarm`):**
   - *Exception logs:* Runtime `KeyError` stack trace and request context are written to `CloudWatch Logs (Demo)`.
   - *Lambda Errors metric:* Native `AWS/Lambda` `Errors >= 1` triggers `CloudWatch Alarm` into the `ALARM` state.
4. **Event Routing (`CloudWatch Alarm` → `EventBridge Rule` → `Orchestrator Lambda`):**
   - *State change ALARM:* `EventBridge Rule` filters strictly to this project's alarm name and `ALARM` state.
   - *Invoke orchestrator:* Triggers the controlled remediation pipeline via `lambda:InvokeFunction`.
5. **Bounded Evidence & Secret Retrieval (`Orchestrator Lambda`):**
   - *Read incident logs:* Queries `CloudWatch Logs (Demo)` using bounded `logs:FilterLogEvents`.
   - *Read token / GetParameter:* Fetches the GitHub fine-grained PAT from `SSM Parameter Store` (`SecureString`, `WithDecryption=true`, never logged).
6. **AI Analysis & Audit Trail (`Orchestrator Lambda` → `Amazon Bedrock` & `CloudWatch Logs (Orch)`):**
   - *Structured prompt:* Sends redacted, bounded evidence via Bedrock Converse API (`client.converse`) to generate a structured root cause, Terraform patch, test plan, and risk level.
   - *Audit logs:* Emits redacted structured JSON audit events with correlation ID (zero secrets) to `CloudWatch Logs (Orch)`.
7. **External Zone (`Orchestrator Lambda` ↔ `GitHub Repository` → `Human Reviewer`):**
   - *Read allowlist + Branch + commit + PR:* Reads only allowlisted files (`lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`), checks for duplicate branches/PRs, creates a remediation branch, commits the validated patch, and opens a Pull Request.
   - *Manual review:* A `Human Reviewer` inspects the root cause, evidence, Terraform diff, test plan, and risk before any manual merge or deployment (**no auto-merge / no auto-deploy**).

### Operational Hardening Layer (Implemented in Terraform)

In addition to the core flow shown in the diagram above, the deployed Terraform stack (`us-east-1`, 27 resources) includes production-safety guardrails verified in Sections `5.3` and `5.4`:

- **DynamoDB Coordination Table** (`prevent_destroy = true`) for conditional incident leases and durable `pr_create_pending` markers.
- **Two Separate Encrypted SQS Queues** (`EventBridge DLQ` and `Lambda Async Failure DLQ`) with **8 CloudWatch Alarms**, confirmed **SNS email alerts**, and a **`$10/month` AWS Budget**.
- **S3 Remote State Backend** (`terraform/bootstrap/`) with versioning, AES256 encryption, Public Access Block, TLS-only policy, and native S3 lockfile (`use_lockfile = true`).
