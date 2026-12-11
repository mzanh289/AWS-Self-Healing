# Testing and Verification — AWS Self-Healing

**Verification boundary:** Offline tests use local fixtures, fake clients and mock responses; they do not invoke AWS, Amazon Bedrock or GitHub. AWS integration below is a future procedure and must only be followed after separate deployment/test authorization. All live results are currently **NOT VERIFIED**.

## 1. Current offline test suite

The repository currently contains **19 pytest modules**, including the static workshop-site contract. Run with the project virtual environment on Windows:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
```

`-p no:cacheprovider` prevents `.pytest_cache` changes; setting `PYTHONDONTWRITEBYTECODE` prevents bytecode writes. Remove those options only when you deliberately want local caches.

| Module | Coverage summary | Evidence type |
|---|---|---|
| `test_config_contract.py` | Configuration defaults, environment keys and limits | Offline unit |
| `test_coordination.py` | Conditional DynamoDB lease adapter behavior, contention/expiry/stale ownership | In-memory DynamoDB fake |
| `test_current_documentation_contract.py` | Counts/resources/state and cleanup documentation consistency | Local repository text checks |
| `test_bootstrap_state_contract.py` | Terraform version compatibility, reserved state-bucket names, backendless/protected roots | Static HCL contract checks |
| `test_demo_handler.py` | Demo success and intentional missing-variable failure | Unit |
| `test_event_validation.py` | Accepted/rejected alarm event shapes | Unit/fixtures |
| `test_gate2_regressions.py` | Security and parsing regression cases | Offline unit |
| `test_github_payload.py` | GitHub requests, response handling and failure cases | Fake HTTP/GitHub |
| `test_incident_context.py` | Incident identity and branch/correlation context | Unit |
| `test_infrastructure_contract.py` | Terraform/Python environment and IAM/resource contract checks | Static text checks |
| `test_log_parsing.py` | Bounded log selection and exception parsing | Unit/fixtures |
| `test_model_response_validation.py` | Strict response schema/size validation | Unit/fixtures |
| `test_patch_validation.py` | Allowlist, literal Terraform env assignment, path and unsafe patch rejection | Unit |
| `test_pipeline.py` | Orchestration flow and injected failure handling | Fake service clients |
| `test_pr_lifecycle_recovery.py` | PR lifecycle, ambiguous/partial write scenarios | Stateful GitHub fake |
| `test_prompt_builder.py` | Prompt boundary and size behavior | Unit |
| `test_redaction.py` | Known credential-pattern redaction and residual checks | Unit |
| `test_workshop_site.py` | Generated site: 15 bilingual lessons, navigation, links and non-live labels | Static HTML contract |

The Phase J verification run is recorded in `docs/reports/phase-j-completion-report.md`; the earlier Phase H result of **210 passed** across 17 modules is historical only. Counts change when tests are added; record the actual collected/pass/fail/skip count from each current run. A passing suite proves behavior against local fakes/static contracts only, not deployed DynamoDB, EventBridge delivery retries, Lambda asynchronous retries/failure-destination delivery, GitHub API consistency, Bedrock model behavior or Lambda runtime compatibility.

## 2. Additional offline checks

Safe checks from the project root, with no remote backend initialization or AWS calls:

```powershell
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
```

The bootstrap root has no AWS resources applied by these checks; do not run `init`, `plan` or `apply` unless the backend/bootstrap approval gates in [the state design](../docs/planning/terraform-state-backend.md) have been satisfied. `validate` for an uninitialized separate root may require an explicitly offline/backend-disabled init; do not improvise an init command against an unreviewed backend.

Python compile and fixture syntax can be checked locally after changes:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m compileall -q lambda tests
.\.venv\Scripts\python.exe -m json.tool fixtures/alarm_event.json > $null
.\.venv\Scripts\python.exe -m json.tool fixtures/model_response_valid.json > $null
.\.venv\Scripts\python.exe -m json.tool fixtures/model_response_invalid.json > $null
```

Compilation can still write bytecode depending on interpreter behavior; keep `PYTHONDONTWRITEBYTECODE` set and confirm worktree status if preservation is required. Do not inspect or overwrite pre-existing `.builds` ZIPs without reviewing their provenance. Package verification is offline but distinct from Lambda runtime verification.

## 3. Behavior matrix — current evidence level

