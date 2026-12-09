# Hướng dẫn triển khai (Deployment Guide)

Tài liệu này hướng dẫn từng bước cấu hình biến, triển khai hạ tầng AWS bằng Terraform và nạp GitHub token an toàn vào AWS SSM Parameter Store.

> **Lưu ý:** Không có lệnh `terraform apply` hay triển khai AWS nào được chạy tự động trong quá trình tạo repo này. Bạn thực hiện các lệnh bên dưới thủ công trên máy có kết nối AWS CLI / Terraform.

---

## Bước 1: Tạo tệp cấu hình `terraform/terraform.tfvars`

Sao chép tệp mẫu không chứa secret:

```powershell
Copy-Item terraform/terraform.tfvars.example terraform/terraform.tfvars
```

Mở `terraform/terraform.tfvars` (tệp này đã được liệt kê trong `.gitignore` để tránh commit nhầm) và cấu hình đầy đủ **17 biến Terraform** theo bảng sau:

| # | Biến Terraform | Kiểu | Mặc định | Ghi chú cấu hình |
|---|---|---|---|---|
| 1 | `project_name` | `string` | `"aws-self-healing-agent"` | Chỉ gồm chữ thường, số và dấu `-`, dài 3–32 ký tự |
| 2 | `aws_region` | `string` | `"us-east-1"` | Region triển khai toàn bộ tài nguyên |
| 3 | `github_owner` | `string` | *(Bắt buộc)* | Tài khoản hoặc Organization GitHub của bạn |
| 4 | `github_repository` | `string` | *(Bắt buộc)* | Tên repository GitHub chứa mã nguồn dự án |
| 5 | `github_base_branch` | `string` | `"main"` | Branch gốc nhận Pull Request |
| 6 | `github_token_parameter_name` | `string` | `"/aws-self-healing-agent/github-token"` | Phải bắt đầu bằng `/` |
| 7 | `bedrock_model_id` | `string` | *(Bắt buộc)* | Model ID trên Amazon Bedrock (xem lưu ý tại `workshop/prerequisites.md`) |
| 8 | `log_retention_days` | `number` | `7` | Một trong các giá trị `1, 3, 5, 7, 14, 30` |
| 9 | `demo_lambda_memory_size` | `number` | `128` | `>= 128` MB |
| 10 | `demo_lambda_timeout` | `number` | `10` | `>= 1` giây |
| 11 | `orchestrator_lambda_memory_size` | `number` | `256` | `>= 128` MB |
| 12 | `orchestrator_lambda_timeout` | `number` | `60` | `>= 10` giây |
| 13 | `log_lookback_minutes` | `number` | `15` | `>= 1` phút |
| 14 | `max_log_lines` | `number` | `50` | `>= 1` dòng |
| 15 | `max_input_chars` | `number` | `12000` | `>= 1000` ký tự |
| 16 | `max_output_tokens` | `number` | `1500` | `>= 128` token |
| 17 | `allowed_files` | `list(string)` | `["lambda/demo/handler.py", "terraform/demo_lambda.tf", "terraform/variables.tf"]` | Danh sách file allowlist không rỗng |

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
- 1 SSM Parameter `SecureString` với giá trị khởi tạo giữ chỗ `INITIALIZE_MANUALLY`.

Đối chiếu plan với các tài nguyên dự kiến; kiểm tra hai log group, Lambda environment variables, alarm dimension `FunctionName`, EventBridge alarm name/state filter, target và `aws_lambda_permission.source_arn`. Plan không xác nhận alarm transition hay event delivery thực tế. Không sửa lỗi demo có chủ đích `REQUIRED_BUKET`.

Xác nhận trong `terraform/demo_lambda.tf` vẫn giữ biến cấu hình lỗi có chủ đích `REQUIRED_BUKET = "self-healing-demo"` để phục vụ kịch bản demo.

---

## Bước 4: Triển khai hạ tầng (`terraform apply`)

```powershell
terraform -chdir=terraform apply
```

Nhập `yes` khi được hỏi. Sau khi hoàn tất, ghi nhận các giá trị non-secret từ `terraform -chdir=terraform output` (tên 2 Lambda, tên Alarm, tên EventBridge rule, tên SSM parameter). Việc apply chỉ được thực hiện sau owner authorization, review plan, xác nhận account/region/model, quyền GitHub tối thiểu và thiết lập budget alert; chưa có triển khai AWS nào được xác nhận trong repo này.

---

## Bước 5: Nạp GitHub Token thật vào SSM Parameter Store (Thủ công)

Terraform cố tình dùng giá trị giữ chỗ `"INITIALIZE_MANUALLY"` kết hợp `lifecycle { ignore_changes = [value] }` để token thật không bao giờ nằm trong Terraform state hoặc file `.tfvars`.

Thay `<YOUR_GITHUB_PAT_PLACEHOLDER>` bằng Fine-grained PAT thật của bạn và `<AWS_REGION>` bằng giá trị `var.aws_region` (ví dụ `us-east-1`), sau đó chạy:

```powershell
aws ssm put-parameter `
  --name "/aws-self-healing-agent/github-token" `
  --type "SecureString" `
  --value "<YOUR_GITHUB_PAT_PLACEHOLDER>" `
  --overwrite `
  --region us-east-1
```

> **Cảnh báo bảo mật:** Không lưu lệnh chứa token thật vào file trong repository hoặc lịch sử shell công khai. Kiểm tra lại metadata (không in value):

```powershell
aws ssm describe-parameters `
  --parameter-filters "Key=Name,Values=/aws-self-healing-agent/github-token" `
  --region us-east-1
```

Tiếp tục sang [`workshop/testing.md`](testing.md) để thực hiện kiểm thử offline và end-to-end.
