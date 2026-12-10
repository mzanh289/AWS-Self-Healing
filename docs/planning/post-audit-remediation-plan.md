# Post-Audit Remediation Plan — AWS Self-Healing

**Purpose:** Close or explicitly accept the findings from the [Post-Merge Integration Audit](../reports/post-merge-integration-audit.md) before AWS deployment. This is a planning document only; it does not authorize implementation, AWS access, or deployment.

## 1. Executive Summary

The repository is suitable for continued offline integration work, but **not yet ready for AWS deployment**. The available audit evidence reports 110 Python tests passing, Python compilation and JSON fixture checks passing, and a manually produced ZIP inspection passing. Terraform `init`, `fmt -check -recursive`, and `validate` were reported as successful by the user; the earlier audit did not independently rerun them. Those user-reported results are not a Terraform CLI blocker, but their provenance should remain explicit.

The main deployment gates are owner sign-off on the shared contract, an explicit Bedrock model/routing decision and matching least-privilege IAM ARN scope, review of the generated Terraform provider lock file, and verification of the actual Terraform `archive_file` package. Documentation drift and operational limitations also need to be corrected or consciously accepted. No model is selected in this plan; “Amazon Ergo” is not treated as a valid model identifier.

## 2. Current Readiness Assessment

| Area | Current assessment | Evidence / caveat |
|---|---|---|
| Python implementation and offline tests | Reported green; re-run before deployment | Prior audit: 110/110 tests and `compileall` pass. Confirm against current checkout in the implementation phase. |
| Contract implementation | Static alignment in key fields; owner sign-off outstanding | Names, handler/runtime, environment keys, event shape, SSM path, IAM intent, evidence and GitHub flow are represented in source/config. See audit for per-field citations. |
| Terraform validation | User-reported PASS, not independently reverified by the audit shell | User reports `terraform init`, `terraform fmt -check -recursive`, and `terraform validate` succeeded; provider versions AWS 5.100.0 and archive 2.8.1. Preserve this provenance. |
| Lambda artifact | Partial verification | Python-generated ZIP was inspected; this does not prove Terraform `archive_file` output. |
| Bedrock | Not deployment-ready | Model/profile, region/routing and exact routed resource ARNs remain unselected/unverified. |
| Security/operations | Requires explicit acceptance | Concurrent duplicate delivery, retained branch after closed PR, heuristic redaction, and restricted patch capability remain limitations. |
| Documentation | Inconsistent | README and `summary.md` retain a 9-module count while current inventory is 12 modules; stale Bedrock wording also exists. |

**Next gate:** Complete all P0 tasks and the P1 deployment prerequisites, then re-run offline checks and hold a formal pre-deployment review. Any required AWS/GitHub/Bedrock action needs separately approved credentials, scope, cost limits, and execution authorization.

## 3. Revalidated Findings

1. **Shared contract:** Static source/config evidence aligns on the major integration fields, but this does not establish owner agreement on behavior, operational boundaries, or deployment values. Record a joint sign-off against the checklist below.
2. **Bedrock:** Terraform sets `MODEL_MODE="bedrock"`, requires a `bedrock_model_id`, and the example value is a placeholder. IAM locals construct current-region foundation-model and inference-profile ARN patterns. The Converse adapter exists, but actual model access, model/profile validity, cross-region routing, and exact IAM scope are unverified. Do not substitute “Amazon Ergo” or infer a model choice.
3. **Lock file:** `terraform/.terraform.lock.hcl` exists and is untracked. It records AWS provider `5.100.0` (constraint `~> 5.0`) and archive provider `2.8.1` (constraint `~> 2.4`). Review and track it through normal Git review. Keep `.terraform/`, state, build ZIPs, local tfvars and secrets ignored.
4. **Terraform evidence and artifact:** User-reported `init`, formatting check and validation succeeded. The audit previously could not resolve Terraform in its own shell; therefore report the commands as user-provided evidence unless they are rerun in a controlled local environment. The inspected ZIPs were created by Python, not proven outputs of Terraform’s `archive_file` data source.
5. **Documentation:** README says 9 test files/modules; `summary.md` has four stale 9-module references. Current inventory is 12 modules. `detailed-project-plan.md` contains stale “Amazon Ergo” references and old invoke naming; align descriptions to generic Amazon Bedrock Converse and state that model selection is pending.
6. **Known limitations:** Patch validation permits only Lambda environment assignments in `.tf` files; Python handler/evidence allowlisting is not permission to patch those files. Idempotency is sequential branch/open-PR/content checking rather than a durable concurrent lock. A closed PR with a retained branch is an edge case. Redaction is heuristic and cannot guarantee detection of every secret format.

