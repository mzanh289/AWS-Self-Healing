---
title: "Cost & Cleanup"
date: 2026-12-12
weight: 6
chapter: false
pre: " <b> 5.6. </b> "
---

#### 1. Cost overview

+ **100% Serverless:** No EC2 instances, NAT Gateways, or idle load balancers, so idle cost is near `$0/day`.
+ **CloudWatch Alarms:** 8 metric alarms stay within the AWS Free Tier allowance (10 alarms/month).
+ **AWS Budget:** Set to `$10.00/month` with alerts at 80% actual and 100% forecasted spend (alerts only; Budgets do not stop services automatically).

![AWS Budgets Console Showing $10.00 Monthly Budget Healthy ($0.00 Spent)](/images/5-workshop/H-COST-01_M-19_aws-console-budget.png)

---

#### 2. Clean up resources safely

{{% notice warning %}}
The DynamoDB table (`aws-self-healing-agent-incident-coordination`), both SQS queues, and the S3 state bucket have `prevent_destroy = true` (and `force_destroy = false` on S3). Keep these protections enabled until all queue messages and open PRs are checked.
{{% /notice %}}

When you finish testing and grading:
1. Disable the EventBridge rule (`aws-self-healing-agent-demo-alarm-rule`) so no new Lambda runs are triggered.
2. Check any remaining messages in both SQS queues and close or disposition test Pull Requests on GitHub.
3. Revoke the temporary fine-grained GitHub PAT and delete `/self-healing-agent/github-token` in SSM Parameter Store.
4. Remove `prevent_destroy` in a reviewed change, run `terraform -chdir=terraform plan -destroy`, review the plan, and apply cleanup.
5. Back up or retain the S3 remote state bucket (`sh-tfstate-phuctien-us-east-1-2026`) before removing `terraform/bootstrap/`.
