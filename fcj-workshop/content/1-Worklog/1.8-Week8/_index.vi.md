---
title: "Nhật ký công việc Tuần 8"
date: 2026-12-14
weight: 8
chapter: false
pre: " <b> 1.8. </b> "
---

# NHẬT KÝ TUẦN 8

**Kỳ báo cáo:** 26/11/2026 – 03/12/2026

*Bản nháp hồi cứu: vui lòng xác nhận hoạt động và ngày dự kiến có đúng với trải nghiệm của bạn trước khi nộp.*

### Mục tiêu Tuần 8:

- Lập kế hoạch Terraform cho Lambda, IAM, monitoring, event routing và dịch vụ hỗ trợ.
- Tìm hiểu cách bootstrap và bảo vệ remote-state backend trước application deployment.
- Chuẩn bị bước kiểm tra cấu hình/deployment an toàn trước AWS apply.

### Công việc cần thực hiện trong tuần:

Tổ chức Terraform configuration, lập bản đồ phụ thuộc giữa các resource và ghi lại điều kiện state, validation, deployment.

### Nhật ký công việc hằng ngày

| Day | Task | Start Date | Completion Date | Reference Material |
|---|---|---|---|---|
| Day 2 | - Rà soát provider/version constraints, variables, locals và outputs.<br>  + Xác định project name, Region, Lambda settings và model mode có thể cấu hình.<br>  + Giữ giá trị riêng của account ngoài module có thể tái sử dụng. | 26/11/2026 | 26/11/2026 | [Terraform root](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform) · [Terraform variables](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/variables.tf) |
| Day 3 | - Lập bản đồ Terraform resources và dependencies của hệ thống serverless.<br>  + Rà soát Demo/Orchestrator Lambda, CloudWatch alarm và EventBridge target.<br>  + Kiểm tra IAM roles, DynamoDB coordination, SQS queues và SNS operations. | 28/11/2026 | 28/11/2026 | [Lambda resources](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/orchestrator_lambda.tf) · [CloudWatch resources](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/cloudwatch.tf) · [EventBridge resources](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/eventbridge.tf) |
| Day 4 | - Đối chiếu IAM policies với runtime API calls.<br>  + Giới hạn quyền cho logs, SSM parameter, Bedrock và coordination.<br>  + Giữ execution role của Demo và Orchestrator tách biệt. | 30/11/2026 | 30/11/2026 | [Terraform IAM](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/iam.tf) · [IAM best practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html) |
| Day 5 | - Lập kế hoạch bootstrap Terraform state và remote backend.<br>  + Xem xét S3 state protection, versioning, encryption và native lockfile.<br>  + Tách bootstrap khỏi application stack và ghi rõ bước cần phê duyệt. | 02/12/2026 | 02/12/2026 | [State backend plan](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/planning/terraform-state-backend.md) · [S3 backend docs](https://developer.hashicorp.com/terraform/language/backend/s3) |
| Day 6 | - Chuẩn bị offline configuration và packaging checks trước deployment.<br>  + Rà soát Terraform formatting/validation và Lambda package contents.<br>  + Phân biệt các bước này với việc tạo hoặc xác minh AWS resources live. | 03/12/2026 | 03/12/2026 | [Offline finalization report](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/reports/offline-finalization-report.md) · [Terraform validate](https://developer.hashicorp.com/terraform/cli/commands/validate) |

### Kết quả Tuần 8:

- Tổ chức AWS resources thành serverless stack được quản lý bằng Terraform.
- Xác định phương án bootstrap và bảo vệ state riêng.
- Chuẩn bị chuyển từ thiết kế hạ tầng sang tích hợp và xác minh offline trong giai đoạn tiếp theo.

[← Tuần 7](../1.7-week7/) · [Tuần 9 →](../1.9-week9/)
