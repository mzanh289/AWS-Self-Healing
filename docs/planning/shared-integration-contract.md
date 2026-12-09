# Shared Integration Contract — AWS Self-Healing MVP

**Status:** Authoritative design baseline for remediation. It standardizes the current source-level interface and records recommended corrections; it does not assert live AWS/GitHub/Bedrock verification or authorize deployment. R0 design selection: primary `amazon.nova-lite-v1:0` through direct regional Converse in proposed `us-east-1`; manual fallback `amazon.nova-pro-v1:0`. Actual account, Region, availability, quotas and invocation remain unverified. See [Bedrock research](bedrock-aws-research.md) and [IAM permission matrix](bedrock-iam-permission-matrix.md).

**Scope:** One demo Lambda, one EventBridge-driven orchestrator, bounded evidence, guarded Terraform environment-variable patch, and human-reviewed GitHub PR. No automatic merge/apply/deploy, durable coordination store, or new infrastructure service is in MVP scope.

## A. Executive Summary

Keep the two-Lambda workflow and most existing interfaces: Python 3.12, `handler.handler`, project-prefixed names, CloudWatch alarm and EventBridge event, standard event validation, SSM parameter path, mock-first local mode, Bedrock Converse adapter, current evidence limits, and Terraform environment-assignment-only patching. Keep the current 128/10 MB-second Demo and 256/120 Orchestrator sizing defaults, 7-day log retention and 15-minute/50-line/12,000-character evidence defaults.

Before deployment, explicitly pin both Lambdas to `x86_64`; inject the existing Python `MAX_PATCH_CHARS=2000` default from Terraform; align Python validation minima with Terraform; correct the documentation distinction between files readable as evidence and files patchable; ensure a real GitHub token never passes through Terraform-managed resource state; and align Bedrock IAM to the selected direct model ARN. The model architecture choice is made, but actual account/Region, availability, quotas, access, and final rendered IAM ARN still require owner verification. The actual GitHub repository/credential also remains external. Do not treat “Amazon Ergo” as an implemented or valid model.

Offline evidence recorded by the post-merge audit: Python 3.12.10 / pytest 9.2.0, 110 passed; compile, JSON fixture, static env/event comparison and locally-created ZIP import checks passed. Terraform `init`, `fmt -check -recursive`, and `validate` were reported as successful by the user, not rerun by the audit shell. The ZIP inspection did not verify Terraform `archive_file` output. See [post-merge audit](../reports/post-merge-integration-audit.md).

## B. Authoritative Contract Matrix

