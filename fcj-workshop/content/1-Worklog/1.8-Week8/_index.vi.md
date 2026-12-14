---
title: "Nhật ký công việc Tuần 8"
date: 2026-12-14
weight: 8
chapter: false
pre: " <b> 1.8. </b> "
---

# NHẬT KÝ TUẦN 8

**Kỳ báo cáo:** 26/11/2026 – 03/12/2026

> ⚠️ **Note: Bản nháp hồi cứu — vui lòng xác nhận trước khi nộp.** Hoạt động và ngày cụ thể dưới đây là phương án tái dựng từ phạm vi dự án và các tài liệu hiện có, không phải nhật ký hằng ngày được lập tại thời điểm thực hiện. Vui lòng xác nhận bạn đã trực tiếp thực hiện trong kỳ này và điều chỉnh ngày nếu cần.

### Mục tiêu Tuần 8:

Xây dựng kế hoạch Infrastructure as Code cho workflow serverless, gồm quyền, giám sát, định tuyến sự kiện và các biện pháp vận hành an toàn.

Hiểu sự khác nhau giữa chuẩn bị Terraform backend và thực sự bật hoặc apply backend đó.

### Công việc cần thực hiện trong tuần:

Xem bố cục tài nguyên Terraform, rà soát thiết kế least-privilege role và nhu cầu cảnh báo, đồng thời ghi lại phương án bootstrap/state an toàn trước mọi hoạt động triển khai.

### Nhật ký công việc hằng ngày

| Ngày | Công việc | Ngày bắt đầu | Ngày hoàn thành | Tài liệu tham khảo |
|---|---|---|---|---|
| Ngày 1 (cần xác nhận) | Xem các biến Terraform, provider/version và module tài nguyên cho hai Lambda function. | 26/11/2026 | 28/11/2026 | [Terraform root](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform) |
| Ngày 2 (cần xác nhận) | Theo dõi IAM permissions và cấu hình CloudWatch/EventBridge; xác định dịch vụ nào cần alarm hoặc xử lý lỗi riêng. | 29/11/2026 | 01/12/2026 | [Cấu hình IAM](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/iam.tf) · [Cấu hình EventBridge](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/eventbridge.tf) |
| Ngày 3 (cần xác nhận) | Tìm hiểu bootstrap remote state, state locking và deployment gate; phân biệt review cấu hình với lệnh Terraform apply thực tế. | 02/12/2026 | 03/12/2026 | [Kế hoạch Terraform state](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/planning/terraform-state-backend.md) |

### Kết quả Tuần 8:

**Kết quả dự kiến, cần xác nhận:** Kế hoạch hạ tầng của dự án bao gồm Lambda, IAM, CloudWatch, EventBridge và các tài nguyên vận hành hỗ trợ. Quy trình bootstrap/state riêng làm rõ ranh giới triển khai; tài liệu hiện tại cũng phân biệt kiểm tra cấu hình offline với việc tạo tài nguyên AWS.

### Tài liệu tham khảo

- [Cấu hình Terraform dự án](https://github.com/mzanh289/AWS-Self-Healing/tree/main/terraform)
- [IAM roles và policies trong Terraform](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/iam.tf)
- [EventBridge rules trong Terraform](https://github.com/mzanh289/AWS-Self-Healing/blob/main/terraform/eventbridge.tf)
- [Kế hoạch Terraform backend và state](https://github.com/mzanh289/AWS-Self-Healing/blob/main/docs/planning/terraform-state-backend.md)
- [Tài liệu Terraform state](https://developer.hashicorp.com/terraform/language/state)

[← Tuần 7](../1.7-week7/) · [Tuần 9 →](../1.9-week9/)