## 4. Shared Integration Contract Sign-Off

Person 1 (AWS Infrastructure Engineer) and Person 2 (Self-Healing Agent & Quality Engineer) should review and record **value, source of truth, owner, and acceptance** for every item. Sign-off must be stored in the project’s normal contract/decision documentation by the owners during implementation; this plan does not edit those documents.

- [ ] **Lambda identity/configuration:** Function names; Python runtime and handler; source root/package path; architecture; timeout/memory; region and stage naming.
- [ ] **Environment:** Every Terraform-injected environment key matches Python configuration and expected type/default. Specifically confirm `MAX_PATCH_CHARS` default `2000` and distinguish runtime-provided `AWS_REGION` from Terraform-injected values. Confirm missing/invalid values fail safely.
- [ ] **Alarm/EventBridge:** Metric namespace/name/statistic/threshold/period and dimensions (including `FunctionName`); event pattern, detail schema, target and invocation permission. Test fixture and handler agree on the event shape.
- [ ] **Orchestrator behavior:** Accepted inputs, response/output schema, statuses, failure handling, correlation/log fields, retries, and deterministic branch naming are agreed and covered by tests.
- [ ] **SSM bootstrap:** Exact parameter path/name, `SecureString` type, placeholder/initialization procedure, runtime `GetParameter` behavior, and key/secret rotation owner. Do not place secret values in Terraform configuration or state.
- [ ] **Bedrock:** Model ID or inference profile ID; Converse compatibility and account/region availability; deployment region; direct versus cross-region routing; exact model/profile and routed destination ARNs; IAM resource scope. No wildcard expansion without explicit security approval.
- [ ] **IAM:** Each Lambda role action maps to an actual code path and exact required resource; log, SSM and Bedrock permissions are distinct from EventBridge’s Lambda invoke permission. Confirm no unnecessary permissions or scope broadening.
- [ ] **Evidence and patch boundary:** Evidence contents, size/retention/redaction limits, source read allowlist, and the narrower actual patch allowlist are understood. No secret-bearing evidence or unsupported file mutation.
- [ ] **GitHub workflow:** Repository and base branch, app/token permission model, branch prefix/naming, PR creation/update behavior, concurrent duplicate handling, closed-PR recovery, human review requirement, and no auto-merge/deploy are agreed.
- [ ] **Verification:** Python test/compile commands, Terraform validation provenance, and package inspection evidence are reproducible and archived without secrets.

**Sign-off record:** Person 1: __________ Date: ________  |  Person 2: __________ Date: ________  |  Security/owner acceptance (if required): __________

## 5. Prioritized Remediation Tasks

Priority definitions: **P0 — blocker** before proceeding to deployment readiness; **P1 — pre-deployment** expected before AWS deployment; **P2 — post-MVP** may be deferred if the current risk is explicitly accepted. “AWS/GitHub/Bedrock access” describes whether a task needs live access; no live access is authorized by this plan.

### P0 — Blockers

#### R0-1 — Sign off the shared integration contract
- **Owner:** Shared (Person 1 + Person 2)
- **Issue/evidence:** Contract fields are implemented in multiple places but no complete joint sign-off is recorded; see Section 4 and the audit.
- **Dependencies:** None.
- **Steps:** Compare the Terraform interface with Python configuration/handler/tests; resolve every checklist item; record authoritative values and any accepted deviations; ensure fixtures/docs reflect the agreed event and output behavior.
- **Definition of Done:** Both owners sign the checklist; no unresolved mismatch remains for function names, runtime/handler, env, event, SSM, IAM, evidence, patch scope or GitHub workflow; tests cover agreed behavior.
- **Access:** No AWS/GitHub/Bedrock access required for static sign-off.

