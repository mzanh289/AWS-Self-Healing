# Workshop Content Map — Việt / English

**Status:** Source-aligned Markdown preparation only. This is not the FCAJ template website; official requirements, template and full bilingual parity remain unverified.  
**Content rule:** An AWS resource in Terraform means “defined in IaC,” not “deployed.” Fake/local test results must never be labeled live.

## Navigation / Điều hướng dự kiến

| Page / Trang | Mục tiêu tiếng Việt | English objective | Existing authoritative project source | Verification/evidence status |
|---|---|---|---|---|
| 1. Giới thiệu / Introduction | Nêu bài toán, mục tiêu, giới hạn PR-only và an toàn. | Explain the problem, objectives, PR-only boundary and safety. | `lambda/demo/handler.py`; `workshop/README.vi-en.md` | Source-backed; no live demo. |
| 2. Kiến trúc / Architecture | Lần theo event/data/control flow và trust boundaries. | Trace event, data and control flows and trust boundaries. | `terraform/cloudwatch.tf`, `eventbridge.tf`, `coordination.tf`, `operations.tf`; `lambda/orchestrator/handler.py` | Mermaid source diagram exists; formal AWS diagram not yet produced. |
| 3. Điều kiện tiên quyết / Prerequisites | Chốt toolchain, authority, cost and test environment gates. | Establish toolchain, authority, cost and test-environment gates. | `workshop/prerequisites.md`, `workshop/deployment.md` | Owner input still required; no account values. |
| 4. Terraform và state / Infrastructure and state | Hiểu hai Terraform roots, local bootstrap state, proposed remote state and migration gates. | Understand both Terraform roots, local bootstrap state, proposed remote state and migration gates. | `terraform/*.tf`, `terraform/bootstrap/`, `docs/planning/terraform-state-backend.md` | Static source only; bootstrap not initialized/applied. |
| 5. IAM và secrets / IAM and secrets | Đọc IAM scope và cách tách token khỏi Terraform state. | Review IAM scope and separation of the token from Terraform state. | `terraform/iam.tf`, `lambda/orchestrator/github_client.py`, `docs/security.md` | Static policy intent; effective IAM and PAT setup unverified. |
| 6. Đóng gói Lambda / Lambda packaging | Xác định runtime, handler, archive input/exclusions and configuration keys. | Identify runtime, handler, archive inputs/exclusions and configuration keys. | `terraform/data.tf`, `demo_lambda.tf`, `orchestrator_lambda.tf`; `lambda/` | Existing ZIPs checked read-only; deployed runtime not verified. |
| 7. Lỗi và phát hiện / Failure and detection | Giải thích env-var typo, error metric and alarm. | Explain the environment-variable typo, error metric and alarm. | `lambda/demo/handler.py`, `terraform/cloudwatch.tf` | Unit/static evidence only; no AWS invoke/alarm evidence. |
| 8. Event routing / Event routing | Phân biệt EventBridge target-delivery DLQ và Lambda async failure destination, hai delivery-failure alarms. | Distinguish EventBridge target-delivery DLQ and Lambda async failure destination, with separate delivery-failure alarms. | `terraform/eventbridge.tf`, `terraform/operations.tf` | Static IaC only; delivery/retry/DLQ live behavior unverified. |
| 9. Điều phối incident / Incident coordination | Giải thích incident identity, conditional lease, pending marker and limits. | Explain incident identity, conditional lease, pending marker and limitations. | `lambda/orchestrator/incident.py`, `coordination.py`, `terraform/coordination.tf` | Fake-client tests only; DynamoDB behavior not live verified. |
| 10. Thu thập evidence / Evidence collection | Giới hạn logs và GitHub allowlist; giải thích redaction residual. | Bound log and allowlisted GitHub evidence; explain redaction residual risk. | `lambda/orchestrator/evidence.py`, `redaction.py`, `docs/reports/r1-risk-disposition.md` | Offline tests only; data governance pending. |
| 11. Bedrock analysis / Phân tích Bedrock | Nêu prompt boundary, schema and bounded retry/output. | Explain prompt boundaries, schema and bounded retries/output. | `lambda/orchestrator/prompt.py`, `model_client.py`, `response_validation.py` | Fakes only; model access, quality, cost and data policy unverified. |
| 12. Patch validation / Kiểm định patch | Theo dõi allowlist and exact Terraform env assignment restriction. | Trace the allowlist and exact Terraform environment-assignment restriction. | `lambda/orchestrator/patch_validation.py`; `tests/test_patch_validation.py` | Offline tests; not a Terraform semantic validator. |
| 13. PR and human review / PR và human review | Mô tả branch/commit/PR lifecycle, ambiguity handling and reviewer role. | Describe branch/commit/PR lifecycle, ambiguous outcomes and reviewer role. | `lambda/orchestrator/github_client.py`, `handler.py`; `docs/reports/r1-risk-disposition.md` | Fake GitHub only; branch protection and actual PR unverified. |
| 14. Kiểm thử, kết quả và xử lý lỗi / Testing, results and troubleshooting | Phân biệt tests offline, expected results and live evidence. | Distinguish offline tests, expected results and live evidence. | `workshop/testing.md`, `docs/troubleshooting.md` | Phase J verification is recorded in `docs/reports/phase-j-completion-report.md`; no AWS E2E or live service proof. |
| 15. Cleanup, tự đánh giá, chia sẻ / Cleanup, self-assessment and sharing | Cảnh báo protected resources, quy trình decommission và phản hồi người học. | Warn about protected resources, decommission process and learner feedback. | `workshop/cleanup.md`, `workshop/evidence-checklist.md` | No cleanup executed; self-assessment/feedback content and channel not built. |

