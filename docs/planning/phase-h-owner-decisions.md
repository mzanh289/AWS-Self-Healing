# Phase H — Owner Decision Register

**Status:** Decision package only. Blank entries mean pending. This document does not authorize deployment, backend initialization/migration, state access, or acceptance of risk.

## A. Deployment governance decision record

| Decision | Recommended baseline | Owner-provided value / decision | Consequence if unresolved |
|---|---|---|---|
| AWS account | Select a dedicated/sandbox account approved for the project; verify through the operator's approved identity workflow before any AWS operation. | **PENDING** | No safe target; deployment blocked. |
| AWS Region | Owner selects one supported Region after checking required services/model and organization policy. Current `us-east-1` is an example default only. | **PENDING** | Service/model availability, cost and residency remain unknown. |
| Deployment operator | Name one authorized identity with least-privilege permissions and auditable session. | **PENDING** | No authorized executor. |
| Independent approver | Name a reviewer distinct from the operator for the exact plan/change. | **PENDING** | No independent plan/change gate. |
| Change window | Record start/end, timezone and permitted action scope. | **PENDING** | No controlled execution window. |
| Incident contact | Name the operational contact and escalation channel. | **PENDING** | Unexpected event/alert has no response owner. |
| Stop authority | Name who can stop event processing and who may authorize the required change. | **PENDING** | No safe abort authority. |
| Rollback authority | Name who may approve and execute state/configuration rollback. | **PENDING** | Recovery actions cannot be authorized. |
| Monthly budget limit | Supply a positive USD limit and acceptable Bedrock consumption. Recommend start with the smallest owner-acceptable limit and alert below it. Budget is not a hard cap. | **PENDING** | Cost boundary cannot be estimated or monitored. |
| Lab lifetime | Set start/end date and whether the stack may remain after the workshop. | **PENDING** | Ongoing billable resources may remain without an owner. |
| Billing-response owner | Name the recipient and response procedure for actual/forecast budget notices. | **PENDING** | Alert delivery does not guarantee action. |

**Approval record fields:** Decision ID; decision; selected value; rationale; approver identity/role; date/time; scope/expiry; evidence/change reference. Do not enter secret values or credentials.

## B. Backend approval record

### Recommended design

One dedicated private S3 bucket in the owner-approved account/Region, created by the isolated `terraform/bootstrap/` root; enable S3 versioning, SSE-S3, all Block Public Access controls, bucket-owner-enforced ownership, TLS-only bucket policy, `force_destroy = false`, and `prevent_destroy = true`. Use Terraform's native S3 lockfile (`use_lockfile = true`) with Terraform >=1.10. Use separate state keys for bootstrap and application; do not grant the regular application deploy role permission to alter bucket controls or destroy the state bucket. Avoid a DynamoDB lock table unless a security/platform policy or an already-approved shared backend standard requires one.

### Decision fields — all pending

| Item | Recommendation / acceptance criterion | Owner decision | Evidence required before closure |
|---|---|---|---|
| Account, Region, globally unique bucket name | Single owner-selected destination; do not infer from defaults. | **PENDING** | Approved change record and non-secret bucket/Region config. |
| Bootstrap operator | Separate auditable principal with only bucket bootstrap permissions. | **PENDING** | IAM review and named operator; no credentials copied to this document. |
| Deployment role | Separate least-privilege state-object/lock-object and stack permissions; cannot modify backend controls. | **PENDING** | Reviewed effective policy and trust/permissions boundary. |
| Encryption | SSE-S3 recommended for simplest low-cost baseline; choose CMK only if policy requires it. | **PENDING** | Security owner decision; if CMK, key policy and exact KMS permissions review. |
| Version retention/recovery | Keep versioning; do not configure automatic expiration until retention and recovery requirements are set. | **PENDING** | Approved retention schedule and isolated restore test plan/result. |
| Native lockfile | Accept Terraform >=1.10 and `.tflock` object permissions (read/create/delete) on the exact key. | **PENDING** | Toolchain baseline and reviewed IAM statement. |
| Local bootstrap state | Store only in approved encrypted operator storage outside the repo; retain protected backup before moving. | **PENDING** | Storage location/control and backup owner (no state contents). |
| Existing state provenance | Verify whether any ignored local state or legacy token-containing state exists using an approved secret-safe procedure; do not read or disclose during this task. | **PENDING** | State owner attestation and migration/incident handling decision. |
| Bootstrap state migration | Separate approval to migrate bootstrap state into its own key after the bucket has been verified. | **PENDING** | Reviewed migration and rollback runbook; protected pre-migration backup. |
| Application backend adoption | Only after bootstrap and state ownership are confirmed; separate application key; verify the app minimum remains >=1.10 and add backend configuration only in a reviewed change. | **PENDING** | Reviewed backend change, correct destination key and explicit migrate-vs-empty-key decision. |
| Rollback | Stop operators; preserve both copies and all S3 versions; restore only with incident/change approval. Never force-copy or manually delete active locks. | **PENDING** | Named authority, tested recovery in isolated approved environment. |
| Protected lifecycle | Preserve bootstrap bucket `prevent_destroy`; decommission/state retention is separate owner-approved lifecycle work. | **PENDING** | Resource-by-resource retention/decommission approval. |

