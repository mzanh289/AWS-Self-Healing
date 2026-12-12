---
title: "Proposal"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 2. </b> "
---

# AWS Self-Healing Agent
## An Event-Driven AWS Serverless Architecture for Human-in-the-Loop Incident Remediation

### 1. Executive Summary
**AWS Self-Healing Agent** is an event-driven serverless incident-remediation platform deployed on AWS (`us-east-1`) and managed entirely through Terraform. When a monitored AWS Lambda workload fails due to a configuration defect, the platform automatically captures the CloudWatch Alarm transition, gathers sanitized error logs, invokes **Amazon Bedrock** (`amazon.nova-lite-v1:0`) to synthesize a minimal remediation patch, enforces strict allowlist and safety validation, and opens a **GitHub Pull Request** against a protected `main` branch (`Review required`). The architecture achieves near-zero idle cost (`~$0.03/month`), full auditability, and strict human-in-the-loop governance.

---

### 2. Problem Statement

#### What Is the Problem?
In cloud-native serverless operations, minor Infrastructure-as-Code or configuration regressions—such as a misspelled environment variable (`REQUIRED_BUKET` instead of `REQUIRED_BUCKET`)—cause recurring Lambda runtime exceptions (`KeyError`). On-call engineers must manually detect alerts, inspect CloudWatch Logs, locate the offending file in Git, author a patch, and create a Pull Request. Conversely, granting an AI agent unrestricted permission to merge directly into `main` or mutate live AWS resources introduces severe operational and security risks.

#### The Solution
The system deploys an automated, bounded remediation pipeline using **AWS Lambda**, **Amazon CloudWatch**, **Amazon EventBridge**, **Amazon DynamoDB**, **AWS Systems Manager Parameter Store**, **Amazon Bedrock**, **Amazon SQS**, **Amazon SNS**, **Amazon S3**, and **AWS Budgets**. Incidents are deduplicated via DynamoDB conditional leases, secrets are stored encrypted in SSM `SecureString` and redacted from logs/prompts, edits are restricted to a 3-file allowlist, and all proposed fixes are delivered exclusively as GitHub Pull Requests requiring manual human approval.

#### Benefits and Return on Investment
- **Faster Triage (MTTD):** Automatically correlates alarms, stack traces, and allowlisted source files within seconds of failure.
- **Zero-Risk Governance:** Preserves mandatory human review (`Review required`, auto-merge disabled) while eliminating repetitive manual log digging and PR boilerplate.
- **Minimal Operating Cost:** 100% serverless pay-per-use architecture estimated at `~$0.03/month` (`~$0.36/year`) under workshop workload assumptions, with `$0.00` actual spend observed in AWS Budgets.

---

### 3. Solution Architecture

![AWS Self-Healing Architecture](/images/5-workshop/my_aws_architecture.png)

*Editable draw.io source: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml)*

#### AWS Services Used
- **AWS Lambda (Demo & Orchestrator):** Hosts the monitored workload (`demo`) and the event-driven remediation controller (`orchestrator`, Python 3.12).
- **Amazon CloudWatch Logs & Alarms:** Stores structured JSON logs (7-day retention) and monitors `Errors`, `Throttles`, `Duration`, and DLQ depth via 8 metric alarms.
- **Amazon EventBridge:** Captures Demo Lambda alarm transitions to `ALARM` and asynchronously invokes the Orchestrator Lambda.
- **Amazon DynamoDB:** Coordinates incident deduplication and atomic conditional leases (`aws-self-healing-agent-incident-coordination`, `prevent_destroy = true`).
- **AWS Systems Manager Parameter Store:** Stores the fine-grained GitHub PAT as an encrypted `SecureString` (`/self-healing-agent/github-token`), decrypted in memory only.
- **Amazon Bedrock:** Generates structured JSON remediation proposals via `client.converse` (`amazon.nova-lite-v1:0`).
- **Amazon SQS & Amazon SNS:** Isolates EventBridge delivery failures (`eventbridge-dlq`) and Lambda async failures (`async-failure-dlq`) with email notifications via SNS.
- **Amazon S3 & AWS Budgets:** Stores versioned, AES256-encrypted, TLS-only Terraform remote state (`use_lockfile = true`) and tracks monthly spend against a `$10.00/month` budget cap.

