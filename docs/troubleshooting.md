# Xử lý sự cố thường gặp (Troubleshooting Guide)

Tài liệu này tổng hợp các lỗi phổ biến khi thiết lập, triển khai Terraform, gọi Amazon Bedrock và tích hợp GitHub cùng cách khắc phục tương ứng.

---

## 1. Lỗi liên quan đến `var.bedrock_model_id` và quyền IAM Bedrock (`AccessDeniedException`)

### Triệu chứng
Orchestrator Lambda thất bại ở bước `MODEL_INVOKED` với lỗi từ Amazon Bedrock Runtime:
`AccessDeniedException: User: arn:aws:sts::...:assumed-role/...-orchestrator-role/... is not authorized to perform: bedrock:InvokeModel on resource: arn:aws:bedrock:...`

### Nguyên nhân: model ID không khớp cấu hình/IAM hiện tại

MVP hiện dùng Bedrock Converse trực tiếp với `amazon.nova-lite-v1:0` mặc định. `terraform/iam.tf` chỉ cấp `bedrock:InvokeModel` trên ARN foundation-model Nova Lite chính xác; ARN Nova Pro chỉ được thêm khi `enable_nova_pro_fallback=true`. Không có quyền inference-profile, streaming hay wildcard. Việc chọn Nova Lite trong cấu hình không chứng minh model access, quota hoặc hiệu lực IAM trong AWS account/Region.

### Cách khắc phục
- Kiểm tra `BEDROCK_MODEL_ID` là một trong các ID được hỗ trợ (`amazon.nova-lite-v1:0` hoặc `amazon.nova-pro-v1:0`), đồng thời bật `enable_nova_pro_fallback=true` nếu chọn Nova Pro. Nếu không, giữ Nova Lite mặc định.
- Xác nhận account/Region, Converse support, model access và quota bằng quy trình AWS được ủy quyền trước khi triển khai.
- Không thay bằng inference profile/cross-region route hoặc mở rộng IAM tại chỗ; đó là thay đổi kiến trúc cần quyết định owner, xác định ARN đích cụ thể và review bảo mật. Các bước plan/deploy cần được ủy quyền riêng.

---

## 2. Lỗi Terraform: `Invalid lambda environment variable: AWS_REGION`

### Nguyên nhân
AWS Lambda dành riêng biến môi trường `AWS_REGION` (và `AWS_DEFAULT_REGION`) để runtime tự bơm vào container. Nếu tự khai báo `AWS_REGION` trong `environment.variables` của `aws_lambda_function`, AWS API sẽ từ chối khi `terraform apply`.

### Cách khắc phục
`terraform/orchestrator_lambda.tf` đã cố tình **không** đặt `AWS_REGION` trong `environment.variables`. Trong Python, `OrchestratorConfig.from_env()` tự đọc `AWS_REGION` (hoặc `AWS_DEFAULT_REGION`) do AWS Lambda runtime cung cấp. Không thêm `AWS_REGION` vào block `environment.variables` của Terraform.

---

## 3. Lỗi `INITIALIZE_MANUALLY` khi đọc GitHub Token từ SSM

### Triệu chứng
Orchestrator log `STAGE_FAILED` với thông báo token GitHub chưa được cấu hình hoặc mang giá trị giữ chỗ `INITIALIZE_MANUALLY`.

### Cách khắc phục
Bạn chưa chạy lệnh cập nhật parameter sau `terraform apply`. Chạy AWS CLI theo `workshop/deployment.md`:

```powershell
aws ssm put-parameter `
  --name "/aws-self-healing-agent/github-token" `
  --type "SecureString" `
  --value "<YOUR_GITHUB_PAT_PLACEHOLDER>" `
  --overwrite `
  --region us-east-1
