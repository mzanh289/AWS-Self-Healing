# Phase I Approval Gate and Phase J Deployment Checklist

**Status:** `PHASE I — DECISION PREPARATION; PHASE J ACTIONS NOT AUTHORIZED`.  
**Purpose:** Complete and evidence owner decisions in Phase I; the deployment/validation sequence is a Phase J plan only. This checklist grants no AWS/API, state, secret, deployment or decommission authority.

## Gate 0 — Owner authorization package

Do not proceed while any mandatory item is blank or pending:

- [ ] Target account, Region and intended environment are recorded; account identity is verified by the named operator through the approved workflow without exposing credentials.
- [ ] Named deployment operator, independent approver, incident contact, stop authority and rollback authority are recorded.
- [ ] Change window and allowed action scope are approved.
- [ ] Monthly budget limit, acceptable Bedrock usage, lab lifetime, billing-response owner and notification address are approved. Budget is not a hard cap.
- [ ] Risk owner disposition is recorded for the ten residual risk areas in [`phase-h-owner-decisions.md`](phase-h-owner-decisions.md); no risk is accepted by this checklist.
- [ ] GitHub test repository/base branch, PAT scope/expiry/rotation/revocation owner, branch protection and reviewer policy are approved. Credential value is entered only through an approved secret channel, never in chat/docs/tfvars.
- [ ] Exact Bedrock model ID/Region, entitlement/quota, data classification and usage policy are approved.
- [ ] R1-1 provider-lock maintainer review and R1-5 owner risk disposition have actual recorded evidence; see [`r1-risk-disposition.md`](../reports/r1-risk-disposition.md).
- [ ] FCAJ scope is separately gated by primary requirements/template provenance and stamp date; do not conflate AWS readiness with submission readiness.

**Required record:** signed/approved change or decision reference, date, scope, approver, operator and expiry. No identity credentials in this file.

## Gate 1 — Toolchain and repository revision

- [ ] Start from a protected, reviewed repository revision; preserve existing working changes and ensure no real `terraform.tfvars`, state, plan, token or credentials are in source control.
- [ ] Confirm Terraform >=1.10.0 (native S3 lockfile), AWS provider version from reviewed lockfile, Python 3.12 compatibility assumptions and project virtual environment.
- [ ] Run offline Python tests, Terraform fmt and root validation before account operations; record actual output and status.
- [ ] Review current ZIP package inputs/exclusions and package hashes without claiming deployed runtime proof.
- [ ] Do not run Terraform from this checklist until gates 0 and 2 are separately approved.

## Gate 2 — Backend bootstrap and state ownership

Canonical design and owner approvals are in [`terraform-state-backend.md`](terraform-state-backend.md) and [`phase-h-owner-decisions.md`](phase-h-owner-decisions.md).

- [ ] Owner approves account, Region, globally unique bucket name, bootstrap identity, budget, encryption standard, state retention, local bootstrap-state storage and recovery procedure.
- [ ] Independent reviewer confirms bootstrap S3 bucket: versioning, SSE-S3 (or approved CMK), full Block Public Access, owner-enforced ownership, HTTPS-only bucket policy, `force_destroy=false`, `prevent_destroy=true`.
- [ ] Confirm bootstrap and app use compatible AWS provider constraints and Terraform core >=1.10.0. App minimum currently set to >=1.10.0; bootstrap minimum is >=1.10.0.
- [ ] Initial bootstrap root must remain backendless while the bucket is created. Before any bootstrap init/plan/apply, obtain separate explicit authorization and use protected encrypted local state outside the repository.
- [ ] Review complete bootstrap plan and apply only through separate authorization; then verify controls with approved read-only evidence. No `-target` or `-auto-approve` for initial creation.
- [ ] Preserve a protected encrypted bootstrap state backup; migrate bootstrap state to its separate key only with explicit state-migration approval and reviewed rollback plan.
- [ ] Determine whether project local/legacy state exists using the approved secret-safe process; do not read/expose raw state. Specifically resolve any historic secret-bearing SSM state implications.
- [ ] Decide `migrate-state` versus empty new key only after state provenance is confirmed. Never silently initialize over a populated/unidentified state.
- [ ] Add the application S3 backend only through a separate reviewed change; use a distinct app key and `use_lockfile=true`. Do not grant the application deploy role permission to change or destroy the backend.
- [ ] Test lock contention and state restore only in an approved isolated environment; preserve lock objects/history, never remove a lock to bypass an active run.

## Gate 3 — Application plan review

