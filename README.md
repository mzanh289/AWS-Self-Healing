# PR-Based AWS Self-Healing Agent for Lambda Incident Remediation (MVP)

Agent tự động phát hiện sự cố AWS Lambda, thu thập bằng chứng từ Amazon CloudWatch và repository GitHub, gọi Amazon Bedrock để phân tích nguyên nhân gốc và đề xuất bản vá qua **Pull Request trên GitHub** theo mô hình **Human-in-the-loop** (không tự động merge hoặc deploy lên production).

> **Lưu ý về phạm vi xác minh hiện tại:** Toàn bộ mã nguồn Python, hạ tầng Terraform, bộ fixture tổng hợp và unit test cục bộ được thiết kế để kiểm thử offline (`MODEL_MODE=mock`, zero live AWS/GitHub API calls). Việc tích hợp trực tiếp với **AWS, Amazon Bedrock và GitHub thật** chưa được chạy xác minh tại môi trường cục bộ do chưa cấu hình thông tin xác thực AWS/GitHub; người dùng cần thực hiện các bước triển khai và kiểm thử thủ công theo hướng dẫn trong thư mục `workshop/`.

---

## 1. Tổng quan kịch bản sự cố MVP

MVP minh họa một kịch bản lỗi có kiểm soát và có thể tái lập 100%:

1. **Mã nguồn Demo Lambda (`lambda/demo/handler.py`)** đọc trực tiếp `bucket_name = os.environ["REQUIRED_BUCKET"]`.
2. **Terraform (`terraform/demo_lambda.tf`)** cố tình cấu hình sai chính tả tên biến thành `REQUIRED_BUKET = "self-healing-demo"`.
3. Khi Demo Lambda được gọi, `KeyError: 'REQUIRED_BUCKET'` xảy ra và được ghi vào CloudWatch Logs.
4. **CloudWatch Alarm** (`AWS/Lambda`, metric `Errors >= 1`) chuyển từ `OK` sang `ALARM`.
5. **Amazon EventBridge** lọc đúng sự kiện `CloudWatch Alarm State Change` (`state = ALARM`) của alarm dự án và kích hoạt **Orchestrator Lambda**.
6. **Orchestrator Lambda (`lambda/orchestrator/`)** thực hiện pipeline có kiểm soát:
   - Xác thực event, tạo `correlation_id` và `incident_id` xác định (deterministic).
   - Thu thập giới hạn log lỗi từ CloudWatch Logs và các file allowlist từ GitHub.
   - Che (redact) các pattern nhạy cảm nếu xuất hiện trong log/mã nguồn.
   - Gửi prompt có ranh giới bảo mật (`SYSTEM POLICY` vs `INCIDENT DATA`) tới Amazon Bedrock (`MODEL_MODE=bedrock`) hoặc bộ giả lập cục bộ (`MODEL_MODE=mock`).
   - Kiểm tra nghiêm ngặt schema JSON 7 trường và validate bản vá (chỉ cho phép sửa biến môi trường trong file `.tf` thuộc `allowed_files`, cấm path traversal, cấm lệnh shell nguy hiểm, cấm sửa IAM hoặc auto-merge/auto-deploy).
   - Đọc GitHub token từ SSM Parameter Store tại runtime, kiểm tra chống trùng lặp branch/PR, tạo branch `agent/incident-lambda-env-<incident-id>`, commit bản vá đổi `REQUIRED_BUKET` thành `REQUIRED_BUCKET` và mở Pull Request kèm cảnh báo bắt buộc con người phê duyệt.

---

## 2. Cấu trúc Repository

