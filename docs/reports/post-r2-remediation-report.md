# AWS Self-Healing — Post-R2 Remediation Report

**Date:** 2026-12-10  
**Scope:** Offline remediation of findings F-01–F-11 from the [post-R2 independent audit](post-r2-independent-audit.md).  
**Verdict:** **PARTIAL — NOT READY TO CLOSE R2 OR DEPLOY.** High-impact patch, redaction, rendering, timestamp, stale-branch, recovery-test, sizing, documentation, and current-source packaging gaps were addressed and verified offline. F-04 and F-07 retain unavoidable non-atomic race windows under the current no-coordination-service MVP; no owner risk is accepted here.

## A. Executive summary

- The repository's pre-existing edits and reports were preserved; no reset, checkout, stash, clean, commit, or push was performed.
- Patch values now reject Terraform interpolation/template markers. Known secret formats are redacted, evidence/model paths fail closed when a supported format remains, and an end-to-end fake Bedrock test checks the exact Converse payload.
- Model text is rendered inertly in GitHub PR Markdown. Incident timestamps are validated and canonicalized to UTC before hashing and log-window selection.
- GitHub branch reuse now requires a base comparison, permitted changed paths, and expected current file content. Closed, merged, and open-but-unactionable PR states are distinguished; closed history is checked again immediately before PR creation.
- Recovery tests simulate a server applying a commit/PR before a client timeout, partial multi-file commits, and genuinely overlapping handlers. The overlap test demonstrates that both handlers can still open duplicate PRs: there is no atomic lock/CAS and exactly-once processing is not provided.
- Terraform-generated packages were rebuilt from the final Orchestrator source in an isolated Archive-only workspace. Hash/size parity, CRC, compilation/importability, and exclusion canaries passed.
- R1 remains open; current offline evidence does not establish AWS, Bedrock, GitHub, Lambda-runtime, or deployment readiness.

## B. Scope, provenance, and safety boundaries

The starting branch was `main` at `d878dbc9dcea9106016c9ff6f25c7e6a241625b5`. The worktree already contained R1/R2 source, Terraform, documentation and report modifications. Those changes were preserved and were not treated as pristine baseline.

Allowed offline work performed: source/tests/docs changes, Python checks, Terraform format/init/validate, and Terraform `plan`/`apply` **only** in a new disposable local workspace containing copied Lambda sources, the Archive provider, two `archive_file` data sources, outputs and local state. The archive graph had no AWS provider or AWS resources.

Not performed: AWS/Bedrock/GitHub APIs, deployment, project Terraform plan/apply/destroy, credential/secret/production-state access, GitHub mutations, commit or push. No owner risk was marked accepted. The current R1-1 maintainer review and R1-5 owner disposition remain pending.

## C. F-01–F-11 closure matrix

