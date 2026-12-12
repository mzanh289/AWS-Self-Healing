---
title: "Workshop"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# AWS Self-Healing Agent

#### Tổng quan

Trong bài workshop này, chúng ta triển khai một hệ thống Serverless hướng sự kiện trên AWS (`us-east-1`) nhằm tự động phát hiện và đề xuất bản vá khi hàm Lambda gặp lỗi cấu hình biến môi trường. Hệ thống sẽ thu thập log từ CloudWatch, đọc mã nguồn trong danh sách cho phép trên GitHub, kiểm duyệt bản vá theo quy tắc chặt chẽ và mở Pull Request chờ người quản trị phê duyệt.

Để đảm bảo an toàn vận hành, quy trình chỉ dừng lại ở bước tạo Pull Request vào nhánh `main` đã bật bảo vệ nhánh. Người quản trị luôn là người kiểm tra thay đổi và thực hiện merge thủ công.

{{% notice note %}}
Toàn bộ 27 tài nguyên AWS cùng S3 bucket lưu remote state đã được triển khai thực tế tại `us-east-1`. Do tài khoản AWS thực hành hiện có hạn mức `On-demand` của Amazon Bedrock Nova Lite bằng `0.0` (`AWS Support Case 179701500300797`), hạng mục gọi Bedrock trực tiếp (`M-14`) được ghi nhận ở trạng thái bị chặn bởi hạn mức tài khoản. Để tiếp tục kiểm chứng luồng xử lý thực tế từ AWS tới GitHub (`M-17`), nhóm đã tạm thời sử dụng chế độ `MODEL_MODE=mock` được tích hợp sẵn trong mã nguồn, xác nhận Pull Request #1 được tạo thành công trên GitHub, sau đó khôi phục `MODEL_MODE` về `bedrock`.
{{% /notice %}}

#### Nội dung

1. [Tổng quan Workshop](5.1-workshop-overview/)
2. [Các bước chuẩn bị](5.2-prerequisites/)
3. [Terraform State & Triển khai AWS](5.3-state-and-deploy/)
4. [Kiểm thử & Bằng chứng](5.4-verification-and-testing/)
5. [Xử lý sự cố & Giới hạn an toàn](5.5-recovery-and-guardrails/)
6. [Chi phí & Dọn dẹp tài nguyên](5.6-cleanup/)