```text
.
├── README.md                        # Tài liệu tổng quan dự án (Tiếng Việt)
├── summary.md                       # Tóm tắt song ngữ Việt - Anh
├── detailed-project-plan.md         # Kế hoạch kỹ thuật chuẩn (tham chiếu)
├── pyproject.toml                   # Cấu hình pytest (pythonpath = ["lambda/orchestrator"])
├── requirements-dev.txt             # Phụ thuộc phát triển local (pytest, boto3)
├── .gitignore                       # Loại trừ state, tfvars thật, build zip, .env, cache
├── lambda/
│   ├── demo/
│   │   └── handler.py               # Demo Lambda (Python 3.12, stdlib only)
│   └── orchestrator/                # Orchestrator Lambda (Python 3.12, 12 modules)
│       ├── config.py
│       ├── errors.py
│       ├── evidence.py
│       ├── github_client.py
│       ├── handler.py
│       ├── incident.py
│       ├── logging_utils.py
│       ├── model_client.py
│       ├── patch_validation.py
│       ├── prompt.py
│       ├── redaction.py
│       └── response_validation.py
├── terraform/                       # IaC Terraform theo nguyên tắc Least Privilege
│   ├── versions.tf
│   ├── providers.tf
│   ├── variables.tf                 # Khai báo 18 biến cấu hình
│   ├── locals.tf
│   ├── data.tf
│   ├── outputs.tf
│   ├── iam.tf
│   ├── demo_lambda.tf
│   ├── orchestrator_lambda.tf
│   ├── cloudwatch.tf
│   ├── eventbridge.tf
│   └── terraform.tfvars.example
├── fixtures/                        # Dữ liệu mẫu tổng hợp 100%, không chứa secret
│   ├── alarm_event.json
│   ├── demo_error.log
│   ├── broken_lambda.py
│   ├── broken_lambda.tf
│   ├── model_response_valid.json
│   └── model_response_invalid.json
├── tests/                           # 13 test module pytest chạy offline hoàn toàn
│   ├── test_demo_handler.py
│   ├── test_event_validation.py
│   ├── test_incident_context.py
│   ├── test_log_parsing.py
│   ├── test_redaction.py
│   ├── test_prompt_builder.py
│   ├── test_model_response_validation.py
│   ├── test_patch_validation.py
│   ├── test_github_payload.py
│   ├── test_gate2_regressions.py
│   ├── test_config_contract.py
│   ├── test_pipeline.py
│   └── test_infrastructure_contract.py
├── workshop/                        # Hướng dẫn thực hành từng bước
│   ├── README.vi-en.md              # Mục lục Workshop song ngữ Việt - Anh
│   ├── prerequisites.md
│   ├── deployment.md
│   ├── testing.md
│   ├── cleanup.md
│   └── evidence-checklist.md
└── docs/                            # Tài liệu kỹ thuật chuyên sâu
    ├── security.md
    ├── cost-estimation.md
    ├── troubleshooting.md
    └── future-improvements.md
```

---

## 3. Kiểm thử nhanh tại máy cục bộ (Offline)

Hệ thống hỗ trợ kiểm thử toàn bộ logic nghiệp vụ mà không cần tài khoản AWS hay GitHub token thật:

```powershell
# 1. Cài đặt phụ thuộc phát triển (trong môi trường ảo)
pip install -r requirements-dev.txt

# 2. Chạy toàn bộ unit test (không gọi AWS/GitHub thật)
python -m pytest -q

# 3. Kiểm tra biên dịch bytecode Python
python -m compileall lambda tests

# 4. Kiểm tra định dạng JSON của các fixture
python -m json.tool fixtures/alarm_event.json > $null
python -m json.tool fixtures/model_response_valid.json > $null
python -m json.tool fixtures/model_response_invalid.json > $null
```

Để chạy mô phỏng cục bộ bằng `MODEL_MODE=mock` và các fixture mẫu, xem chi tiết tại [`workshop/testing.md`](workshop/testing.md).

---

## 4. Cấu hình Terraform & SSM (18 biến)

Trước khi triển khai thủ công lên AWS, sao chép tệp mẫu và điền giá trị phù hợp:

```powershell
Copy-Item terraform/terraform.tfvars.example terraform/terraform.tfvars
```

Danh sách 18 biến trong `terraform/variables.tf`:

