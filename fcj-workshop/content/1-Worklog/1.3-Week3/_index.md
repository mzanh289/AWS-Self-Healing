---
title: "Week 3 Worklog"
date: 2026-12-14
weight: 3
chapter: false
pre: " <b> 1.3. </b> "
---

# WEEK 3 WORKLOG

**Reporting period:** 17 October 2026 – 24 October 2026

> ⚠️ **Note: Retrospective draft — please confirm before submission.** The activities and day-level dates below are a proposed reconstruction from the project scope and current artifacts, not contemporaneous daily records. Confirm that you personally completed them in this reporting period and adjust dates where needed.

### Week 3 Objectives:

Compare serverless and event-driven design with a conventional always-on approach, then investigate how a self-healing workflow can assist incident triage without taking unsafe autonomous action.

Study the project’s proposed use of Amazon Bedrock, GitHub’s Pull Request workflow, and Terraform as Infrastructure as Code.

### Tasks to be carried out this week:

Research Lambda-based orchestration, controlled AI inference, GitHub API operations, and repeatable infrastructure definitions. Translate the project idea into initial requirements and a high-level flow.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 1 (confirm) | Compare event-driven Lambda processing with continuously running compute; list relevant trade-offs for a small incident-response workflow. | 17/10/2026 | 19/10/2026 | [Lambda overview](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html) |
| Day 2 (confirm) | Research Bedrock Converse and the need to constrain model inputs and validate generated output. | 20/10/2026 | 21/10/2026 | [Bedrock Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) |
| Day 3 (confirm) | Review GitHub Pull Request operations and Terraform workflow; draft requirements for an approval-based, PR-only remediation flow. | 22/10/2026 | 24/10/2026 | [GitHub Pull Requests REST API](https://docs.github.com/en/rest/pulls/pulls) · [Terraform workflow](https://developer.hashicorp.com/terraform/intro) |

### Week 3 Achievements:

**Provisional outcomes (confirm):** Formed a scoped architecture concept that combines serverless event handling, AI-assisted diagnosis, Infrastructure as Code, and a human-reviewed GitHub Pull Request. The distinction between a remediation proposal and an automatic production change became an explicit project requirement.

### References

- [AWS Lambda Developer Guide](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html)
- [Amazon Bedrock — Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html)
- [GitHub REST API — Pull requests](https://docs.github.com/en/rest/pulls/pulls)
- [Terraform overview](https://developer.hashicorp.com/terraform/intro)

[← Week 2](../1.2-week2/) · [Week 4 →](../1.4-week4/)
