# Evidence Checklist / Danh mục bằng chứng

**Status:** Evidence plan only. Items below are not evidence that deployment, test or workshop website has happened. Mark each result `IMPLEMENTED`, `TESTED OFFLINE`, `LIVE VERIFIED`, `NOT VERIFIED` or `BLOCKED` with date, source and sanitized artifact. Never check a live item from a mock/fixture result.

> [!IMPORTANT]
> Do not capture GitHub PATs, AWS credentials, SSM parameter values, Terraform state/plan contents, raw prompts/model response, sensitive logs, or unapproved account/repository data. Redact account IDs and personal information where policy requires it.

## 1. Offline implementation evidence / Bằng chứng offline

- [ ] Actual current `pytest` output including collected/pass/fail/error/skipped counts. Phase M/O offline run: 225 passed / 19 modules (see Phase M/O completion report).
- [ ] `terraform -chdir=terraform fmt -check -recursive` and `terraform -chdir=terraform validate` output.
- [ ] `terraform -chdir=terraform/bootstrap fmt -check -recursive` output; HCL format does not verify AWS or bootstrap execution.
- [ ] Python syntax/fixture validation output, if run; record actual command and exit status.
- [ ] Offline package manifest/hash and exclusion checks only if regenerated from current source; distinguish from historical hashes and live Lambda execution.
- [ ] Documentation contract checks and repository status/diff check.
- [ ] Local workshop preview build and static HTML contract test: 15 bilingual lesson sections, 15 navigation items, 15 offline exercises, local link targets and non-live/FCAJ boundary labels.

## 2. Source-derived architecture and workshop assets / Kiến trúc và tài sản

- [ ] AWS architecture diagram generated from current Terraform/source, clearly labeled **defined/not deployed** until AWS evidence exists.
- [ ] Original high-quality illustrations and bilingual captions/alt text; no fake AWS console screenshots.
- [ ] FCAJ official template repository/revision/license and full requirements traceability, independently verified. Currently `BLOCKED` because source access failed; obtain PDF/official source first.
- [ ] FCAJ template build/preview and publication. A dependency-free local preview exists at `workshop/site/index.html`, but it is template-independent, unpublished and not evidence of FCAJ compliance.
- [ ] Bilingual Vietnamese/English lesson content, Self-Assessment and Sharing/Feedback after exact FCAJ criteria are verified.

## 3. Live AWS deployment evidence (future, separate approval required)

- [ ] Approval/change record identifies account, Region, operator, approver, cost cap, state backend and rollback owner.
- [ ] Reviewed backend bootstrap and project deployment plans; record only sanitized plan summary; never publish state/plan file.
- [ ] Verified S3 state bucket controls and lock/recovery test, if owner approved backend bootstrap.
- [ ] Verified exact Lambda runtime/handler/package/config without exposing environment values.
- [ ] Verified IAM execution roles/actions/resource ARNs against deployed configuration.
- [ ] Verified DynamoDB table encryption/TTL, both SQS failure queues' encryption/retention and `prevent_destroy` protections, and EventBridge DLQ queue policy.
- [ ] Verified CloudWatch log retention, all eight metric alarms, EventBridge target/permission, Lambda async retry/failure destination, SNS subscription confirmation and Budget limit/notifications.
- [ ] Verified SSM parameter metadata and token rotation ownership without reading/printing decrypted value.
- [ ] Verified Bedrock exact model/Region/quota and sanitized request status/usage under approved evidence policy.
- [ ] Captured Demo failure → alarm → EventBridge → Orchestrator path with timestamp and sanitized correlation ID.
- [ ] Captured expected GitHub branch/commit/PR in approved test repo; no auto-merge/apply/deploy.
- [ ] If separately approved, captured post-human-merge/deploy health verification. A PR alone is not recovery evidence.

All items in section 3 are currently **NOT VERIFIED**. No screenshot or output exists in this repo proving live AWS deployment.

## 4. Failure and recovery evidence (future, approval required)

- [ ] Duplicate/concurrent incident and DynamoDB lease behavior; no exactly-once claim.
- [ ] Bedrock timeout/throttling/invalid JSON and unsafe/oversized patch rejected.
- [ ] GitHub changed content, stale branch, rate limit and PR create after-effect timeout.
- [ ] EventBridge delivery DLQ and Lambda async retry/failure destination each inspected/reconciled; any redrive separately authorized, never blind.
- [ ] `pr_create_pending` marker remains until positive reconciliation or owner-authorized manual disposition.
- [ ] Cost stop conditions, alarm notifications, runbook escalation and rollback responsibility.

## 5. Safe decommission evidence (separate approved change)

- [ ] Required logs and state versions preserved; all leases/markers and GitHub PRs/branches dispositioned.
- [ ] Both failure queues inspected/reconciled; no message was purged/replayed blindly.
- [ ] GitHub token revoked separately; SSM/KMS/state handled under approved secret lifecycle.
- [ ] A reviewed lifecycle plan addresses `prevent_destroy` table and both failure queues without silently weakening protection.
- [ ] Remaining resources and AWS bill checked after charges post.

**Do not submit `terraform destroy` output as cleanup evidence:** `prevent_destroy = true` is set for the coordination table and DLQ, and no safe decommission execution has been authorized or tested. See [safe cleanup guide](cleanup.md).
