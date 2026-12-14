---
title: "Nhật ký công việc Tuần 4"
date: 2026-12-14
weight: 4
chapter: false
pre: " <b> 1.4. </b> "
---

# NHẬT KÝ TUẦN 4

**Kỳ báo cáo:** 25/10/2026 – 01/11/2026

*Bản nháp hồi cứu: vui lòng xác nhận hoạt động và ngày dự kiến có đúng với trải nghiệm của bạn trước khi nộp.*

### Mục tiêu Tuần 4:

- Chuyển Proposal thành kiến trúc hệ thống theo từng thành phần.
- Xác định lỗi Lambda có tính xác định, có thể đối chiếu với log và cấu hình hạ tầng.
- Đặc tả đầu vào/đầu ra giữa monitoring, event routing và Orchestrator.

### Công việc cần thực hiện trong tuần:

Hoàn thiện kịch bản incident có kiểm soát và ánh xạ luồng AWS end-to-end phiên bản đầu.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Chia hệ thống thành fault injection, observability, event routing, orchestration, model inference và change control.<br>  + Gắn Lambda, CloudWatch, EventBridge, Bedrock và GitHub vào từng giai đoạn.<br>  + Phác thảo trình tự từ tín hiệu lỗi đến PR có thể review. | 25/10/2026 | 25/10/2026 | [Proposal dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) · [AWS event-driven architecture](https://docs.aws.amazon.com/whitepapers/latest/serverless-architectures-lambda/welcome.html) |
| Day 3 | - Đặc tả lỗi biến môi trường được dùng trong demo.<br>  + Handler đọc `REQUIRED_BUCKET` trong khi Terraform khai báo `REQUIRED_BUKET`.<br>  + Ghi lại `KeyError` dự kiến và evidence cần để chẩn đoán. | 27/10/2026 | 27/10/2026 | [Demo Lambda handler](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/demo/handler.py) · [Terraform Demo Lambda](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/demo_lambda.tf) |
| Day 4 | - Thiết kế điều kiện alarm và routing.<br>  + Dùng Lambda metric `Errors` làm tín hiệu và alarm state change làm event.<br>  + Filter EventBridge rule theo alarm dự án trước khi gọi Orchestrator. | 29/10/2026 | 29/10/2026 | [Tài liệu CloudWatch alarm](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) · [EventBridge event patterns](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-event-patterns.html) |
| Day 5 | - Xác định incident context ban đầu gửi đến Orchestrator.<br>  + Gồm alarm identity, timestamps và thông tin correlation.<br>  + Tách system policy đáng tin cậy khỏi incident data gửi cho model. | 31/10/2026 | 31/10/2026 | [Incident context module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/incident.py) · [Prompt builder](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/prompt.py) |
| Day 6 | - Đối chiếu kiến trúc với giới hạn MVP.<br>  + Giữ phạm vi một Demo Lambda, một loại incident, một Orchestrator và một GitHub repository.<br>  + Chuẩn bị thiết kế module/data flow cho giai đoạn phát triển cốt lõi. | 01/11/2026 | 01/11/2026 | [Proposal dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) · [Detailed project plan](https://github.com/mzanh289/AWS-Self-Healing/blob/main/detailed-project-plan.md) |

### Kết quả Tuần 4:

- Xác định lỗi demo có thể tái lập và luồng theo dõi từ Lambda error tới CloudWatch alarm, EventBridge trigger.
- Hoàn thiện thiết kế theo thành phần, tách monitoring, orchestration, model inference và human approval.
- Làm rõ phạm vi MVP, tạo đầu vào cụ thể cho phát triển pipeline trong Tuần 5.

[← Tuần 3](../1.3-week3/) · [Tuần 5 →](../1.5-week5/)
