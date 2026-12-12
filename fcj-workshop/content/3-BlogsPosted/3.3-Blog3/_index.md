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
When integrating generative AI into an application, calling Amazon Bedrock directly from the backend is the simplest starting point. However, as multiple applications and users share model capacity, direct integration quickly exposes challenges: quota exhaustion, throttling, opaque token spend, fragmented retry logic, and single-provider lock-in.

A more resilient approach places a centralized **AI Gateway** (deployed on **Amazon ECS** or **Amazon EC2**) between client applications and AI providers—enforcing policies, shaping traffic, routing primary requests to Amazon Bedrock, and failing over cleanly when the primary route degrades.

![AI Gateway Reference Architecture with Amazon Bedrock Fallback](/images/3-blogs/blog3-ai-gateway-bedrock.png)

---

### Why Avoid Calling Amazon Bedrock Directly at Scale?

#### 1. Fragmented Integration Logic
- When every backend calls Bedrock independently, each service must re-implement authentication, retries, timeouts, rate limiting, model selection, and audit logging.
- Switching models or adding a secondary provider forces coordinated code changes across multiple services.
- An **AI Gateway** consolidates these cross-cutting concerns behind one unified API so client applications remain decoupled from underlying providers.

#### 2. Proactive Throttling and Service Quota Control
- Amazon Bedrock enforces per-model quotas on requests per minute and tokens per minute; sudden traffic bursts can trigger `ThrottlingException`.
- The Gateway mitigates throttling proactively through:
  - Per-user and per-application rate limiting.
  - Concurrency caps and request queueing during peaks.
  - Bounded retries with exponential backoff.
  - Input and output token limits.
  - Automatic request rejection once budgets are exceeded.

#### 3. Token-Level Cost Governance
- Request counts alone do not reflect AI costs—short prompts and long conversational histories consume vastly different token volumes.
- The Gateway tracks input tokens, output tokens, model ID, caller identity, and daily/monthly token budgets, allowing tiered policies:
  - Sandbox/testing apps: low token caps.
  - Production workloads: dedicated quotas.
  - Simple tasks: economical models; complex tasks: frontier models.

---

### How the Fallback Mechanism Works
With **Amazon Bedrock** as the primary route, transient errors, timeouts, sustained throttling, or regional model unavailability trigger controlled failover:
1. Client sends a request to the AI Gateway.
2. Gateway authenticates the caller and validates quota/token budgets.
3. Gateway forwards the request to Amazon Bedrock.
4. On success, Gateway returns the response to the client.
5. On recoverable errors, Gateway executes bounded retries.
6. If failures persist, Gateway routes the request to a fallback third-party AI provider.
7. Gateway normalizes the response payload via an adapter before returning it to the client.

**Important distinction:** Only transient failures (timeouts, network drops, sustained throttling) should trigger fallback. Client errors—such as malformed payloads, invalid model IDs, or unauthorized requests—must be returned directly rather than blindly failed over.

---

### Circuit Breaker Protection Against Retry Storms
When Bedrock experiences sustained errors, continuing to hammer the primary route increases latency and system pressure. A **Circuit Breaker** manages three states:
- **Closed:** Bedrock operates normally.
- **Open:** Sustained failures detected; Gateway temporarily routes traffic directly to the fallback provider.
- **Half-Open:** Gateway sends limited probe requests to verify whether Bedrock has recovered.

Because Bedrock and external providers differ in output style, context windows, token accounting, and API schemas, the Gateway includes an **adapter layer** to maintain a consistent API contract while noting that fallback improves availability rather than guaranteeing identical model outputs.

---

### Protecting Credentials with AWS Secrets Manager
External AI provider API keys must never be hardcoded in source code, Docker images, or Git-tracked configuration files. **AWS Secrets Manager** stores fallback API keys, custom endpoints, and rotation metadata centrally:
- **Primary Route (Amazon Bedrock):** `Gateway → IAM Role → Bedrock` (IAM Task Role on ECS or Instance Profile on EC2 — zero static keys).
- **Fallback Route (External Provider):** `Gateway → Secrets Manager → API Key → Fallback Provider`.

---

### End-to-End Observability with Amazon CloudWatch
The AI Gateway emits structured logs and metrics to **Amazon CloudWatch**:
- **Per-request log fields:** Request ID, active provider and model, latency, input/output token counts, success/failure status, fallback trigger reason, and retry count.
- **Key operational metrics:** Success rate, throttling rate, fallback rate, average and p95 latency, total token consumption, quota-rejection count, and per-provider error counts.

---

### When Should You Adopt an AI Gateway?
An AI Gateway delivers strong value when multiple applications share AI capacity, organizations need centralized quota and token-cost governance, multi-provider resilience is required, or models must be swapped without modifying clients. For small prototypes with low traffic, calling Amazon Bedrock directly remains simpler until scale, cost control, and high availability become priorities.

---

### Conclusion
An AI Gateway is far more than a simple proxy—it is a centralized control plane for traffic management, quota enforcement, token budgeting, credential isolation, observability, and multi-provider resilience. Pairing Amazon Bedrock as the primary route with a controlled fallback provider, AWS Secrets Manager, and CloudWatch prevents single-provider lock-in while requiring thoughtful evaluation of cross-model quality, cost, and data compliance before production rollout.

---

### References
- [AWS — Quotas for Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html)
- [AWS — How Amazon Bedrock Counts Tokens](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas-token-burndown.html)
- [AWS — Optimize Your Applications for Scale and Reliability on Amazon Bedrock](https://aws.amazon.com/vi/blogs/machine-learning/optimize-your-applications-for-scale-and-reliability-on-amazon-bedrock/)
- [AWS — Improve Operational Visibility for Inference Workloads on Amazon Bedrock](https://aws.amazon.com/vi/blogs/machine-learning/improve-operational-visibility-for-inference-workloads-on-amazon-bedrock-with-new-cloudwatch-metrics-for-ttft-and-estimated-quota-consumption/)
- [AWS — AWS Secrets Manager User Guide](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [AWS — Amazon CloudWatch User Guide](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html)
