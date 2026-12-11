# 10 — Evidence register and operational handover

This file is a fillable schema; it does not claim approvals or evidence exist. Store evidence in the organization’s restricted, durable change/evidence system. This repository is not the evidence vault.

## Evidence handling rules

- **Offline evidence** proves local source/test/static checks only. It cannot show AWS deployment, effective IAM, account behavior, live model or GitHub outcomes.
- **Live evidence** is collected only after explicit authorization in the approved account/Region and must identify the exact source SHA/change/test, timestamp, operator and sanitized observation.
- Evidence statuses are exactly `PLANNED`, `PENDING_LIVE`, `COLLECTED`, `REVIEWED`. Set `COLLECTED` only when actual evidence exists at an approved reference; `REVIEWED` only after named independent reviewer records disposition. For decision status use only `PENDING_OWNER`, `PENDING_EVIDENCE`, `READY_FOR_REVIEW`, `BLOCKED`, `CLOSED` in the owner register.
- Never place AWS credentials, GitHub PAT, decrypted SSM value, raw Terraform state/plan, full queue body, raw prompt/model response, personal/customer data, or sensitive screenshot in chat/repo/public report. Restrict raw plan/state to authorized tool custody if policy requires it; broader evidence contains sanitized summaries/references only.
- Redact account/resource IDs and personal data per policy. Do not falsify, backdate, reconstruct or infer a live observation from HCL, mocks or a PR.

## Evidence register template

Create one record per approval, test and operation in the approved restricted tracker, using these fields:

| Field | Required content |
|---|---|
| Evidence ID | Stable ID from the catalog below; never reuse for a different test. |
| What it proves | Narrow, observable statement; distinguish source intent/offline result/live behavior. |
| Decision/test/change ID | Related GOV/COST/STATE/RISK/GH/BR/FCAJ/MAINT gate, M-test and change/incident. |
| Collector | Named role/person who obtained evidence. |
| Reviewer | Named independent reviewer and disposition; no self-approval if separation required. |
| Time | UTC started/observed/reviewed timestamps. |
| Source | Source SHA, Terraform root/provider lock/package SHA or exact account/service source as applicable. |
| Storage location | Restricted organizational reference/URI; not raw evidence in this document. |
| Sensitivity/data class | Classification and handling/retention instructions. |
| Status | `PLANNED`, `PENDING_LIVE`, `COLLECTED`, or `REVIEWED`. |
| Result/notes | Observed facts, pass/fail/exception and next action; no secret material. |

## Evidence catalog

| Evidence ID | Required proof | Current status | Collector / reviewer | Source and storage |
|---|---|---|---|---|
| H-BASE-01 | Branch/HEAD/worktree baseline and approved release source choice; prior modified/untracked/ignored files preserved. | `COLLECTED` (offline handoff inspection) | Receiving executor / independent maintainer to re-check before release | Handoff record; local inspection only. |
| H-OFF-01 | Actual current pytest command/result and test count for approved revision. | `PLANNED` (offline evidence to collect in receiving release workspace) | Executor / maintainer | Restricted CI/change reference; Phase M/O result is 225/19 historical offline evidence. |
| H-OFF-02 | App Terraform format/validate and bootstrap format/validate scope/result. | `PLANNED` (offline evidence to collect for release revision) | Executor / maintainer | Restricted output; app validate does not initialize backend. |
| H-PKG-01 | Lambda builder version/source SHA, members, CRC, source parity and ZIP SHA256 for each artifact. | `PLANNED` (offline package provenance check) | Executor / independent reviewer | Restricted artifact inventory; preserve prior ZIPs. |
| H-PROV-01 | Independent AWS and Archive provider lock/checksum and runtime-source review. | `PLANNED` (MAINT-01 `READY_FOR_REVIEW`) | Independent maintainer | Review record scoped to exact source SHA; offline review, not live evidence. |
| H-GOV-01 | Approved account/environment, Region, executor, approver, window, stop and rollback authority. | `PLANNED` | Account owner / independent reviewer | Approved change system; no credential values. |
| H-COST-01 | Positive budget, usage assumptions, lifetime and billing responder. | `PLANNED` | Cost owner / billing responder | Calculator/approval reference; no invented estimate. |
| H-STATE-01 | Custodian state/resource provenance and migrate-vs-empty-key/backend/backup/recovery decision. | `PLANNED` | State custodian / independent approver | Restricted state metadata reference only; never raw state. |
| H-RISK-01 | Written residual-risk dispositions and controls. | `PLANNED` | Risk owner / security/repo owner | Approved risk/change system. |
| H-GH-01 | Repo/base, endpoint-minimum permissions, branch protection/reviewer, token lifecycle custodian, ambiguous PR responder. | `PLANNED` | Repository owner / credential custodian | Sanitized repo configuration; no token. |
| H-BR-01 | Exact model/Region, entitlement/quota, data class, usage and stop limits. | `PLANNED` | Model/service owner / data owner | Approval record; live proof later if authorized. |
| H-FCAJ-01 | Official requirements/template provenance/revision/license/build/hosting/submission date. | `PLANNED` | FCAJ contact / editorial reviewer | Primary source/export and review record. |
| H-PLAN-01 | Reviewed app plan identity/hash and findings/approval. | `PLANNED` | Executor / independent approver | Sensitive plan in restricted store; sanitized summary only. |
| H-APPLY-01 | Separate apply authorization and exact outcome for approved plan. | `PLANNED` | Owner / executor / approver | Restricted change record. |
| H-LIVE-01…22 | Corresponding acceptance test M-01…M-22 evidence. | `PLANNED` | Per-test executor / independent reviewer | Restricted evidence store; see [07](07-acceptance-testing.md). |
| H-OPS-01 | Runbook ownership, contacts, alarms/SNS, cost responder, queue/PR/state escalation and on-call coverage accepted. | `PLANNED` | Service owner / operational owner | Operational handover sign-off. |
| H-CLEAN-01 | Lab end, retention, protected-resource disposition and future cleanup authority. | `PLANNED` | Resource/service owner / state custodian | Lifecycle change reference. |

