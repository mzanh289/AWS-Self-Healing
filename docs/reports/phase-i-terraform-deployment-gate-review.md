# Phase I — Terraform and Deployment Gate Review

**Status:** Repository/static review complete; **deployment not authorized**.  
**Baseline:** `main` at `57acd8772f0a5e8e670f81998013bfe99c3002aa`; current Phase A–H edits preserved.  
**Boundary:** No AWS/GitHub/Bedrock API, credentials, state, Terraform `init/plan/apply/destroy`, state migration or remote Git operation.

## 1. Root and state consistency

| Check | Finding | Gate |
|---|---|---|
| Root separation | `terraform/` application and `terraform/bootstrap/` are separate roots. Bootstrap contains S3 state-bucket resources only; it does not depend on an S3 backend to create the bucket. Application references no bootstrap resource. | **PASS — source structure** |
| Backend/circular dependency | Neither root has a backend stanza. Bootstrap begins on its own local state and is not configured to use the bucket it creates. Application root still uses default local backend. | **NOT ADOPTED** — owner must approve bootstrap and separate state keys. |
| Terraform version | Both roots now require `>=1.10.0`, satisfying native S3 lockfile minimum. Local Terraform binary observed: v1.17.3. | **PASS — version contract**; does not prove migration safety. |
| Provider constraints | Both require AWS provider `~>5.0`; application also requires Archive `~>2.4`. Bootstrap lock file currently carries AWS 5.100.0 and an unused Archive 2.8.1 selection copied from application lock. Extra unused selection is harmless but could be cleaned only through approved provider-lock maintenance. | **PASS — declared constraints**; no init run. |
| Provider configuration | Each root configures AWS provider region from its own required `aws_region` input. No profile/account is hard-coded. | **PASS — static**; target account and effective principal unknown. |
| Duplicate ownership | Bootstrap manages only proposed state bucket and its controls; application manages runtime/event/security resources. No same Terraform resource address/configuration is duplicated across roots. | **PASS — static**; no state inspection, so pre-existing external ownership is unknown. |
| Lockfile | Root lockfiles exist; bootstrap has the unused Archive entry above. Version checksums remain committed in existing files. | **PARTIAL**; no provider refresh/download or init was allowed. |
| State provenance | App root has no remote backend; `.gitignore` excludes local state and `.terraform/`. Whether state exists elsewhere/on operator workstation and whether old state contains sensitive values is unknown. | **BLOCKED** until state custodian attests. Never infer absence from Git. |
| New backend key vs migration | Must be chosen from state provenance: migrate only identified matching state with protected backup; initialize a new empty key only after state owner attests no pre-existing managed stack; otherwise block. | **PENDING OWNER DECISION**; no state read. |
| Bootstrap validation | `terraform -chdir=terraform/bootstrap fmt -check -recursive` passes. `validate` would require provider schema initialization; `init` is forbidden here. | **NOT VALIDATED**; do not claim HCL/provider-schema validation. |

## 2. Bootstrap S3 controls and risks

Bootstrap source defines one bucket (`force_destroy=false`, `prevent_destroy=true`), versioning, default SSE-S3, all four public-access block settings, bucket-owner-enforced object ownership, and a deny-insecure-transport bucket policy. Name validation requires lowercase alphanumerics/hyphens and 3–63 characters and rejects known S3-reserved prefixes/suffixes. No state bucket exists based on any evidence collected here.

**Residuals / owner review:**

- Bucket must be globally unique; offline validation cannot prove availability or account/S3 compatibility.
- No lifecycle expiry is set: good until retention is chosen, but cost and old-version retention can accumulate. Owner must set a retention/recovery policy before production use.
- No MFA Delete, access logging, or CloudTrail configuration is defined by this root. Decide whether account-level audit standards require additional controls; do not assume bucket policy alone provides full auditability.
- Bootstrap/deployment IAM is not provisioned. Admin must define separate roles and exact permissions. Bootstrap permissions need bucket/control-plane operations; app deploy role needs object operations on exact state key and `.tflock`, not permission to alter/destroy bucket controls.
- `use_lockfile=true` native backend locking requires Terraform >=1.10 and S3 state/lock object access. Lock acquisition/release and restore have not been exercised.
- Versioning is not a restore test or protection from privileged deletion. Isolated restore rehearsal is recommended before production-state migration.

## 3. Runtime IAM permission-to-code review

