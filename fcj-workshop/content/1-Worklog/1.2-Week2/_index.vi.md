---
title: "Nhật ký công việc Tuần 2"
date: 2026-12-14
weight: 2
chapter: false
pre: " <b> 1.2. </b> "
---

# NHẬT KÝ TUẦN 2

**Kỳ báo cáo:** 09/10/2026 – 16/10/2026

*Bản nháp hồi cứu: vui lòng xác nhận hoạt động và ngày dự kiến có đúng với trải nghiệm của bạn trước khi nộp.*

### Mục tiêu Tuần 2:

- Hiểu IAM roles và policies làm cơ sở cho nguyên tắc least privilege.
- Tìm hiểu cách log và metric AWS Lambda cung cấp evidence khi function lỗi.
- Theo dõi cách CloudWatch alarm và EventBridge định tuyến sự kiện incident đến function phản hồi.

### Công việc cần thực hiện trong tuần:

Tìm hiểu các dịch vụ identity, monitoring và event routing cần thiết cho luồng phát hiện incident ban đầu.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Đọc phần giới thiệu IAM và xem roles, policies, permission evaluation.<br>  + So sánh danh tính người dùng với Lambda execution role.<br>  + Xác định vì sao Orchestrator chỉ nên có quyền cần thiết cho workflow. | 09/10/2026 | 09/10/2026 | [IAM User Guide](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html) · [Lambda execution role](https://docs.aws.amazon.com/lambda/latest/dg/lambda-intro-execution-role.html) |
| Day 3 | - Tìm hiểu cách Lambda ghi kết quả invocation vào CloudWatch Logs và xuất bản metrics.<br>  + Xác định metric `Errors` và hình thái của một invocation thất bại.<br>  + Phân biệt log message với metric dùng để phát cảnh báo. | 11/10/2026 | 11/10/2026 | [Monitoring Lambda functions](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-functions.html) · [CloudWatch Logs cho Lambda](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs.html) |
| Day 4 | - Nghiên cứu trạng thái CloudWatch alarm và điều kiện chuyển sang `ALARM`.<br>  + Xem xét ngưỡng metric Lambda `Errors` làm tín hiệu incident của dự án.<br>  + Ghi chú cách thay đổi trạng thái alarm được biểu diễn thành event. | 12/10/2026 | 12/10/2026 | [Khái niệm CloudWatch alarm](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) |
| Day 5 | - Xem EventBridge event pattern và Lambda target.<br>  + Phác thảo rule nhận diện alarm cụ thể chuyển sang `ALARM`.<br>  + Tìm hiểu cách filter giúp không phản hồi nhầm alarm khác. | 15/10/2026 | 15/10/2026 | [EventBridge events](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-events.html) · [EventBridge targets](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-targets.html) |
| Day 6 | - Vẽ trình tự phát hiện và định tuyến cho dự án.<br>  + Nối Lambda error → CloudWatch metric/alarm → EventBridge rule → Orchestrator Lambda.<br>  + Liệt kê các trường event mà function phản hồi cần xác thực. | 16/10/2026 | 16/10/2026 | [Proposal dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) · [EventBridge event patterns](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-event-patterns.html) |

### Kết quả Tuần 2:

- Hiểu vai trò riêng của IAM, CloudWatch và EventBridge trong workflow incident.
- Phác thảo đường đi sự kiện rõ ràng từ tín hiệu Lambda lỗi đến trigger orchestration được filter hẹp.
- Chuẩn bị cơ sở để so sánh kiến trúc và nghiên cứu ranh giới remediation có AI hỗ trợ ở Tuần 3.

[← Tuần 1](../1.1-week1/) · [Tuần 3 →](../1.3-week3/)
