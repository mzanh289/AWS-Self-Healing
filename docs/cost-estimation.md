# Ước tính chi phí & Kiểm soát ngân sách (Cost Estimation)

Tài liệu này phân tích các thành phần có thể phát sinh chi phí khi chạy MVP **PR-Based AWS Self-Healing Agent**, kèm giả định sử dụng và biện pháp kiểm soát.

> **Tuyên bố quan trọng:** Dự án được thiết kế tối giản theo mô hình serverless và chạy trong thời gian ngắn cho mục đích học tập/workshop, nhưng **KHÔNG cam kết hệ thống 100% Free Tier**. Chi phí thực tế phụ thuộc vào loại tài khoản AWS (mới hay đã hết hạn mức Free Tier 12 tháng), AWS Region, mô hình Amazon Bedrock được chọn và số lần chạy thực tế.

---

## 1. Giả định sử dụng cho kịch bản Workshop / Demo

- **AWS Region:** `us-east-1`
- **Thời gian tồn tại tài nguyên:** ~7 ngày trong quá trình làm workshop và quay minh chứng, sau đó chạy `terraform destroy`.
- **Số lần gọi Demo Lambda:** ~20 lần/tháng (gồm các lần test tạo lỗi `KeyError` và test sau sửa lỗi).
- **Số lần Orchestrator Lambda chạy:** ~5 lần/tháng (chỉ kích hoạt khi CloudWatch Alarm chuyển từ `OK` sang `ALARM`, có cơ chế chặn trùng lặp).
- **Dung lượng log CloudWatch Logs:** < 5 MB/tháng (`log_retention_days = 7`, `max_log_lines = 50`).
- **Số lần gọi Amazon Bedrock:** ~5 lần/tháng, mỗi lần tối đa ~3.000 input tokens (`max_input_chars = 12000`) và ~800 output tokens (`max_output_tokens = 1500`).
- **Số CloudWatch Alarm:** 1 Standard-resolution Alarm (`period = 60` giây).
- **SSM Parameter Store:** 1 Standard parameter (`SecureString`).

---

## 2. Bảng phân tích chi phí theo dịch vụ

| Dịch vụ AWS | Thành phần tính phí chính | Khả năng thuộc Free Tier | Ghi chú & Kiểm soát chi phí |
|---|---|---|---|
| **AWS Lambda** | Số request & GB-giây thời gian thực thi (128 MB / 256 MB) | Thường là **$0** nếu tài khoản còn nằm trong Free Tier hàng tháng (1 triệu requests, 400.000 GB-giây/tháng) | Timeout ngắn (`10s` và `60s`), không có vòng lặp vô hạn |
| **Amazon CloudWatch Logs** | Dung lượng log ingestion, lưu trữ (storage) và API `FilterLogEvents` | Thường **$0** ở mức < 5 GB ingestion/storage hàng tháng | Đặt `log_retention_days = 7`; giới hạn `log_lookback_minutes = 15`, `max_log_lines = 50` |
| **Amazon CloudWatch Alarm** | Phí theo mỗi standard-resolution alarm metric / tháng | Có thể **$0** trong hạn mức 10 alarm metrics miễn phí hàng tháng; hoặc ~$0.10/alarm/tháng nếu vượt hạn mức | Chỉ tạo đúng 1 alarm cho Demo Lambda; xóa ngay khi cleanup |
| **Amazon EventBridge** | AWS service events (như CloudWatch Alarm State Change) gửi tới default event bus | Sự kiện mặc định từ AWS services tới Lambda thường **$0**; custom events vượt hạn mức có thể tính phí | Dùng 1 rule duy nhất lọc chặt `alarmName` và `state = ALARM`, không dùng Scheduler hay Replay |
| **AWS SSM Parameter Store** | Standard parameter & API calls tiêu chuẩn | Standard parameter thường **$0** trong hạn mức throughput chuẩn | Không dùng Advanced parameter tier |
| **Amazon Bedrock** | **Biến phí theo số lượng Input Tokens và Output Tokens** của model được chọn | **KHÔNG thuộc Free Tier cố định** (tính phí ngay theo đơn giá từng model tại Region) | Chỉ gọi Bedrock khi `Alarm = ALARM`; có chống duplicate PR; giới hạn `max_input_chars = 12000` và `max_output_tokens = 1500` |
| **GitHub** | Repository cá nhân, branch, Pull Request REST API | **$0** với tài khoản/repo GitHub Free thông thường | Không chạy GitHub Actions tự động trong phạm vi MVP |

---

## 3. Các thành phần tốn kém đã bị loại bỏ khỏi MVP

Để giữ chi phí ở mức tối thiểu nhất, MVP cố tình **không** triển khai:
- NAT Gateway (~$32+/tháng + phí data processing)
- EC2 / RDS / Aurora / OpenSearch Serverless (chạy tính phí theo giờ)
- DynamoDB provisioned capacity hoặc Step Functions State Transitions không cần thiết
- CodeBuild runners

---

## 4. Hướng dẫn kiểm tra với AWS Pricing Calculator & Budget Alert

1. **Ước tính trước bằng AWS Pricing Calculator:**
   - Mở [AWS Pricing Calculator](https://calculator.aws/), chọn Region `us-east-1`.
   - Thêm các dịch vụ: `AWS Lambda`, `Amazon CloudWatch`, `Amazon EventBridge`, `AWS Systems Manager`, và `Amazon Bedrock` (chọn đúng model bạn cấu hình ở `var.bedrock_model_id` với ~15.000 input tokens và ~4.000 output tokens cho 5 lần chạy demo).
2. **Thiết lập AWS Budget Alert trước khi chạy `terraform apply`:**
   - Truy cập **AWS Billing and Cost Management -> Budgets -> Create a budget -> Zero spend budget** hoặc **Monthly cost budget** (ví dụ ngưỡng cảnh báo `$1.00` hoặc `$5.00` qua email).
3. **Tắt/Xóa tài nguyên ngay sau khi hoàn tất:**
   - Chạy `terraform -chdir=terraform destroy` theo hướng dẫn tại [`workshop/cleanup.md`](../workshop/cleanup.md) ngay sau khi quay xong video/chụp ảnh minh chứng.
