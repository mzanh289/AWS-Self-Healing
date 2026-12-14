---
title: "Week 4 Worklog"
date: 2026-12-14
weight: 4
chapter: false
pre: " <b> 1.4. </b> "
---

# WEEK 4 WORKLOG

**Reporting period:** 25 October 2026 – 01 November 2026

> ⚠️ **Note: Retrospective draft — please confirm before submission.** The activities and day-level dates below are a proposed reconstruction from the project scope and current artifacts, not contemporaneous daily records. Confirm that you personally completed them in this reporting period and adjust dates where needed.

### Week 4 Objectives:

Turn the initial idea into a clear MVP architecture and define the controlled incident scenario that will make the workflow repeatable.

Clarify the boundaries between fault generation, monitoring, event routing, orchestration, AI analysis, and human review.

### Tasks to be carried out this week:

Map the end-to-end components and define the inputs, outputs, and safety boundary for each. Select a deterministic Lambda configuration error as the demonstration incident.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 1 (confirm) | Break the proposed workflow into fault-injection, observability, event, orchestration, model, and change-control layers. | 25/10/2026 | 27/10/2026 | [Project architecture proposal](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.md) |
| Day 2 (confirm) | Specify the reproducible `REQUIRED_BUCKET` / `REQUIRED_BUKET` mismatch and expected Lambda `KeyError`. | 28/10/2026 | 30/10/2026 | [Demo Lambda](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/demo/handler.py) · [Terraform demo](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/demo_lambda.tf) |
| Day 3 (confirm) | Draft the CloudWatch Alarm → EventBridge → Orchestrator flow and list the information required for an incident record. | 31/10/2026 | 01/11/2026 | [CloudWatch alarm documentation](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) · [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html) |

### Week 4 Achievements:

**Provisional outcomes (confirm):** Defined a small, observable demonstration scenario and a component-level workflow. The chosen configuration mismatch produces a specific failure that can be linked to logs and source/IaC evidence, making the later remediation proposal easier to evaluate.

### References

- [AWS Self-Healing Agent Proposal](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.md)
- [Demo Lambda source](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/demo/handler.py)
- [Terraform demo Lambda definition](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/demo_lambda.tf)
- [CloudWatch alarm documentation](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html)
- [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html)

[← Week 3](../1.3-week3/) · [Week 5 →](../1.5-week5/)
