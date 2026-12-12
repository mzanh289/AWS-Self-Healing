# AWS Self-Healing — Deployment & Evidence Handover Report

- **Date (UTC):** `2026-12-11` (Local: `2026-12-11` – `2026-12-12 +07:00`)
- **Repository Revision (`main`):** `f7fe09b371d4f561f6ea476184581d31005d32d3`
- **Target AWS Region:** `us-east-1` (`N. Virginia`)
- **Deployer Identity:** IAM User `terraform-deployer` (Account ID redacted in all evidence)
- **Isolated Test Repository:** `PhucTien2103/AWS-Self-Healing` (base branch `main`, branch protection enabled)
- **Terraform State Backend (S3):** Bucket `sh-tfstate-phuctien-us-east-1-2026`, Key `aws-self-healing/lab/terraform.tfstate`, `encrypt=true`, `use_lockfile=true`
- **SSM Parameter Path:** `/self-healing-agent/github-token` (`SecureString`, default `alias/aws/ssm`)
- **Budget Limit:** `$10 USD/month` (SNS alert email confirmed)
- **Overall Status:** **Deployment & Live AWS → GitHub PR Pipeline Verified (26 Evidence Screenshots Collected; `M-14` Bedrock Live Blocked by AWS Account Quota = `0.0`, `M-17` Live AWS → GitHub PR Verified via `MODEL_MODE=mock` & Restored to `bedrock`)**

---

## 1. Evidence Register (`10-evidence-and-handover.md`)

All screenshots below are stored locally in `evidence/` (excluded from Git via `.git/info/exclude`) and verified free of secrets, PATs, AWS Access Keys, raw `tfstate`, and unredacted Account IDs.

