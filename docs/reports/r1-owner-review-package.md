# R1 Owner Review Package — AWS Self-Healing

**Purpose:** Cung cấp hồ sơ để maintainer và project owner đưa ra quyết định đóng R1. Đây là tài liệu review; không có approval nào được giả định hoặc ghi thay owner.  
**Evidence baseline:** [R1 technical closure report](r1-closure-remediation-report.md), [R1 risk disposition](r1-risk-disposition.md), [post-audit remediation plan](../planning/post-audit-remediation-plan.md), [shared integration contract](../planning/shared-integration-contract.md).  
**Status hiện tại:** R1 **PARTIAL**; R1-1 chờ maintainer review, R1-5 chờ owner disposition.

## 1. Executive Summary

- **Hoàn tất offline:** R1-2 Terraform validation, R1-3 Terraform-produced ZIP verification, R1-4 documentation consistency.
- **Còn mở:** R1-1 cần maintainer xác nhận lock file; R1-5 có **13 quyết định risk disposition riêng biệt** cần risk owner ghi nhận. Không quyết định nào được chọn sẵn.
- **R2:** Restricted Offline R2 implementation was authorized; the independent audit later found gaps and current remediation is recorded in [post-R2 remediation report](post-r2-remediation-report.md). The offline scope does not imply risk acceptance, change R1 statuses, or authorize live services/deployment. Project ownership is not split by Person 1/Person 2.
- **AWS deployment:** **NOT READY**. Không có xác minh live AWS/Bedrock/GitHub, effective IAM, tài khoản/Region, token, chi phí, rollback hay approval triển khai.

## 2. R1 Closure Matrix

| Task | Current status | Evidence | Required action |
|---|---|---|---|
| R1-1 — Terraform lock file | **PENDING MAINTAINER REVIEW** | Lock tracked; provider versions/constraints, Windows/Linux `amd64` checksums và chữ ký đã được kiểm tra; fresh-cache readonly init pass. | Maintainer xem diff/checksum/platforms và ghi `APPROVE` hoặc `CHANGES REQUESTED` có tên/ngày. |
| R1-2 — Reproducible Terraform validation | **COMPLETE** trong phạm vi fresh local cache trên Windows | Terraform 1.17.3: fmt, `init -backend=false -lockfile=readonly`, validate pass trong repo và disposable workspace/cache; clean host/CI chưa chạy. | Không còn blocker offline; không diễn giải thành CI hoặc Linux-host run. |
| R1-3 — Terraform-produced Lambda ZIPs | **COMPLETE — OFFLINE, CURRENT SOURCE REGENERATED** | Original R1 package evidence plus current-source Archive Provider 2.8.1 outputs in [post-R2 remediation report](post-r2-remediation-report.md). | Live Lambda runtime smoke test vẫn là deployment gate. |
| R1-4 — Documentation consistency | **COMPLETE — OFFLINE REVIEW** | Maintained docs, contract và các trạng thái R1 đã reconciled; link check pass. | Không còn action R1-4. |
| R1-5 — Risk mitigation/disposition | **PENDING OWNER APPROVAL** | 13 risk decision records tại Section 4; implementation mitigations và residuals có trong [risk register](r1-risk-disposition.md). | Owner chọn riêng `ACCEPT`, `MITIGATE`, `DEFER` hoặc `REJECT` cho từng risk và ghi người/ngày/lý do. |

R1 chỉ được formal-close sau khi R1-1 maintainer decision và toàn bộ R1-5 disposition được ghi nhận. Nếu owner chọn MITIGATE/DEFER, ghi owner, scope restriction, due/exit condition; không đánh dấu đóng chỉ dựa trên khuyến nghị trong hồ sơ này.

## 3. Maintainer Review — R1-1

### Nội dung cần review

`terraform/.terraform.lock.hcl` là file lock do Terraform quản lý: khóa provider versions và checksum để `init` cài cùng provider packages thay vì tự giải phiên bản theo constraint. File đang được Git track. Diff hiện tại thêm đúng hai Linux `h1:` checksums; không đổi provider versions hoặc constraints.

| Provider | Constraint | Version đã khóa | `h1:` — Windows `amd64` (đã có) | `h1:` — Linux `amd64` (đã thêm) | `zh:` archive checksums |
|---|---|---:|---|---|---:|
| `hashicorp/aws` | `~> 5.0` | `5.100.0` | `H3mU/7URhP0uCRGK8jeQRKxx2XFzEqLiOq/L2Bbiaxs=` | `edXOJWE4ORX8Fm+dpVpICzMZJat4AX0VRCAy/xkcOc0=` | 15 |
| `hashicorp/archive` | `~> 2.4` | `2.8.1` | `eehhIUcuegkswQDKArYBAhVV9wQmRVMhyYGaD7kHIj0=` | `KfIRyazppfpvRKIW5URe4sIVRPPdcbtt4ddkYd1Bw3Y=` | 13 |

