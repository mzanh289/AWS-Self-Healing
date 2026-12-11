# Phase H — Technical Readiness Review

**Reviewed:** 2026-12-11 (UTC+07:00)  
**Baseline:** `main` at `57acd8772f0a5e8e670f81998013bfe99c3002aa`; pre-existing Phase A–G changes preserved.  
**Scope:** Repository/source/HCL/tests and local artifacts only. No AWS, GitHub, Bedrock, credentials, Terraform state or remote Git operation was accessed.

## Outcome

**PARTIAL — READY FOR OWNER APPROVAL PACKAGE, NOT READY TO DEPLOY.** The reviewed source supports a failure-detection → evidence/model analysis → validated GitHub PR workflow. It does not merge, apply, deploy or prove service recovery. Owner approvals, remote state adoption, AWS runtime/integration evidence and FCAJ primary sources remain gates.

## Findings / defect register

| ID | Severity | Evidence | Impact | Recommendation / status |
|---|---|---|---|---|
| H-TECH-01 | **Medium — fixed offline** | `terraform/bootstrap/versions.tf` required >=1.10 for S3 `use_lockfile`; application `terraform/versions.tf` previously allowed >=1.6. | A future remote backend adoption could be attempted with a core version that lacks the native lockfile contract. | Raised app root to >=1.10.0; source contract test confirms both roots. Root static validation passed. This does not add a backend stanza or authorize state work. |
| H-TECH-02 | **Low — fixed offline** | Bootstrap `state_bucket_name` regex constrained syntax but allowed some AWS-reserved S3 name prefixes/suffixes. | A chosen value could fail later during bucket creation; exact global availability still cannot be tested offline. | Added local prefix/suffix exclusions and regression contract test. HCL formatted; bootstrap validation not run because `init` is prohibited. |
| H-TECH-03 | **High gate — unresolved by design** | `terraform/` has no backend block; `terraform/bootstrap/` is an independent local-state root; ignored state may exist and was not inspected. | Risk of duplicate/unidentified state and unsafe deployment/migration. | Keep deployment blocked until owner confirms state provenance, bucket/key and migration-vs-empty-key choice with protected rollback. No state access or migration performed. |
| H-TECH-04 | **High gate — unresolved** | Source reads GitHub content and CloudWatch logs, sends bounded evidence to configured Bedrock, then writes branch/commit/PR; no live evidence. | Real permissions, data governance, redaction residuals and external side effects are unverified. | Owner approves GitHub test repo/token scope, reviewer/branch rules, allowed evidence classes, exact model/Region and synthetic test. No APIs or credentials accessed. |
| H-TECH-05 | **Medium gate — unresolved** | Existing SQS DLQ has no consumer/replay automation; cleanup docs require manual reconciliation; table and queue have `prevent_destroy=true`. | Failed deliveries and durable markers need explicit manual handling; normal stack destroy will not remove protected resources. | Name a recovery/decommission owner and approve a runbook; preserve markers/messages; never blind replay/delete or remove guards. |
| H-TECH-06 | **Medium gate — unresolved** | Managed Lambda runtime is `python3.12`; project archive contains source; code imports boto3/botocore from runtime; package files are ignored build outputs. | Local checks cannot prove managed SDK version, deployed package contents or actual handler invocation. | Review ZIP contents/hash offline; verify actual Lambda configuration/runtime only after approved deployment. |
| H-TECH-07 | **Medium gate — unresolved** | IaC includes AWS Budget/SNS, but no account pricing, alerts, billing or Bedrock usage evidence. | Budget alerts are not a hard spend limit; true cost remains uncertain. | Owner sets monthly limit, lab duration, Bedrock usage/response owner; use Region/account-specific pricing before deployment. |
| H-TECH-08 | **High gate — unresolved** | FCAJ source pages and exact template provenance were not retrieved; current repository contains Markdown only. | Workshop compliance, site structure, licensing and deadline cannot be verified. | Obtain primary requirements/template/date; do not build from a guessed template or claim compliant. See FCAJ verification report. |
| H-TECH-09 | **Low — labeled offline** | `docs/planning/person-1-aws-infrastructure-plan.md` contains historical Terraform/resource/SSM/validation assumptions that no longer match current code. | Readers could mistake a legacy plan for current deployment procedure. | Added a warning banner linking current sources; retained historical content rather than silently rewriting the record. |

## Backend consistency review

