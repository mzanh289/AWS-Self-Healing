# Post-Merge Integration Audit — AWS Self-Healing

**Audit date:** 2026-12-09  
**Branch / HEAD:** `main` / `a6ccefa` (`origin/main`)  
**Merged PR commits:** `af9006e` (infrastructure), `a6ccefa` (self-healing agent)  
**Scope:** read-only audit of merged source plus offline local checks and local ZIP creation. No source, Terraform configuration, fixtures, or tests were modified. No AWS/Bedrock/GitHub API calls, Terraform plan/apply/destroy, deployment, commit, or push was performed.

## 1. Executive Summary

The two requested feature branches are merged into `main`. Current Python source and Terraform declarations are **statically compatible on the principal integration contract**: function names, handlers/runtime, environment settings, default event fixture, SSM parameter path, runtime IAM actions/resources, and source package paths align. The offline pipeline has fake-client coverage for rejected events, duplicate PRs, success, retry and fail-closed paths.

Checks rerun against current source:

- Python 3.12.10 virtual environment; pytest 9.2.0: **110 tests passed, 0 failed, 0 skipped**.
- `compileall`: PASS.
- Three JSON fixtures: PASS.
- Static environment/event contract comparison: PASS.
- Two actual local ZIPs created in ignored `terraform/.builds/`; both import their Lambda `handler` from the ZIP root. Their entry lists contain only application `.py` files (Demo: 1; Orchestrator: 12), no tests/fixtures/cache/bytecode/credential-named files. This is a local Python ZIP packaging inspection, **not** Terraform `archive_file` output or AWS deployment verification.
- User directly reported successful `terraform init`, `terraform fmt -check -recursive`, and `terraform validate`; provider lock records AWS 5.100.0 and archive 2.8.1. The Terraform command is not resolvable in this tool shell, so those commands were **not rerun here**; they are recorded as user-confirmed, not as agent-executed. No Terraform configuration/provider/backend change was made that would warrant `init` again.
- `terraform/.terraform.lock.hcl` exists but is **untracked**. `.terraform/`, state files and local ZIPs are ignored; no state file is Git-tracked.

**Readiness decision:** offline/mock integration testing is ready. Terraform static validation is ready based on user-reported command results. Local package build/import inspection is ready. AWS deployment and Bedrock-backed testing are **not ready**: no live AWS authorization/plan/deployment evidence exists, and the Bedrock model/profile and IAM routing decision remain open. No model was selected.

## 2. Repository and Git State

| Item | Result | Evidence / impact |
|---|---|---|
| Branch and merge status | **PASS** — `main`, HEAD `a6ccefa`, with both feature merge commits in ancestry. | `git status --short --branch` showed `main...origin/main`; recent log shows both merge commits. |
| Source working-tree changes | **None**. No source/Terraform/test edit was made during this audit. | `git diff --name-status HEAD` empty. |
| Audit report | Untracked under `docs/reports/`; this is the requested report. | `git status` reports the report directory untracked until normal repository review/addition. |
| Lock file | Present, **not Git-tracked**. Do not delete or rewrite it. | [`terraform/.terraform.lock.hcl`](../../terraform/.terraform.lock.hcl) pins `hashicorp/aws` 5.100.0 (`~> 5.0`) and `hashicorp/archive` 2.8.1 (`~> 2.4`). |
| Terraform working directory | `.terraform/` ignored. `terraform/.builds/` ignored; the audit ZIPs are local artifacts only. | [`.gitignore`](../../.gitignore) lines 10–15. |
| Terraform state | No tracked `*.tfstate` or `*.tfstate.*` paths found. | `.gitignore` excludes Terraform state patterns. No state contents were read. |
| Merge whitespace checks | **PASS** for both merge diffs and current tracked diff. | `git diff --check` returned no errors. |

The lockfile is a dependency integrity/reproducibility artifact and is ordinarily reviewed and committed so provider selections are stable across environments. It is not ignored by `.gitignore`; its current untracked status means another checkout will not automatically use these exact provider selections. This audit did not stage or modify it.

## 3. Task Completion Matrix — Person 1

Task statuses refer to the plan’s acceptance criteria, not simply the presence of configuration. “Completed” can be limited to documentation/offline scope; no entry asserts live AWS behavior.