`H-BASE-01` is only an offline snapshot of repository metadata, not an approval or release source selection. Evidence catalog `PENDING_LIVE` means required receiving-team evidence has not yet been collected for the selected deployment revision. `COLLECTED` and `REVIEWED` live states are not claimed here.

## Handover completion checklist

### Technical acceptance
- [ ] Accepted release source SHA is clean/reproducible and independently reviewed; current dirty worktree and prior ignored ZIPs have not been mistaken for the release package.
- [ ] Provider lock files/checksums and Lambda source/runtime contract reviewed; deterministic ZIPs verified from exact SHA.
- [ ] State custodian and backend path are documented; bootstrap/app keys separated; migration/recovery and IAM approved.
- [ ] Saved plan reviewed by independent approver; apply authorization is separate, scoped and still valid.
- [ ] Acceptance test results are evidence-backed, including both distinct failure queues and alarms; failures/unknowns have owners.
- [ ] No unexpected resources, broadened IAM, secret leakage, unresolved PR/lease/queue or cost issue remains.

### Operational ownership
- [ ] Named service owner, technical executor, stop authority, incident contact, Terraform state custodian, repo recovery owner, model/data contact and billing responder have accepted duties.
- [ ] On-call/escalation route and lab expiry/extension are documented.
- [ ] Evidence retention, backup, token rotation/revocation and protected resource lifecycle have owners.
- [ ] All open incidents/markers/queue messages/PRs are assigned and explicitly not described as recovered until health criterion passes.

### Separate FCAJ track
- [ ] Official requirements/template/revision/license/build/hosting/attachments/date evidence available.
- [ ] Local preview reconciled to official requirements; bilingual technical editor signed parity/source review.
- [ ] Publication/submission separately approved. No FCAJ compliance claim before closure.

## Handoff acceptance statement template

> I, `<AUTHORIZED_ROLE_OR_TEAM>`, accept operational responsibility for `<APPROVED_ENVIRONMENT>` for the period `<APPROVED_WINDOW_OR_LIFETIME>`, under change `<CHANGE_ID>`. Source revision: `<SHA>`. State custodian/backend reference: `<RESTRICTED_REFERENCE>`. Independent plan review: `<REVIEW_REFERENCE>`. Live acceptance evidence reviewed: `<EVIDENCE_SET_REFERENCE>`. Stop authority: `<ROLE>`. Incident contact/escalation: `<RESTRICTED_REFERENCE>`. Cost/billing owner: `<ROLE>`. Known residual risks and expiry: `<RISK_REFERENCE>`. Unresolved items: `<LIST_OR_NONE>`. This acceptance does not authorize future scope changes, publication, or cleanup beyond the recorded approvals.

This is a template only; no role/person has accepted responsibility at this handoff.