> [!NOTE]
> Theo lock-change execution record, các `h1:` hiện hữu là Windows `windows_amd64`; hai hash mới là Linux `linux_amd64`. HCL lưu tập checksum, không gắn label platform cạnh từng dòng.

### Bằng chứng đã có

- `git ls-files --error-unmatch terraform/.terraform.lock.hcl`: thành công; file tracked.
- `git diff --numstat -- terraform/.terraform.lock.hcl`: chỉ `2` dòng thêm, `0` xóa. Hai dòng là Linux `h1:`; không có version/constraint change.
- Lock SHA-256 hiện tại: `C75D7FCB3DC7AC935EFC50C7CE2EC17E6B587945FF60CB10E739C5283DB6D700`.
- `terraform providers lock -platform=windows_amd64 -platform=linux_amd64` trong disposable copy: tải AWS `5.100.0` và Archive `2.8.1` cho cả hai platform; Terraform báo packages được **signed by HashiCorp**, mọi checksum đã có trong lock; copy không đổi byte.
- Fresh-cache: `terraform -chdir=<fresh>/terraform init -backend=false -lockfile=readonly` cài cả hai provider và báo HashiCorp signatures. `fmt -check -recursive` và `validate` pass. Đây là fresh cache trên Windows, không phải clean host/CI; Linux package checksum/signature đã xác minh nhưng không chạy trên Linux host.

### Checklist maintainer

- [ ] Xác nhận versions `5.100.0`/`2.8.1` phù hợp với constraints và yêu cầu project.
- [ ] Xác nhận `windows_amd64` và `linux_amd64` là các platform cần hỗ trợ; yêu cầu bổ sung checksum/platform khác nếu CI/deployment cần.
- [ ] Review chính xác hai Linux `h1:` additions cùng provider signature evidence; xác nhận không có checksum được sửa tay.
- [ ] Xác nhận `init -lockfile=readonly`, fmt và validate evidence đủ cho quy trình repo.
- [ ] Ghi quyết định, maintainer name, date và comment nếu yêu cầu thay đổi.

**Khuyến nghị:** approve lock update nếu hai platform trên đúng với CI/deployment target; nếu không, yêu cầu bổ sung platform/checksum trước khi approve.  
**Trạng thái:** `PENDING MAINTAINER REVIEW` — chưa có reviewer approval được ghi nhận.

## 4. Owner Risk Decisions — R1-5

Có **13 quyết định riêng** bên dưới. Risk register hiện có 12 hàng; hàng `GitHub token lifecycle / SSM state` được tách tại đây thành hai quyết định độc lập (SSM legacy state và token provisioning/rotation), vì owner/recovery/impact khác nhau. Mỗi risk phải được owner disposition độc lập; checkbox đều để trống. Restricted Offline R2 đã được owner cho phép bằng chỉ thị sau thời điểm lập package; quyết định này cho phép công việc offline nhưng không chấp nhận bất kỳ R1-5 risk nào.

### R-01 — Bedrock availability, account/Region access và quota

- **Implementation/evidence:** Direct Converse; Nova Lite `amazon.nova-lite-v1:0` mặc định, Nova Pro thủ công khi IAM opt-in bật; không inference profile/cross-region. Cấu hình và model ARN đã static-reviewed; chưa có live entitlement/quota/invocation test.
- **Residual / impact:** model không khả dụng, bị throttle hoặc account chưa được allow-list; Lambda fail trước khi tạo PR.
- **Offline R2:** Authorized by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** đến khi owner xác nhận Region, access/quota và smoke test được ủy quyền.
- **Khuyến nghị:** **MITIGATE** bằng authorized synthetic Converse smoke test và ghi lại account/Region/model/quota evidence. ACCEPT có thể để production flow thất bại ngay khi gọi model; REJECT nghĩa là không bật live path đến khi route được đổi/đạt điều kiện.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-02 — IAM model action/resource scoping và effective permission

