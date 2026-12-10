# R2 Implementation Report — Restricted Offline

**Historical status (2026-12-10, superseded):** This report records the implementation team's initial offline completion claim. The later [independent audit](post-r2-independent-audit.md) found material gaps; current fixes and their evidence are tracked in [post-R2 remediation report](post-r2-remediation-report.md). This is not R1 closure, owner risk acceptance, or AWS deployment readiness.

## Authorization and boundaries

The project owner authorized offline R2 work despite the still-open R1-5 gate. Scope was limited to local source, test, plan/contract/risk documentation, and offline verification. No AWS, Bedrock, or GitHub API was called; no credentials, secret values, Terraform state, or deployment backend were accessed. No project Terraform plan/apply/destroy was run. No commit, push, merge, or PR operation was performed.

R1 statuses are preserved: R1-2 **COMPLETE**, R1-3 **COMPLETE**, R1-4 **COMPLETE**, R1-1 **PENDING MAINTAINER REVIEW**, R1-5 **PARTIAL — PENDING OWNER RISK DISPOSITION**. R1 remains open. None of the 13 owner decision fields are accepted or preselected.

## R2-1 — Duplicate delivery, idempotency, and recovery

### Implemented

- Added `GitHubClient.find_closed_pull_request` using the same repository/head/base scoping as open-PR lookup.
- Before collecting evidence or invoking a model, the pipeline returns `status=closed_pr` when an existing matching closed PR is found. This stops all evidence/model/write side effects. The workflow does not reopen or replace the PR, delete a branch, or infer the reason for closure; operator recovery remains manual.
- GitHub HTTP/network retries now apply only to GET requests. Non-idempotent POSTs (branch and PR creation) are not blindly replayed after ambiguous server/network failures.
- On branch-create HTTP 422, the client checks whether the deterministic branch now exists and reuses it if so.
- On PR-create HTTP 422, the client looks for an already-open matching PR and returns it if found. Other errors continue to fail closed.
- `GitHubClientError` retains the HTTP status code for internal conflict reconciliation; error messages remain sanitized.
- Existing deterministic incident/branch names, open-PR checks, branch reuse, identical-content skip, and partial-retry behavior are retained.

### Tests

Offline regressions cover closed-PR short-circuiting, concurrent branch-create 422 reconciliation, concurrent PR-create 422 reconciliation, no POST retry after 503, sequential duplicate PR delivery, partial retry/branch reuse, identical-content skipping, and injected workflow failures.

### Residual limit

There is still no durable lock, compare-and-set, or atomic transaction across GitHub and Lambda. Two executions can both perform evidence/model work, and narrow races/network ambiguity may still yield a failure requiring EventBridge/manual retry. Conflict read-after-write reduces duplicate side effects; it does not provide exactly-once semantics. No new AWS coordination service was added. This residual risk remains pending owner disposition.

## R2-2 — Redaction and adversarial-input defenses

### Implemented

- Added heuristic patterns for OpenAI-style `sk-`/`sk-proj-` API tokens and JWT-shaped `eyJ…`.`…`.`…` values. Both redaction and `contains_secret` use the new patterns; existing redaction remains idempotent.
- All incident metadata, log text, and file evidence are redacted and escaped for `<`/`>` before being placed inside explicit `<untrusted_incident_data>…</untrusted_incident_data>` delimiters. This prevents evidence from forging a closing boundary using literal angle brackets.
- The separate system policy explicitly says evidence is untrusted and never overrides policy. Existing strict model response schema, mandatory human approval, and independent narrow patch validation remain unchanged.
- Added tests for injected instructions in logs, delimiter-forging attempts, API-token/JWT formats, idempotent redaction, and pipeline behavior. Existing malformed response, traversal, forbidden patch, and allowlist tests remain in place.

### Residual limit

Secret recognition is still heuristic; unknown formats, encoded/fragmented values, and false positives/negatives remain possible. Prompt delimiters and model instructions are not a security boundary and offline tests cannot establish resistance of a live model. The independent response and patch validators plus human PR review remain essential. No live Bedrock/model adversarial evaluation occurred.

## Documentation changes

- The remediation plan now records the explicit Restricted Offline R2 exception and boundaries without relaxing the R1-5 owner gate or changing R1 status.
- The shared integration contract records `closed_pr`, POST retry/conflict behavior, and the non-atomic concurrency limitation.
- The risk disposition describes new technical mitigations while keeping owner decisions pending.
- The R1 owner review package now carries a dated-context correction that later Restricted Offline authorization does not close R1 or accept risks.
- Verification commands/results and caveats are in [R2 verification report](r2-verification-report.md).

## R1 owner-decision status

Technical mitigations are not risk acceptance. The owner still needs to decide each R1-5 item, including concurrent delivery, manual closed-PR recovery, heuristic redaction, model use of evidence, human-review enforcement, cost, and operational recovery. R1-1 maintainer review also remains open. Live integration/deployment requires separate explicit authorization.
