---
title: "Bản đề xuất"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 2. </b> "
---

# AWS Self-Healing Agent
## Kiến trúc AWS Serverless hướng sự kiện cho quy trình đề xuất vá lỗi có kiểm duyệt con người

### 1. Tóm tắt điều hành
**AWS Self-Healing Agent** là nền tảng hỗ trợ xử lý sự cố theo kiến trúc Serverless hướng sự kiện trên AWS (`us-east-1`), được quản lý hoàn toàn bằng Terraform. Khi một hàm AWS Lambda được giám sát phát sinh lỗi cấu hình, hệ thống tự động bắt sự kiện chuyển trạng thái CloudWatch Alarm, thu thập log lỗi đã lọc thông tin nhạy cảm, gọi **Amazon Bedrock** (`amazon.nova-lite-v1:0`) để sinh bản vá tối thiểu, kiểm duyệt chặt chẽ theo danh sách tệp cho phép (allowlist) và mở một **GitHub Pull Request** vào nhánh `main` đã bật bảo vệ (`Review required`). Kiến trúc đạt chi phí vận hành cực thấp (`~$0.03/tháng`), đầy đủ dấu vết kiểm toán và tuân thủ nghiêm ngặt cơ chế kiểm duyệt có con người (Human-in-the-Loop).

---

### 2. Đặt vấn đề

#### Vấn đề cần giải quyết
Trong vận hành hệ thống Serverless trên đám mây, các sai sót nhỏ về Infrastructure-as-Code hoặc cấu hình — như khai báo nhầm tên biến môi trường (`REQUIRED_BUKET` thay vì `REQUIRED_BUCKET`) — thường gây ra lỗi thực thi (`KeyError`). Kỹ sư trực vận hành phải thủ công phát hiện cảnh báo, tra cứu CloudWatch Logs, xác định tệp cấu hình trên Git, viết bản sửa lỗi và mở Pull Request. Ngược lại, việc cấp quyền cho tác tử AI tự động merge trực tiếp vào nhánh `main` hoặc chỉnh sửa tài nguyên AWS đang chạy lại tiềm ẩn rủi ro nghiêm trọng về vận hành và bảo mật.

#### Giải pháp đề xuất
Hệ thống xây dựng chuỗi xử lý sự cố tự động có ranh giới an toàn dựa trên **AWS Lambda**, **Amazon CloudWatch**, **Amazon EventBridge**, **Amazon DynamoDB**, **AWS Systems Manager Parameter Store**, **Amazon Bedrock**, **Amazon SQS**, **Amazon SNS**, **Amazon S3** và **AWS Budgets**. Cơ chế chống xử lý trùng lặp được đảm bảo bằng khóa điều kiện DynamoDB; khóa bí mật được lưu mã hóa dưới dạng SSM `SecureString` và lọc sạch khỏi log/prompt; phạm vi chỉnh sửa bị giới hạn trong đúng 3 tệp allowlist; mọi bản vá chỉ được đề xuất qua GitHub Pull Request chờ kỹ sư phê duyệt thủ công.

#### Lợi ích và hiệu quả đầu tư
- **Rút ngắn thời gian khoanh vùng sự cố (MTTD):** Tự động liên kết cảnh báo, stack trace và mã nguồn liên quan chỉ trong vài giây sau khi sự cố xảy ra.
- **Quản trị rủi ro an toàn:** Giữ nguyên quyền phê duyệt của con người (`Review required`, cấm tự động merge) đồng thời loại bỏ thao tác đọc log và soạn PR lặp đi lặp lại.
- **Chi phí vận hành tối thiểu:** Kiến trúc 100% Serverless trả phí theo mức sử dụng, ước tính khoảng `~$0.03/tháng` (`~$0.36/năm`) ở quy mô Workshop và ghi nhận `$0.00` chi phí thực tế trên AWS Budgets.

---

### 3. Kiến trúc giải pháp

![Kiến trúc hệ thống AWS Self-Healing](/images/5-workshop/my_aws_architecture.png)

*Tệp sơ đồ nguồn draw.io: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml)*

