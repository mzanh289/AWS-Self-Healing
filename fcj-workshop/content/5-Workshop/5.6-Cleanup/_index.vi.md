---
title: "Chi phí & Dọn dẹp tài nguyên"
date: 2026-12-12
weight: 6
chapter: false
pre: " <b> 5.6. </b> "
---

#### 1. Tổng quan chi phí

+ **100% Serverless:** Hệ thống không sử dụng EC2, NAT Gateway hay Load Balancer nên chi phí ở trạng thái nhàn rỗi gần như bằng `$0/ngày`.
+ **CloudWatch Alarms:** 8 metric alarm nằm trong hạn mức miễn phí 10 alarm/tháng của AWS.
+ **AWS Budget:** Thiết lập ngưỡng `$10.00/tháng` gửi email cảnh báo tại mốc 80% chi phí thực tế và 100% dự báo (chỉ cảnh báo, không tự động dừng dịch vụ).

![Giao diện AWS Budgets hiển thị hạn mức $10.00/tháng trạng thái Healthy ($0.00 đã dùng)](/images/5-workshop/H-COST-01_M-19_aws-console-budget.png)

---

#### 2. Quy trình dọn dẹp tài nguyên an toàn

{{% notice warning %}}
Bảng DynamoDB (`aws-self-healing-agent-incident-coordination`), 2 hàng đợi SQS và S3 bucket lưu state đều được bảo vệ bằng `prevent_destroy = true` (và `force_destroy = false` trên S3). Chỉ gỡ bỏ các lớp bảo vệ này sau khi đã kiểm tra đầy đủ tin nhắn trong hàng đợi và các Pull Request thử nghiệm.
{{% /notice %}}

Sau khi hoàn tất trình diễn và đánh giá:
1. Vô hiệu hóa EventBridge rule (`aws-self-healing-agent-demo-alarm-rule`) để ngăn các lần kích hoạt mới.
2. Kiểm tra toàn bộ tin nhắn còn tồn đọng trong 2 hàng đợi SQS và đóng các Pull Request thử nghiệm trên GitHub.
3. Thu hồi (revoke) GitHub PAT tạm thời và xóa tham số `/self-healing-agent/github-token` trong SSM Parameter Store.
4. Gỡ `prevent_destroy` thông qua bản thay đổi đã kiểm duyệt, chạy `terraform -chdir=terraform plan -destroy`, kiểm tra danh sách tài nguyên sẽ xóa rồi mới thực thi `apply`.
5. Sao lưu S3 bucket lưu remote state (`sh-tfstate-phuctien-us-east-1-2026`) theo chính sách lưu trữ trước khi dọn dẹp `terraform/bootstrap/`.
