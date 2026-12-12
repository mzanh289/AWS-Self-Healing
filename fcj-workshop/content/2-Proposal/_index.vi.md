---
title: "Bản đề xuất"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 2. </b> "
---

# Bản đề xuất dự án — AWS Self-Healing Agent

### 1. Tổng quan bài toán và giải pháp
**AWS Self-Healing Agent** là hệ thống hỗ trợ xử lý sự cố theo kiến trúc Serverless hướng sự kiện trên AWS (`us-east-1`), được triển khai hoàn toàn bằng Terraform. Khi một hàm AWS Lambda phát sinh lỗi do cấu hình sai, hệ thống tự động bắt sự kiện chuyển trạng thái cảnh báo, thu thập log lỗi đã lọc thông tin nhạy cảm, gọi **Amazon Bedrock** (`amazon.nova-lite-v1:0`) để đề xuất bản vá tối thiểu, kiểm duyệt chặt chẽ bản vá theo danh sách tệp cho phép (allowlist) và mở một **GitHub Pull Request** chờ kỹ sư xem xét phê duyệt.

---

### 2. Mục tiêu và phạm vi

#### Mục tiêu
- **Rút ngắn thời gian khoanh vùng sự cố (MTTD):** Tự động liên kết CloudWatch Alarm, stack trace lỗi và mã nguồn liên quan trong vòng vài giây sau khi sự cố xảy ra.
- **Đảm bảo cơ chế kiểm duyệt có con người (Human-in-the-Loop):** Tự động tạo Pull Request có đầy đủ dấu vết kiểm toán vào nhánh `main` đã bật bảo vệ (`Review required`), tuyệt đối không tự động merge hoặc tự động triển khai.
- **Áp dụng chuẩn kiến trúc AWS Well-Architected Serverless:** Phân quyền IAM tối thiểu (least privilege), chống chạy trùng lặp bằng DynamoDB, tách riêng hàng đợi lỗi (SQS DLQ), lưu trữ bí mật mã hóa trong SSM Parameter Store (`SecureString`) và kiểm soát ngân sách chủ động (`$10.00/tháng`).

#### Phạm vi
- **Trong phạm vi:** Chuỗi xử lý sự cố Serverless hoàn chỉnh (27 tài nguyên AWS quản lý bằng Terraform + S3 remote state bootstrap), kịch bản lỗi `KeyError` kiểm soát được (`REQUIRED_BUCKET` và `REQUIRED_BUKET`), 225 bài kiểm thử tự động (`pytest`), luồng mở Pull Request trên kho lưu trữ GitHub thử nghiệm cô lập, và trang tài liệu Workshop song ngữ (`EN / VI`) chuẩn FCAJ.
- **Ngoài phạm vi:** Tự động merge lên production không cần duyệt, tự động chạy `terraform apply` từ Lambda, triển khai đa vùng (multi-region active-active), và chỉnh sửa mã nguồn ngoài 3 tệp trong danh sách allowlist.

---

### 3. Vấn đề cần giải quyết
Trong quá trình vận hành hệ thống Serverless trên đám mây, các sai sót cấu hình nhỏ — chẳng hạn khai báo nhầm tên biến môi trường trong Infrastructure-as-Code (`REQUIRED_BUKET` thay vì `REQUIRED_BUCKET`) — thường gây lỗi thực thi (`KeyError`). Kỹ sư trực vận hành phải thủ công theo dõi cảnh báo, tra cứu CloudWatch Logs, tìm đúng tệp cấu hình trên Git, viết bản sửa lỗi và tạo Pull Request.

Ngược lại, việc cho phép tác tử AI đẩy mã trực tiếp vào nhánh `main` hoặc tự ý chỉnh sửa tài nguyên AWS đang chạy lại tiềm ẩn rủi ro nghiêm trọng về vận hành và bảo mật (bản vá sai ngữ cảnh, xóa nhầm tài nguyên hoặc tạo vòng lặp xử lý vô hạn). Do đó, đội ngũ kỹ thuật cần một quy trình **xác định, có ranh giới an toàn và kiểm toán được**, vừa tự động hóa khâu phân tích – đề xuất bản vá, vừa giữ nguyên quyền phê duyệt cuối cùng cho con người.

---

### 4. Kiến trúc giải pháp sơ bộ

![Kiến trúc hệ thống AWS Self-Healing](/images/5-workshop/my_aws_architecture.png)

