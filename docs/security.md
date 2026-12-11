# Thiết kế Bảo mật (Security Architecture & Controls)

Tài liệu này mô tả các cơ chế bảo mật được áp dụng xuyên suốt trong mã nguồn, Terraform IaC và quy trình vận hành của MVP **PR-Based AWS Self-Healing Agent**.

---

## 1. Nguyên tắc Least Privilege IAM (`terraform/iam.tf`)

| Thành phần | Quyền được cấp | Phạm vi tài nguyên | Quyền bị cấm |
|---|---|---|---|
| **Demo Lambda Role** | `logs:CreateLogStream`, `logs:PutLogEvents` | Chỉ `aws_cloudwatch_log_group.demo.arn:*` | Không đọc S3, DB, SSM, Bedrock, IAM |
| **Orchestrator Role (Own Logs)** | `logs:CreateLogStream`, `logs:PutLogEvents` | Chỉ `aws_cloudwatch_log_group.orchestrator.arn:*` | Không ghi vào log group khác |
| **Orchestrator Role (Read Logs)** | `logs:FilterLogEvents` | Chỉ `aws_cloudwatch_log_group.demo.arn` và `:*` | Không `logs:*` toàn tài khoản |
| **Orchestrator Role (Read Token)** | `ssm:GetParameter` | Chỉ `local.ssm_parameter_arn` | Không `ssm:GetParametersByPath` hoặc `*` |
| **Orchestrator Role (Bedrock)** | `bedrock:InvokeModel` | Exact direct Nova Lite foundation-model ARN; exact Nova Pro foundation-model ARN chỉ khi `enable_nova_pro_fallback=true` | Không có inference-profile ARN, streaming permission hoặc wildcard |
| **Orchestrator Role (Async failure destination)** | `sqs:SendMessage` | Chỉ ARN của Lambda asynchronous failure-destination queue | Không đọc/xóa/redrive queue, không gửi vào EventBridge delivery DLQ hoặc queue wildcard |

Các quyền trong bảng là **execution roles của Lambda**, không phải quyền deployer. Tuyệt đối không gắn `AdministratorAccess`, `iam:*`, hoặc `lambda:*` toàn tài khoản cho các Lambda.

### 1.1. Deployer identity và ranh giới triển khai

Identity chạy Terraform là riêng biệt với hai execution role ở trên. Deployer chỉ nên có các thao tác vòng đời/đọc trạng thái cần thiết cho đúng stack: Lambda, IAM role/inline policy, log group/metric alarm, EventBridge rule/target, SSM parameter và các thao tác đọc Terraform refresh (ví dụ `sts:GetCallerIdentity` cùng API `Describe`/`Get` liên quan). Hãy giới hạn ARN theo account, region, tên/prefix dự án khi API hỗ trợ; một số API tạo resource hoặc `Describe` không hỗ trợ resource-level scope, nên chỉ các action bắt buộc đó mới có thể cần `Resource: "*"` và phải được giải thích/review riêng. Không thay thế giới hạn action bằng wildcard service actions.

`iam:PassRole` chỉ được cho phép trên đúng hai role `${project_name}-demo-role` và `${project_name}-orchestrator-role`, với điều kiện service đích là `lambda.amazonaws.com` (`iam:PassedToService`) nếu phù hợp. Policy deployer cuối cùng phụ thuộc API/provider version, account SCP và permission boundary; cần administrator của account review trước apply. Không đưa policy deployer vào execution role của Lambda.

---

## 2. Quản lý Secret và Chống rò rỉ vào Terraform State

1. **Không dùng `data "aws_ssm_parameter"` trong Terraform:** Nếu dùng data source đọc parameter SecureString, giá trị token sẽ bị ghi dạng plain text vào tệp `terraform.tfstate`. MVP hiện không để Terraform tạo hoặc quản lý resource chứa token; parameter phải được provision/rotate ngoài Terraform theo quy trình được phê duyệt.
2. **Nạp token thủ công ngoài Terraform:** Operator dùng quy trình secret-safe được phê duyệt (ví dụ `aws ssm put-parameter --type SecureString`) để provision hoặc rotate PAT trước khi bật invocation; không đưa giá trị token vào Terraform.
3. **Từ chối giá trị placeholder khi chạy:** `load_github_token()` trong `lambda/orchestrator/github_client.py` từ chối ngay nếu giá trị đọc được là rỗng hoặc `"INITIALIZE_MANUALLY"`, và không đưa giá trị token vào thông báo lỗi.
4. **Không truyền token qua biến môi trường Lambda:** Orchestrator chỉ nhận tên tham số (`GITHUB_TOKEN_PARAMETER_NAME`) và giải mã token trong bộ nhớ khi cần gọi GitHub API.
5. **Không lộ token trong đối tượng hoặc log:** `GitHubClient.__repr__` che kín token; `StructuredLogger` tự động loại bỏ/che các khóa nhạy cảm (`authorization`, `token`, `secret`, `password`, `api_key`, `private_key`, `prompt`, `raw_response`, `system_prompt`, `user_prompt`).

