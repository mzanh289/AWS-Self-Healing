# Phase M & O — Final Readiness and Workshop Development

**Checkpoint:** 2026-12-11. **Repository:** `main`, HEAD `57acd8772f0a5e8e670f81998013bfe99c3002aa`. **Disposition:** Offline readiness improved; AWS deployment and FCAJ publication remain blocked. Worktree remains intentionally uncommitted. This phase did not access AWS, GitHub, Bedrock, Terraform state, credentials or remote services; did not run Terraform `init`, `plan`, `apply` or `destroy`; and did not publish a website.

## Executive disposition

- **Phase M — Deployment preparation:** `PARTIALLY READY — OWNER/EVIDENCE GATES OPEN`. The canonical decision snapshot and 22-case acceptance matrix are prepared. No live deployment is authorized or evidenced. The application Terraform root still uses the local backend by default; bootstrap is only a proposal and must not be initialized until state provenance/backend decisions are closed.
- **Phase O — Workshop:** `IMPLEMENTED — LOCAL PREVIEW ONLY`. Fifteen source-backed bilingual lessons now have navigable local HTML preview pages/sections and paired guided offline exercises. This is not the official FCAJ template, is not published, and does not claim compliance. Official rules/template/deadline and a human bilingual parity review remain outstanding.
- **Verification:** Current offline suite `225 passed` / `19 pytest modules`. Application Terraform `fmt -check -recursive` and `validate` passed; bootstrap root format check passed only. No bootstrap `validate`, Terraform initialization/plan, AWS tests, live Bedrock/GitHub calls, cost evidence, or state verification were performed.

## Work completed

### Phase M — readiness package

1. Reconfirmed branch/HEAD/worktree; preserved all pre-existing Phase A–L changes and ignored ZIP artifacts. No commit, reset, cleanup, push or remote operation.
2. Re-read deployment, post-deployment, dual-queue failure recovery, security and cost runbooks alongside the existing state/backend, owner decision and tracker documents. Reviewed Orchestrator pipeline, DynamoDB lease, GitHub client, Bedrock adapter, patch validator, IAM, EventBridge and operational alarm HCL.
3. Added a normalized decision/evidence snapshot for exactly `GOV-01`, `COST-01`, `STATE-01`, `RISK-01`, `GH-01`, `BR-01`, `FCAJ-01`, `MAINT-01` to [the owner decision register](../planning/phase-h-owner-decisions.md). Current statuses are respectively `PENDING_OWNER`, `PENDING_OWNER`, `PENDING_OWNER`, `PENDING_OWNER`, `PENDING_OWNER`, `PENDING_OWNER`, `PENDING_EVIDENCE`, `READY_FOR_REVIEW`; no row is `CLOSED`. Evidence status is tracked separately using `PLANNED`, `PENDING_LIVE`, `COLLECTED`, `REVIEWED`.
4. Added [the 22-case deployment acceptance and evidence matrix](../planning/phase-m-deployment-acceptance-matrix.md). It covers identity/state/plan/IAM, package/runtime, both distinct failure queues and destination-delivery failure alarms, lease contention/expiry, ambiguous PR, redaction/data, Bedrock/schema/patch, GitHub review, post-merge health, SNS/budget/cost, rollback and cleanup. Every test evidence status remains `PLANNED`.
5. Linked the controlled deployment runbook to the required ordered gates: owner decisions → config prep → independent source/state review → approved backend setup/migration → independent saved-plan review → separate explicit deployment authorization → deployment → tests → evidence review. The runbook remains instructional, not authorization.

### Phase O — local workshop implementation

1. Added a dependency-free build script [`scripts/build_workshop_site.py`](../../scripts/build_workshop_site.py) that renders the existing 15-lesson bilingual Markdown source into a standalone local preview at [`workshop/site/index.html`](../../workshop/site/index.html).
2. Preview includes responsive editorial styling, lesson navigation/search, source references, expected-vs-observed labels, explicit PR-not-recovery and not-FCAJ-template boundaries, and 15 paired Vietnamese/English offline guided exercises. No live AWS actions or fabricated screenshots are included.
3. Added [`tests/test_workshop_site.py`](../../tests/test_workshop_site.py) to verify 15 lesson sections/navigation/labs, language labels, non-live/FCAJ scope copy and local link targets.
4. Updated workshop README/content map, testing guide, evidence checklist and root README to describe the local preview accurately. Markdown remains the editable source of truth.
5. The source Mermaid diagram and existing project-based module coverage remain. The site does not include a fabricated AWS deployment diagram, console capture, feedback form or self-assessment claiming official approval.

## Offline verification evidence

