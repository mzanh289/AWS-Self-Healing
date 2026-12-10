# AWS Self-Healing — Post-R2 Independent Audit

**Audit date:** 2026-12-10  
**Mode:** Read-only source, tests, documentation, and offline validation. No production credentials, secrets, state, or live-service access used.

## A. Executive Summary

R2 introduced useful hardening, but the independent audit does **not** find enough evidence to call R2 closed.

- **R2-1: PARTIAL.** Sequential duplicate handling and best-effort GitHub 422 recovery are present. There is no atomic concurrency control; the tests do not run overlapping handlers or simulate a server applying a write and then timing out. Additional edge cases include accepting any extant branch after a 422, and closed-PR protection being preflight-only.
- **R2-2: PARTIAL.** Evidence is redacted in the collection path and again in prompt construction; system/user prompt roles are separated; output schema and patch checks are independent. But synthetic probes demonstrate unredacted database/token formats, and the patch validator accepts Terraform interpolation that can resolve to a secret. Prompt delimiters are defense-in-depth, not an enforcement boundary.
- **R1:** remains open. R1-1 maintainer review and R1-5 owner disposition are pending. In addition, R1-3’s archived ZIP verification predates R2 source changes, so it does not prove the current Orchestrator source package after R2.
- **AWS deployment readiness: NOT READY.** No live AWS/Bedrock/GitHub, effective IAM, Lambda runtime, cost, or end-to-end integration check was performed or authorized.

**Verdict:** Continue offline remediation and owner disposition. Before R2 closure, resolve the patch-interpolation security boundary, decide whether to add more complete redaction or explicitly bound/accept it, and strengthen the R2-1 recovery tests. Do not proceed to deployment preparation until the separate R1/deployment gates are met.

## B. Audit Scope and Evidence

### Baseline

- **Branch:** `main`
- **HEAD:** `d878dbc9dcea9106016c9ff6f25c7e6a241625b5`
- **Working tree:** pre-existing modified and untracked R1/R2 files were present. They were preserved; no source, test, or existing documentation file was changed during this audit. The only new file is this audit report.
- **No commit/push/branch/PR, AWS/GitHub/Bedrock API, credentials, production state, Terraform plan/apply/destroy, or infrastructure deployment.**

### Components reviewed

R2 reports; R1 closure/risk/owner-review reports; remediation plan; shared integration contract; security and troubleshooting guides; Orchestrator incident/handler/evidence/redaction/prompt/model/response/patch/logging/GitHub client modules; Terraform IAM, Lambda environment, packaging and input configuration; fixtures and relevant tests.

### Checks run

| Check | Command / method | Result |
|---|---|---|
| Full Python suite | `& .\.venv\Scripts\python.exe -m pytest` | **130 passed** |
| Cross-component/security-focused selection | `& .\.venv\Scripts\python.exe -m pytest tests/test_infrastructure_contract.py tests/test_model_response_validation.py tests/test_event_validation.py tests/test_patch_validation.py tests/test_config_contract.py tests/test_redaction.py tests/test_prompt_builder.py` | **88 passed** |
| Compilation | `& .\.venv\Scripts\python.exe -m compileall -q lambda tests` | PASS |
| JSON fixtures | `json.loads` on `fixtures/*.json` | **3 parsed** |
| Terraform format | `terraform -chdir=terraform fmt -check -recursive` | PASS |
| Terraform init | `terraform -chdir=terraform init -backend=false -lockfile=readonly` | PASS; reused locked AWS `5.100.0` and Archive `2.8.1` providers |
| Terraform validation | `terraform -chdir=terraform validate` | PASS |
| Whitespace | `git diff --check` | PASS; Git emitted line-ending conversion warnings only |
| Synthetic offline probes | Python probes for timestamp identity, redaction misses, and Terraform interpolation patch | Confirmed findings F-01, F-02, and F-06 below |