- **Implementation/evidence:** Terraform dùng `bedrock:InvokeModel` trên direct Nova Lite foundation-model ARN; Nova Pro ARN chỉ thêm khi `enable_nova_pro_fallback=true`, có precondition và regression test. Không streaming/profile/wildcard. [IAM policy](../../terraform/iam.tf), [locals](../../terraform/locals.tf).
- **Residual / impact:** Validate/static tests không chứng minh policy sau render/account SCP/permission boundary; có thể AccessDenied hoặc tổ chức policy khác với thiết kế.
- **Offline R2:** Authorized by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** đến khi maintainer/security review và authorized owner xác nhận effective action/resource scope.
- **Khuyến nghị:** **MITIGATE** bằng rendered-policy review và account-side authorization check; ACCEPT có thể khiến invocation thất bại hoặc quyền thực tế rộng hơn dự kiến; REJECT yêu cầu policy/contract sửa trước deploy.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-03 — Retry, timeout và end-to-end duration

- **Implementation/evidence:** Bedrock client connect/read timeout 3/20s; botocore retries `max_attempts=0`; application loop tối đa 2 network attempts với 0.25s backoff đầu tiên. Lambda Orchestrator timeout 120s. Offline regression test xác nhận SDK retry disabled.
- **Residual / impact:** ~46.25s là model socket-wait estimate, không phải toàn pipeline deadline; CloudWatch, SSM, GitHub có timeout/retry riêng. Degraded call có thể vượt Lambda timeout, retry delivery hoặc tăng cost.
- **Offline R2:** Authorized by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** live traffic cho đến khi end-to-end timing và timeout behavior đo bằng synthetic test trong account/Region đã duyệt.
- **Khuyến nghị:** **DEFER** live enablement đến khi service owner đặt latency SLO/stop threshold và smoke/timeout evidence có. ACCEPT giữ khả năng timeout/duplicate side effects; REJECT yêu cầu thêm end-to-end bound/mitigation trước deploy.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-04 — SSM `SecureString` và legacy Terraform state migration

- **Implementation/evidence:** Terraform không quản lý parameter value/resource; runtime đọc một parameter path bằng `ssm:GetParameter` với ARN scope cụ thể. Design yêu cầu SecureString provision/rotation ngoài Terraform. Không đọc state hay secret.
- **Residual / impact:** Không xác định liệu state/history cũ còn SSM resource/value hay không; migration/forget handling chưa verify. Apply/refresh sai có thể lộ, thay đổi hoặc xóa secret.
- **Offline R2:** Authorized by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** mọi apply/live invocation cho đến khi authorized state owner xử lý trạng thái cũ và bootstrap path an toàn; không đưa value vào plan/state.
- **Khuyến nghị:** **MITIGATE** bằng state-ownership review/migration được phê duyệt và documented SecureString bootstrap; ACCEPT có thể để token trong state/history hoặc gây drift; REJECT yêu cầu dừng apply cho đến khi safe state transition được lập kế hoạch.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-05 — GitHub token provisioning, permission và rotation

- **Implementation/evidence:** Runtime nhận parameter name, lấy SecureString; code reject missing/blank/placeholder; token không inject vào Lambda env; error/repr redaction có tests. Chưa có live token/repository check.
- **Residual / impact:** Issuer, PAT scope, expiry, rotation/revocation, repo/base branch chưa owner xác nhận; token compromise/expiry làm PR flow fail hoặc mở quyền vượt nhu cầu.
- **Offline R2:** Không trực tiếp; formal R1-5 gate vẫn chặn.
- **AWS deployment:** **BLOCK** cho đến khi repo owner chỉ định fine-grained single-repo credential, quyền tối thiểu, bootstrap/rotation/revocation owner và recovery procedure.
- **Khuyến nghị:** **MITIGATE** bằng token có scope tối thiểu và rotation runbook. ACCEPT tạo exposure/availability risk; REJECT nghĩa là không kết nối live GitHub cho đến khi credential model được thống nhất.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-06 — Heuristic redaction có thể bỏ sót secret

- **Implementation/evidence:** Redactor nhận diện common GitHub/AWS/API tokens, standalone Bearer, database URLs, `client_secret`, `DB_PASSWORD`, `AWS_SESSION_TOKEN`, private-key blocks và secret assignments; evidence/prompt fail closed nếu pattern hỗ trợ còn sót. [Redaction code](../../lambda/orchestrator/redaction.py), [current regression evidence](post-r2-remediation-report.md).
- **Residual / impact:** Encoding, format, context hoặc secret mới có thể lọt; dữ liệu evidence được gửi tới model. Không có heuristic nào đảm bảo phát hiện toàn bộ secrets.
- **Offline R2:** R2-2 work is covered by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** gửi real evidence đến model cho đến khi security/data owner xác nhận sensitivity được phép và data-minimization controls.
- **Khuyến nghị:** **MITIGATE** bằng data minimization, canary/adversarial tests ở R2-2 và cấm cố ý đưa secret vào fixture/log. ACCEPT có thể tiết lộ secret; REJECT yêu cầu ngừng đưa evidence có thể nhạy cảm vào model đến khi kiểm soát mạnh hơn.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-07 — Prompt injection / untrusted evidence

