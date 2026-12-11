# Person 1 — AWS Infrastructure Implementation Plan

> [!WARNING]
> **Historical planning snapshot — not current deployment guidance.** This plan contains pre-remediation inventory/configuration statements (including Terraform >=1.6, old resource counts, former SSM placeholder handling and old validation observations) that are superseded by current source and [Phase H technical review](../reports/phase-h-technical-readiness-review.md), [state backend design](terraform-state-backend.md), [deployment guide](../../workshop/deployment.md) and [Phase I checklist](phase-i-approved-deployment-checklist.md). Do not follow its old `init`/`plan`/SSM steps as current authorization. No AWS action is authorized by this archived plan.

> **Goal:** Deliver a locally validated, least-privilege Terraform deployment for the existing PR-based Lambda self-healing MVP without changing its business logic.
>
> **Architecture:** Terraform in `terraform/` owns two Python 3.12 Lambda functions, two log groups, one Lambda Errors alarm, one EventBridge route, scoped runtime IAM, and one placeholder SSM SecureString. The Orchestrator calls regional Amazon Bedrock in the deployed configuration and accesses GitHub using a runtime-fetched SSM token; human review remains the final gate. This plan does not authorize live AWS deployment.
>
> **Tech stack:** Terraform >=1.6, AWS provider ~>5.0, archive provider ~>2.4, AWS Lambda Python 3.12, CloudWatch, EventBridge, SSM Parameter Store, Bedrock Converse.

## 1. Role, scope, and handoff

### Mission and ownership
Own Terraform configuration, provider/region, Lambda deployment settings and packaging, IAM, CloudWatch, EventBridge, SSM, service environment settings, Terraform validation/readiness, cost awareness/cleanup guidance, and infrastructure documentation. Primary ownership: `terraform/`; infrastructure-only edits to `workshop/deployment.md`, `workshop/prerequisites.md`, `workshop/cleanup.md`, `docs/security.md`, `docs/cost-estimation.md`, and `docs/troubleshooting.md` are in scope when they concern deployment/IAM/operations.

### Do not change unilaterally
- Do not edit Python business logic under `lambda/`, test code under `tests/`, or fixtures. Raise a coordination note to Person 2 instead.
- Do not alter the intentional `REQUIRED_BUKET` demo fault: `terraform/demo_lambda.tf` must retain it for the workshop trigger.
- Do not change the MVP architecture, grant broad IAM (`*`), store a real token in Terraform state/vars, auto-merge, or auto-deploy.
- Do not pick a new Bedrock product/model or silently change model mode. Resolve the documented “Amazon Ergo” ambiguity via the agreement gate in the shared contract below.
- No AWS/GitHub/Bedrock live calls, resource creation/deletion, commits, or pushes as part of this plan. Live rollout is separately authorized by the owner.

### Final deliverables
1. Terraform changes (if required) with fmt/init/validate/plan evidence and packaged ZIP inspection.
2. Confirmed infrastructure contract values for Person 2, with every agreed change recorded before either branch consumes it.
3. Updated infrastructure deployment/security/cost/troubleshooting guidance and cleanup steps.
4. Handoff listing modified files, validation results, unresolved decisions, and exact live-deployment prerequisites.

## 2. Infrastructure audit — current state

**Classification key:** Completed & Verified = code and local test evidence substantiate behavior; Implemented but Not Verified = definition exists but tool/runtime/cloud behavior has not been checked; Partially Implemented = a defined MVP path has a known gap/drift; Not Implemented = absent; Blocked / Requires Decision = external access or owner agreement required. The classifications below describe this audit snapshot, not a claim of AWS deployment.

