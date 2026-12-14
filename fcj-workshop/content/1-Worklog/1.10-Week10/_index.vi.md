---
title: "Nhật ký công việc Tuần 10"
date: 2026-12-14
weight: 10
chapter: false
pre: " <b> 1.10. </b> "
---

**Kỳ báo cáo:** 12/12/2026 – 18/12/2026

### Mục tiêu Tuần 10:

- Rà soát Workshop dựa trên Python workflow và Terraform configuration đã có trong dự án.
- Chuẩn bị báo cáo kỹ thuật và sắp xếp liên kết đến evidence offline và live trong lịch sử.
- Hoàn thiện lượt review tài liệu cuối và chuẩn bị nộp Workshop trước ngày 20/12.

### Công việc cần thực hiện trong tuần:

Rà soát Workshop và hồ sơ dự án, kiểm tra báo cáo kỹ thuật cùng các liên kết evidence, sau đó hoàn thành việc chuẩn bị nộp và ghi chú bàn giao cuối.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Rà soát handover report về lần Terraform deployment và incident workflow được ghi nhận.<br>  + Theo dõi Demo Lambda error qua CloudWatch Alarm, EventBridge, Orchestrator và Bedrock.<br>  + Kiểm tra kết quả GitHub PR #2 và bước human review; báo cáo không ghi nhận PR đã được merge. | 12/12/2026 | 12/12/2026 | [Báo cáo deployment và evidence handover](https://github.com/mzanh289/AWS-Self-Healing/blob/main/evidence/HANDOVER-REPORT.md) · [Evidence PR live](https://github.com/mzanh289/AWS-Self-Healing/commit/51ab205) |
| Day 3 | - Rà soát hồ sơ sự kiện Cloud Mastery x FCAJ: CloudOps và nội dung Workshop.<br>  + Liên hệ chủ đề CloudOps với incident response hướng sự kiện và human approval.<br>  + Đối chiếu việc tham gia và thông tin authorship cá nhân với hồ sơ gốc trước khi chốt nội dung. | 13/12/2026 | 13/12/2026 | [Sự kiện CloudOps](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.3-Cloud-Mastery-x-FCAJ-CloudOps/_index.md) · [Blogs Posted](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/3-BlogsPosted/_index.md) |
| Day 4 | - Rà soát hồ sơ cleanup ngày 14/12.<br>  + Ghi nhận tài liệu mô tả việc xóa 27 application resources và giữ lại S3 Terraform state bucket.<br>  + Tách hồ sơ cleanup khỏi lần chạy live trước đó; không mô tả stack là đang được deploy hiện tại. | 14/12/2026 | 14/12/2026 | [Trang cleanup Workshop](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/5-Workshop/5.6-Cleanup/_index.md) · [Evidence cleanup](https://github.com/mzanh289/AWS-Self-Healing/commit/710747e) |
| Day 5 | - Đối chiếu hướng dẫn deployment Workshop tiếng Anh và tiếng Việt.<br>  + Kiểm tra prerequisites, bước Terraform backend và hướng dẫn secret handling với tài liệu dự án.<br>  + Đánh dấu hướng dẫn cần operator được cấp quyền hoặc cần xác minh live mới. | 16/12/2026 | 16/12/2026 | [Hướng dẫn deployment Workshop](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/deployment.md) · [Bản đồ nội dung Workshop](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/content-map.vi-en.md) |
| Day 6 | - Rà soát báo cáo kỹ thuật và chuẩn bị bộ tài liệu bàn giao Workshop cuối.<br>  + Tách expected behavior, offline test evidence và lần chạy AWS lịch sử trong phần tổng kết.<br>  + Kiểm tra submission checklist và cập nhật trạng thái nộp thực tế khi có thông tin. | 18/12/2026 | 18/12/2026 | [Post-deployment verification runbook](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/runbooks/aws-post-deployment-verification.md) · [Evidence checklist](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/evidence-checklist.md) |

### Kết quả Tuần 10:

- Handover report ghi nhận lần chạy Bedrock workflow trong lịch sử đã mở GitHub PR #2 để human review; PR chưa được ghi nhận là đã merge.
- Trang cleanup ghi nhận đã xóa 27 application resources ngày 14/12 và giữ lại S3 Terraform state bucket.
- Lượt rà soát cuối sẽ tổng hợp hướng dẫn setup, deployment, testing và cleanup song ngữ; trạng thái nộp và chấp thuận Workshop cần được xác nhận.

[← Tuần 9](../1.9-week9/) · [Tuần 11 →](../1.11-week11/)