#### Các dịch vụ AWS sử dụng
- **AWS Lambda (Demo & Orchestrator):** Chạy ứng dụng mẫu được giám sát (`demo`) và bộ điều phối xử lý sự cố hướng sự kiện (`orchestrator`, Python 3.12).
- **Amazon CloudWatch Logs & Alarms:** Lưu trữ log JSON có cấu trúc (lưu giữ 7 ngày) và giám sát `Errors`, `Throttles`, `Duration`, độ sâu DLQ qua 8 metric alarm.
- **Amazon EventBridge:** Bắt sự kiện Demo Lambda Alarm chuyển sang trạng thái `ALARM` và kích hoạt bất đồng bộ Orchestrator Lambda.
- **Amazon DynamoDB:** Chống xử lý trùng lặp sự cố bằng khóa điều kiện nguyên tử (`aws-self-healing-agent-incident-coordination`, bật `prevent_destroy = true`).
- **AWS Systems Manager Parameter Store:** Lưu GitHub PAT phân quyền hẹp dưới dạng `SecureString` mã hóa (`/self-healing-agent/github-token`), chỉ giải mã trong bộ nhớ.
- **Amazon Bedrock:** Sinh đề xuất bản vá định dạng JSON có cấu trúc qua API `client.converse` (`amazon.nova-lite-v1:0`).
- **Amazon SQS & Amazon SNS:** Tách riêng lỗi chuyển tiếp EventBridge (`eventbridge-dlq`) và lỗi thực thi bất đồng bộ Lambda (`async-failure-dlq`), gửi cảnh báo email qua SNS.
- **Amazon S3 & AWS Budgets:** Lưu trữ Terraform remote state có versioning, mã hóa AES256, bắt buộc TLS (`use_lockfile = true`) và giám sát chi phí theo trần `$10.00/tháng`.

#### Thiết kế thành phần
- **Giả lập lỗi và giám sát:** `Demo Lambda` đọc `os.environ["REQUIRED_BUCKET"]` trong khi Terraform cấu hình `REQUIRED_BUKET`, tạo ra lỗi `KeyError` ổn định để kích hoạt CloudWatch Alarm.
- **Định tuyến sự kiện và độ tin cậy:** `EventBridge` chuyển sự kiện đổi trạng thái cảnh báo tới `Orchestrator Lambda`, đi kèm 2 hàng đợi Dead-Letter Queue (mã hóa SSE-SQS) và cảnh báo email SNS.
- **Thu thập bằng chứng và bảo mật:** `Orchestrator Lambda` lấy khóa điều kiện trên DynamoDB, truy vấn `CloudWatch Logs (Demo)`, lọc bí mật nhạy cảm và chỉ đọc 3 tệp trong danh sách allowlist (`lambda/demo/handler.py`, `terraform/demo_lambda.tf`, `terraform/variables.tf`).
- **Sinh bản vá và kiểm duyệt:** `Amazon Bedrock` đề xuất bản vá JSON tối thiểu; bộ kiểm duyệt kiểm tra điều kiện allowlist và diff trước khi tạo nhánh riêng (`agent/incident-...`) và mở GitHub Pull Request chờ kỹ sư duyệt.

---

### 4. Triển khai kỹ thuật

#### Các giai đoạn triển khai
1. **Thiết kế kiến trúc và ranh giới an toàn:** Xác định luồng sự kiện Serverless, các tiêu chuẩn AWS Well-Architected, sơ đồ draw.io và cấu trúc module Terraform.
2. **Phát triển mã nguồn và kiểm thử tự động:** Xây dựng `Demo Lambda`, `Orchestrator Lambda` (lọc bí mật, khóa lease DynamoDB, gọi Bedrock, bộ kiểm duyệt bản vá, tạo GitHub PR) và hoàn thiện 225 bài kiểm thử `pytest`.
3. **Triển khai hạ tầng bằng Infrastructure-as-Code:** Khởi tạo S3 remote state (`terraform/bootstrap/`, 6 tài nguyên), lưu GitHub PAT trong SSM `SecureString`, triển khai 27 tài nguyên AWS chính tại `us-east-1` và xác nhận đăng ký email SNS.
4. **Kiểm chứng thực tế đầu-cuối và hoàn thiện tài liệu:** Kích hoạt lỗi thử nghiệm, kiểm chứng cảnh báo, DLQ, SNS, hạn mức Bedrock và luồng tạo GitHub PR #1 (`Review required`), sau đó xuất bản website Workshop song ngữ qua GitHub Actions.

