# AWS Self-Healing Workshop Lessons — Việt / English

**Status:** Source-backed bilingual lesson draft for the project; not yet transferred to or validated against the FCAJ website template. All live AWS actions below are intentionally excluded until separate approval.  
**Trạng thái:** Bản thảo bài học song ngữ dựa trên source dự án; chưa chuyển hoặc kiểm tra với template website FCAJ. Mọi thao tác AWS thật đều cần approval riêng.

## Status labels / Nhãn trạng thái

- `SOURCE-VERIFIED` means the statement matches the checked repository source/HCL; it does not mean AWS is deployed.
- `TESTED OFFLINE` means the named local test/check passed.
- `EXPECTED — NOT LIVE` means an observation to look for only after separately authorized AWS testing.
- `NOT VERIFIED` means no direct evidence is available.

## 1. Introduction / Giới thiệu

**Mục tiêu:** Hiểu dự án chẩn đoán sự cố Lambda và đề xuất patch qua GitHub PR; phân biệt PR với khôi phục production.  
**Objective:** Understand that the project diagnoses a Lambda incident and proposes a patch through a GitHub PR; distinguish PR creation from production recovery.

**Prerequisites / Điều kiện tiên quyết:** Biết cơ bản về Lambda, CloudWatch, Terraform và Pull Request. Chưa cần AWS account hoặc credential để đọc bài này. / Basic familiarity with Lambda, CloudWatch, Terraform and Pull Requests; no AWS account or credentials are needed to read this lesson.

**Steps / Các bước:**
1. Đọc [Demo Lambda source](../lambda/demo/handler.py) và [Orchestrator entrypoint](../lambda/orchestrator/handler.py). / Read the Demo Lambda source and Orchestrator entrypoint.
2. Xác định điểm dừng: workflow tạo branch/commit/PR; người có thẩm quyền review và quyết định việc deploy riêng. / Identify the stopping point: the workflow creates a branch/commit/PR; an authorized human separately reviews and decides whether to deploy.

**Expected / Kết quả mong đợi:** Người học giải thích được hệ thống không tự merge/apply/deploy và không tự xác nhận health sau remediation. `SOURCE-VERIFIED`; live result `NOT VERIFIED`. / Learners can explain that the system does not merge/apply/deploy or independently confirm post-remediation health. `SOURCE-VERIFIED`; live result `NOT VERIFIED`.

**Troubleshooting / Xử lý lỗi:** Nếu tài liệu gọi PR là “automatic recovery”, đối chiếu source và sửa cách diễn đạt; PR creation không phải health check. / If any material calls a PR “automatic recovery,” correct it: PR creation is not a health check.

## 2. Architecture / Kiến trúc

**Mục tiêu:** Đọc event, data và control flow; phân biệt AWS resources, application components và GitHub boundary.  
**Objective:** Read event, data and control flows; distinguish AWS resources, application components and the GitHub boundary.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lesson 1. / Complete Lesson 1.

**Steps / Các bước:**
1. Mở [architecture diagram source](architecture.vi-en.md) và đối chiếu mỗi AWS resource với Terraform. / Open the architecture diagram source and map each AWS resource to Terraform.
2. Đánh dấu AWS account/Region chưa chọn, GitHub external, model output untrusted và S3 state bucket chỉ là proposal. / Mark the account/Region as unselected, GitHub as external, model output as untrusted and the S3 state bucket as proposed only.

**Expected / Kết quả mong đợi:** Luồng đúng là Demo → Alarm → EventBridge → Orchestrator → evidence/model/validation → GitHub PR → human review. Không có auto-merge/deploy. `SOURCE-VERIFIED`; diagram là logical source, không phải ảnh triển khai. / The source-backed flow is Demo → Alarm → EventBridge → Orchestrator → evidence/model/validation → GitHub PR → human review. There is no auto-merge/deploy. The diagram is logical source, not deployment evidence.

**Troubleshooting / Xử lý lỗi:** Nếu thấy VPC/NAT/API Gateway hoặc app S3 bucket trong sơ đồ runtime, đó không phải resource hiện được định nghĩa; bỏ hoặc gắn nhãn future/proposed. / Remove or mark VPC/NAT/API Gateway/application S3 as future if they appear as deployed runtime resources.

## 3. Prerequisites and authorization / Điều kiện và quyền

