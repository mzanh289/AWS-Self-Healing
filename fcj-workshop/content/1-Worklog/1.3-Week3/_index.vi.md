---
title: "Nhật ký công việc Tuần 3"
date: 2026-12-14
weight: 3
chapter: false
pre: " <b> 1.3. </b> "
---

# NHẬT KÝ TUẦN 3

**Kỳ báo cáo:** 17/10/2026 – 24/10/2026

> ⚠️ **Note: Bản nháp hồi cứu — vui lòng xác nhận trước khi nộp.** Hoạt động và ngày cụ thể dưới đây là phương án tái dựng từ phạm vi dự án và các tài liệu hiện có, không phải nhật ký hằng ngày được lập tại thời điểm thực hiện. Vui lòng xác nhận bạn đã trực tiếp thực hiện trong kỳ này và điều chỉnh ngày nếu cần.

### Mục tiêu Tuần 3:

So sánh thiết kế serverless và event-driven với cách vận hành máy chủ thường trực; tìm hiểu cách self-healing hỗ trợ phân loại sự cố mà không trao quyền tự động không an toàn.

Nghiên cứu đề xuất sử dụng Amazon Bedrock, quy trình Pull Request của GitHub và Terraform làm Infrastructure as Code.

### Công việc cần thực hiện trong tuần:

Tìm hiểu orchestration dựa trên Lambda, suy luận AI có kiểm soát, thao tác GitHub API và khai báo hạ tầng có thể tái lập. Chuyển ý tưởng dự án thành yêu cầu ban đầu và luồng tổng quát.

### Nhật ký công việc hằng ngày

| Ngày | Công việc | Ngày bắt đầu | Ngày hoàn thành | Tài liệu tham khảo |
|---|---|---|---|---|
| Ngày 1 (cần xác nhận) | So sánh xử lý Lambda theo sự kiện với compute chạy liên tục; liệt kê các đánh đổi cho quy trình xử lý incident quy mô nhỏ. | 17/10/2026 | 19/10/2026 | [Tổng quan Lambda](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html) |
| Ngày 2 (cần xác nhận) | Tìm hiểu Bedrock Converse và yêu cầu giới hạn dữ liệu đầu vào, kiểm tra kết quả do model tạo ra. | 20/10/2026 | 21/10/2026 | [Bedrock Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) |
| Ngày 3 (cần xác nhận) | Xem cách thao tác Pull Request qua GitHub API và quy trình Terraform; phác thảo yêu cầu cho remediation chỉ tạo PR và cần phê duyệt. | 22/10/2026 | 24/10/2026 | [GitHub Pull Requests REST API](https://docs.github.com/en/rest/pulls/pulls) · [Quy trình Terraform](https://developer.hashicorp.com/terraform/intro) |

### Kết quả Tuần 3:

**Kết quả dự kiến, cần xác nhận:** Hình thành ý tưởng kiến trúc có phạm vi rõ ràng, kết hợp xử lý sự kiện serverless, chẩn đoán có hỗ trợ AI, Infrastructure as Code và Pull Request cần con người review. Phân biệt giữa đề xuất remediation và thay đổi production tự động trở thành yêu cầu thiết kế trọng yếu.

### Tài liệu tham khảo

- [AWS Lambda Developer Guide](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html)
- [Amazon Bedrock — Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html)
- [GitHub REST API — Pull requests](https://docs.github.com/en/rest/pulls/pulls)
- [Tổng quan Terraform](https://developer.hashicorp.com/terraform/intro)

[← Tuần 2](../1.2-week2/) · [Tuần 4 →](../1.4-week4/)
