# Person 2 — Self-Healing Agent & Quality Implementation Plan

> **Goal:** Deliver a robust, offline-testable incident-to-PR pipeline that validates the CloudWatch event, gathers bounded/redacted evidence, accepts only safe structured remediation, and creates a human-reviewed GitHub pull request.
>
> **Architecture:** Keep the current modular Python pipeline: Demo Lambda fault fixture → EventBridge alarm event → Orchestrator validation → bounded CloudWatch/GitHub evidence → policy-separated prompt → mock or Bedrock Converse → strict response and Terraform-patch validation → idempotent GitHub branch/commit/PR. Changes remain proposals only; do not auto-merge, apply Terraform, or deploy.
>
> **Tech stack:** Python 3.12 Lambda, pytest, boto3 runtime clients/fakes, Amazon Bedrock Converse adapter, GitHub REST API, JSON fixtures, Markdown.

## 1. Role, scope, and handoff

### Mission and ownership
Own the Demo Lambda, Orchestrator Lambda business logic, event validation, incident identification, evidence collection, CloudWatch log parsing, repository source collection, redaction, prompt boundaries, Bedrock/mock adapter, response and patch validation, GitHub API/branch/commit/PR, duplicate/error/fail-safe handling, tests, fixtures and agent-facing docs/diagram/workshop troubleshooting. Primary ownership: `lambda/`, `tests/`, `fixtures/`, `workshop/`, `docs/` (except infrastructure-only changes assigned to Person 1; coordinate edits in shared docs).

### Preserve / do not change unilaterally
- Keep intentional demo bug: `lambda/demo/handler.py` reads `REQUIRED_BUCKET`, and Terraform intentionally defines `REQUIRED_BUKET` for the incident. Do not “fix” the demo source or Terraform mismatch.
- Keep the human approval boundary; no automatic merge, deployment, `terraform apply`, or production mutation.
- Do not edit `terraform/` or infrastructure settings. Ask Person 1 for any IAM, env, Lambda packaging or alarm/rule changes.
- Do not decide the real Bedrock model ID, claim live Bedrock/GitHub/AWS validation, or redefine “Amazon Ergo” without owner + Person 1 agreement. Current code is generic Converse.
- Keep default patch validation limited to Terraform environment-variable edits and allowed paths; any expansion requires explicit security and cross-member agreement.
- Do not call live services, inspect or print credentials, commit, or push. Test adapters/mocks only.

### Final deliverables
1. Tested agent pipeline and regression/negative tests, with local test results honestly reporting environment limitations.
2. Fixtures and docs aligned to the contract below, including architecture diagram and clear troubleshooting/evidence instructions.
3. Confirmed handoff of input/output schema, env needs, output status/error behavior, evidence and patch policy, branch/PR behavior, correlation IDs and artifact module layout to Person 1.
4. Explicit open items and no unsupported live integration claims.

## 2. Agent and testing audit — current state

**Classification key:** Completed & Verified = code and successful local test evidence substantiate behavior; Implemented but Not Verified = code exists but this audit cannot execute its tests; Partially Implemented = concrete limitations/drift remain; Not Implemented = absent; Blocked / Requires Decision = external access or agreement required. Here the test modules exist, but `python -m pytest -q` failed immediately because pytest is not installed (`No module named pytest`), so this workspace cannot claim any tests passed.