## Required lesson format / Định dạng bắt buộc cho mỗi bài

Each final lesson should include matching Vietnamese and English sections for:

1. Learning objectives / Mục tiêu học tập.
2. Prerequisites and safety/cost warning / Điều kiện tiên quyết, cảnh báo an toàn và chi phí.
3. Numbered action steps, with exact file/console/CLI context / Các bước thao tác có đánh số.
4. Code or script attachment references / Tham chiếu code/script đính kèm.
5. Expected output clearly labeled `EXPECTED` / Kết quả kỳ vọng, ghi rõ `EXPECTED`.
6. Verification command or observable condition / Lệnh hoặc điều kiện xác minh.
7. Troubleshooting and stop conditions / Xử lý lỗi và điều kiện dừng.
8. Evidence requirements and status label (`OFFLINE`, `LIVE`, `NOT VERIFIED`) / Bằng chứng và nhãn trạng thái.
9. Cleanup boundary and owner approval / Giới hạn cleanup và phê duyệt owner.

## Architecture diagram source and boundaries

The editable detailed diagram is now in `architecture.vi-en.md`; the overview in `README.vi-en.md` remains a Mermaid source reconstructed from Terraform/Python. Retain these distinctions when adapting it:

- **AWS resources defined in IaC:** Demo/Orchestrator Lambda, CloudWatch Logs/alarms, EventBridge rule/target/permission, two distinct SQS failure queues (target-delivery DLQ and Lambda async failure destination), DynamoDB table, SNS operations topic/subscription and AWS Budget.
- **Application components:** event validation, lease and PR-intent coordination, bounded evidence collection, redaction, prompt/model adapter, response/patch validation and GitHub client.
- **External trust boundary:** GitHub API/repository and human reviewers. Bedrock is an AWS-managed model API, but model/data policy is still an explicit governance boundary.
- **Not present as deployed architecture:** VPC, NAT, API Gateway, application S3 bucket, Step Functions, auto-merge, auto-apply or auto-deploy. The state S3 bucket is only an unprovisioned bootstrap proposal.
- **Failure/recovery:** EventBridge target-delivery failure goes to its SQS DLQ; exhausted Lambda async execution failures go to a separate SQS on-failure destination. Delivery-failure alarms cover failed writes to either queue. No consumer/replayer exists; reconcile manually. Agent outcome is a human-reviewed PR, not service recovery.

A formal AWS Architecture Diagram should be derived after the template/layout and actual deployed topology are confirmed; it must not imply live state before deployment.

## Asset and screenshot plan

| Asset | Plan | Status / guard |
|---|---|---|
| Architecture visual | Convert the source-derived Mermaid flow into a clean editable AWS service diagram; include boundary labels and legend for defined/not deployed. | Not produced as an AWS Architecture Diagram yet. |
| Conceptual illustrations | Create original visuals for event detection, lease/coordination and PR review only if the template requires them. | No external screenshot substitution; mark conceptual illustrations. |
| Console screenshots | Capture real account-specific pages only after approved deployment, with timestamps and sensitive identifiers redacted. | Not captured; never fabricate. |
| Terminal outputs | Capture actual offline tests now; live commands only after approval. | Phase J offline result and date/commands are in the completion report; live commands remain unauthorized. |
| Download bundle | Link project Terraform/source scripts at a fixed local revision; exclude state, `.tfvars`, plans, credentials, generated ZIPs unless explicitly reviewed. | Template package limits and required formats unknown. |
| Self-assessment | Draft bilingual questions and answer criteria after official requirements are known; test against actual lessons. | Not built or validated. |
| Feedback/sharing | Add the approved channel/form only when owner supplies it and privacy/retention terms are known. | No channel or form exists in this repository. |

## Website implementation mapping (template pending)

A dependency-free local preview now exists at [`site/index.html`](site/index.html), generated by [`scripts/build_workshop_site.py`](../scripts/build_workshop_site.py) from the 15-lesson Markdown source. It provides navigation/search and paired offline exercise prompts. It is a local, template-independent preview only; it is not published and does not satisfy or claim FCAJ requirements. Rebuild with `python scripts/build_workshop_site.py` from the repository root.

| Website area | Candidate source | Migration note |
|---|---|---|
| Landing / overview | This map; `README.vi-en.md` | Rewrite to exact template landing conventions after provenance verification. |
| Prerequisites / setup | `prerequisites.md`, `deployment.md` | Keep approval gates and no-secret instructions prominent. |
| Lab steps / architecture / verification | `README.vi-en.md`, `testing.md`, `docs/troubleshooting.md` | Split into template navigation; include actual expected output, not invented live results. |
| Security / cost / limitations | `docs/security.md`, `docs/cost-estimation.md`, R1 risk register | Bilingual parity and policy approval still required. |
| Cleanup / evidence / self-assessment / sharing | `cleanup.md`, `evidence-checklist.md`, this asset plan | Protected-resource and deadline rules must remain visible. |
| Downloads | Terraform and source code in repository | Attach only required files, never state/credentials/real tfvars. |

## Current quality gaps

- `lessons.vi-en.md` now provides paired objectives, prerequisites, steps, expected results and troubleshooting labels for 15 lessons; human bilingual parity review remains outstanding, and this does not establish parity across every project document or future website page.
- No page-specific screenshot or image is represented as evidence.
- Expected outputs must be labeled distinctly from observed offline/live outputs.
- The FCAJ sample's exact section requirements and template build conventions remain blocked by missing primary-source access.
