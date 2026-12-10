# Hướng dẫn triển khai (Deployment Guide)

Tài liệu này hướng dẫn từng bước cấu hình biến, triển khai hạ tầng AWS bằng Terraform và nạp GitHub token an toàn vào AWS SSM Parameter Store.

> **Lưu ý:** Không có lệnh `terraform apply` hay triển khai AWS nào được chạy tự động trong quá trình tạo repo này. Bạn thực hiện các lệnh bên dưới thủ công trên máy có kết nối AWS CLI / Terraform.

---

## Bước 1: Tạo tệp cấu hình `terraform/terraform.tfvars`

Sao chép tệp mẫu không chứa secret:

```powershell
Copy-Item terraform/terraform.tfvars.example terraform/terraform.tfvars
```

Mở `terraform/terraform.tfvars` (tệp này đã được liệt kê trong `.gitignore` để tránh commit nhầm) và cấu hình đầy đủ **18 biến Terraform** theo bảng sau:

| # | Biến Terraform | Kiểu | Mặc định | Ghi chú cấu hình |
|---|---|---|---|---|
| 1 | `project_name` | `string` | `"aws-self-healing-agent"` | Chỉ gồm chữ thường, số và dấu `-`, dài 3–32 ký tự |
| 2 | `aws_region` | `string` | `"us-east-1"` | Region triển khai toàn bộ tài nguyên |
| 3 | `github_owner` | `string` | *(Bắt buộc)* | Tài khoản hoặc Organization GitHub của bạn |
| 4 | `github_repository` | `string` | *(Bắt buộc)* | Tên repository GitHub chứa mã nguồn dự án |
| 5 | `github_base_branch` | `string` | `"main"` | Branch gốc nhận Pull Request |
| 6 | `github_token_parameter_name` | `string` | `"/aws-self-healing-agent/github-token"` | Phải bắt đầu bằng `/` |
| 7 | `bedrock_model_id` | `string` | `amazon.nova-lite-v1:0` | Mặc định là Nova Lite direct; xác nhận account/Region trước khi triển khai. Chỉ chọn Nova Pro khi bật quyền fallback. |
| 8 | `enable_nova_pro_fallback` | `bool` | `false` | Chỉ bật nếu cho phép operator chuyển thủ công sang Nova Pro; không bật automatic fallback. |
| 9 | `log_retention_days` | `number` | `7` | Một trong các giá trị `1, 3, 5, 7, 14, 30` |
| 10 | `demo_lambda_memory_size` | `number` | `128` | `>= 128` MB |
| 11 | `demo_lambda_timeout` | `number` | `10` | `>= 1` giây |
| 12 | `orchestrator_lambda_memory_size` | `number` | `256` | `>= 128` MB |
| 13 | `orchestrator_lambda_timeout` | `number` | `120` | `>= 10` giây; Bedrock SDK timeout 3 s connect / 20 s read, tối đa một application retry |
| 14 | `log_lookback_minutes` | `number` | `15` | `>= 1` phút |
| 15 | `max_log_lines` | `number` | `50` | `>= 1` dòng |
| 16 | `max_input_chars` | `number` | `12000` | `>= 1000` ký tự |
| 17 | `max_output_tokens` | `number` | `1500` | `>= 128` token |
| 18 | `allowed_files` | `list(string)` | `["lambda/demo/handler.py", "terraform/demo_lambda.tf", "terraform/variables.tf"]` | Danh sách file allowlist không rỗng |

---

## Bước 2: Kiểm tra định dạng và hợp lệ hóa Terraform

Chạy từ thư mục gốc repository (ví dụ `D:\CODE\AWS\AWS Self-Healing`):

```powershell
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform init
terraform -chdir=terraform validate
```

Kỳ vọng:
- `fmt -check` không báo sai định dạng.
- `init` tải xong provider `hashicorp/aws` (`~> 5.0`) và `hashicorp/archive` (`~> 2.4`).
- `validate` trả về `Success! The configuration is valid.`

`plan` chỉ là kiểm tra cấu trúc; dùng giá trị placeholder, không dùng credential thật. Không chạy `apply`/`destroy` trong bước kiểm tra. `terraform init` có thể tạo `.terraform/` và lockfile; kiểm tra policy repo trước khi đưa file sinh ra vào version control.

---

## Bước 3: Xem trước kế hoạch triển khai (`terraform plan`)

