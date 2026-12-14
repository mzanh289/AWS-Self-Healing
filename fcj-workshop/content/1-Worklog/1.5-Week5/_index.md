---
title: "Week 5 Worklog"
date: 2026-12-14
weight: 5
chapter: false
pre: " <b> 1.5. </b> "
---

# WEEK 5 WORKLOG

**Reporting period:** 02/11/2026 – 09/11/2026

*Retrospective draft: please confirm that these activities and proposed day-level dates match your experience before submission.*

### Week 5 Objectives:

- Design the Python Orchestrator pipeline that receives and validates incident events.
- Plan how to gather bounded CloudWatch and GitHub evidence for diagnosis.
- Define a structured handoff to Amazon Bedrock and validation before any repository change.

### Tasks to be carried out this week:

Translate the architecture into Python modules and define the data passed between event validation, evidence collection, prompt construction, and response handling.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Outline the Orchestrator entry point and processing stages.<br>  + Validate the EventBridge alarm event before processing.<br>  + Create deterministic incident and correlation identifiers for traceable logs. | 02/11/2026 | 02/11/2026 | [Orchestrator handler](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/handler.py) · [Incident module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/incident.py) |
| Day 3 | - Design incident-evidence collection from CloudWatch Logs.<br>  + Limit the lookback window and maximum log lines.<br>  + Extract useful exception context without forwarding an unrestricted log stream. | 04/11/2026 | 04/11/2026 | [Evidence module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/evidence.py) · [CloudWatch Logs Insights](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/AnalyzingLogData.html) |
| Day 4 | - Define the GitHub files the model may inspect.<br>  + Use a small allowlist of relevant application and Terraform files.<br>  + Consider timeouts and error handling when collecting repository content. | 06/11/2026 | 06/11/2026 | [GitHub client](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/github_client.py) · [GitHub Contents API](https://docs.github.com/en/rest/repos/contents) |
| Day 5 | - Draft the Bedrock prompt and response contract.<br>  + Separate trusted system instructions from untrusted incident data.<br>  + Request a structured explanation, supporting evidence, proposed patch, and test plan. | 08/11/2026 | 08/11/2026 | [Prompt builder](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/prompt.py) · [Bedrock Converse](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) |
| Day 6 | - Plan response parsing and validation before GitHub side effects.<br>  + Check required JSON fields and patch format.<br>  + Define rejection behavior for incomplete or unsafe model responses. | 09/11/2026 | 09/11/2026 | [Response validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/response_validation.py) · [Model response fixture](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fixtures/model_response_valid.json) |

### Week 5 Achievements:

- Mapped the Python Orchestrator into focused stages for event validation, evidence collection, model prompting, and response handling.
- Defined a limited evidence boundary using selected log lines and allowlisted source files.
- Prepared a structured model contract so the proposed patch can be checked before moving to GitHub integration in Week 6.

[← Week 4](../1.4-week4/) · [Week 6 →](../1.6-week6/)
