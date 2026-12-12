---
title: "Workshop"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# AWS Self-Healing Agent

#### Overview

In this workshop, we build and deploy a serverless self-healing workflow on AWS (`us-east-1`). When a Lambda function fails because of a misconfigured environment variable, the pipeline automatically collects the relevant CloudWatch logs and source files from GitHub, validates a fix, and opens a Pull Request for human review.

Instead of letting automation modify production directly, the system stops at creating a Pull Request on a protected `main` branch. A human reviewer still checks the diff and decides whether to merge.

{{% notice note %}}
All 27 AWS application resources and the S3 remote state bucket were deployed live in `us-east-1`. On our lab AWS account, Amazon Bedrock on-demand quota for Nova Lite was `0.0` (`AWS Support Case 179701500300797`), so live Bedrock inference (`M-14`) is recorded as blocked by account quota. To verify the rest of the live AWS-to-GitHub PR pipeline (`M-17`), we temporarily ran the built-in `MODEL_MODE=mock` adapter, confirmed PR #1 opened on GitHub, and switched `MODEL_MODE` back to `bedrock`.
{{% /notice %}}

#### Content

1. [Workshop Overview](5.1-workshop-overview/)
2. [Prerequisites](5.2-prerequisites/)
3. [State & AWS Deployment](5.3-state-and-deploy/)
4. [Verification & Testing](5.4-verification-and-testing/)
5. [Recovery & Guardrails](5.5-recovery-and-guardrails/)
6. [Cost & Cleanup](5.6-cleanup/)
