---
title: "Nhật ký công việc Tuần 7"
date: 2026-12-14
weight: 7
chapter: false
pre: " <b> 1.7. </b> "
---

# NHẬT KÝ TUẦN 7

**Kỳ báo cáo:** 18/11/2026 – 25/11/2026

> ⚠️ **Note: Bản nháp hồi cứu — vui lòng xác nhận trước khi nộp.** Các công việc dự án dưới đây là phương án tái dựng và cần xác nhận ngày thực hiện cũng như mức độ tham gia cá nhân. Hồ sơ Sự kiện đã tham gia ghi ngày 21/11; vui lòng xác nhận việc tham dự và cảm nhận cá nhân trước khi sử dụng như thông tin chính thức.

### Mục tiêu Tuần 7:

Liên hệ cách tiếp cận human-in-the-loop của dự án với thực tiễn CloudOps và hoàn thiện các yêu cầu vận hành, bảo mật.

Bắt đầu chuyển kiến trúc logic thành các yêu cầu hạ tầng và triển khai.

### Công việc cần thực hiện trong tuần:

Đối chiếu yêu cầu dự án với nội dung học được từ sự kiện, nhận diện rủi ro vận hành cần kiểm soát rõ ràng và phác thảo các tài nguyên AWS cần cho workflow.

### Nhật ký công việc hằng ngày

| Ngày | Công việc | Ngày bắt đầu | Ngày hoàn thành | Tài liệu tham khảo |
|---|---|---|---|---|
| Ngày 1 (cần xác nhận) | Xem lại luồng incident và liệt kê các kiểm soát cần có để phản ứng an toàn, có thể theo dõi thay vì thay đổi production tự động. | 18/11/2026 | 20/11/2026 | [Proposal dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) |
| Ngày 2 (có hồ sơ ngày; xác nhận tham dự) | Tham dự AWS Student Community Day Vietnam 2026 (hồ sơ sự kiện ghi ngày 21/11) và ghi nhận nội dung liên quan đến CloudOps, reliability và xử lý incident. | 21/11/2026 | 21/11/2026 | [Hồ sơ sự kiện](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.1-AWS-Student-Community-Day-Vietnam-2026/_index.vi.md) |
| Ngày 3 (cần xác nhận) | Ánh xạ thiết kế sang Lambda, CloudWatch, EventBridge, IAM và tài nguyên vận hành liên quan; ghi lại câu hỏi cho thiết kế Terraform. | 22/11/2026 | 25/11/2026 | [Cấu hình Terraform](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform) |

### Kết quả Tuần 7:

**Kết quả dự kiến, cần xác nhận:** Yêu cầu hệ thống được định hướng theo vận hành an toàn, có thể truy vết, thay vì “tự chữa lành” mà không cần review. Hồ sơ sự kiện là một mốc học tập để liên hệ reliability với dự án; bản thân hồ sơ không chứng minh dự án đã triển khai các thực hành CloudOps rộng hơn được chia sẻ tại sự kiện.

### Tài liệu tham khảo

- [AWS Student Community Day Vietnam 2026 — hồ sơ sự kiện](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.1-AWS-Student-Community-Day-Vietnam-2026/_index.vi.md)
- [Proposal dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md)
- [Các file Terraform của dự án](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform)
- [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html)

[← Tuần 6](../1.6-week6/) · [Tuần 8 →](../1.8-week8/)
