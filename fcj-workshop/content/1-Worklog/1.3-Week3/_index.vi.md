---
title: "Nhật ký công việc Tuần 3"
date: 2026-12-14
weight: 3
chapter: false
pre: " <b> 1.3. </b> "
---

# NHẬT KÝ TUẦN 3

**Kỳ báo cáo:** 17/10/2026 – 24/10/2026

*Bản nháp hồi cứu: vui lòng xác nhận hoạt động và ngày dự kiến có đúng với trải nghiệm của bạn trước khi nộp.*

### Mục tiêu Tuần 3:

- So sánh xử lý serverless theo sự kiện với compute chạy liên tục trong workflow incident.
- Nghiên cứu cách Amazon Bedrock phân tích evidence và tạo đề xuất remediation có cấu trúc.
- Tìm hiểu GitHub Pull Request và Terraform để xây dựng quy trình có thể review, tái lập.

### Công việc cần thực hiện trong tuần:

Khảo sát các lựa chọn thiết kế chính và chuyển phần nghiên cứu dịch vụ AWS thành yêu cầu ban đầu cho dự án.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Tìm hiểu mô hình thực thi Lambda và cách invocation theo event.<br>  + So sánh function chạy theo nhu cầu với server thường trực.<br>  + Ghi lại lợi ích và giới hạn của workload triage quy mô nhỏ. | 17/10/2026 | 17/10/2026 | [AWS Lambda Developer Guide](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html) · [Lambda event source mappings](https://docs.aws.amazon.com/lambda/latest/dg/invocation-eventsourcemapping.html) |
| Day 3 | - Nghiên cứu Amazon Bedrock Converse và luồng request/response của model.<br>  + Xác định incident context nào giúp giải thích root cause.<br>  + Ghi chú vì sao cần schema và validation cho model output. | 19/10/2026 | 19/10/2026 | [Amazon Bedrock Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) |
| Day 4 | - Tìm hiểu GitHub Pull Request và REST API.<br>  + Theo dõi branch, commit và PR như các bước riêng biệt.<br>  + Xác định human review là ranh giới phê duyệt, không tự động merge. | 21/10/2026 | 21/10/2026 | [GitHub REST API — Pull requests](https://docs.github.com/en/rest/pulls/pulls) · [About pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests) |
| Day 5 | - Tìm hiểu khái niệm configuration, plan và apply của Terraform.<br>  + Liên hệ khai báo hạ tầng với việc tạo tài nguyên AWS có thể tái lập.<br>  + Phân biệt IaC proposal với thay đổi đã apply vào account. | 23/10/2026 | 23/10/2026 | [Terraform introduction](https://developer.hashicorp.com/terraform/intro) · [Terraform workflow](https://developer.hashicorp.com/terraform/cli/run) |
| Day 6 | - Kết hợp nội dung nghiên cứu thành luồng và danh sách yêu cầu ban đầu.<br>  + Bao gồm detection, thu thập evidence, model analysis, patch checks và PR cần review.<br>  + Ghi rõ non-goal: không tự động merge hoặc deploy production. | 24/10/2026 | 24/10/2026 | [Proposal dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) |

### Kết quả Tuần 3:

- Hình thành kiến trúc serverless, event-driven bước đầu cho dự án.
- Xác định Amazon Bedrock là thành phần phân tích, không phải operator có quyền không giới hạn.
- Chọn GitHub Pull Request và human review làm quy trình đề xuất thay đổi; Terraform định nghĩa hạ tầng.
- Chuyển phạm vi ban đầu sang giai đoạn thiết kế kiến trúc trong Tuần 4.

[← Tuần 2](../1.2-week2/) · [Tuần 4 →](../1.4-week4/)