### Offline design review findings

- Bootstrap is structurally separate from `terraform/` and has no backend stanza; initial bootstrap does not depend on the bucket it creates (no bootstrap cycle).
- Bootstrap AWS provider constraint `~> 5.0` matches the application root. Both roots now require Terraform core `>=1.10.0` following the Phase H offline alignment. This makes the native S3 lockfile version contract consistent; it does not configure a backend or approve state operations.
- Bootstrap includes the AWS provider and its lockfile also retains an unused Archive provider selection from the application lockfile. This is harmless extra lock metadata; a future provider lock refresh should be done only with the approved offline/provider-management process, not by running `init` during Phase H.
- Bucket name is a required owner input and constrained to lowercase alphanumerics/hyphens and 3–63 chars. The syntax check does not guarantee global availability or compliance with all S3 reserved-name restrictions; an approved plan/API-side validation will still be needed later.
- S3 state, lock objects and their permissions are not configured in either application backend yet. Current app root stays on local backend by default. No state was inspected; ignored local state may exist.
- The design does not currently set an S3 lifecycle expiration or MFA Delete. This is intentional pending retention policy; versioning alone does not provide a tested restore or prevent privileged deletion.
- Do not use `terraform init`, even with `-backend=false`, until a separate explicit authorization; current task has not run it.

## C. Residual risk decisions

The detailed technical risk record remains [`r1-risk-disposition.md`](../reports/r1-risk-disposition.md). None of these rows are accepted by this register. Every risk requires an owner decision and evidence as applicable.

| Risk | Existing mitigation | Residual risk | Recommended disposition / owner decision | Evidence to close |
|---|---|---|---|---|
| No exactly-once across DynamoDB and GitHub | Deterministic incident/branch ID, conditional lease, persisted PR intent, duplicate/history reconciliation. | No distributed transaction or GitHub fencing; delivery is at-least-once and external actors/races persist. | Accept documented MVP semantics, request redesign, or block live operation. Never promise exactly-once. | Written risk disposition; isolated live duplicate simulation if approved. |
| PR race / ambiguous side effects | Final open/closed checks, persisted `pr_create_pending`; ambiguous result fails closed to `manual_recovery_required`. | PR may be created after timeout; eventual API visibility and race between last read and write can require indefinite manual reconciliation. | Approve manual recovery ownership and stop conditions or block. | Repository-owner recovery SOP; authorized fake/isolated test evidence. |
| Heuristic redaction | Bounds, allowlist, known-pattern redaction and fail-closed checks for supported patterns. | Unknown/encoded/fragmented data may leak to model or GitHub. | Security/data owner defines permitted evidence classification; further minimize or block real evidence/model use. | Approved data classes and sanitized payload inspection in isolated authorized test. |
| Prompt injection in untrusted content | System/user separation, explicit untrusted-data framing, deterministic schema/patch validation, human review. | Prompt framing is not a security boundary; model could return misleading but syntactically permitted content. | Treat model output as untrusted; approve repository review gate or block live use. | Branch protection, required reviewers, adversarial test record (not proof of universal resistance). |
| GitHub PAT scope/expiry/rotation | SSM SecureString lookup; IAM scoped to named parameter; token not Terraform-managed. | Token scope, expiration/revocation and rotation process are external; state history might contain legacy secrets. | Dedicated fine-grained token limited to test repository; define owner and expiry/rotation/revoke process. Do not send token in chat. | Secret-safe configuration attestation; repository permissions and rotation runbook. |
| Branch protection/reviewer policy | Agent does not implement merge/deploy; PR body requires human review. | Human-in-the-loop is not enforced by Terraform; settings/staffing unknown. | Require protected base branch and named reviewer policy. | Sanitized repository settings evidence and named reviewer/process. |
| Bedrock model/Region/quota/data governance | Direct model ARN, bounded prompt/output and application retries; no automatic fallback. | Entitlement, support, quota, IAM and data policy are account/Region dependent. | Approve exact model/Region, usage and evidence data class; otherwise disable live model stage. | Account owner approval, reviewed policy, authorized synthetic smoke test and cost/latency record. |
| Protected-resource lifecycle | `prevent_destroy=true` for coordination table and SQS DLQ; cleanup runbook protects markers/messages. | Ordinary destroy is blocked; resources/data may remain billable; removal risks durable incident evidence. | Retain by default; retire only with separate reviewed change after reconciliation. | Owner-retention decision, pending item/DLQ disposition and approved plan/evidence. |
| AWS cost uncertainty | Bounded usage, monthly Budget alerts, CloudWatch alarms and SQS DLQ. | Budget is not a hard cap; no live prices, account free-tier, Bedrock or alert-delivery evidence. | Set positive budget, lab lifetime, Bedrock cap/usage policy and response owner. | Region-specific Pricing Calculator assumptions, budget config and alert test. |
| Manual DLQ recovery | Encrypted SQS DLQ and visible-message alarm; documentation requires manual inspection and no blind replay. | No consumer/replay automation; message may represent an already-applied side effect; operator procedure untested. | Name recovery owner; reconcile each message with incident marker and GitHub state before approved redrive. | Approved SOP, tested isolated case, sanitized disposition log. |