```

---

## 4. CloudWatch Alarm không chuyển sang `ALARM` sau khi gọi Demo Lambda

### Nguyên nhân & Cách kiểm tra
1. **Thời gian trễ đánh giá metric:** CloudWatch Alarm dùng `period = 60` giây, `evaluation_periods = 1`. Hãy đợi 1–2 phút sau khi Demo Lambda lỗi.
2. **Demo Lambda chưa thực sự lỗi:** Kiểm tra trong `terraform/demo_lambda.tf` biến môi trường vẫn là `REQUIRED_BUKET` (sai chính tả). Nếu ai đó đã sửa thành `REQUIRED_BUCKET`, Demo Lambda sẽ trả `200` và metric `Errors` bằng `0`.
3. **Sai `FunctionName` dimension:** Kiểm tra `aws cloudwatch describe-alarms` xem dimension `FunctionName` có khớp chính xác tên Demo Lambda (`<project_name>-demo`) hay không.

---

## 5. Alarm chuyển sang `ALARM` nhưng Orchestrator Lambda không chạy

### Cách kiểm tra
1. Kiểm tra `aws events list-rules` và `aws events list-targets-by-rule` xem `event_pattern` có khớp đúng `alarmName` và `state.value = ["ALARM"]` hay không.
2. Kiểm tra resource-based policy của Orchestrator Lambda (`aws lambda get-policy --function-name <project_name>-orchestrator`) xem `events.amazonaws.com` có quyền `lambda:InvokeFunction` với `SourceArn` của EventBridge rule hay không.
3. Lưu ý EventBridge chỉ kích hoạt khi có **chuyển đổi trạng thái** (ví dụ `OK` -> `ALARM`). Nếu Alarm đang ở sẵn `ALARM` từ lần test trước, bạn cần đưa trạng thái về `OK` (hoặc đợi không có lỗi vài chu kỳ rồi dùng `aws cloudwatch set-alarm-state` nếu test lại) thì mới phát sinh sự kiện chuyển trạng thái mới.

---

## 6. Lỗi GitHub API (`401`, `403`, `404`, `422`)

| Mã lỗi | Nguyên nhân phổ biến | Cách khắc phục |
|---|---|---|
| `401 Unauthorized` | GitHub PAT hết hạn, bị thu hồi hoặc sai định dạng | Tạo Fine-grained PAT mới và cập nhật lại SSM parameter |
| `403 Forbidden` | Token thiếu quyền `Contents: Read and write` hoặc `Pull requests: Read and write`, hoặc chưa chọn đúng repository | Kiểm tra lại quyền token trong GitHub Developer Settings |
| `404 Not Found` | Sai `github_owner`, `github_repository`, `github_base_branch`, hoặc các file trong `allowed_files` chưa được push lên nhánh gốc | Đảm bảo đã push `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf` lên nhánh `github_base_branch` |
| `422 Reference already exists` / duplicate PR | A deterministic branch or matching PR was created by a racing invocation | The client does not replay POST calls; after a 422 it checks for the existing branch/open PR. A DynamoDB lease serializes active handlers for the same incident, but does not make GitHub and DynamoDB operations atomic. Existing branch reuse also requires comparison with the configured base, changes confined to proposed paths, and file content equal to the original or intended patch. If verification fails, stop and inspect before retrying. |
| Matching PR is closed or merged | A prior PR for this deterministic incident is no longer open | The orchestrator returns `closed_pr` (unmerged) or `merged_pr` before collecting evidence or writing; it does not reopen, delete the branch, or create a replacement PR. Repository owner/operator must inspect and decide recovery manually. |
| Matching open PR has no head SHA | The PR exists but its head branch is unavailable or malformed | The orchestrator returns `unactionable_pr`; it does not claim a healthy duplicate or create another PR. Inspect the PR/branch manually. |

---

## 7. Lỗi `ResponseValidationError` hoặc `PatchValidationError`

### Nguyên nhân
Model trả về JSON thiếu một trong 7 khóa bắt buộc, đặt `requires_human_approval: false`, cố sửa file ngoài `allowed_files` (ví dụ `terraform/iam.tf`), hoặc sửa nội dung ngoài block `environment { variables = { ... } }`.

### Cách xử lý
Đây là **hành vi an toàn có chủ đích** (Fail Safely) để ngăn AI tạo thay đổi vượt phạm vi. Kiểm tra log của Orchestrator (không chứa prompt/secret thô) để biết stage lỗi (`MODEL_RESPONSE_VALIDATED` / patch validation). Trong offline mode, dùng mock hoặc fake Converse; production chỉ dùng generic Bedrock Converse và không có model ID cụ thể nào được live verify trong phạm vi này.

---

## 8. Lỗi chạy `pytest` hoặc `compileall` tại máy cục bộ

- Nếu gặp `ModuleNotFoundError: No module named 'pytest'`: tạo môi trường cô lập `.venv` trong repository và cài `requirements-dev.txt`; không cài dependency global. Trên Windows chạy `.venv\\Scripts\\python.exe -m pytest -q` từ **thư mục gốc repository**.
- Nếu gặp `ModuleNotFoundError: No module named 'config'`: chạy từ thư mục gốc để `pyproject.toml` áp dụng `pythonpath = ["lambda/orchestrator"]`.
- Bộ hiện tại có 13 test modules và dùng fake/dependency injection cho CloudWatch, SSM, Bedrock Converse và GitHub; các kiểm tra offline không gọi dịch vụ thật. `boto3` chỉ cần cho code path tạo client mặc định, không cần credentials để chạy test fake.
- Nếu model adapter lỗi: kiểm tra fake Converse/schema trong test trước; adapter production là generic Bedrock Converse, model ID cụ thể và quyền truy cập chưa được live verify.
- Nếu thiếu log lỗi, response schema sai hoặc patch vượt allowlist: pipeline fail closed, không tạo branch/commit/PR tiếp theo. Kiểm tra stage/code trong structured log, không in prompt, raw response hay secret.


## Incident reports `manual_recovery_required`

The DynamoDB record has `phase=pr_create_pending`: a previous PR-create HTTP request may have applied even if the caller received a timeout, 5xx or 422. The marker deliberately has no TTL. The handler checks for matching open/closed PRs before evidence or writes. If it cannot verify a PR, it returns `manual_recovery_required` and preserves the marker; retries do not create another PR. Inspect the exact owner/repository, head branch, base branch, PR state and current head SHA in GitHub, wait for server visibility, and coordinate with the repository maintainer. Do not delete the marker or branch to force a retry. Clear only after a separately authorized disposition establishes the original request has settled and no matching PR can appear.

## Lease contention and asynchronous retries

A busy incident lease now raises `LeaseBusyError`; it is not returned as an `in_progress` success status. The uncaught error reaches the Lambda runtime so the configured asynchronous invocation policy can retry it (maximum 2 retries, maximum event age 3600 seconds) and send exhausted events to the dedicated Lambda failure destination. If the incumbent invocation is long-running, the duplicate may exhaust retries before its lease expires; the resulting SQS record is durable but requires manual reconciliation. This is separate from EventBridge target-delivery DLQ handling. Neither queue is automatically consumed or replayed.

Do not manually delete a lease or pending marker to force a retry. Lease duration is configured as the Lambda timeout + 60 seconds; DynamoDB TTL is asynchronous garbage collection, not lock correctness. A coordination-store timeout or ownership-check failure is fail-closed before the next external write. For an ambiguous GitHub create timeout, inspect repository PR/branch state before any separately approved retry; exactly-once behavior is not guaranteed. See [failure recovery runbooks](runbooks/failure-recovery-runbooks.md).
