---
title: "Week 2 Worklog"
date: 2026-12-14
weight: 2
chapter: false
pre: " <b> 1.2. </b> "
---

# WEEK 2 WORKLOG

**Reporting period:** 09 October 2026 – 16 October 2026

> ⚠️ **Note: Retrospective draft — please confirm before submission.** The activities and day-level dates below are a proposed reconstruction from the project scope and current artifacts, not contemporaneous daily records. Confirm that you personally completed them in this reporting period and adjust dates where needed.

### Week 2 Objectives:

Study IAM as the foundation for controlled access, then learn how CloudWatch and EventBridge can turn service signals into event-driven actions.

Relate monitoring and event routing to the project’s goal of detecting a Lambda incident and starting a bounded response.

### Tasks to be carried out this week:

Review IAM identities and permissions, CloudWatch logs and alarms, and EventBridge rules. Sketch how an alarm state change could trigger a Lambda function.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 1 (confirm) | Compare IAM users, roles, and policies; note why a workload should use a scoped execution role. | 09/10/2026 | 11/10/2026 | [IAM User Guide](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html) |
| Day 2 (confirm) | Review CloudWatch Logs and Lambda metrics; trace how an exception can be observed through log entries and the `Errors` metric. | 12/10/2026 | 14/10/2026 | [Lambda monitoring](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-functions.html) |
| Day 3 (confirm) | Read about CloudWatch alarms and EventBridge event patterns; draw a first-pass alarm-to-Lambda trigger flow. | 15/10/2026 | 16/10/2026 | [CloudWatch alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) · [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html) |

### Week 2 Achievements:

**Provisional outcomes (confirm):** Clarified the distinct roles of permission control, operational visibility, and event routing. The resulting concept—observe an error, change alarm state, and respond to a matching event—sets up the architecture research in Week 3.

### References

- [AWS IAM User Guide](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html)
- [Monitoring and observability for Lambda](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-functions.html)
- [CloudWatch alarm concepts](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html)
- [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html)

[← Week 1](../1.1-week1/) · [Week 3 →](../1.3-week3/)
