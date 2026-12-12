---
title: "Các bài blogs đã đăng"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 3. </b> "
---

Mục này tổng hợp 03 bài viết kỹ thuật mà nhóm đã đăng tải trên cộng đồng [AWS Study Group](https://www.facebook.com/groups/awsstudygroupfcj), tập trung vào bảo mật CI/CD trên ECS Fargate, quy trình chẩn đoán sự cố EC2/ALB 502–504 và thiết kế AI Gateway kết hợp cơ chế Fallback cho Amazon Bedrock.

### [Blog 1 — Pipeline CI/CD không lưu Secret trên ECS Fargate: Blue-Green Deployment và Auto-Rollback](3.1-Blog1/)
Trình bày cách kết hợp GitHub Actions OIDC, Amazon ECR, Amazon ECS Fargate, AWS CodeDeploy, AWS Secrets Manager và CloudWatch Alarm để xây dựng pipeline CI/CD production không dùng Access Key dài hạn và tự động rollback khi phát sinh lỗi sau triển khai.

### [Blog 2 — Chẩn đoán EC2 vẫn chạy nhưng ứng dụng sập: Phân biệt lỗi 502 và 504](3.2-Blog2/)
Cung cấp quy trình khoanh vùng sự cố theo hướng từ ngoài vào trong (`User → ALB → Target Group → SG/NACL → OS → Web Server → Application → Dependency`) giúp phân biệt nguyên nhân HTTP 502 Bad Gateway và HTTP 504 Gateway Timeout mà không cần khởi động lại EC2 theo cảm tính.

### [Blog 3 — AI Gateway và cơ chế Fallback với Amazon Bedrock: Kiểm soát Token, giảm Throttling](3.3-Blog3/)
Phân tích vai trò của lớp AI Gateway nằm giữa ứng dụng và Amazon Bedrock trong việc kiểm soát lưu lượng, ngân sách token, cơ chế circuit breaker chuyển sang provider dự phòng, bảo vệ API key bằng AWS Secrets Manager và giám sát tập trung qua CloudWatch.