## D. GitHub and Bedrock readiness checklist

### GitHub — no credential values in chat/docs

- [ ] Owner identifies an isolated test repository and base branch.
- [ ] Repository owner confirms minimum fine-grained PAT permissions required by actual operations (read allowlisted content, create branch/commit, create/read PR as needed); verify via current code/API scopes in a separately authorized setup.
- [ ] Name token custodian; set expiry, rotation cadence, emergency revocation and replacement procedure.
- [ ] Protect the target branch; configure required reviewer(s), prevent bypass/auto-merge, and record how generated PRs are handled after test.
- [ ] Decide whether organization policies permit sending sanitized repository and log excerpts to the approved Bedrock service.
- [ ] Use an approved secret-entry path to create/update SSM SecureString out-of-band. Never paste the token into chat, source, tfvars, shell history, plans, logs or evidence.

### Bedrock — model and evidence governance

- [ ] Owner selects exact direct model ID; the repository default is an example, not a selection.
- [ ] Owner confirms model availability, account access, quota, IAM and Region compatibility through an authorized operator process.
- [ ] Security/data owner approves what log/source content can leave the account and applicable retention/residency constraints.
- [ ] Set expected invocation count, output bound, latency target and acceptable monthly usage; no auto-fallback is assumed.
- [ ] Approve a synthetic test repository/alarm and sanitized evidence capture; never include prompts, raw response, secrets or raw log content in proof.
- [ ] Confirm alerts, support owner and stop action for throttling, model failure, unexpected spend or data-classification concern.

## E. Approval status

All fields and checkboxes above are **PENDING**. The owner must complete the applicable decisions with auditable non-secret evidence. This document is a prepared decision package, not approval or risk acceptance.


## F. Owner Approval Summary — decisions only owners can make

The short summary below groups the unanswered fields; all remain **PENDING**. Detailed recommendation/impact records follow. No values are inferred from HCL defaults.

| Approval ID | Owner decision required | Recommended selection principle | Approver/evidence to close |
|---|---|---|---|
| GOV-01 | Account, Region, operator, independent approver, change window, incident contact, stop and rollback authorities | Dedicated/sandbox target; one least-privilege auditable operator; independent plan approver; explicit time-bounded scope and named operational authorities. | Account/service owner records non-secret target, roles, window, contact and authority in an approved change record. |
| GOV-02 | Monthly budget, lab lifetime, billing response owner | Positive cap based on calculator and deliberately low test volume; short explicit lab lifetime; alerts below cap. | Budget owner records amount, duration, recipient, response owner and teardown disposition. Budget alert is not a spend limit. |
| ST-01 | Backend account/Region/name/key/roles/retention/encryption | Dedicated versioned private S3 bucket; native lockfile; separate bootstrap/application keys; least-privilege roles; no expiry until retention approval. | Infrastructure/security owner approves backend design and IAM. |
| ST-02 | Existing state provenance; migrate vs new key | Do not assume state is absent. State custodian determines whether resources are managed elsewhere; choose migration only with confirmed source/backup, or empty key only with written no-existing-stack attestation. Unknown means **block**. | State owner attestation and approved migration/empty-key decision, no raw state in evidence. |
| GH-01 | Test repo, PAT scope/expiry/rotation, branch protections/reviewers, ambiguous PR recovery owner | Dedicated disposable/test repo; repo-scoped fine-grained token; content read/write and PR read/write only as endpoint requirements dictate; protected base branch and named reviewers. | Repository owner and credential custodian evidence; never the token value. |
| BR-01 | Direct model, Region, quota, evidence policy, usage/cost/latency cap | One exact direct model available in approved Region, synthetic evidence first, no fallback; exclude sensitive data unless explicitly approved. | Bedrock/account and security/data owner approval plus authorized test evidence. |
| RISK-01 | Residual risk dispositions (matrix in section C) | Mitigate/reduce where controls exist; otherwise explicitly accept, transfer with accountable recipient, further mitigate, or block. Default is unresolved/not accepted. | Named risk owner/approver decision, compensating controls, date/expiry and evidence. |
| MAINT-01 | R1-1 provider lock and source/config review | Independent maintainer checks lockfile selections/checksums, version constraints and runtime/IaC source mapping before a deployment plan. | Named maintainer, findings/disposition and review revision/date. |
| FCAJ-01 | Official requirements, template/revision, submission/stamp date | Use only primary FCAJ source; no guessed template or date. | FCAJ primary text/PDF or official confirmation; date from authorized project contact. |

