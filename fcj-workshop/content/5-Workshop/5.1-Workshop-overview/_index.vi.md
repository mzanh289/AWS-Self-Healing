---
title: "Tổng quan Workshop"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

## Kiến trúc hệ thống

![Sơ đồ kiến trúc AWS Self-Healing (từ my_aws_architecture.xml)](/images/5-workshop/architecture-overview.svg)

*File sơ đồ gốc: [Tải file draw.io XML (`my_aws_architecture.xml`)](/images/5-workshop/my_aws_architecture.xml)*

### Luồng xử lý chính (Khớp từng khối & mũi tên trên sơ đồ)

1. **Kích hoạt lỗi mẫu (`Test Caller` → `Demo Lambda` — *Invoke demo*):** Người kiểm thử gọi `Demo Lambda`. Hàm Python đọc `os.environ["REQUIRED_BUCKET"]` trong khi Terraform cố ý cấu hình nhầm thành `REQUIRED_BUKET`, tạo ra lỗi `KeyError` có thể tái lập.
2. **Phân quyền tối thiểu (`IAM Roles` → `Demo Lambda Role` & `Orchestrator Role`):**
   - `Demo Lambda Role` chỉ có đúng quyền ghi log `logs:PutLogEvents` (không có quyền Bedrock, SSM hay GitHub).
   - `Orchestrator Role` chỉ được giới hạn trong phạm vi các Log Group của dự án, đường dẫn SSM cụ thể và quyền `bedrock:InvokeModel`.
3. **Giám sát & Phát hiện sự cố (`Demo Lambda` → `CloudWatch Logs (Demo)` & `CloudWatch Alarm`):**
   - *Exception logs:* Stack trace lỗi `KeyError` và ngữ cảnh request được ghi vào `CloudWatch Logs (Demo)`.
   - *Lambda Errors metric:* Chỉ số gốc `AWS/Lambda` `Errors >= 1` kích hoạt `CloudWatch Alarm` chuyển sang trạng thái `ALARM`.
4. **Điều hướng sự kiện (`CloudWatch Alarm` → `EventBridge Rule` → `Orchestrator Lambda`):**
   - *State change ALARM:* `EventBridge Rule` lọc chính xác tên Alarm của dự án khi chuyển sang `ALARM`.
   - *Invoke orchestrator:* Kích hoạt luồng xử lý sự cố qua quyền `lambda:InvokeFunction`.
5. **Thu thập bằng chứng & Lấy khóa bảo mật (`Orchestrator Lambda`):**
   - *Read incident logs:* Truy vấn log sự cố có giới hạn từ `CloudWatch Logs (Demo)` bằng `logs:FilterLogEvents`.
   - *Read token / GetParameter:* Đọc GitHub fine-grained PAT từ `SSM Parameter Store` (`SecureString`, `WithDecryption=true`, tuyệt đối không ghi ra log).
6. **Phân tích AI & Ghi nhật ký kiểm toán (`Orchestrator Lambda` → `Amazon Bedrock` & `CloudWatch Logs (Orch)`):**
   - *Structured prompt:* Gửi gói bằng chứng đã che bí mật lên `Amazon Bedrock` qua Converse API (`client.converse`) để nhận nguyên nhân gốc, bản vá Terraform, kế hoạch kiểm thử và mức độ rủi ro.
   - *Audit logs:* Ghi log JSON kiểm toán đã lọc bí mật kèm `correlation_id` vào `CloudWatch Logs (Orch)`.
7. **Vùng ngoài AWS (`Orchestrator Lambda` ↔ `GitHub Repository` → `Human Reviewer`):**
   - *Read allowlist + Branch + commit + PR:* Chỉ đọc 3 tệp trong danh sách cho phép (`lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`), kiểm tra trùng nhánh/PR, tạo nhánh mới, commit bản vá hợp lệ và mở Pull Request.
   - *Manual review:* `Human Reviewer` kiểm tra nguyên nhân, bằng chứng, bản diff Terraform, kế hoạch test và rủi ro trước khi duyệt gộp thủ công (**không tự merge / không tự deploy**).

### Lớp gia cố vận hành (Được triển khai kèm trong Terraform)

Bên cạnh luồng lõi thể hiện trên sơ đồ kiến trúc, hạ tầng Terraform triển khai thực tế (`us-east-1`, 27 tài nguyên) còn tích hợp các lớp bảo vệ sản xuất đã kiểm chứng ở Mục `5.3` và `5.4`:

- **Bảng DynamoDB điều phối** (`prevent_destroy = true`) quản lý khóa có điều kiện (`lease`) và cờ bền vững `pr_create_pending`.
- **2 Hàng đợi SQS lỗi tách biệt có mã hóa** (`EventBridge DLQ` và `Lambda Async Failure DLQ`), **8 CloudWatch Alarms**, cảnh báo **SNS Email** đã xác nhận và **AWS Budget `$10/tháng`**.
- **S3 Remote State Backend** (`terraform/bootstrap/`) có Versioning, mã hóa AES256, Public Access Block, chính sách bắt buộc TLS và khóa gốc `use_lockfile = true`.