| Area / status | Evidence and impact |
|---|---|
| Provider/region/tags — **Implemented but Not Verified** | `terraform/providers.tf` takes `var.aws_region` and common tags; `terraform/variables.tf` defaults to `us-east-1`; `terraform/versions.tf` pins Terraform >=1.6, AWS ~>5.0, archive ~>2.4. No Terraform binary is available in this workspace PATH, so fmt/init/validate/plan have not run. |
| Lambda functions and ZIP source packaging — **Implemented but Not Verified** | `terraform/demo_lambda.tf` and `terraform/orchestrator_lambda.tf` define Python 3.12 `handler.handler`, runtime roles, memory/timeouts and source hashes. `terraform/data.tf` zips `lambda/demo` and `lambda/orchestrator` to `terraform/.builds/`, excluding pycache/pyc. No artifact/import validation or AWS deployment has been observed. No third-party dependency bundle is declared; boto3 is expected from Lambda runtime. |
| Demo fault — **Completed by design; live behavior Not Verified** | `lambda/demo/handler.py` reads `REQUIRED_BUCKET`; `terraform/demo_lambda.tf` deliberately sets `REQUIRED_BUKET`. Preserve this controlled mismatch; it produces the intended deterministic incident. |
| IAM/runtime least privilege — **Implemented but Not Verified** | `terraform/iam.tf`: demo role permits only CreateLogStream/PutLogEvents for its log group; orchestrator role has its log writes, demo `FilterLogEvents`, exact SSM `GetParameter`, and Bedrock `InvokeModel` on two computed model ARNs. `terraform/data.tf` trusts `lambda.amazonaws.com`; `terraform/eventbridge.tf` scopes Lambda invoke permission to the rule ARN. No live authorization has been exercised. |
| Bedrock IAM/model agreement — **Partially Implemented / Requires Decision** | `terraform/locals.tf` constructs only current-region foundation-model and inference-profile ARNs, and `terraform/iam.tf` grants only those. `docs/troubleshooting.md` acknowledges cross-region inference profiles may need destination-region model ARNs. `terraform/terraform.tfvars.example` calls Amazon Ergo an example, while `detailed-project-plan.md` describes “Amazon Ergo” as if dedicated; implementation uses generic Converse and a required `bedrock_model_id`. Do not broaden IAM or select a new model without agreement. |
| CloudWatch/EventBridge — **Implemented but Not Verified** | `terraform/cloudwatch.tf` creates 2 retained log groups and a 60-second, one-period Lambda Errors >=1 alarm. `terraform/eventbridge.tf` filters `aws.cloudwatch` / `CloudWatch Alarm State Change` / exact alarm / `ALARM`, adds target and scoped permission. No event delivery/alarm transition has been confirmed live. |
| SSM SecureString — **Implemented but Not Verified** | `terraform/ssm.tf` creates a `SecureString` placeholder `INITIALIZE_MANUALLY` and ignores value changes; runtime access is exact-parameter scoped in `terraform/iam.tf`. First apply is intentionally not operational until operator writes the PAT manually per `workshop/deployment.md`. Never display or retrieve the secret value for this audit. |
| Lambda environment contract — **Partially Implemented** | `terraform/orchestrator_lambda.tf` sets `MODEL_MODE=bedrock`, `BEDROCK_MODEL_ID=var.bedrock_model_id`, token limit, log limits, allowlist, repo/base branch, target names and parameter path. It intentionally omits reserved `AWS_REGION`; runtime obtains it. It does not set `MAX_PATCH_CHARS` (agent default is 2000). Terraform has no model-mode variable, so deployed mode is always Bedrock while local code defaults to mock. Document this split; adding a Terraform mode selector requires agreement. |
| Deployment operator IAM — **Partially Implemented** | `workshop/prerequisites.md` suggests broad deployer permissions such as `lambda:*`, `logs:*`, `cloudwatch:*`, and `events:*`; `docs/security.md` discusses runtime role least privilege but does not supply a precise deployer policy. Confusion risks overprivileged human credentials. Distinguish deployer identity from Lambda execution roles and document narrowly scoped deployment permissions/PassRole. |
| Cost/cleanup — **Implemented guidance, not verified** | `docs/cost-estimation.md` marks estimates, regional and Bedrock token assumptions, and non-Free-Tier risk; `workshop/cleanup.md` instructs destroy/cleanup. Budget creation is operator responsibility; no budget alarm/resource exists (`workshop/prerequisites.md`). Do not claim actual cost or Free Tier. |
| Terraform validation — **Not verified / locally blocked** | `Get-Command terraform` returned no executable; `terraform fmt`, `init`, `validate`, and `plan` were not run. `workshop/deployment.md` contains intended commands only. AWS deployment is not run, and docs explicitly state this (`README.md`, `workshop/deployment.md`). |