#### Yêu cầu kỹ thuật
- **Công cụ Cloud & IaC:** Terraform `>= 1.10` (sử dụng S3 native lockfile `use_lockfile = true`), AWS CLI v2, Python `3.12`, `pytest`, và các IAM Role tách biệt theo nguyên tắc đặc quyền tối thiểu (`Demo Lambda Role`, `Orchestrator Role`).
- **Kiểm soát bảo mật GitHub:** Kho lưu trữ thử nghiệm cô lập đã bật bảo vệ nhánh `main` (yêu cầu Pull Request + 1 người duyệt) cùng fine-grained PAT giới hạn đúng 3 quyền `Contents (R/W)`, `Pull requests (R/W)` và `Metadata (R)`.
- **Khả năng quan sát và kiểm toán:** Log JSON có cấu trúc gắn correlation ID xuyên suốt từng trạng thái vòng đời (`RECEIVED -> VALIDATED -> EVIDENCE_COLLECTED -> PR_CREATED`).

---

### 5. Lộ trình và Mốc triển khai

| Giai đoạn | Thời gian | Mốc triển khai và đầu ra chính |
|---|---|---|
| **Giai đoạn 1: Nghiên cứu & Thiết kế** | Tuần 1–3 | Xác định bài toán, thiết kế Serverless chuẩn Well-Architected, sơ đồ draw.io (`my_aws_architecture.xml`) và cấu trúc Terraform. |
| **Giai đoạn 2: Phát triển & Kiểm thử offline** | Tuần 4–6 | Hoàn thiện Demo & Orchestrator Lambda, script đóng gói ZIP xác định và 225 bài kiểm thử `pytest` đạt 100%. |
| **Giai đoạn 3: Khởi tạo & Triển khai AWS** | Tuần 7–9 | Khởi tạo S3 remote state (6 tài nguyên), cấu hình SSM `SecureString`, triển khai 27 tài nguyên AWS tại `us-east-1` và xác nhận SNS. |
| **Giai đoạn 4: Kiểm chứng thực tế & Bằng chứng** | Tuần 10–11 | Kích hoạt lỗi `KeyError`, xác minh CloudWatch/EventBridge/DynamoDB/SQS/SNS, kiểm tra hạn mức Bedrock và mở thành công GitHub PR #1 (`Review required`). |
| **Giai đoạn 5: Workshop & Bàn giao** | Tuần 12 | Xuất bản website Hugo Workshop song ngữ (`EN / VI`) qua GitHub Actions, hoàn thiện bảng dự toán chi phí, gói bàn giao và quy trình dọn dẹp. |

---

### 6. Ước tính ngân sách

Dự toán chi phí hạ tầng hàng tháng tại `us-east-1` theo biểu giá **AWS Pricing Calculator** cho quy mô trình diễn Workshop (~250 lượt gọi Lambda/tháng, ~50 lượt xử lý sự cố, < 0.2 GB log, < 5 MB Terraform state trên S3):

| Dịch vụ AWS | Giả định sử dụng (Hàng tháng) | Cơ sở tính giá / Free Tier (`us-east-1`) | Chi phí ước tính |
|---|---|---|---|
| **AWS Lambda** | 250 lượt gọi, 256–512 MB RAM, ~3 giây/lượt | Miễn phí 1 triệu lượt gọi và 400.000 GB-giây/tháng | **$0.00** |
| **Amazon CloudWatch Alarms** | 8 standard metric alarms | Miễn phí 10 standard metric alarms/tháng | **$0.00** |
| **Amazon CloudWatch Logs** | < 0.2 GB nạp và lưu trữ (retention 7 ngày) | Miễn phí 5 GB nạp và 5 GB lưu trữ/tháng | **$0.00** |
| **Amazon EventBridge** | ~50 sự kiện chuyển trạng thái dịch vụ AWS | Sự kiện từ dịch vụ AWS được miễn phí | **$0.00** |
| **Amazon DynamoDB** | On-Demand, < 1.000 WCU/RCU, < 1 MB dữ liệu | Miễn phí 25 GB lưu trữ; tính phí theo lượt gọi | **$0.00** |
| **Amazon SQS** | 2 Standard queues, < 100 tin nhắn | Miễn phí 1 triệu yêu cầu/tháng | **$0.00** |
| **Amazon SNS** | < 50 email cảnh báo | Miễn phí 1.000 email/tháng | **$0.00** |
| **SSM Parameter Store** | 1 tham số Standard `SecureString` | Tham số Standard được miễn phí | **$0.00** |
| **Amazon S3 (Remote State)** | < 5 MB tệp state có versioning, < 200 yêu cầu | $0.023/GB-tháng (Standard) | **< $0.01** |
| **Amazon Bedrock (`Nova Lite`)** | ~50 lượt (~2.000 input + 1.000 output tokens/lượt) | ~$0.06 / 1 triệu input; ~$0.24 / 1 triệu output tokens | **< $0.02** |
| **AWS Budgets** | 1 ngân sách hàng tháng (trần `$10.00`) | Miễn phí 2 ngân sách cảnh báo đầu tiên | **$0.00** |
| **Tổng chi phí ước tính** | **100% Serverless (không dùng EC2 / NAT / ALB)** | **Dự toán theo tháng / 12 tháng** | **~$0.03/tháng (~$0.36/năm)** |

