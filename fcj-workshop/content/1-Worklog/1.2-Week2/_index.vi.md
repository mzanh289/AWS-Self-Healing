---
title: "Nhật ký công việc Tuần 2"
date: 2026-12-14
weight: 2
chapter: false
pre: " <b> 1.2. </b> "
---

# NHẬT KÝ TUẦN 2

**Kỳ báo cáo:** 09/10/2026 – 16/10/2026

> ⚠️ **Note: Bản nháp hồi cứu — vui lòng xác nhận trước khi nộp.** Hoạt động và ngày cụ thể dưới đây là phương án tái dựng từ phạm vi dự án và các tài liệu hiện có, không phải nhật ký hằng ngày được lập tại thời điểm thực hiện. Vui lòng xác nhận bạn đã trực tiếp thực hiện trong kỳ này và điều chỉnh ngày nếu cần.

### Mục tiêu Tuần 2:

Tìm hiểu IAM làm nền tảng kiểm soát truy cập, sau đó học cách CloudWatch và EventBridge biến tín hiệu dịch vụ thành hành động theo sự kiện.

Liên hệ giám sát và định tuyến sự kiện với mục tiêu phát hiện sự cố Lambda và khởi chạy phản ứng có giới hạn.

### Công việc cần thực hiện trong tuần:

Ôn tập danh tính và quyền IAM, log và alarm của CloudWatch, cùng EventBridge rules. Phác thảo cách thay đổi trạng thái alarm có thể kích hoạt một Lambda function.

### Nhật ký công việc hằng ngày

| Ngày | Công việc | Ngày bắt đầu | Ngày hoàn thành | Tài liệu tham khảo |
|---|---|---|---|---|
| Ngày 1 (cần xác nhận) | So sánh IAM user, role và policy; ghi chú lý do workload nên dùng execution role có phạm vi quyền rõ ràng. | 09/10/2026 | 11/10/2026 | [IAM User Guide](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html) |
| Ngày 2 (cần xác nhận) | Tìm hiểu CloudWatch Logs và metric Lambda; theo dõi cách exception xuất hiện trong log và metric `Errors`. | 12/10/2026 | 14/10/2026 | [Giám sát Lambda](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-functions.html) |
| Ngày 3 (cần xác nhận) | Đọc về CloudWatch alarm và EventBridge event pattern; vẽ luồng sơ bộ từ alarm đến Lambda trigger. | 15/10/2026 | 16/10/2026 | [CloudWatch alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) · [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html) |

### Kết quả Tuần 2:

**Kết quả dự kiến, cần xác nhận:** Làm rõ vai trò khác nhau của kiểm soát quyền, khả năng quan sát vận hành và định tuyến sự kiện. Ý tưởng hình thành — quan sát lỗi, alarm đổi trạng thái rồi phản hồi sự kiện phù hợp — tạo tiền đề cho việc nghiên cứu kiến trúc ở Tuần 3.

### Tài liệu tham khảo

- [AWS IAM User Guide](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html)
- [Giám sát và observability cho Lambda](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-functions.html)
- [Khái niệm CloudWatch alarm](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html)
- [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html)

[← Tuần 1](../1.1-week1/) · [Tuần 3 →](../1.3-week3/)
