---
title: "Tổng quan Workshop"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

#### Kiến trúc hệ thống

![Sơ đồ kiến trúc AWS Self-Healing](/images/5-workshop/my_aws_architecture.png)

*File sơ đồ gốc cho draw.io: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml)*

#### Luồng hoạt động theo sơ đồ

1. **Test Caller → Demo Lambda (`Invoke demo`):** Ta gọi thử `Demo Lambda` để tạo lỗi mẫu. Code Python đọc biến `REQUIRED_BUCKET` trong khi Terraform cố ý khai báo sai thành `REQUIRED_BUKET`, khiến hàm báo lỗi `KeyError`.
2. **IAM Roles (`Demo Lambda Role` & `Orchestrator Role`):**
   + `Demo Lambda Role` chỉ được phép ghi log (`logs:PutLogEvents`) vào log group của chính nó.
   + `Orchestrator Role` chỉ có quyền đọc log của Demo, đọc đúng tham số SSM, gọi `bedrock:InvokeModel` và ghi log của chính nó.
3. **Demo Lambda → CloudWatch Logs (Demo) & CloudWatch Alarm:**
   + `Exception logs`: ghi chi tiết lỗi `KeyError` vào `CloudWatch Logs (Demo)`.
   + `Lambda Errors metric`: khi số lỗi `>= 1`, `CloudWatch Alarm` chuyển sang trạng thái `ALARM`.
4. **CloudWatch Alarm → EventBridge Rule → Orchestrator Lambda:**
   + `State change ALARM`: `EventBridge Rule` chỉ bắt đúng Alarm của dự án khi chuyển sang `ALARM`.
   + `Invoke orchestrator`: gọi bất đồng bộ hàm `Orchestrator Lambda`.
5. **Orchestrator Lambda thu thập dữ liệu:**
   + `Read incident logs`: đọc các dòng log lỗi gần nhất từ `CloudWatch Logs (Demo)` qua `logs:FilterLogEvents`.
   + `Read token / GetParameter`: lấy GitHub token từ `SSM Parameter Store` (`SecureString`, giải mã trong bộ nhớ và không ghi ra log).
6. **Orchestrator Lambda → Amazon Bedrock & CloudWatch Logs (Orch):**
   + `Structured prompt`: gửi log và mã nguồn đã lọc thông tin nhạy cảm lên `Amazon Bedrock` (`client.converse`) để nhận đề xuất sửa lỗi dạng JSON.
   + `Audit logs`: ghi log JSON kèm `correlation_id` vào `CloudWatch Logs (Orch)` để theo dõi.
7. **External Zone (`Orchestrator Lambda` ↔ `GitHub Repository` → `Human Reviewer`):**
   + `Read allowlist + Branch + commit + PR`: chỉ đọc đúng 3 file trong danh sách cho phép (`lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`), kiểm duyệt bản sửa, tạo nhánh mới, commit và mở Pull Request.
   + `Manual review`: người quản trị kiểm tra diff và quyết định merge thủ công. Hệ thống không tự merge hay tự deploy.

#### Các thành phần bảo vệ đi kèm trong Terraform

Ngoài luồng chính trên sơ đồ, bộ Terraform (`us-east-1`, 27 tài nguyên) còn tạo thêm các thành phần giúp hệ thống chạy ổn định hơn (được kiểm chứng ở mục `5.3` và `5.4`):
+ **Bảng DynamoDB** (`aws-self-healing-agent-incident-coordination`, bật `prevent_destroy`) để giữ khóa tránh xử lý trùng sự cố và lưu trạng thái `pr_create_pending`.
+ **2 hàng đợi SQS tách biệt** (`eventbridge-dlq` và `async-failure-dlq`, mã hóa SSE-SQS) đi kèm **8 CloudWatch Alarms**, **SNS email** và **AWS Budget `$10/tháng`**.
+ **Xô S3 lưu Terraform state** (`terraform/bootstrap/`) có bật Versioning, mã hóa AES256, chặn truy cập công khai, bắt buộc TLS và dùng khóa gốc `use_lockfile = true`.
