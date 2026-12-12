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
Khi tích hợp AI vào ứng dụng, cách đơn giản nhất là để backend gọi trực tiếp Amazon Bedrock. Tuy nhiên, khi hệ thống có nhiều người dùng hoặc nhiều ứng dụng cùng truy cập model, cách triển khai này có thể phát sinh nhiều vấn đề như vượt quota, bị throttling, khó kiểm soát token, khó theo dõi chi phí và phụ thuộc hoàn toàn vào một nhà cung cấp.

Một hướng tiếp cận phù hợp hơn là xây dựng lớp **AI Gateway** nằm giữa ứng dụng và các dịch vụ AI. Gateway có thể được triển khai trên **Amazon ECS** hoặc **Amazon EC2**, đóng vai trò tiếp nhận request, kiểm tra chính sách, giới hạn lưu lượng, định tuyến request đến Amazon Bedrock và chuyển sang nhà cung cấp AI khác khi tuyến chính gặp sự cố.

![Kiến trúc tham chiếu AI Gateway với cơ chế Amazon Bedrock Fallback](/images/3-blogs/blog3-ai-gateway-bedrock.png)

---

### Vì sao không nên gọi trực tiếp Amazon Bedrock?

#### 1. Phân tán logic tích hợp
- Nếu mỗi ứng dụng tự gọi Bedrock, từng hệ thống sẽ phải tự xử lý các vấn đề như xác thực, retry, timeout, rate limiting, chọn model và ghi log.
- Khi muốn thay đổi model hoặc chuyển sang nhà cung cấp khác, doanh nghiệp phải sửa nhiều ứng dụng cùng lúc.
- **AI Gateway** giúp tập trung toàn bộ các logic này vào một lớp duy nhất. Ứng dụng chỉ cần gọi một API thống nhất mà không cần biết request phía sau được xử lý bởi Bedrock hay một provider dự phòng khác.

#### 2. Kiểm soát Throttling và Service Quota
- Amazon Bedrock có các quota liên quan đến số request, số token mỗi phút và mức sử dụng của từng model. Khi lưu lượng tăng đột biến hoặc nhiều ứng dụng cùng gửi request, Bedrock có thể trả về lỗi `ThrottlingException`.
- Gateway giảm nguy cơ này bằng cách áp dụng:
  - Rate limiting theo user hoặc ứng dụng.
  - Giới hạn số request đồng thời.
  - Hàng đợi khi lưu lượng tăng cao.
  - Retry với exponential backoff.
  - Giới hạn token đầu vào và đầu ra.
  - Từ chối request khi đã vượt ngân sách.
- Thay vì để Bedrock từ chối request một cách bị động, Gateway giúp doanh nghiệp chủ động điều tiết lưu lượng trước khi request đến model.

#### 3. Kiểm soát chi phí token
- Trong hệ thống AI, số lượng request không phản ánh chính xác chi phí. Một request có prompt ngắn và một request chứa lịch sử hội thoại dài có thể tiêu thụ lượng token chênh lệch rất lớn.
- Gateway có thể theo dõi:
  - Số token đầu vào và số token đầu ra.
  - Model được sử dụng.
  - User hoặc ứng dụng tạo request.
  - Tổng ngân sách token theo ngày hoặc tháng.
- Ví dụ chính sách phân tầng theo nhu cầu:
  - Ứng dụng thử nghiệm: giới hạn token thấp.
  - Ứng dụng production: quota riêng.
  - Tác vụ đơn giản: dùng model tiết kiệm.
  - Tác vụ phức tạp: cho phép dùng model cao cấp.

---

### Cơ chế Fallback hoạt động như thế nào?
Trong kiến trúc này, **Amazon Bedrock** là tuyến chính. Khi Bedrock gặp lỗi tạm thời, timeout, throttling liên tục hoặc model không khả dụng, Gateway chuyển request sang nhà cung cấp AI bên thứ ba theo luồng:
1. Ứng dụng gửi request đến AI Gateway.
2. Gateway xác thực và kiểm tra quota.
3. Gateway gửi request đến Amazon Bedrock.
4. Nếu Bedrock trả kết quả thành công, Gateway trả response về ứng dụng.
5. Nếu xảy ra lỗi có thể phục hồi, Gateway thực hiện retry có giới hạn.
6. Nếu lỗi tiếp tục xảy ra, Gateway chuyển request sang provider dự phòng.
7. Gateway chuẩn hóa response trước khi trả về ứng dụng.

**Lưu ý quan trọng:** Fallback không nên kích hoạt cho mọi loại lỗi. Các lỗi như timeout, lỗi mạng hoặc throttling tạm thời có thể retry hoặc chuyển sang provider dự phòng; trong khi lỗi do request sai định dạng, model không tồn tại hoặc người dùng không có quyền truy cập cần được xử lý trực tiếp thay vì chuyển tuyến máy móc.