## 3. Shared Integration Contract (same contract in Person 2 plan)

These are the current-source baseline values to keep consistent. “Freeze by” means the contract must be confirmed by both members before the named dependent task; any change affecting both sides is **Requires Agreement**. Do not silently turn a suggested value into an architectural decision.

| Contract item | Baseline / schema | Definition | Owner | Consumer | Freeze by |
|---|---|---|---|---|---|
| Lambda names | `${project_name}-demo` and `${project_name}-orchestrator`; default project name `aws-self-healing-agent`, therefore `aws-self-healing-agent-demo` / `aws-self-healing-agent-orchestrator`. | `terraform/locals.tf`, `terraform/variables.tf` | Person 1 | Person 2 config and event tests | Before infra env-variable task and Person 2 integration |
| Region | `aws_region` variable; default `us-east-1`; runtime uses Lambda-injected `AWS_REGION`/`AWS_DEFAULT_REGION`, not a custom `AWS_REGION` environment entry. | `terraform/providers.tf`, `terraform/variables.tf`, `terraform/orchestrator_lambda.tf`, `lambda/orchestrator/config.py` | Person 1 | Person 2 AWS clients / model runtime | Before first plan |
| EventBridge rule | EventBridge event: `source=["aws.cloudwatch"]`, `detail-type=["CloudWatch Alarm State Change"]`, `detail.alarmName=[expected alarm]`, `detail.state.value=["ALARM"]`; forwards full standard event. `detail.configuration.metrics` must resolve the expected `FunctionName` dimension for strict validation. | `terraform/eventbridge.tf`, `fixtures/alarm_event.json`, `lambda/orchestrator/incident.py` | Person 1 defines producer; Person 2 validates consumer | Both | Before cross-branch integration |
| Orchestrator input/output | Input is standard EventBridge alarm state-change JSON (including `source`, `detail-type`, `time` and `detail` with alarm/state/configuration). `incident_id` is timestamp slug + first 8 SHA-256 hex chars for parseable timestamps (otherwise first 12 digest chars of `alarm|timestamp`); branch `agent/incident-lambda-env-<incident_id>`. Pipeline results include `status=duplicate` or `status=created` with PR details; `handler.handler` passes Lambda `aws_request_id` as correlation ID (UUID fallback in pipeline) and propagates failures after safe structured logging so Lambda/EventBridge retry semantics remain in effect. | `lambda/orchestrator/incident.py`, `handler.py`, `fixtures/alarm_event.json` | Person 2 | Person 1 EventBridge route | Before E2E |
| Environment | `PROJECT_NAME`, `TARGET_FUNCTION_NAME`, `TARGET_LOG_GROUP_NAME`, `EXPECTED_ALARM_NAME`, `GITHUB_OWNER`, `GITHUB_REPOSITORY`, `GITHUB_BASE_BRANCH`, `GITHUB_TOKEN_PARAMETER_NAME`, `MODEL_MODE`, `BEDROCK_MODEL_ID`, `BEDROCK_MAX_OUTPUT_TOKENS`, `LOG_LOOKBACK_MINUTES`, `MAX_LOG_LINES`, `MAX_INPUT_CHARS`, `ALLOWED_FILES`; `MAX_PATCH_CHARS` defaults to 2000 in Python. `AWS_REGION` reserved/injected. Terraform deployment currently hardcodes `MODEL_MODE=bedrock`. | `terraform/orchestrator_lambda.tf`, `lambda/orchestrator/config.py` | Person 1 provisions; Person 2 consumes | Both | Freeze before environment changes |
| IAM | Orchestrator: own-log `CreateLogStream`/`PutLogEvents`, `logs:FilterLogEvents` demo log ARN, `ssm:GetParameter` exact SSM parameter ARN, `bedrock:InvokeModel` exact allowed model ARN(s). Demo: scoped log writes. EventBridge invoke is Lambda resource permission scoped to rule ARN. No wildcard. | `terraform/iam.tf`, `terraform/eventbridge.tf`, `terraform/locals.tf` | Person 1 | Person 2 runtime calls | Before plan approval |
| SSM parameter | Default `/aws-self-healing-agent/github-token`; type `SecureString`, initial placeholder; operator replaces manually after apply; runtime requests `WithDecryption=true` under exact path. Secret must never enter state, logs, prompt, fixture or plan output. | `terraform/variables.tf`, `terraform/ssm.tf`, `lambda/orchestrator/github_client.py` | Person 1 infrastructure; operator supplies secret | Person 2 | Before deployment runbook sign-off |
| Bedrock mode/model | Local/offline `MODEL_MODE=mock`; deployed Terraform sets `MODEL_MODE=bedrock` and required `BEDROCK_MODEL_ID=var.bedrock_model_id`; `BedrockModelClient` uses Converse. Exact enabled regional model/profile ID is **not selected or live verified**. “Amazon Ergo” is an unresolved documentary name, not evidence of a separate integration. **Requires Agreement** to name an actual model or change mode/IAM scope. | `terraform/orchestrator_lambda.tf`, `terraform/variables.tf`, `terraform/terraform.tfvars.example`, `lambda/orchestrator/model_client.py`, `detailed-project-plan.md` | Person 1 IAM/config; Person 2 generic client/schema | Both | Before `terraform plan` with real tfvars or any live integration |
| Model JSON | Exact top-level keys: `incident_summary`, `root_cause`, `evidence` (nonempty list of exact `{source,detail}`), `proposed_changes` (nonempty list of exact `{file,old_text,new_text,reason}`), `test_plan` (nonempty string list), `risk_level` (`low|medium|high`), `requires_human_approval` (must be `true`). | `lambda/orchestrator/response_validation.py`, fixtures `model_response_valid.json` / `model_response_invalid.json` | Person 2 | Model and patch pipeline; Person 1 only documents config | Before response changes |
| Evidence package | `EvidenceBundle(incident, logs, files)`. Logs are bounded by configured lookback/line/char limits and include actionable exception; file map is redacted, normalized allowlisted paths from GitHub base ref. Prompt separates system policy from incident data and is bounded by `MAX_INPUT_CHARS`. | `lambda/orchestrator/evidence.py`, `prompt.py`, `redaction.py` | Person 2 | Model | Before evidence/prompt edits |
| Patch allowlist | Default `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`; but validator currently allows only `.tf` and HCL Lambda `environment.variables` edits, so effective MVP target is the approved Terraform environment assignment, especially `terraform/demo_lambda.tf`. Do not expand to IAM/Python. Changing list/validator requires Person 2 security review and Person 1 agreement if Terraform scope changes. | `terraform/variables.tf`, `lambda/orchestrator/config.py`, `patch_validation.py` | Person 2 rules; Person 1 maintains Terraform baseline | Both | Before patch scope changes |
| GitHub repo/branch | Owner/repo/base branch configured by Terraform vars; default base `main`. Agent branch `agent/incident-lambda-env-<incident_id>`. Contents read / branch creation / commit / PR only; no auto-merge. Existing-open-PR check occurs before model; branch reuse/commit idempotency handles partial retry. | `terraform/variables.tf`, `github_client.py`, `incident.py`, `handler.py` | Person 1 config; Person 2 client | Both | Before GitHub test doubles/integration |
| Lambda artifact | ZIPs rooted with handler/modules at archive root from `lambda/demo` and `lambda/orchestrator`; output under `terraform/.builds`; exclude `__pycache__` and `*.pyc`; handler `handler.handler`, runtime Python 3.12. | `terraform/data.tf`, `terraform/demo_lambda.tf`, `terraform/orchestrator_lambda.tf` | Person 1 | Person 2 source module layout | Before packaging checkpoint |
| Logging/correlation | One-line JSON stage events; `handler.handler` uses Lambda `aws_request_id` as correlation ID when available (pipeline generates UUID fallback); incident ID deterministic from alarm/time. Stages include RECEIVED, VALIDATED, EVIDENCE_COLLECTED, MODEL_INVOKED, MODEL_RESPONSE_VALIDATED, branch/commit/PR, FAILED. Never log prompt/raw model output/token. | `lambda/orchestrator/logging_utils.py`, `handler.py`, `incident.py` | Person 2 logging; Person 1 log groups/retention | Both | Before E2E |

