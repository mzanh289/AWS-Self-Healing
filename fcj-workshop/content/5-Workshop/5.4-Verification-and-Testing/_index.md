---
title: "Verification & Testing"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

#### 1. Trigger the intentional error in Demo Lambda (`M-05`)

Invoke `aws-self-healing-agent-demo` once. Because `REQUIRED_BUKET` is misspelled on purpose in Terraform, seeing `KeyError: 'REQUIRED_BUCKET'` confirms the synthetic failure works:

```powershell
aws lambda invoke --function-name aws-self-healing-agent-demo `
  --payload '{}' --cli-binary-format raw-in-base64-out demo_out.json
Get-Content demo_out.json
Remove-Item demo_out.json
```

Confirm the response includes `"FunctionError": "Unhandled"` and `"errorType": "KeyError"`:

![Demo Lambda Synthetic KeyError Triggered](/images/5-workshop/H-LIVE-05_M-05_demo-lambda-error.png)

---

#### 2. Verify Alarm transition, EventBridge, Logs, and SQS queues (`M-04`, `M-06`, `M-08`, `M-10`, `M-19`)

1. Wait ~60 seconds, then query `aws-self-healing-agent-demo-errors` to verify it transitioned from `OK` to `ALARM`:

```powershell
aws cloudwatch describe-alarms --alarm-names aws-self-healing-agent-demo-errors `
  --query "MetricAlarms[0].{Name:AlarmName,State:StateValue,Reason:StateReason}"
```

![CloudWatch Demo Alarm Transitioned to ALARM](/images/5-workshop/H-LIVE-06_M-06_cloudwatch-alarm-triggered.png)

2. Run read-only CLI checks to confirm the live Orchestrator runtime (`python3.12`, `120s`, `256MB`), DynamoDB encryption (`ENABLED`, `PAY_PER_REQUEST`), and all 8 CloudWatch Alarms:

```powershell
aws lambda get-function-configuration --function-name aws-self-healing-agent-orchestrator `
  --query "{State:State,Runtime:Runtime,Handler:Handler,Timeout:Timeout,Memory:MemorySize}"
aws dynamodb describe-table --table-name aws-self-healing-agent-incident-coordination `
  --query "Table.{Status:TableStatus,Encryption:SSEDescription.Status,Billing:BillingModeSummary.BillingMode}"
aws cloudwatch describe-alarms --alarm-name-prefix aws-self-healing-agent `
  --query "MetricAlarms[].{Name:AlarmName,State:StateValue}" --output table
```

![Live CLI Verification: Orchestrator, DynamoDB & 8 Alarms](/images/5-workshop/H-LIVE-04-08-19_M-04-M-08-M-19_resources-and-8-alarms.png)

3. Open **CloudWatch → Alarms** in the AWS Console to verify all 8 alarms are configured with `Actions enabled` and notice `aws-self-healing-agent-orchestrator-async-failures` entering `In alarm` after 2 retries exhausted on the Bedrock quota error:

![AWS CloudWatch Console Showing All 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)

4. Open **Amazon EventBridge → Rules** (`us-east-1`) and verify `aws-self-healing-agent-demo-alarm-rule` is `Enabled` on the `default` event bus:

![AWS EventBridge Console Showing Enabled Alarm Rule](/images/5-workshop/H-LIVE-06_M-06_aws-console-eventbridge-rule.png)

5. Open **CloudWatch → Log groups** and confirm both `/aws/lambda/aws-self-healing-agent-demo` and `/aws/lambda/aws-self-healing-agent-orchestrator` exist with `1 week` retention. Orchestrator logs recorded `RECEIVED → VALIDATED → EVIDENCE_COLLECTED` (11 Demo log lines + 3 allowlisted GitHub files fetched via SSM `SecureString`):

![AWS CloudWatch Logs Console Showing Demo and Orchestrator Log Groups (1 Week Retention)](/images/5-workshop/H-LIVE-04_M-04_aws-console-log-groups.png)

6. Open **Amazon SQS → Queues** and verify both SSE-SQS encrypted queues remain isolated: `orchestrator-async-failure-dlq` holds `1` message from the exhausted handler retries while `orchestrator-eventbridge-dlq` remains at `0` messages:

![AWS SQS Console Showing Both Distinct SSE-SQS Queues](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)

---

#### 3. Bedrock quota check (`M-14`) and live GitHub PR test (`M-17`)

{{% notice note %}}
Running `aws service-quotas list-service-quotas --service-code bedrock --region us-east-1` showed that all on-demand quotas for `Amazon Nova Lite` were `0.0` on our lab account (`AWS Support Case 179701500300797` was temporarily declined due to account history). Because of this, `M-14` (live Bedrock Converse) is recorded as `BLOCKED (AWS Account Quota = 0.0)`.
{{% /notice %}}

To verify the rest of the live AWS-to-GitHub PR pipeline:

1. Temporarily set `MODEL_MODE = "mock"` on `aws-self-healing-agent-orchestrator` (preserving all 18 environment variables) and invoke `aws-self-healing-agent-demo` once.
2. Wait 1–2 minutes and open the **Pull requests** tab of `PhucTien2103/AWS-Self-Healing`. Confirm **Pull Request #1** (`fix(aws-self-healing-agent-demo): align environment variable (20261212t041821z-eebb2471)`) is opened automatically with `Review required` (not auto-merged):

![Live GitHub Pull Request #1 Created by AWS Lambda (Mock Model Mode)](/images/5-workshop/H-LIVE-17_M-17_github-pr-list-mock-mode.png)

3. Open **PR #1 → Files changed** and verify the exact `+1 -1` Terraform patch on `terraform/demo_lambda.tf` (`- REQUIRED_BUKET` → `+ REQUIRED_BUCKET`) on deterministic branch `agent/incident-lambda-env-20261212t041821z-eebb2471`. Immediately switch `MODEL_MODE` back to `"bedrock"` afterward:

![Validated Terraform Diff (+1 -1) on terraform/demo_lambda.tf](/images/5-workshop/H-LIVE-17_M-17_github-pr-diff-mock-mode.png)

---

#### 4. Test results summary

| Test ID | Scope | Status | Evidence |
|---|---|---|---|
| `H-OFF-01/02`, `H-PKG-01` | Offline 225 pytest, Terraform fmt/validate, ZIP SHA-256 | **PASS** | Section `5.2` |
| `M-01`, `M-16`, `H-GH-01` | IAM deployer, GitHub branch protection & PAT, SSM `SecureString` | **PASS** | Section `5.2` |
| `M-02`, `M-03`, `H-APPLY-01` | S3 remote state, lockfile, saved plan & 27-resource apply | **PASS** | Section `5.3` |
| `M-04`, `M-05`, `M-06` | Python 3.12 Lambdas, Demo KeyError, Alarm → EventBridge, Log Groups | **PASS** | Section `5.3`–`5.4` |
| `M-08`, `M-10`, `M-19` | 2 async retries → SQS failure DLQ, 2 SSE queues, 8 alarms + SNS + Budget | **PASS** | Section `5.3`–`5.6` |
| `M-14` (`BR-01`) | Live Amazon Bedrock Converse (`amazon.nova-lite-v1:0`) | **BLOCKED** | AWS Account On-Demand Quota = `0.0` |
| `M-17` | Live AWS → GitHub PR `#1` (`+1 -1` diff, `Review required`) | **PASS (Mock Mode)** | Section `5.4` (`MODEL_MODE` restored to `bedrock`) |
