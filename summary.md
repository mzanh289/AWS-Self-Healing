# AWS Self-Healing Agent — FCAJ Project Summary

## 1. Problem Statement
In cloud-native serverless operations, small Infrastructure-as-Code or configuration mistakes—such as a misspelled Lambda environment variable (`REQUIRED_BUKET` instead of `REQUIRED_BUCKET`)—cause recurring runtime exceptions (`KeyError`). On-call engineers must manually detect alerts, query CloudWatch Logs, identify the offending file in Git, write a patch, and open a Pull Request, increasing Mean Time to Diagnosis (MTTD).

At the same time, allowing an AI system to push code directly to a production branch or mutate live cloud resources without approval introduces unacceptable operational and security risks (hallucinated edits, unintended resource deletion, or infinite remediation loops). Engineering teams need an automated, deterministic, and auditable incident-remediation pipeline that accelerates diagnosis and patch drafting while strictly preserving **human-in-the-loop** approval.

## 2. Proposed Solution
We designed and deployed **AWS Self-Healing Agent**, a 100% serverless, event-driven incident-remediation pipeline on AWS (`us-east-1`), provisioned entirely with **Terraform** (27 AWS resources + S3 remote state bootstrap with native S3 lockfile).

Core design principles aligned with the **AWS Well-Architected Framework**:
- **Operational Excellence:** Full Infrastructure-as-Code (`terraform/` + `terraform/bootstrap/`), structured JSON audit logs with correlation IDs, 8 CloudWatch Alarms, SNS email alerting, and 225 automated `pytest` unit/contract tests.
- **Security:** Least-privilege IAM execution roles separated for `Demo Lambda` and `Orchestrator Lambda`; fine-grained GitHub PAT stored encrypted in AWS Systems Manager Parameter Store (`SecureString`), decrypted only in memory; automatic secret/token redaction before LLM prompts and logs; 3-file edit allowlist; protected GitHub `main` branch (`Review required`, auto-merge disabled).
- **Reliability:** Atomic incident deduplication and conditional leases in Amazon DynamoDB (`prevent_destroy = true`); two isolated SSE-SQS encrypted Dead-Letter Queues (`eventbridge-dlq` and `async-failure-dlq`) to separate delivery failures from runtime failures.
- **Performance Efficiency:** Fully serverless, event-driven invocation (`CloudWatch Alarm -> EventBridge -> Lambda`) scaling automatically from zero with sub-minute triage latency.
- **Cost Optimization:** Zero always-on compute (no EC2, NAT Gateway, or ALB), 7-day CloudWatch Log retention, On-Demand DynamoDB, and a `$10.00/month` AWS Budget cap.

## 3. End-to-End Workflow
1. **Incident Trigger (`Demo Lambda`):** Invoking `aws-self-healing-agent-demo` triggers a controlled `KeyError` because `lambda/demo/handler.py` reads `os.environ["REQUIRED_BUCKET"]` while `terraform/demo_lambda.tf` intentionally defines `REQUIRED_BUKET`.
2. **Detection (`CloudWatch Logs & Alarm`):** The exception traceback is written to `/aws/lambda/aws-self-healing-agent-demo`, incrementing the Lambda `Errors` metric (`>= 1`) and transitioning the CloudWatch Alarm to `ALARM`.
3. **Event Routing (`Amazon EventBridge`):** The EventBridge rule (`aws-self-healing-agent-demo-alarm-rule`) matches the specific alarm entering `ALARM` and asynchronously invokes `aws-self-healing-agent-orchestrator` (with delivery failures routed to `eventbridge-dlq`).
4. **Coordination & Evidence Collection (`Orchestrator Lambda` + `DynamoDB` + `CloudWatch Logs` + `SSM`):**
   - Acquires an atomic conditional lease in DynamoDB (`aws-self-healing-agent-incident-coordination`) to prevent duplicate runs.
   - Queries recent error events from `CloudWatch Logs (Demo)` and redacts any sensitive tokens/credentials.
   - Retrieves the fine-grained GitHub PAT from SSM Parameter Store (`/self-healing-agent/github-token`, `SecureString`).
