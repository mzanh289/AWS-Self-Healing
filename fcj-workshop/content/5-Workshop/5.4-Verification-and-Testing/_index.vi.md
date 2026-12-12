---
title: "Kiểm thử & Bằng chứng"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

#### 1. Kích hoạt sự cố mô phỏng trên Demo Lambda (`M-05`)

Thực thi hàm `aws-self-healing-agent-demo` một lần. Do biến `REQUIRED_BUKET` được cố ý cấu hình sai tên trong Terraform, kết quả trả về `KeyError: 'REQUIRED_BUCKET'` xác nhận kịch bản mô phỏng hoạt động chính xác:

```powershell
aws lambda invoke --function-name aws-self-healing-agent-demo `
  --payload '{}' --cli-binary-format raw-in-base64-out demo_out.json
Get-Content demo_out.json
Remove-Item demo_out.json
```

Xác nhận kết quả chứa `"FunctionError": "Unhandled"` và `"errorType": "KeyError"`:

![Kích hoạt lỗi KeyError thành công trên Demo Lambda](/images/5-workshop/H-LIVE-05_M-05_demo-lambda-error.png)

---

#### 2. Xác minh CloudWatch Alarm, EventBridge, Log Groups và 2 hàng đợi SQS (`M-04`, `M-06`, `M-08`, `M-10`, `M-19`)

1. Sau khoảng 60 giây, truy vấn trạng thái của `aws-self-healing-agent-demo-errors` để xác nhận Alarm đã chuyển từ `OK` sang `ALARM`:

```powershell
aws cloudwatch describe-alarms --alarm-names aws-self-healing-agent-demo-errors `
  --query "MetricAlarms[0].{Name:AlarmName,State:StateValue,Reason:StateReason}"
```

![CloudWatch Alarm chuyển sang trạng thái ALARM](/images/5-workshop/H-LIVE-06_M-06_cloudwatch-alarm-triggered.png)

2. Chạy các lệnh chỉ đọc qua AWS CLI để xác nhận cấu hình thực tế của Orchestrator (`python3.12`, `120s`, `256MB`), bảng DynamoDB (`ENABLED`, `PAY_PER_REQUEST`) và trạng thái của toàn bộ 8 CloudWatch Alarms:

```powershell
aws lambda get-function-configuration --function-name aws-self-healing-agent-orchestrator `
  --query "{State:State,Runtime:Runtime,Handler:Handler,Timeout:Timeout,Memory:MemorySize}"
aws dynamodb describe-table --table-name aws-self-healing-agent-incident-coordination `
  --query "Table.{Status:TableStatus,Encryption:SSEDescription.Status,Billing:BillingModeSummary.BillingMode}"
aws cloudwatch describe-alarms --alarm-name-prefix aws-self-healing-agent `
  --query "MetricAlarms[].{Name:AlarmName,State:StateValue}" --output table
