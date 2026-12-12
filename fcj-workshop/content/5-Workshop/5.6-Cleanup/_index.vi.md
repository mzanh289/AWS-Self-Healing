---
title: "Chi phí & Dọn dẹp"
date: 2026-12-12
weight: 6
chapter: false
pre: " <b> 5.6. </b> "
---

## 1. Chi phí & Cảnh báo ngân sách

- **100% Serverless:** Không có máy chủ EC2, NAT Gateway hay Load Balancer chạy ngầm 24/7 — khi không kích hoạt test, chi phí gần như `$0/ngày`.
- **CloudWatch Alarms:** 8 chuông báo động nằm gọn trong hạn mức miễn phí 10 Alarms/tháng của AWS.
- **AWS Budget:** Đã cấu hình mức cảnh báo `$10 USD/tháng` (gửi mail khi chạm 80% thực tế hoặc 100% dự báo). *(Lưu ý: Budget chỉ gửi cảnh báo, không tự động tắt dịch vụ).*

![Giao diện AWS Budgets hiển thị hạn mức $10.00/tháng trạng thái Healthy ($0.00 đã dùng)](/images/5-workshop/H-COST-01_M-19_aws-console-budget.png)

## 2. Tài nguyên được bảo vệ & Quy trình dọn dẹp an toàn

{{% notice warning %}}
Bảng DynamoDB (`aws-self-healing-agent-incident-coordination`), cả 2 hàng đợi SQS lỗi và xô S3 lưu remote state đều được bật **`prevent_destroy = true`** (và `force_destroy = false` trên S3). Tuyệt đối không gỡ lớp bảo vệ này khi chưa đối chiếu hết tin nhắn lỗi, khóa DynamoDB và PR trên GitHub.
{{% /notice %}}

### Thứ tự dọn dẹp an toàn (Sau khi demo & chấm điểm xong)

1. Tắt luật EventBridge (`aws-self-healing-agent-demo-alarm-rule`) để dừng hoàn toàn các lần gọi mới.
2. Kiểm tra nốt tin nhắn trong 2 hàng đợi SQS và đóng/xử lý các Pull Request thử nghiệm trên GitHub.
3. Thu hồi (revoke) `Fine-grained PAT` trên GitHub và xóa tham số SSM `/self-healing-agent/github-token`.
4. Sau khi được duyệt, gỡ `prevent_destroy` qua bản thay đổi đã kiểm tra, chạy `terraform -chdir=terraform plan -destroy` để duyệt trước khi xóa tài nguyên.
5. Sao lưu hoặc lưu trữ xô S3 remote state (`sh-tfstate-phuctien-us-east-1-2026`) theo quy định của nhóm trước khi gỡ `terraform/bootstrap/`.
