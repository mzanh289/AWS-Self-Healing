---
title: "Week 8 Worklog"
date: 2026-12-14
weight: 8
chapter: false
pre: " <b> 1.8. </b> "
---

# WEEK 8 WORKLOG

**Reporting period:** 26 November 2026 – 03 December 2026

> ⚠️ **Note: Retrospective draft — please confirm before submission.** The activities and day-level dates below are a proposed reconstruction from the project scope and current artifacts, not contemporaneous daily records. Confirm that you personally completed them in this reporting period and adjust dates where needed.

### Week 8 Objectives:

Develop the Infrastructure as Code plan for the serverless workflow, including permissions, monitoring, event routing, and operational safeguards.

Understand the separation between preparing a Terraform backend and actually enabling or applying it.

### Tasks to be carried out this week:

Review the Terraform resource layout, examine least-privilege role design and alerting needs, and document a safe bootstrap/state approach before any deployment activity.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 1 (confirm) | Review Terraform variables, provider/version settings, and resource modules for the two Lambda functions. | 26/11/2026 | 28/11/2026 | [Terraform root](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform) |
| Day 2 (confirm) | Trace IAM permissions and the CloudWatch/EventBridge configuration; identify which services need explicit alarms or failure handling. | 29/11/2026 | 01/12/2026 | [IAM configuration](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/iam.tf) · [EventBridge configuration](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/eventbridge.tf) |
| Day 3 (confirm) | Study remote-state bootstrap, state locking, and deployment gates; distinguish configuration review from a real Terraform apply. | 02/12/2026 | 03/12/2026 | [Terraform state plan](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/planning/terraform-state-backend.md) |

### Week 8 Achievements:

**Provisional outcomes (confirm):** The project’s infrastructure plan covers Lambda, IAM, CloudWatch, EventBridge, and supporting operational resources. A separate bootstrap and state procedure makes the deployment boundary explicit; the current documentation also distinguishes offline configuration checks from AWS resource creation.

### References

- [Terraform project configuration](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform)
- [Terraform IAM roles and policies](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/iam.tf)
- [Terraform EventBridge rules](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/eventbridge.tf)
- [Terraform backend and state plan](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/planning/terraform-state-backend.md)
- [Terraform state documentation](https://developer.hashicorp.com/terraform/language/state)

[← Week 7](../1.7-week7/) · [Week 9 →](../1.9-week9/)