---

### Circuit Breaker giúp tránh gửi request vào tuyến đang lỗi
Nếu Bedrock liên tục trả lỗi, Gateway không nên tiếp tục gửi request vào tuyến chính vì điều này làm tăng thời gian chờ và tạo thêm áp lực cho hệ thống. Circuit breaker vận hành theo 3 trạng thái:
- **Closed:** Bedrock hoạt động bình thường.
- **Open:** Bedrock đang lỗi nhiều, Gateway tạm thời chuyển request sang provider dự phòng.
- **Half-Open:** Gateway thử một số request nhỏ để kiểm tra Bedrock đã phục hồi hay chưa.

Cơ chế này giúp hạn chế *retry storm* và cải thiện thời gian phản hồi khi tuyến chính gặp sự cố. Do model của Bedrock và model bên thứ ba có thể khác nhau về chất lượng, context window, cách tính token và định dạng API, Gateway cần có lớp **adapter** để chuẩn hóa request và response về một định dạng thống nhất.

---

### AWS Secrets Manager dùng để bảo vệ API Key
Khi gọi nhà cung cấp AI bên thứ ba, Gateway cần API key — tuyệt đối không đặt trực tiếp trong source code, Docker image hay tệp cấu hình commit lên Git. **AWS Secrets Manager** lưu trữ tập trung API key, endpoint riêng và hỗ trợ xoay vòng credential:
- **Tuyến Amazon Bedrock:** `Gateway → IAM Role → Bedrock` (dùng IAM Task Role trên ECS hoặc IAM Instance Profile trên EC2).
- **Tuyến Provider bên thứ ba:** `Gateway → Secrets Manager → API Key → Provider`.

---

### CloudWatch giúp theo dõi toàn bộ luồng request
AI Gateway gửi log và metric tập trung về **Amazon CloudWatch**:
- **Thông tin trong log mỗi request:** Request ID, provider và model được chọn, thời gian phản hồi, số token đầu vào/đầu ra, trạng thái thành công/thất bại, lý do kích hoạt fallback, số lần retry.
- **Các metric trọng yếu:** Tỷ lệ request thành công, tỷ lệ throttling, tỷ lệ fallback, latency trung bình và p95, tổng token tiêu thụ, số request bị từ chối do vượt quota và số lỗi theo từng provider.

---

### Khi nào nên sử dụng AI Gateway?
AI Gateway đặc biệt phù hợp khi:
- Nhiều ứng dụng cùng sử dụng AI và cần quản lý quota, chi phí tập trung.
- Hệ thống yêu cầu khả năng fallback giữa nhiều nhà cung cấp.
- Cần thay đổi model mà không phải sửa ứng dụng client.
- Cần thống kê token theo user, phòng ban hoặc ứng dụng kèm audit log đầy đủ.

Ngược lại, với ứng dụng nhỏ hoặc hệ thống thử nghiệm có lưu lượng thấp, gọi trực tiếp Amazon Bedrock vẫn đơn giản và phù hợp hơn cho đến khi phát sinh nhu cầu về scale, kiểm soát chi phí và tính sẵn sàng cao.

---

### Kết luận
AI Gateway không chỉ là một proxy chuyển tiếp request đến Amazon Bedrock mà là lớp kiểm soát tập trung giúp doanh nghiệp quản lý lưu lượng, quota, token, chi phí, bảo mật và khả năng chuyển đổi giữa nhiều nhà cung cấp AI. Với Amazon Bedrock làm tuyến chính, provider bên thứ ba làm fallback, AWS Secrets Manager bảo vệ API key và CloudWatch đảm nhiệm khả năng quan sát, doanh nghiệp tránh được sự phụ thuộc cứng vào một model duy nhất — đồng thời vẫn cần đánh giá kỹ chi phí, chất lượng giữa các model và chính sách bảo mật dữ liệu trước khi đưa lên production.

---

### Nguồn tham khảo
- [AWS — Quotas for Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html)
- [AWS — How Amazon Bedrock Counts Tokens](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas-token-burndown.html)
- [AWS — Optimize Your Applications for Scale and Reliability on Amazon Bedrock](https://aws.amazon.com/vi/blogs/machine-learning/optimize-your-applications-for-scale-and-reliability-on-amazon-bedrock/)
- [AWS — Improve Operational Visibility for Inference Workloads on Amazon Bedrock](https://aws.amazon.com/vi/blogs/machine-learning/improve-operational-visibility-for-inference-workloads-on-amazon-bedrock-with-new-cloudwatch-metrics-for-ttft-and-estimated-quota-consumption/)
- [AWS — AWS Secrets Manager User Guide](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [AWS — Amazon CloudWatch User Guide](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html)
