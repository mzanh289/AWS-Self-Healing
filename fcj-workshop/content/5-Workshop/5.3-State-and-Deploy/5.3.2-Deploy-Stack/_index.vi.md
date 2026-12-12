---
title: "Kiểm duyệt Plan & Triển khai 27 tài nguyên AWS"
date: 2026-12-12
weight: 2
chapter: false
pre: " <b> 5.3.2. </b> "
---

#### 1. Tạo và kiểm duyệt bản kế hoạch Terraform Plan (`M-03`)

Tạo tệp kế hoạch thực thi `deployment-lab.tfplan` để kiểm duyệt trước khi áp dụng lên AWS:

```powershell
terraform -chdir=terraform plan -out="deployment-lab.tfplan"
```

Kiểm tra dòng tổng kết hiển thị `Plan: 27 to add, 0 to change, 0 to destroy.`, không có giá trị bí mật trong phần đầu ra và khóa S3 state được giải phóng bình thường:

![Bản kế hoạch Terraform Plan: 27 tài nguyên sẽ được tạo](/images/5-workshop/H-PLAN-01_M-03_terraform-plan.png)

---

#### 2. Triển khai đủ 27 tài nguyên Serverless (`H-APPLY-01`)

Áp dụng đúng tệp kế hoạch đã kiểm duyệt:

```powershell
terraform -chdir=terraform apply "deployment-lab.tfplan"
```

| Nhóm | Tài nguyên AWS đã triển khai |
|---|---|
| Compute & IAM | 2 hàm Lambda Python 3.12 (`demo`, `orchestrator`), 2 IAM role/policy, cấu hình retry bất đồng bộ (2 lần, 3600s), quyền gọi từ EventBridge |
| Giám sát & Chi phí | 2 CloudWatch Log Groups (lưu 7 ngày), 8 CloudWatch Alarms, 1 SNS Topic + đăng ký Email, 1 AWS Budget (`$10/tháng`) |
| Sự kiện & Hàng đợi | 1 EventBridge Rule + Target, 2 hàng đợi SQS có mã hóa (`eventbridge-dlq`, `async-failure-dlq`, bật `prevent_destroy`), SQS queue policy |
| Điều phối | 1 bảng DynamoDB on-demand (`aws-self-healing-agent-incident-coordination`, SSE, TTL, `prevent_destroy`) |

Xác nhận đầu ra báo `Apply complete! Resources: 27 added, 0 changed, 0 destroyed.`:

![Triển khai thành công 27/27 tài nguyên AWS (đã che Account ID)](/images/5-workshop/H-APPLY-01_terraform-apply.png)

---

#### 3. Xác nhận SNS và kiểm tra tài nguyên trên AWS Console (`M-03`, `M-04`, `M-19`)

1. Mở hộp thư vận hành, tìm email **AWS Notification - Subscription Confirmation** và chọn **Confirm subscription** đến khi hiển thị `Subscription confirmed!`:

![Xác nhận đăng ký nhận email cảnh báo SNS thành công](/images/5-workshop/H-LIVE-19_M-19_sns-confirmed.png)

2. Truy cập **AWS Console → Lambda → Functions (`us-east-1`)** để xác nhận cả 2 hàm Python 3.12 (`aws-self-healing-agent-demo` và `aws-self-healing-agent-orchestrator`) đã được triển khai thành công:

![Giao diện AWS Lambda Console hiển thị đủ 2 hàm Python 3.12](/images/5-workshop/H-LIVE-04_M-04_aws-console-lambdas.png)

3. Truy cập **AWS Console → IAM → Roles** và kiểm tra đủ 2 IAM Role phân quyền tối thiểu (`aws-self-healing-agent-demo-role` và `aws-self-healing-agent-orchestrator-role`) với trusted entity là `AWS Service: lambda`:

![Giao diện AWS IAM Console hiển thị đủ 2 Role thực thi của Demo và Orchestrator](/images/5-workshop/H-LIVE-03_M-03_aws-console-iam-roles.png)