Terraform `plan`, `apply`, and `destroy` were not run.

## C. R2-1 Findings — Idempotency, Concurrency, Recovery

### Guarantees actually present

- **Sequential state-based idempotency:** incident ID is derived from alarm name and state timestamp; a stable incident maps to a deterministic branch. An existing open PR is returned before evidence/model; an existing branch is reused and identical target content is skipped (`incident.py:147-172`; `handler.py:97-107,183-205`).
- **Best-effort conflict recovery:** branch create 422 triggers a branch-existence GET; PR create 422 triggers an open-PR GET (`github_client.py:351-367,392-417`). This is read-after-conflict, not atomic coordination.
- **Write retry policy:** `_request_json` retries only GETs. POST/PUT errors are returned without an automatic replay (`github_client.py:228-270`). This reduces duplicate writes but makes recovery dependent on a later delivery/retry.
- **Closed PR:** a matching closed PR found during initial preflight returns `closed_pr` before evidence/model/write (`handler.py:97-121`; `github_client.py:315-335`). GitHub reports merged PRs as closed too; this code does not distinguish `merged_at` from an unmerged close.

### Concurrency and side-effect analysis

The order is: initial open-PR lookup → closed-PR lookup → evidence/model/patch → branch exists/create → branch-content GETs → per-file PUT commit(s) → second open-PR lookup → PR POST. There is no durable idempotency record, lock, conditional transaction, or atomic compare-and-set spanning these calls. Two invocations can both pass both preflight checks and run the model. Branch-create 422 reconciliation may let both proceed, but concurrent per-file writes can produce stale-SHA conflicts; concurrent PR creation relies on GitHub’s conflict response and a subsequent read. Thus:

- **Sequential idempotency:** demonstrated for repeats with existing PR/branch state.
- **Best-effort conflict recovery:** implemented for specific 422 responses.
- **Atomic concurrency protection:** absent.
- **Exactly-once processing:** not provided and must not be claimed.

A matching open PR with a deleted/invalid head branch is returned as `duplicate` before branch validation, so the handler may report completion while that PR is not actionable. A closed/merged PR may also change state after initial preflight; there is no second closed/merged lookup immediately before the final PR create.

### Failure/recovery matrix

| Failure point | Current behavior / recovery | Evidence level |
|---|---|---|
| Before branch creation | Error is re-raised; later event can restart. | Failure injection tests, but simulated before side effect. |
| After branch creation, before commit | Later event reuses deterministic branch and retries patch. | Sequential branch reuse; no injected after-create timeout. |
| Commit PUT succeeds remotely but client times out | First invocation errors. A later run should read branch content and skip an already-applied identical patch. | Inferred from `handler.py:193-205`; no server-applied-then-timeout test. |
| Multi-file commit partly succeeds | Earlier file PUTs may persist; later run checks each file’s content and may continue. | Inferred; no partial remote PUT failure test. |
| PR POST succeeds remotely but client times out/receives 5xx | No POST replay in that invocation. A later delivery should find the open PR at initial preflight and return `duplicate`. | Inferred; no apply-then-timeout/retry end-to-end test. |
| PR closes/merges after preflight | Later open check may be empty, then code attempts PR POST; no final closed-state check. | Source-order finding; no race test. |
| Event retried much later with identical timestamp string | Same deterministic incident key; PR/closed PR lookup prevents new work if state remains queryable. | Derived from implementation; no long-delay integration test. |

### R2-1 conclusion: **PARTIAL**

The basic sequential behavior and specific scripted conflict reads exist, but the R2 title/claims include concurrency and recovery that have not been demonstrated under concurrent handler execution or ambiguous write outcomes. There is no race-free guarantee. Owner disposition for concurrent-delivery risk remains pending.

## D. R2-2 Findings — Evidence, Redaction, Prompt and Patch

### Evidence path