**Mục tiêu:** Tách prerequisite kỹ thuật khỏi approval để thực hiện live actions.  
**Objective:** Separate technical prerequisites from authorization for live actions.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–2; chỉ đọc repository local, không cần credential AWS/GitHub. / Complete Lessons 1–2; local repository reading only, no AWS/GitHub credentials required.

**Steps / Các bước:**
1. Đọc [owner decision register](../docs/planning/phase-h-owner-decisions.md) và [Phase I→J gate checklist](../docs/planning/phase-i-approved-deployment-checklist.md). / Review the owner decision register and Phase I→J gate checklist.
2. Không điền `us-east-1`, account, email, budget hoặc principal từ ví dụ/default. / Do not treat example defaults as approved account, Region, email, budget or principal.

**Expected / Kết quả mong đợi:** Các trường account/Region/operator/approver/window/budget vẫn `PENDING` cho tới khi owner ghi quyết định. `SOURCE-VERIFIED`. / Account/Region/operator/approver/window/budget remain `PENDING` until the owner records decisions. `SOURCE-VERIFIED`.

**Troubleshooting / Xử lý lỗi:** Nếu thiếu một approval, không thay bằng credential cá nhân hoặc admin role; dừng tại gate và chỉ yêu cầu owner quyết định. / If an approval is missing, do not substitute a personal credential or admin role; stop at the gate and request only the owner decision.

## 4. Terraform roots and state / Terraform roots và state

**Mục tiêu:** Hiểu bootstrap root tách biệt, local state ban đầu, S3 proposal và migration risk.  
**Objective:** Understand the separate bootstrap root, initial local state, proposed S3 backend and migration risks.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–3; không cần và không được truy cập state. / Complete Lessons 1–3; no state access is needed or permitted.

**Steps / Các bước:**
1. Đọc [`terraform/bootstrap/README.md`](../terraform/bootstrap/README.md) và [state backend design](../docs/planning/terraform-state-backend.md). / Read the bootstrap README and state backend design.
2. Đối chiếu application root và bootstrap root: không root nào hiện có S3 backend stanza. / Compare the application and bootstrap roots: neither currently has an S3 backend stanza.
3. Không chạy `init`, `plan`, `apply` hoặc đọc state trong lesson offline này. / Do not run `init`, `plan`, `apply` or read state in this offline lesson.

**Expected / Kết quả mong đợi:** Native S3 lockfile cần Terraform ≥1.10; cả hai roots hiện có version floor đó; backend vẫn chưa provision/adopted. `SOURCE-VERIFIED`; state provenance `NOT VERIFIED`. / Native S3 lockfiles require Terraform ≥1.10; both roots currently meet this floor, but the backend has not been provisioned/adopted. State provenance is `NOT VERIFIED`.

**Troubleshooting / Xử lý lỗi:** Không suy ra local state không tồn tại chỉ vì bị ignore bởi Git; state custodian phải xác nhận qua quy trình secret-safe đã duyệt. / Git ignore is not evidence that local state is absent; the state custodian must confirm through an approved secret-safe process.

## 5. IAM and secrets / IAM và secrets

**Mục tiêu:** Đọc role runtime, Lambda trust, parameter scope và giới hạn quyền.  
**Objective:** Review runtime roles, Lambda trust, parameter scope and permission boundaries.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–4; chỉ đọc HCL/source local. / Complete Lessons 1–4; local HCL/source review only.

**Steps / Các bước:**
1. So sánh [IAM Terraform](../terraform/iam.tf) với các lời gọi trong `coordination.py`, `github_client.py`, `model_client.py` và `logging_utils.py`. / Compare IAM Terraform with calls in the coordination, GitHub, model and logging modules.
2. Tách runtime Lambda roles khỏi deployment/bootstrap operator identities. / Separate Lambda runtime roles from deployment/bootstrap operator identities.

**Expected / Kết quả mong đợi:** Demo chỉ ghi log riêng; Orchestrator ghi log, đọc demo logs, đọc exact SSM parameter, thao tác lease table và invoke model ARN đã chọn. EventBridge invoke permission bị giới hạn theo rule ARN. Đây là IAM intent tĩnh; effective IAM `NOT VERIFIED`. / Demo only writes to its own log group. Orchestrator writes its own logs, reads demo logs and one exact SSM parameter, operates on the coordination table, and invokes selected model ARNs. EventBridge invoke permission is scoped to the rule. This is static IAM intent; effective IAM is `NOT VERIFIED`.