| Area / status | Evidence and impact |
|---|---|
| Demo Lambda — **Implemented but Not Verified** | `lambda/demo/handler.py` emits safe invocation info then directly reads `os.environ["REQUIRED_BUCKET"]`, logs a missing-variable error and re-raises `KeyError`; happy path returns statusCode 200 and bucket. Keep deliberate failure paired with Terraform typo. `tests/test_demo_handler.py` covers behavior, but not executable here. |
| Orchestrator pipeline — **Implemented but Not Verified** | `lambda/orchestrator/handler.py` sequences RECEIVED → VALIDATED → duplicate check → evidence → model → response/patch validation → branch/commit/PR. It logs expected failures with safe stage/code details and unexpected failures with type only, then re-raises; `handler.handler` passes Lambda `aws_request_id` as correlation ID when available (pipeline UUID fallback). No full `run_pipeline` end-to-end test module is present among current files; add pipeline-level fake-client tests and ensure every side-effect boundary is asserted. |
| Event validation/incident ID — **Implemented but Not Verified** | `incident.py` validates source/detail type, alarm name/state/time and function metric dimension; derives stable incident ID from alarm/timestamp and branch `agent/incident-lambda-env-<id>`. `tests/test_event_validation.py` and `test_incident_context.py` cover malformed and valid cases. |
| Evidence and CloudWatch logs — **Implemented but Not Verified** | `evidence.py` filters logs in bounded lookback/line/character windows, parses actionable exception, paginates with limit, redacts source text, normalizes allowed paths and caps repo content. Tests `test_log_parsing.py`, `test_incident_context.py`, `test_gate2_regressions.py`; explicitly test time bounds, pagination, truncation, no actionable error and client errors. |
| Redaction/prompt boundary — **Implemented but Not Verified** | `redaction.py`, `prompt.py`, `logging_utils.py` redact common secrets, delimit system policy vs untrusted incident data, restrict file scope and suppress forbidden log keys. `test_redaction.py`, `test_prompt_builder.py`, `test_gate2_regressions.py` present. Redaction is heuristic; retain fail-safe and add boundary/encoding regressions, never treat it as permission to include actual secrets. |
| Bedrock and mock — **Implemented but Not Verified; model choice Blocked** | `model_client.py` has deterministic `MockModelClient` and Converse-based `BedrockModelClient` with bounded transient retries; `config.py` accepts `mock`/`bedrock`, defaults local mode to mock and requires ID in Bedrock mode. Terraform sets deployed `MODEL_MODE=bedrock`, required `BEDROCK_MODEL_ID` has placeholder; “Amazon Ergo” in `detailed-project-plan.md` is not a separate implementation. No live model call or availability evidence. |
| Response validation — **Implemented but Not Verified** | `response_validation.py` strictly enforces exact 7 top-level fields, exact nested keys, nonempty content, valid risk and `requires_human_approval=true`; fixture valid/invalid and tests exist. Keep schema aligned across prompt, fixtures, model fake and PR formatting. |
| Patch validation — **Implemented but Not Verified** | `patch_validation.py` enforces normalized paths, allowlist, `.tf` only, changes in HCL environment variables block, no unsafe changes/secrets, bounded patch chars and no duplicate targets. Default allowlist lists Python + two Terraform paths, but effective patch scope is `.tf` environment assignment only; document this distinction and avoid expansion. |
| GitHub workflow — **Implemented but Not Verified** | `github_client.py` fetches files, creates branch, commits via contents API and opens PR; builds payloads and required 8 PR sections. `tests/test_github_payload.py` covers payload construction. Live token/API permissions and real PR creation have not been verified. |
| Duplicate/retries/fail-safe — **Partially Implemented; coverage gap** | `handler.py` checks existing open PR before model invocation; branch check/reuse, skip already-applied content and recheck PR support partial retry. `github_client.py` retries selected transient errors. However idempotency is open-PR/branch-based, not a durable lock; concurrent simultaneous deliveries may race. Closed PR with retained branch may fail on branch create/commit depending state. Add fake-client tests for partial failure and explicitly document duplicate scope; do not add persistence service to MVP. |
| Tests/fixtures — **Implemented but Not Verified** | Ten Python test modules under `tests/` (not nine as `summary.md` says) and six JSON/Python/log/Terraform fixtures. Pytest declared in `requirements-dev.txt`; pytest is missing in current Python 3.14 environment. No live integration tests executed; do not infer successful suite from `.pytest_cache`/`__pycache__`. |
| Documentation/diagram — **Partially Implemented** | README, summary, detailed plan, security, cost, troubleshooting and workshop docs exist. `detailed-project-plan.md` uses Amazon Ergo language; summary states offline tests verified but current audit could not rerun them. `workshop/` has evidence checklist and operational flow; verify diagrams reflect actual implementation, tests count and mock-vs-deployed mode. |
| Live AWS/Bedrock/GitHub — **Blocked** | README and workshop say live verification not done; no credentials are to be read or supplied for this plan. Any live E2E requires owner’s approval and credentials outside the plan. |

