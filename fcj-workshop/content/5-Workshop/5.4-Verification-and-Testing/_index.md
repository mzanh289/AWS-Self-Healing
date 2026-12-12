---
title: "Verification & Testing"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

This section validates the live AWS serverless pipeline end-to-end—from injecting the controlled `KeyError` in `Demo Lambda` through CloudWatch Alarms, EventBridge, SQS DLQs, **Amazon Bedrock (`amazon.nova-lite-v1:0`)**, and automatic creation of **GitHub Pull Request #2**.

#### Contents
1. **[5.4.1. Incident Trigger & Observability](5.4.1-trigger-and-observability/)** — Invoke `Demo Lambda`, verify CloudWatch Alarm transition (`OK → ALARM`), EventBridge rule routing, CloudWatch Log Groups, and both SSE-SQS queues.
2. **[5.4.2. Live Amazon Bedrock & GitHub PR #2](5.4.2-bedrock-and-pr/)** — Inspect live `MODEL_MODE = "bedrock"` logs in CloudWatch, verify PR #2 (`Review required`) and its `+1 -1` Terraform diff on GitHub, and review the full test matrix.
