# Điều kiện tiên quyết (Prerequisites)

Tài liệu này liệt kê các công cụ, tài khoản và quyền hạn cần chuẩn bị trước khi triển khai và kiểm thử MVP **PR-Based AWS Self-Healing Agent**.

---

## 1. Công cụ trên máy trạm

| Công cụ | Phiên bản khuyến nghị | Mục đích |
|---|---|---|
| **Python** | `3.12` (tương thích runtime AWS Lambda `python3.12`; cũng chạy được unit test local trên Python 3.12+) | Chạy unit test `pytest`, kiểm tra syntax/compileall |
| **pip / venv** | Đi kèm Python | Cài đặt `requirements-dev.txt` (`pytest`, `boto3`) |
| **Terraform CLI** | `>= 1.6.0` | Định dạng, kiểm tra và triển khai hạ tầng AWS trong `terraform/` |
| **AWS CLI** | `v2` | Nạp GitHub token vào SSM Parameter Store, gọi test Demo Lambda và đọc log |
| **Git** | Mới nhất | Clone repository và kiểm tra branch/PR |

---

## 2. Tài khoản AWS và quyền của người triển khai

Bạn cần một tài khoản AWS và thông tin xác thực AWS CLI/Terraform qua cơ chế được tổ chức phê duyệt (ví dụ IAM Identity Center/SSO). **Không lưu access key trong repository, `.tfvars`, shell script hoặc log.** Quyền của người/role chạy Terraform là quyền triển khai hạ tầng; đây là identity riêng, không phải execution role mà Lambda sử dụng lúc chạy.

Cấp quyền theo stack và vòng đời cần thiết (plan/apply/destroy), không dùng `AdministratorAccess`, `lambda:*`, `logs:*`, `cloudwatch:*`, `events:*`, `iam:*` hay quyền quản trị toàn tài khoản làm hướng dẫn mặc định. Nhóm API cần được đối chiếu với Terraform/provider version và chính sách của account trước khi cấp, thường gồm:

- Lambda: tạo/cập nhật/xóa function và resource permission cho đúng hai Lambda của dự án.
- IAM: tạo/xóa hai execution role và inline policy của chúng; đọc thông tin role/policy cần cho Terraform refresh.
- CloudWatch Logs và Alarms: tạo/cập nhật/xóa đúng hai log group và alarm của dự án.
- EventBridge: tạo/cập nhật/xóa rule/target của dự án.
- SSM Parameter Store: tạo/cập nhật/xóa đúng parameter name; parameter value ban đầu chỉ là placeholder.
- Các thao tác đọc trạng thái cần cho Terraform plan/refresh, gồm `sts:GetCallerIdentity` và các API `Describe`/`Get` tương ứng.

Ưu tiên giới hạn resource ARN theo tên/prefix riêng của dự án, region và account khi API hỗ trợ. Một số API tạo resource chưa có ARN trước khi tạo hoặc API `Describe` có thể không hỗ trợ resource-level permission; nếu buộc phải dùng `Resource: "*"`, chỉ dùng cho đúng action không hỗ trợ scope, giới hạn bằng condition phù hợp khi có thể và ghi rõ lý do. Đây không phải giấy phép dùng wildcard action.

`iam:PassRole` là quyền nhạy cảm: chỉ cho phép pass chính xác hai execution role do stack này tạo tới `lambda.amazonaws.com` (dùng condition `iam:PassedToService` nếu policy hỗ trợ). Không cấp PassRole cho role khác. AWS Organizations SCP, permission boundary và chính sách nội bộ có thể cần thêm điều kiện; chủ tài khoản/administrator cần review policy triển khai cuối cùng trước khi chạy Terraform. Các quyền này chỉ dành cho deployer, không được gắn vào Lambda.

> **Lưu ý kiểm soát chi phí:** Tạo AWS Budget Alert trước khi triển khai; Terraform trong MVP không tự tạo budget.

---

## 3. Repository GitHub và Fine-grained Personal Access Token (PAT)

