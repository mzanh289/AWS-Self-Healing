---
title: "Kiểm thử & Bằng chứng"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

Mục này xác minh toàn bộ luồng xử lý sự cố Serverless thực tế trên AWS — từ kích hoạt lỗi `KeyError` trên `Demo Lambda`, chuyển trạng thái CloudWatch Alarm, định tuyến EventBridge, cô lập SQS DLQ đến gọi **Amazon Bedrock (`amazon.nova-lite-v1:0`)** và tự động mở **GitHub Pull Request #2**.

#### Nội dung chính
1. **[5.4.1. Kích hoạt sự cố & Giám sát hạ tầng](5.4.1-trigger-and-observability/)** — Thực thi `Demo Lambda`, xác minh CloudWatch Alarm chuyển sang `ALARM`, kiểm tra EventBridge rule, CloudWatch Log Groups và 2 hàng đợi SQS tách biệt.
2. **[5.4.2. Amazon Bedrock thực tế & GitHub PR #2](5.4.2-bedrock-and-pr/)** — Kiểm tra nhật ký `MODEL_MODE = "bedrock"` trên CloudWatch, xác minh PR #2 (`Review required`) kèm bản vá `+1 -1` trên GitHub và bảng tổng hợp kết quả kiểm thử.
