---
title: "Week 7 Worklog"
date: 2026-12-14
weight: 7
chapter: false
pre: " <b> 1.7. </b> "
---

# WEEK 7 WORKLOG

**Reporting period:** 18/11/2026 – 25/11/2026

*Retrospective draft: confirm project activities and, if included, personal attendance at the 21 November event.*

### Week 7 Objectives:

- Refine the project’s CloudOps requirements around safe, observable incident response.
- Map application behavior to the AWS resources needed for deployment and operations.
- Incorporate learning from AWS community activities into the project’s reliability perspective.

### Tasks to be carried out this week:

Review the workflow against operational and security needs, then translate the design into an initial AWS infrastructure plan.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Review the end-to-end incident stages and identify operational failure points.<br>  + Check event filtering, duplicate processing, retries, and failure destinations.<br>  + List which outcomes need structured logs or alarms. | 18/11/2026 | 18/11/2026 | [Project architecture](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.md) · [Operations configuration](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/operations.tf) |
| Day 3 | - Map each runtime action to its required AWS permission and resource.<br>  + Separate Demo Lambda and Orchestrator execution roles.<br>  + Identify access needed for CloudWatch Logs, SSM, Bedrock, GitHub, and coordination. | 20/11/2026 | 20/11/2026 | [Terraform IAM configuration](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/iam.tf) · [IAM policy guidance](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies.html) |
| Day 4 | - Attend AWS Student Community Day Vietnam 2026 and note reliability or CloudOps ideas relevant to the project.<br>  + Relate monitoring and recovery concepts to the incident workflow.<br>  + **Attendance and personal takeaways require confirmation.** | 21/11/2026 | 21/11/2026 | [Event record](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.1-AWS-Student-Community-Day-Vietnam-2026/_index.md) |
| Day 5 | - Design operational coordination and failure handling for repeated or delayed events.<br>  + Consider DynamoDB incident leases and idempotency markers.<br>  + Separate EventBridge delivery failures from Lambda asynchronous failures. | 24/11/2026 | 24/11/2026 | [Coordination module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/coordination.py) · [EventBridge configuration](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/eventbridge.tf) |
| Day 6 | - Consolidate the resource map for the next infrastructure phase.<br>  + Include Lambda, CloudWatch, EventBridge, IAM, DynamoDB, and SQS failure queues.<br>  + Note the security and reliability decisions that Terraform must express. | 25/11/2026 | 25/11/2026 | [Terraform project files](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform) · [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html) |

### Week 7 Achievements:

- Connected application-level incident handling with deployment-time IAM and operational failure controls.
- Expanded the architecture to consider retries, duplicate incidents, leases, and separate failure queues.
- Recorded a community learning point relevant to CloudOps, pending confirmation of event attendance and personal notes.

[← Week 6](../1.6-week6/) · [Week 8 →](../1.8-week8/)