## G. Detailed governance decision records

All Current situations below reflect repository evidence only. **Security/cost/operational impact refers to the consequence of an incorrect owner choice**, not an assertion that the choice has been made.

| ID / decision | Current situation and options | Recommended option and technical reasoning | Security impact if wrong | Cost impact if wrong | Operational impact if wrong | Exact approval and closure evidence |
|---|---|---|---|---|---|---|
| GOV-01a — AWS account | No account was supplied or queried. Options: dedicated sandbox; approved shared non-production account; production account. | Prefer isolated sandbox/dedicated non-production account, provided required services/model are available; production only after a separate security/change review. Separation limits blast radius and simplifies cleanup. | Wrong account could expose unrelated workloads/data or broaden incident scope. | Shared/prod usage and retained resources could charge unrelated owners. | Wrong account can invalidate IAM, quotas, contacts and rollback assumptions. | Account owner names account/environment and responsible service owner; identity is confirmed later by named operator using approved workflow without sharing credentials. |
| GOV-01b — Region | `us-east-1` is only a code/example default. Options: any organization-approved Region that supports required Lambda/Bedrock path. | Choose one Region after checking organization policy, data residency, S3 state location, Bedrock direct-model availability, service quotas and pricing; do not automatically select the default. | Wrong Region may violate data policy or cause unsupported cross-region inference/IAM. | Service/token prices and inter-region transfer differ. | Unsupported model/API/quotas may block lab or produce unexpected cross-region behavior. | Account/model owner records exact Region and confirms service/model/quotas through later authorized evidence. |
| GOV-01c — Operator and approver | No identities are named. Runtime roles exist in HCL, but no deployment role is defined. Options: one operator plus separate peer approver; self-approval; shared broad admin identity. | Use named least-privilege operator and a separate independent approver; use auditable short-lived identity if already supported by the account. Do not add deployment powers to Lambda roles. | Shared/admin credentials increase compromise impact and weaken accountability. | Broad identity may create unreviewed billable resources. | No independent review makes rollback/incident escalation ambiguous. | Account owner names operator and reviewer; IAM administrator reviews exact bootstrap and deployer permissions/`iam:PassRole` scope; no credential value is recorded. |
| GOV-01d — Window, incident contact, stop/rollback authority | No time window or authorities are provided. Options: explicit time-bound window and named duties; indefinite access; no named stop owner. | Time-box changes; identify contact, who can halt new EventBridge delivery, and who can approve/execute rollback. Disable/stop actions are AWS mutations requiring authorized operation. | Wrong authority can delay containment or permit unauthorized shutdown. | Unbounded runtime may continue incurring charges. | No contact/window makes alerts and ambiguous PR/state recovery ownerless. | Approved change record names timezone/start/end, permitted actions, stop/rollback approvers and contact/escalation path. |
| GOV-02 — Budget, duration and billing response | Budget variable is required and positive; Terraform not applied; no pricing/billing evidence. Options: owner-calculated small cap and short lab; high/unbounded amount; no cap. | Use account/Region pricing assumptions and bounded invocation/token count; choose lowest practical positive cap that covers test; send alerts below cap; set expiry/teardown date and a billing responder. Budget is advisory, not a hard stop. | Wrong alerts can desensitize responders or leave unauthorized services active. | Underestimated limit/usage can exceed expectation; a budget does not prevent charges. | No named responder means threshold notifications do not lead to action; no lifetime means resources linger. | Cost owner approves limit, alert thresholds/recipient, Bedrock usage and lab end date; later evidence includes actual budget/notification and posted cost. |
| GOV-03 — Incident and support contact | No incident support contact/service owner given. | Name one owner capable of deciding pause, manual PR/DLQ recovery, data exposure escalation and rollback. | Security exposure may not be escalated. | Delayed response to billing/Bedrock events increases spend. | `pr_create_pending`, DLQ messages or stale leases may remain unresolved. | Service owner lists contact/escalation route and on-call/recovery coverage; no personal contact details exposed publicly. |
| MAINT-01 — Provider lock and source/config review | R1-1 maintainer review remains an owner/maintainer gate. Options: independent review of provider lock/source; self-review only; defer. | Require an independent maintainer to inspect root constraints/lock selections/checksums, package inputs/exclusions, IAM/source mapping and current docs before plan review. No provider refresh/init in this task. | Unreviewed provider or code drift may change resource/API/security behavior. | Provider/runtime mismatch can cause rework, failed deployment or unplanned spend. | Missing review may allow stale docs/config to reach a live change. | Maintainer records reviewer, revision, findings/waivers, date and approver; R1-1 remains pending until then. |

## H. Detailed backend decisions and state provenance

### State discovery — what is known and unknown

