# Workshop: PR-Based AWS Self-Healing Agent for Lambda Incident Remediation

## Tài liệu hướng dẫn thực hành song ngữ (Tiếng Việt / English)

> **Lưu ý quan trọng / Important Notice:**  
> Các bước kiểm thử offline (`pytest`, `MODEL_MODE=mock`, JSON fixtures) chạy hoàn toàn tại máy cục bộ. Các bước triển khai thực tế lên AWS, gọi Amazon Bedrock và tạo Pull Request trên GitHub **chưa được thực thi tự động trong môi trường phát triển vì không có thông tin xác thực AWS/GitHub** — người dùng cần thực hiện thủ công theo hướng dẫn bên dưới sau khi cấu hình quyền IAM và token cá nhân.  
> Offline checks (`pytest`, `MODEL_MODE=mock`, JSON fixtures) run locally without external credentials. Live AWS deployment, Amazon Bedrock invocation, and GitHub Pull Request creation are **unverified locally without real credentials** and must be executed manually by the user following this workshop.

---

## 1. Mục tiêu Workshop / Workshop Objectives

**Tiếng Việt:**
- Hiểu cách xây dựng luồng Self-Healing hướng sự kiện trên AWS (CloudWatch -> EventBridge -> Lambda -> Bedrock -> GitHub PR).
- Triển khai hạ tầng Serverless hoàn chỉnh bằng Terraform theo nguyên tắc Least Privilege IAM.
- Thực hành tách biệt secret khỏi Terraform state bằng AWS SSM Parameter Store (`SecureString`).
- Kiểm chứng cơ chế bảo vệ AI Agent: redaction, prompt isolation, schema validation, patch allowlist và Human-in-the-loop (không auto-merge/auto-deploy).

**English:**
- Understand how to build an event-driven Self-Healing pipeline on AWS (CloudWatch -> EventBridge -> Lambda -> Bedrock -> GitHub PR).
- Provision serverless infrastructure reproducibly with Terraform using Least Privilege IAM.
- Separate runtime secrets from Terraform state using AWS SSM Parameter Store (`SecureString`).
- Verify AI Agent guardrails: secret redaction, prompt isolation, strict schema validation, patch allowlisting, and Human-in-the-loop review (no auto-merge or auto-deploy).

---

## 2. Kiến trúc & Luồng dữ liệu / Architecture & Data Flow

```text
[1] Manual/Test Invoke ──▶ Demo Lambda (lambda/demo/handler.py)
                                │ reads os.environ["REQUIRED_BUCKET"]
                                │ Terraform sets REQUIRED_BUKET (typo) -> KeyError
                                ▼
[2] CloudWatch Logs & Errors Metric ──▶ CloudWatch Alarm (Errors >= 1 -> ALARM)
                                │
                                ▼
[3] EventBridge Rule (filtered strictly on project alarmName & state=ALARM)
                                │
                                ▼
[4] Orchestrator Lambda (lambda/orchestrator/handler.py)
       ├── Reads CloudWatch Logs (bounded lookback & lines)
       ├── Reads allowlisted files from GitHub & GitHub PAT from SSM SecureString
       ├── Redacts secrets & builds isolated prompt (SYSTEM POLICY vs INCIDENT DATA)
       ├── Invokes generic Bedrock Converse (MODEL_MODE=bedrock) or Mock (MODEL_MODE=mock)
       ├── Validates 7-key JSON response & .tf env-var patch scope
       └── Creates branch agent/incident-lambda-env-<id>, commit, and GitHub PR
                                │
                                ▼
[5] Human Reviewer inspects PR diff (REQUIRED_BUKET -> REQUIRED_BUCKET)
    (No auto-merge, no auto-deploy)
```

---

## 3. Lộ trình thực hành / Workshop Modules

| Bước / Step | Tài liệu / Document | Nội dung chính / Summary |
|---|---|---|
| 1 | [`workshop/prerequisites.md`](prerequisites.md) | Công cụ cần cài, quyền AWS/GitHub, lưu ý `var.bedrock_model_id` (direct foundation model vs cross-region inference profile). |
| 2 | [`workshop/deployment.md`](deployment.md) | Cấu hình 17 biến trong `terraform.tfvars`, chạy `terraform init/validate/plan/apply`, nạp GitHub token vào SSM bằng AWS CLI. |
| 3 | [`workshop/testing.md`](testing.md) | Chạy 12 test modules offline với fake clients, mô phỏng `MODEL_MODE=mock`, và hướng dẫn live verification chưa được xác minh. |
| 4 | [`workshop/evidence-checklist.md`](evidence-checklist.md) | Danh mục ảnh chụp màn hình và nhật ký cần thu thập để báo cáo. |
| 5 | [`workshop/cleanup.md`](cleanup.md) | Xóa tài nguyên bằng `terraform destroy`, xóa SSM parameter, thu hồi GitHub token và kiểm tra Billing. |

### Tài liệu tham khảo chuyên sâu / Technical Reference Docs

- [`docs/security.md`](../docs/security.md) — Bảo mật IAM, SSM, Redaction, Prompt Injection & Patch Validation.
- [`docs/cost-estimation.md`](../docs/cost-estimation.md) — Ước tính chi phí, Pricing Calculator và cảnh báo Free Tier.
- [`docs/troubleshooting.md`](../docs/troubleshooting.md) — Xử lý lỗi triển khai, Bedrock IAM, SSM, EventBridge và GitHub API.
- [`docs/future-improvements.md`](../docs/future-improvements.md) — Lộ trình mở rộng sau MVP.

---

## 4. Nguyên tắc an toàn & Chi phí / Safety & Cost Reminders

- **Human-in-the-loop:** Hệ thống chỉ tạo Pull Request đề xuất. Không tự động merge hoặc tự động chạy `terraform apply`.
- **Zero Secrets in Git:** Tuyệt đối không commit `terraform.tfvars`, `.env`, hoặc GitHub token thật.
- **No 100% Free Tier Guarantee:** Dịch vụ Amazon Bedrock tính phí theo token sử dụng; CloudWatch Logs/Alarms và Lambda phụ thuộc hạn mức từng tài khoản/Region. Luôn đặt AWS Budget Alert và chạy cleanup ngay sau khi thực hành xong.
