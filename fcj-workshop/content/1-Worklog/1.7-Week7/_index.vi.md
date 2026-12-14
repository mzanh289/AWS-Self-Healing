---
title: "Nhật ký công việc Tuần 7"
date: 2026-12-14
weight: 7
chapter: false
pre: " <b> 1.7. </b> "
---

# NHẬT KÝ TUẦN 7

**Kỳ báo cáo:** 18/11/2026 – 25/11/2026

*Bản nháp hồi cứu: vui lòng xác nhận công việc dự án và, nếu đưa vào, việc tham dự sự kiện ngày 21/11.*

### Mục tiêu Tuần 7:

- Hoàn thiện yêu cầu CloudOps theo hướng phản ứng incident an toàn, có thể quan sát.
- Ánh xạ hành vi ứng dụng sang tài nguyên AWS cần thiết cho deployment và vận hành.
- Liên hệ nội dung học tập từ hoạt động cộng đồng AWS với góc nhìn reliability của dự án.

### Công việc cần thực hiện trong tuần:

Đối chiếu workflow với yêu cầu vận hành và bảo mật, sau đó chuyển thiết kế thành kế hoạch hạ tầng AWS ban đầu.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Rà soát các giai đoạn incident end-to-end và xác định điểm có thể lỗi khi vận hành.<br>  + Kiểm tra event filtering, xử lý trùng lặp, retries và failure destinations.<br>  + Liệt kê kết quả cần structured logs hoặc alarms. | 18/11/2026 | 18/11/2026 | [Kiến trúc dự án](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/2-Proposal/_index.vi.md) · [Operations configuration](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/operations.tf) |
| Day 3 | - Ánh xạ runtime action với AWS permission và resource cần dùng.<br>  + Tách execution role của Demo Lambda và Orchestrator.<br>  + Xác định quyền cho CloudWatch Logs, SSM, Bedrock, GitHub và coordination. | 20/11/2026 | 20/11/2026 | [Terraform IAM configuration](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/iam.tf) · [IAM policy guidance](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies.html) |
| Day 4 | - Tham dự AWS Student Community Day Vietnam 2026 và ghi chú nội dung reliability/CloudOps liên quan đến dự án.<br>  + Liên hệ monitoring và recovery với incident workflow.<br>  + **Cần xác nhận việc tham dự và nội dung ghi nhận cá nhân.** | 21/11/2026 | 21/11/2026 | [Hồ sơ sự kiện](https://github.com/mzanh289/AWS-Self-Healing/blob/main/fcj-workshop/content/4-EventParticipated/4.1-AWS-Student-Community-Day-Vietnam-2026/_index.vi.md) |
| Day 5 | - Thiết kế coordination và failure handling cho event lặp hoặc đến trễ.<br>  + Xem xét DynamoDB incident lease và idempotency marker.<br>  + Tách EventBridge delivery failure khỏi Lambda asynchronous failure. | 24/11/2026 | 24/11/2026 | [Coordination module](https://github.com/mzanh289/AWS-Self-Healing/blob/main/lambda/orchestrator/coordination.py) · [EventBridge Terraform](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/eventbridge.tf) |
| Day 6 | - Tổng hợp resource map cho giai đoạn hạ tầng tiếp theo.<br>  + Bao gồm Lambda, CloudWatch, EventBridge, IAM, DynamoDB và SQS failure queues.<br>  + Ghi các quyết định bảo mật/reliability cần thể hiện trong Terraform. | 25/11/2026 | 25/11/2026 | [Terraform project files](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform) · [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html) |

### Kết quả Tuần 7:

- Liên hệ xử lý incident ở application level với IAM và failure controls ở infrastructure level.
- Mở rộng kiến trúc để tính đến retries, incident trùng lặp, leases và các failure queues riêng.
- Ghi nhận chủ đề học tập CloudOps có liên quan; cần xác nhận việc tham dự sự kiện và ghi chú cá nhân.

[← Tuần 6](../1.6-week6/) · [Tuần 8 →](../1.8-week8/)
