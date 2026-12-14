---
title: "Week 6 Worklog"
date: 2026-12-14
weight: 6
chapter: false
pre: " <b> 1.6. </b> "
---

# WEEK 6 WORKLOG

**Reporting period:** 10 November 2026 – 17 November 2026

> ⚠️ **Note: Retrospective draft — please confirm before submission.** The activities and day-level dates below are a proposed reconstruction from the project scope and current artifacts, not contemporaneous daily records. Confirm that you personally completed them in this reporting period and adjust dates where needed.

### Week 6 Objectives:

Establish safety controls around AI-generated changes and design the GitHub Pull Request step as a human approval boundary.

Plan offline tests for event handling, evidence processing, model-response validation, patch restrictions, and the end-to-end pipeline.

### Tasks to be carried out this week:

Define least-privilege access, secret handling, redaction, allowlisted edits, and prohibited actions. Map each safety rule to a testable behavior and prepare mock-mode verification.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 1 (confirm) | Review how the GitHub API can create a branch and Pull Request without granting merge or deployment authority. | 10/11/2026 | 12/11/2026 | [GitHub Pull Requests REST API](https://docs.github.com/en/rest/pulls/pulls) |
| Day 2 (confirm) | Specify patch allowlist, path-safety checks, secret redaction, and human review requirements. | 13/11/2026 | 15/11/2026 | [Security design](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/security.md) · [Patch validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/patch_validation.py) |
| Day 3 (confirm) | Plan offline test cases using synthetic alarm events and model responses; separate mock/offline results from any live AWS claim. | 16/11/2026 | 17/11/2026 | [Tests](https://github.com/mzanh289/AWS-Self-Healing/tree/main/tests) · [Workshop testing guide](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/testing.md) |

### Week 6 Achievements:

**Provisional outcomes (confirm):** Set a clear change-control principle: the agent may prepare a narrowly scoped proposal, but a person must review it before merge or deployment. The project’s current code and tests include controls for redaction, response validation, patch validation, and mock/offline execution; their presence does not establish that these activities occurred on the proposed Week 6 dates.

### References

- [GitHub REST API — Pull requests](https://docs.github.com/en/rest/pulls/pulls)
- [Project security design](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/security.md)
- [Patch validation module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/patch_validation.py)
- [Project test suite](https://github.com/mzanh289/AWS-Self-Healing/tree/main/tests)
- [Workshop offline testing guide](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/testing.md)

[← Week 5](../1.5-week5/) · [Week 7 →](../1.7-week7/)