### Test inventory at audit snapshot
Existing test files: `test_demo_handler.py`, `test_event_validation.py`, `test_gate2_regressions.py`, `test_github_payload.py`, `test_incident_context.py`, `test_log_parsing.py`, `test_model_response_validation.py`, `test_patch_validation.py`, `test_prompt_builder.py`, `test_redaction.py`. Fixtures: `alarm_event.json`, `broken_lambda.py`, `broken_lambda.tf`, `demo_error.log`, `model_response_invalid.json`, `model_response_valid.json`.

## 3. Shared Integration Contract (same contract in Person 1 plan)

These are current-source baseline values. Any cross-boundary change is **Requires Agreement** with Person 1 and the project owner where model/architecture is involved. Freeze each item by its stated checkpoint; do not silently create a second definition.

| Contract item | Baseline / schema | Definition | Owner | Consumer | Freeze by |
|---|---|---|---|---|---|
| Lambda names | `${project_name}-demo` and `${project_name}-orchestrator`; default project name `aws-self-healing-agent`, therefore `aws-self-healing-agent-demo` / `aws-self-healing-agent-orchestrator`. | `terraform/locals.tf`, `terraform/variables.tf` | Person 1 | Person 2 config and event tests | Before infra env-variable task and Person 2 integration |
| Region | `aws_region` variable; default `us-east-1`; runtime uses Lambda-injected `AWS_REGION`/`AWS_DEFAULT_REGION`, not a custom `AWS_REGION` environment entry. | `terraform/providers.tf`, `terraform/variables.tf`, `terraform/orchestrator_lambda.tf`, `lambda/orchestrator/config.py` | Person 1 | Person 2 AWS clients / model runtime | Before first plan |
| EventBridge rule | EventBridge event: `source=["aws.cloudwatch"]`, `detail-type=["CloudWatch Alarm State Change"]`, `detail.alarmName=[expected alarm]`, `detail.state.value=["ALARM"]`; forwards full standard event. `detail.configuration.metrics` must resolve the expected `FunctionName` dimension for strict validation. | `terraform/eventbridge.tf`, `fixtures/alarm_event.json`, `lambda/orchestrator/incident.py` | Person 1 defines producer; Person 2 validates consumer | Both | Before cross-branch integration |
| Orchestrator input/output | Input is standard EventBridge alarm state-change JSON (including `source`, `detail-type`, `time` and `detail` with alarm/state/configuration). `incident_id` is timestamp slug + first 8 SHA-256 hex chars for parseable timestamps (otherwise first 12 digest chars of `alarm|timestamp`); branch `agent/incident-lambda-env-<incident_id>`. Pipeline results include `status=duplicate` or `status=created` with PR details. `handler.handler` passes Lambda `aws_request_id` as correlation ID (UUID fallback in pipeline); failures are safe-logged and re-raised rather than returned as a success-shaped status. | `lambda/orchestrator/incident.py`, `handler.py`, `fixtures/alarm_event.json` | Person 2 | Person 1 EventBridge route | Before E2E |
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

### A-01 — Re-establish reliable local test baseline
- **Priority:** P0 · **Goal:** Execute the existing suite and record a trustworthy baseline before changing agent logic.
- **Current state/problem:** Ten test modules exist and `requirements-dev.txt` lists pytest, but `python -m pytest -q` failed with `No module named pytest` under Python 3.14. Do not infer previous success from cache artifacts or `summary.md` claims.
- **Read:** `pyproject.toml`, `requirements-dev.txt`, all `tests/*.py`, `README.md`, `workshop/testing.md`.
- **Modify/create:** No code until dependencies are available through approved repo environment setup; test improvements belong in `tests/`.
- **Technical approach / sequence:** (1) Use approved isolated project environment (no global install required); install only `requirements-dev.txt` if permitted. (2) Record `python --version` and `python -m pytest --version`. (3) Run `python -m pytest -q`; save actual pass/fail summary. (4) If tests fail, classify harness/dependency versus code failure, fix via test-first changes, rerun target then full suite. (5) If pytest remains unavailable, report blocked and proceed only with static inspection—not “passed”.
- **Dependency:** None; do before edits.
- **Check:** `python -m pytest -q`.
- **Expected result / acceptance:** All existing tests pass in declared supported environment, or every failure is documented with reproducible cause; no unverified pass claim.
- **Deliverables:** Test baseline and environment/version note.