| Contract Item | Current Implementation | Recommended Value | Source of Truth | Reasoning | Status |
|---|---|---|---|---|---|
| Function naming | `${project_name}-demo` and `${project_name}-orchestrator`; project default `aws-self-healing-agent` | Keep; defaults resolve to `aws-self-healing-agent-demo` and `aws-self-healing-agent-orchestrator` | [`locals.tf`](../../terraform/locals.tf), [`variables.tf`](../../terraform/variables.tf), [`config.py`](../../lambda/orchestrator/config.py) | Matches Python defaults, alarm and log names. | `KEEP` |
| Stage naming | No stage variable/suffix | One project-prefixed stack per selected account/region; no stage suffix or stage abstraction in MVP | [`locals.tf`](../../terraform/locals.tf) | No multi-stage behavior exists; avoid scope expansion. | `NEW` |
| Runtime/handler | Python 3.12, `handler.handler` on both | Keep for both | [`demo_lambda.tf`](../../terraform/demo_lambda.tf), [`orchestrator_lambda.tf`](../../terraform/orchestrator_lambda.tf), [`data.tf`](../../terraform/data.tf) | Package source has root `handler.py`; local imports match. | `KEEP` |
| Package path/dependencies | `lambda/demo` and `lambda/orchestrator`, root ZIP layout, `terraform/.builds`, excludes pycache/pyc; boto3/botocore expected from managed runtime | Keep; verify actual `archive_file` output before deployment; do not vendor dependencies without evidence of need | [`data.tf`](../../terraform/data.tf), audit §8 | Existing code uses standard library/local modules plus managed AWS SDK. Local Python-created ZIP is not provider output. | `KEEP` |
| Architecture | Both Lambda resources explicitly set `architectures = ["x86_64"]` | Keep explicit `x86_64` | [`demo_lambda.tf`](../../terraform/demo_lambda.tf), [`orchestrator_lambda.tf`](../../terraform/orchestrator_lambda.tf) | Makes the current pure-Python package architecture deterministic. | `IMPLEMENTED` |
| Memory/timeout | Demo 128 MB / 10 s; Orchestrator 256 MB / 120 s | Keep memory; use 120 s Orchestrator timeout with Bedrock connect/read timeouts 3/20 s and one application retry (two calls max). This bounds model attempts to about 46.25 s worst-case and leaves time for evidence/GitHub work. Measure in controlled tests before deployment. | [`variables.tf`](../../terraform/variables.tf), [`model_client.py`](../../lambda/orchestrator/model_client.py) | Prior 25 s read timeout × 3 application attempts could consume ~90.75 s before the rest of pipeline, exceeding 60 s. 120 s remains below Lambda's 900 s limit. | `CHANGE; MEASURE` |
| Region | `aws_region` default `us-east-1`; Terraform provider uses it; Python uses runtime `AWS_REGION`, then `AWS_DEFAULT_REGION`, then `us-east-1` | Keep sample default; deployment owner supplies actual region; AWS clients use Lambda runtime region | [`providers.tf`](../../terraform/providers.tf), [`variables.tf`](../../terraform/variables.tf), [`config.py`](../../lambda/orchestrator/config.py) | Account/region cannot be inferred from sample configuration; avoid Terraform/SDK mismatch. | `EXTERNAL_DECISION` |
| Resource names | Alarm `<project>-demo-errors`; rule `<project>-demo-alarm-rule`; log groups `/aws/lambda/<function>` | Keep derivation | [`locals.tf`](../../terraform/locals.tf), [`cloudwatch.tf`](../../terraform/cloudwatch.tf), [`eventbridge.tf`](../../terraform/eventbridge.tf) | Already align across producer and consumer. | `KEEP` |
| Alarm metric | `AWS/Lambda` `Errors`, `Sum`, 60 sec, 1 evaluation period, threshold ≥1, `notBreaching`; `FunctionName` demo Lambda | Keep exactly | [`cloudwatch.tf`](../../terraform/cloudwatch.tf), [`alarm_event.json`](../../fixtures/alarm_event.json) | Implements intended demo error trigger. | `KEEP` |
| EventBridge filter/target | `aws.cloudwatch`, CloudWatch Alarm State Change, exact alarm name, state `ALARM`; target Orchestrator; invoke permission scoped to rule ARN | Keep; forward standard event, keep exact rule source ARN permission | [`eventbridge.tf`](../../terraform/eventbridge.tf), [`incident.py`](../../lambda/orchestrator/incident.py) | Source and target contract match. | `KEEP` |
| Event consumer validation | Requires source/type/alarm/state, timestamp in state or top-level time, matching `FunctionName` metric dimension | Keep fail-closed checks before any evidence/model/GitHub side effects | [`incident.py`](../../lambda/orchestrator/incident.py), [`test_event_validation.py`](../../tests/test_event_validation.py) | Rule filters alarm/state but not metric dimension; validation is defense in depth. | `KEEP` |
| Delivery/retry semantics | No explicit EventBridge retry policy or DLQ; handler raises errors; GitHub/Bedrock clients have bounded transient retries | Keep AWS-managed target delivery behavior for MVP; describe at-least-once/best-effort. Do not claim exactly-once or fixed delivery retry count. No new queue/lock/DLQ by default. | [`eventbridge.tf`](../../terraform/eventbridge.tf), [`handler.py`](../../lambda/orchestrator/handler.py), audit §10 | Existing sequential idempotency is not concurrent locking; additional infrastructure is not justified for MVP. | `NEW` |
| Incident and correlation | Incident ID derives from alarm name + state time; deterministic branch `agent/incident-lambda-env-<incident_id>`; correlation ID is Lambda request ID or UUID fallback | Keep; correlation is observability only, not idempotency key | [`incident.py`](../../lambda/orchestrator/incident.py), [`handler.py`](../../lambda/orchestrator/handler.py) | Same state event maps to stable branch; per-invocation correlation remains useful. | `KEEP` |
| Orchestrator result/error | `created` or `duplicate`, with incident/branch/PR/correlation fields; errors safe-logged and re-raised | Keep these two success statuses; failures stay exceptions, not success-shaped results | [`handler.py`](../../lambda/orchestrator/handler.py), [`errors.py`](../../lambda/orchestrator/errors.py) | Clear outcome and compatible AWS failure semantics. | `KEEP` |
| Environment variables | Terraform injects `MAX_PATCH_CHARS="2000"`; Python has matching default; `GITHUB_API_BASE_URL` remains optional; `AWS_REGION` runtime-provided | Keep these names/defaults; never manually inject `AWS_REGION` | [`orchestrator_lambda.tf`](../../terraform/orchestrator_lambda.tf), [`config.py`](../../lambda/orchestrator/config.py) | Explicitly synchronizes the patch cap while respecting Lambda-reserved region setting. | `IMPLEMENTED` |
| Numeric env validation | Terraform and Python both require `BEDROCK_MAX_OUTPUT_TOKENS≥128` and `MAX_INPUT_CHARS≥1000` | Keep constraints aligned; other integer limits remain ≥1 | [`variables.tf`](../../terraform/variables.tf), [`config.py`](../../lambda/orchestrator/config.py), [`test_config_contract.py`](../../tests/test_config_contract.py) | Boundary tests cover below-minimum rejection and exact minimum acceptance. | `IMPLEMENTED` |
| Model mode/ID | Local Python defaults to `mock`; Terraform deploys `MODEL_MODE=bedrock`; model ID required but example is placeholder | Primary `amazon.nova-lite-v1:0`; direct regional Converse in proposed `us-east-1`. Manual fallback `amazon.nova-pro-v1:0`, only if deliberately enabled. Never deploy placeholder. | [`config.py`](../../lambda/orchestrator/config.py), [`orchestrator_lambda.tf`](../../terraform/orchestrator_lambda.tf), [`terraform.tfvars.example`](../../terraform/terraform.tfvars.example), [Bedrock research](bedrock-aws-research.md) | Concrete design decision; account/region support and actual access are still unverified. | `DECIDED; ACCOUNT_VERIFY` |
| SSM identity/type | Default `/aws-self-healing-agent/github-token`, runtime reads `SecureString`; Terraform has no parameter resource/value | Keep path/type/runtime read. Provision/rotate out-of-band; Terraform sees only the path-derived IAM ARN and parameter-name output. Existing state migration must be reviewed before any future apply. | [`variables.tf`](../../terraform/variables.tf), [`iam.tf`](../../terraform/iam.tf), [`github_client.py`](../../lambda/orchestrator/github_client.py), [`deployment.md`](../../workshop/deployment.md) | Removing Terraform ownership prevents future configuration/refresh from managing the value; any existing state/history risk remains unverified. | `IMPLEMENTED; STATE_MIGRATION_PENDING` |
| SSM bootstrap/rotation | Parameter is provisioned out-of-band; rotation owner is repository/service owner | Authorized operator provisions named SecureString before invocations; verify metadata only. Service/repository owner owns expiry, rotation, revocation. Use AWS-managed SSM key unless approved customer KMS key requires exact `kms:Decrypt` policy. | [`deployment.md`](../../workshop/deployment.md), [`iam.tf`](../../terraform/iam.tf) | Keeps secret value out of Terraform; account-side existence/rotation process remains external. | `IMPLEMENTED; ACCOUNT_VERIFY` |
| IAM trust/logging/Logs | Lambda service trust; each function writes own group; Orchestrator reads demo logs via `FilterLogEvents` | Keep actions scoped to exact log groups/streams: `CreateLogStream`, `PutLogEvents`, and demo-only `FilterLogEvents` | [`iam.tf`](../../terraform/iam.tf), [`evidence.py`](../../lambda/orchestrator/evidence.py) | Maps to actual calls; no broad `logs:*`. | `KEEP` |
| IAM SSM | `ssm:GetParameter` on computed exact parameter ARN; no explicit KMS permission | Keep exact ARN/action; no KMS permission under AWS-managed key assumption; add only exact key permission if external owner chooses customer key | [`iam.tf`](../../terraform/iam.tf), [`locals.tf`](../../terraform/locals.tf) | Least privilege follows selected encryption key. | `KEEP` |
| IAM Bedrock | Exact Nova Lite foundation-model ARN; exact Nova Pro ARN only when `enable_nova_pro_fallback=true` | Direct-region `bedrock:InvokeModel` only; no profile, streaming or wildcard. Config ID is constrained to Lite or Pro; Pro requires its explicit permission flag. | [`iam.tf`](../../terraform/iam.tf), [`locals.tf`](../../terraform/locals.tf), [`variables.tf`](../../terraform/variables.tf), [`model_client.py`](../../lambda/orchestrator/model_client.py), [IAM matrix](bedrock-iam-permission-matrix.md) | Matches non-streaming Converse and provides opt-in least privilege. The resulting account/Region ARN and actual model access remain unverified. | `IMPLEMENTED; ACCOUNT_VERIFY` |
| IAM EventBridge | Lambda resource permission for EventBridge, scoped to rule ARN | Keep resource-based permission; no EventBridge action in execution role | [`eventbridge.tf`](../../terraform/eventbridge.tf) | Correct principal/resource boundary. | `KEEP` |
| Evidence bundle | `EvidenceBundle(incident, logs, files)`; bounded/redacted logs and files | Keep schema; allowlisted source files from configured base ref, actionable bounded logs, no secret or raw prompt/response in logs | [`evidence.py`](../../lambda/orchestrator/evidence.py), [`prompt.py`](../../lambda/orchestrator/prompt.py), [`logging_utils.py`](../../lambda/orchestrator/logging_utils.py) | Minimal useful evidence, avoids new storage. | `KEEP` |
| Evidence bounds/retention | 15 min, 50 lines, 12,000 chars for log/file inputs, max 3 log pagination rounds; 7-day log retention defaults | Keep values. Treat logs/files as separately bounded inputs; prompt builder also enforces its own total budget. Redaction remains heuristic. | [`variables.tf`](../../terraform/variables.tf), [`evidence.py`](../../lambda/orchestrator/evidence.py), [`redaction.py`](../../lambda/orchestrator/redaction.py) | Existing defaults are appropriate to MVP and should not be overstated as total-system guarantees. | `KEEP` |
| Read allowlist | Defaults: `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`; Terraform description says evidence-read and patch validation independently restricts writes | Keep as evidence-read list; write scope remains independent and narrower | [`variables.tf`](../../terraform/variables.tf), [`config.py`](../../lambda/orchestrator/config.py), [`evidence.py`](../../lambda/orchestrator/evidence.py), [`patch_validation.py`](../../lambda/orchestrator/patch_validation.py) | Prevents overestimating model write capability. | `IMPLEMENTED` |
| Patch/write boundary | Validator requires allowlisted `.tf`, unique exact match, HCL environment `variables` block, safe assignment, ≤2000 chars; Python handler is rejected | Keep effective scope at Terraform Lambda environment assignments only; with current allowlist, current patch target is `terraform/demo_lambda.tf`. No Python/IAM/resource/runtime/handler/apply/merge/deploy edits. | [`patch_validation.py`](../../lambda/orchestrator/patch_validation.py), [`test_patch_validation.py`](../../tests/test_patch_validation.py) | Matches the demo typo and keeps a narrow security boundary. | `KEEP` |
| GitHub repo/base | Owner/repository are required; example values are placeholders; base defaults to `main`; API base defaults to GitHub.com | Use actual owner/repository and actual approved base; default `main` is retained unless repo owner specifies otherwise. Never treat example values as configured live values. | [`variables.tf`](../../terraform/variables.tf), [`terraform.tfvars.example`](../../terraform/terraform.tfvars.example), [`config.py`](../../lambda/orchestrator/config.py) | Repository identity cannot be inferred from sample config. | `EXTERNAL_DECISION` |
| GitHub auth model | PAT read from SSM; REST client reads content, checks branches/PRs, creates branch/commit/PR | Prefer a single-repository fine-grained PAT or approved equivalent with Contents read/write, Pull requests read/write, Metadata read only; no admin, Actions or organization-wide permissions. | [`github_client.py`](../../lambda/orchestrator/github_client.py), [`deployment.md`](../../workshop/deployment.md) | Permissions map to current API operations; credential issuer, expiry and policy are account/repo-owner decisions. | `EXTERNAL_DECISION` |
| GitHub branch/PR | Deterministic `agent/incident-lambda-env-<id>`; open-PR check, branch reuse, skip identical content; PR requires human review; no merge/deploy API | Keep. Document sequential retry support, no concurrent lock, and closed-PR/retained-branch edge case. | [`incident.py`](../../lambda/orchestrator/incident.py), [`handler.py`](../../lambda/orchestrator/handler.py), [`github_client.py`](../../lambda/orchestrator/github_client.py) | Current behavior fits MVP; no persistence service needed absent owner rejection of risk. | `KEEP` |
| Model output | Strict seven-key schema; human approval must be true; patch validated after response | Keep schema synchronized across prompt, validator, fixtures and PR body; model response never grants authority by itself | [`response_validation.py`](../../lambda/orchestrator/response_validation.py), fixtures | Existing strict contract supports fail-closed processing. | `KEEP` |
| Verification evidence | Audit reports 110 tests, compile/fixtures/static comparison/local ZIP checks PASS; Terraform commands user-reported PASS | Preserve provenance; rerun after changes. No plan, provider ZIP verification, deployment or live service validation is evidenced. | [Post-merge audit](../reports/post-merge-integration-audit.md), [`tests/`](../../tests/), [`data.tf`](../../terraform/data.tf) | Offline checks do not imply cloud readiness. | `KEEP` |

