---
title: "Các bước chuẩn bị"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

#### 1. Kiểm tra công cụ trên máy và chạy test offline

Trước khi tạo tài nguyên trên AWS, kiểm tra máy đã cài sẵn `Python 3.12`, `Terraform >= 1.10.0` (cần cho S3 lockfile) và `AWS CLI v2`.

1. Chạy bộ test Python offline (`pytest`):

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
```

Kết quả cần đạt **225 passed** trên toàn bộ 19 module.

![Kết quả chạy 225/225 test Python PASS](/images/5-workshop/H-OFF-01_pytest-pass.png)

2. Kiểm tra phiên bản, định dạng và cú pháp Terraform (chưa chạy `init` backend):

```powershell
terraform version
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
```

![Kết quả kiểm tra Terraform fmt & validate](/images/5-workshop/H-OFF-02_terraform-validate.png)

3. Đóng gói 2 file Lambda ZIP và lấy mã `SHA-256`:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe scripts/build_lambda_packages.py
Get-FileHash terraform/.builds/phase-l/demo_lambda.zip, terraform/.builds/phase-l/orchestrator_lambda.zip -Algorithm SHA256 |
  Select-Object @{N='File';E={Split-Path $_.Path -Leaf}}, Algorithm, Hash | Format-Table -AutoSize
```

| File ZIP | Thư mục nguồn | Số file | SHA-256 |
|---|---|---|---|
| `demo_lambda.zip` | `lambda/demo/` | `1` | `92CD5EA2390FBA342E59B062F3E0B088C77C258B44B7D7E4522B621F6862BACE` |
| `orchestrator_lambda.zip` | `lambda/orchestrator/` | `13` | `8153805E3589740D64E2795EB990006B19793E34754F3CCC3ECE690A6BB7C131` |

![Mã SHA-256 của 2 gói Lambda ZIP](/images/5-workshop/H-PKG-01_lambda-zip-sha256.png)

---

#### 2. Tạo repo GitHub test riêng và Fine-grained PAT (`M-16`)

1. Bấm **Fork** repo dự án về tài khoản của bạn để làm repo test riêng (ví dụ `PhucTien2103/AWS-Self-Healing`, chỉ copy nhánh `main`).
2. Vào **Settings → Branches → Add classic branch protection rule**:
   + Branch name pattern: `main`
   + Tick **Require a pull request before merging** và **Require approvals** (`1`).
   + Bấm **Create / Save changes**.

![Cấu hình bảo vệ nhánh main trên GitHub](/images/5-workshop/H-LIVE-16_M-16_github-branch-protection.png)

3. Vào GitHub **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**:
   + Chọn thời hạn ngắn (`7–30 ngày`).
   + Ở mục **Repository access**, chọn **Only select repositories** và chỉ chọn đúng repo test.
   + Ở mục **Repository permissions**, chỉ bật **Contents: Read and write**, **Pull requests: Read and write**, giữ **Metadata: Read-only**. Để **Account permissions = 0**.
   + Bấm **Generate token** rồi copy cất tạm (không chụp ảnh dính token và không đẩy lên Git).

![Phân quyền tối thiểu cho Fine-grained PAT](/images/5-workshop/H-LIVE-16_M-16_github-token-permissions.png)

---

#### 3. Lưu GitHub token vào AWS SSM Parameter Store (`H-GH-01`)

1. Đăng nhập **AWS Console** và chuyển vùng ở góc trên bên phải sang **US East (N. Virginia) `us-east-1`**.
2. Tìm **Parameter Store** (trong Systems Manager), bấm **Create parameter**:
   + **Name:** `/self-healing-agent/github-token`
   + **Tier:** `Standard`
   + **Type:** `SecureString` (giữ khóa mặc định `alias/aws/ssm`)
   + **Value:** dán GitHub PAT vừa tạo.
3. Bấm **Create parameter**.

{{% notice warning %}}
AWS SSM Parameter Store chặn mọi tên bắt đầu bằng `aws` hoặc `ssm`, kể cả có dấu `/` ở đầu (ví dụ `/aws-self-healing-agent/github-token` sẽ báo lỗi `No access to reserved parameter name`). Do đó mình đặt là `/self-healing-agent/github-token` và khai báo khớp trong `terraform/terraform.tfvars`.
{{% /notice %}}

![Tạo SSM SecureString thành công](/images/5-workshop/H-GH-01_ssm-github-token-securestring.png)

---

#### 4. Tạo IAM User để chạy AWS CLI (`M-01`)

1. Vào **IAM → Users → Create user**, đặt tên `terraform-deployer` và gắn quyền `PowerUserAccess` + `IAMFullAccess` (không tạo access key từ tài khoản `root`).
2. Vào tab **Security credentials → Access keys**, tạo CLI access key rồi cấu hình trong Terminal:

```powershell
aws configure
# Default region name: us-east-1
# Default output format: json
```

3. Kiểm tra lại danh tính và vùng đang kết nối:

```powershell
aws sts get-caller-identity; aws configure get region
```

![Xác minh danh tính AWS CLI (đã che Account ID)](/images/5-workshop/H-LIVE-01_M-01_aws-identity.png)
