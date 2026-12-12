---
title: "Verification & Testing"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

### Learning Objectives

By the end of this section, you will have verified:
- Controlled synthetic failure on `Demo Lambda` (`M-05`) and automatic `CloudWatch Alarm` → `EventBridge` → `Orchestrator Lambda` triggering (`M-06`).
- Live resource verification across Lambda, DynamoDB, all **8 CloudWatch Alarms**, confirmed SNS email alerts, and both distinct **SSE-SQS failure queues** (`M-04`, `M-08`, `M-10`, `M-19`).
- Transparent diagnosis of the AWS account-level Bedrock on-demand quota (`M-14`) and live end-to-end AWS → GitHub Pull Request creation (`M-17` via built-in `MODEL_MODE=mock`).

---

## 1. Trigger Synthetic Demo Lambda Failure (`M-05`)

Invoke `aws-self-healing-agent-demo` exactly once. Because Terraform intentionally configures `REQUIRED_BUKET` while `handler.py` reads `REQUIRED_BUCKET`, a controlled `KeyError` is the **expected PASS outcome**:

```powershell
aws lambda invoke --function-name aws-self-healing-agent-demo `
  --payload '{}' --cli-binary-format raw-in-base64-out demo_out.json
Get-Content demo_out.json
Remove-Item demo_out.json
```

**Expected output:** `"FunctionError": "Unhandled"` with `"errorType": "KeyError"` and `"errorMessage": "'REQUIRED_BUCKET'"`.

![Demo Lambda Synthetic KeyError Triggered](/images/5-workshop/H-LIVE-05_M-05_demo-lambda-error.png)

---

## 2. Verify Alarm Transition, EventBridge & Operational Resources (`M-04`, `M-06`, `M-08`, `M-10`, `M-19`)

Wait ~60 seconds for the `AWS/Lambda` `Errors` metric datapoint to cross threshold `>= 1`, then inspect the alarm state and live infrastructure:

```powershell
aws cloudwatch describe-alarms --alarm-names aws-self-healing-agent-demo-errors `
  --query "MetricAlarms[0].{Name:AlarmName,State:StateValue,Reason:StateReason}"
aws lambda get-function-configuration --function-name aws-self-healing-agent-orchestrator `
  --query "{State:State,Runtime:Runtime,Handler:Handler,Timeout:Timeout,Memory:MemorySize}"
aws dynamodb describe-table --table-name aws-self-healing-agent-incident-coordination `
  --query "Table.{Status:TableStatus,Encryption:SSEDescription.Status,Billing:BillingModeSummary.BillingMode}"
aws cloudwatch describe-alarms --alarm-name-prefix aws-self-healing-agent `
  --query "MetricAlarms[].{Name:AlarmName,State:StateValue}" --output table
