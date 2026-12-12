---
title: "Bản đề xuất"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 2. </b> "
---

# Bản đề xuất dự án — AWS Self-Healing Agent

### 1. Đặt vấn đề
Lỗi cấu hình biến môi trường trên cloud thường gây gián đoạn Lambda và tốn nhiều công sức đọc log thủ công. Tuy nhiên, để AI tự động sửa thẳng vào production lại quá rủi ro — đội ngũ vận hành cần một quy trình **tự động đề xuất bản vá có kiểm soát và bắt buộc con người duyệt**.

### 2. Giải pháp đề xuất
Xây dựng hệ thống Serverless hướng sự kiện trên AWS (`Demo Lambda` → `CloudWatch Alarm` → `EventBridge` → `Orchestrator Lambda` → `DynamoDB` + `SSM SecureString` + `Amazon Bedrock` → `GitHub PR`), quản lý toàn bộ bằng Terraform kết hợp S3 remote state và native lockfile.

### 3. Sản phẩm bàn giao chính
- 27 tài nguyên AWS Serverless và S3 bucket lưu Terraform state.
- 225 bài test tự động (`pytest`).
- Bộ kiểm duyệt bản vá nghiêm ngặt + khóa bảo vệ nhánh `main` trên GitHub (`Review required`, không tự merge).
- Website Workshop song ngữ chuẩn FCJ tự động triển khai qua GitHub Actions lên GitHub Pages.