```

![Xác minh qua CLI: Lambda, DynamoDB và đủ 8 Alarms](/images/5-workshop/H-LIVE-04-08-19_M-04-M-08-M-19_resources-and-8-alarms.png)

3. Mở **CloudWatch → Alarms** trên AWS Console để kiểm tra đủ 8 Alarm với `Actions enabled`; đồng thời ghi nhận `aws-self-healing-agent-orchestrator-async-failures` chuyển sang `In alarm` (và gửi email SNS) sau khi Lambda thử lại 2 lần khi gặp lỗi hạn mức Bedrock:

![Giao diện AWS CloudWatch Console hiển thị đủ 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)

4. Mở **Amazon EventBridge → Rules** (`us-east-1`) để xác nhận luật `aws-self-healing-agent-demo-alarm-rule` đang ở trạng thái `Enabled` trên `default` event bus:

![Giao diện AWS EventBridge Console hiển thị luật điều hướng đang Enabled](/images/5-workshop/H-LIVE-06_M-06_aws-console-eventbridge-rule.png)

5. Mở **CloudWatch → Log groups** để xác nhận 2 Log Group (`/aws/lambda/aws-self-healing-agent-demo` và `/aws/lambda/aws-self-healing-agent-orchestrator`) đã được tạo với thời gian lưu trữ `1 week`. Nhật ký Orchestrator ghi nhận đầy đủ các giai đoạn `RECEIVED → VALIDATED → EVIDENCE_COLLECTED` (11 dòng log từ Demo Lambda và 3 tệp GitHub đọc qua `SSM SecureString`):

![Giao diện AWS CloudWatch Logs hiển thị 2 Log Group với thời gian lưu 1 tuần](/images/5-workshop/H-LIVE-04_M-04_aws-console-log-groups.png)

6. Mở **Amazon SQS → Queues** để xác nhận 2 hàng đợi mã hóa SSE-SQS hoạt động tách biệt: `orchestrator-async-failure-dlq` tiếp nhận `1` tin nhắn sau 2 lần retry bất đồng bộ, trong khi `orchestrator-eventbridge-dlq` giữ nguyên `0` tin nhắn:

![Giao diện AWS SQS Console hiển thị 2 hàng đợi SSE-SQS tách biệt](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)

---

#### 3. Kiểm chứng Amazon Bedrock thực tế (`amazon.nova-lite-v1:0`) và mở GitHub Pull Request #2 (`M-14`, `M-17`)

Trên tài khoản AWS có quyền truy cập Amazon Bedrock On-Demand tại `us-east-1`, hàm Orchestrator vận hành hoàn toàn ở chế độ **`MODEL_MODE = "bedrock"`** (`amazon.nova-lite-v1:0`) và hoàn tất trọn vẹn 8 giai đoạn trong **11,5 giây** không phát sinh lỗi hay retry:

1. Mở **CloudWatch → Log groups → `/aws/lambda/aws-self-healing-agent-orchestrator`** và kiểm tra log stream tương ứng (`incident_id: 20261212t132930z-cd4f1b01`). Xác nhận giai đoạn `"stage": "MODEL_INVOKED"` với `"model_mode": "bedrock"`, nối tiếp bởi `MODEL_RESPONSE_VALIDATED`, `BRANCH_CREATED`, `COMMIT_CREATED` và `"stage": "PULL_REQUEST_CREATED"` (`pull/2`):

![CloudWatch Logs xác nhận gọi Amazon Bedrock thực tế và mở thành công Pull Request #2](/images/5-workshop/H-E2E-07_M-17_cloudwatch-orchestrator-bedrock-success.png)

2. Mở **Pull Request #2** (`https://github.com/PhucTien2103/AWS-Self-Healing/pull/2`) trên GitHub. Xác nhận các mục **Incident Summary**, **Root Cause**, **Evidence** và **Proposed Fix** do Amazon Bedrock Nova Lite tự động tổng hợp, trong khi luật bảo vệ nhánh bắt buộc `at least 1 approving review is required` (không tự động merge):

![Trang Conversation của Pull Request #2 do Amazon Bedrock Nova Lite tạo trực tiếp](/images/5-workshop/H-E2E-08_M-17_github-pr2-bedrock-conversation.jpg)

3. Chuyển sang tab **PR #2 → Files changed** để xác nhận bản vá tối thiểu `+1 -1` trên `terraform/demo_lambda.tf` (`- REQUIRED_BUKET` → `+ REQUIRED_BUCKET`) tại nhánh cố định `agent/incident-lambda-env-20261212t132930z-cd4f1b01`:

![Bản vá Terraform +1 -1 chính xác trên terraform/demo_lambda.tf tại PR #2](/images/5-workshop/H-E2E-09_M-17_github-pr2-bedrock-files-changed.png)

---

#### 4. Bảng tổng hợp kết quả kiểm thử

| Mã kiểm thử | Nội dung | Trạng thái | Bằng chứng |
|---|---|---|---|
| `H-OFF-01/02`, `H-PKG-01` | 225 pytest offline, Terraform fmt/validate, SHA-256 ZIP | **PASS** | Mục `5.2` |
| `M-01`, `M-16`, `H-GH-01` | IAM deployer, bảo vệ nhánh & PAT GitHub, SSM `SecureString` | **PASS** | Mục `5.2` |
| `M-02`, `M-03`, `H-APPLY-01` | S3 remote state, lockfile, plan & apply 27 tài nguyên | **PASS** | Mục `5.3` |
| `M-04`, `M-05`, `M-06` | 2 Lambda Python 3.12, lỗi KeyError, Alarm → EventBridge, Log Groups | **PASS** | Mục `5.3`–`5.4` |
| `M-08`, `M-10`, `M-19` | Cô lập SQS DLQ, 2 hàng đợi SSE, 8 Alarms + SNS + Budget | **PASS** | Mục `5.3`–`5.6` |
| `M-14` (`BR-01`) | Gọi Amazon Bedrock Converse thực tế (`amazon.nova-lite-v1:0`, `MODEL_MODE=bedrock`) | **PASS** | Mục `5.4` (`H-E2E-07`) |
| `M-17` | Luồng AWS + Bedrock → mở PR `#2` trên GitHub (`+1 -1`, `Review required`) | **PASS** | Mục `5.4` (`H-E2E-08`, `H-E2E-09`) |
