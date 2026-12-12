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
Khi triển khai ứng dụng container lên AWS, việc build Docker image rồi đẩy lên Amazon ECR mới chỉ là bước đầu. Một quy trình production cần giải quyết thêm nhiều vấn đề quan trọng: GitHub xác thực với AWS như thế nào, secret được bảo vệ ra sao, bản phát hành mới có thể kiểm tra trước khi nhận traffic hay không và hệ thống sẽ phản ứng thế nào nếu phiên bản mới trả về lỗi.

Một kiến trúc phổ biến là kết hợp **GitHub Actions**, **OpenID Connect (OIDC)**, **Amazon ECR**, **Amazon ECS Fargate**, **AWS CodeDeploy**, **AWS Secrets Manager** và **Amazon CloudWatch**. Mục tiêu là tạo ra pipeline CI/CD tự động từ GitHub đến ECS, không lưu Access Key dài hạn và có khả năng tự động rollback khi deployment không ổn định.

![Sơ đồ kiến trúc CI/CD Blue-Green trên ECS Fargate với Auto-Rollback](/images/3-blogs/blog1-cicd-ecs-bluegreen.jpg?width=100pc)

---

### Có gì đáng chú ý?

#### 1. GitHub Actions xác thực AWS bằng OIDC, không cần lưu Access Key
- Cách truyền thống là tạo AWS Access Key rồi lưu hai giá trị này trong GitHub Secrets. Tuy nhiên, Access Key dài hạn có thể trở thành rủi ro nếu bị lộ, dùng sai phạm vi hoặc không được thu hồi kịp thời.
- Với OIDC, GitHub Actions tạo một identity token cho từng lần chạy workflow. AWS IAM xác minh token này thông qua một OIDC Identity Provider và chỉ cho phép các repository, branch hoặc environment đã được khai báo sử dụng IAM Role.
- **Luồng xác thực:** `GitHub Actions → OIDC token → AWS STS → IAM Role tạm thời → AWS API`
- Credential nhận được chỉ có thời gian sống ngắn và không cần lưu Access Key cố định trong repository. Đây là mô hình phù hợp hơn cho CI/CD production.
- Tuy nhiên, OIDC không tự động an toàn nếu trust policy quá rộng. Nên giới hạn điều kiện theo repository, branch hoặc environment, đồng thời cấp cho role đúng những quyền cần thiết như push image lên ECR, cập nhật ECS task definition và khởi chạy deployment.

#### 2. Pipeline từ GitHub đến Amazon ECR và ECS Fargate
Khi developer push code lên branch production, GitHub Actions có thể thực hiện các bước:
1. Checkout source code.
2. Chạy unit test và kiểm tra chất lượng code.
3. Build Docker image.
4. Gắn tag image bằng commit SHA hoặc version release.
5. Đăng nhập vào Amazon ECR.
6. Push image lên ECR.
7. Render task definition với image mới.
8. Tạo deployment cho ECS service.

- Việc dùng **commit SHA** thay vì chỉ dùng tag `latest` giúp truy vết chính xác image nào đang chạy. Khi có sự cố, đội vận hành có thể biết deployment tương ứng với commit nào và quay lại phiên bản trước một cách rõ ràng.
- **ECS Fargate** đảm nhiệm việc chạy container mà không cần tự quản lý máy chủ EC2. Tuy nhiên, Fargate không thay thế các yêu cầu về health check, IAM, logging, network và khả năng mở rộng. Task definition vẫn cần được cấu hình cẩn thận về CPU, memory, port, log driver và quyền truy cập secret.

#### 3. Secret không nằm trong source code hoặc Docker image
- Một lỗi phổ biến là đặt database password, API key hoặc token trực tiếp trong file `.env` rồi đưa vào Docker image. Khi image được push lên ECR hoặc được chia sẻ trong pipeline, secret có thể bị phát tán ngoài ý muốn.
- **AWS Secrets Manager** cho phép lưu secret tập trung và cấp secret cho ECS task thông qua IAM Task Execution Role hoặc Task Role. Task definition chỉ tham chiếu đến ARN của secret thay vì chứa giá trị thật.
- **Luồng triển khai:** `Secrets Manager → ECS task definition → Container runtime`
- Cần phân biệt rõ hai loại role:
  - **Task Execution Role:** cho phép ECS/Fargate agent thực hiện các tác vụ như pull image từ ECR, gửi log và lấy secret khi khởi chạy task.
  - **Task Role:** cấp quyền cho ứng dụng đang chạy bên trong container gọi AWS API nếu ứng dụng thực sự cần.
- Nên áp dụng nguyên tắc least privilege, bật rotation khi phù hợp và không ghi secret vào log. Khi secret thay đổi, task thường cần được khởi động lại để nhận giá trị mới, tùy cách ứng dụng đọc secret.

#### 4. Blue-Green Deployment giúp kiểm tra phiên bản mới trước khi chuyển traffic
- Nếu cập nhật trực tiếp task đang phục vụ người dùng, một phiên bản lỗi có thể ảnh hưởng ngay đến toàn bộ traffic. Blue-Green Deployment giải quyết vấn đề này bằng cách duy trì hai phiên bản:
  - **Blue:** phiên bản hiện tại đang phục vụ production.
  - **Green:** phiên bản mới được khởi chạy để kiểm tra.
- Trong giai đoạn đầu, traffic vẫn đi vào Blue. CodeDeploy tạo task set Green, đăng ký Green vào target group phụ và kiểm tra health check. Sau khi Green đạt điều kiện, traffic được chuyển dần hoặc chuyển hoàn toàn sang Green tùy deployment configuration.
- AWS CodeDeploy điều hướng traffic qua Application Load Balancer, giúp kiểm tra phiên bản mới trước khi người dùng thực sự sử dụng và giảm rủi ro downtime với các chiến lược linh hoạt:
  - Chuyển traffic ngay sau khi Green healthy.
  - Chuyển traffic theo từng phần trăm.
  - Chờ một khoảng thời gian để quan sát trước khi hoàn tất deployment.