- **Implementation/evidence:** Prompt gắn nhãn incident logs/source là untrusted; model output qua strict schema và patch validator; PR yêu cầu human review. Có offline framing/unsafe-patch tests.
- **Residual / impact:** Prompt separation không phải security boundary; model có thể bị dẫn dắt tạo phân tích/PR text sai. Offline tests không chứng minh model resistance.
- **Offline R2:** Red-team tests are covered by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** trước khi branch protection, required reviewers và quy trình review thực sự được xác nhận.
- **Khuyến nghị:** **DEFER** live use đến khi human gate được enforce; ACCEPT có thể tạo misleading PR/decision; REJECT đòi hỏi tăng isolation/guardrails trước khi dùng model với evidence thật.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-08 — Patch validator không phải Terraform semantic validator

- **Implementation/evidence:** Path allowlist + `.tf`, exact unique match, environment `variables` assignment, hạn mức patch 2,000 chars và forbidden constructs; không có API merge/apply/deploy. [Patch validator](../../lambda/orchestrator/patch_validation.py).
- **Residual / impact:** Custom HCL scanner/patterns có thể chấp nhận assignment hợp lệ cú pháp nhưng sai vận hành; reviewer có thể bỏ sót.
- **Offline R2:** No direct R2 code change; the owner's Restricted Offline exception does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** nếu không có required human reviewer, protected branch và quy trình validate diff/plan trước khi operator deploy.
- **Khuyến nghị:** **MITIGATE** bằng required code review, diff inspection và Terraform validation ở downstream process. ACCEPT có thể tạo PR sai nhưng trong allowlist; REJECT yêu cầu hẹp thêm validator/giảm automation trước live use.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-09 — ZIP packaging, sensitive files và managed SDK compatibility

- **Implementation/evidence:** Archive Provider 2.8.1 tạo hai ZIP trong isolated archive-only workspace; current-source SHA-256/contents/CRC/source compilation match Terraform output; excluded paths are checked. Current hashes and methods are in [offline finalization evidence](offline-finalization-report.md).
- **Residual / impact:** Current artifacts offline-verified; source additions tương lai có thể đổi package. `boto3`/`botocore` được kỳ vọng từ managed Lambda runtime, không vendor/pin; local zipimport không chứng minh SDK/runtime version live.
- **Offline R2:** Không trực tiếp; formal R1-5 gate vẫn chặn.
- **AWS deployment:** **BLOCK** đến khi owner-run Lambda runtime smoke test xác nhận handler/imports/SDK/Bedrock client behavior.
- **Khuyến nghị:** **DEFER** live activation đến khi runtime smoke test; ACCEPT chịu runtime drift/SDK incompatibility; REJECT yêu cầu vendor/pin dependencies hoặc đổi packaging/runtime strategy trước deploy.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-10 — Concurrent duplicate events / non-atomic idempotency

- **Implementation/evidence:** A conditional per-incident DynamoDB lease serializes valid active owners; ownership is rechecked before GitHub writes; a durable no-TTL PR-create intent requires reconciliation after ambiguous outcomes. Offline tests exercise simultaneous acquisition, stale owners, applied-write timeouts and recovery. See [offline finalization evidence](offline-finalization-report.md).
- **Residual / impact:** The lease is not a cross-service transaction or GitHub fencing token. DynamoDB/IAM/clock behavior is not live-verified; an external GitHub actor may race after the final read. No exactly-once guarantee.
- **Offline R2:** This is an R2-1 focus covered by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** cho live event volume đến khi R2-1 mitigation được thử hoặc owner explicitly disposition với vận hành giới hạn.
- **Khuyến nghị:** **MITIGATE** trong R2-1 theo giải pháp tối thiểu hoặc **DEFER** live deployment; ACCEPT có thể tạo duplicate/conflicting branches/PRs; REJECT yêu cầu concurrency protection trước production-like use.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-11 — Closed PR còn branch cùng tên