| Finding | Result | Work and evidence | Remaining qualification |
|---|---|---|---|
| **F-01 — Terraform interpolation in patch values (HIGH)** | **CLOSED OFFLINE** | Validator rejects `$` and `%{` template markers in proposed assignment lines, including `${var...}`, `${local...}`, escaped/nested forms. Regression cases fail closed; existing legitimate static fixture passes. | Conservative: dollar signs are not supported in new assignment literals. Terraform parsing is not performed; human review and downstream validation remain required. |
| **F-02 — Secret-format false negatives (HIGH)** | **MITIGATED; RESIDUAL RISK OPEN** | Added standalone Bearer, database connection-string, `client_secret`, `DB_PASSWORD`, and `AWS_SESSION_TOKEN` coverage. Collection and prompt construction re-check redacted text and fail closed on recognized residuals. Collector→prompt→fake Bedrock test proves synthetic samples are absent from the exact request payload. | Pattern-based detection is not comprehensive. Novel, fragmented, encoded, or unsupported secrets may still pass. Security/data owner must decide evidence sensitivity before live use. |
| **F-03 — Model-generated PR Markdown injection (MEDIUM)** | **CLOSED OFFLINE** | Model-controlled PR fields are HTML/Markdown escaped and collapsed to one line before formatting. Tests exercise links, mentions, headings, HTML-like text and nested formatting while preserving the trusted review notice. | Offline rendering tests do not substitute for repository human review/branch protection. |
| **F-04 — Concurrent invocation race (MEDIUM)** | **PARTIAL — OWNER DISPOSITION REQUIRED** | Added barrier-synchronized concurrent handler test; it demonstrates two simultaneous invocations can both pass check-then-act reads and create two PRs. No test describes sequential execution as concurrency evidence. | No distributed lock, durable idempotency record, transaction or atomic compare-and-set was added. Exactly-once is not provided. Fixing this requires separate architecture/owner authorization or explicit risk disposition. |
| **F-05 — Stale/unrelated deterministic branch accepted (MEDIUM)** | **MITIGATED OFFLINE** | Branch compare requires `ahead`/`identical` status against configured base, bounded commit count, changed paths limited to the proposed patch paths, and branch file content equal to original or intended content. Regression tests reject diverged/behind status, unexpected paths and unverifiable branches. | GitHub compare/API semantics and pagination are not live-verified. Fail-closed behavior may require manual branch recovery when base has advanced or history is unusual. |
| **F-06 — Raw/malformed timestamp identity (MEDIUM)** | **CLOSED OFFLINE** | Non-empty malformed ISO-8601 timestamps are rejected. Equivalent instants canonicalize to UTC before incident hashing and evidence-window calculation. Regressions prove same instant → same incident ID and malformed timestamp → validation error. | Assumes standard ISO-8601 event timestamps; live EventBridge serialization was not exercised. |
| **F-07 — Closed/merged/head-missing PR handling (MEDIUM)** | **PARTIAL — RACE WINDOW REMAINS** | Merged PR returns `merged_pr`; closed-unmerged returns `closed_pr`; an open PR with absent head ref/SHA returns `unactionable_pr`. Closed PR history is checked before evidence and again before PR creation; a close-between-checks fake test prevents subsequent PR creation when observed. | A race can still occur after the final read and before GitHub accepts a new PR. No automatic reopen, replacement or branch deletion policy is selected. |
| **F-08 — ZIP evidence predates R2 source (MEDIUM)** | **CLOSED OFFLINE FOR CURRENT SOURCE** | Final-source Terraform Archive Provider `2.8.1` apply produced current packages in isolated local state; SHA-256, size and Terraform-output parity, CRC, root handlers, Python 3.12.10 compilation/zipimport, and 22 exclusion canaries per package passed. | This is local package evidence, not AWS Lambda execution. `boto3`/`botocore` remain managed-runtime dependencies and live SDK version is unverified. |
| **F-09 — No ambiguous/partial side-effect recovery test (MEDIUM)** | **CLOSED FOR OFFLINE SIMULATIONS** | Stateful fakes apply a commit or PR then raise a synthetic timeout; retry recovers without an extra commit/PR. A separate multi-file test commits one file, times out, retries, and commits only the remaining file. | Fake state models GitHub behavior; real API/network semantics remain unverified. |
| **F-10 — Documentation contradictions (LOW)** | **CLOSED FOR MAINTAINED DOCS** | Shared contract, security/troubleshooting docs, remediation plan, owner-review package and risk disposition now reflect current statuses, new controls and residual risks. Original R2 reports are explicitly labeled historical/superseded, not silently rewritten as current evidence. | Historical audit snapshots intentionally preserve their original findings. |
| **F-11 — Prompt/response bounds (LOW)** | **CLOSED OFFLINE; TOKENIZER CAVEAT** | Final prompt now enforces a UTF-8 byte ceiling, including multibyte data. Response maximum is 20,000 chars; text fields ≤2,000; evidence ≤10, proposed changes ≤5, test plan ≤10. Boundary regressions pass. | UTF-8 byte cap is a conservative request-size bound, **not an exact model-token count** or guarantee of provider tokenization/cost. |

## D. Implementation detail and residual risks

### Security and evidence flow

- Patch validation accepts only assignment syntax already in scope and rejects Terraform template markers rather than attempting partial HCL interpolation parsing.
- Redaction remains heuristic. It now covers the audit's reproduced examples and fail-closes when one of the supported patterns remains after redaction, but it cannot prove all arbitrary evidence is secret-free.
- The system/user prompt separation and escaped delimiters remain defense in depth; they are not a prompt-injection security boundary. A deterministic schema validator, patch validator, and mandatory human PR review remain necessary.
- Model-generated PR text is made inert against Markdown links, headings, mentions, fences and HTML-like input. This does not verify GitHub repository review settings.

### GitHub identity and recovery

- Reused deterministic branches are compared to the configured base; unrelated paths, excessive commit history, or unexpected contents fail closed.
- Closed history is checked at preflight and immediately before PR creation. This narrows but cannot eliminate the race after the final GET.
- No durable coordination layer was added. The synchronized test makes duplicate PR creation observable and intentional as evidence of the remaining failure mode. An atomic guarantee requires shared durable coordination and a separate design/authorization decision.
- After an ambiguous timeout, tests demonstrate recovery in controlled fakes, including partial multi-file writes. Do not read this as live GitHub behavior verification.

### Sizing

`MAX_INPUT_CHARS` continues to be the configured input budget name for compatibility, while prompt assembly additionally enforces the budget in UTF-8 bytes. Since bytes and model tokens are not identical, live model usage/cost still requires authorized measurement. Response field/list limits prevent unbounded generated PR content.

