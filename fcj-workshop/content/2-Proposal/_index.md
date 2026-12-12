---
title: "Proposal"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 2. </b> "
---

# Project Proposal — AWS Self-Healing Agent

### 1. Problem Statement
Misconfigured cloud environment variables cause repetitive Lambda failures and manual incident triage. Fully autonomous production auto-patching is risky; teams need an **auditable, human-in-the-loop remediation proposal workflow**.

### 2. Proposed Solution
Deploy an event-driven AWS Serverless pipeline (`Demo Lambda` → `CloudWatch Alarm` → `EventBridge` → `Orchestrator Lambda` → `DynamoDB` + `SSM SecureString` + `Amazon Bedrock` → `GitHub PR`) managed entirely via Terraform with an S3 remote state backend and native lockfile.

### 3. Key Deliverables
- 27 production-grade serverless AWS resources + S3 remote state bootstrap.
- 225 automated offline unit/contract tests (`pytest`).
- Strict patch validator & protected GitHub base branch (`Review required`, no auto-merge).
- Bilingual FCJ Workshop site deployed automatically via GitHub Actions to GitHub Pages.