- **Implementation/evidence:** Closed/open PR lifecycle is checked before work and before PR creation; merged PR is distinguished (`merged_pr`), unmerged closed returns `closed_pr`, and invalid open identity/head returns `unactionable_pr`. Ambiguous creation is reconciled once and otherwise remains `manual_recovery_required`; no reopen/delete/replacement occurs.
- **Residual / impact:** A race remains after the final lookup; GitHub and external actor behavior are unverified live. Durable uncertainty may block retry indefinitely until authorized manual disposition.
- **Offline R2:** R2-1 mitigation is covered by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** đến khi có tested reopen/new-branch/delete policy hoặc owner giới hạn rõ cách vận hành.
- **Khuyến nghị:** **MITIGATE** trong R2-1 và ghi runbook; ACCEPT đồng nghĩa manual recovery/failed retry; REJECT nghĩa là no live use cho đến khi closed-PR semantics được xử lý.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-12 — Cost/quota exposure và budget controls

- **Implementation/evidence:** Input/log/token caps, một model ID/lần, một application retry, không auto-fallback/loop; Terraform now requires owner-supplied positive budget and operations email and configures actual/forecast AWS Budget notifications plus operational alarms. Chưa xác minh billing, alarm delivery, spend ceiling, concurrency cap hoặc account quota.
- **Residual / impact:** Event storms/retries có thể tăng inference/API cost hoặc exhausted quota; chưa có số budget do owner cung cấp.
- **Offline R2:** Offline work is covered by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** đến khi deployment owner đặt budget/usage limit, alert/stop threshold và approved test cost boundary.
- **Khuyến nghị:** **MITIGATE** bằng owner-provided budget threshold, billing alert/quota review và concurrency/rate restriction phù hợp. ACCEPT có thể tạo spend ngoài dự kiến hoặc throttling; REJECT nghĩa là không deploy trước khi controls có.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

### R-13 — Human-review, recovery, rollback và cleanup

- **Implementation/evidence:** Agent chỉ mở PR, không auto-merge/deploy; errors fail closed và log được redact. Chưa xác nhận branch protection, reviewer/on-call, rollback, duplicate/closed-PR recovery, cleanup owner hoặc stop criteria.
- **Residual / impact:** PR có thể thiếu reviewer enforcement; operator có thể không biết cách dừng, khôi phục hoặc xóa tài nguyên demo.
- **Offline R2:** Offline work is covered by the owner's Restricted Offline exception; this does not resolve this risk decision or permit live use.
- **AWS deployment:** **BLOCK** đến khi named reviewer/service owner, protected branch, rollback/stop/cleanup runbook và escalation path được ghi.
- **Khuyến nghị:** **MITIGATE** bằng required branch protections, named owners, rollback/cleanup procedure và dry-run review. ACCEPT có thể để lỗi kéo dài hoặc thay đổi PR không được review; REJECT nghĩa là không bật EventBridge/live workflow.
- **Owner decision:** ☐ ACCEPT ☐ MITIGATE ☐ DEFER ☐ REJECT — Owner: ______ Ngày: ______ Lý do/điều kiện: ______

## 5. Historical R1-3 Packaging Evidence — Original Inputs

> [!NOTE]
> The hashes below describe the original R1 source snapshot, not the current Orchestrator. Use current-source ZIP hashes and checks in [offline finalization report](offline-finalization-report.md) for present verification.

- **Provider:** Terraform `1.17.3`; `hashicorp/archive` `2.8.1` (`~> 2.4`).
- **Isolation:** Workspace mới ngoài repo; chỉ archive provider, hai `archive_file` data sources, exact source copies và cùng 57 production exclusion patterns; local state trong temp; **không** AWS provider/resources, Lambda/IAM/SSM resources, backend/remote state. `terraform graph -type=plan` chỉ có archive data sources, local exclusions, provider và outputs. Output path được chuyển sang temp `artifacts/` để tránh chạm unknown ZIPs trong project.
- **Execution:** Fresh init readonly, fmt, validate, reviewed plan, apply; apply `0 added/0 changed/0 destroyed`. No AWS/Bedrock/GitHub API call.
- **Demo:** SHA-256 `1ba6537884e61562f9855249065ec959afbf40c2902dd123dcf0fbfc4883ca5d`; 883 bytes; only `handler.py` at root; Lambda config `python3.12`, handler `handler.handler`, `x86_64`.
- **Orchestrator (original R1 snapshot):** SHA-256 `75d8f10732cf643276bcfce0fe372eee4a09945a4085fad8196c95a2cd4d9505`; 27,983 bytes; root `handler.py` plus `config.py`, `errors.py`, `evidence.py`, `github_client.py`, `incident.py`, `logging_utils.py`, `model_client.py`, `patch_validation.py`, `prompt.py`, `redaction.py`, `response_validation.py`; Lambda config `python3.12`, handler `handler.handler`, `x86_64`.
- **Checks:** ZIP CRC and Terraform `output_base64sha256`/size match; local handler + all local modules zipimport under Python 3.12.10; no missing project-local imports. Orchestrator imports runtime-provided `boto3`/`botocore`, not bundled; live Lambda SDK version/execution was not tested. 29 fake sensitive/non-runtime files per archive excluded.
- **Cleanup:** Temporary workspaces, local state, plans, canaries and generated ZIPs removed after evidence collection. The old ignored project ZIPs were not inspected or reused. No Python-generated ZIP was used as proof.