## 4. Task plan

### I-01 — Freeze current Terraform/runtime contract
- **Priority:** P0 · **Goal:** Agree baseline contract above with Person 2 and make drift explicit before infrastructure edits.
- **Current state/problem:** Terraform sets Bedrock mode while local tests default to mock; model ID is required but example remains placeholder; project description repeatedly says Amazon Ergo despite generic Converse implementation. Region-only IAM scope may not support cross-region profiles.
- **Read:** `terraform/variables.tf`, `terraform/locals.tf`, `terraform/orchestrator_lambda.tf`, `terraform/iam.tf`, `lambda/orchestrator/config.py`, `lambda/orchestrator/model_client.py`, `detailed-project-plan.md`, `docs/troubleshooting.md`.
- **Modify/create:** No source change unless agreed; any contract record edits limited to infrastructure docs under `docs/`/`workshop/`.
- **Technical approach / sequence:** (1) Send Person 2 this contract and request written confirmation. (2) Confirm function names, region, parameter path, event fields, env names and effective allowlist. (3) Record model choice as unresolved until owner selects exact enabled Converse-compatible model/profile and confirms IAM Regions. (4) If asking for Terraform `model_mode` option or IAM extension, mark Requires Agreement and stop before implementing.
- **Dependency:** None; must precede I-03/I-04 and Person 2 integration.
- **Check:** `git diff -- terraform lambda tests fixtures` (must remain empty before approved edits); compare table against both plans.
- **Expected result / acceptance:** Both members confirm the same contract; no unsupported live model claim; proposed breaking contract changes have approval recorded.
- **Deliverables:** Contract confirmation note in handoff; no new architecture decision implied.

