---
title: "Khởi tạo S3 Remote State"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.3.1. </b> "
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

#### 3. Kết nối ứng dụng với S3 backend (`M-02`)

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