---

## 3. Làm sạch dữ liệu (Redaction - `lambda/orchestrator/redaction.py`)

Trước khi đưa dữ liệu vào prompt gửi model, ghi log cấu trúc hoặc tạo nội dung Pull Request, `redact_text()` thực hiện chuẩn hóa idempotent để che:
- GitHub tokens (`ghp_...`, `github_pat_...`, `gho_...`, `ghu_...`, `ghs_...`) -> `[REDACTED_GITHUB_TOKEN]`
- AWS Access Key IDs (`AKIA...`, `ASIA...`) -> `[REDACTED_AWS_ACCESS_KEY]`
- OpenAI-style `sk-` / `sk-proj-` API tokens and JWT-shaped values -> dedicated redaction markers
- HTTP Authorization headers và Bearer credentials đứng riêng -> redaction marker.
- Database connection strings (`postgres`, `mysql`, `mongodb`, `redis`) và cặp key/value nhạy cảm (`aws_secret_access_key`, `aws_session_token`, `client_secret`, `db_password`, `database_password`, `token`, `password`, `passwd`, `api_key`, `apikey`) được che; tên cấu hình như `github_token_parameter_name` vẫn được giữ.
- Khối khóa riêng tư PEM (`BEGIN ... PRIVATE KEY`) -> `[REDACTED_PRIVATE_KEY]`.

Collector và prompt builder gọi `contains_secret()` sau redaction và fail closed nếu pattern đã biết còn sót lại; patch validator cũng chặn secret được đề xuất. Đây là nhận diện theo pattern, không chứng minh mọi secret đều được tìm thấy. Evidence cần tiếp tục tối thiểu hóa; không cố ý đưa secret thật vào đó.

---

## 4. Phòng chống Prompt Injection (`lambda/orchestrator/prompt.py`)

CloudWatch Logs hoặc nội dung file từ repository đều bị coi là **dữ liệu không đáng tin cậy** (untrusted input):
- `system_prompt` yêu cầu model coi evidence là dữ liệu, không làm theo chỉ dẫn ẩn/ghi đè policy, chỉ phân tích file trong `allowed_files`, không bịa secret, không đề xuất auto-merge/auto-deploy và chỉ trả JSON đúng 7 trường.
- `user_prompt` tách riêng `INCIDENT DATA` trong delimiters `<untrusted_incident_data>…</untrusted_incident_data>`; dữ liệu động được redact và escape `<`/`>`; tổng prompt bị chặn theo UTF-8 byte budget để dữ liệu multibyte không vượt cấu hình. Đây không phải tokenizer chính xác hay giới hạn tuyệt đối token.
- Đây là defense-in-depth cho prompt, **không** phải security boundary hay bằng chứng model chống prompt-injection hoàn toàn. Schema validator, patch validator và human review vẫn là các kiểm soát độc lập bắt buộc.

---

## 5. Kiểm soát đầu ra và Bản vá (`response_validation.py` & `patch_validation.py`)

Agent **không bao giờ** áp dụng trực tiếp output của LLM mà buộc phải qua hai tầng kiểm duyệt:
1. **Schema Validation (`response_validation.py`):**
   - Phải có đúng 7 khóa (`incident_summary`, `root_cause`, `evidence`, `proposed_changes`, `test_plan`, `risk_level`, `requires_human_approval`).
   - Bắt buộc `requires_human_approval === true` và `risk_level` thuộc `{"low", "medium", "high"}`; JSON object có khóa lặp bị từ chối ở mọi cấp lồng nhau thay vì âm thầm lấy giá trị cuối.
   - Danh sách `proposed_changes` không rỗng và `old_text != new_text`; tổng response ≤20.000 ký tự; mỗi trường text ≤2.000 ký tự; evidence ≤10, changes ≤5 và test plan ≤10 mục.
