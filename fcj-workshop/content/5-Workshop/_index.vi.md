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

{{% notice tip %}}
Toàn bộ 27 tài nguyên AWS cùng S3 bucket lưu remote state đã được triển khai thực tế tại `us-east-1` và kiểm chứng đầu-cuối hoàn toàn ở chế độ **`MODEL_MODE = "bedrock"`** (`amazon.nova-lite-v1:0`). Khi kích hoạt `Demo Lambda`, chuỗi CloudWatch Alarm → EventBridge → `Orchestrator Lambda` hoàn tất trọn vẹn 8 giai đoạn trong **11,5 giây** không phát sinh retry và tự động mở **GitHub Pull Request #2** (`Review required`, chưa merge).
{{% /notice %}}

#### Nội dung

1. [Tổng quan Workshop](5.1-workshop-overview/)
2. [Các bước chuẩn bị](5.2-prerequisites/)
3. [Terraform State & Triển khai AWS](5.3-state-and-deploy/)
4. [Kiểm thử & Bằng chứng](5.4-verification-and-testing/)
5. [Xử lý sự cố & Giới hạn an toàn](5.5-recovery-and-guardrails/)
6. [Chi phí & Dọn dẹp tài nguyên](5.6-cleanup/)
