---
title: "Week 4 Worklog"
date: 2026-12-14
weight: 4
chapter: false
pre: " <b> 1.4. </b> "
---

# WEEK 4 WORKLOG

**Reporting period:** 25/10/2026 – 01/11/2026

*Retrospective draft: please confirm that these activities and proposed day-level dates match your experience before submission.*

### Week 4 Objectives:

- Turn the initial proposal into a component-level system architecture.
- Define a deterministic Lambda failure that can be linked to logs and infrastructure configuration.
- Specify the inputs and outputs between monitoring, event routing, and the Orchestrator.

### Tasks to be carried out this week:

Refine the controlled incident scenario and map the first version of the end-to-end AWS flow.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Divide the system into fault injection, observability, event routing, orchestration, model inference, and change control.<br>  + Assign Lambda, CloudWatch, EventBridge, Bedrock, and GitHub to the relevant stages.<br>  + Sketch the sequence from failure signal to reviewable PR. | 25/10/2026 | 25/10/2026 | [Project Proposal](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.md) · [AWS event-driven architecture](https://docs.aws.amazon.com/whitepapers/latest/serverless-architectures-lambda/welcome.html) |
| Day 3 | - Specify the reproducible environment-variable defect used by the demo.<br>  + The handler reads `REQUIRED_BUCKET` while the Terraform example defines `REQUIRED_BUKET`.<br>  + Record the expected `KeyError` and the evidence needed to diagnose it. | 27/10/2026 | 27/10/2026 | [Demo Lambda handler](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/demo/handler.py) · [Demo Lambda Terraform](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/demo_lambda.tf) |
| Day 4 | - Design the alarm and routing conditions.<br>  + Use the Lambda `Errors` metric as the signal and an alarm state change as the event.<br>  + Filter the EventBridge rule to the project alarm before invoking the Orchestrator. | 29/10/2026 | 29/10/2026 | [CloudWatch alarm documentation](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) · [EventBridge event patterns](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-event-patterns.html) |
| Day 5 | - Define the initial incident context to pass to the Orchestrator.<br>  + Include the alarm identity, timestamps, and correlation information.<br>  + Separate trusted system policy from incident data supplied to the model. | 31/10/2026 | 31/10/2026 | [Incident context module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/incident.py) · [Prompt builder](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/prompt.py) |
| Day 6 | - Review the architecture against the MVP boundaries.<br>  + Keep one demo Lambda, one incident type, one Orchestrator, and one GitHub repository in scope.<br>  + Prepare the module and data-flow design for core development. | 01/11/2026 | 01/11/2026 | [Project Proposal](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.md) · [Detailed project plan](https://github.com/mzanh289/AWS-Self-Healing/blob/main/detailed-project-plan.md) |

### Week 4 Achievements:

- Defined a repeatable demo defect and a traceable route from Lambda error to CloudWatch alarm and EventBridge trigger.
- Produced a component-level design that separates monitoring, orchestration, model inference, and human approval.
- Clarified a bounded MVP scope, giving the Week 5 development work a concrete pipeline to implement.

[← Week 3](../1.3-week3/) · [Week 5 →](../1.5-week5/)
