# R0 Finalization & Handoff — AWS Self-Healing

**Date:** 2026-12-10  
**Scope:** R0-1 shared contract implementation, R0-2 Bedrock configuration decision/adapter review, R0-3 least-privilege IAM implementation, offline verification, and Person 2 R1 handoff.  
**Overall status: `R0 BLOCKED — IMPLEMENTATION CHANGES MADE; EXTERNAL/ENVIRONMENT VERIFICATION PENDING`.** R0 is not marked complete because current Terraform validation could not run in this environment, the legacy SSM state migration has not been executed/reviewed, and AWS account/Region/model access and invocation remain unverified. No AWS/Bedrock/GitHub API, Terraform plan/apply/destroy/deploy, commit, or push was performed.

## 1. Finalization Summary

The R0 design choices from the research and IAM documents have now been implemented in the repository where safe to do so:

- **Primary:** Amazon Nova Lite v1, `amazon.nova-lite-v1:0`, direct regional Converse; proposed deployment Region remains `us-east-1`, pending owner verification.
- **Fallback:** Nova Pro v1, `amazon.nova-pro-v1:0`, manual configuration switch only. Its exact IAM ARN is added only when `enable_nova_pro_fallback=true`; no automatic failover.
- **Routing/IAM:** one `bedrock:InvokeModel` statement scoped to exact foundation-model ARNs; no inference-profile ARN, streaming action, or wildcard.
- **Secret lifecycle:** removed Terraform ownership of the SSM SecureString value. Provision/rotation are out-of-band. A state-only migration is required if an existing state still tracks the removed resource; that migration was not run.
- **Timeout budget:** Orchestrator Lambda default is 120 seconds. Bedrock botocore connect/read timeouts are 3/20 seconds and application retry count is one retry (two calls max); bounded model retry worst case is approximately 46.25 seconds including the current backoff, leaving time for evidence and GitHub work. This is a conservative design budget, not a measured production latency guarantee.

R1 development may proceed against these source-level contracts. **This is not deployment approval or evidence of live Bedrock readiness.**

## 2. R0 Contract Audit and Findings

| Finding | Current disposition | Evidence / remaining work |
|---|---|---|
| M-01 — Lambda architecture | **Implemented** | Both Lambda resources now explicitly set `architectures = ["x86_64"]`. Terraform validation after the edit is pending because Terraform CLI is not on PATH in this execution environment. |
| M-02 — `MAX_PATCH_CHARS` | **Implemented** | Orchestrator environment injects `MAX_PATCH_CHARS="2000"`, matching the Python default. Static Terraform/Python env comparison passes. |
| M-03 and M-06 — numeric minimum drift | **Implemented; duplicate finding** | Python config now enforces output tokens ≥128 and input chars ≥1000 to match Terraform. Tests cover below-minimum rejection and exact-minimum acceptance. |
| M-04 — read vs patch allowlist wording | **Implemented at source contract** | Terraform variable description now calls `allowed_files` an evidence-read allowlist and states patch validation independently restricts writes. Wider product/documentation cleanup remains Person 2 R1 work. |
| M-05 — SSM secret lifecycle | **Configuration corrected; state transition pending** | Removed `aws_ssm_parameter` resource and changed output to the configured path only. Runbook now requires out-of-band provisioning and warns that any existing tracked resource must be removed from state via an approved state-only migration before a future apply; no state was read or changed. Historical state might have contained a value and needs owner/security review without printing it. |
| R0-3 — Bedrock IAM | **Implemented statically; Terraform validation pending** | Direct Nova Lite ARN is always allowed. Exact Nova Pro ARN is conditional on `enable_nova_pro_fallback`, default false. No profile, stream, or wildcard permission. Account partition/Region and effective policy remain unverified. |
| M-07 — duplicate delivery / operational risks | **R1/pre-deployment gate, not an R0 code change** | Keep current AWS-managed at-least-once/best-effort semantics; do not add queue, DLQ, or durable lock in R0. Person 2 documents/tests the accepted limitations under R1-5; accountable owner acceptance is required before deployment. |
| M-08 — stale counts/model documentation | **Assigned to Person 2 in R1-4** | Broad README/summary/detailed-plan cleanup is intentionally not part of this implementation. Use verified current test inventory and selected-model caveats; do not claim account access. |

