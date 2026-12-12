---
title: "Workshop"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# AWS Self-Healing Agent — Event-Driven Incident Remediation Proposal

#### Overview

In modern cloud operations, misconfigured environment variables can trigger production outages that require repetitive log inspection and boilerplate fixes. **AWS Self-Healing** demonstrates a safe, least-privilege serverless workflow on AWS (`us-east-1`) that:

- Detects a controlled `KeyError: 'REQUIRED_BUCKET'` failure in a Demo Lambda function via CloudWatch Alarms and EventBridge.
- Coordinates incident processing with conditional DynamoDB leases and durable `pr_create_pending` markers.
- Collects bounded CloudWatch Logs and allowlisted GitHub source files, redacts recognized secret patterns, and validates remediation proposals strictly before touching GitHub.
- Opens a deterministic branch, commit, and **Pull Request requiring human review** (no auto-merge, no auto-apply).
- Protects reliability with two separate SQS failure queues (EventBridge target-delivery DLQ and Lambda async on-failure destination), 8 CloudWatch Alarms, confirmed SNS email alerts, and a monthly AWS Budget.

{{% notice info %}}
**Honest Verification Boundary:** All 27 AWS application resources + S3 remote state bucket were deployed live in `us-east-1`. Because the lab AWS account had `0.0` on-demand Amazon Bedrock quota (`AWS Support Case 179701500300797`), `M-14` (live Bedrock Converse) is recorded as `BLOCKED (AWS Account Quota = 0.0)`, while the live end-to-end AWS → GitHub PR pipeline (`M-17`) was verified using the repository's built-in `MODEL_MODE=mock` adapter and immediately restored to `MODEL_MODE=bedrock`.
{{% /notice %}}

#### Workshop Modules

1. [Workshop Overview & Architecture](5.1-workshop-overview/)
2. [Prerequisites, GitHub & Secrets Setup](5.2-prerequisites/)
3. [Terraform Remote State & AWS Deployment](5.3-state-and-deploy/)
4. [Live Verification & Acceptance Testing](5.4-verification-and-testing/)
5. [Failure Recovery & Safety Guardrails](5.5-recovery-and-guardrails/)
6. [Cost Monitoring & Safe Cleanup](5.6-cleanup/)