- **Known from source:** application root has no backend stanza and defaults to Terraform local backend; separate bootstrap root has no backend stanza. `.gitignore` ignores `*.tfstate*` and `.terraform/`.
- **Unknown:** whether a local `terraform.tfstate` exists, whether any S3/other backend manages this stack, state lineage/serial, whether resources already exist, and whether historical state contains a token/secret. Those items were intentionally not inspected.
- **Who confirms:** owner appoints the state custodian and named operator. The custodian first checks approved team records/CI/workstation ownership, then an authorized operator verifies state provenance through a secret-safe process. Do not attach, print, paste, or copy state into this repository or chat.

### ST-02 — choose an application state path

| Observed/attested situation (confirmed only after owner authorizes state custodian process) | Safe path | Prohibited shortcut |
|---|---|---|
| Existing state is identified and corresponds to the intended application resources | Preserve an encrypted pre-migration backup; confirm lineage/serial/resource ownership without exposing attributes; owner approves local-to-S3 migration with rollback and interruption plan. | Do not create a new empty key and apply against already-managed resources. |
| State custodian attests no existing state and no already-managed project resources | Owner approves a new empty application key; initialize against that exact key only after verifying emptiness under authorized process. | Do not infer “no state” because the file is ignored or absent from Git. |
| State location/ownership is uncertain or state may contain a legacy PAT | **Block all initialization/migration/deployment.** Resolve ownership and use the applicable secret-rotation/incident process before any migration. | Do not read state casually, overwrite a key, import/recreate resources, or expose state to discover contents. |

**Recommendation:** default to the third row—unknown means stop—until a named state custodian attests one of the first two cases. Migration vs new key is a conditional owner choice, never an automation decision.

### ST-03 — failed migration, restore and lock contention

1. Before migration: stop all Terraform operators, record source/destination key and lineage/serial via approved secret-safe procedure, capture encrypted local backup, verify destination account/key is correct, and obtain explicit migration authorization.
2. If migration command fails or reports ambiguous result: stop; do not repeat against another key. Preserve local copy, all S3 object versions and any lock object. Contact the named state custodian and approver; establish which copy is authoritative using lineage/serial and AWS/Terraform evidence obtained by approved operator.
3. Restore rehearsal: **yes, recommended before production state migration**. Use a disposable owner-approved account/root and synthetic non-secret state/resources; test version recovery, permissions and lock contention, with a small approved cost cap. Do not test by overwriting production state or creating/deleting project resources.
4. Restore operation: preserve current object version first; select known-good version under incident/change approval; restore only after all Terraform operators are stopped. Record source/destination version identifiers and post-restore lineage/serial without publishing state body.
5. Lock contention: first wait and identify the owning run through approved operator records. Do not manually delete `.tflock`. For a lock verified stale after the owning operation is known terminated, only the named operator may use the Terraform backend's supported unlock procedure with the exact lock ID after explicit incident approval and a second-person check. Never unlock an active/unknown operation or use lock removal to force progress.
6. Keep S3 version retention and protected bucket lifecycle; lock/state object IAM is restricted to exact state key and associated `.tflock` object. No state migration, lock test or restore occurred in Phase I.

## I. Detailed GitHub and Bedrock approval options

### GH-01 — GitHub permissions and recovery

| Decision | Current situation/options | Recommendation | Incorrect choice impact | Approval/evidence |
|---|---|---|---|---|
| Test repository | Owner/repository/base branch are required runtime configuration and absent. Options: isolated throwaway repo; shared repo; production repo. | Dedicated isolated repo, with synthetic files and no customer data. | Production/shared repo risks unintended changes or data exposure. | Repository owner identifies URL/name and base branch; explicit test authorization. |
| PAT scope | Code uses Contents API GET/PUT, Git refs/compare GET/POST, Pulls API GET/POST, plus repository metadata inherent to endpoints. Options: classic broad PAT; fine-grained repo-only token; GitHub App if owner later chooses. | Fine-grained PAT limited to one test repository; grant Contents read/write and Pull requests read/write only if the endpoint requires it; GitHub may require Metadata read-only. Validate exact current GitHub permission matrix in owner setup. No actions/administration/workflow permissions are needed by current code. | Over-scope permits unrelated repo changes; under-scope causes runtime failure. | Repository owner and security custodian approve permission set, expiry, custodian, rotation/revocation and secret-safe SSM path. Never provide token. |
| Expiration/rotation | PAT lifecycle external; no token is configured. | Shortest supported expiry consistent with test; named custodian, tested replacement and immediate revocation procedure. | Long-lived token raises compromise window; missed rotation causes failure. | Non-secret token metadata attestation and runbook; no token value. |
| Branch and reviewer controls | App creates branch/commit/PR, does not merge/deploy. Actual repository protections unknown. | Protect default branch, require named human review, prevent bypass and auto-merge for the lab; reviewers inspect exact Terraform diff and independently test. | Branch protection absent could bypass intended human gate; reviewers may lack staffing. | Sanitized settings evidence, owner/reviewer names/roles and process. |
| Ambiguous PR creation | Source persists `pr_create_pending`, checks open/closed PRs, fails closed to manual recovery if unknown. | Do not auto-retry/reopen/delete branch; freeze same incident, reconcile PR history/head/base/SHA with repository owner; record explicit disposition before clearing marker. | Blind retry can duplicate/exploit race; premature marker clearing can permit duplicate side effects. | Repository owner names manual recovery responder and closure criteria; later authorized test evidence. |