### I-02 — Establish Terraform local validation and artifact baseline
- **Priority:** P1 · **Goal:** Run deterministic static checks as soon as Terraform CLI is installed/available; validate ZIP contents without AWS.
- **Current state/problem:** Terraform executable is absent from current PATH; no `fmt/init/validate/plan` result. `archive_file` destinations are nested in `.builds`; verify provider archive generation and module root contents.
- **Read:** `terraform/versions.tf`, `providers.tf`, `data.tf`, both Lambda resources, `workshop/deployment.md`.
- **Modify/create:** Terraform files only if a check identifies a concrete error; do not check in generated `.builds/` artifacts or lockfile without repository policy review.
- **Technical approach / sequence:** (1) Install/use approved Terraform >=1.6 and provider access per workstation policy. (2) `terraform -chdir=terraform fmt -check -recursive`. (3) Run init, `terraform validate`. (4) Use non-secret example/test tfvars with placeholder values for a no-apply plan; do not use actual credentials. (5) Inspect generated ZIPs with `python -m zipfile -l terraform/.builds/demo_lambda.zip` and orchestrator counterpart; confirm handler/module files at ZIP root and pycache absent. (6) Record versions and outputs/errors.
- **Dependency:** I-01 for any non-placeholder model planning; otherwise can begin now.
- **Checks:** See section 6.
- **Expected result / acceptance:** fmt clean, init succeeds, validate success, plan has expected resources and no unexpected replacements; ZIPs contain necessary `.py` files at root and omit pycache. Plan is not applied.
- **Deliverables:** Check log in handoff; resolved local validation blockers (no secrets).

