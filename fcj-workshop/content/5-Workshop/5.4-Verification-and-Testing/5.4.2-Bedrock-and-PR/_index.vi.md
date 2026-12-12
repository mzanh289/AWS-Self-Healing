---
title: "Amazon Bedrock thực tế & GitHub PR #2"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.4.2. </b> "
---

#### 1. Video Demo chạy thực tế đầu-cuối (Live Demo)

Video ghi hình trực tiếp quá trình vận hành thực tế trên AWS (`us-east-1`) với **`MODEL_MODE = "bedrock"`** (`amazon.nova-lite-v1:0`):

{{< youtube ckeLggEkzhs >}}

*Liên kết trực tiếp: [Xem Video Demo trên YouTube (`https://youtu.be/ckeLggEkzhs`)](https://youtu.be/ckeLggEkzhs)*

- [`00:00`](https://youtu.be/ckeLggEkzhs?t=0) — Trạng thái ban đầu các CloudWatch Alarms (`OK`)
- [`00:14`](https://youtu.be/ckeLggEkzhs?t=14) — Kích hoạt lỗi `KeyError` trên `Demo Lambda`
- [`01:31`](https://youtu.be/ckeLggEkzhs?t=91) — CloudWatch Alarm tự động chuyển sang trạng thái `In alarm`
- [`02:47`](https://youtu.be/ckeLggEkzhs?t=167) — Nhật ký CloudWatch Logs của Orchestrator (`MODEL_INVOKED: bedrock` → `PULL_REQUEST_CREATED`)
- [`03:21`](https://youtu.be/ckeLggEkzhs?t=201) — GitHub Pull Request tự động (`Review required`, phân tích từ Amazon Bedrock)
- [`04:56`](https://youtu.be/ckeLggEkzhs?t=296) — Kiểm tra bản vá Terraform `+1 / -1` và cơ chế phê duyệt thủ công

---

#### 2. Kiểm chứng Amazon Bedrock thực tế (`amazon.nova-lite-v1:0`) và mở GitHub Pull Request #2 (`M-14`, `M-17`)

Trên tài khoản AWS có quyền truy cập Amazon Bedrock On-Demand tại `us-east-1`, hàm Orchestrator vận hành hoàn toàn ở chế độ **`MODEL_MODE = "bedrock"`** (`amazon.nova-lite-v1:0`) và hoàn tất trọn vẹn 8 giai đoạn trong **11,5 giây** không phát sinh lỗi hay retry:

1. Mở **CloudWatch → Log groups → `/aws/lambda/aws-self-healing-agent-orchestrator`** và kiểm tra log stream tương ứng (`incident_id: 20261212t132930z-cd4f1b01`). Xác nhận giai đoạn `"stage": "MODEL_INVOKED"` với `"model_mode": "bedrock"`, nối tiếp bởi `MODEL_RESPONSE_VALIDATED`, `BRANCH_CREATED`, `COMMIT_CREATED` và `"stage": "PULL_REQUEST_CREATED"` (`pull/2`):

![CloudWatch Logs xác nhận gọi Amazon Bedrock thực tế và mở thành công Pull Request #2](/images/5-workshop/H-E2E-07_M-17_cloudwatch-orchestrator-bedrock-success.png)

2. Mở **Pull Request #2** (`https://github.com/PhucTien2103/AWS-Self-Healing/pull/2`) trên GitHub. Xác nhận các mục **Incident Summary**, **Root Cause**, **Evidence** và **Proposed Fix** do Amazon Bedrock Nova Lite tự động tổng hợp, trong khi luật bảo vệ nhánh bắt buộc `at least 1 approving review is required` (không tự động merge):

![Trang Conversation của Pull Request #2 do Amazon Bedrock Nova Lite tạo trực tiếp](/images/5-workshop/H-E2E-08_M-17_github-pr2-bedrock-conversation.jpg)

3. Chuyển sang tab **PR #2 → Files changed** để xác nhận bản vá tối thiểu `+1 -1` trên `terraform/demo_lambda.tf` (`- REQUIRED_BUKET` → `+ REQUIRED_BUCKET`) tại nhánh cố định `agent/incident-lambda-env-20261212t132930z-cd4f1b01`:

![Bản vá Terraform +1 -1 chính xác trên terraform/demo_lambda.tf tại PR #2](/images/5-workshop/H-E2E-09_M-17_github-pr2-bedrock-files-changed.png)

---

#### 3. Bảng tổng hợp kết quả kiểm thử

| Mã kiểm thử | Nội dung | Trạng thái | Bằng chứng |
|---|---|---|---|
| `H-OFF-01/02`, `H-PKG-01` | 225 pytest offline, Terraform fmt/validate, SHA-256 ZIP | **PASS** | Mục `5.2` |
| `M-01`, `M-16`, `H-GH-01` | IAM deployer, bảo vệ nhánh & PAT GitHub, SSM `SecureString` | **PASS** | Mục `5.2` |
| `M-02`, `M-03`, `H-APPLY-01` | S3 remote state, lockfile, plan & apply 27 tài nguyên | **PASS** | Mục `5.3.1`–`5.3.2` |
| `M-04`, `M-05`, `M-06` | 2 Lambda Python 3.12, lỗi KeyError, Alarm → EventBridge, Log Groups | **PASS** | Mục `5.3.2`–`5.4.1` |
| `M-08`, `M-10`, `M-19` | Cô lập SQS DLQ, 2 hàng đợi SSE, 8 Alarms + SNS + Budget | **PASS** | Mục `5.4.1`–`5.6` |
| `M-14` (`BR-01`) | Gọi Amazon Bedrock Converse thực tế (`amazon.nova-lite-v1:0`, `MODEL_MODE=bedrock`) | **PASS** | Mục `5.4.2` (`H-E2E-07`) |
| `M-17` | Luồng AWS + Bedrock → mở PR `#2` trên GitHub (`+1 -1`, `Review required`) | **PASS** | Mục `5.4.2` (`H-E2E-08`, `H-E2E-09`) |