#### R0-2 — Decide Bedrock model and routing
- **Owner:** Shared (Person 1 + Person 2; model/account owner supplies availability decision)
- **Issue/evidence:** `MODEL_MODE="bedrock"`; required `bedrock_model_id` is not a deployment decision, and the example is a placeholder. Converse adapter existence does not prove access or route compatibility.
- **Dependencies:** R0-1 (region/operational context).
- **Steps:** Owner supplies candidate model ID or inference profile ID; confirm Converse support and account/region availability through approved channels; decide deployment region and direct versus cross-region route; identify all exact resource ARNs used by routing; record decision and fallback/error behavior. Do not assume or select a value in this plan.
- **Definition of Done:** A dated owner-approved decision records the exact identifier, region, routing mode, access evidence, and any constraints. No placeholder or “Amazon Ergo” remains as an operational setting.
- **Access:** Static decision can begin without access; verification may require authorized Bedrock console/API access by the owner. No such calls are made as part of this plan.

#### R0-3 — Approve least-privilege Bedrock IAM resource matrix
- **Owner:** Person 1, reviewed by Person 2 and security/owner as applicable
- **Issue/evidence:** Existing IAM constructs current-region foundation-model and inference-profile ARN patterns; final resource scope cannot be confirmed until R0-2 resolves routing.
- **Dependencies:** R0-2.
- **Steps:** Map each chosen identifier and every routed destination to exact ARN patterns; compare to provider/API requirements; scope `bedrock:InvokeModel` and streaming action only if used; document why each resource is necessary; have security review exceptions.
- **Definition of Done:** Approved action-to-resource matrix matches Terraform and contains no unintended wildcard or unapproved cross-region scope; a static policy test/review passes.
- **Access:** No live API required to draft; owner may need authorized account metadata to confirm ARN forms. Do not call AWS in this planning task.

### P1 — Pre-deployment

#### R1-1 — Review and track Terraform provider lock file
- **Owner:** Person 1
- **Issue/evidence:** `terraform/.terraform.lock.hcl` exists, currently untracked; provider selections are AWS 5.100.0 and archive 2.8.1.
- **Dependencies:** None.
- **Steps:** Review provider versions/checksums and constraints; include the lock file in the normal reviewed change; keep generated local artifacts ignored. Do not hand-edit checksums.
- **Definition of Done:** Lock file is committed by an authorized maintainer in the eventual implementation change; a clean initialization respects it and review confirms no unintended provider drift.
- **Access:** No AWS access; provider registry access may be required when initializing, but not for this plan.
- **Git hygiene:** Track `.terraform.lock.hcl`. Keep `.terraform/`, `*.tfstate*`, `.builds/`, `terraform.tfvars`, and secret files ignored.

#### R1-2 — Establish reproducible Terraform validation evidence
- **Owner:** Person 1
- **Issue/evidence:** User reports `terraform init`, `terraform fmt -check -recursive`, and `terraform validate` passed. The prior audit did not independently rerun them because Terraform was not resolvable in its shell; no longer classify this as a missing-CLI blocker.
- **Dependencies:** R1-1 recommended before repeatable init; can be done in parallel with documentation work.
- **Steps:** In the project’s approved local environment, record Terraform version, working directory, commands and exit codes; rerun init, format check and validate after any Terraform/lock changes; retain sanitized output without credentials or state.
- **Definition of Done:** Current checkout passes the commands and provenance is recorded; user-provided prior results remain explicitly labeled as such until independently reproduced.
- **Access:** No AWS API; init may access provider registry only. Do not run plan/apply/destroy for this task.

#### R1-3 — Verify Terraform-produced Lambda ZIP offline
- **Owner:** Person 1, reviewed by Person 2
- **Issue/evidence:** Existing ZIP inspection was a Python-generated simulation, not Terraform `archive_file` output.
- **Dependencies:** None; use current source and archive provider.
- **Steps:** Build an isolated local-only archive verification harness using only `hashicorp/archive` and local source paths; do not include AWS provider/data sources. Inspect Terraform-generated ZIP listing/checksum; verify handler at package root, expected Python modules/dependencies, importability, and no tests, caches, secrets, tfvars or unrelated files. Compare against Terraform Lambda `source_code_hash` inputs/path.
- **Definition of Done:** Reproducible offline proof that the artifact Terraform would package contains the expected handler/dependencies at the correct root, excludes prohibited files, and matches the configured source/package path. Preserve listing/checksum, not secrets.
- **Access:** No AWS/GitHub/Bedrock access. Do not run `terraform plan`.

