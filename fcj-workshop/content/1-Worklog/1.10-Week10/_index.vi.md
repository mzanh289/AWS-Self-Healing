---
title: "Nhật ký công việc Tuần 10"
date: 2026-12-14
weight: 10
chapter: false
pre: " <b> 1.10. </b> "
---

# NHẬT KÝ TUẦN 10

**Kỳ báo cáo:** 12/12/2026 – 18/12/2026

*Đang diễn ra tính đến 14/12. Vui lòng xác nhận vai trò cá nhân trong dự án và việc tham dự sự kiện; các mục ngày 16, 18/12 hiện là kế hoạch.*

### Mục tiêu Tuần 10:

- Rà soát hồ sơ Terraform deployment và workflow live Bedrock-to-GitHub được ghi nhận.
- Hoàn thiện tài liệu Workshop, sự kiện CloudOps và cleanup evidence liên quan đến dự án.
- Dùng những ngày còn lại hoàn thiện hướng dẫn verification của Workshop và chuẩn bị bàn giao dự án rõ ràng.

### Công việc cần thực hiện trong tuần:

Đối chiếu lần chạy live được ghi nhận với các mốc offline, hoàn thiện hướng dẫn Workshop song ngữ và chuẩn bị walkthrough verification/cleanup. Công việc ngày 16, 18/12 hiện là kế hoạch.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Rà soát handover record về Terraform apply và workflow incident live.<br>  + Theo dõi Demo Lambda error qua CloudWatch Alarm, EventBridge, Orchestrator đến Bedrock.<br>  + Xem kết quả GitHub PR #2 được báo cáo và trạng thái cần human review; không ghi nhận PR đã merge. | 12/12/2026 | 12/12/2026 | [Handover deployment và evidence](https://github.com/mzanh289/AWS-Self-Healing/blob/main/evidence/HANDOVER-REPORT.md) · [Evidence live PR](https://github.com/mzanh289/AWS-Self-Healing/commit/51ab205) |
| Day 3 | - Rà soát hồ sơ Cloud Mastery x FCAJ: CloudOps và các trang Workshop.<br>  + Liên hệ chủ đề CloudOps với incident response theo event và human approval.<br>  + Xem ba chủ đề trong Blogs Posted; xác nhận riêng việc tham dự, tác giả và ngày đăng gốc. | 13/12/2026 | 13/12/2026 | [Sự kiện CloudOps](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.3-Cloud-Mastery-x-FCAJ-CloudOps/_index.vi.md) · [Blogs Posted](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/3-BlogsPosted/_index.vi.md) |
| Day 4 | - Rà soát cleanup record ngày 14/12.<br>  + Ghi nhận hồ sơ mô tả việc xóa 27 application resources và giữ lại S3 Terraform state bucket.<br>  + Phân biệt với lần live test trước đó; không mô tả stack như đang deployed hiện tại. | 14/12/2026 | 14/12/2026 | [Trang cleanup Workshop](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/5-Workshop/5.6-Cleanup/_index.vi.md) · [Cleanup evidence record](https://github.com/mzanh289/AWS-Self-Healing/commit/710747e) |
| Day 5 (dự kiến) | - Rà soát tính tương ứng EN/VI trong hướng dẫn setup và deployment.<br>  + Đối chiếu prerequisites, Terraform backend và secret handling với tài liệu dự án.<br>  + Đánh dấu các bước cần operator approval hoặc kết quả live. | 16/12/2026 | 16/12/2026 | [Workshop deployment guide](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/deployment.md) · [Workshop content map](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/content-map.vi-en.md) |
| Day 6 (dự kiến) | - Hoàn thiện checklist handover cho verification và cleanup.<br>  + Tách expected behavior, offline test evidence và AWS live evidence.<br>  + Ghi các giới hạn còn lại, không ngụ ý PR đã merge, service đã recover hoặc FCAJ đã phê duyệt. | 18/12/2026 | 18/12/2026 | [Post-deployment verification runbook](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/runbooks/aws-post-deployment-verification.md) · [Evidence checklist](https://github.com/mzanh289/AWS-Self-Healing/blob/main/workshop/evidence-checklist.md) |

### Kết quả Tuần 10:

- Handover report ghi nhận lần chạy qua Bedrock đã mở GitHub PR #2 để con người review; PR vẫn chưa merge.
- Hồ sơ dự án ghi nhận cleanup 27 application resources ngày 14/12 và giữ lại S3 state bucket, tạo thành ví dụ triển khai/cleanup cụ thể cho Workshop.
- Workshop tổng hợp hướng dẫn song ngữ về setup, deployment, testing và cleanup; việc FCAJ chính thức chấp nhận vẫn cần xác nhận.
- Blogs Posted có ba chủ đề kỹ thuật: ECS Fargate CI/CD, chẩn đoán EC2/ALB 502–504 và Bedrock AI Gateway. Cần xác nhận ngày đăng gốc và tác giả cá nhân.

[← Tuần 9](../1.9-week9/) · [Tuần 11 →](../1.11-week11/)