`run_pipeline` validates the event before downstream work, calls `collect_evidence`, then passes its `EvidenceBundle` to `build_structured_prompt`, then `model_client.invoke` (`handler.py:62-75,123-157`). CloudWatch event messages are redacted per subline before bounding/summary extraction (`evidence.py:79-177`); allowlisted source text is redacted before size truncation (`evidence.py:269-319`). Prompt assembly redacts again and escapes `<`/`>` in metadata/log/file contents before placing them inside untrusted delimiters (`prompt.py:78-110`). Bedrock receives separate system and user messages (`model_client.py:171-195`). No raw evidence bypass was found in the normal pipeline. Structured logs omit prompt/raw response fields and recursively redact strings (`logging_utils.py:22-62`; `handler.py:135-180`).

This is good defense-in-depth, but redaction is finite and not a proof that every secret is removed. Tests cover individual redaction and prompt-builder paths; no single integration assertion inspects the exact Bedrock call payload after adversarial evidence traverses the whole collector-to-model path.

### F-01 — HIGH: Terraform interpolation can bypass literal-value patch boundary

- **Evidence:** `patch_validation.py:15-17,217-225` accepts uppercase environment assignment lines with quoted values and checks known secret patterns/forbidden words, but does not reject Terraform interpolation syntax.
- **Reproduction:** an offline probe changed an otherwise valid `new_text` to `REQUIRED_BUCKET = "${var.secret}"`; `validate_and_apply_patches` accepted it.
- **Impact:** after a human accepts/merges/applies such a PR, a Terraform variable can populate a Lambda environment value. If that variable is sensitive, this can propagate secret material into Lambda configuration/state and escape the intended literal environment-assignment-only boundary. There is no automatic apply, but the patch validator itself does not enforce the stated boundary.
- **Remediation:** restrict replacement values to approved literal syntax and reject Terraform interpolation/template expressions (including alternate interpolation forms); add negative tests for `var`, `local`, and encoded/nested expressions. Offline-fixable.

### F-02 — HIGH: Concrete secret formats pass through redaction unchanged

- **Evidence:** `redaction.py:12-38,41-77` recognizes a finite set of token prefixes and key names. The redactor has no general database connection-string rule; the key list lacks common names such as `client_secret`, `DB_PASSWORD`, and `AWS_SESSION_TOKEN`; bearer matching requires an `Authorization:` header (`redaction.py:18-37`).
- **Reproduction:** offline synthetic probes confirmed `redact_text` leaves `Bearer opaque-token-12345`, `DB_PASSWORD=DemoSecret123!`, `client_secret=plain-secret`, `AWS_SESSION_TOKEN=...`, and `DATABASE_URL=postgresql://alice:DemoPass!23@db.internal:5432/app` unchanged; `contains_secret` returns false for these examples.
- **Impact:** if such values occur in an allowlisted source file or log, they are eligible to reach the model and may also appear in the generated PR body. The path is bounded but not safe against these known formats.
- **Remediation:** either add carefully scoped patterns with false-positive tests or enforce stronger source/evidence minimization and explicit data-sensitivity controls. Add tests at collector/prompt boundary, not only direct regex tests. Offline-fixable; security owner still must decide what evidence may be sent to a model.

Other coverage limits include fragmented/encoded values, multiline YAML/PEM patterns, unsupported provider token formats, and arbitrary novel secrets. Existing tests establish only the listed formats (`tests/test_redaction.py:18-121`), not comprehensive coverage.

### Prompt injection and output safety

The system prompt explicitly says to ignore instructions in evidence; dynamic data is delimited and literal angle brackets are escaped (`prompt.py:23-52,78-110`). This blocks the tested literal `</untrusted_incident_data>` marker from closing the wrapper. It does not prevent the model from following natural-language instructions inside the wrapper, Unicode lookalike delimiters, or nested/obfuscated instructions; model behavior was not evaluated live.

