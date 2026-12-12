---
title: "Terraform State & Triển khai AWS"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

### Mục tiêu học tập

Sau khi hoàn thành phần này, bạn sẽ:
- Khởi tạo **xô S3 lưu Remote State** có đầy đủ lớp bảo vệ từ thư mục `terraform/bootstrap/`.
- Kết nối thư mục ứng dụng chính (`terraform/`) với S3 backend sử dụng khóa gốc (`use_lockfile = true`).
- Kiểm duyệt bản nháp (`27 to add, 0 to change, 0 to destroy`) và triển khai thành công toàn bộ **27 tài nguyên AWS Serverless** lên `us-east-1`.
- Xác nhận **đăng ký nhận email cảnh báo SNS** để các chuông báo động gửi mail hoạt động ngay.

---

## 1. Chuẩn bị file biến cục bộ (Không commit lên Git)

### Bước 1.1 — Biến khởi tạo State (`terraform/bootstrap/bootstrap.tfvars`)

```hcl
aws_region        = "us-east-1"
state_bucket_name = "sh-tfstate-phuctien-us-east-1-2026"
```

### Bước 1.2 — Biến triển khai ứng dụng (`terraform/terraform.tfvars`)

Sao chép từ `terraform/terraform.tfvars.example` sang `terraform/terraform.tfvars` (đã ẩn trong `.gitignore`) và điền giá trị thật. Tuyệt đối không để `monthly_budget_limit_usd = 0` (giá trị chặn chạy nhầm).

| Biến cấu hình | Giá trị sử dụng trong lab | Mục đích |
|---|---|---|
| `project_name` | `aws-self-healing-agent` | Tiền tố đặt tên tài nguyên |
| `aws_region` | `us-east-1` | Khu vực triển khai AWS |
| `github_owner` / `github_repository` | `PhucTien2103` / `AWS-Self-Healing` | Kho GitHub test riêng |
| `github_base_branch` | `main` | Nhánh chính đã khóa bảo vệ |
| `github_token_parameter_name` | `/self-healing-agent/github-token` | Chỉ truyền đường dẫn SSM |
| `operations_email` | Email vận hành đã duyệt | Nhận cảnh báo SNS & Budget |
| `monthly_budget_limit_usd` | `10` | Hạn mức báo động chi phí/tháng (USD) |
| `bedrock_model_id` | `amazon.nova-lite-v1:0` | Mã model Amazon Bedrock gọi trực tiếp |
| `allowed_files` | `lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf` | Danh sách tệp cho phép đọc |

---

## 2. Tạo xô S3 lưu Terraform Remote State (`M-02`)

Triển khai `terraform/bootstrap/` trước để tạo 6 tài nguyên: xô S3, Ownership Controls (`BucketOwnerEnforced`), Public Access Block (bật cả 4 cờ), mã hóa `AES256`, `Versioning: Enabled` và chính sách bắt buộc TLS — kèm `force_destroy = false` và `prevent_destroy = true`.

```powershell
terraform -chdir=terraform/bootstrap init -backend=false
terraform -chdir=terraform/bootstrap validate
terraform -chdir=terraform/bootstrap plan -var-file="bootstrap.tfvars" -out="bootstrap.tfplan"
terraform -chdir=terraform/bootstrap apply "bootstrap.tfplan"
```

{{% notice tip %}}
**Mẹo xử lý lỗi trên Windows PowerShell:**
1. Luôn bọc dấu ngoặc kép quanh `-var-file="bootstrap.tfvars"` và `-out="bootstrap.tfplan"` để PowerShell 5.1 không tách nhầm tên file ở dấu chấm (`.`).
2. Nếu mạng IPv6 bị rớt khi tải plugin trong khi máy đã có sẵn cache ở `terraform/.terraform/providers`, thêm cờ `-plugin-dir="../.terraform/providers"` vào lệnh `init`.
{{% /notice %}}

**Kết quả kỳ vọng:** `Apply complete! Resources: 6 added, 0 changed, 0 destroyed.`

