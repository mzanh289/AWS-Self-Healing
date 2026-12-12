---
title: "Terraform State & Triển khai AWS"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

#### 1. Chuẩn bị các tệp biến `.tfvars` cục bộ

Hai tệp cấu hình sau chỉ lưu trữ cục bộ và không được đưa lên Git:

1. `terraform/bootstrap/bootstrap.tfvars`:

```hcl
aws_region        = "us-east-1"
state_bucket_name = "sh-tfstate-phuctien-us-east-1-2026"
```

2. `terraform/terraform.tfvars` (sao chép từ `terraform.tfvars.example` và điền giá trị thực tế; `monthly_budget_limit_usd` bắt buộc `> 0`):

| Biến | Giá trị sử dụng | Mô tả |
|---|---|---|
| `project_name` | `aws-self-healing-agent` | Tiền tố đặt tên tài nguyên |
| `aws_region` | `us-east-1` | Khu vực triển khai AWS |
| `github_owner` / `github_repository` | `PhucTien2103` / `AWS-Self-Healing` | Kho GitHub thử nghiệm |
| `github_base_branch` | `main` | Nhánh gốc được bảo vệ |
| `github_token_parameter_name` | `/self-healing-agent/github-token` | Đường dẫn SSM (không chứa giá trị token) |
| `operations_email` | Email vận hành | Địa chỉ nhận cảnh báo SNS và Budget |
| `monthly_budget_limit_usd` | `10` | Ngưỡng cảnh báo chi phí hàng tháng (USD) |
| `bedrock_model_id` | `amazon.nova-lite-v1:0` | Model ID Bedrock trực tiếp |
| `allowed_files` | `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf` | Danh sách tệp được phép đọc |

---

#### 2. Khởi tạo S3 bucket lưu Terraform remote state (`M-02`)

1. Triển khai `terraform/bootstrap/` để tạo S3 bucket có Versioning, mã hóa AES256, Public Access Block, BucketOwnerEnforced, chính sách chỉ cho phép TLS, `force_destroy = false` và `prevent_destroy = true`:

```powershell
terraform -chdir=terraform/bootstrap init -backend=false
terraform -chdir=terraform/bootstrap validate
terraform -chdir=terraform/bootstrap plan -var-file="bootstrap.tfvars" -out="bootstrap.tfplan"
terraform -chdir=terraform/bootstrap apply "bootstrap.tfplan"
```

{{% notice tip %}}
Trên Windows PowerShell 5.1, cần đặt `"bootstrap.tfvars"` và `"bootstrap.tfplan"` trong dấu ngoặc kép để tránh PowerShell tách tham số tại dấu chấm (`.`). Trường hợp kết nối tải provider qua IPv6 gặp gián đoạn khi `terraform/.terraform/providers` đã được lưu cục bộ, có thể bổ sung `-plugin-dir="../.terraform/providers"` vào lệnh `init`.
{{% /notice %}}

Xác nhận kết quả hiển thị `Apply complete! Resources: 6 added, 0 changed, 0 destroyed.` kèm 3 giá trị `Outputs`:

![Tạo thành công S3 bucket lưu State (6 tài nguyên)](/images/5-workshop/H-LIVE-02_M-02_state-bucket-bootstrap.png)

2. Mở **Amazon S3 → Buckets** trên AWS Console và xác nhận bucket `sh-tfstate-phuctien-us-east-1-2026` đã được khởi tạo tại `US East (N. Virginia) us-east-1`:

![Giao diện AWS S3 Console hiển thị S3 bucket lưu remote state](/images/5-workshop/H-LIVE-02_M-02_aws-console-s3-bucket.png)

---

#### 3. Kết nối S3 backend và kiểm duyệt bản `plan` (`M-02`, `M-03`)

1. Tạo tệp `terraform/backend.tf` khai báo backend S3:

```hcl
terraform {
  backend "s3" {}
}
```

