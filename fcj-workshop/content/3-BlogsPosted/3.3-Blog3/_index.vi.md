---
title: "Blog 3"
date: 2026-12-12
weight: 3
chapter: false
pre: " <b> 3.3. </b> "
---

# AI Gateway và cơ chế Fallback với Amazon Bedrock — Kiểm soát Token, giảm Throttling

- **Cộng đồng đăng tải:** [AWS Study Group](https://www.facebook.com/groups/awsstudygroupfcj)
- **Tác giả (Tài khoản Facebook):** Nguyễn Huỳnh Tự
- **Liên kết bài đăng Facebook:** [Xem bài viết gốc trên AWS Study Group](https://www.facebook.com/share/p/1J6CsTP9JP/)

---

### Tổng quan
Gọi trực tiếp Amazon Bedrock từ từng dịch vụ backend phù hợp ở giai đoạn thử nghiệm, nhưng khi mở rộng ra nhiều ứng dụng và người dùng sẽ nhanh chóng phát sinh các vấn đề như vượt quota, lỗi `ThrottlingException`, phân tán logic retry, khó kiểm soát chi phí token và phụ thuộc hoàn toàn vào một nhà cung cấp. Giải pháp phù hợp là đặt một lớp **AI Gateway** (triển khai trên Amazon ECS hoặc Amazon EC2) làm điểm trung gian kiểm soát lưu lượng, ngân sách token, định tuyến tới Amazon Bedrock và chuyển tuyến dự phòng khi tuyến chính gặp sự cố.

![Kiến trúc tham chiếu AI Gateway với cơ chế Amazon Bedrock Fallback](/images/3-blogs/blog3-ai-gateway-bedrock.png)

---

### Vì sao nên tập trung qua lớp AI Gateway?

1. **Tập trung hóa logic tích hợp:** Gom toàn bộ cơ chế xác thực, retry, timeout, rate limiting, định tuyến model và ghi log kiểm toán vào một API thống nhất, giúp thay đổi model hoặc nhà cung cấp mà không phải sửa đồng loạt các ứng dụng client.
2. **Chủ động kiểm soát Throttling và Service Quota:** Giảm rủi ro `ThrottlingException` nhờ rate limiting theo user/ứng dụng, giới hạn request đồng thời, hàng đợi điều tiết, retry với exponential backoff, giới hạn token đầu vào/đầu ra và từ chối khi vượt ngân sách.
3. **Quản trị chi phí theo token:** Theo dõi chi tiết số token đầu vào, token đầu ra, model sử dụng và hạn mức ngày/tháng theo từng phòng ban hoặc ứng dụng — phân luồng tác vụ đơn giản sang model tiết kiệm và chỉ dùng model cao cấp cho tác vụ phức tạp.

---

### Cơ chế Fallback và Circuit Breaker
- **Luồng xử lý Fallback có kiểm soát:**
  1. Ứng dụng gửi yêu cầu tới AI Gateway.
  2. Gateway xác thực và kiểm tra hạn mức quota/token.
  3. Gateway chuyển yêu cầu đến tuyến chính **Amazon Bedrock**.
  4. Khi phát sinh lỗi tạm thời có thể phục hồi (timeout, lỗi mạng, throttling kéo dài), Gateway thực hiện retry có giới hạn rồi chuyển sang nhà cung cấp AI dự phòng và chuẩn hóa định dạng phản hồi qua lớp adapter.
  5. Các lỗi không nên fallback (sai định dạng request, model không tồn tại, thiếu quyền truy cập) được xử lý và phản hồi trực tiếp.
- **Trạng thái Circuit Breaker:** Chuyển đổi linh hoạt giữa **Closed** (định tuyến Bedrock bình thường), **Open** (tạm chuyển sang provider dự phòng khi tuyến chính lỗi kéo dài nhằm tránh retry storm) và **Half-Open** (thử nghiệm lượng nhỏ request để kiểm tra tuyến chính đã phục hồi chưa).

---

### Bảo mật và Khả năng quan sát
- **Cô lập thông tin xác thực:**
  - Tuyến chính không dùng khóa tĩnh: `Gateway → IAM Role → Amazon Bedrock`.
  - API key của provider dự phòng được lưu tập trung trong **AWS Secrets Manager** (không đặt trong mã nguồn hay Docker image): `Gateway → Secrets Manager → API Key → Provider dự phòng`.
- **Giám sát tập trung với Amazon CloudWatch:** Ghi nhận đầy đủ request ID, provider/model sử dụng, số token đầu vào/đầu ra, độ trễ trung bình và p95, tỷ lệ throttling, tỷ lệ kích hoạt fallback, số lần retry và số request bị từ chối do vượt quota.

---

### Khi nào nên áp dụng AI Gateway?
AI Gateway phát huy hiệu quả cao khi nhiều ứng dụng dùng chung hạ tầng AI, doanh nghiệp cần quản trị ngân sách token tập trung, yêu cầu khả năng chịu lỗi đa nhà cung cấp và cần audit log đầy đủ. Với các ứng dụng nhỏ có lưu lượng thấp, gọi trực tiếp Amazon Bedrock vẫn đơn giản hơn cho đến khi phát sinh yêu cầu mở rộng và quản trị chặt chẽ.

---

### Tài liệu tham khảo
- [AWS — Quotas for Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html)
- [AWS — How Amazon Bedrock Counts Tokens](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas-token-burndown.html)
- [AWS — Optimize Your Applications for Scale and Reliability on Amazon Bedrock](https://aws.amazon.com/vi/blogs/machine-learning/optimize-your-applications-for-scale-and-reliability-on-amazon-bedrock/)
- [AWS — Improve Operational Visibility for Inference Workloads on Amazon Bedrock](https://aws.amazon.com/vi/blogs/machine-learning/improve-operational-visibility-for-inference-workloads-on-amazon-bedrock-with-new-cloudwatch-metrics-for-ttft-and-estimated-quota-consumption/)
- [AWS — AWS Secrets Manager User Guide](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [AWS — Amazon CloudWatch User Guide](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html)
