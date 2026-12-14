---
title: "Self-Assessment"
aliases:
  - /6-self-evaluation/
date: 2026-12-13
weight: 6
chapter: false
pre: " <b> 6. </b> "
---

> **Draft for personal confirmation.** The ratings below are proposed self-assessment ratings based on project artifacts and reports; they are not mentor or supervisor evaluations. Repository evidence alone cannot establish which tasks I personally completed. Confirm the ratings and personalize the reflection before submission.

## Self-Assessment Introduction

My internship period is **01 October 2026 – 01 January 2027**, and the central technical topic of this report is the AWS Self-Healing project. The project brings together event-driven AWS services, serverless orchestration, bounded evidence collection, validation, testing, and a human-reviewed GitHub pull request. I use this self-assessment to review progress across the internship period, identify what the project materials demonstrate, and recognize areas where I need further practice. The ratings remain a draft for me to confirm against my own experience.

## Self-Assessment Criteria

| No. | Criteria | Description | Good | Fair | Average |
|---:|---|---|:---:|:---:|:---:|
| 1 | Attendance and Time Management | Consistency in attending scheduled activities, meeting agreed timelines, and maintaining a reliable work record. The repository does not include an attendance register or contemporaneous personal timesheet. |  | X |  |
| 2 | Learning Attitude and Initiative | Willingness to learn unfamiliar cloud concepts, investigate project questions, and follow the progression from requirements through testing and handover. Personal initiative should be confirmed by the student. |  | X |  |
| 3 | Understanding of AWS Concepts | Understanding of Lambda, CloudWatch, EventBridge, IAM, SSM, DynamoDB, S3 state, and the role of Bedrock in the documented workflow. Project artifacts do not independently establish individual mastery. |  | X |  |
| 4 | Software Development and Implementation | Ability to understand and implement Python workflow components and Terraform infrastructure, including how components interact. Source presence alone does not establish individual authorship. |  | X |  |
| 5 | Testing and Verification | Ability to design, run, interpret, and report tests with the correct scope. Dated reports record offline test snapshots; these are not live AWS checks or proof of personal test execution. | X |  |  |
| 6 | Security and Safety Awareness | Understanding of bounded evidence collection, allowlists, redaction limitations, patch validation, least privilege, and mandatory human review. Some residual risks remain documented. | X |  |  |
| 7 | Problem-Solving and Reliability Thinking | Ability to reason about invalid events, duplicate delivery, retries, ambiguous pull-request outcomes, failure queues, and manual recovery. Several cloud-service assumptions require further live validation. |  | X |  |
| 8 | Documentation and Technical Communication | Ability to explain architecture, test scope, operational limits, and project steps clearly in technical documentation and in both report languages. Personal writing contributions should be confirmed. | X |  |  |
| 9 | Use of Development Tools and Version Control | Effective use of source control, tests, Terraform, and development workflows. Repository history does not provide a complete record of individual working practices. |  | X |  |
| 10 | Collaboration and Communication | Participation in discussion, coordination, and clear communication with peers or mentors. Available project artifacts do not provide reliable evidence to assess individual collaboration. |  |  | X |
| 11 | Professional Responsibility and Handling of Evidence | Care in distinguishing implemented, offline-tested, handover-reported live, and unverified outcomes; avoiding unsupported claims about merge, deployment of a fix, or recovery. | X |  |  |
| 12 | Overall Progress and Readiness to Improve | Progress toward the project objectives and readiness to address remaining gaps. Current documentation includes open validation items; the final reporting period is not evidenced as of 13 December 2026. |  | X |  |

## Reflection

Working through the AWS Self-Healing project has given me a way to connect cloud architecture with the operational steps around an incident. The documented design uses Lambda with CloudWatch and EventBridge to route a controlled failure into an Orchestrator, collect bounded evidence, validate an analysis and prepare a GitHub pull request for human review. This makes clear that serverless architecture is not only a set of services: event contracts, permissions, retries, state, and failure handling also shape whether the workflow is dependable.

The project materials also distinguish offline testing from cloud verification. Dated reports record offline test checkpoints, while a later handover report describes a deployed workflow and one live Bedrock-to-GitHub-PR run. That handover is project evidence, not an independent check of the current AWS environment. The PR is reported as unmerged; deployment of the proposed fix and post-change service recovery are not verified here. This distinction helps me understand the difference between a technically functioning prototype and a production-ready system.

The work also highlights why safety controls matter when an AI-assisted system can propose code changes. Evidence should be limited, sensitive-data redaction has residual risk, patches need validation, and human review must remain an explicit gate. Before submitting this reflection, I should add concrete examples of the parts I personally studied, designed, implemented, tested, reviewed, or documented, and remove any statement that does not match my own experience.

## Needs Improvement

- **Practical AWS operations:** Build more experience with authorized deployment, IAM review, CloudWatch monitoring, cleanup, and post-change health checks; retain dated evidence for each operational claim.
- **Distributed-system testing:** Extend testing around concurrency, retries, lease expiry, duplicate delivery, and ambiguous external API results, then compare local test behavior with actual service semantics.
- **Observability and incident communication:** Improve the connection between correlation identifiers, structured logs, alarms, pull-request outcomes, and clear manual recovery instructions.
- **Security validation and evidence handling:** Treat redaction as one layer of defense; test realistic sensitive-data cases and review retention, access controls, and model-service boundaries.
- **Contemporaneous work records:** Keep daily or weekly notes as work happens so task dates, individual contributions, evidence, and project status can be reported without reconstructing them later.

## Rating Key

- **Good:** I can support the rating with consistent examples from my own work and explain the limits of the evidence.
- **Fair:** I have developing experience or partial evidence and need more practice to demonstrate the criterion consistently.
- **Average:** I need substantial additional practice or reliable evidence before claiming the criterion is demonstrated.

These are draft self-assessment levels for the student to confirm; they are not ratings assigned by a mentor or supervisor.