### I-03 — Tighten deployer and runtime security documentation
- **Priority:** P1 · **Goal:** Explain separate human deployer permissions versus narrow Lambda runtime IAM; retain least privilege.
- **Current state/problem:** `workshop/prerequisites.md` suggests broad `lambda:*`, `logs:*`, `cloudwatch:*`, `events:*` deployer permissions; runtime IAM itself is narrowly scoped in `terraform/iam.tf`. `docs/security.md` does not offer concrete deployer scope/PassRole boundaries.
- **Read:** `workshop/prerequisites.md`, `docs/security.md`, `terraform/iam.tf`, `terraform/eventbridge.tf`, `terraform/ssm.tf`, `terraform/locals.tf`.
- **Modify/create:** In-scope docs: `workshop/prerequisites.md`, `docs/security.md`, optionally `workshop/deployment.md`; do not alter Person 2-owned code.
- **Technical approach / sequence:** (1) Separate deployer identity from execution roles. (2) Replace blanket wildcard action examples with stack/task-specific required action groups/resources, explicitly include bounded `iam:PassRole` only for these roles and deployment scope; note that exact deployer policy may depend on existing account policy. (3) Document exact runtime action/resource list from code. (4) Keep SSM secret out of Terraform state; describe manual post-apply write and metadata-only verification. (5) Avoid suggesting broadening Bedrock ARNs; point to I-04 and decision gate.
- **Dependency:** I-01; no Person 2 source dependency.
- **Checks:** Search edited docs for `lambda:*`, `logs:*`, `bedrock:*`, and compare all listed runtime actions with `iam.tf`.
- **Expected result / acceptance:** Operator and runtime privilege are clearly distinct; no wildcard runtime permission recommended; no claim of AWS authorization verification.
- **Deliverables:** Revised deployer/security guidance, reviewable diff.

### I-04 — Resolve Bedrock naming and ARN scope without guessing
- **Priority:** P0 decision, then P1 implementation · **Goal:** Align model ID, mode, region, IAM and “Amazon Ergo” wording.
- **Current state/problem:** `MODEL_MODE=bedrock` is deployed but mock is local default; required `bedrock_model_id` is placeholder in sample. `detailed-project-plan.md` describes Ergo; no distinct Ergo client/provider exists; current model client uses Converse. Cross-region inference profiles may require exact target model resource permissions.
- **Read:** `terraform/terraform.tfvars.example`, `variables.tf`, `orchestrator_lambda.tf`, `locals.tf`, `iam.tf`, `lambda/orchestrator/model_client.py`, `config.py`, `detailed-project-plan.md`, `summary.md`, `README.md`, `workshop/prerequisites.md`, `docs/troubleshooting.md`.
- **Modify/create:** After owner + Person 2 agreement only, update relevant infrastructure docs and, if specifically agreed, Terraform model-mode/ARN construction. Any generic docs fix must preserve intended architecture.
- **Technical approach / sequence:** (1) Ask project owner whether “Amazon Ergo” is a specific intended model name or stale shorthand. (2) Confirm exact `BEDROCK_MODEL_ID`, Converse support, enablement, region, and direct vs inference-profile ARN. (3) Compare resource IDs to current-region-only IAM locals. (4) For cross-region support, list exact approved destination regions/model ARNs (no wildcard); otherwise document direct regional ID constraint. (5) If cloud mock switching is desired, propose validated Terraform `model_mode` input with safe explicit default and tests; do not change production default without approval. (6) Harmonize all in-scope infra docs and request Person 2 align generic-model references in owned docs.
- **Dependency:** Agreement with project owner and Person 2; blocks final real-value `plan` and live deployment.
- **Checks:** `Select-String` across repo for `Ergo|BEDROCK_MODEL_ID|MODEL_MODE`; Terraform checks from I-02 after edits.
- **Expected result / acceptance:** No document implies dedicated Ergo integration unless verified; deployment and Python use same model ID/mode; IAM scope matches agreed model routing; unresolved choice clearly remains Requires Decision.
- **Deliverables:** Confirmed model/IAM matrix and coordinated docs/Terraform diff, or explicit open decision without speculative change.

### I-05 — Verify CloudWatch/EventBridge and Lambda deployment wiring
- **Priority:** P1 · **Goal:** Confirm resource references and deployment graph locally; prepare evidence checklist without live deployment.
- **Current state/problem:** alarm/rule/permission/resources are defined but no cloud event delivery is verified.
- **Read:** `terraform/cloudwatch.tf`, `eventbridge.tf`, `demo_lambda.tf`, `orchestrator_lambda.tf`, `data.tf`, `outputs.tf`, `fixtures/alarm_event.json`, `lambda/orchestrator/incident.py`.
- **Modify/create:** `terraform/` only if local validate/plan finds an actual defect; infrastructure-facing `workshop/deployment.md` / `workshop/testing.md` for commands or caveats.
- **Technical approach / sequence:** (1) Cross-check alarm name, function metric dimension and EventBridge alarm name against locals. (2) Verify `source_arn` scoping and target references in plan. (3) Verify log group dependencies, retention and runtime env names match contract. (4) Document that alarm transitions need state change and event delivery is not proven by a plan. (5) Preserve intentional demo env typo.
- **Dependency:** I-01; local checks can run in parallel with Person 2 I-02/II-01.
- **Checks:** `terraform validate`, `terraform plan`; static compare event pattern to fixture and Person 2 validation tests.
- **Expected result / acceptance:** Plan references the one demo alarm and one orchestrator target, two functions/log groups; explicit permission scoped to rule; configuration aligns with contract.
- **Deliverables:** Readiness checklist and accurate deployment instructions.

