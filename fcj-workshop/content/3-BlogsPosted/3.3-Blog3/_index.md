---
title: "Blog 3"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 3.3. </b> "
---

# AI Gateway and Fallback Mechanisms with Amazon Bedrock — Token Control and Throttling Mitigation

- **Community:** [AWS Study Group](https://www.facebook.com/groups/awsstudygroupfcj)
- **Author (Facebook Account):** Nguyen Huynh Tu (`Nguyễn Huỳnh Tự`)
- **Facebook Post Link:** [View original post on AWS Study Group](https://www.facebook.com/share/p/1J6CsTP9JP/)

---

### Overview
Calling Amazon Bedrock directly from individual backend services is straightforward for prototypes, but quickly introduces operational bottlenecks at scale: quota exhaustion, `ThrottlingException` errors, fragmented retry logic, opaque token costs, and single-provider lock-in. Placing a centralized **AI Gateway** (hosted on Amazon ECS or Amazon EC2) between client applications and model providers enables unified policy enforcement, traffic shaping, token budgeting, and controlled fallback when the primary route degrades.

![AI Gateway Reference Architecture with Amazon Bedrock Fallback](/images/3-blogs/blog3-ai-gateway-bedrock.png)

---

### Why Centralize Behind an AI Gateway?

1. **Unified Integration Layer:** Consolidates authentication, retries, timeouts, rate limiting, model routing, and audit logging behind one consistent API so switching models or providers does not require updating every downstream application.
2. **Proactive Throttling & Quota Protection:** Mitigates Bedrock `ThrottlingException` through per-user/per-app rate limiting, concurrency caps, queueing, exponential backoff retries, input/output token limits, and budget cutoffs.
3. **Token-Level Cost Governance:** Tracks input tokens, output tokens, model selection, and daily/monthly budgets per application—routing simple tasks to economical models and reserving frontier models for complex workloads.

---

### Fallback Workflow & Circuit Breaker
- **Controlled Fallback Flow:**
  1. Client sends a request to the AI Gateway.
  2. Gateway authenticates the caller and validates quota/token budgets.
  3. Gateway routes the request to **Amazon Bedrock** (primary route).
  4. On transient/recoverable errors (timeouts, network drops, sustained throttling), Gateway applies bounded retries and—if failures persist—routes to a secondary AI provider and normalizes the response format via an adapter layer.
  5. Non-recoverable errors (malformed requests, invalid model IDs, authorization failures) are returned directly rather than blindly failing over.
- **Circuit Breaker States:** Transitions between **Closed** (normal Bedrock routing), **Open** (temporary bypass to secondary provider during sustained outages to prevent retry storms), and **Half-Open** (probing recovery with limited traffic).

---

### Security & Observability
- **Credential Isolation:**
  - Primary route uses IAM roles with no static keys: `Gateway → IAM Role → Amazon Bedrock`.
  - Secondary provider API keys are stored centrally in **AWS Secrets Manager** (never in source code or container images): `Gateway → Secrets Manager → API Key → Fallback Provider`.
- **Amazon CloudWatch Telemetry:** Emits structured logs and metrics for request ID, active provider/model, input/output token counts, latency (average & p95), throttling rate, fallback trigger rate, retry counts, and quota rejections.

---

### When to Adopt an AI Gateway
An AI Gateway delivers high operational value when multiple applications share AI capacity, require strict cost/token governance, need multi-provider resilience, or enforce centralized audit logging. For small prototypes with low traffic, calling Amazon Bedrock directly remains simpler until scale and governance requirements grow.

---

### References
- [AWS — Quotas for Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html)
- [AWS — How Amazon Bedrock Counts Tokens](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas-token-burndown.html)
- [AWS — Optimize Your Applications for Scale and Reliability on Amazon Bedrock](https://aws.amazon.com/vi/blogs/machine-learning/optimize-your-applications-for-scale-and-reliability-on-amazon-bedrock/)
- [AWS — Improve Operational Visibility for Inference Workloads on Amazon Bedrock](https://aws.amazon.com/vi/blogs/machine-learning/improve-operational-visibility-for-inference-workloads-on-amazon-bedrock-with-new-cloudwatch-metrics-for-ttft-and-estimated-quota-consumption/)
- [AWS — AWS Secrets Manager User Guide](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [AWS — Amazon CloudWatch User Guide](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html)
