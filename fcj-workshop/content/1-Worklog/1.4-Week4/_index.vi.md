---
title: "Nhật ký công việc Tuần 4"
date: 2026-12-14
weight: 4
chapter: false
pre: " <b> 1.4. </b> "
---

# NHẬT KÝ TUẦN 4

**Kỳ báo cáo:** 25/10/2026 – 01/11/2026

> ⚠️ **Note: Bản nháp hồi cứu — vui lòng xác nhận trước khi nộp.** Hoạt động và ngày cụ thể dưới đây là phương án tái dựng từ phạm vi dự án và các tài liệu hiện có, không phải nhật ký hằng ngày được lập tại thời điểm thực hiện. Vui lòng xác nhận bạn đã trực tiếp thực hiện trong kỳ này và điều chỉnh ngày nếu cần.

### Mục tiêu Tuần 4:

Chuyển ý tưởng ban đầu thành kiến trúc MVP rõ ràng và xác định kịch bản incident có kiểm soát, có thể tái lập.

Làm rõ ranh giới giữa tạo lỗi, giám sát, định tuyến sự kiện, orchestration, phân tích AI và human review.

### Công việc cần thực hiện trong tuần:

Lập sơ đồ các thành phần end-to-end, xác định đầu vào/đầu ra và ranh giới an toàn của từng phần. Chọn lỗi cấu hình Lambda có tính xác định làm incident minh họa.

### Nhật ký công việc hằng ngày

| Ngày | Công việc | Ngày bắt đầu | Ngày hoàn thành | Tài liệu tham khảo |
|---|---|---|---|---|
| Ngày 1 (cần xác nhận) | Phân rã luồng thành các lớp fault injection, observability, event, orchestration, model và change control. | 25/10/2026 | 27/10/2026 | [Đề xuất kiến trúc dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) |
| Ngày 2 (cần xác nhận) | Đặc tả lỗi sai tên `REQUIRED_BUCKET` / `REQUIRED_BUKET` có thể tái lập và Lambda `KeyError` dự kiến. | 28/10/2026 | 30/10/2026 | [Demo Lambda](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/demo/handler.py) · [Terraform demo](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/demo_lambda.tf) |
| Ngày 3 (cần xác nhận) | Phác thảo luồng CloudWatch Alarm → EventBridge → Orchestrator và liệt kê thông tin cần có trong incident record. | 31/10/2026 | 01/11/2026 | [Tài liệu CloudWatch alarm](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) · [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html) |

### Kết quả Tuần 4:

**Kết quả dự kiến, cần xác nhận:** Xác định kịch bản minh họa nhỏ, dễ quan sát và quy trình theo từng thành phần. Sai lệch cấu hình được chọn tạo ra lỗi cụ thể có thể đối chiếu với log, source và IaC, giúp đánh giá đề xuất remediation ở các tuần tiếp theo.

### Tài liệu tham khảo

- [Proposal AWS Self-Healing Agent](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md)
- [Mã nguồn Demo Lambda](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/demo/handler.py)
- [Terraform định nghĩa Demo Lambda](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/demo_lambda.tf)
- [Tài liệu CloudWatch alarm](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html)
- [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html)

[← Tuần 3](../1.3-week3/) · [Tuần 5 →](../1.5-week5/)