2. Chạy `terraform init` kết nối tới S3 bucket với mã hóa và khóa gốc `use_lockfile=true`:

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=sh-tfstate-phuctien-us-east-1-2026" `
  -backend-config="key=aws-self-healing/lab/terraform.tfstate" `
  -backend-config="region=us-east-1" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
```

Xác nhận Terraform thông báo `Successfully configured the backend "s3"!`:

![Khởi tạo thành công S3 Backend cho ứng dụng](/images/5-workshop/H-STATE-01_M-02_app-backend-s3-init.jpg)

3. Tạo tệp kế hoạch thực thi `deployment-lab.tfplan` để kiểm duyệt trước khi triển khai:

```powershell
terraform -chdir=terraform plan -out="deployment-lab.tfplan"
```

Kiểm tra dòng tổng kết hiển thị `Plan: 27 to add, 0 to change, 0 to destroy.`, không có giá trị bí mật trong phần đầu ra và khóa state được giải phóng bình thường:

![Bản kế hoạch Terraform Plan: 27 tài nguyên sẽ được tạo](/images/5-workshop/H-PLAN-01_M-03_terraform-plan.png)

---

#### 4. Triển khai 27 tài nguyên và xác minh trên AWS Console (`H-APPLY-01`, `M-03`, `M-04`, `M-19`)

1. Áp dụng đúng tệp kế hoạch đã kiểm duyệt:

```powershell
terraform -chdir=terraform apply "deployment-lab.tfplan"
```

| Nhóm | Tài nguyên AWS đã triển khai |
|---|---|
| Compute & IAM | 2 hàm Lambda Python 3.12 (`demo`, `orchestrator`), 2 IAM role/policy, cấu hình retry bất đồng bộ (2 lần, 3600s), quyền gọi từ EventBridge |
| Giám sát & Chi phí | 2 CloudWatch Log Groups (lưu 7 ngày), 8 CloudWatch Alarms, 1 SNS Topic + đăng ký Email, 1 AWS Budget (`$10/tháng`) |
| Sự kiện & Hàng đợi | 1 EventBridge Rule + Target, 2 hàng đợi SQS có mã hóa (`eventbridge-dlq`, `async-failure-dlq`, bật `prevent_destroy`), SQS queue policy |
| Điều phối | 1 bảng DynamoDB on-demand (`aws-self-healing-agent-incident-coordination`, SSE, TTL, `prevent_destroy`) |

Xác nhận đầu ra báo `Apply complete! Resources: 27 added, 0 changed, 0 destroyed.`:

![Triển khai thành công 27/27 tài nguyên AWS (đã che Account ID)](/images/5-workshop/H-APPLY-01_terraform-apply.png)

2. Mở hộp thư vận hành, tìm email **AWS Notification - Subscription Confirmation** và chọn **Confirm subscription** đến khi hiển thị `Subscription confirmed!`:

![Xác nhận đăng ký nhận email cảnh báo SNS thành công](/images/5-workshop/H-LIVE-19_M-19_sns-confirmed.png)

3. Truy cập **AWS Console → Lambda → Functions (`us-east-1`)** để xác nhận cả 2 hàm Python 3.12 (`aws-self-healing-agent-demo` và `aws-self-healing-agent-orchestrator`) đã được triển khai thành công:

![Giao diện AWS Lambda Console hiển thị đủ 2 hàm Python 3.12](/images/5-workshop/H-LIVE-04_M-04_aws-console-lambdas.png)

4. Truy cập **AWS Console → IAM → Roles** và kiểm tra đủ 2 IAM Role phân quyền tối thiểu (`aws-self-healing-agent-demo-role` và `aws-self-healing-agent-orchestrator-role`) với trusted entity là `AWS Service: lambda`:

![Giao diện AWS IAM Console hiển thị đủ 2 Role thực thi của Demo và Orchestrator](/images/5-workshop/H-LIVE-03_M-03_aws-console-iam-roles.png)
