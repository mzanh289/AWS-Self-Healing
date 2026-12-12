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

#### 3. Bảo mật Prompt AI, kiểm duyệt bản vá đa lớp và quy tắc rollback

Do log sự cố và mã nguồn đều được xem là dữ liệu đầu vào không đáng tin đối với mô hình ngôn ngữ lớn (LLM), Orchestrator áp dụng 4 lớp phòng thủ xác định trước khi cho phép bất kỳ thao tác ghi nào lên GitHub:

1. **Phân tách ranh giới Prompt và lọc bí mật (`redact_text()`):** Tách biệt rõ khối chỉ thị bất biến `SYSTEM POLICY` với khối dữ liệu `INCIDENT DATA` nhằm chống tấn công Prompt Injection, đồng thời tự động lọc AWS key, GitHub token và authorization header trước khi gọi Amazon Bedrock hoặc ghi log cấu trúc.
2. **Kiểm duyệt nghiêm ngặt JSON Schema 7 trường (`response_validation.py`):** Từ chối mọi phản hồi từ Bedrock bị thiếu trường bắt buộc, sai định dạng JSON hoặc có giá trị `requires_human_approval` khác `true`.
3. **Rào chắn Allowlist và kiểm duyệt bản vá Terraform (`patch_validation.py`):**
   + Chỉ cho phép chỉnh sửa tệp `.tf` nằm trong danh sách allowlist (`terraform/demo_lambda.tf`) và chặn tuyệt đối kỹ thuật path traversal (`..`).
   + Từ chối mọi bản vá có dấu hiệu chỉnh sửa IAM policy, thêm tài nguyên AWS ngoài phạm vi biến môi trường, chèn lệnh shell nguy hiểm hoặc vượt ngưỡng kích thước diff cho phép.
   + Tự động kiểm tra nhánh và Pull Request đang mở (`branch_exists`, `find_open_pull_request`) để tránh tạo PR trùng lặp.
4. **Kiểm duyệt có con người và quy trình rollback an toàn:**
   + Orchestrator không có quyền hoặc phương thức API để merge hay tự động triển khai; luật bảo vệ nhánh trên GitHub bắt buộc trạng thái `Review required` đối với nhánh `main`.
   + Không commit AWS access key, GitHub PAT, giá trị giải mã SSM, tệp `tfstate` thô hoặc 12 chữ số Account ID chưa che.
   + Không xóa thủ công tệp `.tflock` hay chạy Terraform với cờ `-lock=false`. Khi cần hoàn tác thay đổi hạ tầng, lập và kiểm duyệt một bản `terraform plan` mới thay vì chạy `terraform destroy` trong lúc xử lý sự cố.