| Evidence ID | Related Test / Gate | What It Proves | Status | Result | Artifact File |
|---|---|---|---|---|---|
| `H-OFF-01` | Offline Pytest | Python 3.12.5, 225/225 unit/contract tests passed across 19 modules | `COLLECTED` | **PASS** | `H-OFF-01_pytest-pass.png` |
| `H-OFF-02` | Offline Terraform | Terraform `v1.17.3` (`>=1.10.0`), `fmt -check` (app & bootstrap) and `validate` (app) passed | `COLLECTED` | **PASS** | `H-OFF-02_terraform-validate.png` |
| `H-PKG-01` | Package Integrity | Deterministic Lambda ZIPs built cleanly (`demo_lambda.zip`, `orchestrator_lambda.zip`), CRC/source parity & full SHA-256 recorded | `COLLECTED` | **PASS** | `H-PKG-01_lambda-zip-sha256.png` |
| `H-LIVE-16` | `M-16` / `GH-01` | Isolated test repo `main` branch protection enabled (PR + 1 required approval) | `COLLECTED` | **PASS** | `H-LIVE-16_M-16_github-branch-protection.png` |
| `H-LIVE-16` | `M-16` / `GH-01` | Fine-grained PAT scoped to single repo with least privilege (`Contents R/W`, `Pull requests R/W`, `Metadata R`) | `COLLECTED` | **PASS** | `H-LIVE-16_M-16_github-token-permissions.png` |
| `H-GH-01` | `GH-01` / SSM | SSM `SecureString` parameter `/self-healing-agent/github-token` provisioned in `us-east-1` (value hidden) | `COLLECTED` | **PASS** | `H-GH-01_ssm-github-token-securestring.png` |
| `H-LIVE-01` | `M-01` / `GOV-01` | AWS CLI authenticated as dedicated IAM user `terraform-deployer` in `us-east-1` (Account ID redacted) | `COLLECTED` | **PASS** | `H-LIVE-01_M-01_aws-identity.png` |
| `H-LIVE-02` | `M-02` / `STATE-01` | Bootstrap S3 state bucket `sh-tfstate-phuctien-us-east-1-2026` created (`6 added, 0 changed, 0 destroyed`) with versioning, AES256, Public Access Block, TLS-only policy | `COLLECTED` | **PASS** | `H-LIVE-02_M-02_state-bucket-bootstrap.png` |
| `H-STATE-01` | `M-02` / `STATE-01` | App root initialized against S3 remote backend with `encrypt=true` and `use_lockfile=true` | `COLLECTED` | **PASS** | `H-STATE-01_M-02_app-backend-s3-init.jpg` |
| `H-PLAN-01` | `M-03` | Saved Terraform plan (`deployment-lab.tfplan`): `27 to add, 0 to change, 0 to destroy`, S3 state lock acquired/released cleanly | `COLLECTED` | **PASS** | `H-PLAN-01_M-03_terraform-plan.png` |
| `H-APPLY-01` | Apply Gate | Applied reviewed plan: `27 added, 0 changed, 0 destroyed` across Lambda, DynamoDB, SQS, EventBridge, CloudWatch Alarms, SNS, Budget (Account IDs redacted) | `COLLECTED` | **PASS** | `H-APPLY-01_terraform-apply.png` |
| `H-LIVE-19` | `M-19` | SNS email subscription confirmed (`Subscription confirmed!`, Account ID redacted) | `COLLECTED` | **PASS** | `H-LIVE-19_M-19_sns-confirmed.png` |
| `H-LIVE-05` | `M-05` | Controlled synthetic invoke of `aws-self-healing-agent-demo` produced expected `KeyError: 'REQUIRED_BUCKET'` | `COLLECTED` | **PASS** | `H-LIVE-05_M-05_demo-lambda-error.png` |
| `H-LIVE-06` | `M-06` | CloudWatch Alarm `aws-self-healing-agent-demo-errors` transitioned `OK -> ALARM` and EventBridge triggered Orchestrator Lambda (`0` messages in EventBridge DLQ) | `COLLECTED` | **PASS** | `H-LIVE-06_M-06_cloudwatch-alarm-triggered.png` |
| `H-LIVE-04/08/19` | `M-04`, `M-08`, `M-19` | Verified Orchestrator Lambda (`python3.12`, `120s`, `256MB`), DynamoDB (`ACTIVE`, SSE `ENABLED`, `PAY_PER_REQUEST`), all 8 CloudWatch Alarms, and `orchestrator-async-failures` alarm triggering after 2 async retries exhausted (distinct from EventBridge DLQ) | `COLLECTED` | **PASS** | `H-LIVE-04-08-19_M-04-M-08-M-19_resources-and-8-alarms.png` |
| `H-LIVE-04` | `M-04` (AWS Console UI) | AWS Lambda Console (`us-east-1`) showing both live Python 3.12 functions (`aws-self-healing-agent-demo` and `aws-self-healing-agent-orchestrator`) | `COLLECTED` | **PASS** | `H-LIVE-04_M-04_aws-console-lambdas.png` |
| `H-LIVE-19` | `M-19` (AWS Console UI) | AWS CloudWatch Console (`us-east-1`) showing all 8 deployed alarms with `Actions enabled` and live states | `COLLECTED` | **PASS** | `H-LIVE-19_M-19_aws-console-8-alarms.png` |
| `H-LIVE-10` | `M-08`, `M-10` (AWS Console UI) | AWS SQS Console (`us-east-1`) showing both distinct `SSE-SQS` encrypted queues (`async-failure-dlq`: 1 message, `eventbridge-dlq`: 0 messages) | `COLLECTED` | **PASS** | `H-LIVE-10_M-10_aws-console-sqs-queues.png` |
| `H-LIVE-11` | `M-11` (AWS Console UI) | AWS DynamoDB Console (`us-east-1`) showing `aws-self-healing-agent-incident-coordination` (`Active`, `On-demand`, partition key `incident_id`) | `COLLECTED` | **PASS** | `H-LIVE-11_M-11_aws-console-dynamodb-table.png` |
| `H-COST-01` | `M-19` / `COST-01` (AWS Console UI) | AWS Budgets Console showing `aws-self-healing-agent-monthly-cost` (`$10.00/month`, `Healthy`, `$0.00` spent, `Thresholds: OK`) | `COLLECTED` | **PASS** | `H-COST-01_M-19_aws-console-budget.png` |
| `H-LIVE-02` | `M-02` (AWS Console UI) | AWS S3 Console showing remote state bucket `sh-tfstate-phuctien-us-east-1-2026` in `us-east-1` | `COLLECTED` | **PASS** | `H-LIVE-02_M-02_aws-console-s3-bucket.png` |
| `H-LIVE-03` | `M-03` / IAM (AWS Console UI) | AWS IAM Console showing both least-privilege Lambda roles (`aws-self-healing-agent-demo-role`, `aws-self-healing-agent-orchestrator-role`) | `COLLECTED` | **PASS** | `H-LIVE-03_M-03_aws-console-iam-roles.png` |
| `H-LIVE-04` | `M-04` / Logs (AWS Console UI) | AWS CloudWatch Logs Console showing both log groups (`demo`, `orchestrator`) with `1 week` retention | `COLLECTED` | **PASS** | `H-LIVE-04_M-04_aws-console-log-groups.png` |
| `H-LIVE-06` | `M-06` (AWS Console UI) | AWS EventBridge Console showing `aws-self-healing-agent-demo-alarm-rule` (`Enabled`, ARN Account ID redacted) | `COLLECTED` | **PASS** | `H-LIVE-06_M-06_aws-console-eventbridge-rule.png` |
| `H-LIVE-14` | `M-14` / `BR-01` | Bedrock Converse (`amazon.nova-lite-v1:0` in `us-east-1`) | `PENDING_LIVE` | **BLOCKED (AWS Bedrock On-Demand Quota = `0.0`; Support Case `179701500300797` declined temporarily)** | Awaiting AWS account history/quota > 0 |
| `H-LIVE-17` | `M-17` (Live AWS → GitHub via `MODEL_MODE=mock`) | End-to-end live AWS alarm → EventBridge → Orchestrator → GitHub PR `#1` opened on `PhucTien2103/AWS-Self-Healing` (`Review required`, unmerged) | `COLLECTED` | **PASS (Mock Model Mode)** | `H-LIVE-17_M-17_github-pr-list-mock-mode.png` |
| `H-LIVE-17` | `M-17` (Live Diff via `MODEL_MODE=mock`) | Validated Terraform patch diff (`terraform/demo_lambda.tf`: `- REQUIRED_BUKET` → `+ REQUIRED_BUCKET`, `+1 -1` on deterministic branch `agent/incident-lambda-env-20261212t041821z-eebb2471`) | `COLLECTED` | **PASS (Mock Model Mode)** | `H-LIVE-17_M-17_github-pr-diff-mock-mode.png` |