### I-06 — Cost, cleanup, and live-readiness handoff
- **Priority:** P2 · **Goal:** Make operating and cleanup expectations precise; do not imply budget or live testing already exists.
- **Current state/problem:** `docs/cost-estimation.md` is assumption-based, no budget resource; cleanup guidance exists but has no execution evidence. Secret setup and live test require owner credentials/approval.
- **Read:** `docs/cost-estimation.md`, `workshop/cleanup.md`, `workshop/deployment.md`, `workshop/evidence-checklist.md`.
- **Modify/create:** Infrastructure documentation only.
- **Technical approach / sequence:** (1) Keep token/unit pricing clearly estimates and recommend owner-created budget alert before use. (2) Verify cleanup order and retain any user data/PR evidence before destroy. (3) State that `terraform destroy` removes provisioned stack but does not revoke GitHub PAT; include rotation/revocation. (4) Mark manual token install and model enablement as gates. (5) Provide non-secret AWS CLI checks only as post-approval runbook, not as executed proof.
- **Dependency:** I-02/I-04 for exact model requirements; can draft in parallel with Person 2 docs.
- **Checks:** Review `workshop/cleanup.md` against Terraform resource list; no CLI that reads token values.
- **Expected result / acceptance:** Clear cost assumptions, manual account budget recommendation, clean destroy/token revocation checklist, zero claim of deployment.
- **Deliverables:** Updated operator runbook and final infrastructure handoff.

## 5. Execution order, parallel work, and shared roadmap

Effort is relative engineering effort, not a calendar deadline. Small=hours, Medium=about a day, Large=multiple focused days; reassess after the first local plan, not by imposing a due date.

| Order / checkpoint | Person 1 work | Effort / dependency | Parallel counterpart |
|---|---|---|---|
| A — Contract freeze | I-01 (Small; now) | Must agree before any cross-contract change | Person 2 confirms same table and starts non-contract test inventory |
| B — Local readiness | I-02, I-03, I-05 (Medium combined; I-02 needs Terraform CLI) | I-03/I-05 may proceed while Person 2 develops agent quality tasks | Person 2 works on unit/negative tests and documentation not requiring contract change |
| C — Decision gate | I-04 (Small for decision, Medium for approved code/docs) | Owner + Person 2 agreement; blocks live model config | Person 2 continues mock-mode tests and model schema tests |
| D — Integration checkpoint 1 | Verify function/env/event/IAM/SSM names against Person 2 contract | Both branches ready; no apply | Person 2 delivers tests and changed modules list |
| E — Regression checkpoint | Re-run local Terraform and full Python tests on integrated branches | Both branches merged/reviewed by maintainers; not this agent committing | Cross-review, no ownership crossing |
| F — E2E/demo readiness | Review runbook, user approval, isolated AWS environment and exact model/token supplied | Blocked until owner authorizes live usage and real prerequisites | Person 2 supplies E2E steps/log schema/test payload |
| G — Cleanup checkpoint | User-approved `terraform destroy`, confirm resource removal, separately revoke PAT | Only after demo/evidence and explicit authorization | Person 2 preserves sanitized results/evidence docs |

### Do now
- Read audit and confirm source-level contract; request Terraform CLI availability through approved workstation setup (no installation performed here).
- Update infrastructure docs where no architecture choice is involved.

### Wait for agreement
- Any model ID/Ergo claim, cloud `MODEL_MODE` toggle, cross-region Bedrock permission, Lambda naming/event schema, or allowlist change.