![Tạo thành công xô S3 lưu State (6 tài nguyên)](/images/5-workshop/H-LIVE-02_M-02_state-bucket-bootstrap.png)

---

## 3. Kết nối S3 Backend & Duyệt bản nháp `plan` (`M-02`, `M-03`)

Tạo file `terraform/backend.tf` khai báo backend S3:

```hcl
terraform {
  backend "s3" {}
}
```

Khởi tạo thư mục `terraform/` nối với xô S3 (có bật mã hóa và khóa gốc `use_lockfile=true` trên Terraform `>= 1.10.0`), sau đó lập bản nháp `deployment-lab.tfplan`:

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=sh-tfstate-phuctien-us-east-1-2026" `
  -backend-config="key=aws-self-healing/lab/terraform.tfstate" `
  -backend-config="region=us-east-1" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
terraform -chdir=terraform plan -out="deployment-lab.tfplan"
```

**Tiêu chí duyệt bản nháp (`M-03`):**
- Đúng `Plan: 27 to add, 0 to change, 0 to destroy.` (không xóa/thay thế tài nguyên ngoài ý muốn).
- `github_token_parameter_name` chỉ hiện **đường dẫn** SSM, không lộ giá trị bí mật.
- Khóa S3 lockfile tự động giữ và nhả sạch sẽ (`Releasing state lock...`).

![Khởi tạo thành công S3 Backend cho ứng dụng](/images/5-workshop/H-STATE-01_M-02_app-backend-s3-init.jpg)
![Bản nháp Terraform Plan: 27 tài nguyên sẽ được tạo](/images/5-workshop/H-PLAN-01_M-03_terraform-plan.png)

---

## 4. Triển khai 27 tài nguyên AWS & Xác nhận SNS (`H-APPLY-01`, `M-04`, `M-19`)

Chạy áp dụng đúng file plan đã duyệt (không dùng `-auto-approve` ở lần triển khai đầu tiên):

```powershell
terraform -chdir=terraform apply "deployment-lab.tfplan"
```

### Danh mục 27 tài nguyên đã triển khai

| Nhóm | Tài nguyên AWS được tạo |
|---|---|
| **Compute & IAM** | 2 hàm Lambda Python 3.12 (`demo` và `orchestrator`), 2 IAM Role phân quyền tối thiểu, cấu hình retry bất đồng bộ (2 lần thử lại, 3600s), quyền gọi từ EventBridge |
| **Giám sát & Cảnh báo** | 2 CloudWatch Log Groups (lưu 7 ngày), **8 CloudWatch Metric Alarms**, 1 SNS Topic + đăng ký Email, 1 AWS Budget (`$10 USD/tháng`) |
| **Sự kiện & Dự phòng** | 1 EventBridge Rule + Target, **2 hàng đợi SQS có mã hóa** (`eventbridge-dlq` và `async-failure-dlq`, bật `prevent_destroy`), chính sách hàng đợi giới hạn theo Rule ARN |
| **Điều phối** | 1 bảng DynamoDB on-demand (`aws-self-healing-agent-incident-coordination`, bật SSE, TTL và `prevent_destroy`) |

![Triển khai thành công 27/27 tài nguyên AWS (đã che Account ID)](/images/5-workshop/H-APPLY-01_terraform-apply.png)

### Xác nhận đăng ký Email SNS & Kiểm tra AWS Console

Mở hộp thư vận hành, tìm email **AWS Notification - Subscription Confirmation** và bấm **Confirm subscription**. Sau đó mở **AWS Console → Lambda → Functions (`us-east-1`)** để xác nhận cả 2 hàm đang ở trạng thái `Active`.

![Xác nhận đăng ký nhận email cảnh báo SNS thành công](/images/5-workshop/H-LIVE-19_M-19_sns-confirmed.png)
![Giao diện AWS Lambda Console hiển thị đủ 2 hàm Python 3.12](/images/5-workshop/H-LIVE-04_M-04_aws-console-lambdas.png)
