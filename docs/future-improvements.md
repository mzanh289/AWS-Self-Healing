# Hướng phát triển tiếp theo (Future Improvements)

Phiên bản MVP hiện tại cố ý giữ phạm vi tối giản (một Demo Lambda, một loại sự cố biến môi trường, một Orchestrator Lambda, một repository GitHub và quy trình Human-in-the-loop) để đảm bảo tính rõ ràng, chi phí thấp và dễ kiểm chứng. Các hạng mục dưới đây không nằm trong MVP nhưng là lộ trình mở rộng tự nhiên cho môi trường production:

---

## 1. Tách Orchestration bằng AWS Step Functions & SQS
- **AWS Step Functions:** Tách các bước thu thập log, đọc repo, gọi Bedrock, validate patch và tạo PR thành các state riêng biệt với timeout, retry policy và nhánh xử lý lỗi trực quan.
- **Amazon SQS / Dead-Letter Queue (DLQ):** Làm bộ đệm khi có nhiều alarm cùng lúc (burst incidents), giúp kiểm soát concurrency và lưu vết các sự kiện xử lý thất bại.

## 2. Lưu trạng thái Incident bằng Amazon DynamoDB
- Thay vì chỉ dựa vào tên branch deterministic và query GitHub PR mở để chống trùng lặp, dùng DynamoDB lưu vòng đời incident (`RECEIVED`, `IN_PROGRESS`, `PR_OPENED`, `RESOLVED`, `FAILED`), hỗ trợ audit trail dài hạn và cooldown window giữa các lần báo lỗi.

## 3. Tự động kiểm chứng bản vá trong CI (GitHub Actions / AWS CodeBuild)
- Khi Agent mở Pull Request, tự động kích hoạt pipeline CI chạy `pytest`, `terraform fmt -check`, `terraform validate`, `tflint`/`checkov` và gắn kết quả kiểm tra lên PR để người review có thêm căn cứ trước khi phê duyệt.

## 4. Thay thế PAT dài hạn bằng GitHub App hoặc OIDC
- Sử dụng **GitHub App** cấp installation token ngắn hạn (tự động hết hạn sau vài chục phút) thay cho Fine-grained Personal Access Token dài hạn trong SSM Parameter Store.

## 5. Tăng cường kiểm soát AI với Amazon Bedrock Guardrails
- Bổ sung lớp **Amazon Bedrock Guardrails** để lọc PII/secret ở tầng inference, kết hợp chính sách OPA/Conftest kiểm tra sâu hơn đối với các bản vá Terraform phức tạp.

## 6. Hỗ trợ đa dạng kịch bản sự cố & nhiều Workload
- Mở rộng sang các loại sự cố phổ biến khác trong CloudOps:
  - Thiếu quyền IAM (`AccessDeniedException`) trên Lambda execution role.
  - Lambda timeout hoặc thiếu bộ nhớ (`Task timed out`, `MemoryError`).
  - Lỗi thiếu dependency hoặc sai cấu hình runtime/layer.
- Hỗ trợ ánh xạ nhiều Lambda functions và nhiều repository thông qua cấu hình metadata tập trung.

## 7. Dashboard, Thông báo & Quy trình Phê duyệt Đa cấp
- Tích hợp thông báo tới **Slack / Microsoft Teams / Amazon SNS** kèm đường dẫn Pull Request khi Agent đề xuất xong bản vá.
- Xây dựng **CloudWatch Dashboard** theo dõi số lượng incident, thời gian phân tích trung bình (MTTR), tỉ lệ PR được con người chấp nhận và ước tính chi phí token Bedrock.
- Thiết lập quy trình phê duyệt nhiều cấp (`CODEOWNERS`, bắt buộc 2 reviewers) trước khi pipeline CD riêng thực hiện `terraform apply`.
