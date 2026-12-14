---
title: "Week 10 Worklog"
date: 2026-12-14
weight: 10
chapter: false
pre: " <b> 1.10. </b> "
---

# WEEK 10 WORKLOG

**Reporting period:** 12/12/2026 – 18/12/2026

*In progress as of 14 December. Please confirm your project role and event participation; the entries for 16 and 18 December are planned.*

### Week 10 Objectives:

- Review the recorded Terraform deployment and live Bedrock-to-GitHub workflow.
- Document the CloudOps learning event, Workshop material, and cleanup evidence relevant to the project.
- Use the remaining days to refine Workshop verification guidance and prepare a clear project handover.

### Tasks to be carried out this week:

Compare the recorded live run with the offline checkpoints, refine the bilingual Workshop guidance, and prepare verification and cleanup walkthroughs. Work dated 16 and 18 December remains planned.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Review the handover record for the Terraform apply and live incident workflow.<br>  + Trace the reported Demo Lambda error through CloudWatch Alarm, EventBridge, Orchestrator, and Bedrock.<br>  + Review the reported GitHub PR #2 result and its required-human-review status; the PR is not recorded as merged. | 12/12/2026 | 12/12/2026 | [Deployment and evidence handover](https://github.com/mzanh289/AWS-Self-Healing/blob/main/evidence/HANDOVER-REPORT.md) · [Live PR evidence](https://github.com/mzanh289/AWS-Self-Healing/commit/51ab205) |
| Day 3 | - Review the Cloud Mastery x FCAJ: CloudOps event record and the Workshop pages.<br>  + Connect CloudOps topics to event-driven incident response and human approval.<br>  + Check the Blogs Posted section for the three technical topics; confirm attendance, authorship, and original publication dates separately. | 13/12/2026 | 13/12/2026 | [CloudOps event](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.3-Cloud-Mastery-x-FCAJ-CloudOps/_index.md) · [Blogs Posted](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/3-BlogsPosted/_index.md) |
| Day 4 | - Review the cleanup record dated 14 December.<br>  + Note that the record describes destruction of 27 application resources and retention of the S3 Terraform state bucket.<br>  + Keep this separate from the earlier historical live test; do not describe the stack as currently deployed. | 14/12/2026 | 14/12/2026 | [Workshop cleanup page](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/5-Workshop/5.6-Cleanup/_index.md) · [Cleanup evidence record](https://github.com/mzanh289/AWS-Self-Healing/commit/710747e) |
| Day 5 (planned) | - Review EN/VI parity in the setup and deployment lessons.<br>  + Check prerequisites, Terraform backend steps, and secret-handling instructions against the current project docs.<br>  + Flag any step that needs operator approval or a live result. | 16/12/2026 | 16/12/2026 | [Workshop deployment guide](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/deployment.md) · [Workshop content map](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/content-map.vi-en.md) |
| Day 6 (planned) | - Finish a handover checklist for verification and cleanup.<br>  + Separate expected behavior, offline test evidence, and live AWS evidence.<br>  + Record open limitations without implying PR merge, service recovery, or FCAJ approval. | 18/12/2026 | 18/12/2026 | [Post-deployment verification runbook](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/runbooks/aws-post-deployment-verification.md) · [Evidence checklist](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/evidence-checklist.md) |

### Week 10 Achievements:

- The handover report documents a live workflow run through Bedrock that opened GitHub PR #2 for human review; the PR remained unmerged.
- The project recorded cleanup of 27 application resources on 14 December and retained the S3 state bucket, providing a concrete deployment-and-cleanup example for the Workshop.
- The Workshop brings together bilingual setup, deployment, testing, and cleanup guidance; FCAJ acceptance remains to be confirmed.
- The Blogs Posted section contains three technical topics: ECS Fargate CI/CD, EC2/ALB 502–504 diagnosis, and Bedrock AI Gateway. Confirm original publication dates and personal authorship.

[← Week 9](../1.9-week9/) · [Week 11 →](../1.11-week11/)
