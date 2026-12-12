---
title: "Kiểm thử & Bằng chứng"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

### Mục tiêu học tập

Sau khi hoàn thành phần này, bạn đã xác minh trực tiếp trên AWS:
- Kích lỗi có kiểm soát trên `Demo Lambda` (`M-05`) và luồng tự động `CloudWatch Alarm` → `EventBridge` → `Orchestrator Lambda` (`M-06`).
- Cấu hình thực tế của 2 Lambda, DynamoDB, đủ **8 CloudWatch Alarms**, email cảnh báo SNS đã xác nhận và **2 hàng đợi SQS mã hóa tách biệt** (`M-04`, `M-08`, `M-10`, `M-19`).
- Chẩn đoán minh bạch nguyên nhân hạn mức Bedrock `0.0` ở cấp tài khoản AWS (`M-14`) và kiểm chứng chạy thật luồng AWS → tự mở **Pull Request #1** trên GitHub (`M-17` qua chế độ `MODEL_MODE=mock`).

---

## 1. Kích hoạt lỗi giả lập trên Demo Lambda (`M-05`)

Gọi hàm `aws-self-healing-agent-demo` đúng 1 lần. Do Terraform cố ý đặt tên biến `REQUIRED_BUKET` trong khi `handler.py` đọc `REQUIRED_BUCKET`, việc trả về `KeyError` chính là **kết quả PASS kỳ vọng**:

```powershell
aws lambda invoke --function-name aws-self-healing-agent-demo `
  --payload '{}' --cli-binary-format raw-in-base64-out demo_out.json