**Troubleshooting / Xử lý lỗi:** Nếu yêu cầu thêm `kms:Decrypt` cho CMK SSM hoặc quyền khác, phải review key policy và exact resource; không thêm wildcard theo phỏng đoán. PAT không được ghi vào Terraform state, chat, terminal history hoặc evidence. / If a CMK requires `kms:Decrypt` or another permission, review the key policy and exact resource; do not guess or add wildcards. Never put the PAT in Terraform state, chat, terminal history or evidence.

## 6. Lambda packaging / Đóng gói Lambda

**Mục tiêu:** Kiểm tra runtime/handler và nguồn ZIP.  
**Objective:** Inspect runtime/handler configuration and ZIP inputs.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–5; không rebuild hoặc publish artifacts. / Complete Lessons 1–5; do not rebuild or publish artifacts.

**Steps / Các bước:**
1. Đối chiếu `terraform/data.tf`, `demo_lambda.tf`, `orchestrator_lambda.tf` với thư mục `lambda/demo` và `lambda/orchestrator`. / Compare Terraform archive and Lambda resources to the source directories.
2. Đọc test contract `test_bootstrap_state_contract.py` và [offline Terraform gate review](../docs/reports/phase-i-terraform-deployment-gate-review.md). / Review the bootstrap contract test and offline Terraform gate review.

**Expected / Kết quả mong đợi:** Hai Lambda khai báo Python 3.12, handler `handler.handler`; ZIP input là source Python tại root của archive. ZIP offline hiện có đã được kiểm read-only; deployed runtime/boto3 version `NOT VERIFIED`. / Both Lambda resources specify Python 3.12 and `handler.handler`; ZIP inputs are Python source at archive root. Existing ZIPs were checked read-only; deployed runtime/boto3 version is `NOT VERIFIED`.

**Troubleshooting / Xử lý lỗi:** Nếu module bị thiếu trong ZIP hoặc package chứa pycache/secret, dừng publish; không ghi đè artifact trong bài lab. Managed Lambda SDK version chỉ xác minh được sau deployment được duyệt. / If a ZIP is missing a module or contains pycache/secrets, stop publication and do not overwrite the artifact during the lab. The managed Lambda SDK version can only be checked after approved deployment.

## 7. Failure and CloudWatch detection / Lỗi và CloudWatch

**Mục tiêu:** Mô tả lỗi mẫu và cách alarm được cấu hình.  
**Objective:** Explain the sample failure and the configured alarm behavior.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–6; chỉ đọc source/HCL, không invoke AWS. / Complete Lessons 1–6; source/HCL review only, do not invoke AWS.

**Steps / Các bước:**
1. So sánh handler yêu cầu `REQUIRED_BUCKET` với Terraform cố ý đặt `REQUIRED_BUKET`. / Compare the handler's `REQUIRED_BUCKET` with Terraform's intentional `REQUIRED_BUKET` typo.
2. Đọc `terraform/cloudwatch.tf`; xác định metric `AWS/Lambda` / `Errors`, period 60 seconds, threshold 1. / Inspect the metric namespace/name, 60-second period and threshold 1.

**Expected / Kết quả mong đợi:** Lời gọi demo được duyệt sẽ kỳ vọng tạo `KeyError` và metric/alarm; điều này chỉ là `EXPECTED — NOT LIVE` ở thời điểm hiện tại. / An authorized demo invoke is expected to produce a `KeyError` and metric/alarm; this remains `EXPECTED — NOT LIVE`.

**Troubleshooting / Xử lý lỗi:** Không invoke Lambda thật như một thao tác đọc: trigger tạo lỗi, CloudWatch activity, EventBridge delivery, model usage và có thể tạo PR. Chỉ làm theo authorization riêng. / Do not treat a real Lambda invoke as read-only: it creates an error, CloudWatch activity, EventBridge delivery, model usage and may create a PR. Invoke only under separate authorization.

## 8. EventBridge and DLQ / EventBridge và DLQ

**Mục tiêu:** Đọc event filter, invoke permission và failed-delivery handling.  
**Objective:** Review the event filter, invoke permission and failed-delivery path.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–7; không gửi event vào AWS. / Complete Lessons 1–7; do not send an event to AWS.