#### R1-4 — Correct documentation drift
- **Owner:** Person 2; Person 1 reviews infrastructure-specific statements
- **Issue/evidence:** README line 75 and `summary.md` lines 115, 121, 126, 140 say 9 test modules/files while current inventory is 12; detailed plan has stale “Amazon Ergo” and old invoke naming.
- **Dependencies:** R0-2 for final model wording; test count can be corrected independently.
- **Steps:** Reconcile test count against actual test inventory; update the stale count to 12 where accurate; replace model-specific unsupported wording with generic Bedrock Converse and explicit “model decision pending”; align naming and architecture descriptions to current source. Avoid claiming live model access.
- **Definition of Done:** README, summary, detailed plan and testing guide agree with source and test inventory; no unsupported model name/claim or obsolete invocation name remains.
- **Access:** No live service access.

#### R1-5 — Record MVP operational risk acceptance and deployment gates
- **Owner:** Shared (Person 2 documents behavior; Person 1 reviews infrastructure; service/security owner accepts risk)
- **Issue/evidence:** Sequential idempotency can race under concurrent delivery; closed PR with retained branch is an edge case; redaction is heuristic; patch capability is limited to `.tf` Lambda environment assignments while read/evidence allowlists are broader.
- **Dependencies:** R0-1; R0-2/3 for complete deployment configuration.
- **Steps:** Demonstrate current behavior in offline tests; document at-least-once/concurrency and closed-PR recovery expectations; state residual redaction risk and evidence constraints; distinguish read allowlist from patch allowlist; require human PR review and prohibit auto-merge/deploy; obtain named owner acceptance or raise a scoped fix before deployment.
- **Definition of Done:** Risks, mitigations, incident/recovery procedure and acceptance are recorded; no assumption of durable lock or perfect secret detection; deployment checklist has explicit credentials, permissions, cost and authorization gates.
- **Access:** No live access for documentation/tests; deployment approvals are separate and do not authorize execution here.

## 8. R1 Execution Status — 2026-12-10

The R1 execution was performed on `feature/self-healing-agent` under the assignment restrictions: no AWS, Bedrock or GitHub API calls; no Terraform plan, apply or destroy; no state, credentials or secret-bearing tfvars inspection; no commit or push.

| Task | Status | Evidence / remaining gate |
|---|---|---|
| R1-1 — Lock file | **PASS locally; maintainer review pending** | `terraform/.terraform.lock.hcl` is tracked and pins AWS 5.100.0 and archive 2.8.1 under the declared constraints. It was not hand-edited. |
| R1-2 — Reproducible Terraform validation | **PASS** | Terraform v1.17.3 passed `fmt -check -recursive`, `init -lockfile=readonly` and `validate` using a local provider mirror. No plan/apply/destroy was run. |
| R1-3 — Terraform-produced Lambda ZIP | **BLOCKED** | A temporary archive-only harness initialized, but `terraform console` returned `archive_file` outputs as `known after apply`; the assignment prohibits the graph evaluation needed to materialize the provider ZIP. No false Terraform-artifact claim is made. |
| R1-4 — Documentation drift | **PASS for maintained docs** | Current maintained docs now use 13 test modules, 18 Terraform variables, 11 `.tf` files, generic Bedrock Converse wording and out-of-band SSM lifecycle. Historical audit/plan snapshots retain historical findings. |
| R1-5 — Operational risk acceptance | **DOCUMENTED / NOT ACCEPTED** | Concurrency, closed-PR recovery, heuristic redaction and read-vs-write allowlist risks are documented. Named owner/security acceptance is still required; deployment gates remain open. |

See the complete execution evidence and operator handoff in [`r1-post-merge-remediation-execution-report.md`](../reports/r1-post-merge-remediation-execution-report.md).