Get-Content demo_out.json
Remove-Item demo_out.json
```

**Kết quả kỳ vọng:** `"FunctionError": "Unhandled"`, `"errorType": "KeyError"`, `"errorMessage": "'REQUIRED_BUCKET'"`.

![Kích lỗi giả lập KeyError thành công trên Demo Lambda](/images/5-workshop/H-LIVE-05_M-05_demo-lambda-error.png)

---

## 2. Xác minh Alarm, EventBridge & Tài nguyên vận hành (`M-04`, `M-06`, `M-08`, `M-10`, `M-19`)

Đợi ~60 giây để chỉ số `AWS/Lambda` `Errors` vượt ngưỡng `>= 1`, sau đó chạy lệnh kiểm tra trạng thái Alarm và tài nguyên sống trên AWS:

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

### Kết quả thực tế đã quan sát

- **`M-06` (Alarm & Điều hướng):** `aws-self-healing-agent-demo-errors` chuyển từ `OK → ALARM`, EventBridge gọi thành công Orchestrator (`0` tin nhắn lỗi ở `eventbridge-dlq`), và Orchestrator ghi log `RECEIVED → VALIDATED → EVIDENCE_COLLECTED` (đọc 11 dòng log Demo + tải 3 tệp GitHub trong allowlist bằng `SSM SecureString`).
- **`M-08` & `M-10` (Retry & Tách biệt 2 hàng đợi SQS):** Khi Bedrock trả về `ValidationException`, Lambda tự động thử lại 2 lần rồi đẩy sự kiện sang `orchestrator-async-failure-dlq` (`1` tin nhắn khả dụng), kích hoạt chuông `aws-self-healing-agent-orchestrator-async-failures` (`In alarm`) và gửi email cảnh báo SNS về hộp thư thật, trong khi `eventbridge-dlq` vẫn ở `0` tin nhắn (`OK`).

![CloudWatch Alarm chuyển sang trạng thái ALARM](/images/5-workshop/H-LIVE-06_M-06_cloudwatch-alarm-triggered.png)
![Xác minh qua CLI: Lambda, DynamoDB và đủ 8 Alarms](/images/5-workshop/H-LIVE-04-08-19_M-04-M-08-M-19_resources-and-8-alarms.png)
![Giao diện AWS CloudWatch Console hiển thị đủ 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)
![Giao diện AWS SQS Console hiển thị 2 hàng đợi SSE-SQS tách biệt](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)

---

## 3. Ghi nhận Quota Bedrock (`M-14`) & Kiểm chứng mở Pull Request thật (`M-17`)

{{% notice note %}}
**Ghi nhận trung thực (`M-14`):** Chạy lệnh `aws service-quotas list-service-quotas --service-code bedrock --region us-east-1` xác nhận toàn bộ hạn mức `On-demand` cho `Amazon Nova Lite` (`requests/phút`, `tokens/phút`, `max tokens/ngày`) đều đang bị đặt bằng **`0.0`** trên tài khoản lab (`AWS Support Case 179701500300797` tạm thời từ chối tự động do lịch sử tài khoản mới). Vì vậy `M-14` (gọi Bedrock thật) được ghi nhận chính xác là **`BLOCKED (AWS Account Quota = 0.0)`**.
{{% /notice %}}

Để kiểm chứng toàn vẹn luồng thật **AWS → Mở Pull Request trên GitHub** mà không sai lệch trạng thái Bedrock:

1. Chuyển tạm `MODEL_MODE = "mock"` trên `aws-self-healing-agent-orchestrator` (giữ nguyên toàn bộ 18 biến môi trường) và kích lỗi `Demo Lambda` 1 lần.
2. Sau ~1–2 phút, toàn bộ dây chuyền thật trên AWS (`Demo Lambda → CloudWatch Alarm → EventBridge → Orchestrator → Khóa DynamoDB → SSM Token → Bộ kiểm duyệt Patch → GitHub API`) tự động mở **Pull Request #1** (`fix(aws-self-healing-agent-demo): align environment variable (20261212t041821z-eebb2471)`) trên `PhucTien2103/AWS-Self-Healing` với:
   - Nhánh chuẩn: `agent/incident-lambda-env-20261212t041821z-eebb2471` → `main`
   - Bản vá `+1 -1` chính xác trên `terraform/demo_lambda.tf`: `- REQUIRED_BUKET` → `+ REQUIRED_BUCKET`
   - Trạng thái: `Open` / `Review required` (bắt buộc người duyệt, tuyệt đối không tự merge).
3. Khôi phục ngay `MODEL_MODE = "bedrock"` để cấu hình Lambda trên AWS khớp 100% với code Terraform.

![Pull Request #1 do AWS Lambda tự mở trên GitHub (chế độ mock)](/images/5-workshop/H-LIVE-17_M-17_github-pr-list-mock-mode.png)
![Bản vá +1 -1 chuẩn xác trên terraform/demo_lambda.tf](/images/5-workshop/H-LIVE-17_M-17_github-pr-diff-mock-mode.png)

---

## 4. Bảng tổng hợp kết quả kiểm thử

| Mã kiểm thử | Phạm vi | Trạng thái | Bằng chứng |
|---|---|---|---|
| `H-OFF-01/02`, `H-PKG-01` | 225 pytest offline, Terraform fmt/validate, SHA-256 ZIP | **PASS** | Đã lưu (`5.2`) |
| `M-01`, `M-16`, `H-GH-01` | IAM deployer, khóa nhánh & PAT GitHub, SSM `SecureString` | **PASS** | Đã lưu (`5.2`) |
| `M-02`, `M-03`, `H-APPLY-01` | S3 remote state, khóa lockfile, plan & apply 27 tài nguyên | **PASS** | Đã lưu (`5.3`) |
| `M-04`, `M-05`, `M-06` | 2 Lambda Python 3.12, kích lỗi KeyError, Alarm → EventBridge | **PASS** | Đã lưu (`5.3`–`5.4`) |
| `M-08`, `M-10`, `M-19` | 2 lần retry → SQS failure DLQ, 2 hàng đợi SSE, 8 Alarms + SNS | **PASS** | Đã lưu (`5.3`–`5.4`) |
| `M-14` (`BR-01`) | Gọi Amazon Bedrock Converse (`amazon.nova-lite-v1:0`) | **BLOCKED** | Quota On-Demand AWS = `0.0` |
| `M-17` | Luồng AWS → mở PR `#1` trên GitHub (`+1 -1`, `Review required`) | **PASS (Mock Mode)** | Đã lưu (`5.4`); đã trả `MODEL_MODE=bedrock` |
