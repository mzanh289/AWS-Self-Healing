---
title: "State & AWS Deployment"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

This section walks through provisioning the S3 remote state backend and deploying all 27 serverless AWS resources to `us-east-1` with Terraform.

#### Contents
1. **[5.3.1. Bootstrap S3 Remote State](5.3.1-bootstrap-state/)** — Prepare local `.tfvars` files, create the encrypted S3 state bucket (6 resources), and initialize the S3 backend with native lockfile (`use_lockfile=true`).
2. **[5.3.2. Plan & Deploy 27 AWS Resources](5.3.2-deploy-stack/)** — Review the saved Terraform execution plan, apply all 27 serverless resources, confirm SNS email alerts, and verify Lambda & IAM roles in AWS Console.