### Parallel with Person 2
- Their mock/unit-test improvements, patch schema and Python-level regression tests; infrastructure docs, fmt checks, IAM documentation. Do not edit their files.

### Integration and review
- Use only the branches stated in Git workflow: `feature/aws-infrastructure` and `feature/self-healing-agent`, based on `main`. Each person confines commits to ownership areas. Request cross-review before merge. After integration, run local tests, Terraform fmt/init/validate/plan and a coordinated offline E2E. No agent commit/push is requested.

## 6. Infrastructure checks and acceptance

### Local/static validation (no AWS resources touched)
From repository root, after approved Terraform CLI installation:

```powershell
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform init
terraform -chdir=terraform validate
Copy-Item terraform/terraform.tfvars.example terraform/terraform.tfvars
terraform -chdir=terraform plan -var="github_owner=example" -var="github_repository=example" -var="bedrock_model_id=PLACEHOLDER_ONLY_NOT_FOR_APPLY"
python -m zipfile -l terraform/.builds/demo_lambda.zip
python -m zipfile -l terraform/.builds/orchestrator_lambda.zip
```

`terraform init` may create `.terraform/` and a provider lockfile; follow repo policy before including generated changes. The example tfvars is not a real deployment configuration. If `terraform.tfvars` is created locally, confirm it remains ignored; do not add credentials or commit it. A plan with placeholder model ID checks structural validity only; it does not prove the model exists, is enabled, can be invoked, or that IAM is authorized. Do not run `apply` or `destroy` as validation.

### AWS readiness and live deployment (explicitly not verified)
A deployment/E2E requires owner authorization, approved AWS account/region, deployed model access, GitHub owner/repo/base and correctly scoped PAT, and approved budget/cost awareness. Only then may the human operator use the runbook in `workshop/deployment.md`; verify Lambda names, log groups, Alarm, EventBridge target/policy and SSM parameter metadata without printing values. Triggering the demo costs/creates activity and may call Bedrock/GitHub; it is outside this audit. No AWS, Bedrock or GitHub integration is claimed verified here.

### Acceptance gate
- `fmt`, `init`, `validate` succeed; plan has only expected MVP resources and no unapproved replacement.
- ZIP root contains the expected handler/modules; no credentials or generated build artifact enters source control.
- Runtime IAM retains exact action/resource scopes and `AWS_REGION` is not manually defined.
- Event rule/target/permission and names match contract; intentional demo typo remains.
- SecureString placeholder and manual token bootstrap are clearly explained; no secret value appears in outputs/logs.
- Bedrock model/mode state is accurate and any unresolved model decision remains explicit.

## 7. Coordination with the Other Member

- **Receive from Person 2:** written confirmation of event schema/validation, expected config/env names, deterministic incident/branch naming, evidence and patch constraints, GitHub behavior, log/correlation fields, package module layout, and agreed model-mode consumption. Obtain an explicit request before any contract change.
- **Hand over:** finalized values for function/alarm/rule/SSM names, region, full env-var list, IAM actions/resources, Lambda artifact layout and local Terraform results; call out any model ID/Ergo or profile-region decision still open.
- **When to coordinate:** before first integration checkpoint, before changing `MODEL_MODE`, `BEDROCK_MODEL_ID`, target names, allowlist, EventBridge payload, IAM ARNs, packaging layout, and before any owner-approved live E2E.
- **Compatibility confirmation:** compare both plans’ Shared Integration Contract tables, then execute the corresponding Person 2 fixture/schema tests and Terraform plan; document disagreements as Requires Agreement and pause affected task until both members/owner agree.

## 8. Git workflow and handoff checklist

- `main` is integration base. Work only on `feature/aws-infrastructure`; Person 2 uses `feature/self-healing-agent`.
- Do not edit Person 2 ownership files without direct coordination. Cross-review the other branch before maintainers integrate; agent does not commit/push.
- On handoff report: (a) changed file paths; (b) completed resources/security/docs; (c) confirmed contract and model choice status; (d) command outputs and tool versions; (e) plan/ZIP limitations; (f) unresolved decisions; (g) live deployment prerequisites and whether owner authorization was granted (default: no).
