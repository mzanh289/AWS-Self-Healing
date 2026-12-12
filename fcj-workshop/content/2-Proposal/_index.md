---
title: "Proposal"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 2. </b> "
---

# Project Proposal — AWS Self-Healing Agent

### 1. Solution Overview
**AWS Self-Healing Agent** is an event-driven serverless incident-remediation system deployed on AWS (`us-east-1`) and provisioned entirely through Terraform. When a monitored AWS Lambda function fails due to a configuration defect, the pipeline automatically captures the alarm transition, collects sanitized error logs, invokes **Amazon Bedrock** (`amazon.nova-lite-v1:0`) to synthesize a minimal fix proposal, validates the patch against strict allowlist rules, and opens a **GitHub Pull Request** for mandatory human review.

---

### 2. Objectives & Scope

#### Objectives
- **Accelerate Mean Time to Diagnosis (MTTD):** Automatically correlate CloudWatch Alarms, error stack traces, and allowlisted source files within seconds of failure.
- **Enforce Human-in-the-Loop Governance:** Generate auditable Pull Requests against a protected `main` branch (`Review required`) while strictly prohibiting autonomous merge or auto-deployment.
- **Demonstrate AWS Well-Architected Serverless Design:** Implement least-privilege IAM, idempotent incident coordination in DynamoDB, separate Dead-Letter Queues (SQS), encrypted secret storage (SSM Parameter Store `SecureString`), and proactive budget controls (`$10.00/month`).

#### Scope
- **In Scope:** End-to-end serverless remediation pipeline (27 Terraform-managed AWS resources + S3 remote state bootstrap), synthetic `KeyError` fault scenario (`REQUIRED_BUCKET` vs. `REQUIRED_BUKET`), 225 automated offline unit/contract tests (`pytest`), isolated GitHub test repository PR workflow, and bilingual (`EN / VI`) FCJ Workshop documentation.
- **Out of Scope:** Unattended production auto-merging, automatic `terraform apply` from Lambda, multi-region active-active failover, and arbitrary repository-wide code rewrites outside the 3-file allowlist.

---

### 3. Problem Statement
In cloud-native serverless operations, minor configuration regressions—such as misspelled environment variables in Infrastructure-as-Code (`REQUIRED_BUKET` instead of `REQUIRED_BUCKET`)—frequently trigger runtime exceptions (`KeyError`). On-call engineers must manually notice the alert, search CloudWatch Logs, locate the offending file in Git, craft a patch, and open a Pull Request.

Conversely, allowing an AI agent to push directly to `main` or mutate live AWS resources introduces severe operational and security risks (hallucinated patches, unintended deletions, or infinite remediation loops). Teams require a **deterministic, bounded, and auditable workflow** that automates triage and patch drafting while keeping final approval strictly in human hands.

---

### 4. Preliminary Solution Architecture

![AWS Self-Healing Architecture](/images/5-workshop/my_aws_architecture.png)

*Editable draw.io source: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml)*

#### Core AWS Services & Responsibilities

| Service | Role in Architecture |
|---|---|
| **AWS Lambda (Demo & Orchestrator)** | Runs the monitored workload (`demo`) and the event-driven remediation controller (`orchestrator`, Python 3.12). |
| **Amazon CloudWatch Logs & Alarms** | Captures structured JSON logs (7-day retention) and monitors `Errors`, `Throttles`, `Duration`, and DLQ depth via 8 metric alarms. |
| **Amazon EventBridge** | Matches the Demo Lambda alarm state transition to `ALARM` and asynchronously triggers the Orchestrator Lambda. |
| **Amazon DynamoDB** | Enforces incident deduplication and atomic conditional leases (`aws-self-healing-agent-incident-coordination`, `prevent_destroy = true`). |
| **AWS Systems Manager Parameter Store** | Stores the fine-grained GitHub PAT as an encrypted `SecureString` (`/self-healing-agent/github-token`), decrypted in memory only. |
| **Amazon Bedrock** | Generates structured JSON remediation proposals via `client.converse` (`amazon.nova-lite-v1:0`). |
| **Amazon SQS & Amazon SNS** | Separates EventBridge delivery failures (`eventbridge-dlq`) and Lambda async failures (`async-failure-dlq`) with email notifications via SNS. |
| **Amazon S3 & AWS Budgets** | Stores versioned, TLS-only Terraform remote state (`use_lockfile = true`) and tracks monthly spend against a `$10.00/month` ceiling. |

---

### 5. Implementation Plan & Timeline

