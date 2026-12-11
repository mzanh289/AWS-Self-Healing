# PR-Based AWS Self-Healing Agent for Lambda Incident Remediation

## Tóm tắt dự án / Project Summary

### 1. Tổng quan / Overview

**Tiếng Việt**

Dự án xây dựng một hệ thống Self-Healing Agent trên AWS có khả năng phát hiện sự cố của một AWS Lambda, thu thập bằng chứng từ CloudWatch, phân tích nguyên nhân gốc bằng Amazon Bedrock, sau đó tạo một Pull Request trên GitHub chứa bản vá đề xuất. Agent không sửa trực tiếp production và không tự động merge Pull Request. Con người luôn kiểm tra, phê duyệt và quyết định việc triển khai.

**English**

This project builds an AWS-based Self-Healing Agent that detects an AWS Lambda incident, collects evidence from CloudWatch, analyzes the root cause using Amazon Bedrock, and creates a GitHub Pull Request containing a proposed fix. The agent does not modify production directly and does not merge the Pull Request automatically. A human reviews, approves, and decides whether the fix should be deployed.

### 2. Problem Statement / Bài toán

Khi một Lambda bị lỗi, kỹ sư thường phải chuyển qua nhiều công cụ để đọc log, đối chiếu mã nguồn, kiểm tra Terraform và xác định nguyên nhân. Quy trình thủ công này tốn thời gian và dễ bỏ sót mối liên hệ giữa lỗi runtime và cấu hình hạ tầng.

The project addresses the time-consuming and error-prone process of manually correlating runtime logs, application source code, and Infrastructure as Code configuration during a Lambda incident.

### 3. Mục tiêu / Objectives

- Phát hiện một sự cố Lambda bằng CloudWatch Logs, metrics và alarm.
- Dùng EventBridge để kích hoạt quy trình phản ứng theo sự kiện.
- Dùng một Orchestrator Lambda để thu thập log, mã nguồn và Terraform liên quan.
- Dùng Amazon Bedrock (với `BEDROCK_MODEL_ID` cấu hình linh hoạt hoặc `MODEL_MODE=mock` khi test offline) để tạo phân tích nguyên nhân gốc và bản vá đề xuất.
- Tự động tạo branch, commit và Pull Request trên GitHub.
- Áp dụng Human-in-the-loop: Agent chỉ đề xuất thay đổi, không tự sửa production.
- Minh họa monitoring, event-driven architecture, serverless, IaC, IAM, GenAI, security và cost awareness.

### 4. Phạm vi đã chốt / Confirmed Scope

Dự án chỉ triển khai **một kịch bản lỗi có kiểm soát**:

```text
Demo Lambda cố tình phát sinh lỗi
        ↓
CloudWatch Logs ghi nhận lỗi
        ↓
CloudWatch Alarm chuyển sang ALARM
        ↓
EventBridge phát hiện trạng thái ALARM
        ↓
Orchestrator Lambda được kích hoạt
        ↓
Agent lấy log lỗi + mã nguồn + Terraform
        ↓
Amazon Bedrock (hoặc mock adapter) phân tích nguyên nhân
        ↓
Validate schema & patch theo allowlist
        ↓
Agent tạo branch và Pull Request trên GitHub
        ↓
Con người kiểm tra và phê duyệt bản vá
```

Kịch bản lỗi sử dụng biến môi trường không khớp:

```text
Mã nguồn Lambda (lambda/demo/handler.py) yêu cầu REQUIRED_BUCKET
Terraform (terraform/demo_lambda.tf) cấu hình nhầm REQUIRED_BUKET = "self-healing-demo"
        ↓
Lambda phát sinh KeyError: 'REQUIRED_BUCKET'
        ↓
Agent xác định hai tên biến không khớp
        ↓
Agent đề xuất sửa terraform/demo_lambda.tf thành REQUIRED_BUCKET
```

### 5. Dịch vụ sử dụng và Kiến trúc triển khai / AWS Services & Implementation Layout

