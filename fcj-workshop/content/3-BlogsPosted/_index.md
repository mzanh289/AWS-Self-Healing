---
title: "Blogs Posted"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 3. </b> "
---

This section presents the three technical blogs our team published to the [AWS Study Group](https://www.facebook.com/groups/awsstudygroupfcj) community, covering CI/CD security on ECS Fargate, EC2/ALB 502–504 incident diagnostics, and Amazon Bedrock AI Gateway fallback design.

### [Blog 1 — Secretless CI/CD Pipeline on Amazon ECS Fargate: Blue-Green Deployment and Auto-Rollback](3.1-Blog1/)
Explains how to combine GitHub Actions OIDC, Amazon ECR, Amazon ECS Fargate, AWS CodeDeploy, AWS Secrets Manager, and CloudWatch Alarms to build a production CI/CD pipeline without long-lived AWS Access Keys and with automated rollback on deployment anomalies.

### [Blog 2 — Diagnosing Running EC2 Instances with Down Applications: HTTP 502 vs. 504](3.2-Blog2/)
Provides a structured outside-in troubleshooting checklist (`User → ALB → Target Group → SG/NACL → OS → Web Server → Application → Dependencies`) to distinguish HTTP 502 Bad Gateway from HTTP 504 Gateway Timeout without blind instance reboots.

### [Blog 3 — AI Gateway and Fallback Mechanisms with Amazon Bedrock: Token Control and Throttling Mitigation](3.3-Blog3/)
Details how an AI Gateway layer between client applications and Amazon Bedrock centralizes rate limiting, token budgeting, circuit-breaker fallback to secondary providers, AWS Secrets Manager key protection, and CloudWatch observability.