### A-02 — Lock down EventBridge validation and deterministic incident identity
- **Priority:** P1 · **Goal:** Ensure only the intended demo alarm `ALARM` event reaches evidence/model/GitHub side effects and retries map to same incident branch.
- **Current state/problem:** `incident.py` validates source, detail-type, alarm/state/time and metric function; existing tests cover common invalid cases. Ensure tests cover absent/wrong nested dimensions, timestamp fallback, malformed mappings and no side effects for rejected events.
- **Read:** `lambda/orchestrator/incident.py`, `errors.py`, `config.py`, `fixtures/alarm_event.json`, `tests/test_event_validation.py`, `tests/test_incident_context.py`.
- **Modify/create:** `tests/test_event_validation.py`, `tests/test_incident_context.py`; modify `incident.py` only when a test exposes a contract defect; fixture only if aligned to Person 1’s event contract.
- **Technical approach / sequence:** (1) Add negative tests for wrong alarm, non-ALARM, wrong source/type, missing nested state/timestamp, invalid FunctionName metric dimensions. (2) Assert deterministic ID is stable for same alarm + state time and changes when time changes. (3) Assert branch naming. (4) Add invalid-event pipeline tests proving model/log/GitHub clients are not invoked. (5) Preserve standard event shape and contract.
- **Dependency:** A-01; event schema freeze with Person 1 before fixture modification.
- **Checks:** `python -m pytest tests/test_event_validation.py tests/test_incident_context.py -q`.
- **Expected result / acceptance:** Every invalid event fails closed before side effects; identity/branch is deterministic and contract-matching.
- **Deliverables:** Regression tests and only necessary production change.

### A-03 — Verify evidence collection, log parsing and redaction boundaries
- **Priority:** P1 · **Goal:** Keep only bounded actionable, sanitized evidence in the model input.
- **Current state/problem:** `evidence.py` has bounded CloudWatch queries and allowlisted GitHub source fetch; `redaction.py` heuristically redacts common secrets. Need regression coverage for bounds, pagination, malformed service responses, truncation and sensitive data at each boundary.
- **Read:** `evidence.py`, `redaction.py`, `prompt.py`, `logging_utils.py`, `fixtures/demo_error.log`, `tests/test_log_parsing.py`, `test_redaction.py`, `test_prompt_builder.py`, `test_gate2_regressions.py`.
- **Modify/create:** `tests/test_log_parsing.py`, `tests/test_redaction.py`, `tests/test_prompt_builder.py`, `tests/test_gate2_regressions.py`; production modules only for demonstrated defect; fixtures synthetic only.
- **Technical approach / sequence:** (1) Test time lookback and log line/char caps, truncation and pagination stop. (2) Reject no actionable exception and ensure exceptions contain no raw service response. (3) Test traversal/absolute/backslash path rejection, exact allowlist, file-size cap and redaction on repository contents. (4) Test tokens/passwords/AWS keys/authorization patterns in logs, file content and prompt, including log key filtering. (5) Assert prompt policy and incident evidence are separate, data is labeled untrusted, total prompt stays <= `MAX_INPUT_CHARS`; never “solve” uncertain redaction by forwarding raw data.
- **Dependency:** A-01; evidence contract freeze, but tests using existing behavior can proceed now.
- **Checks:** `python -m pytest tests/test_log_parsing.py tests/test_redaction.py tests/test_prompt_builder.py tests/test_gate2_regressions.py -q`.
- **Expected result / acceptance:** All limits and sanitization are tested at package boundaries; absence of actionable evidence prevents model/GitHub actions; prompt boundary is explicit.
- **Deliverables:** Security regression tests, synthetic fixture additions only if needed.