### BR-01 — Bedrock model and evidence governance

| Decision | Current situation/options | Recommendation | Security/data impact if wrong | Cost/operations impact if wrong | Approval/evidence |
|---|---|---|---|---|---|
| Model selection | Code uses direct Bedrock Converse, Terraform allows Nova Lite default and manual Nova Pro opt-in; no entitlement evidence. | Select one direct model ID only after owner confirms availability and required capabilities; no automatic fallback. Keep model ID non-secret configuration. | Unsupported model route or data terms may violate policy; model outputs remain untrusted. | Unsupported/throttled model blocks PR flow; different models have different prices/latency/quotas. | Model owner approval of exact model and direct invocation mode; authorized synthetic smoke test. |
| Region/quota | Region default is an example; no account/API check permitted. | Select a Region jointly satisfying residency policy, service/model availability and quota; request only owner-approved quota. | Cross-region use could violate data residency and IAM assumptions. | Low quota may throttle; unused/oversized provisioned quota or cross-region transfer may cost more. | Account/model owner confirms Region, entitlement, quota and approved request rate by authorized evidence. |
| Input/output/data | Code bounds logs/files/prompt and output tokens; redaction covers recognized patterns only. | Use synthetic data initially; minimize fields and allowlist; explicitly exclude credentials, personal/customer data and unsupported secret formats; output schema/patch validation plus human review. | Unknown/encoded/fragmented secrets or prompt injection may escape heuristic controls. | Larger context/output raises token cost and latency; strict bounds can omit evidence and reduce diagnosis quality. | Security/data owner specifies classification, allowed evidence, retention/residency and maximum input/output tokens. |
| Cost/latency | Bounded adapter retries and token caps; no live measurement. | Approve max events, model calls, token limits, latency objective and stop condition; measure in isolated authorized synthetic test. | Unapproved content may leave trust boundary. | No hard per-invocation spend ceiling; budget alert is not a rate limiter; orchestration may hit Lambda timeout. | Model owner approves usage cap and response owner; later actual cost/latency record. |

## J. Risk treatment vocabulary and owner disposition

`MITIGATED` means controls reduce a specific risk but do not imply zero residual; `REDUCED` means likelihood/impact lowered; `UNRESOLVED` means no sufficient account-level evidence/control; `ACCEPTED` only after named risk owner approves in writing; `TRANSFERRED` only when a named accountable recipient formally assumes it. Current risks are not accepted or transferred.

| Risk ID | Current treatment status | Owner’s available disposition | Evidence needed |
|---|---|---|---|
| R-01 Exactly-once limitation | **REDUCED; residual UNRESOLVED** | Accept MVP at-least-once semantics; request redesign; block live test. | Named service owner and written residual acceptance/mitigation; test evidence if approved. |
| R-02 PR race/ambiguous side effects | **REDUCED; residual UNRESOLVED** | Approve manual reconciliation SOP; request design change; block. | Repo owner + recovery owner, stop conditions, test evidence. |
| R-03 Heuristic redaction | **REDUCED; residual UNRESOLVED** | Approve synthetic-only; approve a defined sanitized data class; add filtering; block Bedrock evidence. | Data owner policy and inspection of sanitized synthetic payload. |
| R-04 Prompt injection | **REDUCED; residual UNRESOLVED** | Accept residual with deterministic validation + mandatory reviewers; add guardrails/controls; block. | Security/repo owner review gate and adversarial test evidence; never claim immunity. |
| R-05 PAT scope/lifecycle | **UNRESOLVED until configured/verified** | Approve fine-grained test-repo PAT process; select a separately approved app identity; block GitHub writes. | Credential custodian, scoped permissions, expiry, rotation/revocation evidence without value. |
| R-06 Branch protection/reviewer | **UNRESOLVED** | Approve required reviewers/protection; block PR test until enforced. | Sanitized settings and reviewer ownership. |
| R-07 Bedrock access/data/quota | **REDUCED by exact ARN/bounds; account residual UNRESOLVED** | Approve exact route/data class; synthetic-only; no model call. | Model/account/security owner approvals and authorized smoke test. |
| R-08 Protected resource lifecycle | **MITIGATED against accidental destroy; retention decision UNRESOLVED** | Retain protected table/DLQ/backend; separately approve audited decommission. | Owner disposition, unresolved item/DLQ check, reviewed plan; never remove guards for convenience. |
| R-09 Cost | **REDUCED by bounds/alerts; residual UNRESOLVED** | Set cap/lab end/responder; reduce volume; block. | Pricing assumptions, budget approval and later posted billing/notification evidence. |
| R-10 Manual DLQ recovery | **UNRESOLVED operationally** | Name owner and approve per-message reconciliation; request controlled recovery tooling; block redrive. | Runbook, isolated rehearsal, message-to-incident/PR disposition. |

