---
title: "Incident Trigger & Observability"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.4.1. </b> "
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

3. Open **CloudWatch → Alarms** in the AWS Console to verify all 8 alarms are configured with `Actions enabled` and actively monitor Lambda errors, async failures, EventBridge delivery, and DynamoDB throttling:

![AWS CloudWatch Console Showing All 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)

4. Open **Amazon EventBridge → Rules** (`us-east-1`) and verify `aws-self-healing-agent-demo-alarm-rule` is `Enabled` on the `default` event bus:

![AWS EventBridge Console Showing Enabled Alarm Rule](/images/5-workshop/H-LIVE-06_M-06_aws-console-eventbridge-rule.png)

5. Open **CloudWatch → Log groups** and confirm both `/aws/lambda/aws-self-healing-agent-demo` and `/aws/lambda/aws-self-healing-agent-orchestrator` exist with `1 week` retention:

![AWS CloudWatch Logs Console Showing Demo and Orchestrator Log Groups (1 Week Retention)](/images/5-workshop/H-LIVE-04_M-04_aws-console-log-groups.png)

6. Open **Amazon SQS → Queues** and verify both SSE-SQS encrypted queues (`orchestrator-async-failure-dlq` and `orchestrator-eventbridge-dlq`) remain cleanly isolated:

![AWS SQS Console Showing Both Distinct SSE-SQS Queues](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)
