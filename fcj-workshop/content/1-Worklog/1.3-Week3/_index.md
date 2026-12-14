---
title: "Week 3 Worklog"
date: 2026-12-14
weight: 3
chapter: false
pre: " <b> 1.3. </b> "
---

# WEEK 3 WORKLOG

**Reporting period:** 17/10/2026 – 24/10/2026

*Retrospective draft: please confirm that these activities and proposed day-level dates match your experience before submission.*

### Week 3 Objectives:

- Compare event-driven serverless processing with continuously running compute for an incident workflow.
- Research how Amazon Bedrock can help analyze incident evidence and prepare a structured remediation proposal.
- Learn how GitHub Pull Requests and Terraform can support a reviewable, reproducible workflow.

### Tasks to be carried out this week:

Explore the main design choices and translate the AWS service research into initial project requirements.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Review the Lambda execution model and event-driven invocation pattern.<br>  + Compare on-demand functions with an always-running server.<br>  + List benefits and limits for a small incident-triage workload. | 17/10/2026 | 17/10/2026 | [AWS Lambda Developer Guide](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html) · [Lambda event source mappings](https://docs.aws.amazon.com/lambda/latest/dg/invocation-eventsourcemapping.html) |
| Day 3 | - Study Amazon Bedrock Converse and the model request/response flow.<br>  + Identify what incident context would help explain a root cause.<br>  + Note why model output needs a schema and validation before use. | 19/10/2026 | 19/10/2026 | [Amazon Bedrock Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) |
| Day 4 | - Examine GitHub’s Pull Request workflow and REST API.<br>  + Trace branch, commit, and PR as separate steps.<br>  + Define human review as the approval boundary rather than automatic merge. | 21/10/2026 | 21/10/2026 | [GitHub REST API — Pull requests](https://docs.github.com/en/rest/pulls/pulls) · [About pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests) |
| Day 5 | - Learn Terraform’s configuration, plan, and apply concepts.<br>  + Relate declarative infrastructure to repeatable AWS resource setup.<br>  + Distinguish an IaC proposal from a change already applied to an account. | 23/10/2026 | 23/10/2026 | [Terraform introduction](https://developer.hashicorp.com/terraform/intro) · [Terraform workflow](https://developer.hashicorp.com/terraform/cli/run) |
| Day 6 | - Combine the research into a first-pass project flow and requirements list.<br>  + Include detection, evidence gathering, model analysis, patch checks, and a human-reviewed PR.<br>  + Record the explicit non-goals: no automatic merge or production deployment. | 24/10/2026 | 24/10/2026 | [Project Proposal](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.md) |

### Week 3 Achievements:

- Established a first-pass serverless, event-driven architecture for the project.
- Identified Amazon Bedrock as an analysis component, not an unrestricted operator.
- Set the GitHub Pull Request and human review as the route for proposing a change; Terraform provides the infrastructure definition.
- Carried the initial scope into the architecture-design work planned for Week 4.

[← Week 2](../1.2-week2/) · [Week 4 →](../1.4-week4/)
