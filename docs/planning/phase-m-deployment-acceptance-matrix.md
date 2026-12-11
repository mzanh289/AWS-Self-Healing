# Phase M — Deployment Acceptance and Evidence Matrix

**Status:** Prepared offline; no AWS/GitHub/Bedrock calls or Terraform initialization/plan/apply were performed. This matrix defines future acceptance evidence and does not authorize execution. Each live row starts `PLANNED` and remains blocked until separately approved.

## Gate sequence

`Owner decisions → configuration preparation → independent state/provider/source review → approved backend setup/migration → independent saved-plan review → separate explicit deployment authorization → deployment → controlled acceptance tests → evidence review → workshop publication approval`.

Passing offline checks is not a substitute for any live gate. Unknown state provenance, wrong identity/Region, absent rollback authority, unapproved cost/data path, or missing independent plan reviewer is a hard stop.

## Acceptance criteria

| ID | Domain / test | Acceptance condition | Evidence required | Evidence status |
|---|---|---|---|---|
| M-01 | Target and authority | Account, Region, identities, time window, incident contact, stop/rollback authority match approved change. | Sanitized identity/config evidence and owner approval reference. | `PLANNED` |
| M-02 | State provenance/backend | Custodian attests state/resource ownership; exact migration or empty-key path, separate bootstrap/app keys, locking, retention and restore are approved. | State custodian attestation; sanitized lineage/key decision; backup and recovery review. | `PLANNED` |
| M-03 | Terraform plan and IAM | Independent reviewer maps every action/resource; no unexpected replacement/deletion/wildcard/public exposure; guards retained. | Restricted plan reviewed by independent reviewer; public report contains summary only. | `PLANNED` |
| M-04 | Package/runtime | Deployed Lambda runtime, handler, architecture, timeout and package digest match reviewed source artifact. | Sanitized configuration plus archive/hash provenance. | `PLANNED` |
| M-05 | Demo failure path | One explicitly authorized synthetic invoke produces expected failure and correlation timestamp. | Sanitized invoke result and log reference. | `PLANNED` |
| M-06 | Alarm/event routing | Lambda error metric/alarm transition yields only intended EventBridge event and target. | Alarm history, rule/target configuration and correlated request evidence. | `PLANNED` |
| M-07 | EventBridge delivery failure | EventBridge target delivery uses its own SQS DLQ; failed-write-to-that-DLQ metric/alarm is observable. | Approved isolated failure scenario, queue metadata/depth and service metric evidence. | `PLANNED` |
| M-08 | Lambda asynchronous failure | Handler exceptions retry per configured attempt/age policy and exhausted events use separate Lambda on-failure SQS destination. | Invocation configuration, correlated attempts, queue metadata, metric evidence. | `PLANNED` |
| M-09 | Lambda destination delivery failure | Destination write failure metric/alarm is independently observable; do not assume event was queued. | Authorized fault evidence or metric/alert verification and recovery record. | `PLANNED` |
| M-10 | Queue controls and alarms | Both queues have encryption/retention/protection and independent depth alarms; no consumer/replayer is presumed. | Reviewed deployed attributes, alarms and sanitized configuration. | `PLANNED` |
| M-11 | Lease acquisition/contention | Conditional same-incident lease permits one owner; contention fails invocation rather than returning success; expiry/stale owner does not authorize unsafe write. | Sanitized state transitions and correlated retry evidence from synthetic test. | `PLANNED` |
| M-12 | PR-create ambiguity | Durable `pr_create_pending` has no TTL; ambiguous create fails closed; matching open/closed/merged PR is reconciled without duplicate POST. | Repository-owner-reviewed branch/base/SHA/PR state; no token or raw payload. | `PLANNED` |
| M-13 | Evidence/redaction | Only approved bounded sources are collected; known-secret patterns are redacted; evidence is synthetic/approved; heuristic residual risk acknowledged. | Data-owner approval and sanitized evidence inspection. | `PLANNED` |
| M-14 | Bedrock path | Exact direct model/Region/ARN, entitlement/quota and data class are approved; bounded synthetic request returns schema-valid output within approved cost/latency. | Model ID/status/latency/token metadata and sanitized test reference; no prompt/raw response. | `PLANNED` |
| M-15 | Schema and patch rejection | Malformed, duplicate-key, disallowed-path, unsafe or semantically unsupported patches fail closed before any GitHub write. | Regression suite plus approved isolated negative test evidence. | `PLANNED` |
| M-16 | GitHub/IAM/review | Repo-scoped identity can perform only required operations; branch protection and required human reviewer are active; no merge/deploy capability. | Sanitized repository settings and exact effective permission review. | `PLANNED` |
| M-17 | End-to-end proposal | Approved synthetic event creates expected branch/commit/PR only; contents match validated patch; no merge/apply/deploy occurs. | PR URL/number/state, expected diff, timestamps, operator/reviewer reference. | `PLANNED` |
| M-18 | Service recovery | Only after separate human merge/deploy authorization, an independent health criterion passes and is sustained as defined by owner. | Change reference, independent health signal and rollback decision. | `PLANNED` |
| M-19 | Monitoring and notifications | All eight metric alarms route correctly; SNS email confirmed; actual notifications delivered; budget thresholds/recipient are approved. | Alarm inventory/state, SNS confirmation and received notification, budget evidence. | `PLANNED` |
| M-20 | Timeouts/retries/cost | Cumulative workflow duration/lease margin, Lambda timeout, retry volume, model tokens and posted costs remain within approved limits. | Authorized synthetic timing/token observations and billing review after posting delay. | `PLANNED` |
| M-21 | Cleanup/rollback | Rollback and decommission preserve state, DynamoDB lease/pending markers, both queues and PR evidence until reconciled; `prevent_destroy` remains. | Owner-approved plan and disposition record; no destroy during acceptance. | `PLANNED` |
| M-22 | FCAJ publication | Requirements/template/date are primary-source verified; bilingual human review and evidence mapping complete; publication is separately approved. | Official source provenance, reviewed requirement matrix and publication approval. | `PLANNED` |

## Current evidence boundary

- Offline pytest and static Terraform checks are local evidence only; they do not satisfy M-01 through M-22 live criteria.
- `PENDING_LIVE` may be used only after required owner gates are closed and a test is authorized. No row is currently `COLLECTED` or `REVIEWED`.
- Both SQS queues are manual-reconciliation boundaries. A queue message does not prove whether a downstream side effect occurred; no blind replay/purge is an acceptance action.
- A created PR is a proposal, not proof of deployment or service recovery.
