---
title: "Week 8 Worklog"
date: 2026-12-14
weight: 8
chapter: false
pre: " <b> 1.8. </b> "
---

# WEEK 8 WORKLOG

**Reporting period:** 26/11/2026 – 03/12/2026

*Retrospective draft: please confirm that these activities and proposed day-level dates match your experience before submission.*

### Week 8 Objectives:

- Develop the Terraform resource plan for Lambda, IAM, monitoring, event routing, and supporting services.
- Review how a remote-state backend is bootstrapped and protected before application deployment.
- Prepare configuration and deployment checks that can be performed safely before any AWS apply.

### Tasks to be carried out this week:

Organize the Terraform configuration, map resource dependencies, and document state, validation, and deployment prerequisites.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Review Terraform provider and version constraints, variables, locals, and outputs.<br>  + Identify configurable project name, Region, Lambda settings, and model mode.<br>  + Keep account-specific values outside reusable module definitions. | 26/11/2026 | 26/11/2026 | [Terraform root](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform) · [Terraform variables](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/variables.tf) |
| Day 3 | - Map Terraform resources and dependencies for the serverless system.<br>  + Review Demo and Orchestrator Lambda, CloudWatch alarm, and EventBridge target.<br>  + Check supporting IAM roles, DynamoDB coordination, SQS queues, and SNS operations. | 28/11/2026 | 28/11/2026 | [Lambda resources](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/orchestrator_lambda.tf) · [CloudWatch resources](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/cloudwatch.tf) · [EventBridge resources](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/eventbridge.tf) |
| Day 4 | - Review IAM policies against runtime API calls.<br>  + Limit permissions for logs, SSM parameter retrieval, Bedrock invocation, and coordination.<br>  + Keep the Demo and Orchestrator roles separate. | 30/11/2026 | 30/11/2026 | [Terraform IAM](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/iam.tf) · [IAM best practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html) |
| Day 5 | - Plan Terraform state bootstrap and remote backend configuration.<br>  + Review S3 state protection, versioning, encryption, and native lockfile requirements.<br>  + Separate bootstrap from the application stack and note approval gates. | 02/12/2026 | 02/12/2026 | [State backend plan](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/planning/terraform-state-backend.md) · [S3 backend documentation](https://developer.hashicorp.com/terraform/language/backend/s3) |
| Day 6 | - Prepare offline configuration and packaging checks before deployment.<br>  + Review Terraform formatting/validation and Lambda package contents.<br>  + Record that these checks do not create or verify live AWS resources. | 03/12/2026 | 03/12/2026 | [Offline finalization report](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/reports/offline-finalization-report.md) · [Terraform validate](https://developer.hashicorp.com/terraform/cli/commands/validate) |

### Week 8 Achievements:

- Organized the system’s AWS resources into a Terraform-managed serverless stack.
- Defined a separate bootstrap and state-protection approach rather than treating remote state as an incidental setting.
- Prepared a safe handoff from infrastructure design to integration and offline verification in the following project phase.

[← Week 7](../1.7-week7/) · [Week 9 →](../1.9-week9/)