### A-04 — Preserve mock/Bedrock adapter behavior and exact response contract
- **Priority:** P1; model naming decision P0 gate · **Goal:** Test the local mock and generic Converse interface, retries and strict seven-field schema without live model calls.
- **Current state/problem:** `model_client.py` has mock and Converse adapters; `config.py` defaults local mode to mock and requires nonempty ID for Bedrock. Terraform production mode is bedrock; model ID placeholder and “Amazon Ergo” wording unresolved. Response schema is strict and fixtures exist.
- **Read:** `config.py`, `model_client.py`, `response_validation.py`, `prompt.py`, `fixtures/model_response_valid.json`, `model_response_invalid.json`, `tests/test_model_response_validation.py`.
- **Modify/create:** Existing model/response tests, synthetic fixtures and agent docs. Do not alter Terraform/model choice or invoke live Bedrock.
- **Technical approach / sequence:** (1) Test environment config defaults, invalid mode, missing ID in bedrock and bounded integer configs. (2) Test mock response parses and is a valid proposed change. (3) Fake Converse client: modelId equals configured ID, temperature/maxTokens, text extraction, transient retry bounded, permanent error no retry/leak, malformed response fails closed. (4) Exercise each missing/extra/wrong nested key/type/risk/approval and invalid JSON. (5) Keep exact JSON keys consistent in prompt, fixture, fake response and PR body. (6) Update docs to say generic Bedrock Converse; only state exact model or Ergo interpretation after owner + Person 1 agreement.
- **Dependency:** A-01; model identity/config decision with Person 1 is required before any model-specific docs or code changes.
- **Checks:** `python -m pytest tests/test_model_response_validation.py tests/test_prompt_builder.py -q`.
- **Expected result / acceptance:** Offline tests cover mode behavior and strict schema; retries bounded and safe; no claim a model ID is valid or accessible without live verification.
- **Deliverables:** Model/response contract regression coverage and accurate docs.

### A-05 — Maintain patch allowlist and Terraform environment-only guardrails
- **Priority:** P1 · **Goal:** Ensure model output can only propose a bounded approved Terraform environment assignment change and never broader infrastructure mutation.
- **Current state/problem:** `patch_validation.py` requires normalized allowlisted `.tf` paths, scans HCL environment/variables blocks, rejects forbidden operations/secrets, and caps patch size. `DEFAULT_ALLOWED_FILES` also lists a Python handler, but validator rejects non-`.tf` patches: the distinction needs a regression and docs clarity.
- **Read:** `lambda/orchestrator/patch_validation.py`, `config.py`, `response_validation.py`, `fixtures/broken_lambda.tf`, `tests/test_patch_validation.py`, `tests/test_gate2_regressions.py`, `terraform/variables.tf` (read only; Person 1 owns it).
- **Modify/create:** `tests/test_patch_validation.py`, `test_gate2_regressions.py`, agent-owned docs. Do not edit Terraform. Modify validator only for a test-proven issue and keep scope unchanged.
- **Technical approach / sequence:** (1) Test success case for only `REQUIRED_BUKET` → `REQUIRED_BUCKET` in environment variables. (2) Reject unallowlisted file, Python file, path traversal/absolute/Windows path, duplicate target, absent/multiple old text, oversized patch, secret-bearing new text, code/resource/role/handler/runtime/timeout/IAM edits, and old text in comment/string contexts. (3) Assert no mutation occurs before all changes validate. (4) Ensure default allowlist and effective validator limit are accurately documented. (5) Require agreement before changing allowlist or supported file types.
- **Dependency:** A-01; contract table’s allowlist freeze with Person 1 before any list change.
- **Checks:** `python -m pytest tests/test_patch_validation.py tests/test_gate2_regressions.py -q`.
- **Expected result / acceptance:** Every unsafe proposal rejected without side effects; only approved Terraform Lambda env assignment patch accepted; caps and duplicate guard asserted.
- **Deliverables:** Patch guardrail regression suite and precise scope documentation.

### A-06 — Exercise GitHub payload/client, idempotency and failure handling with fakes
- **Priority:** P1 · **Goal:** Prove safe GitHub request construction and retry/partial-failure semantics without calling GitHub.
- **Current state/problem:** `github_client.py` builds Contents API/PR payloads, fetches source, creates branch/commit/PR and retries selected statuses; `handler.py` checks an open PR before model invocation, reuses branch and avoids recommit when file content matches. Existing tests center on payload building; no pipeline-wide fake-client test currently exists. Simultaneous concurrent delivery is not locked and is outside current MVP scope.
- **Read:** `lambda/orchestrator/github_client.py`, `handler.py`, `errors.py`, `incident.py`, `tests/test_github_payload.py`, `tests/test_gate2_regressions.py`, `workshop/testing.md`, `docs/troubleshooting.md`.
- **Modify/create:** Create `tests/test_pipeline.py` for fake orchestration cases; extend `test_github_payload.py` and tests as required; production code only for reproducible defect. No network calls.
- **Technical approach / sequence:** (1) Fake GitHub client validates repository/branch/ref/path/content SHA payload semantics and 8 PR sections/human approval statement. (2) Existing PR returns `status=duplicate` before model/evidence/branch/commit. (3) Successful offline path creates branch, commits validated update, opens PR with correct base/head; assert no merge API exists/called. (4) Retry with existing branch/current patched contents avoids duplicate commit; existing PR returns duplicate. (5) Inject errors at token fetch, evidence, model, validation, branch, commit and PR; assert safe status/log stage, no secret/raw prompt/output and correct fail-closed stopping point. (6) Test transient GitHub retry bounded and nonretryable errors not retried. (7) Document concurrent events/closed-PR branch edge as limitation; do not add database/lock service to MVP.
- **Dependency:** A-01, A-02, A-04, A-05 for full pipeline; payload tests may run in parallel.
- **Checks:** `python -m pytest tests/test_github_payload.py tests/test_pipeline.py -q`.
- **Expected result / acceptance:** Offline fake proves duplicate, success and partial retry behavior; no Bedrock/GitHub real requests; exact human-review-only contract retained.
- **Deliverables:** Pipeline test module, any minimal safe fix, documented idempotency boundary.

