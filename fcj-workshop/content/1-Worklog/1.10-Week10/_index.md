---
title: "Week 10 Worklog"
date: 2026-12-14
weight: 10
chapter: false
pre: " <b> 1.10. </b> "
---

# WEEK 10 WORKLOG

**Reporting period:** 12 December 2026 – 18 December 2026

> ⚠️ **Note: In progress as of 14 December 2026.** The handover and project pages record live AWS/Bedrock evidence dated 11–12 December and cleanup evidence dated 14 December. These records describe historical project events; they do not establish your individual role or the AWS stack’s current state. Confirm personal participation before submitting. Work listed for 15–18 December is planned only.

### Week 10 Objectives:

Review the reported live workflow and its evidence, including Terraform deployment, alarm-driven orchestration, Bedrock analysis, and GitHub Pull Request creation.

Reconcile cleanup and retained-state records, then continue improving the bilingual Workshop instructions without claiming an unverified deployment or recovery.

### Tasks to be carried out this week:

Compare live run evidence with the offline test results, review the CloudOps event, document deployment/testing/cleanup steps, and identify remaining verification and approval requirements. Complete planned documentation review only as the remaining days occur.

### Daily Worklog

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Project evidence (recorded) | Review handover evidence: a Terraform apply of 27 application resources and a reported live Bedrock-to-GitHub PR #2 run in 11.5 seconds; PR was marked review-required and unmerged. | 11/12/2026 | 12/12/2026 | [Deployment and evidence handover](https://github.com/mzanh289/AWS-Self-Healing/blob/main/evidence/HANDOVER-REPORT.md) |
| Event record (recorded) | The event page records Cloud Mastery x FCAJ: CloudOps on 12 December; confirm personal attendance and learning notes. | 12/12/2026 | 12/12/2026 | [CloudOps event record](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.3-Cloud-Mastery-x-FCAJ-CloudOps/_index.md) |
| Cleanup record (recorded) | Review the Workshop cleanup record and evidence describing destruction of 27 application resources; S3 Terraform state is reported as retained. This is not an independent check of current AWS state. | 14/12/2026 | 14/12/2026 | [Cleanup record](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/5-Workshop/5.6-Cleanup/_index.md) |
| Planned | Reconcile the handover, retained state, PR status, and deployment gates; update the Workshop setup and verification steps using approved evidence only. | 15/12/2026 | 18/12/2026 | [Workshop overview](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/5-Workshop/_index.md) · [Post-deployment verification runbook](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/runbooks/aws-post-deployment-verification.md) |

### Week 10 Achievements:

Project handover records report a successful historical end-to-end run with Amazon Bedrock and creation of GitHub PR #2, which remained unmerged and required review. The project’s cleanup page records that 27 application resources were later destroyed while the S3 state bucket was retained. Therefore, the live run is not evidence that the stack is still deployed, that a fix was merged, or that service recovery was verified. The Workshop now contains bilingual setup and operations material. Its Blogs Posted section also contains three technical articles on ECS Fargate CI/CD, EC2/ALB 502–504 diagnosis, and an Amazon Bedrock AI Gateway; the available pages do not establish original publication dates or personal authorship. Formal FCAJ acceptance still needs review.

### References

- [Deployment and evidence handover report](https://github.com/mzanh289/AWS-Self-Healing/blob/main/evidence/HANDOVER-REPORT.md)
- [Live Bedrock PR #2 handover evidence](https://github.com/mzanh289/AWS-Self-Healing/commit/51ab205)
- [Workshop cleanup record](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/5-Workshop/5.6-Cleanup/_index.md)
- [Workshop overview](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/5-Workshop/_index.md)
- [Post-deployment verification runbook](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/runbooks/aws-post-deployment-verification.md)
- [CloudOps event record](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.3-Cloud-Mastery-x-FCAJ-CloudOps/_index.md)
- [Blogs Posted overview](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/3-BlogsPosted/_index.md)
- [Blog 1 — ECS Fargate CI/CD](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/3-BlogsPosted/3.1-Blog1/_index.md)
- [Blog 2 — EC2/ALB 502–504 diagnosis](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/3-BlogsPosted/3.2-Blog2/_index.md)
- [Blog 3 — Bedrock AI Gateway](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/3-BlogsPosted/3.3-Blog3/_index.md)

[← Week 9](../1.9-week9/) · [Week 11 →](../1.11-week11/)