```

### Live Observations Confirmed

- **`M-06` (Alarm & Routing):** `aws-self-healing-agent-demo-errors` transitioned `OK → ALARM`, EventBridge delivered to Orchestrator (`0` messages in `eventbridge-dlq`), and Orchestrator logged `RECEIVED → VALIDATED → EVIDENCE_COLLECTED` (11 Demo log lines + 3 allowlisted GitHub files read via SSM `SecureString`).
- **`M-08` & `M-10` (Retries & Dual SQS Isolation):** When Bedrock returned `ValidationException`, Lambda retried 2 times automatically and routed the exhausted event to `orchestrator-async-failure-dlq` (`1` message available), triggering `aws-self-healing-agent-orchestrator-async-failures` (`In alarm`) and delivering real SNS alert emails while `eventbridge-dlq` stayed at `0` messages (`OK`).

![CloudWatch Demo Alarm Transitioned to ALARM](/images/5-workshop/H-LIVE-06_M-06_cloudwatch-alarm-triggered.png)
![Live CLI Verification: Orchestrator, DynamoDB & 8 Alarms](/images/5-workshop/H-LIVE-04-08-19_M-04-M-08-M-19_resources-and-8-alarms.png)
![AWS CloudWatch Console Showing All 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)
![AWS SQS Console Showing Both Distinct SSE-SQS Queues](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)

---

## 3. Bedrock Account Quota Finding (`M-14`) & Live GitHub PR Verification (`M-17`)

{{% notice note %}}
**Transparent Lab Finding (`M-14`):** Running `aws service-quotas list-service-quotas --service-code bedrock --region us-east-1` confirmed that all on-demand quotas for `Amazon Nova Lite` (`requests per minute`, `tokens per minute`, `max tokens per day`) were set to **`0.0`** on the lab AWS account (`AWS Support Case 179701500300797` returned an automated temporary decline due to account history). Therefore, `M-14` (live Bedrock Converse) is accurately recorded as **`BLOCKED (AWS Account Quota = 0.0)`**.
{{% /notice %}}

To verify the remaining live **AWS → GitHub Pull Request** boundary end-to-end without misrepresenting Bedrock status:

1. Temporarily set `MODEL_MODE = "mock"` on `aws-self-healing-agent-orchestrator` (preserving all 18 environment variables) and invoke `aws-self-healing-agent-demo` once.
2. Within ~1–2 minutes, the live AWS pipeline (`Demo Lambda → CloudWatch Alarm → EventBridge → Orchestrator → DynamoDB Lease → SSM Token → Patch Validator → GitHub API`) opened **Pull Request #1** (`fix(aws-self-healing-agent-demo): align environment variable (20261212t041821z-eebb2471)`) on `PhucTien2103/AWS-Self-Healing` with:
   - Deterministic branch: `agent/incident-lambda-env-20261212t041821z-eebb2471` → `main`
   - Exact validated `+1 -1` diff on `terraform/demo_lambda.tf`: `- REQUIRED_BUKET` → `+ REQUIRED_BUCKET`
   - Status: `Open` / `Review required` (human-in-the-loop enforced; never auto-merged).
3. Immediately restore `MODEL_MODE = "bedrock"` so live Lambda configuration remains 100% aligned with Terraform HCL.

![Live GitHub Pull Request #1 Created by AWS Lambda (Mock Model Mode)](/images/5-workshop/H-LIVE-17_M-17_github-pr-list-mock-mode.png)
![Validated Terraform Diff (+1 -1) on terraform/demo_lambda.tf](/images/5-workshop/H-LIVE-17_M-17_github-pr-diff-mock-mode.png)

---

## 4. Acceptance Summary Matrix

| Test ID | Scope | Status | Evidence |
|---|---|---|---|
| `H-OFF-01/02`, `H-PKG-01` | Offline 225 pytest, Terraform fmt/validate, ZIP SHA-256 | **PASS** | Collected (`5.2`) |
| `M-01`, `M-16`, `H-GH-01` | IAM deployer identity, GitHub branch protection & PAT, SSM `SecureString` | **PASS** | Collected (`5.2`) |
| `M-02`, `M-03`, `H-APPLY-01` | S3 remote state bootstrap, backend lockfile, saved plan & 27-resource apply | **PASS** | Collected (`5.3`) |
| `M-04`, `M-05`, `M-06` | Live Python 3.12 Lambdas, synthetic KeyError, Alarm → EventBridge routing | **PASS** | Collected (`5.3`–`5.4`) |
| `M-08`, `M-10`, `M-19` | 2 async retries → SQS failure destination, 2 distinct SSE queues, 8 alarms + SNS | **PASS** | Collected (`5.3`–`5.4`) |
| `M-14` (`BR-01`) | Live Amazon Bedrock Converse (`amazon.nova-lite-v1:0`) | **BLOCKED** | AWS Account On-Demand Quota = `0.0` |
| `M-17` | Live AWS → GitHub PR `#1` (`+1 -1` diff, `Review required`, unmerged) | **PASS (Mock Mode)** | Collected (`5.4`); `MODEL_MODE` restored to `bedrock` |