#### Component Design
- **Fault Injection & Monitoring:** `Demo Lambda` reads `os.environ["REQUIRED_BUCKET"]` while Terraform configures `REQUIRED_BUKET`, producing a deterministic `KeyError` that triggers the CloudWatch Alarm.
- **Event Routing & Resilience:** `EventBridge` routes alarm state changes to `Orchestrator Lambda`, backed by two SSE-SQS encrypted Dead-Letter Queues and SNS email alerts.
- **Evidence Collection & Security:** `Orchestrator Lambda` acquires a DynamoDB lease, queries `CloudWatch Logs (Demo)`, redacts sensitive tokens, and fetches only the 3 allowlisted files (`lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`).
- **Patch Synthesis & Review:** `Amazon Bedrock` proposes a minimal JSON fix; the strict patch validator checks allowlist and diff constraints before opening a GitHub Pull Request on a dedicated branch (`agent/incident-...`) for manual human approval.

---

### 4. Technical Implementation

#### Implementation Phases
1. **Architecture & Safety Design:** Define the serverless event flow, Well-Architected guardrails, draw.io architecture diagram, and Terraform module boundaries.
2. **Core Application & Automated Testing:** Implement `Demo Lambda`, `Orchestrator Lambda` (log redaction, DynamoDB lease manager, Bedrock client, strict patch validator, GitHub PR client), and 225 offline `pytest` unit/contract tests.
3. **Infrastructure-as-Code & AWS Provisioning:** Bootstrap the S3 remote state bucket (`terraform/bootstrap/`, 6 resources), store the fine-grained GitHub PAT in SSM `SecureString`, deploy the 27 core AWS resources in `us-east-1`, and confirm SNS email subscriptions.
4. **Live End-to-End Verification & Documentation:** Trigger synthetic incidents, verify alarms, DLQs, SNS alerts, Bedrock quota behavior, and live GitHub PR #1 creation (`Review required`), then publish the bilingual FCJ Workshop via GitHub Actions.

#### Technical Requirements
- **Cloud & IaC Toolchain:** Terraform `>= 1.10` (native S3 lockfile `use_lockfile = true`), AWS CLI v2, Python `3.12`, `pytest`, and least-privilege IAM roles (`Demo Lambda Role` and `Orchestrator Role`).
- **GitHub Security Controls:** Isolated test repository with branch protection enabled on `main` (Pull Request + 1 approval required) and a fine-grained PAT scoped strictly to `Contents (R/W)`, `Pull requests (R/W)`, and `Metadata (R)`.
- **Observability & Auditability:** Structured JSON logs with correlation IDs across every lifecycle state (`RECEIVED -> VALIDATED -> EVIDENCE_COLLECTED -> PR_CREATED`).

---

### 5. Timeline & Milestones

| Phase | Timeline | Key Milestones & Deliverables |
|---|---|---|
| **Phase 1: Research & Design** | Weeks 1–3 | Problem scoping, AWS Well-Architected Serverless design, draw.io diagram (`my_aws_architecture.xml`), and Terraform layout. |
| **Phase 2: Development & Offline Tests** | Weeks 4–6 | Demo & Orchestrator Lambda implementation, deterministic ZIP packaging script, and 225 passing `pytest` tests. |
| **Phase 3: AWS Bootstrap & Deployment** | Weeks 7–9 | S3 remote state bootstrap (6 resources), SSM `SecureString`, live deployment of 27 AWS resources in `us-east-1`, and SNS subscription confirmation. |
| **Phase 4: Live Verification & Evidence** | Weeks 10–11 | Synthetic `KeyError` verification, CloudWatch/EventBridge/DynamoDB/SQS/SNS validation, Bedrock quota audit, and live GitHub PR #1 (`Review required`). |
| **Phase 5: Workshop & Handover** | Week 12 | Bilingual (`EN / VI`) Hugo Workshop site deployed via GitHub Actions, AWS Pricing Calculator cost breakdown, handover package, and clean-up guide. |

---

### 6. Budget Estimation

Estimated monthly infrastructure cost in `us-east-1` based on **AWS Pricing Calculator** rates for a workshop/demo workload (~250 Lambda invocations/month, ~50 incident triage runs, < 0.2 GB logs, < 5 MB S3 state):