The response validator enforces exact seven top-level keys, types, non-empty fields, risk enum, and `requires_human_approval=true` (`response_validation.py:77-188`). It does not cap per-field lengths/list counts. Patch validation independently checks path, `.tf`, unique exact match, environment block, forbidden constructs, known secrets, and aggregate patch chars (`patch_validation.py:45-60,159-265`).

### F-03 — MEDIUM: Model-generated PR markdown is not escaped

- **Evidence:** `github_client.py:114-160` interpolates model-controlled incident summary, root cause, evidence, reasons and test-plan strings into Markdown, then applies secret redaction but no Markdown/link escaping.
- **Scenario/impact:** prompt injection or model error can put deceptive links, headings, mentions, or formatting into the PR body. GitHub sanitizes active HTML, but rendered links/mentions can mislead or distract human reviewers. Human approval limits impact but does not remove the phishing/social-engineering surface.
- **Remediation:** escape or render model fields as inert text/code blocks; add tests for Markdown links, mentions, HTML-like input, and newline/heading injection. Offline-fixable.

Prompt size is bounded in **characters**, not model tokens (`prompt.py:115-140`); Unicode-heavy input can consume a different token budget. Output token count is configured on Bedrock, but validator fields are otherwise unbounded (`model_client.py:182-194`, `response_validation.py:105-168`). Treat as resilience/cost hardening, not a demonstrated authorization bypass.

### R2-2 conclusion: **PARTIAL**

The normal evidence-to-model path applies redaction and prompt framing, but F-01 demonstrates that patch security does not enforce the literal-only scope; F-02 demonstrates known credential formats left unredacted. Prompt framing and pattern coverage do not establish resistance to adversarial input or comprehensive secret prevention.

## E. Cross-Component Findings

- **Static contracts mostly align:** Terraform injects the Python-consumed environment names; static environment tests exist. Terraform IAM scopes Logs to the project groups, SSM `GetParameter` to the configured parameter ARN, and Bedrock `InvokeModel` to selected direct model ARNs (`terraform/iam.tf:33-80`; `terraform/orchestrator_lambda.tf:14-32`). These are code/config checks only, not rendered or effective AWS policy verification.
- **Timeout/retry remains an end-to-end uncertainty:** Bedrock adapter has 3s connect/20s read, app-level retry and botocore retries disabled (`model_client.py:131-169`). GitHub has per-call 10s timeout and bounded GET retries (`github_client.py:166-190,228-270`); Logs/SSM have their own settings. No end-to-end maximum or live timing is established. The R1 risk register correctly retains this limitation.
- **Incident timestamp identity is raw-string-sensitive:** `derive_incident_id` hashes the raw trimmed timestamp string even when it parses to a UTC instant (`incident.py:147-163`). Offline probe showed `2026-12-10T12:00:00Z` and `2026-12-10T12:00:00+00:00` produce different incident IDs despite representing the same instant. AWS-generated events are normally canonical, but valid equivalent representations can evade deduplication.
- **Malformed non-empty timestamp inconsistency:** validation accepts any non-empty timestamp string (`incident.py:126-132`). If it is unparsable, incident construction retains it (`incident.py:187-205`) while log-window calculation falls back to current time (`evidence.py:180-196`), so retries can use a moving evidence window for a stable hash.
- **Error/logging:** no routine logging of prompts or full evidence was found. GitHub/model exceptions are wrapped with sanitized user-facing messages, but actual live SDK/runtime traceback behavior was not tested.
- **Documentation mismatch:** shared contract §B matrix row for Orchestrator result still says only `created`/`duplicate` (`shared-integration-contract.md:32`), while §C lists `closed_pr` (`:95`). The R1 owner-review package still contains stale pre-R2 statements in several risk rows (e.g. token gate at `r1-owner-review-package.md:103`, package gate at `:139`, and closed-PR implementation claim at `:155`) despite its later Section 6 authorization/update. This makes that package internally contradictory.

