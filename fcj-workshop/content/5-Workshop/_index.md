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

{{% notice tip %}}
All 27 AWS application resources and the S3 remote state bucket were deployed live in `us-east-1` and verified end-to-end under **`MODEL_MODE = "bedrock"`** (`amazon.nova-lite-v1:0`). Triggering `Demo Lambda` fired the CloudWatch Alarm and EventBridge rule, invoking `Orchestrator Lambda` through all 8 stages in **11.5 seconds** with zero retries and automatically opening **GitHub Pull Request #2** (`Review required`, unmerged).
{{% /notice %}}

#### Content

1. [Workshop Overview](5.1-workshop-overview/)
2. [Prerequisites](5.2-prerequisites/)
3. [State & AWS Deployment](5.3-state-and-deploy/)
4. [Verification & Testing](5.4-verification-and-testing/)
5. [Recovery & Guardrails](5.5-recovery-and-guardrails/)
6. [Cost & Cleanup](5.6-cleanup/)
