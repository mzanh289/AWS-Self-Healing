---
title: "Blog 1"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 3.1. </b> "
---

# Pipeline CI/CD không lưu Secret trên ECS Fargate — Blue-Green Deployment và Auto-Rollback

- **Cộng đồng đăng tải:** [AWS Study Group](https://www.facebook.com/groups/awsstudygroupfcj)
- **Tác giả (Tài khoản Facebook):** Chau Võ Minh Danh
- **Liên kết bài đăng Facebook:** [Xem bài viết gốc trên AWS Study Group](https://www.facebook.com/share/p/1FQQ8hr95P/)

---

### Tổng quan
Khi triển khai ứng dụng container lên AWS, việc build Docker image và đẩy lên Amazon ECR mới chỉ là bước khởi đầu. Một quy trình production hoàn chỉnh cần giải quyết bài toán xác thực giữa GitHub và AWS không dùng khóa tĩnh, bảo vệ thông tin nhạy cảm tập trung, kiểm thử phiên bản mới trước khi nhận lưu lượng thực và tự động khôi phục khi phát sinh lỗi. Kiến trúc kết hợp **GitHub Actions**, **OpenID Connect (OIDC)**, **Amazon ECR**, **Amazon ECS Fargate**, **AWS CodeDeploy**, **AWS Secrets Manager** và **Amazon CloudWatch** đáp ứng trọn vẹn các yêu cầu này.

![Sơ đồ kiến trúc CI/CD Blue-Green trên ECS Fargate với Auto-Rollback](/images/3-blogs/blog1-cicd-ecs-bluegreen.jpg)

---

### Các điểm kỹ thuật nổi bật

1. **Xác thực AWS bằng GitHub OIDC, loại bỏ Access Key dài hạn**
   - Thay thế AWS Access Key tĩnh trong GitHub Secrets bằng thông tin xác thực tạm thời từ STS: `GitHub Actions → OIDC token → AWS STS → IAM Role tạm thời → AWS API`.
   - Bắt buộc giới hạn trust policy theo đúng repository, branch và environment, đồng thời áp dụng nguyên tắc đặc quyền tối thiểu (least privilege).

2. **Pipeline truy vết chính xác từ GitHub đến ECR và ECS Fargate**
   - Workflow tự động chạy kiểm thử đơn vị, build Docker image, gắn tag theo **commit SHA** (không phụ thuộc duy nhất vào tag `latest`), đẩy lên ECR, cập nhật Task Definition và khởi tạo deployment qua CodeDeploy.
   - ECS Fargate loại bỏ gánh nặng quản trị máy chủ EC2 nhưng vẫn yêu cầu cấu hình chặt chẽ về CPU/memory, health check, logging, mạng và IAM.

3. **Bảo vệ Secret tập trung bằng AWS Secrets Manager**
   - Không lưu mật khẩu cơ sở dữ liệu hay API key trong tệp `.env` hoặc Docker image; Task Definition chỉ tham chiếu ARN của secret (`Secrets Manager → ECS Task Definition → Container Runtime`).
   - Phân tách rõ **Task Execution Role** (kéo image, gửi log, nạp secret lúc khởi chạy) và **Task Role** (quyền gọi AWS API từ bên trong ứng dụng).

4. **Blue-Green Deployment với AWS CodeDeploy**
   - Duy trì phiên bản **Blue** phục vụ người dùng trong khi khởi tạo và kiểm tra health check trên phiên bản **Green** thông qua target group phụ của Application Load Balancer.
   - Hỗ trợ chuyển lưu lượng ngay lập tức, chuyển theo tỷ lệ phần trăm hoặc chờ quan sát trước khi hoàn tất phát hành.

5. **CloudWatch Alarm và cơ chế Auto-Rollback**
   - Health check cấp container không đủ để phát hiện lỗi nghiệp vụ 5xx hoặc độ trễ tăng đột biến.
   - Kết hợp CodeDeploy với CloudWatch Alarm (tỷ lệ HTTP 5xx trên ALB, độ trễ, request lỗi, task dừng lặp lại) giúp tự động chuyển lưu lượng về phiên bản Blue ổn định khi vượt ngưỡng.

---

### Quy trình hoạt động của Pipeline
1. Kỹ sư đẩy mã nguồn lên nhánh production.
2. GitHub Actions chạy kiểm thử và build Docker image.
3. Workflow dùng OIDC token để nhận credential tạm thời từ AWS STS.
4. Image gắn tag commit SHA được đẩy lên Amazon ECR.
5. Pipeline cập nhật Task Definition và khởi tạo deployment trên CodeDeploy.
6. CodeDeploy dựng Green task set trên ECS Fargate và kiểm tra health check qua ALB.
7. Lưu lượng được điều hướng sang Green theo chiến lược cấu hình trong khi CloudWatch giám sát liên tục.
8. Nếu cảnh báo chuyển trạng thái `ALARM`, CodeDeploy tự động rollback toàn bộ lưu lượng về Blue.

---

### Lưu ý khi triển khai thực tế
- Giới hạn chặt chẽ OIDC trust policy theo repository, branch và environment.
- Gắn tag image bằng commit SHA hoặc mã phiên bản để đảm bảo truy vết và rollback chính xác.
- Thiết kế endpoint health check phản ánh tình trạng sẵn sàng thực sự của ứng dụng và chọn ngưỡng alarm phù hợp.
- Tính toán chi phí phát sinh tạm thời khi chạy đồng thời hai task set Blue và Green trong thời gian chuyển đổi.

---

### Tài liệu tham khảo
- [GitHub — Configuring OpenID Connect in Amazon Web Services](https://docs.github.com/actions/deployment/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services)
- [GitHub — OpenID Connect](https://docs.github.com/en/actions/concepts/security/openid-connect)
- [AWS — Amazon ECS Blue/Green Deployments](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-blue-green.html)
- [AWS — Deployments on an Amazon ECS Compute Platform (CodeDeploy)](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-steps-ecs.html)
- [AWS — How CloudWatch Alarms Detect Amazon ECS Deployment Failures](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-alarm-failure.html)
- [AWS — Specifying Sensitive Data Using Secrets Manager in Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/specifying-sensitive-data-tutorial.html)
- [AWS — Amazon ECS Task Execution IAM Role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
