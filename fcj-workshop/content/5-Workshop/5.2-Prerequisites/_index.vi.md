---
title: "Điều kiện tiên quyết"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.2. </b> "
---

### Mục tiêu học tập

Sau khi hoàn thành phần này, bạn sẽ:
- Kiểm tra đủ bộ công cụ trên máy (`Python 3.12`, `Terraform >= 1.10.0`, `AWS CLI v2`) và vượt qua trọn vẹn **225 bài kiểm thử tự động offline**.
- Đóng gói thành công 2 file nén **Lambda ZIP** xác định và đối chiếu mã dấu vân tay `SHA-256`.
- Thiết lập **kho lưu trữ GitHub riêng để test** có khóa bảo vệ nhánh `main` và **Fine-Grained PAT** phân quyền tối thiểu.
- Lưu trữ an toàn GitHub PAT trong **AWS SSM Parameter Store (`SecureString`)** và xác thực `AWS CLI` bằng tài khoản **IAM Deployer riêng**.

---

## 1. Kiểm tra công cụ & Kiểm thử Offline (`H-OFF-01`, `H-OFF-02`)

Trước khi tương tác với AWS, kiểm tra môi trường cục bộ đáp ứng đủ yêu cầu:

| Công cụ / Đầu vào | Yêu cầu tối thiểu | Phiên bản đã xác minh |
|---|---|---|
| **Python** | `3.12` (khớp runtime Lambda) | `Python 3.12.5` (`.venv`) |
| **Terraform CLI** | `>= 1.10.0` (hỗ trợ S3 native lockfile) | `Terraform v1.17.3` |
| **AWS CLI** | `v2` | `aws-cli/2.42.2` |
| **Git** | Nhánh `main` sạch | Branch `main` |

### Bước 1.1 — Chạy bộ test Python Offline (`pytest`)

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short
```

**Kết quả kỳ vọng:** `225 passed` trên toàn bộ 19 module kiểm thử (`test_coordination.py`, `test_patch_validation.py`, `test_redaction.py`, `test_pipeline.py`, `test_infrastructure_contract.py`...).

![Kết quả chạy 225/225 test Python PASS](/images/5-workshop/H-OFF-01_pytest-pass.png)

### Bước 1.2 — Kiểm tra định dạng & cú pháp Terraform

Chạy kiểm tra tĩnh cho cả 2 thư mục gốc (`terraform/` và `terraform/bootstrap/`) mà chưa khởi tạo backend từ xa:

```powershell
terraform version
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform/bootstrap fmt -check -recursive
```

**Kết quả kỳ vọng:** In ra `Success! The configuration is valid.` và mã thoát `0`.

![Kết quả kiểm tra Terraform fmt & validate](/images/5-workshop/H-OFF-02_terraform-validate.png)

---

## 2. Đóng gói 2 tệp Lambda ZIP (`H-PKG-01`)

Dự án cung cấp script `scripts/build_lambda_packages.py` (chỉ dùng thư viện chuẩn Python) tự kiểm tra cú pháp, loại bỏ `__pycache__`, từ chối symlink/tệp không phải Python và không tự ý ghi đè file cũ nếu không truyền `--force`.

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe scripts/build_lambda_packages.py
Get-FileHash terraform/.builds/phase-l/demo_lambda.zip, terraform/.builds/phase-l/orchestrator_lambda.zip -Algorithm SHA256 |
  Select-Object @{N='File';E={Split-Path $_.Path -Leaf}}, Algorithm, Hash | Format-Table -AutoSize
```

| Tệp nén | Thư mục nguồn | Số tệp | Mã SHA-256 đã xác minh |
|---|---|---|---|
| `demo_lambda.zip` | `lambda/demo/` | `1` | `92CD5EA2390FBA342E59B062F3E0B088C77C258B44B7D7E4522B621F6862BACE` |
| `orchestrator_lambda.zip` | `lambda/orchestrator/` | `13` | `8153805E3589740D64E2795EB990006B19793E34754F3CCC3ECE690A6BB7C131` |

![Mã SHA-256 của 2 gói Lambda ZIP](/images/5-workshop/H-PKG-01_lambda-zip-sha256.png)

---

## 3. Kho GitHub test riêng & Fine-Grained PAT (`M-16`)

Không bao giờ thử nghiệm tính năng tự tạo PR trực tiếp trên kho mã nguồn chính của nhóm.

