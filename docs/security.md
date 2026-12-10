# Thiết kế Bảo mật (Security Architecture & Controls)

Tài liệu này mô tả các cơ chế bảo mật được áp dụng xuyên suốt trong mã nguồn, Terraform IaC và quy trình vận hành của MVP **PR-Based AWS Self-Healing Agent**.

---

## 1. Nguyên tắc Least Privilege IAM (`terraform/iam.tf`)

| Thành phần | Quyền được cấp | Phạm vi tài nguyên | Quyền bị cấm |
|---|---|---|---|
| **Demo Lambda Role** | `logs:CreateLogStream`, `logs:PutLogEvents` | Chỉ `aws_cloudwatch_log_group.demo.arn:*` | Không đọc S3, DB, SSM, Bedrock, IAM |
| **Orchestrator Role (Own Logs)** | `logs:CreateLogStream`, `logs:PutLogEvents` | Chỉ `aws_cloudwatch_log_group.orchestrator.arn:*` | Không ghi vào log group khác |
| **Orchestrator Role (Read Logs)** | `logs:FilterLogEvents` | Chỉ `aws_cloudwatch_log_group.demo.arn` và `:*` | Không `logs:*` toàn tài khoản |
| **Orchestrator Role (Read Token)** | `ssm:GetParameter` | Chỉ `local.ssm_parameter_arn` | Không `ssm:GetParametersByPath` hoặc `*` |
| **Orchestrator Role (Bedrock)** | `bedrock:InvokeModel` | Chỉ `foundation-model/<var.bedrock_model_id>` và `inference-profile/<var.bedrock_model_id>` trong `var.aws_region` | Không `bedrock:*` trên toàn tài khoản |

Các quyền trong bảng là **execution roles của Lambda**, không phải quyền deployer. Tuyệt đối không gắn `AdministratorAccess`, `iam:*`, hoặc `lambda:*` toàn tài khoản cho các Lambda.

### 1.1. Deployer identity và ranh giới triển khai

Identity chạy Terraform là riêng biệt với hai execution role ở trên. Deployer chỉ nên có các thao tác vòng đời/đọc trạng thái cần thiết cho đúng stack: Lambda, IAM role/inline policy, log group/metric alarm, EventBridge rule/target, SSM parameter và các thao tác đọc Terraform refresh (ví dụ `sts:GetCallerIdentity` cùng API `Describe`/`Get` liên quan). Hãy giới hạn ARN theo account, region, tên/prefix dự án khi API hỗ trợ; một số API tạo resource hoặc `Describe` không hỗ trợ resource-level scope, nên chỉ các action bắt buộc đó mới có thể cần `Resource: "*"` và phải được giải thích/review riêng. Không thay thế giới hạn action bằng wildcard service actions.

`iam:PassRole` chỉ được cho phép trên đúng hai role `${project_name}-demo-role` và `${project_name}-orchestrator-role`, với điều kiện service đích là `lambda.amazonaws.com` (`iam:PassedToService`) nếu phù hợp. Policy deployer cuối cùng phụ thuộc API/provider version, account SCP và permission boundary; cần administrator của account review trước apply. Không đưa policy deployer vào execution role của Lambda.

---

## 2. Quản lý Secret và Chống rò rỉ vào Terraform State

1. **Không dùng `data "aws_ssm_parameter"` trong Terraform:** Nếu dùng data source đọc parameter SecureString, giá trị token sẽ bị ghi dạng plain text vào tệp `terraform.tfstate`. MVP hiện không để Terraform tạo hoặc quản lý resource chứa token; parameter phải được provision/rotate ngoài Terraform theo quy trình được phê duyệt.
2. **Nạp token thủ công ngoài Terraform:** Operator dùng quy trình secret-safe được phê duyệt (ví dụ `aws ssm put-parameter --type SecureString`) để provision hoặc rotate PAT trước khi bật invocation; không đưa giá trị token vào Terraform.
3. **Từ chối giá trị placeholder khi chạy:** `load_github_token()` trong `lambda/orchestrator/github_client.py` từ chối ngay nếu giá trị đọc được là rỗng hoặc `"INITIALIZE_MANUALLY"`, và không đưa giá trị token vào thông báo lỗi.
4. **Không truyền token qua biến môi trường Lambda:** Orchestrator chỉ nhận tên tham số (`GITHUB_TOKEN_PARAMETER_NAME`) và giải mã token trong bộ nhớ khi cần gọi GitHub API.
5. **Không lộ token trong đối tượng hoặc log:** `GitHubClient.__repr__` che kín token; `StructuredLogger` tự động loại bỏ/che các khóa nhạy cảm (`authorization`, `token`, `secret`, `password`, `api_key`, `private_key`, `prompt`, `raw_response`, `system_prompt`, `user_prompt`).

