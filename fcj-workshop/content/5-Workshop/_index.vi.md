---
title: "Workshop"
date: 2026-12-12
weight: 5
chapter: false
pre: " <b> 5. </b> "
---

# AWS Self-Healing Agent

#### Tổng quan

Trong bài workshop này, chúng ta sẽ triển khai một hệ thống tự phát hiện và đề xuất vá lỗi Serverless trên AWS (`us-east-1`). Khi hàm Lambda mẫu gặp lỗi do gõ nhầm biến môi trường, hệ thống tự thu thập log từ CloudWatch cùng mã nguồn từ GitHub, kiểm tra tính hợp lệ của bản vá rồi tự động mở Pull Request để người duyệt.

Để đảm bảo an toàn, hệ thống chỉ dừng ở bước mở Pull Request vào nhánh `main` đã khóa bảo vệ. Người quản trị vẫn là người kiểm tra bản sửa và tự bấm merge.

{{% notice note %}}
Toàn bộ 27 tài nguyên AWS cùng xô S3 lưu remote state đã được triển khai thật tại `us-east-1`. Do tài khoản AWS lab đang bị giới hạn quota `On-demand` của Amazon Bedrock Nova Lite bằng `0.0` (`AWS Support Case 179701500300797`), phần gọi Bedrock thật (`M-14`) được ghi nhận là đang bị chặn bởi hạn mức tài khoản. Để kiểm tra nốt luồng chạy thật từ AWS sang GitHub (`M-17`), chúng tôi đã bật tạm chế độ `MODEL_MODE=mock` có sẵn trong code, xác nhận PR #1 được mở thành công trên GitHub rồi trả `MODEL_MODE` về lại `bedrock`.
{{% /notice %}}

#### Nội dung

1. [Tổng quan Workshop](5.1-workshop-overview/)
2. [Các bước chuẩn bị](5.2-prerequisites/)
3. [Terraform State & Triển khai AWS](5.3-state-and-deploy/)
4. [Kiểm thử & Bằng chứng](5.4-verification-and-testing/)
5. [Xử lý sự cố & Giới hạn an toàn](5.5-recovery-and-guardrails/)
6. [Chi phí & Dọn dẹp tài nguyên](5.6-cleanup/)