### Environment values at a glance

Terraform currently injects 16 values: `PROJECT_NAME`, `TARGET_FUNCTION_NAME`, `TARGET_LOG_GROUP_NAME`, `EXPECTED_ALARM_NAME`, `GITHUB_OWNER`, `GITHUB_REPOSITORY`, `GITHUB_BASE_BRANCH`, `GITHUB_TOKEN_PARAMETER_NAME`, `MODEL_MODE`, `BEDROCK_MODEL_ID`, `BEDROCK_MAX_OUTPUT_TOKENS`, `MAX_PATCH_CHARS`, `LOG_LOOKBACK_MINUTES`, `MAX_LOG_LINES`, `MAX_INPUT_CHARS`, and `ALLOWED_FILES`.

Python-only optional/defaulted value: `GITHUB_API_BASE_URL=https://api.github.com`. `MAX_PATCH_CHARS=2000` is injected by Terraform and matches Python's default. Runtime-provided region: `AWS_REGION`; Python fallback order is `AWS_REGION`, `AWS_DEFAULT_REGION`, then `us-east-1`. Do not add `AWS_REGION` to Terraform Lambda environment variables.

| Variable | Required / injection | Type | Current default / recommended value | Validation / notes |
|---|---|---|---|---|
| `PROJECT_NAME` | Optional Terraform input; injected to Orchestrator | string | `aws-self-healing-agent` | Terraform 3–32 chars, lowercase letters/digits/hyphens. |
| `TARGET_FUNCTION_NAME` | Injected | string | `<project>-demo` | Python derives default; Terraform supplies the actual Demo name. |
| `TARGET_LOG_GROUP_NAME` | Injected | string | `/aws/lambda/<target-function>` | Python derives default; must match Demo log group. |
| `EXPECTED_ALARM_NAME` | Injected | string | `<project>-demo-errors` | Python derives default; must match alarm. |
| `GITHUB_OWNER` | Required deployment input; injected | string | No default; example placeholder only | Terraform requires nonempty trimmed value; Python fails if empty. |
| `GITHUB_REPOSITORY` | Required deployment input; injected | string | No default; example placeholder only | Terraform requires nonempty trimmed value; Python fails if empty. |
| `GITHUB_BASE_BRANCH` | Optional Terraform input; injected | string | `main` | Must be nonempty in Terraform; use approved repository base. |
| `GITHUB_TOKEN_PARAMETER_NAME` | Optional Terraform input; injected | string | `/aws-self-healing-agent/github-token` | Must start `/` and contain a name; same path used for runtime and exact IAM ARN. |
| `MODEL_MODE` | Injected; Terraform hardcodes deployed value | enum string | Local `mock`; Terraform `bedrock` | Python accepts only `mock` or `bedrock` (case-normalized). Terraform defaults `BEDROCK_MODEL_ID` to Nova Lite direct; actual account access remains external. |
| `BEDROCK_MODEL_ID` | Optional Terraform input; injected | string | Default `amazon.nova-lite-v1:0`; manual Nova Pro only when fallback IAM is enabled | Terraform accepts only the two selected direct model IDs; account/Region access remains unverified. |
| `BEDROCK_MAX_OUTPUT_TOKENS` | Optional Terraform input; injected | integer serialized as string | `1500` | Terraform and Python minimum 128. |
| `LOG_LOOKBACK_MINUTES` | Optional Terraform input; injected | integer serialized as string | `15` | Minimum 1 in Terraform and Python. |
| `MAX_LOG_LINES` | Optional Terraform input; injected | integer serialized as string | `50` | Minimum 1 in Terraform and Python. |
| `MAX_INPUT_CHARS` | Optional Terraform input; injected | integer serialized as string | `12000` | Terraform and Python minimum 1000. |
| `MAX_PATCH_CHARS` | Optional Terraform input; injected | integer string if set | `2000` in Terraform and Python | Python minimum 1; caps aggregate old+new patch text. |
| `ALLOWED_FILES` | Optional Terraform input; injected | list in Terraform, comma-separated string at runtime | Three default evidence paths listed above | Terraform requires nonempty list; Python rejects empty parsed list. This controls evidence read, not patch authorization. |
| `GITHUB_API_BASE_URL` | Optional Python-only; not Terraform-injected | URL string | `https://api.github.com` | Python strips whitespace/trailing slash; only override for approved Enterprise host. |
| `AWS_REGION` | AWS Lambda runtime-provided; not Terraform-injected | string | Execution region | Python reads it first; never define it as a custom Lambda environment value. |
| `AWS_DEFAULT_REGION` | Optional runtime/local fallback; not Terraform-injected | string | Absent; Python final fallback `us-east-1` | Used only if `AWS_REGION` is unavailable. |
| Demo `REQUIRED_BUKET` | Terraform-injected into Demo Lambda | string | `self-healing-demo` | Intentional misspelling. Keep to trigger workshop incident; handler reads `REQUIRED_BUCKET`, intentionally causing the demo KeyError. |