1. Push mã nguồn dự án lên một repository GitHub cá nhân của bạn (ví dụ: `https://github.com/<github_owner>/<github_repository>`), đảm bảo trong nhánh gốc (mặc định `main`) đã có sẵn các file allowlist:
   - `lambda/demo/handler.py`
   - `terraform/demo_lambda.tf`
   - `terraform/variables.tf`
2. Tạo một **Fine-grained Personal Access Token** trên GitHub chỉ giới hạn cho **duy nhất repository của lab** với quyền tối thiểu:
   - **Contents:** `Read and write` (để đọc file allowlist, tạo branch và tạo commit)
   - **Pull requests:** `Read and write` (để kiểm tra PR mở và tạo Pull Request mới)
   - **Metadata:** `Read-only` (mặc định bắt buộc của GitHub)
3. **Không** cấp quyền `Administration`, `Merge` tự động từ hệ thống ngoài, hay quyền xóa repository.
4. Giữ token ở nơi an toàn; chỉ nạp vào AWS SSM Parameter Store sau khi `terraform apply` hoàn tất.

---

## 4. Amazon Bedrock Model Access và Lưu ý quan trọng về `var.bedrock_model_id`

Trước khi chạy Orchestrator ở chế độ `MODEL_MODE=bedrock`, hãy kiểm tra quyền truy cập model mong muốn trong **Amazon Bedrock Console** tại đúng `var.aws_region` (mặc định `us-east-1`).

### Giải thích hành vi IAM: Direct Regional Foundation Model ID vs Cross-Region Inference Profile ID

Trong `terraform/iam.tf`, quyền `bedrock:InvokeModel` của Orchestrator Lambda được cấp theo nguyên tắc Least Privilege và **giới hạn chặt theo `var.aws_region`**. Cụ thể, `terraform/locals.tf` tạo sẵn hai ARN mục tiêu:
- `arn:<partition>:bedrock:<var.aws_region>::foundation-model/<var.bedrock_model_id>`
- `arn:<partition>:bedrock:<var.aws_region>:<account_id>:inference-profile/<var.bedrock_model_id>`

Bạn cần hiểu rõ sự khác biệt sau khi chọn giá trị cho `var.bedrock_model_id`:

1. **Direct Regional Foundation Model ID** (ví dụ gọi trực tiếp một foundation model hỗ trợ on-demand trong cùng `var.aws_region`):
   - Bedrock kiểm tra quyền `bedrock:InvokeModel` trực tiếp trên ARN `arn:<partition>:bedrock:<var.aws_region>::foundation-model/<model-id>`.
   - Chính sách IAM trong `terraform/iam.tf` khớp trực tiếp và hoạt động hoàn toàn trong phạm vi `var.aws_region`.

2. **Cross-Region Inference Profile ID** (ví dụ các ID có tiền tố vùng như `us.` hoặc `global.`):
   - Khi gọi một cross-region inference profile, Bedrock có thể yêu cầu quyền `bedrock:InvokeModel` trên **cả** ARN `inference-profile` tại `var.aws_region` **và** ARN `foundation-model` tại các Region đích mà profile đó định tuyến tới (ví dụ `us-west-2`, `us-east-2`), dẫn đến lỗi `AccessDeniedException` nếu IAM chỉ cho phép `var.aws_region`.
   - Trong thiết kế MVP hiện tại, `terraform/iam.tf` **giữ phạm vi IAM giới hạn nghiêm ngặt trong `var.aws_region`** để đảm bảo Least Privilege. Do đó:
     - Khuyến nghị ưu tiên dùng **Direct Regional Foundation Model ID** khả dụng ngay trong `var.aws_region`.
     - Nếu model bạn chọn bắt buộc phải gọi thông qua **Cross-Region Inference Profile ID** và gặp `AccessDeniedException` trên Region đích, hãy xem hướng dẫn xử lý tại [`docs/troubleshooting.md`](../docs/troubleshooting.md) để mở rộng danh sách ARN `foundation-model` cụ thể cho đúng các Region đích của profile đó (không dùng wildcard `*`).