**Steps / Các bước:**
1. Đối chiếu `terraform/eventbridge.tf` và fixture alarm event. / Compare EventBridge HCL to the alarm fixture.
2. Kiểm tra `alarmName` và `state.value=ALARM`, target Lambda và EventBridge SQS DLQ policy được giới hạn theo rule. / Check the exact alarm/state filter, Lambda target and EventBridge SQS DLQ send policy scoped to that rule.
3. So sánh EventBridge delivery DLQ với Lambda async on-failure destination và hai alarm báo lỗi ghi vào queue. / Distinguish the EventBridge delivery DLQ from the Lambda async on-failure destination and their separate queue-delivery failure alarms.

**Expected / Kết quả mong đợi:** Source định nghĩa 1 rule/target, hai encrypted SQS failure queues độc lập, queue-depth alarms và service delivery-failure alarms; không có consumer hoặc automatic replay. Live retry/DLQ behavior `NOT VERIFIED`. / Source defines one rule/target, two distinct encrypted SQS failure queues, queue-depth alarms and service-side destination-delivery alarms; no consumer or automatic replay exists. Live retry/DLQ behavior is `NOT VERIFIED`.

**Troubleshooting / Xử lý lỗi:** Không replay hoặc purge message để làm test pass; cần per-message reconcile đúng queue với DynamoDB marker và GitHub history dưới approval. Không nhầm EventBridge target delivery failure với handler failure sau khi Lambda đã nhận invoke. / Do not replay or purge a message to make a test pass; reconcile each message from the correct queue with the DynamoDB marker and GitHub history under approval. Do not confuse EventBridge target-delivery failures with handler failures after Lambda accepted the invocation.

## 9. Incident coordination / Điều phối incident

**Mục tiêu:** Hiểu conditional lease, TTL và persistent PR-create intent.  
**Objective:** Understand conditional leases, TTL and durable PR-create intent.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–8; test chỉ chạy với fake/in-memory clients. / Complete Lessons 1–8; tests use fake/in-memory clients only.

**Steps / Các bước:**
1. Đọc [`coordination.py`](../lambda/orchestrator/coordination.py) và `terraform/coordination.tf`. / Read the coordinator implementation and table resource.
2. Chạy `tests/test_coordination.py` offline; quan sát fake cases. / Run the coordination tests offline and inspect fake cases.

**Expected / Kết quả mong đợi:** Conditional read/write serializes incident trong giả định lease; TTL là garbage collection, không phải lock semantics; unresolved `pr_create_pending` không TTL. Offline tests không chứng minh DynamoDB live hoặc exactly-once. / Conditional reads/writes serialize an incident only under lease assumptions; TTL is garbage collection, not the lock mechanism; unresolved `pr_create_pending` has no TTL. Offline tests do not prove live DynamoDB behavior or exactly-once.

**Troubleshooting / Xử lý lỗi:** Không xóa item hoặc marker. `manual_recovery_required` cần owner/operator reconcile external PR status trước khi quyết định. / Do not delete an item or marker. For `manual_recovery_required`, the owner/operator must reconcile external PR status before deciding what to do.

## 10. Evidence and redaction / Evidence và redaction

**Mục tiêu:** Hiểu evidence bounds, GitHub allowlist và residual risk.  
**Objective:** Understand evidence bounds, GitHub allowlist and residual risks.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–9; chỉ synthetic fixtures, không dùng logs/repository thật. / Complete Lessons 1–9; use synthetic fixtures only, not real logs or repositories.

**Steps / Các bước:**
1. Trace `collect_evidence` trong `evidence.py`; kiểm tra giới hạn logs/files và allowlist. / Trace evidence collection and its log/file bounds and allowlist.
2. Đọc `redaction.py` và tests; ghi nhận pattern-supported, không phải toàn diện. / Review the redaction code/tests; note that supported patterns are not exhaustive.

**Expected / Kết quả mong đợi:** Chỉ bounded data và allowlisted files được đưa vào prompt; secret redaction heuristics không bao phủ định dạng lạ/encoded/fragmented. `TESTED OFFLINE`; data sensitivity remains owner-approved. / Only bounded data and allowlisted files enter the prompt; heuristic redaction does not cover every unknown, encoded or fragmented format. `TESTED OFFLINE`; data sensitivity still needs owner approval.

**Troubleshooting / Xử lý lỗi:** Nếu evidence không được phân loại hoặc chứa customer/personal/secret data, không gửi sang model. Chọn synthetic-only hoặc block live model use. / If evidence is unclassified or contains customer, personal or secret data, do not send it to the model. Use synthetic-only data or block live model use.