No risk appears as `ACCEPTED` or `TRANSFERRED` unless owner enters identity/role, rationale, scope, date/expiry and evidence reference in this table. A blank field remains `PENDING`.


## K. State/backend decision-by-decision impact record

These are independent owner approvals; a bundle approval must explicitly name each one. Every decision is still `PENDING` and none authorizes state access/execution.

| ID / decision | Options and recommendation | Security consequence if wrong | Cost consequence if wrong | Operational consequence if wrong | Exact approval/evidence |
|---|---|---|---|---|---|
| ST-01 — Account/Region/bucket name | Choose owner-controlled account and Region. Recommendation: dedicated bucket in the selected stack Region with a globally unique compliant name; do not derive from project default. | Wrong account/policy can expose state or grant wrong principal access. | Cross-region/object requests and wrong-account resources add avoidable charges. | Globally unavailable/reserved name or unsupported policy blocks bootstrap. | Account/security owner approves target/name; later operator verifies actual bucket metadata. |
| ST-02 — State key layout | Bootstrap key separate from app key; e.g. `bootstrap/terraform.tfstate` and `aws-self-healing/<environment>/terraform.tfstate`, after environment approval. | Shared key can cause state overwrite/cross-root resource leakage. | Lost/duplicated state can trigger replacement or extra resources. | Collision between roots prevents safe independent updates. | State custodian/maintainer approves exact keys and ownership map; no key may be assumed empty. |
| ST-03 — Bootstrap IAM | Separate role allowed to create/configure only the named bucket and associated control resources. | Broad account admin or shared app role expands compromise blast radius. | Mis-scoped role can create unrelated cost-bearing resources. | Under-scoped policy stalls setup; over-scoped is hard to audit. | Security admin approves exact actions/resources, trust, session, boundary and named operator. |
| ST-04 — App state/lock IAM | Exact S3 state key and `.tflock` object read/create/update/delete as required; no bucket-control/delete permission. | Overbroad object access exposes other state or permits tampering. | State loss/tampering can recreate resources and cost. | Missing lock/object permission causes failed operations; excessive permission risks concurrent edits. | Independent IAM review and sanctioned policy evidence; no role is provisioned here. |
| ST-05 — Native lock | Terraform S3 `use_lockfile=true`, core >=1.10; DynamoDB lock table only if an already-approved platform standard requires it. | Unlocked concurrent applies can corrupt/overwrite state. | Race may duplicate/recreate resources or incur cleanup costs. | Active lock contention blocks operators; unknown stale lock requires incident handling. | Owner/platform approves backend locking, Terraform floor and lock recovery procedure. |
| ST-06 — Versioning/encryption/public controls | Keep S3 versioning, SSE-S3 baseline, all Block Public Access, owner-enforced ownership, HTTPS-only policy. CMK only if policy requires. | Missing encryption/access controls risks state disclosure; CMK without correct key policy blocks recovery. | CMK/KMS and retention requests add costs; missing controls can create incident cost. | Misconfigured key/policy or bucket access prevents state operations/recovery. | Security owner approves encryption/control baseline; CMK case requires key owner/key policy and tested recovery. |
| ST-07 — Retention/backup | No noncurrent expiration until owner sets retention; protected encrypted backup before state migration; isolated restore rehearsal. | Too-short retention removes recovery history; uncontrolled copies increase exposure. | Indefinite versions/storage cost accumulate; overly short retention can cause expensive rebuild. | No known-good restore path lengthens outage; too many versions need cleanup ownership. | Data/state owner records retention, backup location/access, expiry and restore evidence. |
| ST-08 — State provenance and initial key choice | Paths: migrate identified matching state; use new key only with written no-existing-stack attestation; unknown = block (recommended default). | Migrating secret-bearing/foreign state or initializing duplicate ownership can expose data/identity. | Duplicate state can recreate billable stack; migration failure costs downtime/rework. | Wrong key can orphan/overwrite resource ownership; blocks rollback. | State custodian records source existence/owner/lineage status using approved secret-safe method, then approver authorizes exact path. No state body attached. |
| ST-09 — Migration and rollback | Migration only with encrypted backup and explicit approval; on ambiguity stop and preserve all copies/versions; restore approved known-good version after authority review. | Publishing state/backup or restoring wrong lineage can disclose/tamper. | Repeated or wrong migration can duplicate billable resources. | No backup/rollback can cause prolonged outage; rollback to stale state can drift resources. | State owner and independent approver sign migration/rollback plan, identify operators/window, lineage evidence and backup confirmation. |
| ST-10 — Recovery rehearsal | Rehearse in isolated approved environment with synthetic state/resources before production-state migration (recommended). Alternative: defer rehearsal and block production migration if policy permits. | Synthetic-only rehearsal limits sensitive-data exposure. | Small approved cost/time vs potential expensive recovery incident. | Reveals missing IAM/restore/lock steps before production path. | Owner approves isolated scope, max spend, cleanup, tester and acceptance record; no rehearsal performed now. |
| ST-11 — Lock contention | Wait/identify live owner first; unknown owner → stop. Confirmed stale lock may only be released with supported Terraform procedure, exact ID, second-person check and separate incident approval. | Manual lock-file deletion can mask active operations and permit state corruption. | Concurrent state changes may recreate resources or leak cost. | No procedure can deadlock; unsafe unlock can corrupt operations. | Named state custodian confirms owning run terminated; approver authorizes exact stale-lock release and logs result. |
| ST-12 — Backend bucket retirement | Retain while either root/state/versions/locks/backup depends on it; deletion only after state inventory and approved transfer/retention plan. | Deleting bucket loses state history and sensitive evidence. | Retention costs continue, but premature deletion may cause costly rebuild. | Bucket `prevent_destroy` intentionally blocks casual teardown; external resources can become unmanaged if bypassed. | State owner approves exact version retention/transfer and retirement plan; no removal of guard as convenience. |


