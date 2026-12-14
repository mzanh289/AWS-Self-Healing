---
title: "Nhật ký công việc Tuần 6"
date: 2026-12-14
weight: 6
chapter: false
pre: " <b> 1.6. </b> "
---

# NHẬT KÝ TUẦN 6

**Kỳ báo cáo:** 10/11/2026 – 17/11/2026

> ⚠️ **Note: Bản nháp hồi cứu — vui lòng xác nhận trước khi nộp.** Hoạt động và ngày cụ thể dưới đây là phương án tái dựng từ phạm vi dự án và các tài liệu hiện có, không phải nhật ký hằng ngày được lập tại thời điểm thực hiện. Vui lòng xác nhận bạn đã trực tiếp thực hiện trong kỳ này và điều chỉnh ngày nếu cần.

### Mục tiêu Tuần 6:

Thiết lập các biện pháp an toàn cho thay đổi do AI đề xuất và thiết kế bước tạo GitHub Pull Request như ranh giới cần con người phê duyệt.

Lên kế hoạch kiểm thử offline cho xử lý event, thu thập evidence, validation phản hồi model, giới hạn patch và pipeline end-to-end.

### Công việc cần thực hiện trong tuần:

Xác định least-privilege access, cách quản lý secret, redaction, giới hạn file được phép sửa và hành động bị cấm. Ánh xạ từng quy tắc an toàn thành hành vi có thể kiểm thử và chuẩn bị xác minh ở mock mode.

### Nhật ký công việc hằng ngày

| Ngày | Công việc | Ngày bắt đầu | Ngày hoàn thành | Tài liệu tham khảo |
|---|---|---|---|---|
| Ngày 1 (cần xác nhận) | Tìm hiểu cách GitHub API tạo branch và Pull Request mà không cấp quyền merge hoặc deploy. | 10/11/2026 | 12/11/2026 | [GitHub Pull Requests REST API](https://docs.github.com/en/rest/pulls/pulls) |
| Ngày 2 (cần xác nhận) | Đặc tả patch allowlist, kiểm tra đường dẫn, che secret và yêu cầu human review. | 13/11/2026 | 15/11/2026 | [Thiết kế bảo mật](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/security.md) · [Patch validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/patch_validation.py) |
| Ngày 3 (cần xác nhận) | Lên kịch bản test offline bằng alarm event và model response tổng hợp; phân biệt kết quả mock/offline với kiểm thử AWS thực tế. | 16/11/2026 | 17/11/2026 | [Bộ test](https://github.com/mzanh289/AWS-Self-Healing/tree/main/tests) · [Hướng dẫn kiểm thử Workshop](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/testing.md) |

### Kết quả Tuần 6:

**Kết quả dự kiến, cần xác nhận:** Xác lập nguyên tắc change control: agent chỉ chuẩn bị đề xuất có phạm vi hẹp, còn con người phải review trước khi merge hoặc deploy. Source và test hiện tại của dự án có các cơ chế redaction, response validation, patch validation và chạy mock/offline; sự hiện diện của chúng không chứng minh các hoạt động này diễn ra vào những ngày dự kiến của Tuần 6.

### Tài liệu tham khảo

- [GitHub REST API — Pull requests](https://docs.github.com/en/rest/pulls/pulls)
- [Thiết kế bảo mật dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/security.md)
- [Module patch validation](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/patch_validation.py)
- [Bộ test dự án](https://github.com/mzanh289/AWS-Self-Healing/tree/main/tests)
- [Hướng dẫn kiểm thử offline Workshop](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/testing.md)

[← Tuần 5](../1.5-week5/) · [Tuần 7 →](../1.7-week7/)