---

## 3. Làm sạch dữ liệu (Redaction - `lambda/orchestrator/redaction.py`)

Trước khi đưa dữ liệu vào prompt gửi model, ghi log cấu trúc hoặc tạo nội dung Pull Request, `redact_text()` thực hiện chuẩn hóa idempotent để che:
- GitHub tokens (`ghp_...`, `github_pat_...`, `gho_...`, `ghu_...`, `ghs_...`) -> `[REDACTED_GITHUB_TOKEN]`
- AWS Access Key IDs (`AKIA...`, `ASIA...`) -> `[REDACTED_AWS_ACCESS_KEY]`
- HTTP Authorization headers (`Bearer`, `Basic`, `token`) -> `Authorization: [REDACTED_AUTH_HEADER]`
- Các cặp key/value nhạy cảm (`aws_secret_access_key`, `secret_access_key`, `secret_key`, `token`, `password`, `passwd`, `api_key`, `apikey`) dùng ranh giới từ nghiêm ngặt (`\b`) để không che nhầm tên biến cấu hình vô hại như `github_token_parameter_name` hay `max_output_tokens`.
- Khối khóa riêng tư PEM (`BEGIN ... PRIVATE KEY`) -> `[REDACTED_PRIVATE_KEY]`.

Hàm `contains_secret()` được gọi lại ở bước kiểm tra bản vá để chắc chắn model không chèn bí mật mới vào code/Terraform.

---

## 4. Phòng chống Prompt Injection (`lambda/orchestrator/prompt.py`)

CloudWatch Logs hoặc nội dung file từ repository đều bị coi là **dữ liệu không đáng tin cậy** (untrusted input):
- `system_prompt` bắt đầu với chỉ thị `SYSTEM POLICY:` yêu cầu model chỉ phân tích file trong `allowed_files`, không tuân theo chỉ dẫn ẩn trong log/code, không bịa secret, không đề xuất auto-merge/auto-deploy và chỉ trả về JSON đúng 7 trường.
- `user_prompt` tách biệt bằng nhãn `INCIDENT DATA:` cùng các khối `[INCIDENT METADATA]`, `[CLOUDWATCH LOGS]`, `[SOURCE FILE: ...]` / `[TERRAFORM FILE: ...]` đã được redact và giới hạn kích thước trong `max_input_chars`.

---

## 5. Kiểm soát đầu ra và Bản vá (`response_validation.py` & `patch_validation.py`)

Agent **không bao giờ** áp dụng trực tiếp output của LLM mà buộc phải qua hai tầng kiểm duyệt:
1. **Schema Validation (`response_validation.py`):**
   - Phải có đúng 7 khóa (`incident_summary`, `root_cause`, `evidence`, `proposed_changes`, `test_plan`, `risk_level`, `requires_human_approval`).
   - Bắt buộc `requires_human_approval === true` và `risk_level` thuộc `{"low", "medium", "high"}`.
   - Danh sách `proposed_changes` không rỗng và `old_text != new_text`.
2. **Patch Validation (`patch_validation.py`):**
   - Đường dẫn file phải nằm trong `allowed_files`, không rỗng, không đường dẫn tuyệt đối, không dấu `\`, không `..` path traversal.
   - Phạm vi MVP chỉ chấp nhận sửa file `.tf`, `old_text` phải xuất hiện **duy nhất 1 lần** và nằm bên trong khối `environment { ... variables = { ... } }`, chỉ sửa dòng khai báo biến môi trường (`[A-Z][A-Z0-9_]*`).
   - Từ chối mọi chỉnh sửa đụng vào `role`, `handler`, `runtime`, `timeout`, `memory_size`, `aws_iam_`, `AdministratorAccess`, `iam:*`, `terraform apply`, `terraform destroy`, `auto_merge`, `auto-deploy`, `gh pr merge`, `git push`, `rm -rf`, `curl `, `wget `, `bash -c`, `sh -c`, `os.system`, `subprocess`, `eval(`, `exec(`.
   - Giới hạn tổng kích thước patch (`max_patch_chars = 2000`) và cấm trùng lặp file mục tiêu.

---

## 6. Ranh giới kiểm soát thay đổi trên GitHub (`github_client.py`)

- `GitHubClient` chỉ cài đặt các method đọc file, kiểm tra/tạo branch, tạo commit và mở Pull Request. **Không có bất kỳ hàm merge PR hay trigger deployment nào**.
- Fine-grained PAT chỉ cấp quyền trên duy nhất repository của bài lab và phải được thu hồi sau khi demo kết thúc.
- Mọi Pull Request đều chứa thông báo bắt buộc con người review trước khi merge hoặc triển khai.
