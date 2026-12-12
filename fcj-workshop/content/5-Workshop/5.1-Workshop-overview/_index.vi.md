---
title: "Tổng quan Workshop"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.1. </b> "
---

## Kiến trúc hệ thống

![Kiến trúc Serverless AWS Self-Healing](/images/5-workshop/architecture-overview.svg)

### Luồng xử lý sự kiện từ đầu đến cuối

1. **Lỗi có kiểm soát (`Demo Lambda`):** `lambda/demo/handler.py` đọc `os.environ["REQUIRED_BUCKET"]`, nhưng Terraform cố ý khai báo sai thành `REQUIRED_BUKET = "self-healing-demo"`, gây ra lỗi `KeyError: 'REQUIRED_BUCKET'`.
2. **Phát hiện lỗi (`CloudWatch Logs & Alarm`):** Lambda ghi log lỗi và tăng chỉ số `AWS/Lambda` `Errors`. Chuông báo động `aws-self-healing-agent-demo-errors` chuyển từ `OK` sang `ALARM`.
3. **Điều hướng (`EventBridge`):** Luật `aws-self-healing-agent-demo-alarm-rule` chỉ bắt đúng Alarm đó khi chuyển sang `ALARM` và gọi bất đồng bộ hàm `aws-self-healing-agent-orchestrator`. Nếu EventBridge gửi thất bại, sự kiện rơi vào hàng đợi `eventbridge-dlq`.
4. **Điều phối & Thu thập bằng chứng (`Orchestrator Lambda`):** Xác thực sự kiện, giữ khóa có điều kiện trên DynamoDB, đọc log Demo có giới hạn (`15` phút, tối đa `50` dòng) và tải 3 tệp GitHub trong allowlist bằng `PAT` lưu ở `SSM SecureString`, sau đó lọc bỏ chuỗi bí mật.
5. **Đề xuất & Kiểm duyệt (`Bedrock / Mock + Patch Validator`):** Nhận JSON đề xuất vá lỗi và kiểm duyệt nghiêm ngặt theo schema + allowlist + đúng cú pháp biến môi trường Terraform trước khi ghi lên GitHub.
6. **Pull Request chờ người duyệt (`GitHub`):** Tạo nhánh theo quy tắc (`agent/incident-lambda-env-...`), commit bản vá hợp lệ, ghi cờ `pr_create_pending`, và mở Pull Request nhắm vào nhánh `main` đã khóa bảo vệ (`Review required`).
7. **Bảo vệ khi xử lý lỗi (`Lambda Async Failure Destination`):** Nếu Orchestrator lỗi, AWS tự thử lại tối đa 2 lần (tuổi sự kiện tối đa 3600 giây) rồi chuyển sang hàng đợi SQS riêng (`async-failure-dlq`) có chuông báo động độc lập.

### Những gì hệ thống KHÔNG tự làm

- **Không tự động merge** Pull Request.
- **Không tự chạy `terraform apply`** hay tự triển khai bản vá lên production.
- **Không tự replay DLQ** — cả 2 hàng đợi lỗi đều cần đối chiếu thủ công từng sự kiện.
- **Không dùng EC2 / VPC / NAT Gateway** — hoàn toàn Serverless, dùng bao nhiêu trả bấy nhiêu.