#### 5. CloudWatch Alarm và cơ chế Auto-Rollback
- Health check chỉ cho biết container có phản hồi hay không. Một ứng dụng vẫn có thể "healthy" ở cấp container nhưng trả về lỗi 5xx cho người dùng do lỗi code, lỗi kết nối database hoặc lỗi cấu hình runtime.
- Vì vậy, deployment nên gắn với **CloudWatch Alarm** theo dõi các chỉ số như:
  - Số lượng HTTP 5xx.
  - Tỷ lệ lỗi trên Application Load Balancer.
  - Latency tăng bất thường.
  - Số request thất bại.
  - CPU hoặc memory tăng cao.
  - Task bị dừng liên tục.
- Nếu alarm chuyển sang trạng thái `ALARM` trong thời gian deployment, CodeDeploy có thể đánh dấu deployment thất bại và thực hiện rollback về phiên bản Blue trước đó. Traffic được điều hướng trở lại phiên bản đã biết là ổn định.
- Một điểm quan trọng là alarm phải được cấu hình đúng, có evaluation period và threshold phù hợp. Nếu ngưỡng quá thấp, deployment có thể rollback vì một lỗi tạm thời; nếu ngưỡng quá cao, hệ thống có thể tiếp tục phục vụ phiên bản lỗi quá lâu.

---

### Pipeline hoạt động như thế nào?
1. Developer push code lên repository.
2. GitHub Actions chạy test và build Docker image.
3. Workflow dùng OIDC để nhận credential AWS tạm thời.
4. Image được push lên Amazon ECR.
5. Pipeline cập nhật task definition với image mới.
6. CodeDeploy tạo Green task set trên ECS Fargate.
7. Load Balancer và health check kiểm tra Green.
8. CodeDeploy chuyển traffic theo chiến lược đã cấu hình.
9. CloudWatch theo dõi lỗi trong quá trình và sau khi chuyển traffic.
10. Nếu alarm báo lỗi vượt ngưỡng, CodeDeploy rollback về Blue.

---

### Một số lưu ý khi triển khai
- **Giới hạn OIDC trust policy:** Không nên cho toàn bộ GitHub organization hoặc mọi branch assume role nếu không cần thiết. Hãy giới hạn theo repository, branch và environment.
- **Không dùng `latest` làm định danh duy nhất:** Nên dùng commit SHA hoặc version tag để có thể truy vết và rollback chính xác.
- **Phân biệt secret và configuration:** Giá trị nhạy cảm nên đặt trong Secrets Manager; các cấu hình không nhạy cảm có thể dùng environment variable hoặc Systems Manager Parameter Store.
- **Cấu hình health check thực tế:** Health check nên kiểm tra endpoint có ý nghĩa, xác nhận ứng dụng đã sẵn sàng phục vụ thay vì chỉ kiểm tra container còn chạy.
- **Alarm phải phản ánh hành vi người dùng:** Theo dõi tỷ lệ 5xx và latency từ Load Balancer thường hữu ích hơn chỉ nhìn CPU hoặc memory.
- **Rollback không sửa nguyên nhân gốc:** Auto-rollback giúp khôi phục dịch vụ nhanh, nhưng đội phát triển vẫn cần kiểm tra log, metric và nguyên nhân khiến phiên bản mới thất bại.
- **Cân nhắc chi phí:** Blue-Green cần chạy đồng thời task set Blue và Green trong một khoảng thời gian nên có thể phát sinh thêm chi phí Fargate, Load Balancer và log.
- **Bảo vệ pipeline:** Nên yêu cầu review cho branch production, giới hạn quyền GitHub Actions và tách riêng môi trường development, staging, production.

---

### Kết luận
Một pipeline CI/CD production trên AWS không chỉ là build Docker image và chạy lệnh deploy. Giá trị thực sự nằm ở việc kết hợp xác thực không dùng Access Key dài hạn, quản lý secret tập trung, triển khai không hoặc ít downtime và tự động phục hồi khi phiên bản mới có vấn đề.

GitHub OIDC giúp workflow nhận AWS credential tạm thời; ECR lưu trữ image; ECS Fargate chạy container; Secrets Manager bảo vệ thông tin nhạy cảm; CodeDeploy điều phối Blue-Green Deployment và CloudWatch cung cấp tín hiệu để tự động rollback. Để vận hành tốt trong production, doanh nghiệp cần thiết kế IAM least privilege, health check, alarm threshold, logging, network và chiến lược rollback một cách đồng bộ.

---

### Nguồn tham khảo
- [GitHub — Configuring OpenID Connect in Amazon Web Services](https://docs.github.com/actions/deployment/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services)
- [GitHub — OpenID Connect](https://docs.github.com/en/actions/concepts/security/openid-connect)
- [AWS — Amazon ECS Blue/Green Deployments](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-blue-green.html)
- [AWS — CodeDeploy Blue/Green Deployments for Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-bluegreen.html)
- [AWS — Deployments on an Amazon ECS Compute Platform](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-steps-ecs.html)
- [AWS — How CloudWatch Alarms Detect Amazon ECS Deployment Failures](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-alarm-failure.html)
- [AWS — Specifying Sensitive Data Using Secrets Manager Secrets in Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/specifying-sensitive-data-tutorial.html)
- [AWS — Amazon ECS Task Execution IAM Role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