| Scenario | Current check | What it proves | What remains NOT VERIFIED |
|---|---|---|---|
| Demo failure | Local handler test and static Lambda config | Intended `REQUIRED_BUCKET`/`REQUIRED_BUKET` mismatch is represented | AWS invocation, metric publication and alarm transition |
| Event routing | Event fixture/handler contract/static EventBridge HCL | Expected event shape and filter are consistent in code | Actual alarm event, EventBridge permission, delivery/retry/DLQ behavior |
| Coordination | DynamoDB adapter fake tests; deterministic lease-contention test expects `LeaseBusyError` | Conditional request logic and exception propagation in local code | Live DynamoDB consistency, IAM, clock skew, throughput, Lambda async retry and destination delivery |
| Evidence | Fake Logs/GitHub clients | Bounded collection and known-pattern redaction path | Actual log availability, sensitive data classes and external API behavior |
| Bedrock | Mock and Converse fake | Adapter request/output parsing and retry policy | Account entitlement, model/Region/quota, model output, data governance, cost/latency |
| Patch safety | Schema/patch validator tests | Tested payloads and disallowed patch examples fail closed | Full HCL semantics and human-review effectiveness |
| GitHub branch/commit/PR | Fake API tests, including simulated ambiguous outcomes | Recovery behavior against the scripted fake | Real API consistency, permissions, rate limits, repository branch protection |
| Service recovery | No agent auto-merge/apply/deploy path | Agent stops at a reviewable PR | Application recovery after human merge/deploy and health-check verification |
| Async failure handling | Static Terraform contracts, alarm/resource separation tests, and local top-level lease-contention propagation test | Lambda async retry/age config, separate SQS failure destination, scoped send permission, service-side delivery-failure alarms and exception propagation are declared | Actual retry timing/count, AWS metric dimensions/publication, destination delivery/IAM and manual recovery are `NOT VERIFIED`; see [failure runbooks](../docs/runbooks/failure-recovery-runbooks.md) |
| Cleanup | Documentation/static lifecycle check | Protected table and both SQS failure-queue guards are declared | AWS teardown, data retention and billing |

The design does not provide cross-service exactly-once processing. DynamoDB leases serialize the same incident only within lease assumptions; DynamoDB and GitHub do not share a transaction, and residual GitHub lifecycle/API races remain.

## 4. Live integration matrix (future, approval required)

Use only an isolated test repository and explicitly approved test alarm/account/Region. Each row needs a timestamped, sanitized observation before marking `LIVE VERIFIED`.

| ID | Action | Expected observation | Required evidence | Status now |
|---|---|---|---|---|
| L1 | Confirm account/Region, Lambda config and package | Correct approved account and Python runtime/handler | Sanitized identity/config output and reviewed package hash | `NOT VERIFIED` |
| L2 | Invoke Demo Lambda once | Intentional `KeyError` in Demo logs; invocation reports error | Sanitized invoke result and timestamp | `NOT VERIFIED` |
| L3 | Observe metric/alarm transition | Demo alarm reaches `ALARM` | CloudWatch alarm state/history | `NOT VERIFIED` |
| L4 | Observe EventBridge routing | Filtered event invokes Orchestrator; delivery failure observable in DLQ if deliberately tested | Rule/target and correlated Orchestrator logs | `NOT VERIFIED` |
| L5 | Observe coordination | Contending invocation fails with `LeaseBusyError`, allowing Lambda asynchronous retry policy to retry; pending marker persists through ambiguous outcome | Approved sanitized invocation attempt and table metadata/item status, no secret values | `NOT VERIFIED` |
| L6 | Observe log/GitHub evidence | Bounded inputs; only allowlisted repository files; no raw prompt or token in logs | Sanitized structured stages and approved GitHub test repository | `NOT VERIFIED` |
| L7 | Observe model call | Exact approved model/Region responds within budget; response validates | Model ID/status/latency/token metadata, no prompt or credentials | `NOT VERIFIED` |
| L8 | Observe generated PR | Expected branch/diff/PR, human review required, no merge/deploy | GitHub PR URL/state/diff with repository owner approval | `NOT VERIFIED` |
| L9 | Verify post-remediation health | Only after separately approved human merge/deploy, application health metrics return to expected state | Change record plus independent health check | `NOT VERIFIED` |
| L10 | Exercise failure/retry/destinations and recovery | Separate EventBridge target-delivery DLQ and Lambda async failure destination behave as configured; manual inspection/reconciliation; no blind replay | Incident record, per-queue message evidence and approved runbook execution | `NOT VERIFIED` |

## 5. Safety conditions

- Never run a failure test against production or a customer alarm without explicit authorization.
- A controlled Demo invoke creates a real failure, CloudWatch activity, EventBridge delivery, model usage and potentially a GitHub PR; treat it as a change, not a harmless read.
- Never print token/secret, SSM parameter value, raw prompt, raw model response, Terraform state or unredacted logs as evidence.
- Do not delete a lease, `pr_create_pending` marker, table or DLQ message to make a test pass. Inspect status and follow the approved manual recovery process.
- Do not merge a generated PR or run an apply/deploy as part of the test unless those are separately approved; the MVP itself has no such action.
- On any unexpected PR/resource/cost, stop the test trigger, preserve evidence and contact the named owner.
