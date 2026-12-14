---
title: "Nhật ký công việc Tuần 5"
date: 2026-12-14
weight: 5
chapter: false
pre: " <b> 1.5. </b> "
---

# NHẬT KÝ TUẦN 5

**Kỳ báo cáo:** 02/11/2026 – 09/11/2026

*Bản nháp hồi cứu: vui lòng xác nhận hoạt động và ngày dự kiến có đúng với trải nghiệm của bạn trước khi nộp.*

### Mục tiêu Tuần 5:

- Thiết kế pipeline Python Orchestrator nhận và xác thực incident event.
- Lên cách thu thập evidence CloudWatch và GitHub trong phạm vi giới hạn.
- Định nghĩa dữ liệu chuyển tới Amazon Bedrock và bước validation trước khi thay đổi repository.

### Công việc cần thực hiện trong tuần:

Chuyển kiến trúc thành các Python module và xác định dữ liệu đi qua event validation, evidence collection, prompt construction và response handling.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Phác thảo entry point và các giai đoạn xử lý của Orchestrator.<br>  + Xác thực EventBridge alarm event trước khi xử lý.<br>  + Tạo incident ID và correlation ID xác định để truy vết log. | 02/11/2026 | 02/11/2026 | [Orchestrator handler](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/handler.py) · [Incident module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/incident.py) |
| Day 3 | - Thiết kế thu thập incident evidence từ CloudWatch Logs.<br>  + Giới hạn khoảng thời gian lookback và số dòng log tối đa.<br>  + Trích xuất exception context cần thiết thay vì chuyển tiếp toàn bộ log stream. | 04/11/2026 | 04/11/2026 | [Evidence module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/evidence.py) · [CloudWatch Logs Insights](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/AnalyzingLogData.html) |
| Day 4 | - Xác định các file GitHub mà model được phép xem.<br>  + Dùng allowlist nhỏ gồm file ứng dụng và Terraform liên quan.<br>  + Xem xét timeout và error handling khi lấy nội dung repository. | 06/11/2026 | 06/11/2026 | [GitHub client](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/github_client.py) · [GitHub Contents API](https://docs.github.com/en/rest/repos/contents) |
| Day 5 | - Soạn Bedrock prompt và response contract.<br>  + Tách system instruction đáng tin cậy khỏi incident data không đáng tin cậy.<br>  + Yêu cầu giải thích, evidence, patch đề xuất và test plan theo cấu trúc. | 08/11/2026 | 08/11/2026 | [Prompt builder](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/prompt.py) · [Bedrock Converse](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) |
| Day 6 | - Lên kế hoạch parse và validate response trước GitHub side effect.<br>  + Kiểm tra JSON fields bắt buộc và định dạng patch.<br>  + Xác định cách từ chối response thiếu dữ liệu hoặc không an toàn. | 09/11/2026 | 09/11/2026 | [Response validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/response_validation.py) · [Model response fixture](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fixtures/model_response_valid.json) |

### Kết quả Tuần 5:

- Phân rã Python Orchestrator thành các giai đoạn event validation, evidence collection, model prompting và response handling.
- Xác định ranh giới evidence giới hạn bằng log liên quan và source file trong allowlist.
- Chuẩn bị contract cho model để patch được kiểm tra trước khi chuyển sang tích hợp GitHub ở Tuần 6.

[← Tuần 4](../1.4-week4/) · [Tuần 6 →](../1.6-week6/)