### A-07 — Consolidate regression suite and configuration/deployment contract tests
- **Priority:** P1 · **Goal:** Catch drift between Person 1 Terraform output and Python runtime expectations.
- **Current state/problem:** Terraform env sets several runtime keys and deployed mode differs from Python default; `MAX_PATCH_CHARS` omitted from Terraform but Python default is 2000. Lambda names derive from configurable project name. Local test harness has no pytest installed yet.
- **Read:** `lambda/orchestrator/config.py`, `terraform/orchestrator_lambda.tf`, `terraform/locals.tf`, `terraform/variables.tf`, `tests/`, `pyproject.toml`.
- **Modify/create:** `tests/test_config_contract.py` or extend existing config test; agent-side docs only. Do not edit `terraform/`; send discrepancies to Person 1.
- **Technical approach / sequence:** (1) Add config tests for all env keys and defaults, region fallback, limits and model mode. (2) Verify fixture event values are default-compatible while allowing configured names. (3) Add a static contract test only if robust/non-brittle (avoid parsing HCL with brittle regex); otherwise maintain explicit reviewed table and cross-review checklist. (4) Send Person 1 required/missing env or IAM request instead of mutating Terraform. (5) Run all existing + new tests after each change.
- **Dependency:** A-01 and I-01 contract acknowledgement; can begin tests of pure Python config now.
- **Checks:** `python -m pytest tests/test_config_contract.py tests/test_event_validation.py -q`; then full suite.
- **Expected result / acceptance:** Runtime config assumptions explicitly exercised; any Terraform mismatch is reported for owner, not silently patched.
- **Deliverables:** Contract test coverage or documented manual checklist and integration findings.

### A-08 — Align diagrams, workshop, troubleshooting, and evidence documentation
- **Priority:** P2 · **Goal:** Make docs mirror actual implementation/test state and provide an actionable demo/evidence workflow.
- **Current state/problem:** `summary.md` says 9 test modules but there are 10; it describes offline behavior as verified though this audit could not execute pytest. Detailed plan calls the model “Amazon Ergo”; no distinct integration exists. Existing architecture/workshop docs may be aspirational; no evidence of live E2E.
- **Read:** `README.md`, `summary.md`, `detailed-project-plan.md`, `docs/security.md`, `docs/troubleshooting.md`, `workshop/README.vi-en.md`, `deployment.md`, `testing.md`, `evidence-checklist.md`, `cleanup.md`.
- **Modify/create:** Agent-owned docs as coordination permits: `docs/troubleshooting.md`, `workshop/testing.md`, `workshop/evidence-checklist.md`, `workshop/README.vi-en.md`, and source diagram currently embedded in `detailed-project-plan.md` if needed. Coordinate shared `README.md`, `summary.md`, `detailed-project-plan.md` changes with Person 1 for infrastructure/model statements. Do not create another plan file.
- **Technical approach / sequence:** (1) Correct test count to 10 and state tests ran only when verified in target environment. (2) Distinguish local `MODEL_MODE=mock` from Terraform deployed `MODEL_MODE=bedrock`. (3) Mark exact model selection and Ergo phrase unresolved until agreed. (4) Update diagram to show EventBridge → Orchestrator → bounded CloudWatch/GitHub evidence → model → validation/allowlist → branch/commit/PR → human approval; draw no merge/deploy edge. (5) Add troubleshooting for `pytest` dependency setup, token placeholder, malformed event, no actionable logs, response/patch fail-safe, existing PR/branch and model permission caveat. (6) Keep evidence checklist to sanitized screenshots/IDs/log stage names; never capture token, prompt or raw response. (7) Cross-check cleanup and no AWS execution claim.
- **Dependency:** A-01 for test claim; I-04 agreement for model terminology; coordinate edits to shared docs with Person 1.
- **Checks:** Search for `Amazon Ergo|9 tệp|verified offline|not been executed|MODEL_MODE`; inspect every diagram link/branch against code; ensure docs do not expose credentials.
- **Expected result / acceptance:** Docs match code, test evidence and contract; demo has useful evidence without secrets; unresolved live/model claims explicit.
- **Deliverables:** Updated workshop and diagrams/troubleshooting; no unsupported integration claims.

