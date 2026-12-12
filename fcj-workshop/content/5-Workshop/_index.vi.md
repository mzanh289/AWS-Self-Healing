---
title: "Workshop"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# AWS Self-Healing Agent — Tự động đề xuất vá lỗi sự cố hướng sự kiện

#### Tổng quan

Trong vận hành hệ thống đám mây, chỉ một lỗi gõ nhầm tên biến môi trường cũng có thể gây gián đoạn dịch vụ và tốn thời gian kiểm tra log thủ công. **AWS Self-Healing** minh họa một quy trình Serverless an toàn, phân quyền tối thiểu trên AWS (`us-east-1`):

- Phát hiện lỗi có kiểm soát `KeyError: 'REQUIRED_BUCKET'` ở hàm Demo Lambda qua CloudWatch Alarm và EventBridge.
- Điều phối xử lý sự cố bằng khóa có điều kiện trên DynamoDB (`lease`) và cờ bền vững `pr_create_pending`.
- Thu thập log CloudWatch có giới hạn cùng danh sách tệp GitHub được phép đọc, lọc bỏ chuỗi bí mật, và kiểm duyệt bản vá nghiêm ngặt trước khi ghi lên GitHub.
- Tạo nhánh mới, commit và mở **Pull Request bắt buộc có người duyệt** (không tự merge, không tự `terraform apply`).
- Bảo vệ độ tin cậy bằng 2 hàng đợi lỗi SQS tách biệt (EventBridge DLQ và Lambda Async Failure Destination), 8 CloudWatch Alarms, email cảnh báo SNS đã xác nhận và AWS Budget hàng tháng.

{{% notice info %}}
**Ranh giới kiểm chứng trung thực:** Toàn bộ 27 tài nguyên AWS + xô S3 remote state đã được triển khai thật trên `us-east-1`. Do tài khoản AWS lab bị giới hạn hạn mức `On-demand` của Amazon Bedrock bằng `0.0` (`AWS Support Case 179701500300797`), hạng mục `M-14` (gọi Bedrock thật) được ghi nhận là `BLOCKED (AWS Quota = 0.0)`, còn luồng chạy thật từ AWS → mở Pull Request trên GitHub (`M-17`) đã được kiểm chứng sống bằng chế độ `MODEL_MODE=mock` có sẵn trong mã nguồn và đã khôi phục về `MODEL_MODE=bedrock` ngay sau khi test.
{{% /notice %}}

#### Nội dung Workshop

1. [Tổng quan & Kiến trúc hệ thống](5.1-workshop-overview/)
2. [Điều kiện tiên quyết, GitHub & Quản lý bí mật](5.2-prerequisites/)
3. [Terraform Remote State & Triển khai lên AWS](5.3-state-and-deploy/)
4. [Kiểm thử thực tế & Bằng chứng vận hành](5.4-verification-and-testing/)
5. [Khôi phục sự cố & Hàng rào an toàn](5.5-recovery-and-guardrails/)
6. [Quản lý chi phí & Dọn dẹp tài nguyên an toàn](5.6-cleanup/)
