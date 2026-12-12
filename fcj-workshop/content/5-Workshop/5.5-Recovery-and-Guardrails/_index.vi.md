---
title: "Xử lý sự cố & Giới hạn an toàn"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5.5. </b> "
---

#### 1. Hai hàng đợi lỗi SQS tách biệt

| Hàng đợi | Khi nào nhận tin nhắn | Alarms theo dõi | Cách xử lý |
|---|---|---|---|
| `...-eventbridge-dlq` | EventBridge gọi sang Orchestrator Lambda bị lỗi | `eventbridge-dlq-messages`, `eventbridge-dlq-delivery-failures` | Kiểm tra rule, target và quyền gọi Lambda của EventBridge; kiểm tra DynamoDB & GitHub trước khi xử lý lại từng sự kiện. |
| `...-async-failure-dlq` | Orchestrator Lambda chạy lỗi sau 2 lần retry bất đồng bộ (tối đa `3600s`) | `orchestrator-async-failures`, `lambda-destination-delivery-failures` | Đọc log CloudWatch của Orchestrator, xử lý nguyên nhân gốc (ví dụ quota Bedrock hoặc timeout GitHub), kiểm tra lại DynamoDB/GitHub rồi mới test lại. |

{{% notice warning %}}
Không xóa hàng loạt (purge) hoặc gọi `sqs:ReceiveMessage` tùy tiện. `ReceiveMessage` làm thay đổi thời gian ẩn tin nhắn, và chạy lại hàng loạt khi chưa kiểm tra DynamoDB/GitHub dễ gây trùng lặp PR.
{{% /notice %}}

---

#### 2. Khóa DynamoDB và xử lý timeout khi tạo PR

Vì DynamoDB và GitHub không dùng chung một transaction, Orchestrator áp dụng 2 cơ chế chống trùng:
1. **Khóa có điều kiện (`LeaseBusyError`):** Mỗi sự cố giữ khóa trong `lambda_timeout + 60s`. Nếu có sự kiện trùng chạy song song, Lambda trả `LeaseBusyError` để cơ chế retry thử lại sau khi hết khóa. Không xóa tay bản ghi đang chạy trên DynamoDB.
2. **Đánh dấu `pr_create_pending` (không đặt TTL):** Ngay trước khi gọi `POST /pulls` lên GitHub, Orchestrator lưu trạng thái `pr_create_pending` không đặt TTL. Nếu mạng bị timeout, lần chạy sau sẽ kiểm tra lại các PR đang mở, đã đóng hoặc đã merge trên nhánh (`agent/incident-lambda-env-...`) thay vì tạo thêm PR thứ hai.

![Giao diện AWS DynamoDB Console hiển thị bảng điều phối Active On-demand](/images/5-workshop/H-LIVE-11_M-11_aws-console-dynamodb-table.png)

---

#### 3. Quy tắc bảo mật và rollback

+ **Lọc bí mật & kiểm tra bản vá:** Log và mã nguồn được xem là dữ liệu đầu vào cần lọc; các chuỗi bí mật được che trước khi gửi đi, và bước kiểm tra JSON schema + allowlist + đúng cú pháp biến môi trường Terraform luôn chạy trước khi ghi lên GitHub.
+ **Không đưa thông tin nhạy cảm lên Git:** Không commit AWS access key, GitHub PAT, giá trị giải mã SSM, file `tfstate` thô hoặc 12 số Account ID chưa che.
+ **Rollback an toàn:** Không xóa tay `.tflock` hay chạy `-lock=false`. Khi cần hoàn tác, lập và kiểm tra bản `terraform plan` mới thay vì chạy `terraform destroy` vội vàng.
