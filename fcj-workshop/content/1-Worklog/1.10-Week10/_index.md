---
title: "Week 10 Worklog"
date: 2026-12-14
weight: 10
chapter: false
pre: " <b> 1.10. </b> "
---

**Reporting period:** 12/12/2026 – 18/12/2026

### Week 10 Objectives:

- Review the Workshop against the implemented Python workflow and Terraform configuration.
- Prepare the technical report and organize links to offline and historical live evidence.
- Complete the final documentation review and prepare the Workshop for submission before 20 December.

### Tasks to be carried out this week:

Review the Workshop and project records, check the technical report and evidence links, then complete the submission preparation and final handover notes.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Review the handover record for the reported Terraform deployment and live incident workflow.<br>  + Trace the reported Demo Lambda error through CloudWatch Alarm, EventBridge, Orchestrator, and Bedrock.<br>  + Review the recorded GitHub PR #2 outcome and human-review boundary; the report does not say the PR was merged. | 12/12/2026 | 12/12/2026 | [Deployment and evidence handover](https://github.com/mzanh289/AWS-Self-Healing/blob/main/evidence/HANDOVER-REPORT.md) · [Live PR evidence](https://github.com/mzanh289/AWS-Self-Healing/commit/51ab205) |
| Day 3 | - Review the Cloud Mastery x FCAJ: CloudOps event record and Workshop content.<br>  + Connect the CloudOps topics to event-driven incident response and human approval.<br>  + Verify personal participation and authorship details against the original records before finalizing them. | 13/12/2026 | 13/12/2026 | [CloudOps event](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.3-Cloud-Mastery-x-FCAJ-CloudOps/_index.md) · [Blogs Posted](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/3-BlogsPosted/_index.md) |
| Day 4 | - Review the cleanup record dated 14 December.<br>  + Note that the record describes destruction of 27 application resources and retention of the S3 Terraform state bucket.<br>  + Keep the cleanup record separate from the earlier live run; do not describe the stack as currently deployed. | 14/12/2026 | 14/12/2026 | [Workshop cleanup page](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/5-Workshop/5.6-Cleanup/_index.md) · [Cleanup evidence](https://github.com/mzanh289/AWS-Self-Healing/commit/710747e) |
| Day 5 | - Compare the English and Vietnamese Workshop deployment instructions.<br>  + Check prerequisites, Terraform backend steps, and secret-handling guidance against the project documentation.<br>  + Mark instructions that require an authorized operator or a fresh live verification. | 16/12/2026 | 16/12/2026 | [Workshop deployment guide](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/deployment.md) · [Workshop content map](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/content-map.vi-en.md) |
| Day 6 | - Review the technical report and prepare the final Workshop handover package.<br>  + Separate expected behavior, offline test evidence, and the historical AWS run in the summary.<br>  + Check the submission checklist and record the actual submission status when available. | 18/12/2026 | 18/12/2026 | [Post-deployment verification runbook](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/runbooks/aws-post-deployment-verification.md) · [Evidence checklist](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/evidence-checklist.md) |

### Week 10 Achievements:

- The project handover report records a historical Bedrock workflow run that opened GitHub PR #2 for human review; the PR is not recorded as merged.
- The cleanup page records removal of 27 application resources on 14 December and retention of the S3 Terraform state bucket.
- The final review will bring together bilingual setup, deployment, testing, and cleanup guidance; Workshop submission and acceptance status remain to be confirmed.

[← Week 9](../1.9-week9/) · [Week 11 →](../1.11-week11/)