The R0/P1 labels in the older remediation plan mix scheduling priority and formal closure criteria. For this handoff, M-01 through M-05 (M-03=M-06) and the Bedrock IAM correction are treated as R0 implementation conditions because the existing closure criteria explicitly require them. M-07 remains R1-5 risk acceptance; M-08 remains R1-4 documentation cleanup.

## 3. Bedrock Model, Converse, and Response Checks

- Terraform defaults `bedrock_model_id` and the example tfvars to `amazon.nova-lite-v1:0`; valid configured IDs are restricted to Nova Lite and Nova Pro. The deployment owner must confirm actual account/Region availability before deployment.
- `enable_nova_pro_fallback` defaults to `false`. To intentionally switch the configured ID to Nova Pro, the operator must also enable its exact IAM permission. The application does not automatically fall back.
- The existing adapter still calls `bedrock-runtime` `Converse` with `temperature=0.0`, `maxTokens=1500`, system/user text messages, and extracts the returned text before the strict seven-field response validator and Terraform-only patch validator.
- Offline test now asserts the chosen Nova Lite ID is passed as `modelId` and verifies the Converse inference settings and response validation. No model request was sent.
- Native constrained JSON output is not assumed for Nova Lite. Prompt, response-schema validation, patch validation and human PR review remain separate controls.
- Model availability, account enablement, quota, SCP/permission-boundary compatibility, regional pricing and actual authorization are **`PENDING VERIFICATION`**.

### Timeout assessment

Previous defaults were Orchestrator Lambda 60 seconds, botocore connect/read 5/25 seconds, and two application retries (up to three model calls). In a worst-case timeout sequence, the model call alone could take about 90.75 seconds including backoff, exceeding Lambda's 60-second timeout. R0 therefore sets Lambda timeout to 120 seconds, connect timeout to 3 seconds, read timeout to 20 seconds, and one application retry. The two maximum model attempts consume about 46.25 seconds, leaving roughly 73.75 seconds for log/evidence and GitHub work. Actual end-to-end latency is not measured; review CloudWatch duration/error metrics in an authorized later deployment and tune only with evidence. This 120-second setting is below Lambda's 900-second maximum.

## 4. R0 Implementation Details

### Terraform

- Both Lambda resources pin `x86_64`.
- Orchestrator injects `MAX_PATCH_CHARS="2000"`.
- Bedrock IAM is `bedrock:InvokeModel` over direct foundation-model ARNs only. Nova Lite ARN is unconditional; Nova Pro is conditional on the opt-in flag.
- `bedrock_model_id` accepts only the two documented direct IDs; the example uses Nova Lite. This does not establish account access.
- `aws_ssm_parameter.github_token` was removed. Terraform output now returns only `var.github_token_parameter_name`; execution-role IAM still grants `ssm:GetParameter` on the exact computed parameter ARN.
- The `.terraform.lock.hcl` remains unmodified. `.terraform/`, `.builds/`, state, and real tfvars remain excluded by existing ignore rules; do not commit state or secret-bearing inputs.

### Python and tests

- Runtime numeric validation now matches Terraform minima (128 output tokens, 1000 input chars).
- Bedrock client uses connect timeout 3 seconds, read timeout 20 seconds, SDK `max_attempts=1`, and one application retry.
- Tests verify the selected model ID, Converse request configuration and validated response behavior using fakes only.
- New static tests compare Terraform-injected keys with Python-consumed keys, assert architecture/env/IAM/SSM boundaries and validate the fallback opt-in shape.

## 5. Verification Results