## L. Canonical Phase M decision and evidence status snapshot

Use only the status vocabulary in this table for current handoffs. Historical `PENDING` labels above are preserved as original records; this snapshot is the normalized current view. A recommendation is not approval, and `READY_FOR_REVIEW` is not closure.

| Decision ID | Current status | Evidence status | Required closure evidence / owner action | Safe recommendation / consequence if unresolved |
|---|---|---|---|---|
| GOV-01 | `PENDING_OWNER` | `PLANNED` | Owner records approved account/Region, operator, independent approver, time-bounded scope, stop/rollback authority and incident contact in an auditable change record. | Prefer isolated sandbox. Unknown target/authority blocks all deployment operations. |
| COST-01 | `PENDING_OWNER` | `PLANNED` | Owner approves positive monthly limit, Region-specific usage assumptions, lab end date, notification recipient and billing responder; later record actual budget/alert evidence. | Budget is alert-only, not a cap. Unknown cap/workload blocks live use. |
| STATE-01 | `PENDING_OWNER` | `PLANNED` | State custodian supplies secret-safe provenance attestation, identifies existing state/resources, and owner selects exact migrate-vs-empty-key path, backend, backup/retention and rollback. Never attach raw state. | Unknown provenance means block. Do not infer absence from Git ignore or initialize another key. |
| RISK-01 | `PENDING_OWNER` | `PLANNED` | Named risk owner records dispositions and compensating controls for PR race, heuristic redaction/prompt injection, timeout/lease, manual dual-queue recovery and protected lifecycle. | Default is unresolved/not accepted; block any risk whose control/owner is absent. |
| GH-01 | `PENDING_OWNER` | `PLANNED` | Repository owner confirms isolated test repo/base, minimum fine-grained token permissions, expiry/rotation/revocation custodian, protected branch/reviewer and ambiguous-PR responder. No token value. | Use a dedicated test repository; no GitHub writes until approved. |
| BR-01 | `PENDING_OWNER` | `PLANNED` | Account/model and security/data owners approve exact direct model/Region, entitlement/quota, allowed synthetic/evidence data, token/use cap and stop criteria; live smoke evidence only after authorization. | No fallback/cross-Region inference; no live model call until approved. |
| FCAJ-01 | `PENDING_EVIDENCE` | `PLANNED` | Obtain official Project + Requirements text/export, canonical template provenance/revision/license/build conventions, and authorized submission/stamp date. | Do not claim FCAJ compliance, clone a presumed template, or publish before primary evidence. |
| MAINT-01 | `READY_FOR_REVIEW` | `PLANNED` | Independent maintainer records review revision/date/findings for provider lock, Terraform roots, package provenance, IAM/source mapping and runtime constraints before any plan gate. | Review can be performed offline; until recorded, the deployment gate remains closed. |

### Evidence-state rules

- `PLANNED`: evidence collection is defined but has not occurred.
- `PENDING_LIVE`: authorized live evidence is still required; no current live AWS/GitHub/Bedrock evidence exists.
- `COLLECTED`: actual evidence exists and is referenced in the restricted evidence location; use only for facts directly observed.
- `REVIEWED`: a named independent reviewer has reviewed the collected evidence and recorded disposition.

No row is `CLOSED` in this snapshot. The project has offline source/test evidence, but none of that closes owner approvals or live evidence gates. `PENDING_EVIDENCE` applies to FCAJ primary-source inputs; evidence status is kept separately as `PLANNED`.