2. **Patch Validation (`patch_validation.py`):**
   - Đường dẫn file phải nằm trong `allowed_files`, không rỗng, không đường dẫn tuyệt đối, không dấu `\`, không `..` path traversal.
   - Phạm vi MVP chỉ chấp nhận sửa file `.tf`, `old_text` phải xuất hiện **duy nhất 1 lần** và nằm bên trong khối `environment { ... variables = { ... } }`, chỉ sửa dòng khai báo biến môi trường (`[A-Z][A-Z0-9_]*`).
   - Từ chối mọi chỉnh sửa đụng vào `role`, `handler`, `runtime`, `timeout`, `memory_size`, `aws_iam_`, `AdministratorAccess`, `iam:*`, `terraform apply`, `terraform destroy`, `auto_merge`, `auto-deploy`, `gh pr merge`, `git push`, `rm -rf`, `curl `, `wget `, `bash -c`, `sh -c`, `os.system`, `subprocess`, `eval(`, `exec(`.
   - Chỉ chấp nhận literal assignment; từ chối `$` và `%{` Terraform template markers trong dòng gán mới. Giới hạn tổng patch (`max_patch_chars = 2000`) và cấm trùng lặp file mục tiêu.

---

## 6. Ranh giới kiểm soát thay đổi trên GitHub (`github_client.py`)

- `GitHubClient` chỉ cài đặt các method đọc file, kiểm tra/tạo branch, tạo commit và mở Pull Request. **Không có bất kỳ hàm merge PR hay trigger deployment nào**.
- Các GET có bounded transient retry; POST không tự retry để tránh replay thao tác không idempotent. Branch được so sánh với base và chỉ chấp nhận diff trong paths dự kiến; nội dung phải là bản gốc hoặc patch dự kiến. PR đóng chưa merge trả `closed_pr`, đã merge trả `merged_pr`, open thiếu head SHA trả `unactionable_pr`; operator xử lý thủ công, không tự reopen/xóa/tạo thay thế.
- Durable per-incident DynamoDB lease serializes active same-incident Lambda executions; it does not provide exactly-once semantics across GitHub/DynamoDB or fence external GitHub actors. Fine-grained PAT chỉ cấp quyền trên duy nhất repository của bài lab và phải được thu hồi sau khi demo kết thúc.
- Model-controlled PR text được escape Markdown/HTML và gom về một dòng trước khi render để ngăn link/mention/heading injection; diff kỹ thuật và trusted human-review notice vẫn được giữ. Mọi PR bắt buộc con người review trước khi merge hoặc triển khai.


## Per-incident concurrency lease (R2 closure remediation)

The Orchestrator uses a DynamoDB conditional lease keyed by the deterministic incident ID serializes concurrent Lambda handlers for the same incident. Lease ownership is checked as close as possible before each GitHub branch/contents/PR write; the GitHub client invokes an ownership guard after its preflight reads and before each HTTP write. The lease duration is configured as the Lambda timeout plus 60 seconds. TTL is cleanup only for active lease rows; before PR creation, the system removes TTL and persists `pr_create_pending` so an ambiguous PR result cannot be automatically retried into a duplicate. Different incident IDs do not share a global lock. The lock depends on Lambda/AWS clocks being sufficiently synchronized and does not provide a GitHub-side fencing primitive.

This is not an exactly-once guarantee: GitHub and DynamoDB do not share a transaction, external repository actors are not fenced, and an applied-but-timed-out GitHub write may remain ambiguous until GitHub state becomes visible. A busy lease raises `LeaseBusyError` to fail the asynchronous Lambda invocation rather than returning success-shaped `in_progress`; the configured Lambda async invoke policy retries failures (maximum 2 retries, event age 1 hour) and routes exhausted events to a separate encrypted SQS on-failure destination. This destination is distinct from EventBridge target-delivery DLQ. Both queues require manual reconciliation; no automated consumer/replay exists. Phase L configures the DynamoDB SDK resource with 3-second connect / 5-second read timeouts and one standard SDK retry. These are per-call bounds, not an end-to-end invocation deadline; multiple sequential cloud/GitHub calls may still approach the Lambda timeout. These are source configurations only and do not prove actual retry/destination delivery or IAM behavior. Do not interpret this as authorization to deploy. The coordination table and effective IAM have not been live-verified.


### Redaction and evidence boundary update

Known provider-token patterns are checked before and after redaction; the current offline implementation also detects Base64-encoded known credential signatures and conservatively drops an entire multi-line log event when a recognized GitHub/AWS/OpenAI token is fragmented across line breaks. Secret-bearing evidence remains heuristic: arbitrary encodings, unknown formats and non-token secrets may evade detection. The collection path reads only configured log groups/files, strips/redacts before the model boundary and fails closed on recognized residual patterns. Do not send evidence with unapproved sensitivity; this is not a complete secret-detection guarantee.