| Task | Status | Completed work and evidence | Remaining work | Condition to mark Completed |
|---|---|---|---|---|
| **I-01 — Freeze current Terraform/runtime contract** | **Partially completed** | Both shared contract tables materially agree; static comparison confirmed names, env values, event, SSM, IAM intent and allowlist. See [Person 1 plan](../planning/person-1-aws-infrastructure-plan.md#L45-L64) and [Person 2 plan](../planning/person-2-self-healing-agent-plan.md#L51-L70). | No recorded joint sign-off/handoff from both owners. Bedrock model/profile, mode implications and routing/IAM remain unresolved. | Both owners record acceptance of the current contract and owner resolves or explicitly leaves the model decision open; no cross-boundary change proceeds without agreement. |
| **I-02 — Terraform local validation and artifact baseline** | **Partially completed** | Owner reports `init`, `fmt -check -recursive`, and `validate` PASS. Lock file confirms provider selections. Local ZIPs were built/import-tested; see §7. | Terraform commands were not independently rerun from this tool shell. No `plan` was run (explicitly prohibited for this audit); therefore no Terraform resource graph/plan evidence or archive-provider-generated ZIP inspection. | Preserve owner command output/version evidence; after approved local tooling is available, inspect `archive_file`-generated artifacts without using a plan that would make prohibited AWS reads, or record a separate owner-authorized plan later. No apply is part of this gate. |
| **I-03 — Deployer/runtime security documentation** | **Completed (documentation scope)** | [Prerequisites](../../workshop/prerequisites.md) separates deployer from execution roles, discourages blanket wildcard actions and limits `iam:PassRole`; [security docs](../security.md) list runtime action/resource scopes. | Actual deployer policy remains account/provider/SCP specific and has not been tested against an AWS account. | Documentation already meets its scope; any future concrete account policy must be reviewed by that account’s administrator before use. |
| **I-04 — Bedrock naming and ARN scope** | **Blocked** | Generic Converse adapter and current-region IAM ARN construction are present; example labels the model as unselected/unverified. See [Terraform model variables](../../terraform/variables.tf), [IAM locals](../../terraform/locals.tf), [model client](../../lambda/orchestrator/model_client.py). | No exact model/profile ID, Converse compatibility/access, direct vs cross-region route, or destination-region ARN list is owner-approved. `detailed-project-plan.md` still has “Amazon Ergo” references. | Owner chooses and approves exact model/profile, region and routing; Person 1/2 confirm shared contract; IAM remains exact-scoped; model wording is harmonized. No selection is made by this audit. |
| **I-05 — CloudWatch/EventBridge/Lambda wiring** | **Partially completed** | Static resource graph links alarm, rule, target and rule-scoped invoke permission. Fixture and Python validator match default alarm/function/event fields. See [CloudWatch](../../terraform/cloudwatch.tf), [EventBridge](../../terraform/eventbridge.tf), [fixture](../../fixtures/alarm_event.json), [event validation](../../lambda/orchestrator/incident.py). | No Terraform plan/resource graph or real alarm transition/EventBridge delivery evidence; plan was prohibited. | A reviewed plan/owner-run integration check confirms expected resources and no unapproved replacement; separately authorized live evidence would be needed to prove actual event delivery. |
| **I-06 — Cost, cleanup and live-readiness handoff** | **Partially completed** | Cost estimates and budget recommendation exist; [cleanup guide](../../workshop/cleanup.md) distinguishes destroy from PAT revocation and calls out evidence retention. | No deployed cost observation/cleanup evidence, exact model prerequisites or final owner-authorized deployment handoff. | Confirm model and deployment prerequisites; owner approves any live use; after any separate demo, preserve sanitized evidence, remove stack and independently revoke PAT. |

## 4. Task Completion Matrix — Person 2

| Task | Status | Completed work and evidence | Remaining work | Condition to mark Completed |
|---|---|---|---|---|
| **A-01 — Reliable local test baseline** | **Completed** | This audit ran full suite in repo `.venv`: 110 passed, 0 failed, 0 skipped; Python 3.12.10 / pytest 9.2.0. | None for current offline baseline; rerun after source/test changes. | Keep the command/version/result in release evidence and rerun after relevant changes. |
| **A-02 — Event validation and deterministic identity** | **Completed** | Event validator checks source/type/alarm/state/time and target function dimension; deterministic ID/branch; invalid-event pipeline test proves no later side effects. [incident.py](../../lambda/orchestrator/incident.py), [event tests](../../tests/test_event_validation.py), [pipeline tests](../../tests/test_pipeline.py). | Actual EventBridge delivery remains outside offline scope. | Current offline acceptance is met; live delivery claim requires separately authorized cloud evidence. |
| **A-03 — Evidence collection, parsing and redaction** | **Completed (offline scope)** | Bounded log query/pagination and file sizes, actionable exception requirement, redaction and prompt boundaries have code and tests. [evidence.py](../../lambda/orchestrator/evidence.py), [redaction.py](../../lambda/orchestrator/redaction.py), [prompt.py](../../lambda/orchestrator/prompt.py), related test modules. | Redaction is pattern-based, not guaranteed for arbitrary/novel secret formats. | Keep input minimization and regression tests; do not treat redaction as permission to forward secrets. |
| **A-04 — Mock/Bedrock adapter and response contract** | **Partially completed** | Mock and generic Converse client, bounded transient retries, strict seven-key response validation, fake client/schema tests. [model_client.py](../../lambda/orchestrator/model_client.py), [response validation](../../lambda/orchestrator/response_validation.py), [model tests](../../tests/test_model_response_validation.py). | Exact real model/profile and “Amazon Ergo” terminology remain blocked; no live call or model-access proof. | Owner confirms model contract; offline fake tests stay green; live capability is claimed only after separately approved evidence. |
| **A-05 — Patch allowlist and environment-only guardrails** | **Completed (offline scope)** | Validator rejects non-`.tf`, unsafe/path traversal/duplicate/ambiguous/oversized/secret-bearing proposals and limits edits to Lambda environment assignments. [patch validator](../../lambda/orchestrator/patch_validation.py), [tests](../../tests/test_patch_validation.py). | Default read allowlist includes Python handler; it is evidence-only, not patchable. Maintain this distinction. | Continue to pass tests and preserve the approved effective `.tf` environment-only scope; expansion needs explicit security and cross-owner approval. |
| **A-06 — GitHub payload/client/idempotency** | **Partially completed** | Fake pipeline covers invalid, duplicate, success, branch reuse, injected failures and invalid response; client tests cover payloads/retries/token redaction. [GitHub client](../../lambda/orchestrator/github_client.py), [pipeline tests](../../tests/test_pipeline.py), [GitHub tests](../../tests/test_github_payload.py). | Live GitHub behavior is unverified. Deterministic branch/open-PR checks are not a concurrency lock; simultaneous deliveries can race. Closed PR with retained branch is a known edge. Some full-pipeline assertions overlap across two test modules. | Keep fake acceptance green and document/accept the concurrency/closed-PR boundary or obtain owner approval for a separately scoped mitigation. Never imply exactly-once delivery. |
| **A-07 — Runtime configuration/deployment contract tests** | **Completed (manual cross-check plus Python tests)** | `test_config_contract.py` exercises defaults, overrides, region precedence, limits and model gate. This audit compared all 15 Terraform-supplied env names to Python config and checked event fixture/default names. [test](../../tests/test_config_contract.py), [Terraform env](../../terraform/orchestrator_lambda.tf), [config](../../lambda/orchestrator/config.py). | Test intentionally does not parse HCL; each contract change needs the same reviewed cross-check. No plan was run. | Keep Python tests and a reviewed Terraform/Python comparison at contract changes; use a robust parser only if added through normal reviewed development. |
| **A-08 — Docs, diagram and evidence alignment** | **Partially completed** | Workshop docs describe 12 test modules, mock/fake validation and no live verification. | README and summary still say 9 modules; detailed project plan still mentions “Amazon Ergo” as though concrete. Summary lacks a dated command/version result. | Coordinate shared-doc updates to 12 modules/current test evidence and generic/unresolved Bedrock wording; verify diagrams and evidence checklist against code. |

## 5. Integration Contract Verification

| Contract item | Classification | Evidence and result |
|---|---|---|
| Lambda function names | **Match** | [`terraform/locals.tf`](../../terraform/locals.tf) uses `${project_name}-demo` / `${project_name}-orchestrator`; default Python config and handler match those names. |
| Handler and runtime | **Match** | [`demo_lambda.tf`](../../terraform/demo_lambda.tf) and [`orchestrator_lambda.tf`](../../terraform/orchestrator_lambda.tf) both specify `python3.12`, `handler.handler`; root `handler.py` exists in both source directories and local ZIPs. |
| Environment variables | **Match** | 15 Terraform-supplied keys appear in Python configuration consumption. `AWS_REGION`/`AWS_DEFAULT_REGION` are runtime-injected/fallback, `MAX_PATCH_CHARS` defaults to 2000 and `GITHUB_API_BASE_URL` is optional Python-only. |
| EventBridge structure | **Match** | Rule filters `aws.cloudwatch`, `CloudWatch Alarm State Change`, same alarm resource, `ALARM`; fixture includes matching values and metric FunctionName. Python validator rejects missing/wrong event fields before evidence/model/GitHub effects. |
| Orchestrator input/output | **Match** | Standard event input; output statuses `duplicate`/`created`; incident and branch IDs deterministic; handler passes Lambda request ID; failures are logged safely and re-raised. Offline full pipeline tests pass. |
| SSM name/type/value lifecycle | **Match** | Default `/aws-self-healing-agent/github-token`; `SecureString`, placeholder `INITIALIZE_MANUALLY`, `ignore_changes` on value; runtime retrieves with decryption; IAM exact parameter ARN. No secret read. |
| Bedrock mode/config | **Partial match** | Python supports mock/Bedrock and uses Converse. Terraform hardcodes deployed `MODEL_MODE=bedrock` with required placeholder ID. No approved model ID/profile/access/routing. |
| Runtime IAM action/resource scope | **Partial match** | Required actions exist and are scoped to own/demo log groups, exact SSM parameter and current-region model/profile ARNs. Actual account authorization is not verifiable offline; cross-region profile requirements depend on chosen profile. |
| Evidence package | **Match** | `EvidenceBundle(incident, logs, files)`, bounded logs and file content, redaction, allowlisted normalized paths, prompt separates policy from untrusted incident data. |
| Patch allowlist/effective scope | **Partial match (intentional distinction)** | Terraform/Python lists agree on defaults. Validator permits only `.tf` environment assignment edits, so `lambda/demo/handler.py` is readable evidence, not a patch destination. |
| GitHub repository/branch | **Match (code/config); live API not verifiable** | Owner/repo/base branch configurable; default base `main`; branch `agent/incident-lambda-env-<incident_id>`; contents read, branch/commit/PR only, no merge/deploy method. Token is fetched from SSM; no GitHub API called. |
| Lambda package | **Match locally; provider artifact not verifiable** | Source paths and handler agree; local ZIPs built from the same source directories and import successfully. `archive_file` itself was not executed in this audit shell. |

## 6. Terraform ↔ Python Compatibility

### 6.1 Lambda configuration

| Setting | Terraform | Python/package | Result |
|---|---|---|---|
| Function names | `local.demo_function_name`, `local.orchestrator_function_name` | Python defaults derive same project prefix; runtime receives explicit target names | Match. |
| Runtime/handler | `python3.12`, `handler.handler` for both | ZIP root contains `handler.py`; both handlers import from their ZIP root | Match locally. |
| Source/package path | `lambda/demo`, `lambda/orchestrator`, output under `terraform/.builds` | Local ZIPs were created at these output names with relative paths rooted at source dir | Source path match; archive provider output not verified. |
| Architecture | Not explicitly set in Terraform | No architecture-specific native extension/dependency found; provider/AWS default applies | Not explicitly pinned; no Python source incompatibility identified. Actual Lambda architecture is not deployed/verified. |
| Memory/timeout | Demo 128 MB / 10 s defaults; Orchestrator 256 MB / 60 s defaults | No Python config override; these are Lambda runtime resource limits | Match to plan defaults. |
| Environment | 15 Terraform variables | All 15 names referenced by Python env lookup/integer parsing; reserved region omitted; patch limit defaults to 2000 | Match, with deliberate defaults described above. |
| Dependencies | ZIP dirs contain no third-party packages | AWS imports use boto3/botocore lazily; other imports are standard library/local modules. `requirements-dev.txt` supplies local test dependencies. | No missing app dependency found. ZIP relies on the Python 3.12 Lambda runtime SDK; version is not pinned/bundled, so cloud runtime must be verified after separately approved deployment. |

### 6.2 CloudWatch and EventBridge

- Alarm: `AWS/Lambda` `Errors`, `Sum`, period 60 seconds, one evaluation period, threshold >=1, `FunctionName` dimension bound to demo Lambda. Two log groups have configured retention.
- Event rule matches `source=aws.cloudwatch`, `detail-type=CloudWatch Alarm State Change`, exact alarm name and `detail.state.value=ALARM`; target is orchestrator Lambda; invoke permission `source_arn` references this exact rule.
- Standard fixture contains all expected fields. Python additionally validates `detail.state.timestamp` or event `time`, plus nested FunctionName dimension; this validation happens before downstream work. The rule itself does not match FunctionName dimension; consumer-side strict validation is the second gate.
- Static comparison passes. No alarm transition, delivery, retry policy, DLQ, or AWS target permission was exercised live. Terraform plan was not run under this audit’s no-plan rule.

### 6.3 IAM permissions and scope

| Principal / action | Declared scope | Python/AWS need | Finding |
|---|---|---|---|
| Demo Lambda: `logs:CreateLogStream`, `logs:PutLogEvents` | Demo log-group ARN plus stream suffix | Emits runtime log records | Matches; no broad runtime action. |
| Orchestrator logs: same two actions | Orchestrator log-group ARN plus stream suffix | Emits structured logs | Matches. |
| Orchestrator `logs:FilterLogEvents` | Demo log-group ARN and stream suffix | Evidence client calls `filter_log_events` | Matches. |
| Orchestrator `ssm:GetParameter` | Computed exact parameter ARN | Token loader calls `get_parameter(WithDecryption=True)` | Matches for current default AWS-managed SSM key setup; custom KMS key is not configured. |
| Orchestrator `bedrock:InvokeModel` | Current-region foundation-model and inference-profile ARNs built from configured ID | Bedrock Converse client | Structurally matches direct regional route; selected ID and cross-region profile requirements unresolved. Do not broaden. |
| EventBridge Lambda invoke | Lambda resource permission with rule `source_arn` | EventBridge target invocation | Scoped correctly in source; not AWS-authorized/live-tested. |
| Lambda trust | `lambda.amazonaws.com` | Lambda assumes execution role | Matches. |

No excess runtime wildcard actions are declared in Terraform. No missing action was established from the statically observed clients. Deployer identity permissions are a separate operational policy and were not exercised. Cross-region Bedrock resource mismatch is conditional on owner’s future model choice. No IAM edit was made.

### 6.4 Bedrock

The runtime uses `bedrock-runtime` Converse, with configured `modelId`, zero temperature, bounded `maxTokens`, and bounded retries for transient errors; it extracts text content then strictly validates JSON. The Terraform variable accepts a nonempty string but does not prove model existence, access, Converse support, throughput, or ARN shape. Current IAM creates ARNs only in `var.aws_region`. Cross-region inference profiles may need destination-region foundation-model permissions. **Owner decision required; no model is selected or assumed.**

### 6.5 GitHub behavior

The token loader fetches the configured SSM parameter with decryption and rejects empty/placeholder values. GitHub client validates repository/token, redacts token in repr/errors, retries selected transient/network failures, reads contents, creates branches/commits and opens PRs. It has no merge/deploy method. The pipeline checks open PR before evidence/model, reuses existing branch and skips already-applied content. This is retry/idempotency support, not a serialization lock: concurrent invocations can race. Closed PR with retained branch behavior is not fully resolved. No GitHub call occurred.

## 7. Terraform Validation Results

| Command/result | Status | Source of evidence / caveat |
|---|---|---|
| `terraform init` | **PASS — user-reported** | User ran in `terraform/`; not rerun by this tool shell. Lock file records the installed versions below. |
| `terraform fmt -check -recursive` | **PASS — user-reported** | User ran in `terraform/`; no Terraform source changes since the merged commit. Not rerun in this shell. |
| `terraform validate` | **PASS — user-reported** | User ran in `terraform/`; not rerun in this shell. |
| Terraform version / provider versions | **Partially corroborated** | Terraform executable could not be resolved by the audit shell. `.terraform.lock.hcl` records provider constraints `~> 5.0`/`~> 2.4` and selected AWS 5.100.0/archive 2.8.1. User provided successful CLI results. |
| `terraform plan` | **Not run by instruction** | Explicitly prohibited for this audit; plan is not needed to classify the user-reported fmt/init/validate results. It would also evaluate AWS identity/partition data sources. No apply/destroy was run. |
| `.terraform.lock.hcl` tracking | **Untracked** | `git ls-files terraform/.terraform.lock.hcl` returned no path; `git status` showed it as untracked. Leave unchanged in this audit; review and normally commit the lock file through repository workflow. |
| `.terraform/` and Terraform state | **Ignored / no tracked state found** | `.gitignore` ignores `.terraform/`, `*.tfstate`, and `*.tfstate.*`; `git ls-files` found no tracked state file. No state content was accessed. |
| Generated local ZIPs | **Ignored** | Outputs under `terraform/.builds/`; `.gitignore` ignores that directory and `*.zip`. |

Terraform validation is classified **READY based on the user-run successful commands**, while recognizing they were not independently replayed in this shell. There is no blocker due to Terraform validation; the outstanding restriction is that no plan/cloud access was permitted.

## 8. Lambda Packaging Inspection

### Configuration and build

[`terraform/data.tf`](../../terraform/data.tf) points `archive_file` at `../lambda/demo` and `../lambda/orchestrator`, writes `terraform/.builds/demo_lambda.zip` and `orchestrator_lambda.zip`, and excludes `__pycache__` and `*.pyc`. The corresponding Lambda resources use `filename`/hash from these data sources and declare `handler.handler` / Python 3.12.

The actual local archives for this audit were created with Python `zipfile` from those source directories, using the same relative-root and exclusions, then imported in separate processes by adding each ZIP to `sys.path` and importing `handler.handler` without invoking the handler or any client.

| Package | Entries | Root handler | Import from ZIP | Excluded-content scan |
|---|---:|---|---|---|
| `terraform/.builds/demo_lambda.zip` | 1 | PASS (`handler.py`) | PASS | PASS: no tests, fixtures, cache, bytecode, `.env`, `.pem`, `.key`, or credential-named entry. |
| `terraform/.builds/orchestrator_lambda.zip` | 12 | PASS (`handler.py`) | PASS; all local modules resolved | PASS: same exclusions; only its application `.py` modules are present. |

The code has no third-party module that must be vendored beyond AWS SDK clients imported lazily (`boto3`/`botocore`), which the package relies on the managed Lambda Python runtime to supply. No native extension is present. This archive inspection validates local ZIP structure/import resolution on Python 3.12.10; it does **not** exercise Terraform’s `archive_file` provider output, prove the AWS managed runtime’s SDK version, or prove successful Lambda deployment/execution.

## 9. Offline Test Results

| Command | Result | Notes |
|---|---|---|
| Working directory | **Repository root** `D:\CODE\AWS\AWS Self-Healing` | Tests run through `.venv\Scripts\python.exe`. |
| `.venv\Scripts\python.exe --version` | **PASS** — Python 3.12.10 | Matches Lambda Python minor runtime. |
| `.venv\Scripts\python.exe -m pytest --version` | **PASS** — pytest 9.2.0 | `requirements-dev.txt` declares pytest. |
| `.venv\Scripts\python.exe -m pytest -q` | **PASS** — 110 passed, 0 failed, 0 skipped | 12 test modules; includes fake pipeline, config contract, security/validation tests. No external services called. |
| `.venv\Scripts\python.exe -m compileall -q lambda tests` | **PASS** | Current merged code and tests compile. |
| `.venv\Scripts\python.exe -m json.tool <fixture> > $null` for all three JSON fixtures | **PASS** | Alarm event, valid response, invalid response. |
| Static env/event consistency script | **PASS** | All 15 Terraform-supplied environment keys occur in Python config parsing; default fixture alarm/function names and EventBridge source/type/state match. This is a focused static cross-check, not an HCL parser/provider test. |
| Local ZIP creation and import | **PASS** | See §8. ZIPs are ignored local artifacts; no handler execution or API calls. |
| Terraform format/init/validate | **PASS — user-reported** | See §7; not replayed in the tool shell. |
| `git diff --check` | **PASS** | Both merge diffs checked; no source edits made. |

## 10. Security Findings

No finding below is a claim of a complete security certification. Unit tests and local scans do not prove cloud IAM authorization or eliminate unknown secret formats.

### SEC-01 — Bedrock model/routing unresolved

- **Severity:** High (release blocker for Bedrock-backed execution)
- **Status:** Open / owner decision required
- **Evidence:** Terraform sets `MODEL_MODE=bedrock`; `bedrock_model_id` is a required placeholder; IAM locals limit resource ARNs to current region. See [orchestrator Terraform](../../terraform/orchestrator_lambda.tf), [variables](../../terraform/variables.tf), [IAM](../../terraform/iam.tf), [model client](../../lambda/orchestrator/model_client.py).
- **Impact:** Runtime invocation may fail due to invalid/unenabled ID or insufficient destination-region IAM for an inference profile. “Amazon Ergo” text can misrepresent the actual implementation.
- **Recommended action:** Owner selects exact Converse-compatible model/profile and region/routing, confirms access, then both owners review the exact ARN matrix. Never wildcard or silently broaden IAM.
- **Proposed owner:** Project owner + Person 1 (IAM/config) + Person 2 (adapter contract).

### SEC-02 — Idempotency is not concurrent-delivery control

- **Severity:** Medium
- **Status:** Known limitation / accepted only for MVP constraints
- **Evidence:** [`handler.py`](../../lambda/orchestrator/handler.py) checks open PR/branch and current content; no persistent lock or transactional state exists. Fake tests prove sequential duplicate/retry behavior only.
- **Impact:** Two simultaneous deliveries can both pass the duplicate check and race on branch/commit/PR operations; closed-PR branch retention can cause API conflicts.
- **Recommended action:** Document as at-least-once/best-effort idempotency; decide whether concurrency control is required before production, and separately test closed-PR recovery if required. No state service added here.
- **Proposed owner:** Person 2 + project owner.

### SEC-03 — Redaction is heuristic

- **Severity:** Medium
- **Status:** Residual risk, mitigated but not eliminated
- **Evidence:** [`redaction.py`](../../lambda/orchestrator/redaction.py) covers common token/key/auth patterns; `logging_utils.py` filters sensitive keys; evidence/prompt paths bound inputs and tests use synthetic secrets.
- **Impact:** Novel encodings, custom secret formats or unanticipated data fields may not match patterns. Passing tests does not guarantee secret removal in all inputs.
- **Recommended action:** Continue data minimization, avoid collecting secrets, keep allowlists and synthetic regression fixtures; consider explicit sensitive-file/content policy if scope changes.
- **Proposed owner:** Person 2 / security reviewer.

### SEC-04 — Provider lock file is not tracked

- **Severity:** Low (supply-chain/reproducibility)
- **Status:** Open repository hygiene item
- **Evidence:** `terraform/.terraform.lock.hcl` is untracked and contains AWS 5.100.0/archive 2.8.1 selections and checksums; `.gitignore` does not ignore it. `.terraform/` and state are ignored.
- **Impact:** Other checkouts may select different compatible provider patch releases and do not receive the reviewed checksums from this workspace.
- **Recommended action:** Review and add the generated lock file in normal repository review; do not delete or hand-edit it. Continue excluding `.terraform/` and state.
- **Proposed owner:** Person 1 / repository maintainer.

### SEC-05 — Read allowlist is wider than patch capability

- **Severity:** Low
- **Status:** Intentional; document distinction
- **Evidence:** Default allowlist includes `lambda/demo/handler.py`; [`patch_validation.py`](../../lambda/orchestrator/patch_validation.py) rejects non-`.tf` targets and limits accepted text to environment assignments.
- **Impact:** Operators may assume the model can patch the Python file when it is evidence-only. Accidental expansion would change the security boundary.
- **Recommended action:** Keep read-vs-write scope explicit; require cross-owner security approval and new negative tests before any expansion.
- **Proposed owner:** Person 2 + Person 1.

### SEC-06 — Potential secret pattern scan

- **Severity:** Informational / no exposure confirmed
- **Status:** Scan completed
- **Evidence:** Heuristic scan emitted only path/line numbers; all candidate token/key/private-key patterns were in synthetic `tests/` redaction/security fixtures. No candidate pattern was reported in app source, Terraform or docs. Values were not printed.
- **Impact:** Synthetic matches are expected. Pattern scanning cannot prove absence of all credentials.
- **Recommended action:** Maintain secret-safe fixtures and run approved secret scanning in CI; do not inspect or print real secret values.
- **Proposed owner:** Repository maintainer / security reviewer.

### Other reviewed controls

- **IAM:** Runtime policy contains scoped actions/resources; no broad wildcard runtime action found. Actual IAM authorization is not verified. EventBridge invoke is rule-ARN-scoped.
- **SSM/state:** only placeholder is declared in Terraform; code gets the value at runtime; state paths are ignored. No state contents or secret values were read.
- **Prompt/schema/patch:** untrusted incident data is delimited; structured response must have exact fields and `requires_human_approval=true`; patch validation rejects path traversal, non-`.tf`, out-of-block changes, unsafe constructs, duplicates and secret patterns. Human PR review remains required.
- **Dependencies:** no third-party runtime package beyond managed-runtime AWS SDK imports was identified. ZIP relies on AWS’s Python runtime SDK version; no lock/pin for that managed dependency exists. No dependency vulnerability scanner was run.

## 11. Documentation Drift

| Document | Drift | Recommendation (no edit made) |
|---|---|---|
| [`README.md`](../../README.md) | Repository tree/comment still says 9 pytest modules; there are 12. | Update count and describe test evidence with command/version/date. |
| [`summary.md`](../../summary.md) | Several passages say 9 files/modules; test status says offline logic is verified without a reproducible result. This audit now provides a current 110/110 result, but the static count remains wrong and the historical wording has no run metadata. | Correct count to 12; distinguish current offline verification from unverified AWS/Bedrock/GitHub behavior. |
| [`detailed-project-plan.md`](../../detailed-project-plan.md) | Multiple “Amazon Ergo” references imply a model/integration that is not implemented or confirmed. | Coordinate owner/Person 1/2 decision; replace with generic Bedrock Converse wording or approved product terminology only after agreement. |
| [`workshop/testing.md`](../../workshop/testing.md) | Lists 12 test files and fake pipeline; generally reflects current structure. Its no-live-API statement is accurate. | Preserve; update after future tests or runtime changes. |
| [`workshop/prerequisites.md`](../../workshop/prerequisites.md), [`docs/security.md`](../security.md) | Deployer and runtime roles are distinguished; account-specific IAM limits are acknowledged. | Actual deployer policy still needs account administrator review; no AWS permissions tested. |
| [`workshop/deployment.md`](../../workshop/deployment.md), [`workshop/cleanup.md`](../../workshop/cleanup.md), [`docs/cost-estimation.md`](../cost-estimation.md) | Describe placeholder SSM token, budget guidance, no automatic deployment, destroy and separate PAT revocation. Costs are estimates, not measured. | Keep model/owner gates and make no claim of cloud verification until evidenced. |
| Architecture/workshop diagrams and evidence checklist | Source shows no merge/deploy operation; evidence checklist describes human review. | Verify the diagram continues to show PR → human review only and no automatic merge/deploy path when docs are next edited. |
| Implementation plans | Their audit snapshot sections still mention Terraform missing, pytest missing, no pipeline test and stale test counts; those were true at plan creation but are stale after merge/current checks. | Treat plans as historical snapshots; this report is the current audit record. Update plans only through coordinated maintenance. |

## 12. Blockers and Decisions Requiring Owner Approval

1. **Bedrock:** choose/confirm the exact Converse-compatible model/profile, deployment region, routing type and exact IAM resource ARN(s). This remains the primary blocker for Bedrock-backed testing/deployment; no choice was made here.
2. **Contract sign-off:** record acceptance by both owners for deployed `MODEL_MODE=bedrock`, environment/event contract, effective Terraform-only patch scope and SSM bootstrap. Existing source is aligned, but written joint confirmation is not found in repository.
3. **Live deployment prerequisites:** explicit AWS account/region authorization, cost/budget decision, GitHub repository/base branch and least-privilege PAT, manual SSM bootstrap. Not authorized or tested by this audit.
4. **Repository hygiene:** review/add `terraform/.terraform.lock.hcl` through normal change review; current file remains untracked and untouched.
5. **Terraform plan/cloud path:** no `terraform plan` run because specifically prohibited. A future plan may make AWS identity/partition read calls; require explicit authorization and non-secret values. Never treat init/validate as proof of deployability or AWS IAM access.
6. **No current Python/offline blocker:** 110 tests pass and the local packages import. The Terraform CLI is not resolvable in this tool shell despite the owner’s reported successful commands; this is recorded as a provenance caveat, not as a blocker to the reported validation result.

## 13. Recommended Implementation Roadmap

| Order | Priority | Next work | Dependency / completion gate | Proposed owner |
|---|---|---|---|---|
| 1 | **P0** | Confirm shared contract and resolve Bedrock product/profile/region/IAM decision without wildcard permissions. | Before model-backed config, cross-contract changes, or live deployment. | Project owner + Person 1 + Person 2 |
| 2 | **P1** | Review and track `.terraform.lock.hcl`; preserve `.terraform/`, state and `.builds/` ignores. | Normal repository review; verify provider constraints/selected versions; do not edit manually. | Person 1 / maintainer |
| 3 | **P1** | Record successful `init`, `fmt -check -recursive`, `validate` results with Terraform version/provider versions in durable CI or release evidence. | User has already reported PASS; command needs a shell where Terraform resolves if independently reproduced. Do not rerun init absent provider/backend changes. | Person 1 |
| 4 | **P1** | After explicit authorization only, run a non-applying Terraform plan and inspect resource graph, environment, IAM, alarm/target/permission, replacements and provider-produced package output. | Depends on 1–3. Plan is excluded from this audit; no apply/destroy. | Person 1 + owner |
| 5 | **P1** | Update README/summary test counts and current test evidence; coordinate generic Bedrock/“Amazon Ergo” wording and diagrams. | Owner decision for model wording; preserve no-live-claim and human-review boundary. | Person 1 + Person 2 |
| 6 | **P2** | Decide whether to consolidate duplicate pipeline tests and document/test closed-PR retained-branch recovery; explicitly accept or scope concurrency mitigation. | Keep existing offline suite green; no new persistence/architecture without approval. | Person 2 + owner |
| 7 | **Separate authorization** | Run isolated AWS/Bedrock/GitHub E2E, capture sanitized evidence and later clean up/revoke PAT. | Only after explicit owner approval, model selection, budget and credentials; manual review remains final gate. | Owner / human operator |

## Readiness Assessment

| Hạng mục | Trạng thái | Căn cứ |
|---|---|---|
| Python offline testing | **READY** | 110 passed, 0 failed, 0 skipped on Python 3.12.10 / pytest 9.2.0. |
| Terraform validation | **READY (user-reported)** | `init`, `fmt -check -recursive`, `validate` reported PASS; provider selections corroborated by lock. Not replayed in current tool shell. |
| Lambda packaging | **READY for local package inspection** | Real local ZIPs built and handlers import from ZIP root; archive-provider output and AWS deployment not verified. |
| Offline integration testing | **READY** | Fake pipeline tests pass and static contract check passes; no live API calls required. |
| AWS deployment readiness | **NOT READY** | Bedrock choice/authorization unresolved; no plan/resource deployment/live permission or event delivery evidence; owner approval prerequisites remain. |
| Bedrock-backed testing | **NOT READY** | No approved exact model/profile/access/routing. |

## Conclusion

1. **Offline integration testing? Yes.** The mock/fake path and current regression suite pass.
2. **Blockers before AWS deployment?** Confirm model/routing and IAM, contract sign-off, live AWS/GitHub prerequisites, cost gate, and an authorized non-applying plan review; no deployment was performed or approved by this audit.
3. **Owner decision?** Exact Bedrock model/profile, region and inference route/IAM ARN scope; approval for any live AWS/GitHub use and budget.
4. **Next task?** Resolve and record the P0 contract/model decision first, then review/track the lock file and preserve the already reported Terraform validation evidence. This prevents speculative IAM/config changes and makes the later plan meaningful.

Static checks, local ZIP inspection, Terraform validation and AWS runtime verification are distinct evidence levels. A PASS at one level does not establish the next.