## 11. Bedrock proposal / Đề xuất Bedrock

**Mục tiêu:** Đọc prompt boundary, adapter, schema, output cap và retry.  
**Objective:** Review prompt framing, adapter, response schema, output cap and retries.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–10; chỉ mock response, không gọi Bedrock. / Complete Lessons 1–10; mock responses only, no Bedrock calls.

**Steps / Các bước:**
1. Đọc `prompt.py`, `model_client.py`, `response_validation.py`; đối chiếu Terraform IAM exact model ARN. / Read prompt/model/response modules and compare to the exact model ARN scope.
2. Chạy offline model response tests với fixtures. / Run offline response tests using fixtures.

**Expected / Kết quả mong đợi:** Adapter tạo structured proposal; mock tests pass; entitlement/model quality/data governance/cost live `NOT VERIFIED`. Prompt injection defense is not a security boundary. / The adapter produces a structured proposal; mock tests pass; model entitlement, quality, data governance and live cost are `NOT VERIFIED`. Prompt-injection defenses are not a security boundary.

**Troubleshooting / Xử lý lỗi:** Access/quota/invalid response phải dừng fail-closed; không bật model fallback hoặc nới IAM nếu chưa owner-approved. / Access, quota or invalid-response failures must stop fail-closed; do not enable fallback or broaden IAM without owner approval.

## 12. Patch validation / Kiểm định patch

**Mục tiêu:** Hiểu patch scope và giới hạn semantic.  
**Objective:** Understand patch scope and semantic limitations.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–11; không áp dụng patch vào AWS hay GitHub. / Complete Lessons 1–11; do not apply patches to AWS or GitHub.

**Steps / Các bước:**
1. Đọc `patch_validation.py` và chạy `tests/test_patch_validation.py`. / Read patch validation and run its offline tests.
2. Xác nhận validator giới hạn `.tf` environment assignment trong allowed path; không thay IAM hay chạy shell. / Confirm allowed Terraform environment assignment scope and absence of shell/merge/deploy action.

**Expected / Kết quả mong đợi:** Payload không hợp lệ bị từ chối trong test cases; validator không phải HCL parser/semantic proof. Người review phải xem diff và sau này là plan. / Invalid payloads are rejected in tested cases; the validator is not an HCL parser or semantic proof. A reviewer must inspect the diff and later the Terraform plan.

**Troubleshooting / Xử lý lỗi:** Patch fail validation thì dừng, không tự nới allowlist để qua bước. / If a patch fails validation, stop; do not broaden the allowlist to force it through.

## 13. GitHub PR and review / GitHub PR và review

**Mục tiêu:** Mô tả Contents/Git refs/Pulls calls và việc xử lý side effect không rõ.  
**Objective:** Describe Contents/Git refs/Pulls operations and ambiguous side-effect handling.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–12; không cần PAT, không gọi GitHub API. / Complete Lessons 1–12; no PAT is needed and no GitHub API is called.

**Steps / Các bước:**
1. Đối chiếu `github_client.py` với `handler.py`: GET allowlisted content/ref/compare/pulls, POST create ref/PR, PUT content. / Compare API operations to the client and pipeline.
2. Đọc `test_pr_lifecycle_recovery.py`; phân biệt fake result với live repository. / Review lifecycle tests and distinguish fake from live repository evidence.

**Expected / Kết quả mong đợi:** Workflow tạo PR và không merge/deploy; ambiguous create còn pending marker và yêu cầu manual recovery. Actual PAT scope, permissions, branch protection and PR `NOT VERIFIED`. / The workflow creates a PR and does not merge/deploy; ambiguous creation retains a pending marker and requires manual recovery. Actual PAT scope, permissions, branch protection and PR are `NOT VERIFIED`.

**Troubleshooting / Xử lý lỗi:** Không auto retry/open/close/delete branch hoặc clear marker khi không biết PR side effect. Repository owner quyết định disposition. / Do not automatically retry, open/close/delete a branch or clear the marker when the PR side effect is unknown. The repository owner decides disposition.

## 14. Testing and troubleshooting / Kiểm thử và xử lý lỗi

**Mục tiêu:** Chạy offline suite và gắn nhãn đúng cho evidence.  
**Objective:** Run the offline suite and label evidence correctly.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–13; dùng môi trường local/project venv đã có, không cài dependency mới nếu chưa được duyệt. / Complete Lessons 1–13; use the existing local/project virtual environment; do not install new dependencies without approval.