## F. Test Quality

### Strengths

- Full offline test suite passes and includes duplicate-open-PR short-circuit, branch reuse/content comparison, closed-PR short-circuit, HTTP 422 scripted read-after-conflict, non-retry of a 503 POST, schema errors, path traversal, forbidden patch text, explicit secrets, prompt delimiter escaping, and failure injection before later stages.
- Assertions verify no evidence/model/write calls in sequential duplicate and closed-PR cases (`tests/test_pipeline.py:261-317`), and patch validation rejects explicit disallowed paths/commands (`tests/test_patch_validation.py:97-179`).

### Gaps / weak evidence

- **No true concurrency test:** fake clients are in-memory and invoked sequentially. The two 422 tests script a single request followed by a read; they do not run two handlers concurrently or demonstrate serialization (`tests/test_github_payload.py:284-321`).
- **No applied-side-effect-then-error test:** the POST 503 test verifies only one attempt (`:324-331`). Pipeline fake failures occur before the fake branch/commit/PR mutation (`tests/test_pipeline.py:82-85,117-157,380-429`). No timeout-after-success or retry-after-timeout test proves actual recovery.
- **No stale/unrelated branch test:** branch 422 path treats existence as sufficient and does not verify branch SHA/base/content provenance (`github_client.py:351-367`).
- **No merged-PR/race-transition test:** closed PR test is a sequential unmerged case only; no merged flag or close-between-preflight-and-create behavior (`tests/test_pipeline.py:294-317`).
- **Security negative tests are pattern-specific:** no database DSN, standalone bearer, `client_secret`, `AWS_SESSION_TOKEN`, `DB_PASSWORD`, or Terraform interpolation tests. Delimiter test is ASCII literal only.
- **No exact pipeline-to-model redaction assertion:** component tests prove collector and prompt functions redact separately, but no test inspects the final fake Bedrock `converse` payload for multiple adversarial evidence types end-to-end.
- No real GitHub/network behavior is exercised; that is correct for the offline gate but means live semantics remain unverified.

## G. Findings Register

| ID | Severity | Component | Evidence / root cause | Impact and recommended action | Offline or live? |
|---|---|---|---|---|---|
| F-01 | **HIGH** | Patch validator | `patch_validation.py:15-17,217-225`; `${var.secret}` patch accepted by direct offline validator probe. Literal value scope is not enforced. | Reject Terraform interpolation/template expressions and add negative tests before R2 closure. | Offline fix/test. Human review remains required. |
| F-02 | **HIGH** | Redaction/evidence | `redaction.py:18-38,41-77`; synthetic standalone Bearer, DSN, `client_secret`, `DB_PASSWORD`, `AWS_SESSION_TOKEN` passed through. | Expand well-scoped patterns or narrow sensitive evidence; test collection-to-model redaction. | Offline code/test; owner/security decision for real evidence. |
| F-03 | **MEDIUM** | GitHub PR rendering | `github_client.py:114-160`; model text inserted as Markdown without escaping. | Render untrusted fields inertly and test links/mentions/headings. | Offline fix/test. |
| F-04 | **MEDIUM** | Handler/GitHub | `handler.py:97-121,183-234`; separate checks and mutations; no atomic lock/transaction. | Decide owner-approved risk or add coordination if required; describe no exactly-once guarantee. | Offline design/tests; owner disposition and live GitHub validation remain. |
| F-05 | **MEDIUM** | Branch recovery | `github_client.py:351-367`; any branch found after 422 is accepted, with no SHA/provenance check. | Verify expected base/branch ownership/content before writes; test stale/unrelated branch. | Offline fix/test; live GitHub semantics later. |
| F-06 | **MEDIUM** | Incident identity | `incident.py:126-132,147-163,187-205`; hashes raw timestamp string; invalid non-empty timestamps accepted. | Normalize validated timestamps or reject invalid values; test equivalent formats and malformed timestamp/log-window consistency. | Offline fix/test. |
| F-07 | **MEDIUM** | PR recovery | `handler.py:109-121,216-234`; closed check is preflight-only; no final state check. Open PR with missing head is returned duplicate; merged PR is reported simply `closed_pr`. | Recheck/reconcile final state and distinguish merged/closed/missing-head policy; add race tests. | Offline tests/design; API behavior requires later authorization. |
| F-08 | **MEDIUM** | R1-3 packaging evidence | R1 report ZIP hashes/packages reflect pre-R2 Orchestrator source; R2 changed packaged Python modules and no post-R2 archive verification is recorded. | Rerun isolated Terraform-produced ZIP verification against current source before claiming R1-3 evidence current or deployment-ready. | Offline-only archive verification, but not performed in this audit due the audit's allowed command set. |
| F-09 | **MEDIUM** | Recovery tests | Existing failures are injected before fake side effects; no applied-then-timeout/partial multi-file write/retry test. | Add stateful fakes that apply remote side effect then raise, then rerun the same incident and assert no duplicate write. | Offline test. |
| F-10 | **LOW** | Documentation | `shared-integration-contract.md:32,95`; owner package `:103,:139,:155` contains stale/conflicting R2 statements. | Reconcile status matrix and historical package wording; no owner risk decision should be preselected. | Offline documentation. |
| F-11 | **LOW** | Prompt/response sizing | `prompt.py:115-140` caps characters; `response_validation.py:105-168` has no field/list bounds. | Consider token-aware input budget and field/list limits to bound cost/PR text. | Offline hardening; live cost behavior requires AWS. |