## E. Verification evidence

| Check | Command / method | Result |
|---|---|---|
| Full Python regression suite | `& .\.venv\Scripts\python.exe -m pytest -o addopts= --tb=short` | **161 passed**, Python 3.12.10, pytest 9.2.0 |
| Python compilation | `& .\.venv\Scripts\python.exe -m compileall -q lambda tests` | PASS |
| Fixture JSON | Parse all `fixtures/*.json` with `json.loads` | **3 parsed** |
| Terraform formatting | `terraform -chdir=terraform fmt -check -recursive` | PASS |
| Terraform initialization | `terraform -chdir=terraform init -backend=false -lockfile=readonly` | PASS; reused locked AWS `5.100.0` and Archive `2.8.1` |
| Terraform validation | `terraform -chdir=terraform validate` | PASS |
| Whitespace | `git diff --check` | PASS; standard LF→CRLF working-copy warnings only |
| Archive-only Terraform workspace | Terraform `1.17.3`: `fmt`, `init -backend=false -lockfile=readonly`, `validate`, `graph -type=plan`, `plan -lock=false`, `apply -lock=false` of saved plan | PASS; Archive Provider `2.8.1`; graph contained no AWS provider/resource; `0 added, 0 changed, 0 destroyed` |
| Terraform-generated Demo ZIP | SHA-256 `1ba6537884e61562f9855249065ec959afbf40c2902dd123dcf0fbfc4883ca5d`; 883 bytes; `handler.py` root | PASS; hash/size matched Terraform outputs; CRC, compile/import and exclusions passed |
| Terraform-generated Orchestrator ZIP | SHA-256 `d6df653ce2b5c1e0d9972268076f4e97a99f246f68a762ba2f6e67c5e2f3c7bd`; 30,677 bytes; 12 root Python modules | PASS; hash/size matched Terraform outputs; CRC, all local-module imports under Python 3.12.10, and exclusions passed |
| Archive canaries | 22 harmless sensitive/non-runtime path canaries per source tree, including `.env`, `.aws`, `.netrc`, secret/token/credential names, keys/certs, state/tfvars, VCS/cache/tests/fixtures | **44 exclusions verified** across the two final ZIPs |
| Live service checks | AWS/Bedrock/GitHub/Lambda | **NOT RUN / NOT AUTHORIZED** |

The disposable archive workspace and its local state, plan, copied sources, canaries and generated packages were created outside the repository. They will be removed after this evidence is recorded. Project `terraform/.builds` artifacts were not read or modified.

## F. R1 gates and deployment readiness

- **R1-1:** `PENDING MAINTAINER REVIEW` — unchanged; no maintainer approval recorded.
- **R1-2:** `COMPLETE` only within the previous recorded fresh-local-cache scope; no separate clean host/CI run.
- **R1-3:** current-source Terraform-produced package evidence refreshed in this report; live runtime remains unverified.
- **R1-4:** `COMPLETE` only for the prior offline consistency review; current R2 docs were reconciled in this remediation.
- **R1-5:** `PARTIAL — PENDING OWNER RISK DISPOSITION`; no risk accepted.
- **Overall R1:** **NOT CLOSED.**
- **Overall R2:** **PARTIAL — NOT READY TO CLOSE** while F-04/F-07 race risk remains open and owner disposition is pending.
- **AWS deployment:** **NOT READY.** Account/Region Bedrock access/quota/effective IAM, SSM lifecycle/state, GitHub permissions, EventBridge delivery, Lambda managed runtime, cost controls, branch protection, human-review/recovery/rollback and explicit deployment authorization remain unverified or owner-gated.

## G. Documentation and source changes

Source/test changes are in `lambda/orchestrator/` and regression tests under `tests/`. Maintained documentation was synchronized in `docs/planning/shared-integration-contract.md`, `docs/planning/post-audit-remediation-plan.md`, `docs/security.md`, `docs/troubleshooting.md`, `docs/reports/r1-risk-disposition.md`, and `docs/reports/r1-owner-review-package.md`. The initial R2 implementation/verification reports are preserved but marked as historical snapshots superseded by the independent audit and this report.

## H. Independent self-review

I rechecked each F-01–F-11 status against its source change, focused regression or explicit residual statement; re-ran the complete suite and static checks; and regenerated the Terraform ZIPs **after the final source edits**. No AWS/GitHub API or project Terraform lifecycle operation was used. Two findings intentionally remain partial: (1) concurrent duplicate PR creation is reproduced because the architecture has no atomic coordination, and (2) GitHub close/create remains racy after a final read. Those are not represented as passing guarantees. The offline code and documentation work is ready for owner/maintainer review, but R2 closure and deployment should remain blocked.