| Phase | Timeline | Key Activities & Deliverables |
|---|---|---|
| **Phase 1: Foundation & Design** | Weeks 1–3 | Define incident scope, Well-Architected Serverless design, draw.io architecture diagram, and Terraform module structure. |
| **Phase 2: Core Pipeline & Testing** | Weeks 4–6 | Implement Demo Lambda, Orchestrator Lambda (log redaction, DynamoDB lease, strict patch validator, GitHub PR client), and 225 `pytest` contract tests. |
| **Phase 3: AWS Bootstrap & Deployment** | Weeks 7–9 | Provision S3 remote state bootstrap (`terraform/bootstrap/`), configure SSM `SecureString` and least-privilege IAM, deploy 27 live AWS resources in `us-east-1`, and confirm SNS alerts. |
| **Phase 4: Live Verification & Evidence** | Weeks 10–11 | Trigger synthetic `KeyError`, verify CloudWatch Alarms, EventBridge, DynamoDB, SQS DLQs, SNS emails, Bedrock quota handling, and live GitHub PR #1 creation (`Review required`). |
| **Phase 5: Workshop & Handover** | Week 12 | Publish bilingual (`EN / VI`) Hugo Workshop via GitHub Actions, finalize cost analysis, handover package, and clean-up procedures. |

---

### 6. Cost Estimation (AWS Pricing Calculator — `us-east-1`)

Estimated monthly cost for a workshop/demo workload (~200 Lambda invocations/month, ~50 incident triage runs, < 1 GB logs, < 50 MB S3 state):

| AWS Service | Usage Assumption (Monthly) | Free Tier / Pricing Basis (`us-east-1`) | Estimated Monthly Cost |
|---|---|---|---|
| **AWS Lambda** | 250 requests, 256–512 MB RAM, ~3s avg | 1M requests & 400,000 GB-seconds/month Free Tier | **$0.00** |
| **Amazon CloudWatch Alarms** | 8 standard metric alarms | 10 standard metric alarms/month Free Tier | **$0.00** |
| **Amazon CloudWatch Logs** | < 0.2 GB ingested & stored (7-day retention) | 5 GB ingestion & 5 GB storage Free Tier | **$0.00** |
| **Amazon EventBridge** | ~50 AWS service state-change events | AWS service events are free | **$0.00** |
| **Amazon DynamoDB** | On-Demand, < 1,000 WCU/RCU, < 1 MB storage | 25 GB storage Free Tier; negligible on-demand units | **$0.00** |
| **Amazon SQS** | 2 standard queues, < 100 messages | 1M requests/month Free Tier | **$0.00** |
| **Amazon SNS** | < 50 email notifications | 1,000 email notifications/month Free Tier | **$0.00** |
| **SSM Parameter Store** | 1 Standard `SecureString` parameter | Standard parameters & throughput are free | **$0.00** |
| **Amazon S3 (Terraform State)** | < 5 MB versioned state files, < 200 requests | $0.023/GB-month (Standard) | **< $0.01** |
| **Amazon Bedrock (`Nova Lite`)** | ~50 runs (~2K input + 1K output tokens/run) | ~$0.06 / 1M input tokens; ~$0.24 / 1M output tokens | **< $0.02** |
| **AWS Budgets** | 1 monthly cost budget (`$10.00` cap) | First 2 action-free budgets are free | **$0.00** |
| **Total Estimated Cost** | **Idle & Workshop Verification** | **100% Serverless (no EC2 / NAT Gateway / ALB)** | **~$0.03 / month** |

*Observed actual spend during live deployment and end-to-end verification in AWS Budgets: **$0.00** (budget ceiling set at **$10.00/month** with alerts at 80% actual and 100% forecasted spend).*

---

### 7. Risks & Mitigation

| Risk | Impact | Mitigation Strategy |
|---|---|---|
| **Unsafe or Hallucinated AI Patch** | High | Restrict edits to a 3-file allowlist, enforce strict diff/syntax validation, prohibit auto-merge, and protect `main` with mandatory human review (`Review required`). |
| **Amazon Bedrock Account Quota = 0 / Throttling** | Medium | Verify quotas via AWS Service Quotas early; isolate failures via `orchestrator-async-failure-dlq` + SNS alerts; support deterministic `MODEL_MODE=mock` strictly for isolated end-to-end PR verification and restore `MODEL_MODE=bedrock` immediately afterward. |
| **Secret Exposure (GitHub PAT / Account IDs)** | High | Store GitHub PAT exclusively in SSM `SecureString`, redact tokens/keys before sending prompts or writing logs, and use least-privilege fine-grained PAT scoped to a single isolated test repository. |
| **Duplicate Incident Loops** | Medium | Use DynamoDB conditional leases (`incident_id` partition key) and `pr_create_pending` markers so concurrent retries cannot open duplicate PRs. |
| **Unexpected AWS Cost Overrun** | Low | Maintain 100% serverless architecture, enforce 7-day CloudWatch log retention, configure `$10.00/month` AWS Budget alerts, and follow the documented clean-up checklist. |