**Steps / Các bước:**
1. Chạy lệnh offline trong [`testing.md`](testing.md) trong virtual environment hiện có; kết quả và timestamp mới nhất được ghi trong `docs/reports/phase-j-completion-report.md`. Kết quả 210 passed của Phase H là lịch sử. / Run the offline command in the existing virtual environment; the latest result and timestamp are recorded in the Phase J completion report. The Phase H result of 210 passed is historical.
2. Đọc `docs/troubleshooting.md`; mỗi lỗi map tới một stage và stop condition. / Read troubleshooting guidance and map errors to stages and stop conditions.

**Expected / Kết quả mong đợi:** Unit/fake/contract tests only; no AWS/GitHub/Bedrock calls. `TESTED OFFLINE`; live matrix remains `NOT STARTED`. / These are unit/fake/contract tests only; no AWS/GitHub/Bedrock calls occur. `TESTED OFFLINE`; live matrix remains `NOT STARTED`.

**Troubleshooting / Xử lý lỗi:** Test fail thì giữ log lỗi, sửa nguyên nhân offline trong scope, rerun; không điều chỉnh test kỳ vọng chỉ để tạo pass. Không chạy `terraform init` hoặc cloud test. / If a test fails, preserve its error, fix the in-scope offline cause and rerun; do not weaken expected behavior to get a pass. Do not run `terraform init` or cloud tests.

## 15. Cleanup, self-assessment and sharing / Cleanup, tự đánh giá và chia sẻ

**Mục tiêu:** Hiểu protected-resource lifecycle, kiểm tra hiểu biết và phân biệt feedback plan với channel đã có.  
**Objective:** Understand protected-resource lifecycle, assess learning and distinguish a feedback plan from an existing channel.

**Prerequisites / Điều kiện tiên quyết:** Hoàn thành Lessons 1–14; không chạy cleanup thật. / Complete Lessons 1–14; do not perform real cleanup.

**Steps / Các bước:**
1. Đọc [`cleanup.md`](cleanup.md); phân biệt Lambda/log/alarm resources, protected DynamoDB/SQS DLQ, proposed state bucket, SSM token và GitHub PRs. / Review cleanup and distinguish managed resources, protected data, proposed state and external credentials/PRs.
2. Tự trả lời câu hỏi: (a) Tạo PR có chứng minh service recovery không? (b) Vì sao DynamoDB/DLQ không bị xóa theo destroy? (c) Điều kiện nào cho phép redrive DLQ? (d) Ai phê duyệt model data? / Answer the questions below.
3. Feedback channel chỉ thêm sau khi owner/template cung cấp link và retention/privacy policy. / Add a feedback channel only after the owner/template supplies a link and privacy/retention policy.

**Answer criteria / Tiêu chí trả lời:** (a) Không; cần merge/deploy riêng và health check độc lập. (b) `prevent_destroy` bảo vệ durable coordination/evidence; retirement là thay đổi riêng. (c) Từng message phải reconcile với incident marker/PR state, có owner approval. (d) Security/data owner.

**Expected / Kết quả mong đợi:** Không chạy cleanup thật; không có feedback URL hoặc FCAJ compliance claim. Live cleanup `NOT VERIFIED`. / No real cleanup is run; no feedback URL or FCAJ compliance claim exists. Live cleanup is `NOT VERIFIED`.

**Troubleshooting / Xử lý lỗi:** Nếu teardown plan muốn xóa table/DLQ/backend/state, dừng và chuyển cho owner/reviewer; không gỡ `prevent_destroy` như workaround. / If a teardown plan would delete the table, DLQ, backend or state, stop and refer it to the owner/reviewer; do not remove `prevent_destroy` as a workaround.

## Evidence and parity note / Ghi chú bằng chứng và parity

This draft gives Vietnamese and English sections with matching intent for all 15 lessons. It is a project-content source, not official FCAJ compliance. Before publication, perform a human parity review after template requirements arrive; validate snippets against the exact source revision; add only original visuals and authorized sanitized live evidence.

Bản thảo có cấu trúc Việt/Anh tương đương cho 15 bài nhưng chưa phải compliance FCAJ. Trước khi xuất bản, cần review parity thủ công theo template/requirements chính thức; xác minh snippet với revision source; chỉ dùng visual gốc và live evidence đã được duyệt, sanitize.
