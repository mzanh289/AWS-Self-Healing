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

#### 3. Kiểm tra hạn mức Bedrock (`M-14`) và kiểm chứng mở Pull Request thực tế (`M-17`)

{{% notice note %}}
Kết quả chạy `aws service-quotas list-service-quotas --service-code bedrock --region us-east-1` cho thấy toàn bộ hạn mức `On-demand` của `Amazon Nova Lite` trên tài khoản thực hành đều bằng `0.0` (`AWS Support Case 179701500300797` tạm thời chưa được phê duyệt do lịch sử tài khoản mới). Do đó, hạng mục `M-14` (gọi Bedrock trực tiếp) được ghi nhận là `BLOCKED (AWS Account Quota = 0.0)`.
{{% /notice %}}

Để tiếp tục kiểm chứng luồng thực thi từ AWS tới thao tác tạo Pull Request trên GitHub:

1. Chuyển tạm thời biến môi trường `MODEL_MODE = "mock"` trên `aws-self-healing-agent-orchestrator` (giữ nguyên toàn bộ 18 biến môi trường) và kích hoạt `aws-self-healing-agent-demo` một lần.
2. Sau 1–2 phút, mở tab **Pull requests** của kho `PhucTien2103/AWS-Self-Healing`. Xác nhận **Pull Request #1** (`fix(aws-self-healing-agent-demo): align environment variable (20261212t041821z-eebb2471)`) được tạo tự động với trạng thái `Review required` (không tự động merge):

![Pull Request #1 do AWS Lambda tự mở trên GitHub (chế độ mock)](/images/5-workshop/H-LIVE-17_M-17_github-pr-list-mock-mode.png)

3. Mở **PR #1 → Files changed** để kiểm tra bản vá `+1 -1` chính xác trên `terraform/demo_lambda.tf` (`- REQUIRED_BUKET` → `+ REQUIRED_BUCKET`) tại nhánh `agent/incident-lambda-env-20261212t041821z-eebb2471`, sau đó khôi phục ngay `MODEL_MODE` về `"bedrock"`:

![Bản vá +1 -1 chính xác trên terraform/demo_lambda.tf](/images/5-workshop/H-LIVE-17_M-17_github-pr-diff-mock-mode.png)

---

#### 4. Bảng tổng hợp kết quả kiểm thử

| Mã kiểm thử | Nội dung | Trạng thái | Bằng chứng |
|---|---|---|---|
| `H-OFF-01/02`, `H-PKG-01` | 225 pytest offline, Terraform fmt/validate, SHA-256 ZIP | **PASS** | Mục `5.2` |
| `M-01`, `M-16`, `H-GH-01` | IAM deployer, bảo vệ nhánh & PAT GitHub, SSM `SecureString` | **PASS** | Mục `5.2` |
| `M-02`, `M-03`, `H-APPLY-01` | S3 remote state, lockfile, plan & apply 27 tài nguyên | **PASS** | Mục `5.3` |
| `M-04`, `M-05`, `M-06` | 2 Lambda Python 3.12, lỗi KeyError, Alarm → EventBridge, Log Groups | **PASS** | Mục `5.3`–`5.4` |
| `M-08`, `M-10`, `M-19` | 2 lần retry → SQS failure DLQ, 2 hàng đợi SSE, 8 Alarms + SNS + Budget | **PASS** | Mục `5.3`–`5.6` |
| `M-14` (`BR-01`) | Gọi Amazon Bedrock Converse (`amazon.nova-lite-v1:0`) | **BLOCKED** | Hạn mức On-Demand AWS = `0.0` |
| `M-17` | Luồng AWS → mở PR `#1` trên GitHub (`+1 -1`, `Review required`) | **PASS (Mock Mode)** | Mục `5.4` (đã khôi phục `MODEL_MODE=bedrock`) |