| # | Tên biến | Mặc định | Mô tả ngắn |
|---|---|---|---|
| 1 | `project_name` | `"aws-self-healing-agent"` | Tiền tố đặt tên tài nguyên (`^[a-z0-9-]+$`, dài 3–32) |
| 2 | `aws_region` | `"us-east-1"` | Region triển khai AWS |
| 3 | `github_owner` | *(Bắt buộc)* | Tên user hoặc organization sở hữu repo GitHub |
| 4 | `github_repository` | *(Bắt buộc)* | Tên repository GitHub mục tiêu |
| 5 | `github_base_branch` | `"main"` | Nhánh gốc để mở Pull Request |
| 6 | `github_token_parameter_name` | `"/aws-self-healing-agent/github-token"` | Đường dẫn SSM Parameter lưu GitHub token |
| 7 | `bedrock_model_id` | `"amazon.nova-lite-v1:0"` | Direct foundation model ID; cần owner xác nhận account/Region trước khi triển khai |
| 8 | `enable_nova_pro_fallback` | `false` | Chỉ bật khi đã duyệt quyền fallback Nova Pro thủ công |
| 9 | `log_retention_days` | `7` | Số ngày giữ log CloudWatch (`1, 3, 5, 7, 14, 30`) |
| 10 | `demo_lambda_memory_size` | `128` | RAM cho Demo Lambda (MB) |
| 11 | `demo_lambda_timeout` | `10` | Timeout cho Demo Lambda (giây) |
| 12 | `orchestrator_lambda_memory_size` | `256` | RAM cho Orchestrator Lambda (MB) |
| 13 | `orchestrator_lambda_timeout` | `120` | Timeout cho Orchestrator Lambda (giây) |
| 14 | `log_lookback_minutes` | `15` | Khoảng thời gian quét log trước khi xảy ra sự cố (phút) |
| 15 | `max_log_lines` | `50` | Số dòng log tối đa đưa vào evidence |
| 16 | `max_input_chars` | `12000` | Giới hạn ký tự prompt gửi model |
| 17 | `max_output_tokens` | `1500` | Giới hạn token đầu ra của model |
| 18 | `allowed_files` | `["lambda/demo/handler.py", "terraform/demo_lambda.tf", "terraform/variables.tf"]` | Danh sách file được phép đọc/phân tích |

Terraform không tạo hoặc quản lý giá trị SSM chứa token. Trước khi bật invocation, operator phải provision/rotate parameter `SecureString` ngoài Terraform theo quy trình được phê duyệt; không đưa token thật vào `.tf`, `.tfvars`, command line, log hoặc Terraform state. Nếu state cũ còn theo dõi resource SSM đã bị loại bỏ, phải thực hiện state migration được phê duyệt trước mọi `apply`.

```powershell
aws ssm put-parameter `
  --name "/aws-self-healing-agent/github-token" `
  --type "SecureString" `
  --value "<YOUR_GITHUB_PAT_PLACEHOLDER>" `
  --overwrite `
  --region us-east-1
```

---

## 5. Tài liệu Workshop và Chuyên đề

- [`summary.md`](summary.md) — Tóm tắt dự án song ngữ Việt - Anh.
- [`workshop/README.vi-en.md`](workshop/README.vi-en.md) — Mục lục Workshop song ngữ Việt - Anh.
- [`workshop/prerequisites.md`](workshop/prerequisites.md) — Điều kiện tiên quyết, quyền IAM và lưu ý `bedrock_model_id`.
- [`workshop/deployment.md`](workshop/deployment.md) — Hướng dẫn triển khai Terraform và cấu hình SSM thủ công.
- [`workshop/testing.md`](workshop/testing.md) — Hướng dẫn test offline (`MODEL_MODE=mock`) và kịch bản test E2E thủ công trên AWS.
- [`workshop/cleanup.md`](workshop/cleanup.md) — Hướng dẫn xóa tài nguyên, thu hồi token và kiểm tra Billing.
- [`workshop/evidence-checklist.md`](workshop/evidence-checklist.md) — Danh mục bằng chứng cần chụp/ghi hình.
- [`docs/security.md`](docs/security.md) — Thiết kế bảo mật, Least Privilege IAM, Redaction và Prompt Injection defense.
- [`docs/cost-estimation.md`](docs/cost-estimation.md) — Ước tính chi phí, giả định sử dụng và cảnh báo không cam kết Free Tier 100%.
- [`docs/troubleshooting.md`](docs/troubleshooting.md) — Xử lý lỗi thường gặp (bao gồm lỗi IAM Bedrock inference profile vs foundation model).
- [`docs/future-improvements.md`](docs/future-improvements.md) — Các cải tiến sau MVP.

---

## 6. Ranh giới an toàn và Giới hạn MVP

- **Không tự động merge / không tự động deploy:** Orchestrator chỉ có quyền đọc repository, tạo branch, commit và mở Pull Request; mọi thay đổi phải được con người phê duyệt.
- **Không lưu secret trong mã nguồn hoặc Terraform state:** Không commit `terraform.tfvars`, `.env`, hoặc token thật; không dùng `data "aws_ssm_parameter"` để đọc secret vào Terraform state.
- **Phạm vi tối giản:** Không triển khai EC2, RDS/Aurora, DynamoDB, OpenSearch Serverless, NAT Gateway, VPC phức tạp, Step Functions, API Gateway, CodeBuild hay multi-agent.