## C. Detailed Contract

### C1. Alarm event input

The canonical producer is the standard CloudWatch Alarm State Change event with `source=aws.cloudwatch`, `detail-type=CloudWatch Alarm State Change`, `detail.alarmName=<expected alarm>`, and `detail.state.value=ALARM`. A usable timestamp must exist in `detail.state.timestamp` or top-level `time`. Consumer validation also requires the alarm metric configuration to expose `FunctionName=<target demo Lambda>`. The sample fixture account, ID and timestamp are illustrative only, never deployment identity.

The alarm is `AWS/Lambda` / `Errors` / `Sum` over 60 seconds, one evaluation period, threshold 1, missing data `notBreaching`, with the demo function dimension. EventBridge targets only the Orchestrator and its Lambda permission is scoped to this exact rule ARN. No explicit retry policy or DLQ is present. Keep this simple for MVP and document AWS-managed delivery as at-least-once/best-effort, not exactly-once.

### C2. Orchestrator interface

- **Input:** EventBridge event described above. Reject mismatched/malformed event before downstream calls.
- **Incident ID:** SHA-256 of trimmed alarm name + `|` + trimmed state timestamp. Parseable timestamp yields lower-case UTC timestamp slug plus first 8 digest hex characters; fallback yields first 12 digest hex characters.
- **Branch:** `agent/incident-lambda-env-<incident_id>`.
- **Correlation:** Lambda `aws_request_id` where available, else generated UUID. This is not a durable deduplication key.
- **Success output:** JSON mapping with `status` (`created` or `duplicate`), `incident_id`, `branch_name`, `pull_request_url`, `pull_request_number`, `correlation_id`. PR fields can be empty/null as returned by client.
- **Error behavior:** validation/client/model/patch errors are safe-logged and re-raised. Do not convert failures to normal success responses.
- **Retry behavior:** GitHub and Bedrock clients use bounded transient retries (default up to three attempts); EventBridge delivery behavior remains AWS-managed. Existing branch/open-PR logic handles sequential partial retries only.
- **Logs:** Single-line JSON stages: `RECEIVED`, `VALIDATED`, `EVIDENCE_COLLECTED`, `MODEL_INVOKED`, `MODEL_RESPONSE_VALIDATED`, `BRANCH_CREATED`, `COMMIT_CREATED`, `PULL_REQUEST_CREATED`, `FAILED`. Correlate by `correlation_id`, `incident_id`, stage and safe details. Never log token, prompt, raw model response or full evidence.