| AWS Service | Monthly Usage Assumption | Pricing / Free Tier Basis (`us-east-1`) | Estimated Cost |
|---|---|---|---|
| **AWS Lambda** | 250 invocations, 256–512 MB RAM, ~3s avg | 1M requests & 400,000 GB-s/month Free Tier | **$0.00** |
| **Amazon CloudWatch Alarms** | 8 standard metric alarms | 10 standard metric alarms/month Free Tier | **$0.00** |
| **Amazon CloudWatch Logs** | < 0.2 GB ingested & stored (7-day retention) | 5 GB ingestion & 5 GB storage Free Tier | **$0.00** |
| **Amazon EventBridge** | ~50 AWS service state-change events | AWS service events are free | **$0.00** |
| **Amazon DynamoDB** | On-Demand, < 1,000 WCU/RCU, < 1 MB storage | 25 GB storage Free Tier; pay-per-request | **$0.00** |
| **Amazon SQS** | 2 standard queues, < 100 messages | 1M requests/month Free Tier | **$0.00** |
| **Amazon SNS** | < 50 email alerts | 1,000 email notifications/month Free Tier | **$0.00** |
| **SSM Parameter Store** | 1 Standard `SecureString` parameter | Standard parameters are free | **$0.00** |
| **Amazon S3 (Remote State)** | < 5 MB versioned state, < 200 requests | $0.023/GB-month (Standard) | **< $0.01** |
| **Amazon Bedrock (`Nova Lite`)** | ~50 runs (~2K input + 1K output tokens/run) | ~$0.06 / 1M input; ~$0.24 / 1M output tokens | **< $0.02** |
| **AWS Budgets** | 1 monthly cost budget (`$10.00` ceiling) | First 2 action-free budgets are free | **$0.00** |
| **Total Estimated Cost** | **100% Serverless (no EC2 / NAT / ALB)** | **Monthly / 12-Month Projection** | **~$0.03/mo (~$0.36/yr)** |

*Actual observed spend during live deployment and end-to-end verification in AWS Budgets: **$0.00** (monthly budget alert ceiling: **$10.00** at 80% actual and 100% forecasted spend).*

---

### 7. Risk Assessment

#### Risk Matrix & Mitigation Strategies

| Risk | Impact | Likelihood | Mitigation Strategy |
|---|---|---|---|
| **Unsafe or Hallucinated AI Patch** | High | Medium | Restrict edits to a 3-file allowlist, enforce strict diff/syntax validation, prohibit auto-merge, and protect `main` with mandatory human review (`Review required`). |
| **Bedrock Account Quota = 0 / Throttling** | Medium | Medium | Audit quotas early via AWS Service Quotas; isolate async failures in `orchestrator-async-failure-dlq` with SNS email alerts; validate PR flow transparently via built-in `MODEL_MODE=mock` when quota is blocked, then restore `MODEL_MODE=bedrock`. |
| **Secret Exposure (GitHub PAT / Account IDs)** | High | Low | Store PAT solely in SSM `SecureString`, redact tokens/credentials before LLM prompts and logs, and scope the fine-grained PAT to a single isolated test repository. |
| **Duplicate Incident Loops** | Medium | Low | Enforce DynamoDB conditional leases (`incident_id` partition key) and `pr_create_pending` markers to block concurrent duplicate PR creation. |
| **Unexpected AWS Cost Overrun** | Low | Low | Maintain 100% serverless services, 7-day log retention, On-Demand DynamoDB, and `$10.00/month` AWS Budget alerts. |

#### Contingency Plan
- If automated remediation encounters repeated failures, disable the EventBridge rule (`aws-self-healing-agent-demo-alarm-rule`) immediately to halt automated invocations while inspecting `async-failure-dlq` messages and CloudWatch audit logs.
- Use versioned Terraform remote state in S3 (`sh-tfstate-phuctien-us-east-1-2026`) to audit, roll back, or cleanly destroy non-protected resources on demand.

---

### 8. Expected Outcomes

- **Technical Improvements:** Replaces manual CloudWatch log triage and ad-hoc PR creation with a repeatable, event-driven, sub-minute serverless workflow verified by 225 automated tests and live AWS Console evidence.
- **Long-Term Value:** Establishes a reusable, Well-Architected Terraform blueprint for AI-assisted cloud operations (AIOps) with strict security guardrails—easily extensible to additional Lambda services, multi-file remediation policies, or enterprise CI/CD pipelines without sacrificing human oversight.
