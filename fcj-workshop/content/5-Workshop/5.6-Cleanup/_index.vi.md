---
title: "Chi phí & Dọn dẹp tài nguyên"
date: 2026-12-12
weight: 6
chapter: false
pre: " <b> 5.6. </b> "
---

#### 1. Dự toán chi phí (AWS Pricing Calculator — `us-east-1`)

Toàn bộ hệ thống vận hành theo kiến trúc **100% Serverless** — không sử dụng EC2, NAT Gateway hay Load Balancer — nên chi phí ở trạng thái chờ gần như bằng `$0.00/ngày`. Bảng dưới đây tổng hợp dự toán chi phí hàng tháng theo biểu giá AWS Pricing Calculator tại khu vực `us-east-1` cho quy mô trình diễn Workshop (~250 lượt gọi Lambda, ~50 lượt xử lý sự cố, < 0.2 GB log và < 5 MB Terraform state trên S3):

| Dịch vụ AWS | Giả định sử dụng (Hàng tháng) | Cơ sở tính giá / Free Tier (`us-east-1`) | Chi phí ước tính |
|---|---|---|---|
| **AWS Lambda** | 250 lượt gọi, 256–512 MB RAM, ~3 giây/lượt | Miễn phí 1 triệu lượt gọi và 400.000 GB-giây/tháng | **$0.00** |
| **Amazon CloudWatch Alarms** | 8 standard metric alarms | Miễn phí 10 standard metric alarms/tháng | **$0.00** |
| **Amazon CloudWatch Logs** | < 0.2 GB nạp và lưu trữ (retention 7 ngày) | Miễn phí 5 GB nạp và 5 GB lưu trữ/tháng | **$0.00** |
| **Amazon EventBridge** | ~50 sự kiện chuyển trạng thái dịch vụ AWS | Sự kiện từ dịch vụ AWS được miễn phí | **$0.00** |
| **Amazon DynamoDB** | On-Demand, < 1.000 WCU/RCU, < 1 MB dữ liệu | Miễn phí 25 GB lưu trữ; tính phí theo lượt gọi | **$0.00** |
| **Amazon SQS** | 2 Standard queues (`eventbridge-dlq`, `async-failure-dlq`) | Miễn phí 1 triệu yêu cầu/tháng | **$0.00** |
| **Amazon SNS** | < 50 email cảnh báo | Miễn phí 1.000 email/tháng | **$0.00** |
| **SSM Parameter Store** | 1 tham số Standard `SecureString` | Tham số Standard được miễn phí | **$0.00** |
| **Amazon S3 (Remote State)** | < 5 MB tệp state có versioning, < 200 yêu cầu | $0.023/GB-tháng (Standard) | **< $0.01** |
| **Amazon Bedrock (`Nova Lite`)** | ~50 lượt (~2.000 input + 1.000 output tokens/lượt) | ~$0.06 / 1 triệu input; ~$0.24 / 1 triệu output tokens | **< $0.02** |
| **AWS Budgets** | 1 ngân sách hàng tháng (ngưỡng `$10.00`) | Miễn phí 2 ngân sách cảnh báo đầu tiên | **$0.00** |
| **Tổng dự toán hàng tháng** | **Quy mô kiểm chứng & Workshop** | **Serverless trả phí theo mức sử dụng** | **~$0.03 / tháng** |

#### 2. Tối ưu chi phí và giám sát ngân sách

+ **Giới hạn thời gian lưu log:** Cả hai CloudWatch Log Groups đều áp dụng chính sách lưu giữ `7 ngày` nhằm tránh tích tụ dung lượng lưu trữ không cần thiết.
+ **DynamoDB chế độ On-Demand:** Sử dụng chế độ `PAY_PER_REQUEST` thay cho Provisioned Capacity để bảng dữ liệu không phát sinh chi phí khi nhàn rỗi.
+ **Cảnh báo ngân sách chủ động:** Thiết lập AWS Budget (`aws-self-healing-agent-monthly-cost`) với trần `$10.00/tháng`, gửi email cảnh báo tại mốc `80%` chi phí thực tế và `100%` chi phí dự báo (chỉ cảnh báo, không tự động dừng dịch vụ).

Ảnh chụp dưới đây xác nhận giao diện AWS Budgets hiển thị mức chi tiêu thực tế `$0.00` trên hạn mức `$10.00/tháng` (trạng thái `Healthy`):

![Giao diện AWS Budgets hiển thị hạn mức $10.00/tháng trạng thái Healthy ($0.00 đã dùng)](/images/5-workshop/H-COST-01_M-19_aws-console-budget.png)

---

#### 3. Quy trình dọn dẹp tài nguyên an toàn

{{% notice warning %}}
Bảng DynamoDB (`aws-self-healing-agent-incident-coordination`), 2 hàng đợi SQS và S3 bucket lưu state đều được bảo vệ bằng `prevent_destroy = true` (và `force_destroy = false` trên S3). Chỉ gỡ bỏ các lớp bảo vệ này sau khi đã kiểm tra đầy đủ tin nhắn trong hàng đợi và các Pull Request thử nghiệm.
{{% /notice %}}

Sau khi hoàn tất trình diễn và đánh giá:
1. Vô hiệu hóa EventBridge rule (`aws-self-healing-agent-demo-alarm-rule`) để ngăn các lần kích hoạt mới.
2. Kiểm tra toàn bộ tin nhắn còn tồn đọng trong 2 hàng đợi SQS và đóng các Pull Request thử nghiệm trên GitHub.
3. Thu hồi (revoke) GitHub PAT tạm thời và xóa tham số `/self-healing-agent/github-token` trong SSM Parameter Store.
4. Gỡ `prevent_destroy` thông qua bản thay đổi đã kiểm duyệt, chạy `terraform -chdir=terraform plan -destroy`, kiểm tra danh sách tài nguyên sẽ xóa rồi mới thực thi `apply`.
5. Sao lưu S3 bucket lưu remote state (`sh-tfstate-phuctien-us-east-1-2026`) theo chính sách lưu trữ trước khi dọn dẹp `terraform/bootstrap/`.
