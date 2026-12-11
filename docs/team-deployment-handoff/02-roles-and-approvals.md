# 02 — Roles, decisions, and approval gates

## Role assignment model

Assign actual people/groups using the organization’s approved change process. The repository names no authorized individual. One person may hold more than one technical role only if policy permits, but the `Technical executor` and `Independent approver` for a plan/change must remain separate. Do not assume the project requester or any teammate has account, data, GitHub, risk, or publication authority.

| Role | Responsibilities and decisions | Evidence to provide | May do without another gate | Must escalate / obtain separate approval for |
|---|---|---|---|---|
| Technical executor | Prepare clean approved revision; run local checks; package source; configure approved values; perform only explicitly authorized Terraform/test steps. | Revision/hash, tool versions, sanitized check output, change log, action timestamps. | Offline source review and local tests; draft non-secret configuration. | Cloud identity use, init/state operations, plan/apply, live triggers, writes, cleanup, replay/redrive. |
| Independent approver | Independently inspect source/provider lock, backend and saved plan; verify target, IAM, resources, replacements, budget, guardrails and rollback. | Reviewer identity/role, exact source revision and plan identity, findings, disposition, time and approval reference. | Read-only review of the approved artifacts. | Cannot approve own execution where separation is required; cannot authorize scope beyond delegated authority. |
| AWS account owner | Select target account/environment and Region; identify authorized principals, service constraints, stop/rollback authority and access method. | Non-secret target and authorization/change-record reference; sanctioned identity verification result. | Authorize only within account owner authority. | IAM provisioning, data residency, spend and production scope outside delegated authority. |
| Terraform state custodian | Identify authoritative state and managed-resource ownership through secret-safe team procedures; decide lineage/migration path with owner; protect backups and restore history. | Attestation of state location/owner/lineage status and exact key decision; no raw state. | Restricted state metadata custody as authorized; coordinate all Terraform operators. | Do not expose state; do not declare absent based on Git ignore; migration/restore/lock release requires explicit change/incident approval. |
| Security/data owner | Approve evidence classification, log/source data sent to Bedrock/GitHub, retention/residency, secret handling, token/KMS controls and residual security risk. | Written data class, allowed-source policy, retention/residency, review record and exceptions. | Review source and proposed controls. | Any real/customer/personal/secret-bearing data use, CMK/security policy exception, or residual risk acceptance. |
| Cost owner / billing responder | Set positive monthly budget and usage assumptions; approve Bedrock/test caps, lab lifetime, notice recipient and response procedure. | Region-specific cost inputs/calculator reference, limit, thresholds, named responder, lab end date. | Review static cost model. | Exceeding approved spend, starting costly tests, changing cap or extending lab. Budget is alert-only. |
| GitHub repository owner | Select isolated test repository/base; set branch protection/reviewers; approve fine-grained identity permissions, token lifecycle and ambiguous PR response. | Repo/base, sanitized protection evidence, permission approval, custodian/expiry/rotation details, recovery owner. | Review generated PRs in approved repo. | Token creation/rotation, GitHub writes, branch rule exceptions, merge/close/reopen/delete, handling ambiguous side effects. |
| Bedrock model/service owner | Confirm exact direct model and Region, entitlement/quota, allowed route, request volume/usage limits and support/stop actions. | Non-secret model ID/Region approval, entitlement/quota reference, usage bounds and synthetic test scope. | Review model client and IAM ARN source. | Live Bedrock calls, alternative/inference profile/cross-Region route, quota requests or data policy exception. |
| Residual risk owner | Accept, further mitigate, transfer to a named accountable party, or block each residual risk; define scope, expiry and compensating control. | Risk ID, named owner/approver, rationale, controls, date/expiry and evidence reference. | Review technical risk records. | Risk acceptance or transfer outside delegated authority; no agent recommendation equals acceptance. |
| FCAJ contact / editorial reviewer | Obtain official requirements/template/license/revision/build/hosting/deadline; review bilingual parity and publication. | Official source/export/contact confirmation, requirement matrix, version/license and human review record. | Offline editorial review against repository facts. | Template reuse, compliance claim, external publication/submission or deadline assertion. FCAJ is a separate track. |

## Current decision snapshot