- **Root separation:** Yes. `terraform/bootstrap/` is a separate root and contains no backend block; application root remains separate with no backend block. Initial bootstrap is not dependent on an S3 bucket it has not yet created.
- **Provider constraints:** Both roots constrain `hashicorp/aws` to `~> 5.0`; application additionally requires `hashicorp/archive ~> 2.4`. Bootstrap lockfile copied from the application contains an extra Archive selection, but bootstrap HCL does not require it. No version mismatch found in the declared AWS constraint/lock selection inspected.
- **Terraform core:** Both roots now declare `>=1.10.0`, the native S3 lockfile minimum. Local CLI is Terraform v1.17.3. Neither fact means state backend is configured or migration is approved.
- **Bucket name input:** Required owner input, syntactically constrained, and reserved S3 prefixes/suffixes now rejected by static HCL expression. Validation cannot prove global name availability or all account/partition conditions.
- **Controls:** versioning, SSE-S3, all four public-access block flags, owner-enforced ownership, TLS-only deny policy, `force_destroy=false`, and bucket `prevent_destroy=true` are declared. No lifecycle expiration is configured pending owner retention policy.
- **Locking and IAM:** Terraform S3 native locking is an object behavior, not an AWS table; its IAM requires exact state and lock object access. Bootstrap/deploy IAM is not provisioned in this root and remains an account-admin review item.
- **State risks:** No S3 backend stanza, no state reads, no `init`, no plan/apply, no state migration. Ignored local state may exist. The guide's separate bootstrap/app keys avoid a circular dependency and state-key collision in the proposed design.
- **Rollback:** Design preserves S3 versions and a protected pre-migration backup, but restore and lock contention have not been exercised. Recovery needs a separate owner-approved isolated test.

## Application/source alignment

| Area | Current source finding | Evidence boundary |
|---|---|---|
| Runtime/handler | Both Lambda resources specify `python3.12` and `handler.handler`. | HCL only; no deployed runtime. |
| Demo failure | Handler expects `REQUIRED_BUCKET`; Terraform intentionally configures `REQUIRED_BUKET`. | Source/fixture; no CloudWatch metric/alarm evidence. |
| Event flow | CloudWatch alarm state event filtered by alarm name and ALARM; target invokes Orchestrator; SQS DLQ attached. | HCL only; delivery/retry behavior not live verified. |
| Coordination | DynamoDB conditional lease and persistent PR-create intent; lease does not form transaction with GitHub. | Source + offline fake tests; no exactly-once guarantee. |
| Evidence/model | Bounded CloudWatch logs and allowlisted GitHub source; supported secret pattern redaction; model JSON/patch validators. | Offline tests; heuristic residuals and data governance remain. |
| GitHub side effects | Branch/commit and PR create flow checks current/history and fails closed on ambiguous create with pending marker. | Fake API tests; real API visibility/races/permissions unverified. |
| Recovery | Pipeline terminates at human-reviewed PR; no automatic merge/apply/deploy/health confirmation. | Source and Terraform permission scope; real repository protections unverified. |
| Cleanup | Coordination table and SQS DLQ protected by `prevent_destroy`; decommission requires separately reviewed lifecycle operation. | HCL and docs; no teardown. |

## Current offline verification

This Phase H review adds **four** backend contract tests to the Phase A–G suite. Initial TDD run failed as expected on the application minimum and reserved S3 names. After fixes:

- New bootstrap contract tests: **4 passed**.
- Application root `terraform fmt -check -recursive`: **PASS**.
- Application root `terraform validate`: **PASS**.
- Bootstrap root `terraform fmt -check -recursive`: **PASS**.
- Bootstrap `validate` intentionally not run: not initialized; no `init` is permitted in this task.
- Full final Python suite: **210 passed across 17 modules** after Phase H contract tests and documentation updates. Phase A–G report remains a dated historical snapshot at 206/16.
- Existing Lambda ZIPs (`demo_lambda.zip`, `orchestrator_lambda.zip`) are present in ignored `terraform/.builds/`; no package was rebuilt or overwritten. Read-only CRC/member/source checks passed after newline normalization; SHA-256: demo `1ba6537884e61562f9855249065ec959afbf40c2902dd123dcf0fbfc4883ca5d`, Orchestrator `64891c0921769c24911b455ecd95626e483e0828625eab5978e3f54661fc4e32`.

All tests are offline and do not prove AWS/GitHub/Bedrock integration, effective IAM, model behavior, managed runtime, or cost.

## Phase I handoff

The operational checklist is [`phase-i-approved-deployment-checklist.md`](../planning/phase-i-approved-deployment-checklist.md). The minimum transition gates are: owner decisions recorded; risk and maintainer reviews closed; state provenance and backend/migration path approved; GitHub/Bedrock identities/data scope approved; exact plan independently reviewed; separate apply authorization; then timestamped sanitized live validation and cleanup disposition.
