---
title: "Chi phí & Dọn dẹp tài nguyên"
date: 2026-12-12
weight: 6
chapter: false
pre: " <b> 5.6. </b> "
---

#### 1. Tổng quan chi phí

+ **100% Serverless:** Không chạy EC2, NAT Gateway hay Load Balancer nên để yên không test gần như tốn `$0/ngày`.
+ **CloudWatch Alarms:** 8 alarm nằm gọn trong hạn mức miễn phí 10 alarm/tháng của AWS.
+ **AWS Budget:** Đặt mức `$10.00/tháng` báo email ở mốc 80% thực tế và 100% dự báo (chỉ gửi cảnh báo, không tự tắt dịch vụ).

![Giao diện AWS Budgets hiển thị hạn mức $10.00/tháng trạng thái Healthy ($0.00 đã dùng)](/images/5-workshop/H-COST-01_M-19_aws-console-budget.png)

---

#### 2. Dọn dẹp tài nguyên an toàn

{{% notice warning %}}
Bảng DynamoDB (`aws-self-healing-agent-incident-coordination`), 2 hàng đợi SQS và xô S3 lưu state đều đang bật `prevent_destroy = true` (và `force_destroy = false` ở S3). Chỉ gỡ các lớp bảo vệ này sau khi đã kiểm tra hết tin nhắn lỗi và PR thử nghiệm.
{{% /notice %}}

Sau khi demo và chấm điểm xong:
1. Tắt EventBridge rule (`aws-self-healing-agent-demo-alarm-rule`) để dừng các lần gọi mới.
2. Kiểm tra tin nhắn còn lại trong 2 hàng đợi SQS và đóng các Pull Request thử nghiệm trên GitHub.
3. Thu hồi (revoke) GitHub PAT tạm và xóa tham số `/self-healing-agent/github-token` trong SSM Parameter Store.
4. Gỡ `prevent_destroy` trong cấu hình, chạy `terraform -chdir=terraform plan -destroy`, kiểm tra lại danh sách xóa rồi mới chạy `apply`.
5. Sao lưu xô S3 lưu remote state (`sh-tfstate-phuctien-us-east-1-2026`) trước khi dọn `terraform/bootstrap/`.