5. **AI Remediation Proposal (`Amazon Bedrock`):** Sends sanitized error logs and the 3 allowlisted repository files (`lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`) to Amazon Bedrock (`amazon.nova-lite-v1:0` via `client.converse`) to produce a structured JSON remediation proposal.
6. **Strict Validation & Pull Request (`GitHub Repository`):** Validates the proposed patch against allowlist and diff safety rules, records a `pr_create_pending` marker in DynamoDB, creates a dedicated remediation branch (`agent/incident-...`), commits the minimal `+1 / -1` fix, and opens a GitHub Pull Request.
7. **Human-in-the-Loop Approval:** The Pull Request enters `Review required` status on the protected `main` branch. A human engineer inspects the diff, root-cause explanation, and test plan before merging. Any async execution failures are isolated in `async-failure-dlq` and trigger SNS email alerts.

## 4. Additional (Optional)
- **Live AWS Verification Highlights:**
  - **Terraform State & Stack:** Deployed 6 bootstrap resources (`sh-tfstate-phuctien-us-east-1-2026` S3 bucket with versioning, AES256, Public Access Block, TLS-only policy) and 27 core serverless resources in `us-east-1`.
  - **Live Amazon Bedrock End-to-End Verification:** Verified the full live pipeline under `MODEL_MODE=bedrock` (`amazon.nova-lite-v1:0` in `us-east-1`). Triggering `Demo Lambda` fired the CloudWatch Alarm and EventBridge rule, invoking `Orchestrator Lambda` through all 8 stages (`RECEIVED -> VALIDATED -> EVIDENCE_COLLECTED -> MODEL_INVOKED (bedrock) -> MODEL_RESPONSE_VALIDATED -> BRANCH_CREATED -> COMMIT_CREATED -> PULL_REQUEST_CREATED`) in `11.5s` with zero retries, automatically opening **PR #2** (`https://github.com/PhucTien2103/AWS-Self-Healing/pull/2`, `+1 -1` diff on `terraform/demo_lambda.tf`, `Review required`, unmerged).
  - **Bilingual Workshop & Architecture:** Published bilingual (`EN / VI`) Hugo Workshop site (`https://mzanh289.github.io/AWS-Self-Healing/`) via GitHub Actions, accompanied by the editable draw.io AWS architecture diagram (`my_aws_architecture.xml`).
  - **Live End-to-End Demo Video:** https://youtu.be/ckeLggEkzhs (demonstrating live `Demo Lambda` `KeyError` -> CloudWatch Alarm -> EventBridge -> `Orchestrator Lambda` with `MODEL_MODE=bedrock` -> automated GitHub Pull Request with `Review required`).

## 5. Cost
All components are **100% serverless (pay-per-use)** in `us-east-1`. Estimated monthly cost for a workshop/demo workload (~250 Lambda invocations, ~50 incident runs, < 0.2 GB logs, < 5 MB S3 state) based on AWS Pricing Calculator rates:

| AWS Service | Monthly Usage Assumption | Pricing / Free Tier Basis (`us-east-1`) | Estimated Cost |
|---|---|---|---|
| AWS Lambda | 250 invocations, 256–512 MB RAM, ~3s avg | 1M requests & 400,000 GB-s/month Free Tier | $0.00 |
| Amazon CloudWatch Alarms | 8 standard metric alarms | 10 standard metric alarms/month Free Tier | $0.00 |
| Amazon CloudWatch Logs | < 0.2 GB ingested & stored (7-day retention) | 5 GB ingestion & 5 GB storage Free Tier | $0.00 |
| Amazon EventBridge | ~50 AWS service state-change events | AWS service events are free | $0.00 |
| Amazon DynamoDB | On-Demand, < 1,000 WCU/RCU, < 1 MB storage | 25 GB storage Free Tier; pay-per-request | $0.00 |
| Amazon SQS | 2 standard DLQ queues, < 100 messages | 1M requests/month Free Tier | $0.00 |
| Amazon SNS | < 50 email alerts | 1,000 email notifications/month Free Tier | $0.00 |
| SSM Parameter Store | 1 Standard `SecureString` parameter | Standard parameters are free | $0.00 |
| Amazon S3 (Terraform State) | < 5 MB versioned state, < 200 requests | $0.023/GB-month (Standard) | < $0.01 |
| Amazon Bedrock (`Nova Lite`) | ~50 runs (~2K input + 1K output tokens/run) | ~$0.06 / 1M input; ~$0.24 / 1M output tokens | < $0.02 |
| AWS Budgets | 1 monthly cost budget (`$10.00` cap) | First 2 action-free budgets are free | $0.00 |
| **Total Estimated Monthly Cost** | **Workshop & Demo Workload** | **100% Serverless** | **~$0.03 / month** |

**Actual Observed Cost:** `$0.00` spent out of the `$10.00/month` AWS Budget cap (`Healthy` status, with alert thresholds at 80% actual and 100% forecasted spend).