| Principal/resource | Terraform grant | Matching source/use | Assessment / residual |
|---|---|---|---|
| Lambda trust | `lambda.amazonaws.com` assume-role document for two execution roles | Both resources are Lambda functions. | Narrow service trust; deployed role trust/effective account controls unverified. |
| Demo Lambda | `logs:CreateLogStream`, `logs:PutLogEvents` on its log-group stream ARN only | Demo writes logs; no other AWS client/service use. | Least-privilege intent. CloudWatch log group does not specify a customer-managed KMS key. |
| Orchestrator logging | `logs:CreateLogStream`, `logs:PutLogEvents` on Orchestrator group only | `StructuredLogger` writes sanitized structured stages. | HCL scope is narrow; runtime log contents and service encryption policy not live verified. |
| Demo log retrieval | `logs:FilterLogEvents` on demo group and descendants | `evidence.py`/handler collection invokes CloudWatch Logs filtering. | Matches code need; bounds/redaction are application controls, not IAM isolation. |
| GitHub token | `ssm:GetParameter` on one computed SSM parameter ARN | `github_client.load_github_token()` calls GetParameter with decryption. Token resource/value is not defined in app Terraform. | No token value in IaC; SSM key/KMS and state history unknown. CMK path requires key-policy/permission review; no explicit `kms:Decrypt` grant is present in this policy. |
| Incident coordination | `dynamodb:GetItem`, `PutItem`, `DeleteItem`, `UpdateItem` on exact table ARN | `coordination.py` does consistent `get_item`, conditional `put_item`, phase updates and delete/release. | Actions match adapter. No `Scan`, `Query`, `BatchWrite`, or table management grant. Live conditional semantics/IAM not checked. |
| Model invocation | `bedrock:InvokeModel` on `local.bedrock_model_arns` | `model_client.py` invokes Converse against direct configured model; response is validated. | Exact selected model ARN intent, no wildcard/stream action. Availability, Region and effective grant unresolved. |
| EventBridge → Orchestrator | Lambda resource permission `lambda:InvokeFunction`, principal `events.amazonaws.com`, exact source rule ARN | EventBridge target invokes Orchestrator. | Scoped HCL permission; not a runtime role grant. Delivery retries/permission behavior not live checked. |
| EventBridge → DLQ | Queue policy allows `sqs:SendMessage` to `events.amazonaws.com`, exact source rule ARN | EventBridge target DLQ receives failed delivery. | Queue has SQS-managed encryption and 14-day retention; no Lambda consumer/receive/delete permissions or replay automation exists. |
| SNS/Budget/alarms | No Lambda IAM grant needed for declared alarm actions; SNS topic/email subscription, Budget and metric alarms are resource definitions. | CloudWatch alarm actions publish to SNS; Budgets sends email alerts. | SNS KMS key is not configured in HCL; alerts contain operational metadata, but security owner decides if CMK is required. Subscription/actual delivery/cost is unverified. Budget is not a hard spend cap. |
| Deployment operator | No deployer/bootstrap role is created by either root. | Terraform deploy operations are external operator actions. | Keep separate from Lambda runtime. Account admin must define least privilege and bounded `iam:PassRole`; exact policy requires plan/account review. |

**Network/data boundary:** no VPC, NAT, egress policy, PrivateLink or destination allowlist is defined. Lambda outbound connectivity to AWS service endpoints and GitHub is not account-verified. Evidence sent to Bedrock/GitHub is bounded and redacted by code but still governed by owner data-classification approval.

## 4. Cleanup, persistence and rollback classification

| Class | Resources | Lifecycle/retirement guidance |
|---|---|---|
| Stack-managed, generally ephemeral (except retained log content) | Two Lambda functions; two log groups; five CloudWatch alarms; EventBridge rule/target/invoke permission; SNS topic/email subscription; AWS Budget. | These are managed by application root. Retained logs may contain incident evidence; owner approves retention/export. Do not assume ordinary `terraform destroy` can remove these while protected resources remain in the same destroy plan. Use a separately reviewed staged retirement change. |
| Protected durable incident state | DynamoDB coordination table (TTL, SSE, `prevent_destroy`) and EventBridge SQS DLQ (SSE, 14-day retention, `prevent_destroy`). | Preserve unresolved lease/`pr_create_pending` markers and every DLQ message. No blind replay/purge or protection removal. Owner decides retain vs separate audited retirement after reconciliation. |
| Persistent state/control plane — proposed only | S3 backend bucket in `terraform/bootstrap/` with versioning/encryption/public-access/TLS controls and `prevent_destroy`. | Not provisioned. If adopted, keep it separate from app stack and do not delete while it contains state/versions; state and lock recovery has its own approval path. |
| External/out-of-band | SSM SecureString GitHub token; GitHub repo/branches/PRs; owner email subscription. | Stack cleanup will not necessarily revoke token or resolve PRs. Credential revocation, branch/PR disposition, subscription and data retention are separate owner tasks. |