Severity assumes the described preconditions: e.g. F-01/F-02 require adversarial or accidental evidence/model output and a human reviewer/operator to miss the generated PR issue before deployment. No automatic merge, apply, or deployment path was found.

## H. R1 Risk Disposition — 13 Decisions

No entry is marked `ACCEPTED`. The R2 offline authorization changes none of these decisions.

| Decision | Audit classification | Evidence / remaining requirement |
|---|---|---|
| R-01 Bedrock availability/Region/quota | **REQUIRES AWS VERIFICATION** | No entitlement, quota, or Converse test; owner must decide and authorize. |
| R-02 IAM model action/resource scope | **MITIGATED OFFLINE; REQUIRES AWS VERIFICATION** | Terraform/static tests cover intended ARN scope; effective IAM/SCP/boundary not verified. |
| R-03 Retry/timeout duration | **PARTIALLY MITIGATED; REQUIRES AWS VERIFICATION** | Bedrock retry budget is bounded; whole pipeline not timed live. |
| R-04 SSM SecureString/legacy state | **REQUIRES OWNER DECISION; NOT VERIFIED** | No state/secret read; owner/operator must settle legacy state and bootstrap safely. |
| R-05 GitHub credential provisioning/rotation | **REQUIRES OWNER DECISION; NOT VERIFIED** | No real token/repository/permission check. |
| R-06 Heuristic redaction | **PARTIALLY MITIGATED; OWNER DECISION REQUIRED** | New formats added, but F-02 demonstrates substantial false negatives. |
| R-07 Prompt injection | **PARTIALLY MITIGATED; REQUIRES REPOSITORY/HUMAN-REVIEW DECISION** | Framing/validators exist; model resistance and branch protections unverified. |
| R-08 Patch validator semantics | **PARTIALLY MITIGATED; MUST ADDRESS F-01** | Narrow path/assignment rules exist, but interpolation allows dynamic values. |
| R-09 ZIP contents/runtime dependencies | **MITIGATED FOR HISTORICAL INPUT; CURRENT SOURCE NOT VERIFIED** | Previous archive proof predates R2 source changes; current Lambda runtime remains AWS verification. |
| R-10 Concurrent duplicate delivery | **PARTIALLY MITIGATED; REQUIRES OWNER DECISION** | Best-effort 422 and sequential state checks; no atomic lock or true concurrency test. |
| R-11 Closed PR/retained branch | **PARTIALLY MITIGATED; REQUIRES OWNER DECISION** | Sequential fail-closed implemented; race/merged/head-missing cases unresolved. |
| R-12 Cost/quota | **REQUIRES OWNER DECISION AND AWS VERIFICATION** | Caps exist; budget, reserved concurrency, quota and spend not checked. |
| R-13 Human review/recovery/rollback | **REQUIRES OWNER/REPOSITORY DECISION** | Human notice exists in PR body; actual protection, owners, on-call, rollback/cleanup are unverified. |