*Tệp sơ đồ nguồn draw.io: [my_aws_architecture.xml](/images/5-workshop/my_aws_architecture.xml)*

#### Các dịch vụ AWS chính và vai trò

| Dịch vụ AWS | Vai trò trong kiến trúc |
|---|---|
| **AWS Lambda (Demo & Orchestrator)** | Chạy ứng dụng mẫu được giám sát (`demo`) và bộ điều phối xử lý sự cố hướng sự kiện (`orchestrator`, Python 3.12). |
| **Amazon CloudWatch Logs & Alarms** | Lưu trữ log JSON có cấu trúc (lưu giữ 7 ngày) và giám sát `Errors`, `Throttles`, `Duration`, độ sâu DLQ thông qua 8 metric alarm. |
| **Amazon EventBridge** | Bắt sự kiện Demo Lambda Alarm chuyển sang trạng thái `ALARM` và kích hoạt bất đồng bộ Orchestrator Lambda. |
| **Amazon DynamoDB** | Chống xử lý trùng lặp sự cố bằng khóa điều kiện nguyên tử (`aws-self-healing-agent-incident-coordination`, bật `prevent_destroy = true`). |
| **AWS Systems Manager Parameter Store** | Lưu GitHub PAT phân quyền hẹp dưới dạng `SecureString` mã hóa (`/self-healing-agent/github-token`), chỉ giải mã trong bộ nhớ. |
| **Amazon Bedrock** | Sinh đề xuất bản vá định dạng JSON có cấu trúc qua API `client.converse` (`amazon.nova-lite-v1:0`). |
| **Amazon SQS & Amazon SNS** | Tách riêng lỗi chuyển tiếp EventBridge (`eventbridge-dlq`) và lỗi thực thi bất đồng bộ Lambda (`async-failure-dlq`), gửi cảnh báo email qua SNS. |
| **Amazon S3 & AWS Budgets** | Lưu trữ Terraform remote state có versioning, bắt buộc TLS (`use_lockfile = true`) và giám sát chi phí theo ngưỡng `$10.00/tháng`. |

---

### 5. Kế hoạch và Timeline thực hiện

| Giai đoạn | Thời gian | Nội dung công việc và đầu ra chính |
|---|---|---|
| **Giai đoạn 1: Khảo sát và thiết kế** | Tuần 1–3 | Xác định bài toán sự cố, thiết kế kiến trúc Serverless theo chuẩn Well-Architected, vẽ sơ đồ draw.io và cấu trúc module Terraform. |
| **Giai đoạn 2: Xây dựng luồng xử lý và kiểm thử** | Tuần 4–6 | Phát triển Demo Lambda, Orchestrator Lambda (lọc bí mật trong log, cơ chế lease DynamoDB, bộ kiểm duyệt bản vá, tạo GitHub PR) và hoàn thiện 225 bài kiểm thử `pytest`. |
| **Giai đoạn 3: Khởi tạo và triển khai AWS** | Tuần 7–9 | Khởi tạo S3 remote state (`terraform/bootstrap/`), cấu hình SSM `SecureString` và IAM least-privilege, triển khai 27 tài nguyên AWS tại `us-east-1`, xác nhận đăng ký email SNS. |
| **Giai đoạn 4: Kiểm chứng thực tế và thu thập bằng chứng** | Tuần 10–11 | Kích hoạt lỗi `KeyError` thực tế, kiểm chứng CloudWatch Alarms, EventBridge, DynamoDB, SQS DLQ, email SNS, xử lý hạn mức Bedrock và xác minh luồng tạo GitHub PR #1 (`Review required`). |
| **Giai đoạn 5: Hoàn thiện Workshop và bàn giao** | Tuần 12 | Xuất bản website Workshop song ngữ (`EN / VI`) qua GitHub Actions, hoàn thiện phân tích chi phí, gói tài liệu bàn giao và quy trình dọn dẹp tài nguyên. |

---

### 6. Bảng dự toán ngân sách và chi phí (AWS Pricing Calculator — `us-east-1`)

Dự toán chi phí hàng tháng cho quy mô trình diễn Workshop (~200 lượt gọi Lambda/tháng, ~50 lượt xử lý sự cố, < 1 GB log, < 50 MB state trên S3):

