---
title: "Terraform State & Triển khai AWS"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 5.3. </b> "
---

Mục này hướng dẫn khởi tạo S3 remote state backend và triển khai toàn bộ 27 tài nguyên AWS Serverless tại khu vực `us-east-1` bằng Terraform.

#### Nội dung chính
1. **[5.3.1. Khởi tạo S3 Remote State](5.3.1-bootstrap-state/)** — Chuẩn bị các tệp biến `.tfvars` cục bộ, tạo S3 bucket lưu state có mã hóa (6 tài nguyên) và kết nối S3 backend với khóa gốc `use_lockfile=true`.
2. **[5.3.2. Kiểm duyệt Plan & Triển khai 27 tài nguyên AWS](5.3.2-deploy-stack/)** — Tạo và rà soát tệp kế hoạch thực thi Terraform, triển khai đủ 27 tài nguyên Serverless, xác nhận email SNS và kiểm tra Lambda, IAM Role trên AWS Console.