### C3. SSM and GitHub secret bootstrap

- **Name/type:** Default `/aws-self-healing-agent/github-token`, `SecureString`; path can be configured but must be identical in runtime environment and exact IAM ARN.
- **Bootstrap:** An authorized operator creates/updates the parameter through a secret-safe approved mechanism before enabling invocations. Runtime retrieves it using `GetParameter(WithDecryption=True)` and rejects missing, blank or `INITIALIZE_MANUALLY` value. Never print or retrieve its content for validation; validate metadata only.
- **Terraform boundary:** Do not place a real token in `.tf`, `.tfvars`, CLI arguments, plan output or Terraform state. Prefer separating parameter creation/value management from Terraform so Terraform handles only path-derived IAM. If retaining `aws_ssm_parameter` with placeholder and `ignore_changes`, verify provider refresh/state behavior first; current documentation claim that real token can never enter state is not established by `ignore_changes` alone.
- **Rotation:** Repository/service owner is responsible for token expiry, rotation, revocation and response to exposure. Use AWS-managed SSM key by default. If a customer KMS key is required, treat key ARN and `kms:Decrypt` scoping as an R0-3/security decision.

### C4. IAM contract

| Principal | Required permissions | Resource scope |
|---|---|---|
| Demo Lambda execution role | `logs:CreateLogStream`, `logs:PutLogEvents` | Demo log group streams only |
| Orchestrator execution role | `logs:CreateLogStream`, `logs:PutLogEvents` | Orchestrator log group streams only |
| Orchestrator execution role | `logs:FilterLogEvents` | Demo log group and streams only |
| Orchestrator execution role | `ssm:GetParameter` | Exact configured GitHub-token parameter ARN only |
| Orchestrator execution role | `bedrock:InvokeModel` | Direct Nova Lite foundation-model ARN; add exact Nova Pro foundation-model ARN only when `enable_nova_pro_fallback=true`; no profile, streaming action or wildcard |
| Lambda resource policy | `lambda:InvokeFunction`, principal `events.amazonaws.com` | Exact EventBridge rule ARN |
| Both roles trust policy | `sts:AssumeRole` by `lambda.amazonaws.com` | Service principal only |

