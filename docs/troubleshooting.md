# Xử lý sự cố thường gặp (Troubleshooting Guide)

Tài liệu này tổng hợp các lỗi phổ biến khi thiết lập, triển khai Terraform, gọi Amazon Bedrock và tích hợp GitHub cùng cách khắc phục tương ứng.

---

## 1. Lỗi liên quan đến `var.bedrock_model_id` và quyền IAM Bedrock (`AccessDeniedException`)

### Triệu chứng
Orchestrator Lambda thất bại ở bước `MODEL_INVOKED` với lỗi từ Amazon Bedrock Runtime:
`AccessDeniedException: User: arn:aws:sts::...:assumed-role/...-orchestrator-role/... is not authorized to perform: bedrock:InvokeModel on resource: arn:aws:bedrock:...`

### Nguyên nhân: Direct Regional Foundation Model ID vs Cross-Region Inference Profile ID

Trong `terraform/iam.tf` và `terraform/locals.tf`, chính sách IAM của Orchestrator Lambda giới hạn quyền `bedrock:InvokeModel` chặt chẽ trong `var.aws_region` trên hai ARN:
- `arn:<partition>:bedrock:<var.aws_region>::foundation-model/<var.bedrock_model_id>`
- `arn:<partition>:bedrock:<var.aws_region>:<account_id>:inference-profile/<var.bedrock_model_id>`

Hành vi kiểm tra quyền của Bedrock khác nhau giữa hai loại ID:
1. **Direct Regional Foundation Model ID** (gọi model on-demand trực tiếp trong `var.aws_region`): Bedrock chỉ kiểm tra ARN `foundation-model` tại `var.aws_region`, khớp trực tiếp với IAM policy mặc định.
2. **Cross-Region Inference Profile ID** (ví dụ ID có tiền tố `us.` hoặc `global.`): Bedrock cần quyền `bedrock:InvokeModel` không chỉ trên ARN `inference-profile` ở `var.aws_region`, mà **còn có thể yêu cầu quyền trên ARN `foundation-model` tại các Region đích** mà inference profile định tuyến tới (ví dụ `us-east-2`, `us-west-2`). Khi đó IAM policy chỉ giới hạn `var.aws_region` sẽ bị từ chối.

### Cách khắc phục
- **Cách 1 (Khuyến nghị cho MVP):** Sử dụng **Direct Regional Foundation Model ID** có sẵn và đã bật Model Access trong đúng `var.aws_region` (ví dụ `us-east-1`).
- **Cách 2 (chỉ sau khi được phê duyệt):** Không tự mở rộng quyền. Owner phải xác nhận inference profile ID, danh sách Region đích/model ARN chính xác và Person 2 phải rà soát thay đổi contract; khi được duyệt, chỉ thêm ARN cụ thể cần thiết vào statement `bedrock:InvokeModel` (không wildcard), rồi chạy lại `fmt`, `validate` và `plan`.
- Việc chọn model, xác nhận Converse support, Model Access và IAM Region là điều kiện của owner trước khi dùng real `terraform.tfvars`/triển khai. Hiện chưa có model cụ thể được chọn hay xác thực.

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
| `422 Reference already exists` | Nhánh `agent/incident-lambda-env-<incident-id>` đã tồn tại | Orchestrator kiểm tra `find_open_pull_request` và `branch_exists` để tái sử dụng nhánh cũ. Nếu nhánh cũ từng bị đóng PR nhưng chưa xóa nhánh, hãy xóa nhánh cũ trên GitHub trước khi chạy lại |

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
- Bộ hiện tại có 12 test modules và dùng fake/dependency injection cho CloudWatch, SSM, Bedrock Converse và GitHub; các kiểm tra offline không gọi dịch vụ thật. `boto3` chỉ cần cho code path tạo client mặc định, không cần credentials để chạy test fake.
- Nếu model adapter lỗi: kiểm tra fake Converse/schema trong test trước; adapter production là generic Bedrock Converse, model ID cụ thể và quyền truy cập chưa được live verify.
- Nếu thiếu log lỗi, response schema sai hoặc patch vượt allowlist: pipeline fail closed, không tạo branch/commit/PR tiếp theo. Kiểm tra stage/code trong structured log, không in prompt, raw response hay secret.