| Dịch vụ / Service | Vai trò / Role |
|---|---|
| AWS Lambda | Chạy Demo Lambda (`lambda/demo/handler.py`, Python 3.12) và Orchestrator Lambda (`lambda/orchestrator/`, 13 modules Python 3.12). |
| Amazon CloudWatch Logs | Lưu log thực thi và lỗi của Demo Lambda và Orchestrator Lambda theo `log_retention_days`. |
| Amazon CloudWatch Alarm | Một Demo `Errors` alarm kích hoạt luồng và bảy operational alarms theo dõi Orchestrator/EventBridge/two-queue delivery & depth/DynamoDB throttling; 8 alarms total, notifications qua SNS. |
| Amazon EventBridge | Rule lọc chính xác `aws.cloudwatch` / `CloudWatch Alarm State Change` / `ALARM` cho alarm của dự án và gọi Orchestrator Lambda; failed delivery đi tới SQS DLQ. |
| Amazon DynamoDB | Bảng coordination dùng lease/PR marker theo incident; bật SSE/TTL và `prevent_destroy=true`. |
| Amazon SQS | Hai queue riêng: EventBridge target-delivery DLQ và Lambda asynchronous on-failure destination; SSE, retention, `prevent_destroy=true`, không consumer tự động. |
| Amazon SNS / AWS Budgets | SNS nhận operational alarm notifications; monthly Budget gửi cảnh báo chi phí, không phải spending cap. |
| Amazon Bedrock | Phân tích log, mã nguồn, Terraform và sinh JSON response 7 trường qua Converse (`MODEL_MODE=bedrock`; direct Nova Lite `amazon.nova-lite-v1:0` mặc định; Nova Pro chỉ là manual fallback khi bật IAM opt-in; `MODEL_MODE=mock` cho kiểm thử offline). |
| AWS Systems Manager Parameter Store Standard | GitHub token dạng `SecureString` được provision/rotate ngoài Terraform; Terraform chỉ dùng parameter path cho runtime/IAM. |
| GitHub | Lưu repository, branch (`agent/incident-lambda-env-<incident-id>`), commit và Pull Request qua REST API (`urllib.request`, không có thao tác merge/deploy). |
| Terraform | Mô tả tài nguyên AWS qua root configuration (20 biến) và bootstrap state backend riêng; bootstrap/backend chưa được provision hoặc migrate. |

### 6. Thành phần không thuộc MVP / Excluded from MVP

Các thành phần sau chỉ được ghi vào **Future Improvements** (`docs/future-improvements.md`), không triển khai trong phiên bản đầu:

- AWS Step Functions.
- API Gateway.
- EC2, RDS/Aurora. DynamoDB coordination table hiện có trong Terraform, không phải thành phần loại trừ.
- OpenSearch Serverless.
- NAT Gateway hoặc VPC phức tạp.
- AWS CodeBuild.
- Multi-agent architecture.
- Tự động merge Pull Request.
- Tự động deploy production.
- Phân tích toàn bộ repository hoặc sử dụng cửa sổ ngữ cảnh lớn không cần thiết.
- Nhiều loại sự cố trong cùng một bài lab.

### 7. Bảo mật và kiểm soát / Security and Controls

- Không hard-code GitHub token, AWS credentials hoặc secret trong source code, Terraform, fixture hay tài liệu.
- GitHub token được lưu trong SSM Parameter Store dưới dạng `SecureString` và chỉ đọc tại runtime qua `ssm:GetParameter`.
- HCL định nghĩa IAM role với scope hẹp theo dự kiến: Demo chỉ ghi log riêng; Orchestrator ghi log, đọc log demo, đọc đúng SSM parameter, thao tác item-level trên coordination table và invoke model ARN đã chọn. Đây là đánh giá tĩnh; effective IAM chưa xác minh trong AWS.
- Agent chỉ tạo Pull Request; không có quyền hoặc API method để merge hay deploy production.
- Prompt gửi cho model tách biệt rõ `SYSTEM POLICY` và `INCIDENT DATA`, chạy `redact_text()` loại bỏ secret/token/AWS key/auth header trước khi gửi model hoặc ghi log cấu trúc (`StructuredLogger`).
- Bản vá từ model phải vượt qua `response_validation.py` (đủ 7 trường, `requires_human_approval: true`) và `patch_validation.py` (chỉ sửa file `.tf` trong `allowed_files`, không path traversal, không sửa IAM/tài nguyên ngoài biến môi trường, không lệnh shell nguy hiểm, kiểm tra kích thước tối đa).
- Kiểm tra chống trùng lặp branch và PR mở (`find_open_pull_request`, `branch_exists`) trước khi gọi model hoặc tạo mới trên GitHub.

### 8. Kết quả mong đợi & Trạng thái kiểm thử / Expected Result & Verification Status

**Tiếng Việt**

Sau khi triển khai thủ công lên AWS và cấu hình SSM/GitHub token, người xem có thể quan sát được toàn bộ luồng từ Demo Lambda lỗi -> CloudWatch Alarm -> EventBridge -> Orchestrator Lambda -> Bedrock -> GitHub Pull Request (`REQUIRED_BUKET` -> `REQUIRED_BUCKET`) -> con người review -> cleanup.

Phase K checkpoint (historical): 220 tests passed across 18 pytest modules (`docs/reports/phase-k-completion-report.md`). Phase L currently records 224 offline tests passed across 18 modules (`docs/reports/phase-l-completion-report.md`). Neither result verifies AWS/GitHub/Bedrock or deployed Lambda runtime; no live deployment is claimed.