No GitHub IAM action exists: GitHub is external HTTPS authenticated by SSM token. No explicit `kms:Decrypt` is required under the current AWS-managed-key assumption. Do not add permissions until a source call/approved external requirement demonstrates need. Deployment operator permissions are separate from runtime roles and not defined by this contract.

### C5. Evidence and patch boundary

- **Evidence contents:** normalized incident metadata; actionable CloudWatch log excerpt; configured allowlisted repository file contents from base branch; all bounded and passed through heuristic redaction before prompt composition.
- **Defaults:** lookback 15 minutes; up to 50 log lines; `MAX_INPUT_CHARS=12000`; file collection cap currently uses that same configured value; pagination up to three rounds and stops once 2×max log lines are collected; log group retention 7 days.
- **Redaction:** private-key, common GitHub/AWS token, auth-header and secret-assignment heuristics plus structured log key filtering. This is best effort, not a guarantee for arbitrary encodings or novel secrets. Minimize collection; do not include actual secrets intentionally.
- **Read permission:** defaults are `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`. `lambda/demo/handler.py` is evidence-only.
- **Patch permission:** path must be on configured list and be `.tf`; exact old text must occur once; target must be inside HCL `environment { variables = { ... } }`; assignment syntax and forbidden constructs are checked; aggregate old/new text limit defaults to 2,000 characters. With current defaults the intended effective target is `terraform/demo_lambda.tf` environment assignment. No Python, IAM, handler/runtime/resource change, apply, merge or deploy patch.
- **Do not conflate** `ALLOWED_FILES` read permission with write permission. Any expansion requires security review and tests; not part of MVP.

### C6. GitHub workflow

- Actual `GITHUB_OWNER` and `GITHUB_REPOSITORY` are required deployment inputs; example values are placeholders. `GITHUB_BASE_BRANCH` defaults to `main`. GitHub API base defaults to `https://api.github.com`.
- Prefer a single-repository fine-grained token limited to Contents read/write, Pull requests read/write and Metadata read. No admin, Actions or organization-wide permissions. Credential issuance/expiry is external owner policy.
- Client reads allowlisted content from base, checks open PR and branch, creates/reuses deterministic branch, commits only validated changed content, and opens PR against configured base.
- Open PR duplicate check happens before model/evidence; after patch operations it checks again. Existing branch is reused and identical content is not recommitted. This is sequential retry handling, not a concurrent lock; retained branch after a closed PR is a known edge case.
- PR includes human-approval notice. There is no auto-merge, apply or deployment API; human review remains mandatory.

## D. Mismatch Resolution

These findings were recorded in the original design phase. Final implementation and verification dispositions are summarized in [R0 closure report](r0-closure-report.md).

