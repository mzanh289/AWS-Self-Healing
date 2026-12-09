# Hướng dẫn dọn dẹp tài nguyên (Cleanup Guide)

Sau khi hoàn thành kiểm thử và thu thập đầy đủ ảnh/video minh chứng theo `workshop/evidence-checklist.md`, hãy xóa toàn bộ tài nguyên AWS và thu hồi GitHub token dùng cho bài lab để tránh phát sinh chi phí ngoài ý muốn.

> **Lưu ý:** Không có lệnh `terraform destroy` nào được chạy tự động trong repository này. Bạn tự chạy các bước dưới đây trên môi trường có cấu hình AWS CLI và Terraform.

---

## Bước 1: Hủy toàn bộ hạ tầng bằng Terraform

Chạy từ thư mục gốc repository (`d:\Project\AWS Self-Healing`):

```powershell
terraform -chdir=terraform destroy
```

Xem kỹ danh sách tài nguyên bị xóa (2 Lambda functions, 2 IAM roles & policies, 2 CloudWatch Log Groups, 1 CloudWatch Alarm, 1 EventBridge Rule & Target, 1 SSM Parameter) rồi nhập `yes` để xác nhận.

---

## Bước 2: Kiểm tra thủ công các tài nguyên có thể còn sót trên AWS

Ngay cả khi `terraform destroy` báo thành công, vẫn nên kiểm tra thủ công trong AWS Console hoặc AWS CLI:

1. **CloudWatch Log Groups:**
   ```powershell
   aws logs describe-log-groups `
     --log-group-name-prefix "/aws/lambda/aws-self-healing-agent" `
     --region us-east-1
   ```
   Nếu còn log group sót lại (ví dụ do từng chạy thủ công trước đó), xóa bằng:
   ```powershell
   aws logs delete-log-group --log-group-name "/aws/lambda/aws-self-healing-agent-demo" --region us-east-1
   aws logs delete-log-group --log-group-name "/aws/lambda/aws-self-healing-agent-orchestrator" --region us-east-1
   ```

2. **SSM Parameter Store:**
   Kiểm tra xem tham số `/aws-self-healing-agent/github-token` đã bị xóa chưa:
   ```powershell
   aws ssm describe-parameters `
     --parameter-filters "Key=Name,Values=/aws-self-healing-agent/github-token" `
     --region us-east-1
   ```
   Nếu vẫn tồn tại, xóa thủ công:
   ```powershell
   aws ssm delete-parameter --name "/aws-self-healing-agent/github-token" --region us-east-1
   ```

3. **Lambda, CloudWatch Alarm, EventBridge, IAM:**
   Mở AWS Console tại đúng `var.aws_region` (và IAM Global) để xác nhận không còn function `*-demo`, `*-orchestrator`, alarm `*-demo-errors`, rule `*-demo-alarm-rule` hoặc IAM role `*-demo-role`, `*-orchestrator-role`.

---

## Bước 3: Thu hồi / Xoay vòng GitHub Token và dọn dẹp GitHub

1. Truy cập **GitHub Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens**.
2. **Revoke** (thu hồi) hoặc xóa token đã tạo riêng cho bài lab.
3. Trên repository GitHub của bạn, đóng (Close) Pull Request demo và xóa nhánh `agent/incident-lambda-env-<incident-id>` nếu không cần lưu lại làm minh chứng lâu dài.

---

## Bước 4: Xóa tệp tạm cục bộ và kiểm tra Billing

1. Nếu bạn có tạo tệp tạm như `response.json` khi test AWS CLI hoặc giữ `terraform/terraform.tfvars`, hãy kiểm tra không để sót token nhạy cảm. Lưu ý tệp `terraform/terraform.tfvars`, `*.tfstate` và `.builds/` đã được liệt kê trong `.gitignore`.
2. Sau 24–48 giờ, kiểm tra **AWS Billing & Cost Management -> Bills / Cost Explorer** để xác nhận không có chi phí tiếp diễn ngoài dự kiến.