**English**

Once manually deployed to AWS and configured with an SSM GitHub token, the end-to-end flow demonstrates: intentional Demo Lambda failure -> CloudWatch Alarm (`ALARM`) -> EventBridge rule -> Orchestrator Lambda -> Amazon Bedrock analysis -> validated GitHub Pull Request (`REQUIRED_BUKET` -> `REQUIRED_BUCKET`) -> human review -> resource cleanup.

The Phase K checkpoint (historical) recorded 220 passing tests across 18 modules (`docs/reports/phase-k-completion-report.md`). Phase L currently records 224 passing offline tests across 18 modules (`docs/reports/phase-l-completion-report.md`). Offline checks do not verify AWS, Bedrock, GitHub, or deployed Lambda runtime behavior; no live deployment was performed.

### 9. Tiêu chí hoàn thành / Acceptance Criteria

- [x] Mã nguồn Demo Lambda (`lambda/demo/handler.py`), Orchestrator Lambda (13 modules trong `lambda/orchestrator/`), Terraform IaC (20 biến, Least Privilege IAM theo cấu hình tĩnh), fixtures tổng hợp và tài liệu song ngữ/Tiếng Việt có trong repository.
- [x] Bộ kiểm thử offline (`tests/test_*.py`, 19 test modules hiện có); kết quả theo checkpoint được ghi trong các Phase completion reports. Các test không gọi AWS/GitHub thật.
- [ ] Triển khai thực tế (`terraform apply`), nạp GitHub token vào SSM, kích hoạt Demo Lambda thật trên AWS và xác minh Pull Request trực tiếp trên GitHub (thực hiện thủ công bởi người dùng có AWS/GitHub credentials).
- [ ] Thu thập ảnh/video minh chứng (`workshop/evidence-checklist.md`), thực hiện decommission theo quy trình được owner phê duyệt (DynamoDB coordination table và cả hai SQS failure queues có `prevent_destroy=true`) và kiểm tra Billing sau demo.

### 10. Chi phí / Cost Awareness

Dự án ưu tiên serverless và chỉ kích hoạt Agent khi có incident. Lambda, CloudWatch, EventBridge và SSM có thể có chi phí thấp hoặc nằm trong hạn mức miễn phí tùy tài khoản, Region và mức sử dụng thực tế. Amazon Bedrock là thành phần tính phí theo token suy luận (input/output tokens). **Không cam kết dự án 100% Free Tier**; cần ước tính bằng AWS Pricing Calculator, tạo AWS Budget Alert và dùng quy trình decommission đã được duyệt sau demo (DynamoDB coordination table và cả hai SQS failure queues có `prevent_destroy=true`; xem `workshop/cleanup.md` và `docs/cost-estimation.md`).

The project is designed for low usage and short-lived deployment, but it must **not** be described as guaranteed 100% Free Tier. Bedrock inference is usage-based, and AWS service pricing depends on account status, Region, quotas, and actual usage.

### 11. Deliverables / Sản phẩm bàn giao

- Source code của Demo Lambda (`lambda/demo/`) và Orchestrator Lambda (`lambda/orchestrator/`).
- Cấu hình Terraform tái lập được (`terraform/` với `terraform.tfvars.example` và 20 biến).
- Fixtures tổng hợp (`fixtures/`) và bộ 19 test module pytest hiện có (`tests/`); scripts/build_lambda_packages.py tạo ZIP source-only tái lập, không ghi đè mặc định.
- `README.md`, `summary.md`, `detailed-project-plan.md`.
- Bộ tài liệu Workshop (`workshop/README.vi-en.md`, `prerequisites.md`, `deployment.md`, `testing.md`, `cleanup.md`, `evidence-checklist.md`).
- Tài liệu kỹ thuật (`docs/security.md`, `docs/cost-estimation.md`, `docs/troubleshooting.md`, `docs/future-improvements.md`).

### 12. Future Improvements

Xem chi tiết tại [`docs/future-improvements.md`](docs/future-improvements.md): Step Functions, CodeBuild/GitHub Actions CI validation, GitHub App/OIDC, Bedrock Guardrails, hỗ trợ nhiều incident type, phê duyệt nhiều cấp, dashboard/notification và mở rộng nhiều workload.

## Kết luận / Conclusion

Phiên bản MVP giữ đúng phạm vi tối giản nhưng thể hiện trọn vẹn kiến trúc CloudOps Self-Healing hiện đại: monitoring, event-driven architecture, serverless, IaC, Least Privilege IAM, GenAI với prompt boundary & patch validation, Pull Request workflow, Human-in-the-loop và kiểm soát chi phí.