| ID | Current behavior / root cause | Recommended resolution | Affected files/components | Owner | Priority | Definition of Done |
|---|---|---|---|---|---|---|
| M-01 | Both Lambda resources now explicitly declare `x86_64` | Keep explicit architecture | `terraform/demo_lambda.tf`, `terraform/orchestrator_lambda.tf` | Person 1 | R0 implemented; Terraform validation pending | Current resources match; run fmt/validate in an environment with Terraform CLI. |
| M-02 | Terraform and Python both use `MAX_PATCH_CHARS=2000` | Keep injected value and Python default aligned | `terraform/orchestrator_lambda.tf`, `lambda/orchestrator/config.py`, tests | Person 1 + Person 2 | R0 implemented | Static environment comparison and regression suite pass. |
| M-03 | Python and Terraform both enforce minima of 128 output tokens and 1000 input chars | Keep validators aligned and tested | `lambda/orchestrator/config.py`, `tests/test_config_contract.py` | Person 2 | R0 implemented | Tests verify below-minimum rejection and exact-minimum acceptance. |
| M-04 | Terraform variable description now distinguishes evidence reads from independently validated writes | Keep the corrected description and narrower actual patch scope | `terraform/variables.tf`, patch validation tests, broader docs | Person 1 (TF); Person 2 (agent docs) | Source description implemented; wider docs remain R1 | Terraform and Python enforce read/write distinction; Person 2 carries broader documentation alignment in R1. |
| M-05 | Terraform no longer declares the value-bearing SSM parameter; path-derived IAM remains | Provision/rotate SecureString out-of-band; perform approved state-only unmanagement if an existing state tracks the former resource | `terraform/iam.tf`, `terraform/locals.tf`, `terraform/outputs.tf`, workshop deployment runbook | Person 1 + security/service owner | Code implemented; state migration/account lifecycle pending | No secret value in current Terraform config or output; verify no legacy state ownership/exposure before any apply. |
| M-06 | Duplicate of M-03; Python now matches Terraform minima | No separate change; retain M-03 regression coverage | `variables.tf`, `config.py`, config tests | Shared | R0 implemented with M-03 | Boundary tests verify accepted ranges match. |
| M-07 | No explicit EventBridge DLQ/retry override; idempotency is sequential | Keep MVP topology; retain at-least-once/best-effort semantics; obtain risk acceptance before deployment | `eventbridge.tf`, operational docs | Person 2 + accountable owner | R1-5 pre-deployment gate | No exactly-once claim; concurrency/closed-PR/redaction residual risks documented and accepted. |
| M-08 | README/summary and detailed plan may contain stale test counts or unsupported model prose | Verify current test inventory; align documentation to Nova Lite direct design and explicitly pending account verification | `README.md`, `summary.md`, `detailed-project-plan.md`, workshop docs | Person 2; Person 1 review | R1-4 documentation cleanup | Docs agree with current inventory/source and make no account-access claim. |

M-03 and M-06 are the same issue; one runtime-minimum alignment was implemented. M-01 through M-05 (including the pending state transition for M-05) and the Bedrock IAM correction are R0 implementation criteria; M-07 and M-08 transfer to R1-5 and R1-4 respectively.

## E. Architecture Decisions

| Decision | Chosen contract | Reasoning | Alternative not chosen |
|---|---|---|---|
| Keep two Lambda workflow | Demo + Orchestrator, alarm and EventBridge | Already implemented and sufficient for MVP | Step Functions, queue, database or additional coordination service adds cost/complexity without MVP evidence. |
| Keep event consumer validation | Validate target alarm, state, time and function dimension before side effects | Event rule doesn't check every nested metric dimension; consumer guard is valuable and tested | Trust only the EventBridge rule would weaken fail-closed behavior. |
| Keep deterministic branch idempotency, qualify it | Stable branch by alarm+state timestamp; sequential retry checks; document at-least-once | Reuses existing GitHub model without introducing persistence | Claim exactly-once or add durable lock now is unsupported/over-engineered for demo. |
| Keep read and patch boundaries narrow | Read allowlist feeds evidence; patch validator only permits environment assignment in `.tf` | Matches the single typo-remediation scenario and avoids arbitrary code/IAM edits | Allow patching Python or arbitrary Terraform is unnecessary risk. |
| Keep local mock, deployed Bedrock | Local default `mock`; Terraform deployed mode `bedrock` | Safe offline development while preserving intended cloud design | A new Terraform mode selector would change deployment behavior and is unnecessary for R0-1. |
| Nova Lite direct regional Converse | Primary `amazon.nova-lite-v1:0` in proposed `us-east-1`; Nova Pro `amazon.nova-pro-v1:0` manual fallback; no cross-Region profile | Fits the current generic Converse adapter and minimizes IAM/routing complexity; availability is not account-verified | Automatic fallback or cross-Region profile would add behavior and permissions not justified for MVP. |
| Avoid Terraform-owned secret value | Operator/out-of-band SecureString bootstrap, Terraform sees path/ARN only | Minimizes secret exposure in state and configuration without adding a service | Storing a real PAT in `.tfvars`/Terraform resource is not acceptable; placeholder+ignore_changes alone is not proof of non-persistence. |
| Keep default AWS-managed SSM key | No extra KMS permission unless owner chooses customer key | Smallest working MVP IAM surface | Preemptively granting `kms:Decrypt` or adding a custom key expands scope. |
| Explicit `x86_64` | Pin current effective default | Package is pure Python and no native extension found; makes resource contract reproducible | Leaving architecture implicit makes the contract depend on provider/AWS default. |
| No stage suffix | Project prefix per isolated account/region | Current configuration is single-stack MVP | Multi-stage naming/config framework is unnecessary now. |

