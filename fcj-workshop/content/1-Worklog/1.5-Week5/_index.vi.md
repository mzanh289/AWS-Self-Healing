---
title: "Nhật ký công việc Tuần 5"
date: 2026-12-14
weight: 5
chapter: false
pre: " <b> 1.5. </b> "
---

# NHẬT KÝ TUẦN 5

**Kỳ báo cáo:** 02/11/2026 – 09/11/2026

> ⚠️ **Note: Bản nháp hồi cứu — vui lòng xác nhận trước khi nộp.** Hoạt động và ngày cụ thể dưới đây là phương án tái dựng từ phạm vi dự án và các tài liệu hiện có, không phải nhật ký hằng ngày được lập tại thời điểm thực hiện. Vui lòng xác nhận bạn đã trực tiếp thực hiện trong kỳ này và điều chỉnh ngày nếu cần.

### Mục tiêu Tuần 5:

Thiết kế pipeline xử lý incident cốt lõi và xác định cách Orchestrator Lambda xác thực event, thu thập evidence có giới hạn và tạo yêu cầu phân tích có cấu trúc.

Chỉ đưa vào model dữ liệu liên quan đã được làm sạch, thay vì gửi toàn bộ repository không giới hạn.

### Công việc cần thực hiện trong tuần:

Chia Orchestrator thành các module tập trung, định nghĩa incident context và evidence allowlist, đồng thời lên kế hoạch validation schema cho phản hồi model.

### Nhật ký công việc hằng ngày

| Ngày | Công việc | Ngày bắt đầu | Ngày hoàn thành | Tài liệu tham khảo |
|---|---|---|---|---|
| Ngày 1 (cần xác nhận) | Phác thảo xác thực event, incident identifier và thứ tự các giai đoạn xử lý của Orchestrator. | 02/11/2026 | 04/11/2026 | [Các module Orchestrator](https://github.com/mzanh289/AWS-Self-Healing/tree/main/lambda/orchestrator) |
| Ngày 2 (cần xác nhận) | Xác định evidence giới hạn: các dòng CloudWatch log liên quan và file repository trong allowlist; xem xét redaction và giới hạn kích thước đầu vào. | 05/11/2026 | 07/11/2026 | [Module thu thập evidence](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/evidence.py) · [Module redaction](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/redaction.py) |
| Ngày 3 (cần xác nhận) | Soạn hợp đồng response của model và tiêu chí patch validation trước khi cho phép thao tác GitHub. | 08/11/2026 | 09/11/2026 | [Response validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/response_validation.py) · [Patch validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/patch_validation.py) |

### Kết quả Tuần 5:

**Kết quả dự kiến, cần xác nhận:** Thiết kế pipeline theo từng giai đoạn có thể truy vết: xác thực trước, chỉ thu thập evidence cần thiết, làm sạch dữ liệu, yêu cầu phân tích có cấu trúc và kiểm tra đề xuất trước khi thay đổi repository. Việc tách các bước giúp giảm nguy cơ model trực tiếp điều khiển hành động vận hành.

### Tài liệu tham khảo

- [Các module Orchestrator](https://github.com/mzanh289/AWS-Self-Healing/tree/main/lambda/orchestrator)
- [Thu thập evidence](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/evidence.py)
- [Redaction](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/redaction.py)
- [Response validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/response_validation.py)
- [Patch validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/patch_validation.py)
- [Amazon Bedrock Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html)

[← Tuần 4](../1.4-week4/) · [Tuần 6 →](../1.6-week6/)