- [ ] Verify GitHub SSM SecureString metadata exists through an approved secret process; do not display/decrypt the value. Confirm KMS choice and exact access policy.
- [ ] Confirm direct Bedrock model ID and Region access/quota through authorized evidence; do not infer from model defaults.
- [ ] Fill only approved non-secret Terraform variables in a protected ignored file; positive Budget amount and operations recipient are owner-supplied.
- [ ] Run `fmt` and `validate` in approved workspace; prepare a saved plan only after backend/account authorization.
- [ ] Independent reviewer checks account/Region, state key/lock, IAM actions/resources, model ARN, token parameter ARN, runtime/package, event pattern, DLQ, table protections, SNS/Budget settings, cost assumptions and every replacement/deletion.
- [ ] Reject plan if identity, Region, state lineage/key, resource ownership or any replacement/deletion is unexpected.
- [ ] Store plans only in the approved restricted location; sanitize review evidence and do not publish plan/state contents.
- [ ] Approver authorizes the exact reviewed plan and change window separately before apply.

## Gate 4 — Live validation matrix

Use only approved isolated account/repository and one controlled test event at a time. A Demo invoke is a real incident trigger, can incur model cost and may create a real GitHub PR.

| ID | Validation | Pass criterion | Evidence (sanitized) | Status |
|---|---|---|---|---|
| I-01 | Deployment identity/Region and Lambda package config | Exact approved account/Region, Python 3.12 runtime, expected handler/environment keys and package source/hash. | Timestamped approved identity/config evidence; no secret values. | NOT STARTED |
| I-02 | Demo failure and CloudWatch | Controlled invoke produces intended `KeyError`, logs and alarm transition. | Timestamped invoke result, alarm history and redacted log evidence. | NOT STARTED |
| I-03 | EventBridge route and DLQ | Expected rule routes ALARM; delivery failure becomes visible in DLQ only in an approved fault test. | Rule/target config and correlated logs/queue metrics. | NOT STARTED |
| I-04 | DynamoDB coordination | Same-incident contention and lease/pending marker behavior match design; no manual deletion. | Sanitized state/outcome evidence; no item data beyond approved metadata. | NOT STARTED |
| I-05 | Evidence/redaction | Only allowlisted files and bounded logs reach model; approved data classes only. | Redaction tests/payload review with synthetic data; no raw prompt or secret. | NOT STARTED |
| I-06 | Bedrock | Exact approved model responds within approved usage/latency; schema/patch validation passes. | Model ID, status, token/latency metadata only. | NOT STARTED |
| I-07 | GitHub PR | Expected branch/diff/PR in test repo; required reviewer; no merge/deploy. | PR URL/state and reviewed diff under owner policy. | NOT STARTED |
| I-08 | Duplicate/timeout/ambiguous PR | Duplicate is safely reconciled; unknown side effect fails closed for manual recovery. | Sanitized incident record and approved recovery owner disposition. | NOT STARTED |
| I-09 | Manual DLQ recovery | Each message reconciled with durable incident state and GitHub history before any redrive. | Per-message disposition; never blind replay/purge. | NOT STARTED |
| I-10 | Cost/notifications | Budget/SNS/operational alarms arrive and response owner acknowledges; actual cost assumptions recorded. | Sanitized notification and billing evidence. | NOT STARTED |
| I-11 | Service recovery | Only after separately approved human merge/deploy, independent health check confirms expected behavior. | Change record and independent health metrics. | NOT STARTED |

Do not mark the app “recovered” because a PR was created. No stage is `LIVE VERIFIED` until its direct evidence is recorded.

## Gate 5 — Stop, rollback and cleanup

- [ ] Stop on wrong account/Region, unexpected plan, missing/ambiguous state, secret exposure, model/access failure, DLQ event, unexpected PR, budget alert or unknown external side effect.
- [ ] Use named stop authority; disabling EventBridge, changing resources or changing routing is itself a separately approved AWS mutation.
- [ ] Preserve state versions, coordination evidence, logs, DLQ messages and GitHub PR/branch metadata per owner retention policy.
- [ ] Rollback is a reviewed, separately authorized change; never force-copy state, manually delete a lock, delete unresolved markers, or remove `prevent_destroy` as a convenience.
- [ ] Use [`workshop/cleanup.md`](../../workshop/cleanup.md) only as procedure design; complete each item under a separately approved decommission change.
- [ ] Revoke the GitHub token separately; review SSM/KMS, state versions and actual billing. Terraform stack teardown alone does not revoke credentials or guarantee deletion of protected resources.

## Phase I exit criteria — approval gate only

Phase I may close only when the owner has recorded governance values, backend design and state-provenance decision path, GitHub/Bedrock/security/cost decisions, risk dispositions, maintainer review, named authorities, and the exact separate approvals required for each Phase J action. No AWS execution is part of Phase I. If any input is missing or the state provenance remains unknown, record `PARTIAL`/`BLOCKED` and do not start Phase J.

**Phase J** is the separately authorized bootstrap, backend adoption, reviewed plan/apply, live testing and cleanup work described in [the Phase J handoff](phase-j-deployment-handoff.md).