The canonical safe cleanup procedure is [`workshop/cleanup.md`](../../workshop/cleanup.md). It does not remove `prevent_destroy` or represent teardown as tested.

## 5. Deployment sequence — preparation only

Each numbered AWS/state action requires the specified separate authorization; nothing below has been run.

1. **Confirm account and identity:** owner selects account/Region/environment; named operator confirms identity via sanctioned workflow; independent approver and incident/stop/rollback contacts are named.
2. **Approve backend design:** bucket naming, account/Region, encryption, retention, bootstrap/deploy roles and budget approved. Confirm Terraform >=1.10 and exact bucket/key plan.
3. **Bootstrap backend:** separately authorize the backendless bootstrap root, encrypted local bootstrap state location, exact plan and apply; no `-target`/`-auto-approve`.
4. **Verify backend controls:** use authorized read-only inspection for versioning, SSE, Block Public Access, ownership controls, TLS policy and lifecycle protection; save sanitized evidence.
5. **Approve state provenance:** owner assigns state custodian; establish whether matching local/external state exists, its ownership/lineage and any historical secret implications through secret-safe process. No assumption of absence.
6. **Migrate or initialize:** choose migrate only with verified matching source + encrypted backup + explicit approval; choose empty key only with written no-existing-managed-stack attestation and verified empty destination. If ambiguous, stop.
7. **Rehearse recovery:** before production state migration, test restore/lock contention in an isolated approved environment with synthetic state and cost bound.
8. **Prepare application inputs:** owner supplies non-secret approved variables; GitHub SSM metadata and PAT are configured via secret-safe procedure; exact Bedrock model/Region/quota and data policy are approved.
9. **Review Terraform plan:** authorized operator creates plan after backend approval; independent reviewer checks identity, state key/lineage, every IAM/resource change, model ARN, account/Region, replacements/deletes, Budget and protected table/DLQ. Do not publish plan/state contents.
10. **Separate apply approval:** owner approves exact reviewed saved plan, change window and operator; execution is outside Phase I.
11. **Verify runtime and event path:** inspect package/runtime/handler/env keys, IAM, SNS/Budget, alarms, EventBridge and DLQ via approved read-only evidence; confirm subscription and model route.
12. **Failure simulation and evidence:** use isolated test repository/account, one controlled alarm at a time; validate duplicate, retry, ambiguous PR and manual DLQ recovery; capture sanitized timestamps, no secrets/raw prompt/state.
13. **Cleanup and rollback disposition:** owner decides resources/state retention; review protected-resource retirement separately; revoke GitHub token and reconcile PRs separately; check posted billing. Do not claim service recovery until separately approved change plus independent health check.

## 6. Phase I gate status

| Gate | Status | Required before Phase J |
|---|---|---|
| Static roots/version/provider | **PARTIAL/PASS offline** | Root fmt/validate pass; bootstrap fmt pass; bootstrap validate still unavailable without init. |
| Account/authority/cost | **PENDING OWNER** | Decision record completed and change scope approved. |
| Backend/state | **PENDING OWNER / NOT VERIFIED** | Backend approval, state custodian provenance, migrate-vs-empty-key decision, recovery rehearsal. |
| IAM/security | **STATIC INTENT REVIEWED; EFFECTIVE IAM NOT VERIFIED** | Account admin reviews bootstrap/deployer/runtime permissions and policies. |
| GitHub/Bedrock | **PENDING OWNER / NOT VERIFIED** | Exact repository/token/reviewer and model/data approvals. |
| FCAJ | **BLOCKED / NOT VERIFIED** | Primary requirements/template/deadline needed; independent of AWS gate. |
| Live deployment/test | **NOT STARTED / NOT AUTHORIZED** | Separate approved plan/apply/test authority. |
