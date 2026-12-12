---
title: "Cost & Cleanup"
date: 2026-12-12
weight: 6
chapter: false
pre: " <b> 5.6. </b> "
---

## 1. Cost Profile & Guardrails

- **100% Serverless:** No EC2 instances, NAT Gateways, or idle load balancers. Idle cost is near `$0/day`.
- **CloudWatch Alarms:** 8 alarms sit within the AWS free tier allowance (10 alarms/month).
- **AWS Budget:** Configured at `$10 USD/month` with 80% actual and 100% forecast alerts sent to the confirmed operations email. *(Note: AWS Budgets are alert-only and do not automatically halt services.)*

![AWS Budgets Console Showing $10.00 Monthly Budget Healthy ($0.00 Spent)](/images/5-workshop/H-COST-01_M-19_aws-console-budget.png)

## 2. Protected Resources & Safe Decommission

{{% notice warning %}}
The DynamoDB coordination table (`aws-self-healing-agent-incident-coordination`), both SQS failure queues, and the bootstrap S3 state bucket have **`prevent_destroy = true`** (and `force_destroy = false` on S3). Do not remove these guards until all pending incidents, queue messages, and GitHub PRs are reconciled and backed up.
{{% /notice %}}

### Safe Cleanup Order (After Demo & Grading Complete)

1. Disable the EventBridge rule (`aws-self-healing-agent-demo-alarm-rule`) so no new invocations occur.
2. Reconcile any messages in both SQS queues and disposition any open Pull Requests on GitHub.
3. Rotate or revoke the temporary fine-grained GitHub PAT and delete the SSM parameter `/self-healing-agent/github-token`.
4. Only after owner approval, remove `prevent_destroy` in a reviewed change, run `terraform -chdir=terraform plan -destroy`, review the plan, and apply cleanup.
5. Retain or archive the S3 remote state bucket (`sh-tfstate-phuctien-us-east-1-2026`) per team retention policy before decommissioning `terraform/bootstrap/`.
