---
title: "Khôi phục & An toàn"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

## Vận hành an toàn & Khôi phục sự cố

### 1. Hai hàng đợi lỗi tách biệt (không nhầm lẫn)

| Hàng đợi SQS | Mục đích | Chuông báo động | Hướng xử lý |
|---|---|---|---|
| `...-eventbridge-dlq` | EventBridge gửi thất bại sang Orchestrator Lambda | `eventbridge-dlq-messages` + `eventbridge-dlq-delivery-failures` | Kiểm tra rule/quyền EventBridge; đối chiếu DynamoDB & GitHub trước khi xử lý từng sự kiện. |
| `...-async-failure-dlq` | Orchestrator Lambda lỗi sau khi đã thử lại đủ 2 lần | `orchestrator-async-failures` + `lambda-destination-delivery-failures` | Đọc log CloudWatch của Orchestrator, đối chiếu khóa DynamoDB / PR trên GitHub, khắc phục nguyên nhân gốc rồi mới kích lại. |

### 2. Khóa DynamoDB & Xử lý PR GitHub không rõ trạng thái

- **`LeaseBusyError`** cố tình trả lỗi để cơ chế retry bất đồng bộ của Lambda thử lại sau khi hết hạn khóa; tuyệt đối không xóa tay bản ghi trong bảng `aws-self-healing-agent-incident-coordination`.
- **`pr_create_pending`** được lưu **không có TTL** ngay trước khi gọi API tạo PR. Nếu gặp timeout, người vận hành kiểm tra lại các PR đang mở/đã đóng/đã merge trên GitHub thay vì gửi mù một lệnh `POST /pulls` thứ hai.

### 3. Nguyên tắc bảo mật & Rollback

- Không bao giờ đưa `GitHub PAT`, `AWS Access Key`, hay nội dung thô của `terraform.tfstate` vào Git, log hoặc báo cáo công khai.
- Khi cần hoàn tác hạ tầng, luôn tạo và duyệt bản nháp `terraform plan` mới — không dùng `terraform destroy` làm đường tắt khi xử lý sự cố.