*Chi phí thực tế ghi nhận trên AWS Budgets sau khi triển khai và kiểm chứng đầu-cuối: **$0.00** (trần cảnh báo ngân sách **$10.00/tháng** tại mốc 80% thực tế và 100% dự báo).*

---

### 7. Đánh giá rủi ro

#### Ma trận rủi ro và chiến lược giảm thiểu

| Rủi ro | Mức độ ảnh hưởng | Xác suất | Chiến lược giảm thiểu |
|---|---|---|---|
| **AI đề xuất bản vá sai hoặc không an toàn** | Cao | Trung bình | Giới hạn chỉnh sửa trong 3 tệp allowlist, kiểm duyệt chặt chẽ định dạng diff, cấm tự động merge và bật bảo vệ nhánh `main` yêu cầu kỹ sư duyệt (`Review required`). |
| **Tài khoản AWS có hạn mức Bedrock = 0 / bị giới hạn** | Trung bình | Trung bình | Kiểm tra sớm qua AWS Service Quotas; cô lập lỗi bất đồng bộ trong `orchestrator-async-failure-dlq` kèm email SNS; xác minh luồng PR minh bạch bằng `MODEL_MODE=mock` khi bị khóa quota, sau đó khôi phục ngay `MODEL_MODE=bedrock`. |
| **Lộ thông tin bí mật (GitHub PAT / Account ID)** | Cao | Thấp | Lưu PAT duy nhất trong SSM `SecureString`, tự động lọc token/khóa trước khi gửi prompt hoặc ghi log, và giới hạn fine-grained PAT trong một kho thử nghiệm cô lập. |
| **Vòng lặp xử lý trùng lặp sự cố** | Trung bình | Thấp | Áp dụng khóa điều kiện DynamoDB theo `incident_id` và trạng thái `pr_create_pending` để chặn tạo nhiều Pull Request trùng lặp. |
| **Phát sinh chi phí AWS ngoài dự kiến** | Thấp | Thấp | Duy trì kiến trúc 100% Serverless, lưu giữ log 7 ngày, DynamoDB On-Demand và cảnh báo ngân sách AWS Budgets `$10.00/tháng`. |

#### Kế hoạch dự phòng
- Khi quy trình tự động gặp lỗi lặp lại, vô hiệu hóa ngay EventBridge rule (`aws-self-healing-agent-demo-alarm-rule`) để ngừng kích hoạt mới, đồng thời kiểm tra tin nhắn trong `async-failure-dlq` và log kiểm toán CloudWatch.
- Sử dụng Terraform remote state có versioning trên S3 (`sh-tfstate-phuctien-us-east-1-2026`) để rà soát, khôi phục cấu hình hoặc dọn dẹp tài nguyên an toàn khi cần thiết.

---

### 8. Kết quả kỳ vọng

- **Cải tiến kỹ thuật:** Thay thế quy trình đọc CloudWatch Logs và mở Pull Request thủ công bằng một luồng Serverless hướng sự kiện nhất quán, phản hồi dưới 1 phút, được kiểm chứng bằng 225 bài kiểm thử tự động và bằng chứng thực tế trên AWS Console.
- **Giá trị dài hạn:** Tạo nền tảng kiến trúc Terraform chuẩn AWS Well-Architected cho bài toán vận hành đám mây ứng dụng AI (AIOps) có ranh giới bảo mật chặt chẽ — dễ dàng mở rộng sang nhiều dịch vụ Lambda khác, bổ sung quy tắc vá lỗi hoặc tích hợp vào quy trình CI/CD doanh nghiệp mà vẫn đảm bảo quyền kiểm soát của con người.