## I. Recommended Remediation Roadmap

### Must fix before R2 closure

1. Enforce literal-only environment-value patching; reject Terraform interpolation/template syntax and prove with negative tests (F-01).
2. Add prioritized redaction tests and handling for the concrete misses in F-02; document remaining limits and establish owner-approved evidence sensitivity.
3. Escape/model-render PR body fields as inert text (F-03).
4. Add offline tests for true overlapping invocations (or deterministic synchronization around race windows), stale branch after 422, final closed/merged PR state, and applied-side-effect-then-timeout recovery (F-04–F-07, F-09).
5. Decide whether best-effort concurrency is acceptable for the MVP; keep that owner decision separate from technical test PASS. Do not describe it as atomic or exactly once.

### Must fix before AWS deployment

1. Close R1-1 maintainer review and R1-5 owner disposition; verify R0 and all external deployment gates.
2. Re-run Terraform-produced ZIP verification against the post-R2 Orchestrator source (F-08); retain hashes/listing and no-secret evidence.
3. Obtain separate authorized checks for Bedrock access/quota/effective IAM, SSM lifecycle and legacy state, GitHub token scope/rotation, actual EventBridge→Lambda path, runtime compatibility, cost/stop controls, branch protection, human reviewer, recovery/rollback/cleanup.
4. Establish a deployment account/Region, authorization, cost boundary and stop conditions. No such live checks were run in this audit.

### Can defer only with documented owner acceptance

- Durable lock/atomic coordination, if the accountable owner explicitly accepts the remaining concurrency failure modes and operating limits.
- Broader redaction formats and token-aware budgeting only if evidence sensitivity, provider behavior, and cost constraints are explicitly accepted and bounded.
- Automatic reopen/new-branch/delete policy; current behavior should remain manual/fail-closed until repository owner selects a safe procedure.

### Informational improvements

- Normalize timestamps before hashing and reject malformed non-empty values.
- Distinguish merged PR from closed-unmerged in status/reporting; detect open PR with missing head branch.
- Respect GitHub `Retry-After` for retryable GET 429/5xx responses if that behavior is later approved/tested.

## J. Final Verdict

1. **R2-1:** **PARTIAL** — sequential idempotency and best-effort 422 handling; no atomic concurrency protection, and critical ambiguous-side-effect scenarios are not tested.
2. **R2-2:** **PARTIAL** — evidence is redacted/framed in the normal path, but concrete secret false negatives and accepted Terraform interpolation remain.
3. **Overall R2:** **PARTIAL — NOT READY TO CLOSE** based on F-01/F-02 and missing concurrency/ambiguous-side-effect verification. Do not infer closure from the prior reports’ PASS.
4. **R1:** **NOT CLOSED.** R1-1 remains pending maintainer review; R1-5 remains partial/pending owner risk disposition. R1-3’s recorded ZIP evidence is stale relative to R2 source changes and needs current-source verification.
5. **AWS deployment readiness:** **NOT READY.** Live model/IAM/SSM/GitHub/runtime/EventBridge/cost/recovery checks remain unverified and unauthorized here.

No implementation or existing documentation was modified as part of this audit. Await owner direction before remediation.