| Check | Result | Scope/limits |
|---|---|---|
| `python -m pytest -p no:cacheprovider -o addopts= --tb=short` using existing `.venv` | PASS — 225 passed / 19 modules | Local unit/fake/static contracts; no cloud/external calls. |
| `terraform -chdir=terraform fmt -check -recursive` | PASS | Format only. |
| `terraform -chdir=terraform validate` | PASS | Application root only; no init/plan or account verification. |
| `terraform -chdir=terraform/bootstrap fmt -check -recursive` | PASS | Bootstrap format only; not initialized or validated. |
| `python -m py_compile scripts/build_workshop_site.py` | PASS | Builder syntax; does not validate browser rendering in every browser. |
| `python scripts/build_workshop_site.py` | PASS — generated 15 lesson sections | Local preview generation only. |
| Workshop site contract | PASS as part of 225 tests | Confirms source-derived structural/navigation/local-link and scope conditions. |

Final repository hygiene checks: `git diff --check` passed; a local Markdown link sweep scanned 62 Markdown files with zero broken/out-of-tree links; branch/HEAD remain `main` / `57acd8772f0a5e8e670f81998013bfe99c3002aa`; worktree remains dirty with prior-phase modifications and artifacts preserved. No commit/push/cleanup occurred. A supplementary PowerShell credential-pattern scan was attempted but the exclusion regex was malformed, so that scan is **not counted as verified**; the project’s prior Phase L scan remains historical only.

## Current gate snapshot

| Gate | Status | Required next action |
|---|---|---|
| AWS account/Region/operator/approver/change window/stop & rollback authority (`GOV-01`) | `PENDING_OWNER` | Owner supplies non-secret, auditable decisions. |
| Positive budget/lifetime/usage assumptions (`COST-01`) | `PENDING_OWNER` | Cost owner sets limit and response owner; later validate actual posted cost/notifications. |
| State provenance/backend/migration (`STATE-01`) | `PENDING_OWNER` | State custodian attests provenance safely; choose exact migration or confirmed empty key. Unknown means stop. |
| Residual reliability/data risks (`RISK-01`) | `PENDING_OWNER` | Named risk owner records disposition, controls and expiry. |
| GitHub repo/token policy/review/recovery (`GH-01`) | `PENDING_OWNER` | Repo owner approves isolated test scope, token metadata, required review and recovery owner. No token value. |
| Direct Bedrock/model/data/cost (`BR-01`) | `PENDING_OWNER` | Account/model and data owners approve model, Region, data class and limits. |
| FCAJ primary requirements/template/deadline (`FCAJ-01`) | `PENDING_EVIDENCE` | Obtain official complete requirements, canonical template provenance/revision/license and official date. |
| Independent provider/source/IAM review (`MAINT-01`) | `READY_FOR_REVIEW` | Named maintainer records the offline review before any Terraform plan gate. |
| Live acceptance tests M-01…M-22 | `PLANNED` | Only after preceding approvals and separate test authorization. |
| Workshop publication / FCAJ compliance | `BLOCKED` | FCAJ primary-source and publication gates remain open; no publication. |

## Important source-backed limits

- The agent produces a branch/commit/PR proposal; it does not merge/apply/deploy or independently prove recovery.
- DynamoDB lease and GitHub operations are not transactional/exactly-once; `pr_create_pending` ambiguity and manual reconciliation remain.
- EventBridge delivery DLQ and Lambda asynchronous failure destination are separate; both require manual per-event reconciliation. Delivery-to-destination failure does not prove a message was durably queued.
- Redaction is heuristic; prompt framing is not a security boundary. Live evidence/model governance requires owner approval.
- Budget alerts are not a hard spending cap. No actual price, account free-tier, spend, runtime behavior, SNS delivery or effective IAM is verified.
- No recommendation in the owner register is acceptance. No FCAJ compliance or official-template claim is made.

## Changed files in this phase

- `docs/planning/phase-h-owner-decisions.md`
- `docs/planning/phase-m-deployment-acceptance-matrix.md`
- `docs/runbooks/aws-deployment-runbook.md`
- `scripts/build_workshop_site.py`
- `tests/test_workshop_site.py`
- `workshop/site/index.html` (generated local preview)
- `workshop/README.vi-en.md`
- `workshop/content-map.vi-en.md`
- `workshop/testing.md`
- `workshop/evidence-checklist.md`
- `README.md`
- `docs/planning/end-to-end-completion-tracker.md` (Phase M/O checkpoint to be appended)

Other uncommitted/untracked files from prior phases are preserved and are not attributed to this phase.

## Handoff

**Do not start Phase N deployment execution yet.** First close owner and evidence gates. After those are approved, the authorized team can prepare configuration, review state provenance and backend, run a separately approved plan, obtain a second-person plan review and explicit apply authorization, then execute the acceptance matrix. FCAJ publication remains a separate track pending official source/template/date and human bilingual editorial review.
