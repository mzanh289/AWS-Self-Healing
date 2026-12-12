---
title: "Terraform State & Triển khai AWS"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

## 1. Khởi tạo xô S3 lưu Terraform Remote State (`M-02`)

Chạy thư mục `terraform/bootstrap/` trước để tạo xô S3 riêng tư có bật Versioning, mã hóa AES256, chặn truy cập công khai (`Public Access Block`), bắt buộc TLS và `prevent_destroy = true`:

```powershell
terraform -chdir=terraform/bootstrap init -backend=false
terraform -chdir=terraform/bootstrap validate
terraform -chdir=terraform/bootstrap plan -var-file="bootstrap.tfvars" -out="bootstrap.tfplan"
terraform -chdir=terraform/bootstrap apply "bootstrap.tfplan"
```

![Tạo thành công xô S3 lưu State (6 tài nguyên)](/images/5-workshop/H-LIVE-02_M-02_state-bucket-bootstrap.png)

---

## 2. Kết nối S3 Backend & Duyệt bản nháp `plan` (`M-02`, `M-03`)

Thêm file `terraform/backend.tf` (`backend "s3" {}`), khởi tạo với khóa gốc trên S3 (`use_lockfile=true`) và lưu bản nháp `deployment-lab.tfplan` để kiểm duyệt:

```powershell
terraform -chdir=terraform init `
  -backend-config="bucket=sh-tfstate-phuctien-us-east-1-2026" `
  -backend-config="key=aws-self-healing/lab/terraform.tfstate" `
  -backend-config="region=us-east-1" `
  -backend-config="encrypt=true" `
  -backend-config="use_lockfile=true"
terraform -chdir=terraform plan -out="deployment-lab.tfplan"
```

![Khởi tạo thành công S3 Backend cho ứng dụng](/images/5-workshop/H-STATE-01_M-02_app-backend-s3-init.jpg)
![Bản nháp Terraform Plan: 27 tài nguyên sẽ được tạo](/images/5-workshop/H-PLAN-01_M-03_terraform-plan.png)

---

## 3. Triển khai 27 tài nguyên lên AWS & Xác nhận email SNS (`H-APPLY-01`, `M-04`, `M-19`)

```powershell
terraform -chdir=terraform apply "deployment-lab.tfplan"
```

Ngay sau khi `apply` xong, mở hộp thư email vận hành và bấm **Confirm subscription** trong thư của AWS Notifications để kích hoạt cảnh báo.

![Triển khai thành công 27/27 tài nguyên AWS (đã che Account ID)](/images/5-workshop/H-APPLY-01_terraform-apply.png)
![Xác nhận đăng ký nhận email cảnh báo SNS thành công](/images/5-workshop/H-LIVE-19_M-19_sns-confirmed.png)
![Giao diện AWS Lambda Console hiển thị đủ 2 hàm Python 3.12](/images/5-workshop/H-LIVE-04_M-04_aws-console-lambdas.png)
