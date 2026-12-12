---
title: "Khôi phục & An toàn"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

### Mục tiêu học tập

Sau phần này, bạn sẽ nắm vững cách hệ thống xử lý sự cố an toàn mà không tạo trùng lặp Pull Request, không rò rỉ bí mật và không làm hỏng trạng thái Terraform.

---

## 1. Hai hàng đợi lỗi tách biệt (Tuyệt đối không nhầm lẫn)

| Tên hàng đợi SQS | Điều kiện kích hoạt | Chuông báo động | Quy tắc đối chiếu thủ công |
|---|---|---|---|
| `...-eventbridge-dlq` | EventBridge không thể chuyển lời gọi tới Orchestrator Lambda | `eventbridge-dlq-messages` + `eventbridge-dlq-delivery-failures` | Kiểm tra rule, target và quyền gọi Lambda của EventBridge; đối chiếu với DynamoDB & GitHub trước khi xử lý từng sự kiện. |
| `...-async-failure-dlq` | Orchestrator Lambda gặp lỗi sau khi đã thử lại đủ **2 lần** (tuổi tối đa `3600s`) | `orchestrator-async-failures` + `lambda-destination-delivery-failures` | Đọc log CloudWatch của Orchestrator, phân loại nguyên nhân gốc (quota Bedrock, timeout GitHub, tranh chấp khóa), đối chiếu DynamoDB/GitHub rồi mới kích lại sau khi đã xử lý gốc rễ. |

{{% notice warning %}}
**Không bao giờ xóa hàng loạt (purge) hoặc gọi `sqs:ReceiveMessage` tùy tiện** trên 2 hàng đợi này: `ReceiveMessage` làm thay đổi thời gian ẩn tin nhắn (`visibility timeout`), còn việc replay hàng loạt khi chưa đối chiếu DynamoDB/GitHub có thể gây ghi trùng lặp.
{{% /notice %}}

---

## 2. Khóa DynamoDB & Đối chiếu PR GitHub khi gặp Timeout

Vì DynamoDB và GitHub không có giao dịch phân tán dùng chung, Orchestrator áp dụng 2 lớp bảo vệ bền vững:

1. **Khóa sự cố có điều kiện (`LeaseBusyError`):**
   - Mỗi sự cố chiếm một khóa có điều kiện (`lease_until = lambda_timeout + 60s`).
   - Các lần gọi đồng thời sẽ báo `LeaseBusyError` (đẩy thành lỗi bất đồng bộ để Lambda tự retry sau khi hết khóa — không trả về thành công giả).
   - TTL trên DynamoDB chỉ dùng để dọn rác bất đồng bộ, **không** đảm bảo tính đúng đắn của khóa. Tuyệt đối không xóa tay bản ghi khóa đang chạy.
2. **Cờ bền vững `pr_create_pending` (Không đặt TTL):**
   - Ngay trước lệnh `POST /pulls` lên GitHub, Orchestrator ghi cờ `pr_create_pending` **không có TTL**.
   - Nếu mạng bị timeout gây kết quả mơ hồ, hệ thống sẽ đối chiếu lại các PR **đang mở, đã đóng hoặc đã merge** trên nhánh cố định (`agent/incident-lambda-env-...`) thay vì gửi mù một lệnh `POST /pulls` thứ hai.
   - Nếu vẫn chưa xác minh được, hàm trả về `manual_recovery_required` và giữ nguyên cờ để chủ kho mã nguồn kiểm tra thủ công.

![Giao diện AWS DynamoDB Console hiển thị bảng điều phối Active On-demand](/images/5-workshop/H-LIVE-11_M-11_aws-console-dynamodb-table.png)

---

## 3. Các lớp phòng thủ bảo mật chiều sâu

- **Coi đầu vào là không đáng tin & Lọc bí mật:** Log CloudWatch và mã nguồn đều được đóng khung là dữ liệu không đáng tin; các mẫu chuỗi bí mật được lọc trước khi gửi model, và bộ kiểm duyệt JSON schema + allowlist + đúng cú pháp biến môi trường Terraform luôn chạy **trước** khi chạm vào GitHub API.
- **Chính sách bằng chứng không bí mật:** Tuyệt đối không đưa AWS Access Key, GitHub PAT, giá trị giải mã SSM, `terraform.tfstate` thô hay `Account ID` chưa che vào Git, log, khung chat hoặc website công khai.
- **Quy tắc Rollback & Khóa State an toàn:**
  - Không bao giờ xóa tay file `.tflock` hoặc chạy Terraform với cờ `-lock=false`.
  - Chỉ hoàn tác mã nguồn hoặc hạ tầng thông qua một bản `terraform plan` mới đã được duyệt — không bao giờ dùng `terraform destroy` làm đường tắt khi gặp sự cố.
