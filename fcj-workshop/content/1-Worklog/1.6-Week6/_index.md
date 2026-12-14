---
title: "Week 6 Worklog"
date: 2026-12-14
weight: 6
chapter: false
pre: " <b> 1.6. </b> "
---

# WEEK 6 WORKLOG

**Reporting period:** 10/11/2026 – 17/11/2026

*Retrospective draft: please confirm that these activities and proposed day-level dates match your experience before submission.*

### Week 6 Objectives:

- Integrate Bedrock analysis with strict response and patch validation.
- Design GitHub branch, commit, and Pull Request creation as a human-reviewed change path.
- Add security guardrails and offline tests before considering live service calls.

### Tasks to be carried out this week:

Develop the model-to-PR portion of the workflow while keeping secrets, proposed patches, and repository side effects within explicit limits.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Implement or review the Bedrock client boundary and mock mode.<br>  + Keep model selection and inference mode configurable.<br>  + Use mock responses for local testing without invoking AWS. | 10/11/2026 | 10/11/2026 | [Model client](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/model_client.py) · [Workshop testing guide](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/testing.md) |
| Day 3 | - Validate model response fields and proposed file changes.<br>  + Enforce the allowed-file set and reject unsafe paths or malformed diffs.<br>  + Keep remediation proposal separate from execution or deployment. | 12/11/2026 | 12/11/2026 | [Response validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/response_validation.py) · [Patch validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/patch_validation.py) |
| Day 4 | - Build the GitHub change flow around an isolated remediation branch.<br>  + Prepare a minimal commit and descriptive Pull Request.<br>  + Require human review; do not add automatic merge or deploy behavior. | 14/11/2026 | 14/11/2026 | [GitHub client](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/github_client.py) · [GitHub Pull Requests API](https://docs.github.com/en/rest/pulls/pulls) |
| Day 5 | - Apply security checks to incident data and generated changes.<br>  + Redact credential-like values before prompts and logs.<br>  + Review IAM scope, secret retrieval, and prompt-injection boundaries. | 16/11/2026 | 16/11/2026 | [Redaction module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/redaction.py) · [Security design](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/security.md) |
| Day 6 | - Add offline tests for event validation, model response, patch safety, and pipeline behavior.<br>  + Use synthetic fixtures and mock clients.<br>  + Record clearly that local tests do not prove AWS or GitHub live integration. | 17/11/2026 | 17/11/2026 | [Python test suite](https://github.com/mzanh289/AWS-Self-Healing/tree/main/tests) · [Offline testing guide](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/testing.md) |

### Week 6 Achievements:

- Designed a bounded path from model output to a proposed GitHub change, with schema checks and an allowlist before repository operations.
- Preserved human approval as the final gate; the workflow does not auto-merge or deploy a proposed patch.
- Established offline test scenarios using mock model responses and synthetic events, preparing the infrastructure integration work for Week 7.

[← Week 5](../1.5-week5/) · [Week 7 →](../1.7-week7/)
