---
title: "Xử lý sự cố & Giới hạn an toàn"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

#### 1. Hai hàng đợi lỗi SQS tách biệt

| Hàng đợi | Điều kiện tiếp nhận tin nhắn | Alarms giám sát | Quy trình xử lý |
|---|---|---|---|
| `...-eventbridge-dlq` | EventBridge không gửi được lời gọi tới Orchestrator Lambda | `eventbridge-dlq-messages`, `eventbridge-dlq-delivery-failures` | Kiểm tra rule, target và quyền gọi Lambda của EventBridge; đối chiếu DynamoDB và GitHub trước khi xử lý lại từng sự kiện. |
| `...-async-failure-dlq` | Orchestrator Lambda gặp lỗi sau 2 lần retry bất đồng bộ (tối đa `3600s`) | `orchestrator-async-failures`, `lambda-destination-delivery-failures` | Kiểm tra log CloudWatch của Orchestrator, khắc phục nguyên nhân gốc (ví dụ hạn mức Bedrock hoặc timeout GitHub), đối chiếu DynamoDB/GitHub trước khi chạy lại. |

{{% notice warning %}}
Không thực hiện xóa hàng loạt (purge) hoặc gọi `sqs:ReceiveMessage` khi chưa có quy trình đối chiếu. Lệnh `ReceiveMessage` làm thay đổi thời gian ẩn tin nhắn (`visibility timeout`), và việc xử lý lại hàng loạt mà không kiểm tra DynamoDB/GitHub có thể tạo ra Pull Request trùng lặp.
{{% /notice %}}

---

#### 2. Khóa DynamoDB và xử lý timeout khi tạo Pull Request

Do DynamoDB và GitHub không chia sẻ một giao dịch nguyên tử chung, Orchestrator áp dụng 2 cơ chế chống trùng lặp:
1. **Khóa có điều kiện (`LeaseBusyError`):** Mỗi sự cố giữ khóa trong khoảng `lambda_timeout + 60s`. Khi có sự kiện trùng lặp xảy ra đồng thời, Lambda trả về `LeaseBusyError` để cơ chế retry thử lại sau khi khóa hết hạn. Không xóa thủ công các bản ghi đang hoạt động trong DynamoDB.
2. **Đánh dấu `pr_create_pending` (không đặt TTL):** Ngay trước khi gọi API `POST /pulls` lên GitHub, Orchestrator lưu trạng thái `pr_create_pending` không có TTL. Nếu yêu cầu gặp timeout, lần thực thi kế tiếp sẽ kiểm tra các PR đang mở, đã đóng hoặc đã merge trên nhánh cố định (`agent/incident-lambda-env-...`) thay vì tạo thêm PR thứ hai.

![Giao diện AWS DynamoDB Console hiển thị bảng điều phối Active On-demand](/images/5-workshop/H-LIVE-11_M-11_aws-console-dynamodb-table.png)

---

#### 3. Quy tắc bảo mật và rollback

+ **Lọc bí mật và kiểm duyệt bản vá:** Log và mã nguồn được xử lý như dữ liệu đầu vào không đáng tin; các mẫu chuỗi bí mật được lọc trước khi gửi yêu cầu, đồng thời kiểm tra JSON schema, allowlist và đúng cú pháp biến môi trường Terraform trước khi ghi lên GitHub.
+ **Không đưa thông tin nhạy cảm lên Git:** Không commit AWS access key, GitHub PAT, giá trị giải mã SSM, tệp `tfstate` thô hoặc 12 chữ số Account ID chưa che.
+ **Rollback an toàn:** Không xóa thủ công tệp `.tflock` hay chạy Terraform với cờ `-lock=false`. Khi cần hoàn tác thay đổi, lập và kiểm duyệt một bản `terraform plan` mới thay vì sử dụng `terraform destroy` trong lúc xử lý sự cố.