The normalized snapshot is maintained in [the owner decision register](../planning/phase-h-owner-decisions.md). Status below reflects repository evidence at handoff and must not be promoted by the receiving team without recorded evidence.

| Gate | Current status | Authorized confirmation owner(s) | Minimum closure proof |
|---|---|---|---|
| GOV-01 | `PENDING_OWNER` | AWS account owner + service/change owner | Account/environment, Region, executor, independent approver, scoped window, incident contact, stop and rollback authorities recorded in approved change system. |
| COST-01 | `PENDING_OWNER` | Cost owner + billing responder | Positive approved USD budget, usage/Bedrock cap assumptions, lab lifetime, recipient/responder and cost estimate inputs. |
| STATE-01 | `PENDING_OWNER` | State custodian + infrastructure owner + approver | Secret-safe state/resource provenance; exact migrate-vs-empty-key choice; backend/account/Region/key/IAM/encryption/versioning/retention/backup/recovery decision. |
| RISK-01 | `PENDING_OWNER` | Named risk owner(s) / security owner / repo owner | Written disposition and compensating controls for each material residual; no inference from technical mitigations. |
| GH-01 | `PENDING_OWNER` | GitHub repository owner + credential custodian | Isolated repo/base; endpoint-minimum token permissions/expiry/rotation; branch protection/reviewer and ambiguous-PR owner. No token value. |
| BR-01 | `PENDING_OWNER` | Bedrock model/service owner + security/data owner | Exact direct model/Region, entitlement/quota, data class, token/use/latency caps and stop criteria. |
| FCAJ-01 | `PENDING_EVIDENCE` | FCAJ contact / project editor | Official complete requirements, template provenance/revision/license/build/hosting, submission/stamp requirements and date. |
| MAINT-01 | `READY_FOR_REVIEW` | Independent maintainer | Review provider lock/checksums, runtime/package inputs, Terraform roots, IAM-to-source mapping and reviewed revision; approval is not yet complete. |

## Gate lifecycle — do not conflate states

1. **Planned:** action/evidence defined; no authorization implied.
2. **Owner approved:** named authority records the decision, scope, expiry and conditions in the approved change system.
3. **Evidence collected:** a named collector stores sanitized, traceable evidence in the approved restricted system. Use the exact evidence statuses `PLANNED`, `PENDING_LIVE`, `COLLECTED`, `REVIEWED` as applicable.
4. **Independent review:** named reviewer records disposition on the exact evidence/revision. `READY_FOR_REVIEW` means ready to be reviewed—not approved.
5. **Live verified:** only direct observed account/service evidence after authorized operation; a source file, unit test, report or plan is not live evidence.
6. **Gate closed:** designated decision authority marks closure with the evidence reference; only then may the next ordered gate begin.

## Required sequence and STOP conditions

1. Record role assignments, GOV-01 and incident/stop authority. **STOP** if no authorized account owner, executor, independent reviewer or incident contact exists.
2. Close COST-01, RISK-01, GH-01 and BR-01 for the intended scope. **STOP** if data class, cost cap, GitHub reviewer/recovery process or model route is unknown.
3. Close STATE-01 by state custodian. **STOP** if state ownership/provenance or managed-resource inventory cannot be resolved; do not initialize a new key.
4. Complete MAINT-01 review. **STOP** on unknown provider provenance, package/source mismatch, unreviewed broad IAM or unresolved critical findings.
5. Prepare backend through a separately authorized bootstrap change, then configure the application backend through a reviewed change. **STOP** on identity/key/lineage mismatch or ambiguous migration.
6. Produce a saved plan only under an approved change and backend; independent approver reviews. **STOP** on unplanned resource changes, replacement/deletion, widened IAM, removed `prevent_destroy`, secret output, or incorrect budget.
7. Obtain a separate, explicit apply authorization for the exact plan hash, revision, account, Region, scope and time window. An approved plan alone does not authorize apply.
8. Run synthetic acceptance tests only under a separate test authorization. **STOP** on unexpected GitHub side effect, secret/data concern, destination failure, unresolved marker/queue message, budget threshold, or wrong identity/Region.
9. Review evidence and hand operational ownership to named operators. Workshop publication requires separate FCAJ gate closure.

Do not send credentials, PATs, raw Terraform state/plan, decrypted parameter values, raw customer logs or sensitive screenshots in chat or public documentation. Record only restricted evidence references.