| Dịch vụ AWS | Giả định sử dụng (Hàng tháng) | Cơ sở tính giá / Free Tier (`us-east-1`) | Chi phí ước tính / tháng |
|---|---|---|---|
| **AWS Lambda** | 250 lượt gọi, 256–512 MB RAM, ~3 giây/lượt | Miễn phí 1 triệu lượt gọi và 400.000 GB-giây/tháng | **$0.00** |
| **Amazon CloudWatch Alarms** | 8 standard metric alarms | Miễn phí 10 standard metric alarms/tháng | **$0.00** |
| **Amazon CloudWatch Logs** | < 0.2 GB nạp và lưu trữ (retention 7 ngày) | Miễn phí 5 GB nạp và 5 GB lưu trữ/tháng | **$0.00** |
| **Amazon EventBridge** | ~50 sự kiện chuyển trạng thái dịch vụ AWS | Sự kiện nội bộ từ dịch vụ AWS được miễn phí | **$0.00** |
| **Amazon DynamoDB** | On-Demand, < 1.000 WCU/RCU, < 1 MB dữ liệu | Miễn phí 25 GB lưu trữ; lượng đọc/ghi không đáng kể | **$0.00** |
| **Amazon SQS** | 2 Standard queues, < 100 tin nhắn | Miễn phí 1 triệu yêu cầu/tháng | **$0.00** |
| **Amazon SNS** | < 50 thông báo qua email | Miễn phí 1.000 email/tháng | **$0.00** |
| **SSM Parameter Store** | 1 tham số Standard `SecureString` | Tham số Standard và băng thông chuẩn miễn phí | **$0.00** |
| **Amazon S3 (Terraform State)** | < 5 MB tệp state có versioning, < 200 yêu cầu | $0.023/GB-tháng (Standard) | **< $0.01** |
| **Amazon Bedrock (`Nova Lite`)** | ~50 lượt (~2.000 input + 1.000 output tokens/lượt) | ~$0.06 / 1 triệu input tokens; ~$0.24 / 1 triệu output tokens | **< $0.02** |
| **AWS Budgets** | 1 ngân sách chi phí hàng tháng (trần `$10.00`) | Miễn phí 2 ngân sách cảnh báo đầu tiên | **$0.00** |
| **Tổng chi phí ước tính** | **Trạng thái chờ & Kiểm chứng Workshop** | **100% Serverless (không dùng EC2 / NAT Gateway / ALB)** | **~$0.03 / tháng** |

*Chi phí thực tế ghi nhận trên AWS Budgets sau quá trình triển khai và kiểm chứng đầu-cuối: **$0.00** (đã thiết lập trần ngân sách **$10.00/tháng** với cảnh báo tại 80% chi phí thực tế và 100% chi phí dự báo).*

---

### 7. Rủi ro và phương án giảm thiểu

| Rủi ro | Mức độ ảnh hưởng | Phương án giảm thiểu |
|---|---|---|
| **AI đề xuất bản vá sai hoặc không an toàn** | Cao | Giới hạn chỉ sửa trong danh sách 3 tệp allowlist, kiểm duyệt nghiêm ngặt định dạng diff, cấm tự động merge và bật khóa bảo vệ nhánh `main` bắt buộc kỹ sư duyệt (`Review required`). |
| **Tài khoản AWS có hạn mức Bedrock = 0 hoặc bị giới hạn tốc độ** | Trung bình | Kiểm tra hạn mức sớm bằng AWS Service Quotas; cô lập lỗi bằng `orchestrator-async-failure-dlq` và cảnh báo SNS; chỉ dùng `MODEL_MODE=mock` cho bài kiểm thử cô lập luồng tạo PR trên GitHub và khôi phục ngay về `MODEL_MODE=bedrock`. |
| **Lộ thông tin bí mật (GitHub PAT / Account ID)** | Cao | Lưu GitHub PAT duy nhất trong SSM `SecureString`, tự động lọc token/khóa trước khi gửi prompt hoặc ghi log, và dùng fine-grained PAT giới hạn quyền trong một kho lưu trữ thử nghiệm riêng. |
| **Vòng lặp xử lý trùng lặp sự cố** | Trung bình | Áp dụng khóa điều kiện DynamoDB theo `incident_id` và trạng thái `pr_create_pending` để ngăn các lần thử lại đồng thời mở nhiều Pull Request trùng nhau. |
| **Phát sinh chi phí AWS ngoài dự kiến** | Thấp | Duy trì kiến trúc 100% Serverless, giới hạn lưu giữ CloudWatch Logs 7 ngày, cấu hình cảnh báo AWS Budgets `$10.00/tháng` và tuân thủ quy trình dọn dẹp tài nguyên sau đánh giá. |