| Check | Result | Evidence / limitation |
|---|---|---|
| TDD red phase | **PASS** | New contract/minimum/timeout tests failed for the expected missing implementation before code changes. |
| Focused regression tests | **PASS** | `pytest tests/test_infrastructure_contract.py tests/test_config_contract.py tests/test_model_response_validation.py -q`: 33 passed at the time run. |
| Full Python suite | **PASS** | `.venv\Scripts\python.exe -m pytest -q`: 121 passed. |
| Python compile | **PASS** | `.venv\Scripts\python.exe -m compileall -q lambda tests`. |
| Static contract comparison | **PASS** | Automated test compares all Terraform Orchestrator environment keys with Python config-consumed keys, excluding runtime-provided/optional-only variables. |
| IAM static review | **PASS** | Automated structural checks confirm direct Nova Lite model ARN, conditional Nova Pro ARN, `bedrock:InvokeModel`, and no profile/stream/wildcard. No AWS policy simulator was run. |
| Secret-marker scan | **PASS (heuristic only)** | Terraform `.tf` configuration, `terraform.tfvars.example`, and generated Lambda ZIPs under `terraform/.builds` scanned for common GitHub/AWS key and private-key markers; none found. Ignored real tfvars and Terraform state were deliberately not read. Pattern scanning cannot guarantee detection of every secret format. |
| Terraform fmt | **BLOCKED in this environment** | `terraform` command is not recognized in the current execution shell. The earlier user-reported pass predates these edits and does not verify this checkout. |
| Terraform validate | **BLOCKED in this environment** | Same CLI availability limitation; do not treat prior validation as verification after these edits. No plan was run. |
| Terraform archive output | **NOT VERIFIED** | Existing `.builds` ZIPs were scanned for common secret markers only; provider-generated package contents/importability were not revalidated in this task. |
| AWS/Bedrock/GitHub behavior | **NOT RUN / PENDING VERIFICATION** | No service APIs, credentials, account metadata or live invocation used. |
| Terraform state migration | **PENDING OPERATOR ACTION** | No state file was found in the Terraform directory inventory, but no state/history was inspected. If another backend/state tracks the old resource, operator must handle state-only unmanagement before apply. |

## 6. Remaining Blockers and Close Criteria

Do **not** report `R0 COMPLETE` until all applicable items are resolved:

1. **Terraform validation:** run `terraform fmt -check -recursive` and `terraform validate` in an authorized local environment against this exact source. `terraform init` may be repeated if needed; no plan is required for this task.
2. **SSM ownership migration:** determine whether any state/backend tracks the removed `aws_ssm_parameter.github_token`. If it does, an authorized operator must perform and review a state-only removal that does not delete the live parameter, protect state history, and rotate the token if exposure is plausible. No such migration was run here.
3. **AWS identity and Bedrock:** owner confirms account, partition, actual Region, Nova Lite access/quota, effective policy constraints and current pricing; then an explicitly approved synthetic Converse smoke test can verify runtime behavior. This is `PENDING VERIFICATION` and was not attempted.
4. **R1-5 deployment risk gate:** obtain accountable acceptance for at-least-once/concurrent duplicate behavior, closed-PR retained-branch edge case and heuristic redaction residual risk before enabling deployment.
5. **R1-4 docs cleanup:** Person 2 reconciles README, summary and detailed project plan counts/model wording against the actual source/test inventory.

## 7. Person 2 R1 Handoff

R1 may proceed without revisiting these source-level decisions:

1. Keep `MODEL_MODE=mock` for offline tests; deployment candidate is `amazon.nova-lite-v1:0` via direct regional Converse, proposed `us-east-1` pending owner confirmation.
2. Keep `temperature=0.0`, `maxTokens=1500`, strict response validation, patch validation and mandatory human-reviewed PR. No automatic model fallback or cross-Region profile.
3. Nova Pro is a manual alternative only: configure the Nova Pro model ID and enable the matching exact IAM ARN together; no automatic permission broadening.
4. Preserve Lambda `x86_64`, Orchestrator `MAX_PATCH_CHARS=2000`, validation minima 128/1000 and the 120-second Lambda / 3-second connect / 20-second read / one application retry budget unless later measurements justify a reviewed change.
5. Keep real GitHub token provisioning and rotation out-of-band. Do not reintroduce an SSM resource holding a secret value; ensure legacy state migration is handled by the authorized operator before any apply.
6. Person 2 owns M-08/R1-4 documentation cleanup and M-07/R1-5 risk acceptance/runbook documentation. No durable lock/DLQ or expanded redaction system should be added without a separately approved scope decision.
7. R1 tests remain offline/fake-based; no real Bedrock, AWS, or GitHub calls.

## 8. Safety and Change Record

Implementation touched only R0-scoped Terraform, Python configuration/model adapter, tests, the shared contract, and SSM/deployment documentation. No README/summary/detailed-plan cleanup for M-08 was performed. No credentials, ignored tfvars, Terraform state, or state history were read. No AWS, Bedrock or GitHub API/CLI was called; no Terraform plan/apply/destroy/deploy, state mutation, commit or push occurred.
