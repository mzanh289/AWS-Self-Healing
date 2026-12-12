---
title: "Tổng quan Workshop"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

#### Kiến trúc hệ thống

![Sơ đồ kiến trúc AWS Self-Healing](/images/5-workshop/my_aws_architecture.png)

*Tệp sơ đồ gốc định dạng draw.io: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml) | Video Demo thực tế: [Xem Live Demo trên YouTube](https://youtu.be/ckeLggEkzhs)*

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

---

#### Đối chiếu 5 Trụ cột AWS Well-Architected Framework

| Trụ cột | Triển khai thực tế trong AWS Self-Healing Agent |
|---|---|
| **1. Operational Excellence** *(Vận hành xuất sắc)* | 100% Infrastructure-as-Code (`terraform/` + `terraform/bootstrap/`), đóng gói ZIP Lambda xác định, log kiểm toán JSON có cấu trúc gắn `correlation_id` xuyên suốt 8 giai đoạn, 8 CloudWatch Metric Alarms + cảnh báo email SNS và 225 bài kiểm thử tự động `pytest`. |
| **2. Security** *(Bảo mật)* | Tách biệt 2 IAM Role theo nguyên tắc đặc quyền tối thiểu (`Demo Lambda Role` và `Orchestrator Role`), lưu GitHub PAT mã hóa trong SSM `SecureString` (chỉ giải mã trong bộ nhớ), lọc bí mật tự động trước khi gửi Bedrock/ghi log, phân tách biên chống Prompt Injection, giới hạn allowlist 3 tệp và khóa bảo vệ nhánh `main` (`Review required`, cấm tự động merge). |
| **3. Reliability** *(Độ tin cậy)* | Tách rời thành phần hướng sự kiện qua EventBridge, chống xử lý trùng lặp bằng khóa điều kiện nguyên tử và trạng thái `pr_create_pending` trên DynamoDB (`prevent_destroy = true`), cùng 2 hàng đợi Dead-Letter Queue mã hóa SSE-SQS tách biệt (`eventbridge-dlq` và `async-failure-dlq`). |
| **4. Performance Efficiency** *(Hiệu năng)* | Kiến trúc 100% Serverless (`AWS Lambda`, Python 3.12) tự mở rộng từ trạng thái nghỉ, kích hoạt trực tiếp theo sự kiện (`CloudWatch Alarm → EventBridge → Lambda`) và hoàn tất toàn bộ quy trình gọi `amazon.nova-lite-v1:0` tạo Pull Request #2 trong **11,5 giây**. |
| **5. Cost Optimization** *(Tối ưu chi phí)* | Không có tài nguyên chạy thường trực (không EC2, NAT Gateway hay ALB), giới hạn lưu giữ CloudWatch Logs `7 ngày`, DynamoDB chế độ On-Demand (`PAY_PER_REQUEST`), chi phí ước tính `~$0.03/tháng` kèm trần cảnh báo AWS Budget `$10.00/tháng` (thực tế ghi nhận `$0.00`). |