---

## 2. Key Technical Findings & Operational Notes for Handover

1. **AWS SSM Reserved Prefix Catch (Resolved):**
   - AWS SSM Parameter Store rejects any parameter name starting with `/aws` (even with a leading `/`, returning `No access to reserved parameter name`).
   - Used `/self-healing-agent/github-token` instead of the default `/aws-self-healing-agent/github-token` via `terraform/terraform.tfvars` (no Terraform HCL changes required). Verified live: Orchestrator successfully decrypted the token and fetched 3 allowlisted files from GitHub (`EVIDENCE_COLLECTED` stage succeeded).
2. **End-to-End Pipeline Proof Up to Bedrock Boundary:**
   - Orchestrator CloudWatch logs confirmed: `RECEIVED` -> `VALIDATED` (DynamoDB lease acquired) -> `EVIDENCE_COLLECTED` (11 Demo log lines + 3 GitHub files read) -> `MODEL_INVOKED` -> retried 2 times automatically -> routed to Lambda async failure destination SQS (`aws-self-healing-agent-orchestrator-async-failures` alarm triggered while `eventbridge-dlq-messages` remained `OK`).
3. **Remaining Blocker — AWS Account-Level Bedrock Quota (`BR-01` / `M-14`):**
   - `aws service-quotas list-service-quotas --service-code bedrock --region us-east-1` confirmed all on-demand quotas for `Amazon Nova Lite` (and all other on-demand models) are set to `0.0` on the account.
   - AWS Support Case `179701500300797` returned an automated temporary decline (*"We are unable to approve your request at this time. Accessibility is subject to change automatically as time passes."*).
4. **Live End-to-End AWS → GitHub PR Verification (`M-17` via `MODEL_MODE=mock`):**
   - To verify the remaining live AWS → GitHub write boundary despite the `0.0` Bedrock quota, `MODEL_MODE` was temporarily switched to `"mock"` (built-in `MockModelClient`), `aws-self-healing-agent-demo` was invoked once, and the full live AWS pipeline (`Demo Lambda -> CloudWatch Alarm -> EventBridge -> Orchestrator Lambda -> DynamoDB Lease -> SSM Token -> GitHub API`) opened **PR #1** (`fix(aws-self-healing-agent-demo): align environment variable (20261212t041821z-eebb2471)`) with exact `+1 -1` patch on `terraform/demo_lambda.tf` (`Review required`, unmerged).
   - `MODEL_MODE` is restored back to `"bedrock"` immediately after the test so live AWS configuration stays 100% aligned with Terraform HCL.
5. **Next Step When AWS Lifts Bedrock Quota (`> 0`):**
   - Run `M-14` Bedrock Converse smoke test (`STATUS: 200`) and trigger one final live Bedrock PR run to replace the mock-mode note.