## F. External Decisions

These remain external because the repository cannot establish the facts; they are not a reason to leave the rest of the contract undecided.

1. **Bedrock account verification:** architecture is selected as Nova Lite direct (`amazon.nova-lite-v1:0`) in proposed `us-east-1`; Nova Pro (`amazon.nova-pro-v1:0`) is a manual fallback. Owner must confirm actual deployment Region/account, model availability/access, quotas and approved synthetic smoke test. No cross-Region profile is selected.
2. **R0-3 IAM implementation/review:** implement the exact direct Nova Lite `bedrock:InvokeModel` ARN; add the exact Nova Pro ARN only if fallback is enabled. Confirm rendered partition/Region and organizational constraints. If custom KMS is chosen for SSM, identify exact key ARN and justify `kms:Decrypt`. No wildcards by default.
3. **Deployment identity:** AWS account ID and actual Region. Existing fixture account is synthetic; `us-east-1` remains a recommendation, not a verified project deployment choice.
4. **GitHub target/credential:** actual owner/repository/base branch; approved fine-grained credential issuer, lifetime/rotation and permissions. The example owner/repo are placeholders.
5. **Risk owner acceptance:** decide whether MVP accepts at-least-once concurrent duplicates, closed-PR retained branch edge case, and heuristic redaction residual risk. No architecture expansion is presumed.

## G. Implementation Roadmap

### G1. Contract already suitable — no change needed

- Function and log/alarm/rule naming derivation.
- Python 3.12 and `handler.handler` contract.
- Alarm metric values, event pattern, target and rule-scoped Lambda invoke permission.
- Consumer event validation, deterministic incident/branch naming, result statuses and re-raised failures.
- 7-day log retention and bounded evidence defaults.
- Exact log/SSM IAM action intent, human-reviewed PR boundary, and default effective Terraform environment-only patch capability.
- Local mock behavior; generic Bedrock Converse adapter configured by the R0 decision in §B and [Bedrock research](bedrock-aws-research.md).

### G2. Required before deployment (P1)

1. **Implemented:** both Lambdas pin `x86_64`; rerun Terraform fmt/init/validate and record exact tool version/provenance after source change.
2. **Implemented:** inject `MAX_PATCH_CHARS=2000`, align Python minima and add boundary/static environment tests; offline suite passes in this execution.
3. Person 2 continues allowlist/redaction/idempotency documentation and obtains accountable owner risk acceptance before enabling live path.
4. **Code implemented:** real token is out-of-band and not Terraform-managed; resolve any legacy state tracking/history safely before any apply and confirm the parameter lifecycle with the owner.
5. Verify Terraform `archive_file` output locally without Terraform plan/AWS calls; confirm root handler/modules and exclusions.
6. Person 2 owns M-08/R1-4 documentation cleanup; use current test inventory and the Nova Lite/Nova Pro design with explicit account-verification caveats.
7. Review/track `terraform/.terraform.lock.hcl` through normal Git workflow; continue ignoring `.terraform/`, state, `.builds/`, real tfvars and secret files.

### G3. May be deferred or accepted for MVP

- Durable concurrent event lock and fully automated closed-PR recovery: defer unless risk owner rejects current limitations. Do not add storage/service absent need.
- Broader secret detection: keep data minimization and heuristic disclosure; no claim of complete redaction. Extend tests only within current architecture.
- Custom KMS key, GitHub Enterprise host, non-default base branch or non-default region: only if required by external deployment policy.

### G4. R0-2/R0-3 decision made; account verification and implementation remain

- Set `BEDROCK_MODEL_ID=amazon.nova-lite-v1:0` only after owner confirms account/Region availability; Nova Pro is manual fallback only and must be paired with its exact IAM ARN if enabled. No placeholder deployment.
- Keep direct regional Converse in the owner-confirmed Region; no cross-Region profile. Implement the exact ARN shape from [IAM permission matrix](bedrock-iam-permission-matrix.md).
- Verify model access, quotas and runtime permission using a separately approved synthetic Converse test. No such live test was performed.
- Complete final Terraform review/plan only with separate explicit authorization. No plan is part of this contract task.

## Verification and Scope Record

- Contract and implementation reviewed against both Person plans, the post-audit remediation plan/report, Terraform, Orchestrator Python, tests, fixtures and deployment guide.
- Implementation changes in this finalization: explicit `x86_64`; injected `MAX_PATCH_CHARS=2000`; aligned Python numeric minima; exact direct Nova Lite IAM ARN with opt-in Nova Pro ARN; removed Terraform-managed SSM parameter resource; documented out-of-band secret lifecycle and migration caveat; configured bounded Bedrock timeouts and 120-second Orchestrator timeout; clarified evidence-read versus patch-write description.
- Offline verification is recorded in [R0 closure report](r0-closure-report.md). Terraform CLI was unavailable in this execution environment, so fmt/validate could not be rerun. No AWS/Bedrock/GitHub API, Terraform plan/apply/destroy/deploy, or secret/state inspection was performed.
