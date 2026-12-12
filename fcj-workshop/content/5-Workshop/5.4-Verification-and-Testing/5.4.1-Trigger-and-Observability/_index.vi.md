---
title: "Kích hoạt sự cố & Giám sát hạ tầng"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 5.4.1. </b> "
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

3. Mở **CloudWatch → Alarms** trên AWS Console để kiểm tra đủ 8 Alarm với `Actions enabled` đang giám sát lỗi Lambda, hàng đợi lỗi bất đồng bộ, EventBridge và DynamoDB:

![Giao diện AWS CloudWatch Console hiển thị đủ 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)

4. Mở **Amazon EventBridge → Rules** (`us-east-1`) để xác nhận luật `aws-self-healing-agent-demo-alarm-rule` đang ở trạng thái `Enabled` trên `default` event bus:

![Giao diện AWS EventBridge Console hiển thị luật điều hướng đang Enabled](/images/5-workshop/H-LIVE-06_M-06_aws-console-eventbridge-rule.png)

5. Mở **CloudWatch → Log groups** để xác nhận 2 Log Group (`/aws/lambda/aws-self-healing-agent-demo` và `/aws/lambda/aws-self-healing-agent-orchestrator`) đã được tạo với thời gian lưu trữ `1 week`:

![Giao diện AWS CloudWatch Logs hiển thị 2 Log Group với thời gian lưu 1 tuần](/images/5-workshop/H-LIVE-04_M-04_aws-console-log-groups.png)

6. Mở **Amazon SQS → Queues** để xác nhận 2 hàng đợi mã hóa SSE-SQS (`orchestrator-async-failure-dlq` và `orchestrator-eventbridge-dlq`) hoạt động tách biệt hoàn toàn:

![Giao diện AWS SQS Console hiển thị 2 hàng đợi SSE-SQS tách biệt](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)