Chỉ dùng `plan` sau khi owner đã xác nhận Bedrock model ID/profile, Converse support, region và IAM scope. Nếu lựa chọn chưa được xác nhận, chỉ dùng placeholder không apply được để kiểm tra cấu trúc; kế hoạch đó không chứng minh model tồn tại, đã bật hoặc được phép gọi.

```powershell
terraform -chdir=terraform plan
```

Kiểm tra kỹ các tài nguyên sẽ được tạo:
- 2 Lambda functions (`<project_name>-demo`, `<project_name>-orchestrator`) đóng gói qua `archive_file`.
- 2 IAM roles + inline policies theo Least Privilege.
- 2 CloudWatch Log Groups với `retention_in_days = var.log_retention_days`.
- 1 CloudWatch Metric Alarm (`<project_name>-demo-errors`) trên metric `AWS/Lambda` `Errors >= 1`.
- 1 EventBridge Rule (`<project_name>-demo-alarm-rule`) + Target + `aws_lambda_permission`.
- Không tạo hoặc quản lý SSM parameter bằng Terraform; parameter `SecureString` phải được tạo/cập nhật ngoài Terraform theo quy trình quản lý secret được phê duyệt.

Đối chiếu plan với các tài nguyên dự kiến; kiểm tra hai log group, Lambda environment variables, alarm dimension `FunctionName`, EventBridge alarm name/state filter, target và `aws_lambda_permission.source_arn`. Plan không xác nhận alarm transition hay event delivery thực tế. Không sửa lỗi demo có chủ đích `REQUIRED_BUKET`.

Xác nhận trong `terraform/demo_lambda.tf` vẫn giữ biến cấu hình lỗi có chủ đích `REQUIRED_BUKET = "self-healing-demo"` để phục vụ kịch bản demo.

---

## Deployment gate trước Bước 4

Không chạy `terraform apply` cho đến khi có đủ: shared contract sign-off; owner-approved Bedrock model/Region/routing and exact IAM scope; authorized review of any legacy SSM state ownership; approved GitHub repository and least-privilege credential; budget/cost boundary; and named acceptance of the documented concurrency, closed-PR recovery, heuristic-redaction and patch-boundary risks. This R1 work performed no deployment and does not grant authorization.

## Bước 4: Triển khai hạ tầng (`terraform apply`)

```powershell
terraform -chdir=terraform apply
```

Nhập `yes` khi được hỏi. Sau khi hoàn tất, ghi nhận các giá trị non-secret từ `terraform -chdir=terraform output` (tên 2 Lambda, tên Alarm, tên EventBridge rule, tên SSM parameter). Việc apply chỉ được thực hiện sau owner authorization, review plan, xác nhận account/region/model, quyền GitHub tối thiểu và thiết lập budget alert; chưa có triển khai AWS nào được xác nhận trong repo này.

---

## Tiền điều kiện cho Bước 4: Provision GitHub token trong SSM ngoài Terraform

Thực hiện trước khi apply để parameter tồn tại trước khi có thể phát sinh invocation. Terraform không tạo hoặc quản lý parameter chứa token. Parameter `SecureString` phải được provision/rotate out-of-band bằng quy trình secret-safe đã được tổ chức phê duyệt; truyền cùng parameter path và Region đã cấu hình. Không đặt token thật trong `.tf`, `.tfvars`, command-line arguments, shell history, logs hoặc Terraform state; không dùng lệnh CLI có giá trị token literal. Không in giá trị parameter để xác minh.

**Chuyển đổi từ cấu hình cũ:** nếu Terraform state hiện tại còn theo dõi `aws_ssm_parameter.github_token`, không chạy `terraform apply` sau khi bỏ resource cho đến khi operator có thẩm quyền rà soát state history và thực hiện migration state-only được phê duyệt để bỏ resource khỏi state mà không xóa parameter từ AWS. Không đọc/in secret value khi rà soát; nếu state có thể đã chứa token thật, xử lý theo quy trình incident/secret rotation. Việc migration này không được thực hiện trong task R0.

Đảm bảo parameter tồn tại trước khi bật Lambda trigger. Xác minh metadata (tên, loại, Region; tuyệt đối không in value) bằng quy trình được phê duyệt:

```powershell
aws ssm describe-parameters `
  --parameter-filters "Key=Name,Values=/aws-self-healing-agent/github-token" `
  --region us-east-1
```

Tiếp tục sang [`workshop/testing.md`](testing.md) để thực hiện kiểm thử offline và end-to-end.
