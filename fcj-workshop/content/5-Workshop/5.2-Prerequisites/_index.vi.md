---
title: "Các bước chuẩn bị"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

#### 1. Kiểm tra công cụ cục bộ và chạy kiểm thử offline

Trước khi khởi tạo tài nguyên trên AWS, cần đảm bảo môi trường cục bộ đã cài đặt `Python 3.12`, `Terraform >= 1.10.0` (yêu cầu cho S3 native lockfile) và `AWS CLI v2`.

1. Chạy bộ kiểm thử Python offline (`pytest`):

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
```

Kết quả phải đạt **225 passed** trên toàn bộ 19 module kiểm thử.

![Kết quả chạy 225/225 test Python PASS](/images/5-workshop/H-OFF-01_pytest-pass.png)

2. Kiểm tra phiên bản, định dạng và tính hợp lệ cú pháp Terraform (chưa khởi tạo backend từ xa):

```powershell
terraform version
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
```

![Kết quả kiểm tra Terraform fmt & validate](/images/5-workshop/H-OFF-02_terraform-validate.png)

3. Đóng gói 2 tệp Lambda ZIP và ghi nhận mã `SHA-256`:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe scripts/build_lambda_packages.py
Get-FileHash terraform/.builds/phase-l/demo_lambda.zip, terraform/.builds/phase-l/orchestrator_lambda.zip -Algorithm SHA256 |
  Select-Object @{N='File';E={Split-Path $_.Path -Leaf}}, Algorithm, Hash | Format-Table -AutoSize
```

| Tệp ZIP | Thư mục nguồn | Số tệp | SHA-256 |
|---|---|---|---|
| `demo_lambda.zip` | `lambda/demo/` | `1` | `92CD5EA2390FBA342E59B062F3E0B088C77C258B44B7D7E4522B621F6862BACE` |
| `orchestrator_lambda.zip` | `lambda/orchestrator/` | `13` | `8153805E3589740D64E2795EB990006B19793E34754F3CCC3ECE690A6BB7C131` |

![Mã SHA-256 của 2 gói Lambda ZIP](/images/5-workshop/H-PKG-01_lambda-zip-sha256.png)

---

#### 2. Thiết lập kho GitHub thử nghiệm và Fine-grained PAT (`M-16`)

1. Tạo bản sao (**Fork**) kho mã nguồn dự án sang một kho riêng biệt phục vụ kiểm thử (ví dụ `PhucTien2103/AWS-Self-Healing`, chỉ sao chép nhánh `main`).
2. Trong kho thử nghiệm, truy cập **Settings → Branches → Add classic branch protection rule**:
   + **Branch name pattern:** `main`
   + Bật **Require a pull request before merging** và **Require approvals** (`1`).
   + Chọn **Create / Save changes**.

![Cấu hình bảo vệ nhánh main trên GitHub](/images/5-workshop/H-LIVE-16_M-16_github-branch-protection.png)

3. Truy cập GitHub **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**:
   + Thiết lập thời hạn ngắn (`7–30 ngày`).
   + Tại **Repository access**, chọn **Only select repositories** và chỉ chọn đúng kho thử nghiệm.
   + Tại **Repository permissions**, chỉ cấp quyền **Contents: Read and write**, **Pull requests: Read and write** và giữ **Metadata: Read-only**. Giữ **Account permissions = 0**.
   + Chọn **Generate token** và sao chép lưu trữ tạm thời ở nơi an toàn (không chụp ảnh chứa giá trị token và không đưa lên Git).

![Phân quyền tối thiểu cho Fine-grained PAT](/images/5-workshop/H-LIVE-16_M-16_github-token-permissions.png)

---

#### 3. Lưu GitHub token trong AWS SSM Parameter Store (`H-GH-01`)

1. Đăng nhập **AWS Console** và chọn khu vực tại góc trên bên phải là **US East (N. Virginia) `us-east-1`**.
2. Mở dịch vụ **Systems Manager → Parameter Store**, chọn **Create parameter**:
   + **Name:** `/self-healing-agent/github-token`
   + **Tier:** `Standard`
   + **Type:** `SecureString` (sử dụng khóa mặc định `alias/aws/ssm`)
   + **Value:** nhập giá trị Fine-grained GitHub PAT vừa tạo.
3. Chọn **Create parameter**.

{{% notice warning %}}
AWS SSM Parameter Store không cho phép đặt tên tham số bắt đầu bằng tiền tố `aws` hoặc `ssm`, kể cả khi có dấu `/` ở đầu (ví dụ `/aws-self-healing-agent/github-token` sẽ trả về lỗi `No access to reserved parameter name`). Do đó, tham số được đặt tên là `/self-healing-agent/github-token` và khai báo tương ứng trong `terraform/terraform.tfvars`.
{{% /notice %}}

![Tạo SSM SecureString thành công](/images/5-workshop/H-GH-01_ssm-github-token-securestring.png)

---

#### 4. Tạo IAM User cho quá trình triển khai qua AWS CLI (`M-01`)

1. Mở **IAM → Users → Create user**, đặt tên `terraform-deployer` và gắn quyền `PowerUserAccess` cùng `IAMFullAccess` (không sử dụng access key của tài khoản `root`).
2. Tại tab **Security credentials → Access keys**, tạo CLI access key và cấu hình trên máy:

```powershell
aws configure
# Default region name: us-east-1
# Default output format: json
```

3. Xác minh danh tính và khu vực đang kết nối:

```powershell
aws sts get-caller-identity; aws configure get region
```

![Xác minh danh tính AWS CLI (đã che Account ID)](/images/5-workshop/H-LIVE-01_M-01_aws-identity.png)
