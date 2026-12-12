---
title: "Tổng quan Workshop"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

#### Kiến trúc hệ thống

![Sơ đồ kiến trúc AWS Self-Healing](/images/5-workshop/my_aws_architecture.png)

*Tệp sơ đồ gốc định dạng draw.io: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml)*

#### Luồng hoạt động theo sơ đồ

1. **Test Caller → Demo Lambda (`Invoke demo`):** Thực hiện gọi hàm `Demo Lambda` để mô phỏng sự cố. Mã nguồn Python đọc biến môi trường `REQUIRED_BUCKET` trong khi Terraform cố ý khai báo sai thành `REQUIRED_BUKET`, gây ra lỗi `KeyError` có thể tái lập.
2. **IAM Roles (`Demo Lambda Role` & `Orchestrator Role`):**
   + `Demo Lambda Role` chỉ được cấp quyền ghi log (`logs:PutLogEvents`) vào log group của chính hàm này.
   + `Orchestrator Role` chỉ được cấp quyền đọc log của Demo Lambda, đọc đúng tham số SSM đã chỉ định, gọi `bedrock:InvokeModel` và ghi log kiểm toán của chính nó.
3. **Demo Lambda → CloudWatch Logs (Demo) & CloudWatch Alarm:**
   + `Exception logs`: ghi chi tiết lỗi `KeyError` và ngữ cảnh yêu cầu vào `CloudWatch Logs (Demo)`.
   + `Lambda Errors metric`: khi chỉ số lỗi `>= 1`, `CloudWatch Alarm` chuyển sang trạng thái `ALARM`.
4. **CloudWatch Alarm → EventBridge Rule → Orchestrator Lambda:**
   + `State change ALARM`: `EventBridge Rule` lọc chính xác tên Alarm của dự án khi chuyển sang trạng thái `ALARM`.
   + `Invoke orchestrator`: kích hoạt bất đồng bộ hàm `Orchestrator Lambda`.
5. **Orchestrator Lambda thu thập bằng chứng:**
   + `Read incident logs`: truy vấn các dòng log lỗi gần nhất từ `CloudWatch Logs (Demo)` thông qua `logs:FilterLogEvents`.
   + `Read token / GetParameter`: đọc GitHub token từ `SSM Parameter Store` (`SecureString`, giải mã trong bộ nhớ và không ghi ra log).
6. **Orchestrator Lambda → Amazon Bedrock & CloudWatch Logs (Orch):**
   + `Structured prompt`: gửi log và mã nguồn đã lọc thông tin nhạy cảm tới `Amazon Bedrock` (`client.converse`) để nhận đề xuất sửa lỗi có cấu trúc JSON.
   + `Audit logs`: ghi nhật ký kiểm toán dạng JSON kèm `correlation_id` vào `CloudWatch Logs (Orch)`.
7. **External Zone (`Orchestrator Lambda` ↔ `GitHub Repository` → `Human Reviewer`):**
   + `Read allowlist + Branch + commit + PR`: chỉ đọc đúng 3 tệp trong danh sách cho phép (`lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`), kiểm duyệt bản vá, tạo nhánh mới, commit thay đổi và mở Pull Request.
   + `Manual review`: người quản trị kiểm tra bản diff và kế hoạch kiểm thử trước khi merge thủ công. Hệ thống không tự động merge hoặc tự động triển khai.

#### Các thành phần bổ sung trong hạ tầng Terraform

Bên cạnh luồng xử lý chính trên sơ đồ, cấu hình Terraform (`us-east-1`, 27 tài nguyên) còn triển khai các cơ chế đảm bảo độ tin cậy đã được kiểm chứng tại mục `5.3` và `5.4`:
+ **Bảng DynamoDB** (`aws-self-healing-agent-incident-coordination`, bật `prevent_destroy`) dùng để quản lý khóa điều phối tránh xử lý trùng lặp và lưu trạng thái `pr_create_pending`.
+ **2 hàng đợi SQS tách biệt** (`eventbridge-dlq` và `async-failure-dlq`, mã hóa SSE-SQS) kết hợp cùng **8 CloudWatch Alarms**, cảnh báo **SNS email** và **AWS Budget `$10/tháng`**.
+ **S3 bucket lưu Terraform remote state** (`terraform/bootstrap/`) với Versioning, mã hóa AES256, Public Access Block, chính sách bắt buộc TLS và cơ chế khóa `use_lockfile = true`.
