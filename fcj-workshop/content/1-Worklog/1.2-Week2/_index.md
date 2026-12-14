---
title: "Week 2 Worklog"
date: 2026-12-14
weight: 2
chapter: false
pre: " <b> 1.2. </b> "
---

# WEEK 2 WORKLOG

**Reporting period:** 09/10/2026 – 16/10/2026

*Retrospective draft: please confirm that these activities and proposed day-level dates match your experience before submission.*

### Week 2 Objectives:

- Understand IAM roles and policies as the basis for least-privilege access.
- Learn how AWS Lambda logs and metrics provide evidence of a function failure.
- Follow how CloudWatch alarms and EventBridge can route an incident event to a response function.

### Tasks to be carried out this week:

Study the identity, monitoring, and event-routing services needed for the first version of the incident-detection flow.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Read the IAM introduction and review roles, policies, and permission evaluation.<br>  + Compare a human identity with a Lambda execution role.<br>  + Identify why the Orchestrator should receive only the permissions needed for its workflow. | 09/10/2026 | 09/10/2026 | [IAM User Guide](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html) · [Lambda execution role](https://docs.aws.amazon.com/lambda/latest/dg/lambda-intro-execution-role.html) |
| Day 3 | - Learn how Lambda writes invocation output to CloudWatch Logs and publishes metrics.<br>  + Locate the `Errors` metric and understand what a failed invocation looks like.<br>  + Distinguish a log message from a metric used for alerting. | 11/10/2026 | 11/10/2026 | [Monitoring Lambda functions](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-functions.html) · [CloudWatch Logs for Lambda](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs.html) |
| Day 4 | - Study CloudWatch alarm states and the conditions that move an alarm to `ALARM`.<br>  + Consider a Lambda `Errors` threshold as the project’s incident signal.<br>  + Note how alarm state changes are represented as events. | 12/10/2026 | 12/10/2026 | [CloudWatch alarm concepts](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) |
| Day 5 | - Review EventBridge event patterns and Lambda targets.<br>  + Sketch a rule that matches a specific alarm entering `ALARM`.<br>  + Consider how filtering avoids responding to unrelated alarms. | 15/10/2026 | 15/10/2026 | [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html) · [EventBridge targets](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-targets.html) |
| Day 6 | - Draw the first detection-and-routing sequence for the project.<br>  + Connect Lambda error → CloudWatch metric/alarm → EventBridge rule → Orchestrator Lambda.<br>  + List the event fields the response function should validate. | 16/10/2026 | 16/10/2026 | [Project Proposal](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.md) · [EventBridge event patterns](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-event-patterns.html) |

### Week 2 Achievements:

- Understood the distinct responsibilities of IAM, CloudWatch, and EventBridge in the incident workflow.
- Drafted a clear event path from a Lambda failure signal to a narrowly filtered orchestration trigger.
- Prepared to compare architecture options and investigate the AI-assisted remediation boundary in Week 3.

[← Week 1](../1.1-week1/) · [Week 3 →](../1.3-week3/)