## 5. Execution order, parallel work, and shared roadmap

Effort is relative (Small=hours, Medium=about one focused day, Large=multiple focused days), not a deadline. Estimate may change after test baseline and after Person 1’s local Terraform plan.

| Order / checkpoint | Person 2 work | Effort / dependency | Person 1 parallel work |
|---|---|---|---|
| A — Baseline | A-01 (Small; now) | Needs project test environment; no contract dependency | I-01 contract confirmation, I-02 Terraform CLI readiness |
| B — Local quality | A-02, A-03, A-04, A-05 (Medium combined) | A-01 first; model-specific docs wait for decision | I-02/I-03/I-05 and infra documentation; no cross-edit |
| C — Pipeline integration | A-06 (Medium/Large) | Depends on validated core modules and contract; fake clients only | I-04 decision gate and I-05 env/event validation |
| D — Contract check | A-07 (Small/Medium) | Pair with Person 1; freeze env/event/names before cross-branch integration | I-01/I-04 finalize approved model/IAM settings |
| E — Docs/evidence | A-08 (Medium) | Needs real test results; shared docs coordinated | I-03/I-06 infrastructure portions of runbooks |
| F — Integration checkpoint 1 | Compare contract tables, run agent suite and contract compatibility checks | Both branches ready; reviewed by other member | Confirm Terraform planned env/permissions/ZIP align |
| G — Regression checkpoint | Full tests + Terraform fmt/init/validate/plan and offline fake E2E after integration | Maintainer integrates reviewed branches; no live services | Same |
| H — E2E/demo readiness | Prepare human-run steps and evidence checklist; live run blocked until owner approval and credentials | Explicit approval, account, model access, PAT, cost/budget gate | Person 1 prepares deployment/cleanup runbook |
| I — Cleanup | Preserve sanitized evidence, ensure PR is not auto-merged, follow human cleanup authorization | After demo only; do not destroy user resources without approval | Person 1 coordinates stack cleanup and separate PAT revocation |

### Do now
- Establish test environment and baseline; write offline negative tests for current contract; clarify docs based on code without choosing a model.

### Wait for Person 1 contract
- Any change to function names, region, alarm/event payload, environment variable names, SSM path, IAM semantics, deployment mode, packaging, or allowlist defaults.

### Work in parallel
- Python-only tests, fake clients, evidence/prompt validation and non-contradictory agent docs can proceed while Person 1 works in `terraform/`.

### Integration points
- **Checkpoint 1:** both Shared Integration Contract tables match and event fixture/config/env names align.
- **Regression checkpoint:** full offline pytest suite and Person 1’s Terraform fmt/validate/plan succeed; no live calls.
- **E2E/demo readiness:** only after owner authorizes a separate live run; AWS/Bedrock/GitHub behavior remains unverified until evidence exists.

## 6. Test and acceptance commands

From repository root, set `PYTHONPATH` only if required by the local environment; `pyproject.toml` already configures `pythonpath = ["lambda/orchestrator"]` for pytest. Install declared dev dependencies only in an approved project environment; do not install globally or access any live integration.

### Unit and regression tests (offline)

```powershell
python --version
python -m pytest --version
python -m pytest -q
```

Audit snapshot result: first command to run was `python -m pytest -q`; it exited with `No module named pytest`. Thus no pass result currently exists. After environment setup, run focused suites while developing:

```powershell
python -m pytest tests/test_demo_handler.py -q
python -m pytest tests/test_event_validation.py tests/test_incident_context.py -q
python -m pytest tests/test_log_parsing.py tests/test_redaction.py tests/test_prompt_builder.py -q
python -m pytest tests/test_model_response_validation.py tests/test_patch_validation.py -q
python -m pytest tests/test_github_payload.py tests/test_gate2_regressions.py tests/test_pipeline.py -q
python -m pytest -q
```

`tests/test_pipeline.py` is a planned deliverable, not an existing file. Adjust focused command until created.

### Fixture and syntax checks (offline)

```powershell
python -m json.tool fixtures/alarm_event.json > $null
python -m json.tool fixtures/model_response_valid.json > $null
python -m json.tool fixtures/model_response_invalid.json > $null
python -m compileall -q lambda tests
```

Run tests with fake CloudWatch, fake SSM, fake Bedrock Converse and fake GitHub clients. Assert calls and absence of calls: rejected events do not collect evidence/call model/write GitHub; existing PR does not call model; patch rejection does not create branch; fake successful pipeline produces expected payload; duplicate/retry paths do not produce second PR/commit; errors do not leak token/prompt/raw response.

### Live integration tests (not part of local acceptance)

Live tests require owner approval and separately provisioned AWS/GitHub resources, a specific access-enabled Bedrock model/profile, approved cost controls, and a real PAT in SSM. No live AWS/GitHub/Bedrock calls may be made under this plan. Tests in `workshop/testing.md` are manual instructions, not test results. Never write a real token to fixture, shell history, source, Terraform state or logs. For actual E2E, human operator validates stages and PR in a designated repo, reviews diff, and does not auto-merge.

### Acceptance gate
- Existing and new pytest suites pass in supported project environment, with exact command, Python/pytest versions, and result captured.
- Event negative tests prove no side effects; evidence tests prove caps/redaction/prompt boundaries; model tests cover mock and fake Converse retry/schema; patch tests reject unsafe scope; GitHub fake payload/idempotency tests prove human PR only.
- No prompt, token, raw response, credentials or actual private source appear in logs, fixtures or report.
- Docs and fixtures match Person 1’s values; no `Amazon Ergo` claim unless confirmed; no live success claim absent evidence.
- No changes to Terraform or AWS resources; no commits/pushes required.

## 7. Coordination with the Other Member

- **Receive from Person 1:** confirmed Lambda/alarm/rule names, region source, environment names, EventBridge producer schema, IAM action/resource contract, SSM parameter path/bootstrap, deployed model mode and artifact layout; exact Bedrock ID/profile/region decision status; local Terraform plan/validate results when available.
- **Hand over:** Python consumer requirements, fixture event structure, deterministic incident/branch naming, output statuses and failure behavior, env var consumption/defaults (including `MAX_PATCH_CHARS=2000`), evidence bundle and prompt format, model JSON schema, patch allowlist/effective Terraform-only scope, GitHub API operations/branch, logging/correlation schema, ZIP root module layout, test results and open limitations.
- **When to coordinate:** before changing any shared contract, before A-07, before integration checkpoint, before docs in shared `README.md`/`summary.md`/`detailed-project-plan.md`, and before any owner-approved live demo.
- **Compatibility confirmation:** compare the two Shared Integration Contract tables verbatim; confirm `fixtures/alarm_event.json` matches Terraform EventBridge fields; compare all env keys against `terraform/orchestrator_lambda.tf`; confirm log/SSM/Bedrock IAM action needs match; test mock pipeline and ZIP module names. If any mismatch remains, mark Requires Agreement and do not integrate the affected feature.

## 8. Git workflow and handoff checklist

- `main` is integration base. Work only on `feature/self-healing-agent`; Person 1 uses `feature/aws-infrastructure`.
- Do not edit Terraform without direct agreement; do not edit shared infrastructure docs independently. Request changes via issue/note and reference contract row.
- Cross-review Person 1’s infrastructure diff and request their review of schema/IAM-facing effects. Maintainers integrate only after review; after integration run full regression and E2E readiness checks.
- Agent must not commit or push.
- Final report: changed paths; kept-versus-changed logic; test commands/actual outcomes; pipeline phases covered; fixture changes; agreed contract values; known idempotency/model/live limitations; exact integration instructions for Person 1.
