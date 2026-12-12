---
title: "Workshop Overview"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

## Architecture Overview

![AWS Self-Healing Serverless Architecture](/images/5-workshop/architecture-overview.svg)

### End-to-End Event Flow

1. **Controlled Failure (`Demo Lambda`):** `lambda/demo/handler.py` reads `os.environ["REQUIRED_BUCKET"]`, while Terraform intentionally configures `REQUIRED_BUKET = "self-healing-demo"`, raising `KeyError: 'REQUIRED_BUCKET'`.
2. **Detection (`CloudWatch Logs & Alarm`):** Lambda writes error logs and increments the `AWS/Lambda` `Errors` metric. Alarm `aws-self-healing-agent-demo-errors` transitions from `OK` to `ALARM`.
3. **Routing (`EventBridge`):** Rule `aws-self-healing-agent-demo-alarm-rule` matches only that exact alarm entering `ALARM` and invokes `aws-self-healing-agent-orchestrator` asynchronously. Target-delivery failures route to `aws-self-healing-agent-orchestrator-eventbridge-dlq`.
4. **Coordination & Evidence (`Orchestrator Lambda`):** Validates the event, acquires a conditional DynamoDB lease, reads bounded Demo logs (`15m`, max `50` lines) and 3 allowlisted GitHub files via an SSM `SecureString` fine-grained PAT, and redacts recognized secret patterns.
5. **Proposal & Validation (`Bedrock / Mock + Patch Validator`):** Requests a structured JSON remediation proposal and enforces strict schema + allowlist + exact Terraform environment-variable assignment validation before any GitHub write.
6. **Human-Reviewed Pull Request (`GitHub`):** Creates a deterministic branch (`agent/incident-lambda-env-...`), commits the validated patch, records `pr_create_pending`, and opens a Pull Request targeting protected `main` (`Review required`).
7. **Async Failure Protection (`Lambda On-Failure Destination`):** Unhandled Orchestrator failures retry up to 2 times (3600s max event age) before routing to a separate SQS queue (`aws-self-healing-agent-orchestrator-async-failure-dlq`) with its own alarm.

### What This System Does NOT Do

- **No auto-merge** of Pull Requests.
- **No auto-apply** of Terraform or automatic production deployment.
- **No automatic DLQ replay** — both failure queues require manual per-event reconciliation.
- **No EC2 / VPC / NAT Gateway** — 100% serverless pay-per-use architecture.
