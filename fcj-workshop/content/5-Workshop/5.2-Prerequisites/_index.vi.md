---
title: "Điều kiện tiên quyết"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

## 1. Kiểm tra công cụ & Chạy kiểm thử Offline

Kiểm tra phiên bản `Python 3.12`, `Terraform >= 1.10.0`, `AWS CLI v2`, chạy đủ 225 bài test tự động và đóng gói 2 file nén `Lambda ZIP` ngay trên máy trước khi đụng tới AWS:

```powershell
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
.\.venv\Scripts\python.exe scripts/build_lambda_packages.py
```

**Bằng chứng Offline đã xác minh (`H-OFF-01`, `H-OFF-02`, `H-PKG-01`):**

![Kết quả chạy 225/225 test Python PASS](/images/5-workshop/H-OFF-01_pytest-pass.png)
![Kết quả kiểm tra Terraform fmt & validate](/images/5-workshop/H-OFF-02_terraform-validate.png)
![Mã SHA-256 của 2 gói Lambda ZIP](/images/5-workshop/H-PKG-01_lambda-zip-sha256.png)

---

## 2. Repo GitHub riêng & Fine-Grained PAT phân quyền tối thiểu (`M-16`)

1. Tạo bản sao (Fork) làm repo test riêng (`PhucTien2103/AWS-Self-Healing`) và bật **Branch protection** khóa nhánh `main`, bắt buộc tạo Pull Request và có ít nhất 1 người duyệt.
2. Tạo **Fine-grained Personal Access Token** chỉ cấp cho đúng 1 repo test với 3 quyền tối thiểu: `Contents (Read and write)`, `Pull requests (Read and write)`, `Metadata (Read-only)`.

![Cấu hình bảo vệ nhánh main trên GitHub](/images/5-workshop/H-LIVE-16_M-16_github-branch-protection.png)
![Phân quyền tối thiểu cho Fine-grained PAT](/images/5-workshop/H-LIVE-16_M-16_github-token-permissions.png)

---

## 3. Lưu GitHub Token trong AWS SSM Parameter Store (`H-GH-01`)

{{% notice warning %}}
**Lưu ý thực tế trên AWS:** AWS SSM Parameter Store cấm mọi tên tham số bắt đầu bằng tiền tố `aws` hoặc `ssm` (kể cả có dấu `/` ở đầu như `/aws-...`). Hãy đặt tên là `/self-healing-agent/github-token` với kiểu `SecureString` tại `us-east-1`, và khai báo khớp `github_token_parameter_name = "/self-healing-agent/github-token"` trong `terraform/terraform.tfvars`.
{{% /notice %}}

![Tạo SSM SecureString thành công](/images/5-workshop/H-GH-01_ssm-github-token-securestring.png)

---

## 4. Tạo tài khoản IAM Deployer riêng (`M-01`)

Tạo IAM User riêng (`terraform-deployer`) thay vì dùng khóa `root`, cấu hình `aws configure` ở `us-east-1` và xác minh danh tính:

```powershell
aws sts get-caller-identity; aws configure get region
```

![Xác minh danh tính AWS CLI (đã che Account ID)](/images/5-workshop/H-LIVE-01_M-01_aws-identity.png)
