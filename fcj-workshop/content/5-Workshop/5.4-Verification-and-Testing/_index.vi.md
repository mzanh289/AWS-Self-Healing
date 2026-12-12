---
title: "Kiểm thử & Bằng chứng"
date: 2026-12-12
weight: 4
chapter: false
pre: " <b> 5.4. </b> "
---

## 1. Kích hoạt lỗi giả lập trên Demo Lambda (`M-05`)

Gọi hàm `aws-self-healing-agent-demo` đúng 1 lần để tạo ra lỗi có chủ đích `KeyError: 'REQUIRED_BUCKET'`:

```powershell
aws lambda invoke --function-name aws-self-healing-agent-demo --payload '{}' --cli-binary-format raw-in-base64-out demo_out.json; Get-Content demo_out.json; Remove-Item demo_out.json
```

![Kích lỗi giả lập KeyError thành công trên Demo Lambda](/images/5-workshop/H-LIVE-05_M-05_demo-lambda-error.png)

---

## 2. Xác minh CloudWatch Alarm, EventBridge & 2 Hàng đợi SQS (`M-06`, `M-08`, `M-10`, `M-19`)

Sau khoảng 1 phút, chuông `aws-self-healing-agent-demo-errors` chuyển sang `ALARM`, EventBridge gọi `Orchestrator Lambda` (`0` tin nhắn lỗi ở EventBridge DLQ), và toàn bộ 8 Alarms, DynamoDB cùng 2 hàng đợi SQS mã hóa đều được xác minh trực tiếp:

![CloudWatch Alarm chuyển sang trạng thái ALARM](/images/5-workshop/H-LIVE-06_M-06_cloudwatch-alarm-triggered.png)
![Xác minh qua CLI: Lambda, DynamoDB và đủ 8 Alarms](/images/5-workshop/H-LIVE-04-08-19_M-04-M-08-M-19_resources-and-8-alarms.png)
![Giao diện AWS CloudWatch Console hiển thị đủ 8 Alarms](/images/5-workshop/H-LIVE-19_M-19_aws-console-8-alarms.png)
![Giao diện AWS SQS Console hiển thị 2 hàng đợi SSE-SQS tách biệt](/images/5-workshop/H-LIVE-10_M-10_aws-console-sqs-queues.png)

---

## 3. Ghi nhận Quota Bedrock (`M-14`) & Kiểm chứng mở Pull Request thật (`M-17`)

{{% notice note %}}
**Ghi nhận trung thực (`M-14`):** Kiểm tra trực tiếp bằng `aws service-quotas list-service-quotas --service-code bedrock --region us-east-1` cho thấy toàn bộ hạn mức `On-demand` của Amazon Nova Lite trên tài khoản lab đang là `0.0` (`AWS Support Case 179701500300797` tạm thời từ chối do lịch sử tài khoản mới). Do đó, `M-14` (gọi Bedrock thật) được ghi nhận là `BLOCKED (AWS Account Quota = 0.0)`.
{{% /notice %}}

Để kiểm chứng toàn bộ luồng thật từ AWS → mở Pull Request trên GitHub một cách minh bạch, biến `MODEL_MODE` được chuyển tạm sang chế độ `"mock"` có sẵn trong mã nguồn, kích lỗi `Demo Lambda` 1 lần, và toàn bộ dây chuyền thật trên AWS đã tự động tạo **Pull Request #1** trên `PhucTien2103/AWS-Self-Healing` (`Review required`, không tự merge). Ngay sau đó, `MODEL_MODE` đã được khôi phục về `"bedrock"` nguyên bản.

![Pull Request #1 do AWS Lambda tự mở trên GitHub (chế độ mock)](/images/5-workshop/H-LIVE-17_M-17_github-pr-list-mock-mode.png)
![Bản vá +1 -1 chuẩn xác trên terraform/demo_lambda.tf](/images/5-workshop/H-LIVE-17_M-17_github-pr-diff-mock-mode.png)