### P2 — Post-MVP unless risk owner requires earlier work

#### R2-1 — Improve duplicate-delivery and closed-PR recovery
- **Owner:** Person 2, with Person 1 review of AWS delivery semantics
- **Issue/evidence:** No durable concurrent lock; sequential idempotency cannot guarantee race-free duplicate handling; closed PR plus retained branch needs explicit recovery behavior.
- **Dependencies:** R1-5 risk acceptance; implement earlier only if owner does not accept current behavior.
- **Steps:** Add focused tests for concurrent duplicate events and closed-PR/retained-branch states; choose the smallest MVP-compatible recovery strategy; update behavior/docs and rerun offline suite.
- **Definition of Done:** Duplicate/recovery semantics are deterministic under tested cases, or residual risk is explicitly accepted for MVP. Avoid adding a new coordination architecture without evidence it is required.
- **Access:** No live access for design/tests; eventual GitHub verification requires explicit authorization.

#### R2-2 — Expand redaction and adversarial input coverage
- **Owner:** Person 2
- **Issue/evidence:** Heuristic redaction cannot guarantee detection of all secret formats; current behavior is bounded and should not be represented as complete protection.
- **Dependencies:** R1-5.
- **Steps:** Add representative secret-format and malformed-input tests; measure false negatives/positives; document residual risk and evidence minimization. Consider broader handling only if test evidence justifies it.
- **Definition of Done:** Test coverage and limitations are explicit; no claim of comprehensive secret redaction. Keep evidence minimized and avoid logging raw content.
- **Access:** No live access.

## 6. Pre-Deployment Exit Criteria

Do not proceed to AWS deployment until all criteria are met or an explicitly authorized owner records an exception:

1. R0-1 through R0-3 complete, including the Bedrock decision and exact IAM ARN review.
2. Function/event/env/SSM/GitHub/evidence/patch contracts have two-person sign-off and tests cover the agreed interfaces.
3. Current offline Python suite and compile checks pass; test inventory and documentation are aligned.
4. Terraform lock file is reviewed/tracked; current `init`, `fmt -check -recursive`, and `validate` evidence is reproducible and provenance-labeled.
5. Terraform-produced ZIP is verified offline; handler, modules and package path match Lambda configuration; no secrets or unrelated files are included.
6. IAM is least-privilege and reviewable; SSM uses the agreed `SecureString` bootstrap path with no secret in source, tfvars, logs or Terraform state.
7. Residual concurrency, closed-PR, patch-boundary and redaction risks are either fixed within MVP scope or accepted in writing by the accountable owner.
8. A separate deployment authorization specifies account/region, approved credentials and permissions, cost boundary, rollback/stop conditions, and any GitHub/Bedrock access. This plan itself grants none of those permissions.

## 7. Deferred Items and Open Decisions

### Deferred by default
- Durable distributed/concurrent idempotency lock and broader closed-PR recovery: R2-1, unless MVP owner rejects the present risk acceptance.
- Comprehensive secret-redaction guarantees: not achievable by heuristic alone; R2-2 improves testing but should not be claimed as a guarantee.
- Architecture expansion beyond the existing MVP: not recommended absent a demonstrated requirement.

### Decisions required
- **Bedrock owner:** model or inference profile identifier, Converse compatibility, region, direct/cross-region routing, exact routed ARNs, and availability evidence.
- **Person 1 + Person 2:** final shared contract and exact IAM mapping, including any EventBridge invoke permission boundary.
- **Risk owner:** accept or require mitigation for concurrent duplicate events, retained branch/closed PR recovery and redaction residual risk.
- **Maintainer:** approve and track `.terraform.lock.hcl`; decide where validation provenance and contract sign-off are recorded.
- **Deployment owner:** approve explicit account/region, credentials, cost limits, live API permissions and operational stop/rollback conditions in a separate deployment task.

## 8. Task Summary

| Priority | Count | Tasks |
|---|---:|---|
| P0 | 3 | R0-1, R0-2, R0-3 |
| P1 | 5 | R1-1 through R1-5 |
| P2 | 2 | R2-1, R2-2 |
| **Total** | **10** | **3 blockers, 5 pre-deployment, 2 deferred** |
