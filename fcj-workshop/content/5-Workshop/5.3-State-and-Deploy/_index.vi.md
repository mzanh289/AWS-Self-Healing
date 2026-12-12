---
title: "Terraform State & Triển khai AWS"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

#### 1. Tạo 2 file biến `.tfvars` trên máy

Hai file này chỉ lưu cục bộ, không commit lên Git:

1. `terraform/bootstrap/bootstrap.tfvars`:

```hcl
aws_region        = "us-east-1"
state_bucket_name = "sh-tfstate-phuctien-us-east-1-2026"
```

2. `terraform/terraform.tfvars` (copy từ `terraform.tfvars.example` rồi điền giá trị thật; `monthly_budget_limit_usd` phải `> 0`):

| Biến | Giá trị thực tế | Ghi chú |
|---|---|---|
| `project_name` | `aws-self-healing-agent` | Tiền tố tên tài nguyên |
| `aws_region` | `us-east-1` | Khu vực triển khai |
| `github_owner` / `github_repository` | `PhucTien2103` / `AWS-Self-Healing` | Repo test riêng |
| `github_base_branch` | `main` | Nhánh chính đã khóa |
| `github_token_parameter_name` | `/self-healing-agent/github-token` | Đường dẫn SSM (không ghi token) |
| `operations_email` | Email nhận cảnh báo | Nhận thông báo SNS & Budget |
| `monthly_budget_limit_usd` | `10` | Mức cảnh báo chi phí/tháng (USD) |
| `bedrock_model_id` | `amazon.nova-lite-v1:0` | Model ID Bedrock trực tiếp |
| `allowed_files` | `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf` | Danh sách file được phép đọc |

---

#### 2. Tạo xô S3 lưu Terraform remote state (`M-02`)

Chạy `terraform/bootstrap/` trước để tạo xô S3 có bật Versioning, mã hóa AES256, Public Access Block, BucketOwnerEnforced, TLS-only policy, `force_destroy = false` và `prevent_destroy = true`:

```powershell
terraform -chdir=terraform/bootstrap init -backend=false
terraform -chdir=terraform/bootstrap validate
terraform -chdir=terraform/bootstrap plan -var-file="bootstrap.tfvars" -out="bootstrap.tfplan"
terraform -chdir=terraform/bootstrap apply "bootstrap.tfplan"
```

{{% notice tip %}}
Trên Windows PowerShell 5.1, nhớ bọc dấu ngoặc kép quanh `"bootstrap.tfvars"` và `"bootstrap.tfplan"` để không bị tách chữ ở dấu chấm (`.`). Nếu tải plugin qua IPv6 bị rớt trong khi đã có sẵn cache ở `terraform/.terraform/providers`, thêm `-plugin-dir="../.terraform/providers"` vào lệnh `init`.
{{% /notice %}}

Kết quả: `Apply complete! Resources: 6 added, 0 changed, 0 destroyed.`

![Tạo thành công xô S3 lưu State (6 tài nguyên)](/images/5-workshop/H-LIVE-02_M-02_state-bucket-bootstrap.png)

---

#### 3. Nối S3 backend và lập bản nháp `plan` (`M-02`, `M-03`)

1. Tạo file `terraform/backend.tf`:

```hcl
terraform {
  backend "s3" {}
}
```

2. Chạy `init` nối với xô S3 (bật mã hóa và `use_lockfile=true`) rồi xuất bản nháp `deployment-lab.tfplan`:

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=sh-tfstate-phuctien-us-east-1-2026" `
  -backend-config="key=aws-self-healing/lab/terraform.tfstate" `
  -backend-config="region=us-east-1" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
terraform -chdir=terraform plan -out="deployment-lab.tfplan"
```

Kiểm tra dòng cuối báo `Plan: 27 to add, 0 to change, 0 to destroy.`, không lộ bí mật nào và nhả khóa state thành công.

![Khởi tạo thành công S3 Backend cho ứng dụng](/images/5-workshop/H-STATE-01_M-02_app-backend-s3-init.jpg)
![Bản nháp Terraform Plan: 27 tài nguyên sẽ được tạo](/images/5-workshop/H-PLAN-01_M-03_terraform-plan.png)

---

#### 4. Triển khai 27 tài nguyên và xác nhận email SNS (`H-APPLY-01`, `M-04`, `M-19`)

1. Chạy áp dụng đúng file plan đã xem:

```powershell
terraform -chdir=terraform apply "deployment-lab.tfplan"
```

| Nhóm | Tài nguyên AWS đã tạo |
|---|---|
| Compute & IAM | 2 hàm Lambda Python 3.12 (`demo`, `orchestrator`), 2 IAM role/policy, cấu hình retry (2 lần, 3600s), quyền gọi từ EventBridge |
| Giám sát & Chi phí | 2 CloudWatch Log Groups (7 ngày), 8 CloudWatch Alarms, 1 SNS Topic + Email, 1 AWS Budget (`$10/tháng`) |
| Sự kiện & Hàng đợi | 1 EventBridge Rule + Target, 2 hàng đợi SQS có mã hóa (`eventbridge-dlq`, `async-failure-dlq`, bật `prevent_destroy`), SQS policy |
| Điều phối | 1 bảng DynamoDB on-demand (`aws-self-healing-agent-incident-coordination`, SSE, TTL, `prevent_destroy`) |

![Triển khai thành công 27/27 tài nguyên AWS (đã che Account ID)](/images/5-workshop/H-APPLY-01_terraform-apply.png)

2. Mở hộp thư, tìm mail **AWS Notification - Subscription Confirmation** và bấm **Confirm subscription**.
3. Vào **AWS Console → Lambda → Functions (`us-east-1`)** kiểm tra cả 2 hàm đều đang ở trạng thái `Active`.

![Xác nhận đăng ký nhận email cảnh báo SNS thành công](/images/5-workshop/H-LIVE-19_M-19_sns-confirmed.png)
![Giao diện AWS Lambda Console hiển thị đủ 2 hàm Python 3.12](/images/5-workshop/H-LIVE-04_M-04_aws-console-lambdas.png)
