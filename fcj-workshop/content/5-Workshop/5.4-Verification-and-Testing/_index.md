---
title: "Verification & Testing"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

## 1. Trigger Synthetic Demo Lambda Failure (`M-05`)

Invoke `aws-self-healing-agent-demo` once to produce the intentional `KeyError: 'REQUIRED_BUCKET'` failure:

```powershell
aws lambda invoke --function-name aws-self-healing-agent-demo --payload '{}' --cli-binary-format raw-in-base64-out demo_out.json; Get-Content demo_out.json; Remove-Item demo_out.json
```

![Demo Lambda Synthetic KeyError Triggered](/images/5-workshop/H-LIVE-05_M-05_demo-lambda-error.png)

---

## 2. CloudWatch Alarm, EventBridge & Dual-Queue Verification (`M-06`, `M-08`, `M-10`, `M-19`)

Within ~1 minute, `aws-self-healing-agent-demo-errors` enters `ALARM`, EventBridge triggers `aws-self-healing-agent-orchestrator` (`0` messages in EventBridge DLQ), and the 8 CloudWatch Alarms + DynamoDB + both encrypted SQS queues are verified live:

![CloudWatch Demo Alarm Transitioned to ALARM](/images/5-workshop/H-LIVE-06_M-06_cloudwatch-alarm-triggered.png)
![Live CLI Verification: Orchestrator, DynamoDB & 8 Alarms](/images/5-workshop/H-LIVE-04-08-19_M-04-M-08-M-19_resources-and-8-alarms.png)
![AWS CloudWatch Console Showing All 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)
![AWS SQS Console Showing Both Distinct SSE-SQS Queues](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)

---

## 3. Bedrock Account Quota Finding (`M-14`) & Live AWS → GitHub PR Verification (`M-17`)

{{% notice note %}}
**Transparent Lab Finding (`M-14`):** On the lab AWS account, `aws service-quotas list-service-quotas --service-code bedrock --region us-east-1` showed `0.0` on-demand quota for Amazon Nova Lite (`AWS Support Case 179701500300797` temporarily declined due to account history). Therefore, `M-14` (live Bedrock Converse) remains `BLOCKED (AWS Account Quota = 0.0)`.
{{% /notice %}}

To verify the remaining live AWS → GitHub PR pipeline end-to-end without fabricating Bedrock results, `MODEL_MODE` was temporarily switched to the repository's built-in `"mock"` adapter, `Demo Lambda` was invoked once, and the live AWS pipeline automatically created **Pull Request #1** on `PhucTien2103/AWS-Self-Healing` (`Review required`, unmerged). Immediately afterward, `MODEL_MODE` was restored back to `"bedrock"`.

![Live GitHub Pull Request #1 Created by AWS Lambda (Mock Model Mode)](/images/5-workshop/H-LIVE-17_M-17_github-pr-list-mock-mode.png)
![Validated Terraform Diff (+1 -1) on terraform/demo_lambda.tf](/images/5-workshop/H-LIVE-17_M-17_github-pr-diff-mock-mode.png)