### Bước 3.1 — Fork kho lưu trữ & Khóa nhánh `main`

1. Bấm **Fork** kho `mzanh289/AWS-Self-Healing` về tài khoản cá nhân để làm kho test riêng (ví dụ `PhucTien2103/AWS-Self-Healing`, chỉ sao chép nhánh `main`).
2. Vào **Settings → Branches → Add classic branch protection rule**.
3. Nhập **Branch name pattern** là `main`.
4. Tick bật **Require a pull request before merging** và **Require approvals** (`1` người duyệt).
5. Bấm **Create / Save changes**.

![Cấu hình bảo vệ nhánh main trên GitHub](/images/5-workshop/H-LIVE-16_M-16_github-branch-protection.png)

### Bước 3.2 — Tạo Fine-Grained PAT phân quyền tối thiểu

1. Vào GitHub **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Đặt hạn sử dụng ngắn (`7–30 ngày`), chọn **Only select repositories** → chỉ chọn đúng kho test riêng.
3. Trong mục **Repository permissions**, chỉ bật đúng 3 quyền tối thiểu mà `lambda/orchestrator/github_client.py` sử dụng:
   - **Contents:** `Read and write` *(đọc tệp allowlist, tạo nhánh và commit bản vá)*
   - **Pull requests:** `Read and write` *(đối chiếu PR hiện có và mở PR mới)*
   - **Metadata:** `Read-only` *(bắt buộc của GitHub)*
4. Để **Account permissions = `0`** (không cấp quyền Admin, Actions, Workflows hay Auto-merge).
5. Bấm **Generate token** và sao chép chuỗi token vừa tạo lưu tạm vào Notepad — **tuyệt đối không chụp ảnh hay commit chuỗi token**.

![Phân quyền tối thiểu cho Fine-grained PAT](/images/5-workshop/H-LIVE-16_M-16_github-token-permissions.png)

---

## 4. Lưu GitHub Token trong AWS SSM Parameter Store (`H-GH-01`)

Terraform chỉ nhận **đường dẫn tham số SSM**, không bao giờ lưu giá trị token trong biến hay file `tfstate`.

1. Đăng nhập **AWS Console** và chuyển khu vực ở góc trên bên phải sang **`US East (N. Virginia) us-east-1`**.
2. Mở **Systems Manager → Parameter Store → Create parameter**.
3. Điền cấu hình:
   - **Name:** `/self-healing-agent/github-token`
   - **Tier:** `Standard`
   - **Type:** `SecureString` *(dùng khóa mặc định `alias/aws/ssm`)*
   - **Value:** Dán chuỗi fine-grained GitHub PAT của bạn vào.
4. Bấm **Create parameter**.

{{% notice warning %}}
**Xử lý lỗi thực tế — `No access to reserved parameter name`:** AWS SSM Parameter Store cấm mọi tên tham số bắt đầu bằng `aws` hoặc `ssm` — **kể cả khi có dấu `/` ở đầu** (ví dụ `/aws-self-healing-agent/github-token` sẽ bị AWS từ chối). Hãy dùng `/self-healing-agent/github-token` và khai báo khớp `github_token_parameter_name = "/self-healing-agent/github-token"` trong `terraform/terraform.tfvars`.
{{% /notice %}}

![Tạo SSM SecureString thành công](/images/5-workshop/H-GH-01_ssm-github-token-securestring.png)

---

## 5. Tạo tài khoản IAM Deployer riêng (`M-01`)

Tuyệt đối không tạo hoặc dùng **Root Access Key** cho CLI hay Terraform.

1. Mở **IAM → Users → Create user**, đặt tên `terraform-deployer`.
2. Gắn quyền triển khai cần thiết cho bài lab (`PowerUserAccess` + `IAMFullAccess`, hoặc role triển khai tối thiểu theo quy định tổ chức).
3. Vào **Security credentials → Access keys → Create access key (CLI)** rồi cấu hình trên máy:
   ```powershell
   aws configure
   # Default region name: us-east-1
   # Default output format: json
   ```
4. Xác minh danh tính và Region *(luôn che kín 12 số Account ID trước khi lưu ảnh bằng chứng)*:
   ```powershell
   aws sts get-caller-identity; aws configure get region
   ```

![Xác minh danh tính AWS CLI (đã che Account ID)](/images/5-workshop/H-LIVE-01_M-01_aws-identity.png)
