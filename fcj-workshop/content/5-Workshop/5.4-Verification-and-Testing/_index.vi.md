---
title: "Kiểm thử & Bằng chứng"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

#### 1. Gọi thử Demo Lambda để tạo lỗi (`M-05`)

Chạy lệnh gọi hàm `aws-self-healing-agent-demo` 1 lần. Do biến `REQUIRED_BUKET` được cố ý viết sai trong Terraform, kết quả trả về `KeyError: 'REQUIRED_BUCKET'` là đúng như mong đợi:

```powershell
aws lambda invoke --function-name aws-self-healing-agent-demo `
  --payload '{}' --cli-binary-format raw-in-base64-out demo_out.json
Get-Content demo_out.json
Remove-Item demo_out.json
```

![Kích lỗi giả lập KeyError thành công trên Demo Lambda](/images/5-workshop/H-LIVE-05_M-05_demo-lambda-error.png)

---

#### 2. Kiểm tra CloudWatch Alarm, EventBridge và 2 hàng đợi SQS (`M-04`, `M-06`, `M-08`, `M-10`, `M-19`)

Đợi khoảng 1 phút rồi chạy các lệnh kiểm tra trạng thái Alarm và tài nguyên thực tế trên AWS:

```powershell
aws cloudwatch describe-alarms --alarm-names aws-self-healing-agent-demo-errors `
  --query "MetricAlarms[0].{Name:AlarmName,State:StateValue,Reason:StateReason}"
aws lambda get-function-configuration --function-name aws-self-healing-agent-orchestrator `
  --query "{State:State,Runtime:Runtime,Handler:Handler,Timeout:Timeout,Memory:MemorySize}"
aws dynamodb describe-table --table-name aws-self-healing-agent-incident-coordination `
  --query "Table.{Status:TableStatus,Encryption:SSEDescription.Status,Billing:BillingModeSummary.BillingMode}"
aws cloudwatch describe-alarms --alarm-name-prefix aws-self-healing-agent `
  --query "MetricAlarms[].{Name:AlarmName,State:StateValue}" --output table
```

Kết quả quan sát thực tế:
+ `aws-self-healing-agent-demo-errors` chuyển từ `OK` sang `ALARM`, EventBridge gọi sang `Orchestrator Lambda` thành công (`0` tin nhắn lỗi ở `eventbridge-dlq`).
+ Log của Orchestrator ghi đủ `RECEIVED → VALIDATED → EVIDENCE_COLLECTED` (đọc 11 dòng log Demo + tải 3 file từ GitHub qua `SSM SecureString`).
+ Khi Bedrock báo `ValidationException`, Lambda tự thử lại 2 lần rồi đẩy sự kiện vào `orchestrator-async-failure-dlq` (`1` tin nhắn khả dụng), làm bật chuông `orchestrator-async-failures` và gửi email cảnh báo SNS về hộp thư thật trong khi `eventbridge-dlq` vẫn là `0` tin nhắn (`OK`).

![CloudWatch Alarm chuyển sang trạng thái ALARM](/images/5-workshop/H-LIVE-06_M-06_cloudwatch-alarm-triggered.png)
![Xác minh qua CLI: Lambda, DynamoDB và đủ 8 Alarms](/images/5-workshop/H-LIVE-04-08-19_M-04-M-08-M-19_resources-and-8-alarms.png)
![Giao diện AWS CloudWatch Console hiển thị đủ 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)
![Giao diện AWS SQS Console hiển thị 2 hàng đợi SSE-SQS tách biệt](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)

---

#### 3. Kiểm tra quota Bedrock (`M-14`) và test mở Pull Request thật (`M-17`)

{{% notice note %}}
Khi kiểm tra bằng `aws service-quotas list-service-quotas --service-code bedrock --region us-east-1`, toàn bộ hạn mức `On-demand` của `Amazon Nova Lite` trên tài khoản lab đều đang bằng `0.0` (`AWS Support Case 179701500300797` tạm thời từ chối do lịch sử tài khoản mới). Vì vậy mục `M-14` (gọi Bedrock thật) được ghi nhận là `BLOCKED (AWS Account Quota = 0.0)`.
{{% /notice %}}

Để kiểm chứng nốt luồng chạy thật từ AWS sang mở Pull Request trên GitHub:
1. Đổi tạm biến `MODEL_MODE = "mock"` trên `aws-self-healing-agent-orchestrator` (giữ nguyên toàn bộ 18 biến môi trường) và gọi `aws-self-healing-agent-demo` 1 lần.
2. Sau 1–2 phút, hệ thống trên AWS tự tạo **Pull Request #1** (`fix(aws-self-healing-agent-demo): align environment variable (20261212t041821z-eebb2471)`) trên `PhucTien2103/AWS-Self-Healing`:
   + Nhánh: `agent/incident-lambda-env-20261212t041821z-eebb2471` → `main`
   + Diff trên `terraform/demo_lambda.tf`: `- REQUIRED_BUKET` → `+ REQUIRED_BUCKET` (`+1 -1`)
   + Trạng thái: `Open` / `Review required` (không tự merge).
3. Đổi `MODEL_MODE` về lại `"bedrock"` ngay sau khi test xong để khớp cấu hình Terraform.

![Pull Request #1 do AWS Lambda tự mở trên GitHub (chế độ mock)](/images/5-workshop/H-LIVE-17_M-17_github-pr-list-mock-mode.png)
![Bản vá +1 -1 chuẩn xác trên terraform/demo_lambda.tf](/images/5-workshop/H-LIVE-17_M-17_github-pr-diff-mock-mode.png)

---

#### 4. Bảng tổng hợp kết quả kiểm thử

| Mã kiểm thử | Nội dung | Trạng thái | Bằng chứng |
|---|---|---|---|
| `H-OFF-01/02`, `H-PKG-01` | 225 pytest offline, Terraform fmt/validate, SHA-256 ZIP | **PASS** | Mục `5.2` |
| `M-01`, `M-16`, `H-GH-01` | IAM deployer, khóa nhánh & PAT GitHub, SSM `SecureString` | **PASS** | Mục `5.2` |
| `M-02`, `M-03`, `H-APPLY-01` | S3 remote state, lockfile, plan & apply 27 tài nguyên | **PASS** | Mục `5.3` |
| `M-04`, `M-05`, `M-06` | 2 Lambda Python 3.12, lỗi KeyError, Alarm → EventBridge | **PASS** | Mục `5.3`–`5.4` |
| `M-08`, `M-10`, `M-19` | 2 lần retry → SQS failure DLQ, 2 hàng đợi SSE, 8 Alarms + SNS | **PASS** | Mục `5.3`–`5.4` |
| `M-14` (`BR-01`) | Gọi Amazon Bedrock Converse (`amazon.nova-lite-v1:0`) | **BLOCKED** | Quota On-Demand AWS = `0.0` |
| `M-17` | Luồng AWS → mở PR `#1` trên GitHub (`+1 -1`, `Review required`) | **PASS (Mock Mode)** | Mục `5.4` (đã trả `MODEL_MODE=bedrock`) |