## 6. R2 Readiness — Restricted Offline Authorization

**Status: RESTRICTED OFFLINE R2 AUTHORIZED by explicit project-owner instruction after this package was prepared.** This narrow exception allows R2-1/R2-2 local implementation, tests, and documentation despite pending R1-5 disposition. It does not waive or satisfy any R1-5 decision, mark any risk ACCEPTED, change R1-1/R1-5 statuses, close R1, or authorize AWS/Bedrock/GitHub APIs, deployment, project Terraform plan/apply/destroy, state/credential access, or live verification. The project owner retains project responsibility; no Person 1/Person 2 ownership split applies. The initial implementation and verification snapshots are preserved in the R2 reports. Later audit findings are historical; current remediation and final offline evidence are in [offline finalization report](offline-finalization-report.md).

## 7. AWS Deployment Blockers

Không deploy/enable EventBridge live path cho đến khi có đủ:

1. Owner-selected AWS account/Region, approved principal/credentials, execution window, cost boundary and stop conditions.
2. R0/shared integration contract review by the project owner and relevant maintainer, including actual repo/base branch and operational behavior; no Person 1/Person 2 ownership split applies.
3. Bedrock model availability, Converse support, quota and effective IAM verification in chosen account/Region; approved synthetic smoke test.
4. Maintainer/security review of lock file, exact IAM action/resource matrix and platform target.
5. Authorized SSM SecureString bootstrap/rotation and legacy state ownership/migration disposition; never reveal value or place it in Terraform state.
6. GitHub fine-grained token scope, repo permissions, rotation/revocation owner, branch protection and required reviewer.
7. Owner-set budget/usage threshold, budget alert and acceptable rate/concurrency limits.
8. Lambda runtime smoke test for Python 3.12, architecture, handler, managed SDK imports and dependency compatibility.
9. End-to-end synthetic check for EventBridge→Orchestrator→logs/SSM/Bedrock/GitHub in approved sandbox; verify PR/human approval path without auto-merge/deploy.
10. Named reviewer/on-call, incident escalation, rollback/stop, PR recovery, resource cleanup and cost-check procedures.
11. Separate deployment authorization and normal Terraform plan review by authorized operators. No deployment authorization is implied by this review package.

## 8. Final Approval Record

### Maintainer — R1-1

- Decision: ☐ APPROVE LOCK FILE  ☐ CHANGES REQUESTED
- Platforms confirmed: ☐ `windows_amd64`  ☐ `linux_amd64`  ☐ Other: __________
- Reviewer: ____________________  Date: __________  Notes/required changes: ____________________
- Until completed: **PENDING MAINTAINER REVIEW**.

### Risk owner — R1-5

- Disposition for each R-01 … R-13 is recorded separately in Section 4; no blanket acceptance is valid.
- Risk owner: ____________________  Date: __________
- R1-5 disposition after all entries: ☐ Keep deployment blocked  ☐ Set further owner-approved restrictions (must not be read as automatic risk acceptance)
- Restricted Offline R2 authorization: **Already granted for local implementation/tests/docs only**; see Section 6. This does not release any live/deployment gate.
- Restrictions/conditions/owners/due dates: __________________________________________________
- Until completed: **PENDING OWNER APPROVAL**.

### Deployment owner — separate from R1 closure

- ☐ Not authorized yet  ☐ Separate deployment task authorized (record account, Region, principal, cost boundary, smoke test, rollback/stop criteria)
- Deployment owner: ____________________  Date: __________  Reference/conditions: ____________________

**R1 final status after review:** ____________________  **Recorded by:** ____________________  **Date:** __________
