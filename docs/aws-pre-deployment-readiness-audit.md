# AWS Self-Healing — Pre-Deployment Readiness Audit

**Ngày audit:** 2026-12-11 (UTC+07:00)  
**Phạm vi:** Read-only audit source, Terraform, tests, documentation và các bằng chứng offline sẵn có.  
**Repository:** branch `main`, HEAD `57acd8772f0a5e8e670f81998013bfe99c3002aa`; worktree sạch khi bắt đầu.  
**Kết luận tổng quát:** **NOT READY TO DEPLOY**. Không có AWS resource nào được tạo/thay đổi; không có Terraform `plan/apply/destroy`, AWS/GitHub/Bedrock API, credential, secret hay state được truy cập.

> [!IMPORTANT]
> Đây là audit dựa trên repository và lệnh kiểm thử offline được chạy trong lần audit này. Tài liệu lịch sử được dùng làm manh mối, không thay thế bằng chứng source hoặc live AWS. Các xác nhận từ tài liệu bên ngoài FCAJ và sample được giới hạn rõ ở phần 2 vì không truy cập được nội dung gốc.

## 1. Executive Summary

Dự án đã có một **MVP serverless hướng sự kiện, tạo Pull Request có human-in-the-loop**. Source và Terraform hiện định nghĩa Demo Lambda cố ý phát sinh lỗi, CloudWatch alarm, EventBridge, Orchestrator Lambda, Bedrock Converse, GitHub branch/commit/PR, DynamoDB lease, SQS DLQ và một số cơ chế vận hành. Đây **không phải** hệ thống tự merge, tự apply, tự deploy hoặc tự xác nhận production đã được phục hồi: remediation kết thúc ở PR; con người phải review và quyết định tiếp theo.

**Bằng chứng thực tế trong lần audit:** 198 test offline pass trong Python 3.12.10; `terraform fmt -check -recursive` pass; `terraform validate` pass; worktree không thay đổi. Các test dùng fakes/mocks và không chứng minh tích hợp AWS/GitHub/Bedrock. Không chạy compilation/packaging riêng trong lần này; báo cáo offline ngày 2026-12-10 ghi nhận ZIP verification cho snapshot của nó, nhưng không xác minh artifact hiện có trong `terraform/.builds` trong audit này.

**Readiness:** Chưa thể triển khai an toàn. Chưa có backend state remote/locking, target account/Region và quyền triển khai được phê duyệt, owner risk disposition và maintainer review; Bedrock entitlement/quota, IAM hiệu lực, SSM/token, GitHub permissions/branch protection, runtime và đường event thực tế đều `NOT VERIFIED`. Tài liệu cleanup hiện hướng dẫn `terraform destroy` trong khi DynamoDB table và EventBridge DLQ đặt `prevent_destroy = true`, do đó đường cleanup hiện tại mâu thuẫn với IaC.

**FCAJ:** Các tiêu chí mà người yêu cầu đã xác nhận được ghi nhận là yêu cầu đầu vào, nhưng **Project Requirements đầy đủ và nội dung workshop sample đều NOT VERIFIED**. Browser research thất bại vì quota nền tảng; web search chỉ xác nhận trang cụ thể không truy xuất được và không trả về tiêu chí chính thức. Không suy diễn nội dung chưa đọc. Repository hiện có workshop Markdown song ngữ, nhưng chưa thấy website, bản fork FCAJ template, sơ đồ AWS Architecture Diagram hoặc bộ hình ảnh minh họa hoàn chỉnh.

### Tóm tắt mức độ gap

| Mức | Số gap | Ý nghĩa |
|---|---:|---|
| P0 | 2 | Chặn việc bắt đầu deployment có kiểm soát |
| P1 | 5 | Phải xử lý trước deployment hoặc trước khi coi workshop là sẵn sàng nộp |
| P2 | 4 | Cần giải quyết trước khi hoàn thiện verification/workshop |
| P3 | 2 | Cải thiện sau khi các gate chính được đóng |

Các gap và phân loại đầy đủ ở mục 9. Mức ưu tiên được dùng cho lộ trình dự án; không phải kết quả chấp thuận rủi ro của owner.

## 2. Repository Overview và phạm vi nguồn FCAJ

### 2.1 Repository và công nghệ

Repository tập trung vào một stack Python + Terraform, không phải monorepo có frontend website.

| Khu vực | Hiện trạng quan sát được | Trách nhiệm |
|---|---|---|
| `lambda/demo/handler.py` | Python stdlib, khai báo runtime Terraform Python 3.12 | Lambda minh họa lỗi cấu hình có chủ đích: đọc `REQUIRED_BUCKET` |
| `lambda/orchestrator/` | 12 Python modules theo README; orchestration, config, event/incident, evidence, redaction, prompt/model, validation, GitHub client, logging, coordination | Thu thập bằng chứng, phân tích đề xuất, kiểm tra và mở PR |
| `terraform/` | HCL Terraform; AWS provider 5.x và Archive provider 2.x bị khóa phiên bản | Định nghĩa Lambda, IAM, alarm/event, DynamoDB, DLQ, SNS, Budget và ZIP source |
| `tests/` | 15 module pytest hiện có | Unit/regression/contract tests dùng fake clients; không có test live-cloud |
| `fixtures/` | Sự kiện/log/code/response tổng hợp | Input cho kiểm thử offline |
| `docs/`, `workshop/` | Markdown Việt/Anh không đồng đều | Architecture, security, cost, runbook, workshop draft và lịch sử audit |
| Frontend/Workshop website | Không tìm thấy package web, static-site source, assets website hoặc cấu hình build/deploy website trong inventory | **Chưa được triển khai trong repository hiện tại** |

Runtime được khai báo là `python3.12` cho cả hai Lambda. `boto3`/`botocore` được import trong runtime và theo tài liệu trước đó dựa vào AWS Lambda managed runtime; tương thích phiên bản thư viện runtime `NOT VERIFIED` trên Lambda thật. Terraform dùng local backend mặc định; không thấy cấu hình remote backend/locking.

### 2.2 FCAJ Rules và Workshop Sample — bằng chứng truy cập

Các URL bắt buộc người yêu cầu cung cấp:

- https://hcm-rules.awsfcaj.com/project
- https://hcm-rules.awsfcaj.com/project/requirement
- https://workshop-sample.awsfcaj.com/5-workshop/

Đã thử mở qua browser agent nhưng agent kết thúc trước khi tải trang do lỗi quota `RESOURCE_EXHAUSTED (429)`. Web search cho trang yêu cầu không trả ra nội dung trang mà báo không truy cập được; search workshop chỉ trả nội dung suy đoán tổng quát, không phải page source. Vì vậy:

- **Toàn bộ Project Requirements bổ sung: `NOT VERIFIED`.** Không kết luận các yêu cầu ngoài danh sách user-confirmed.
- **Các mục 5.1–5.6, Self-Assessment, Sharing and Feedback trong sample: `NOT VERIFIED` về nội dung cụ thể.** Báo cáo chỉ lấy cấu trúc mục mà người yêu cầu đã liệt kê làm tham chiếu, không sao chép kiến trúc hoặc nội dung.
- Search công khai có gợi ý repository template tên `thienluhoan/fcj-workshop-template` trên GitHub; chưa clone, xem source trực tiếp hoặc xác minh đây là đúng template bắt buộc. Người dùng xác nhận yêu cầu phải dùng template riêng; việc repository này đã dùng template: **chưa có bằng chứng**.
- Các yêu cầu đầu vào đã được **user xác nhận** và được dùng làm acceptance constraints, không được trình bày như independently verified FCAJ wording: workshop phải là website; dùng FCAJ workshop template và tạo bản riêng; nội dung chính Việt/Anh; ảnh chất lượng cao; AWS architecture diagram chuẩn; code/script/file đính kèm nếu có; tự triển khai, không sao chép mẫu; nộp trước ngày đóng mộc tối thiểu 15 ngày.

Cần người dùng cung cấp file `Project - FCAJ Rules.pdf` hoặc nội dung trang Project Requirements đầy đủ để hoàn tất đối chiếu. Không dùng search summary làm nguồn chính thức.

## 3. Current Architecture

### 3.1 Mục đích và execution flow thực tế

MVP minh họa lỗi typo giữa biến môi trường Lambda và cấu hình Terraform; alarm kích hoạt pipeline tạo patch PR cho người review. Luồng hiện tại thể hiện trong Terraform, Python và fixtures:

1. Demo Lambda xử lý invoke, đọc `REQUIRED_BUCKET`; Terraform cố ý đặt `REQUIRED_BUKET`.
2. Invocation lỗi tạo metric `AWS/Lambda Errors`; CloudWatch Alarm `>= 1` chuyển `ALARM`.
3. CloudWatch Alarm State Change được EventBridge rule lọc theo alarm của demo và state `ALARM`.
4. EventBridge invoke Orchestrator Lambda; delivery failure có SQS DLQ.
5. Lambda xác thực event, tạo incident ID/correlation, acquire conditional DynamoDB per-incident lease.
6. Orchestrator truy vấn CloudWatch Logs có giới hạn và đọc file allowlist từ GitHub; redact/fail closed với các secret patterns đã biết.
7. Bedrock Converse (cấu hình deploy `MODEL_MODE=bedrock`) hoặc mock offline phân tích evidence và trả JSON; response schema/patch được validate.
8. Orchestrator kiểm chứng branch/provenance và nội dung, tạo branch/commit theo patch cho phép, ghi marker durable trước PR create, rồi mở GitHub PR.
9. Người review GitHub quyết định merge; pipeline **không** merge hoặc deploy, và không tự sửa lỗi production.
10. CloudWatch operational alarms gửi qua SNS; AWS Budget phát cảnh báo chi phí.

**Phân biệt “recovery”:** recovery tự động của Orchestrator là tạo đề xuất thay đổi và PR, không phải khôi phục trạng thái runtime. Xác nhận PR tạo thành công là kết quả workflow, không phải xác nhận ứng dụng hoạt động trở lại. Chỉ sau khi người có thẩm quyền review/merge/deploy riêng và kiểm tra metric/log ứng dụng mới có thể chứng minh phục hồi; bước đó chưa được thực hiện.

### 3.2 Sơ đồ tái dựng theo implementation

```mermaid
flowchart LR
  subgraph AWS["AWS account / Region boundary — target chưa được phê duyệt"]
    subgraph App["Demo application / CloudWatch boundary"]
      Invoke["Manual hoặc test invoke"] --> Demo["Demo Lambda — lỗi typo có chủ đích"]
      Demo --> Logs["CloudWatch Logs — demo log group"]
      Demo --> Metrics["AWS Lambda Errors metric"]
      Metrics --> Alarm["CloudWatch Alarm — demo ALARM"]
    end
    subgraph Control["Event/control plane"]
      Alarm -->|"Alarm State Change"| EB["EventBridge rule — lọc alarmName + ALARM"]
      EB -->|"invoke"| Orch["Orchestrator Lambda — Python 3.12"]
      EB -. "delivery failure" .-> DLQ["Encrypted SQS DLQ — manual inspection/recovery"]
      Lease[("DynamoDB — per-incident lease + PR-create marker")] <-->|"conditional read/write"| Orch
      Orch -->|"FilterLogEvents"| Logs
      Orch -->|"structured logs"| OLogs["CloudWatch Logs — orchestrator log group"]
      SNS["SNS operations topic + email subscription"]
      Ops["4 operational CloudWatch alarms"] --> SNS
      Budget["AWS Budget + email notifications"]
    end
    subgraph External["External service trust boundaries"]
      SSM["SSM Parameter Store SecureString — GitHub PAT"]
      Bedrock["Amazon Bedrock Converse"]
      GH["GitHub API / target repository"]
      Human["Human repository reviewer"]
    end
    Orch -->|"GetParameter at runtime"| SSM
    Orch -->|"InvokeModel / Converse"| Bedrock
    Orch -->|"read files; branch/commit; create PR"| GH
    GH --> PR["Human-reviewed PR — no auto-merge/deploy"]
    PR --> Human
  end
```

Sơ đồ thể hiện resource/component có trong Terraform/source, không khẳng định đã deploy. Trust boundary gồm AWS account/Region chưa xác nhận, external GitHub và Bedrock. Không có VPC/subnets/security groups trong IaC; Lambda chạy không gắn VPC theo resource hiện tại. Không có endpoint/network isolation/PrivateLink được định nghĩa. Budget không phải hard spending cap. Human review được quy định trong app/docs, không phải một AWS enforced boundary.

### 3.3 Reliability/recovery control hiện có

- Event validation, bounded log/file/prompt/output size, finite Bedrock retry, GitHub GET retry, POST không auto-retry, deterministic incident ID/branch, branch provenance/content validation, lease conditional logic và `pr_create_pending` marker đều được triển khai trong source.
- Concurrent duplicate incident được serialize bằng DynamoDB lease trong thời gian lease, nhưng không có transaction xuyên DynamoDB/GitHub; không có fencing token ở GitHub và không có exactly-once guarantee.
- EventBridge DLQ là nơi chứa failed delivery, không phải automatic replay hoặc dead-letter consumer. Runbook yêu cầu manual inspect trước redrive.
- Recovery khi PR create ambiguous fail-closed: nếu không xác nhận PR, marker không TTL và status có thể `manual_recovery_required`; có thể cần maintainer/operator authorized disposition, không được xóa marker tùy tiện.
- Failure sau khi PR được tạo không rollback GitHub side effects tự động. Human review/branch protection và procedure ngoài repo là gate.
- Không có cơ chế xác nhận Lambda demo sau remediation đã chạy healthy bởi vì agent không deploy patch.

## 4. AWS Infrastructure Audit

### 4.1 Inventory từ HCL (định nghĩa code, chưa deploy)

| Tài nguyên | Được định nghĩa? | Cấu hình/chức năng nhìn thấy | Rủi ro / còn thiếu |
|---|---|---|---|
| Lambda | Có, 2 functions | `python3.12`, x86_64; Demo 128MB/10s default; Orchestrator 256MB/120s default; ZIP `archive_file` | Package/runtime dependency và live invoke `NOT VERIFIED`; no reserved concurrency configured |
| IAM roles/policies | Có, 2 roles và inline policies | Lambda assume role; logs scoped; Orchestrator read demo logs, SSM GetParameter exact path, DynamoDB item actions exact table ARN, Bedrock InvokeModel selected direct model ARN | Effective permissions, SCP/boundary, IAM propagation và role behavior `NOT VERIFIED`; deployer policy chưa có |
| CloudWatch | Có, 2 log groups + 5 metric alarms | Log retention default 7d; demo Errors alarm; Orchestrator Errors, EventBridge FailedInvocations, SQS DLQ visible messages, DynamoDB throttles gửi SNS | SNS confirmation/actual delivery `NOT VERIFIED`; alarm thresholds/timing cần live test; không có explicit latency/cost alarm ngoài budget |
| EventBridge | Có, 1 rule + Lambda target/permission | Chỉ alarm state change với project alarmName và `ALARM`; Lambda permission source ARN scoped; DLQ gắn target | Retry policy chưa cấu hình tường minh (dùng AWS default); delivery/DLQ behavior/permissions `NOT VERIFIED`; replay manual |
| SQS | Có, 1 DLQ | SQS-managed SSE, 14-day retention, queue policy chỉ EventBridge rule; `prevent_destroy=true` | DLQ storage/lifecycle và cleanup gate; no consumer/replay tooling |
| DynamoDB | Có, 1 table | PAY_PER_REQUEST, partition `incident_id`, SSE, TTL `expires_at`, `prevent_destroy=true` | Table semantics, clock/lease assumptions, capacity/TTL behavior và IAM hiệu lực `NOT VERIFIED`; table không thể destroy khi lifecycle guard còn |
| SSM Parameter Store | Không resource-managed | Lambda nhận tên parameter; `GetParameter` chính xác; token SecureString provision out-of-band | Parameter/KMS choice/token scope/rotation/state legacy `NOT VERIFIED`; CMK có thể cần `kms:Decrypt` policy chưa được thiết kế rõ cho CMK |
| Bedrock | Không tạo model resource; quyền invoke được khai báo | Nova Lite default direct model ARN; Nova Pro opt-in manual; Converse runtime | Region/model availability, account access, quota, IAM evaluation, actual request/cost `NOT VERIFIED` |
| SNS / Budgets | Có topic+email subscription và monthly cost budget | Operational alarm email; budget yêu cầu limit dương, notification actual 80% và forecast 100% | Placeholder email/zero sentinel cần thay; SNS confirmation/Budget delivery and cost impact `NOT VERIFIED`; budget alert không chặn phát sinh chi phí |
| VPC/network | Không | Lambda không cấu hình VPC; outbound integrations cần runtime connectivity tới AWS service APIs, Bedrock/GitHub | Egress path/organization restrictions/DNS/proxy/egress cost `NOT VERIFIED`; không đánh giá mạng account cụ thể |
| S3/API Gateway/Step Functions/NAT | Không | Không thấy resource definitions | Không nên đưa vào architecture diagram/workshop như đã triển khai |
| Terraform state | Chưa có remote backend | Local default backend; provider lock file present | Không an toàn để apply từ state cục bộ unmanaged; backend, encryption, access control, locking, backup/migration và owner chưa được xác lập |

### 4.2 Dependencies và thứ tự triển khai

Terraform dependency graph có references/`depends_on` cho log groups, IAM policy, Lambda, alarm, rule target, DLQ, table, SNS/Budget. **Đây chưa phải kế hoạch đã deploy/test**. Quy trình phụ thuộc: phê duyệt backend/state và account/Region; bootstrap token SSM an toàn trước khi có invocation; Terraform tạo service resources; confirm SNS; rồi controlled smoke test.

Provider constraints `hashicorp/aws ~> 5.0`, `hashicorp/archive ~> 2.4`; lock file tồn tại (đã ghi nhận review gate maintainer trong các báo cáo hiện tại). Terraform `validate` pass hôm nay; `plan` không chạy theo yêu cầu read-only. Quotas/model support và limits thực tế phụ thuộc AWS account/Region và **NOT VERIFIED**.

### 4.3 Cleanup và lifecycle

`aws_dynamodb_table.incident_coordination` và `aws_sqs_queue.orchestrator_dlq` đặt `prevent_destroy = true`. Trong khi đó, [workshop/cleanup.md](../workshop/cleanup.md), [workshop/README.vi-en.md](../workshop/README.vi-en.md), [docs/cost-estimation.md](cost-estimation.md) hướng dẫn `terraform destroy` như cleanup thông thường, mô tả số resource cũ và không nêu hai resource có guard. Hệ quả: destructive plan bị Terraform chặn cho ít nhất hai resource nếu guard giữ nguyên; cleanup không thể coi là kiểm chứng được theo hướng dẫn hiện tại. Không được bỏ guard hoặc thực hiện destroy trong audit này. Cần thiết kế retire stack an toàn, kiểm tra pending markers/leases và bổ sung bước owner approval.

## 5. Security and IAM Audit

Phân loại bên dưới là rủi ro code/config tĩnh và vận hành dựa trên source đã đọc; không phải kết quả pentest/live IAM review.

| Severity | Finding / evidence | Tác động và đề xuất (không sửa trong audit) |
|---|---|---|
| **High** | GitHub PAT có quyền tạo branch/commit/PR cần thiết được đọc từ SSM vào memory của Orchestrator; owner, permission scope, expiry/rotation và GitHub branch protection không được xác minh. | Nếu token lộ/over-scoped có thể sửa repository hoặc mở PR độc hại. Chốt fine-grained repo scope, quyền tối thiểu, reviewer/branch rules, expiry/revocation và quản lý KMS trước live deployment. |
| **High** | Redaction dựa trên pattern hữu hạn. Source/docs ghi rõ các secret format chưa biết/encoded/fragmented có thể qua lọt; prompt injection là defense-in-depth, không security boundary. | Evidence log/repository gửi sang model/PR có thể chứa dữ liệu nhạy cảm hoặc nội dung điều khiển model. Tối thiểu hóa allowlist, xác nhận data classification/Bedrock data governance, kiểm thử payload và quy định owner chấp thuận trước live evidence. |
| **Medium** | Human review không được enforce bởi AWS resource; Terraform không chứng minh branch protection, required reviewers hoặc environment protection. | Chỉ có nội dung PR yêu cầu review; sai cấu hình repo/operator có thể merge mà không qua gate dự định. Xác nhận repository settings và người chịu trách nhiệm. |
| **Medium** | Lease/DynamoDB + GitHub là hai hệ thống không transactional; final GitHub read/create vẫn có race. Durable pending marker có thể tồn tại indefinitely. | Duplicate/uncertain PR hoặc xử lý thủ công; runbook hiện có nhưng chưa diễn tập. Chấp nhận rủi ro rõ ràng hoặc thay đổi kiến trúc trong phase riêng. |
| **Medium** | Không có VPC/egress policy, PrivateLink, hoặc outbound destination control trong Terraform. | Lambda cần gọi AWS endpoints và GitHub; egress behavior phụ thuộc account/region/runtime. Đánh giá egress/data exfiltration constraints theo môi trường dự kiến. |
| **Medium** | AWS account, Region, SCP, permissions boundary, KMS key và deployer identity chưa được xác nhận. | HCL policy không đại diện effective IAM; deploy may fail hoặc quyền thực tế khác thiết kế. Review rendered plan và effective policy trong account sau phê duyệt. |
| **Low** | Terraform tạo SNS email subscription; chưa có bằng chứng người nhận confirm. | Alarm email không đến nếu subscription pending; confirm và kiểm thử delivery. |
| **Low** | Event logs/evidence gửi đến Bedrock và GitHub. Logging utilities có redact và loại prompt/raw-response fields, nhưng runtime log behavior chưa live verified. | Không ghi nhận việc log secret trực tiếp trong source audit; residual heuristic risk vẫn còn. Kiểm tra CloudWatch payload đã sanitize trong controlled smoke test. |
| **Informational** | Patch validator chỉ cho phép assignment literal trong allowlisted `.tf` environment block; response schema/size bounds và PR markdown escaping đã được báo cáo ở source/report. | Đây là controls offline, không thay thế human diff review, HCL validation hoặc test AWS. |

### IAM scope đối chiếu với code

- Demo role: `logs:CreateLogStream`, `logs:PutLogEvents` chỉ log group Demo.
- Orchestrator: log write chỉ log group Orchestrator; `logs:FilterLogEvents` chỉ demo group; `ssm:GetParameter` đúng parameter ARN; DynamoDB `GetItem`, `PutItem`, `DeleteItem`, `UpdateItem` đúng table; `bedrock:InvokeModel` exact selected model ARN(s).
- Lambda roles không có `iam:*`, `lambda:*`, `terraform apply`, merge/deploy permission; branch/commit/PR API được điều khiển bởi GitHub PAT chứ không IAM.
- Queue policy giới hạn principal EventBridge và source rule ARN; Lambda không có SQS permissions để consume DLQ.
- IAM trust policy chỉ service principal `lambda.amazonaws.com`; deployment role/`iam:PassRole` là external prerequisite và không định nghĩa trong repo.

Least privilege thể hiện trong HCL khá chặt theo ý định; **chưa được chứng minh bằng AWS IAM simulation/effective role test**, và mọi KMS CMK, SCP, boundary, permissions/session policy đều `NOT VERIFIED`.

## 6. Testing and Reliability Audit

### 6.1 Test inventory và lần chạy hiện tại

Có 15 module pytest (configuration, coordination, demo handler, event validation, regressions, GitHub payload, incident context, infrastructure contracts, log parsing, model response, patch validation, pipeline, PR lifecycle recovery, prompt, redaction). Không thấy test suite live/integration riêng hoặc CI workflow trong file inventory.

**Đã chạy an toàn hôm nay:**

- `& .\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o addopts= --tb=short` — **198 passed in 1.38s**, Python 3.12.10, không gọi AWS/GitHub theo test design.
- `terraform -chdir=terraform fmt -check -recursive` — **PASS**.
- `terraform -chdir=terraform validate` — **PASS**.

Không chạy `compileall`, Terraform init/plan/apply/destroy, archive build, cloud tests hoặc credentials-based checks. Không phát sinh file cache pytest (cache plugin disabled; `PYTHONDONTWRITEBYTECODE=1`). Worktree vẫn sạch sau test.

Báo cáo offline ngày 2026-12-10 ghi nhận compileall, JSON fixtures, Terraform init readonly, và archive-only package validation/hash checks cho snapshot báo cáo. Đây là **evidence ghi trong báo cáo**, không được lặp lại như lệnh chạy hôm nay hoặc như xác nhận ZIP bytes hiện tại.

### 6.2 Mức độ coverage theo behavior

| Tình huống | Evidence hiện có | Trạng thái kết luận |
|---|---|---|
| Phát hiện lỗi demo | Local unit tests cho handler; IaC alarm/rule config; fixture alarm | Mô phỏng/unit + IaC static; chưa xác nhận AWS metric/alarm/event thực tế |
| Phân tích nguyên nhân/evidence | Pipeline fakes, log/GitHub evidence tests, mock/Bedrock adapter tests | Mô phỏng; model thật và chất lượng phân tích `NOT VERIFIED` |
| Validate response/recovery plan | Strict JSON/schema/size/patch validator, negative tests | Đã kiểm tra offline; không chứng minh chống mọi prompt injection/secret |
| Tạo branch/commit/PR | Fake GitHub, branch validation, ambiguous side-effect recovery tests (báo cáo offline) | Simulated only; GitHub API/token/repository `NOT VERIFIED` |
| Xác nhận phục hồi service | Không có tự apply/deploy; workshop yêu cầu human-reviewed PR | **Chưa được thực hiện/không thuộc khả năng hiện tại** |
| Failure/duplicate/retry | Coordination lease tests, PR ambiguity/partial writes tests theo suite/báo cáo | Offline fake; deployed DynamoDB/EventBridge semantics chưa xác nhận |
| Dangerous action prevention | Patch allowlist, no-auto-merge/deploy, IAM HCL static test | Offline/code-only evidence; không live IAM/repo policy check |
| Cost/latency/quotas | Prompt/output bounds, budget resource definition | Chưa đo/kiểm thử AWS; budget không hard cap |
| Integration/E2E AWS | Không có run evidence | `NOT VERIFIED` |

### 6.3 Reliability controls và residuals

Timeout: Lambda Orchestrator default 120s; Bedrock client connect 3s/read 20s và tối đa một application retry theo code/docs; GitHub và CloudWatch client có timeout/retry. Không có tổng deadline được đo live; từng dịch vụ cộng dồn có thể tiêu hết Lambda timeout. EventBridge default retry được AWS-controlled trừ khi override; HCL không tùy chỉnh retry age/count; DLQ phát sinh phải điều tra.

Idempotency: deterministic incident key + DynamoDB conditional lease serialize cùng incident; lease clock/time-bound, no cross-service transaction; unresolved `pr_create_pending` marker không TTL. PR identity/provenance checking giảm xử lý sai branch; PR lifecycle vẫn có race trước/giữa calls. Không tuyên bố exactly-once.

## 7. Deployment Readiness

### 7.1 Quyết định

**NO — chưa sẵn sàng triển khai AWS.** `fmt`/`validate` và test offline thành công là prerequisite, không phải deployment authorization hoặc live proof. Chưa có target AWS account/Region, deployer identity, backend state/locking/backup plan, approved budget/email, GitHub target/token/bootstrap/rotation, Bedrock model entitlement/quota, owner acceptance/maintainer gate, SNS subscription confirmation, branch protection, operator/rollback authority.

### 7.2 Prerequisites trước khi tạo resources

1. Owner chỉ định AWS account ID, Region, project owner, deployment principal, change window, approver, stop/rollback authority và budget cap.
2. Chọn remote Terraform backend có encryption, access-control, locking/coordination và recovery/backup; review backend migration/state implications. **Không chạy apply bằng local unmanaged state.**
3. Đóng maintainer review (R1-1) và owner risk disposition (R1-5); xác định rủi ro concurrency/PR race, redaction, data residency, prompt injection, lifecycle và support.
4. Confirm model direct ID hỗ trợ Converse trong Region/account; entitlement, quota, pricing và IAM ARN. Nova Pro opt-in không phải automatic fallback.
5. Chọn GitHub repository riêng cho workshop, fine-grained PAT minimum rights, expiry/rotation/revocation, protected branch/reviewers. Bootstrap SSM SecureString bằng quy trình secret-safe không lộ token trong shell history/plan/log.
6. Xác nhận KMS key: default SSM key hay CMK; nếu CMK cần thiết kế/review exact decrypt permission/key policy. Kiểm tra legacy Terraform state có thể từng quản lý SSM token chỉ qua state migration approval (state không được truy cập ở audit).
7. Điền `terraform.tfvars` với email/limit thật đã được duyệt; mẫu hiện có email placeholder và budget zero sentinel cố ý invalid. Không lưu secret vào tfvars.
8. Review giới hạn chi phí: Bedrock token usage, CloudWatch logs/alarms, Lambda, DynamoDB on-demand, SQS retained messages, SNS, AWS Budgets; budget notification không chặn chi tiêu. Chọn thời hạn lab, đặt retention và cảnh báo.
9. Review deployment plan bằng người thứ hai trong account/Region đúng; xác nhận resources/IAM/model exact ARN và không có replacement/deletion bất ngờ. Đây là bước tương lai, không thực hiện trong audit.

### 7.3 Deployment plan (chỉ đề xuất; cần authorization riêng)

| Thứ tự | Công việc | Gate/verification thành công |
|---|---|---|
| 0 | Phê duyệt owner/maintainer, target account+Region, cost cap, risk and rollback | R1-1/R1-5 quyết định được ghi; người triển khai và stop authority được chỉ định |
| 1 | Chuẩn bị clean checkout/version; configure reviewed remote backend/locking; validate state handling | Backend encryption/access/locking/restore được review; state không chứa token plaintext |
| 2 | Chọn GitHub repo/PAT và Bedrock model; provision SSM SecureString out-of-band | Token scope/expiry/rotation được phê duyệt; parameter tồn tại; không hiển thị secret; model access/quota được owner confirm |
| 3 | Điền owner-approved tfvars; `fmt`, `validate`; tạo và peer review saved plan trong account đúng | Chỉ resources dự kiến; cost budget/email/Region/IAM/backend phù hợp; no secret in artifacts |
| 4 | Apply saved plan bằng operator có thẩm quyền; confirm SNS subscription | Terraform outputs đối chiếu account; SNS Confirmed; log retention/alarms/Budget/table/DLQ verified |
| 5 | Verify IAM/configuration và package/runtime; controlled smoke test với test repo/alarm | Logs sanitized; event tới Orchestrator; Bedrock và GitHub PR test đúng; không có unintended merge/apply |
| 6 | Failure/duplicate/timeout/DLQ/lease simulation trong môi trường test cô lập | Evidence cho retries, fail closed, manual recovery, alarms, recovery operator steps; cost cap không vượt |
| 7 | Review/cleanup approved | Close or preserve PR per owner; no unresolved lease/marker; teardown plan xử lý `prevent_destroy`; budget/cost review completed |

Region: `us-east-1` hiện chỉ là default/example, **không được coi là region đã chọn**. Deployment order/plan không được thi hành bởi audit này.

## 8. Workshop Readiness

### 8.1 Hiện trạng so với ràng buộc FCAJ đã user-confirmed

| Yêu cầu đầu vào | Hiện trạng repository | Assessment |
|---|---|---|
| Website dựa trên FCAJ-workshop-template, tạo bản riêng | Chỉ thấy Markdown files; không thấy website source/fork evidence | **Gap/NOT VERIFIED**; blocker nộp workshop |
| Nội dung chính Việt + Anh | `README.vi-en.md` song ngữ; một số hướng dẫn chỉ tiếng Việt và technical docs thiên Việt/Anh pha trộn | **Partial**; chưa chứng minh toàn bộ page bilingual |
| Ảnh minh họa chất lượng cao | Inventory không thấy image assets/website media | **Gap** |
| AWS architecture diagram chuẩn | Có ASCII/text flow trong workshop, chưa thấy diagram file/AWS architecture visual | **Gap** |
| Snippet/script triển khai | Terraform và PowerShell/AWS CLI trong hướng dẫn | Có source, nhưng commands/version/resource inventory/docs chưa hoàn toàn đồng bộ và chưa được live-verified |
| File đính kèm (Terraform/CFN/Docker/script nếu có) | Terraform hiện có; không thấy CFN/Docker; scripts inline Markdown | Terraform attachment có thể tham chiếu; những thứ khác chỉ khi thật sự cần |
| Tự triển khai và kiểm chứng | Hướng dẫn hiện có các bước AWS E2E nhưng chưa có evidence triển khai; cleanup đang mâu thuẫn `prevent_destroy` | **NOT VERIFIED**; cần thực hiện và chụp evidence sau khi được phép |
| Nộp ≥15 ngày trước đóng mộc | Chưa có ngày đóng mộc/submission timeline | **NOT VERIFIED**; yêu cầu owner cung cấp tanggal/date |
| Full Project Requirements | External page content unread | **NOT VERIFIED**; không thể kết luận compliance đầy đủ |

### 8.2 Workshop outline đề xuất theo project thật

Workshop chỉ được viết ở dạng **instructions/expected result** trước live run; dùng status nhãn rõ `Chưa thực hiện`, `Expected`, `Verified offline`, `Verified on AWS` và chỉ thay bằng kết quả thật khi có evidence. Bản website cần Việt/Anh tương ứng từng phần.

| Module | Learning objectives & prerequisite knowledge | Thực hành / Console / CLI / code & attachments | Expected result, verification, troubleshooting, evidence |
|---|---|---|---|
| 1. Introduction / Giới thiệu | Hiểu bài toán, scope MVP và human-in-the-loop; biết Lambda, metrics, PR flow cơ bản | Mô tả fault `REQUIRED_BUCKET`/`REQUIRED_BUKET`; mục tiêu, non-goals, safety limits; không khẳng định tự phục hồi production | Expected: người học nói được agent dừng tại PR; evidence: project scope/limitations và bilingual page |
| 2. Architecture overview / Tổng quan | Đọc event/data/control flow và trust boundaries | AWS architecture diagram do project thực sự deploy; callout DynamoDB lease, DLQ, SSM, Bedrock, GitHub, human reviewer; phân biệt AWS/app/external | Verify từng component map sang Terraform/Python; screenshot diagram; không đưa VPC/API Gateway/S3 chưa có |
| 3. Prerequisites / Chuẩn bị | Hiểu AWS account/Region/cost/IAM/GitHub/Terraform/Python requirements | Bảng versions, owner-provided access, test repository, model entitlement, backend state, budget; CLI read-only identity commands sau khi authorization | `aws sts get-caller-identity`, versions; expected target account/Region matches approval; troubleshooting access/quota; không in secrets |
| 4. Security & IAM / Bảo mật | Least privilege, secret lifecycle, evidence boundary | Review roles/policies in console; create SSM SecureString through approved UI/process; code snippet Terraform IAM + redaction/allowlist; token setup without value in CLI history | IAM actions/resources compare to HCL; confirm no admin/auto-deploy; screenshots redact account-sensitive info; explain SSM/KMS/CMK caveat |
| 5. Infrastructure / Hạ tầng | Terraform workflow/state/resource dependencies | backend setup prerequisite; `terraform init`, `fmt -check`, `validate`, reviewed `plan`, then separately authorized `apply`; attach reviewed Terraform files, not state/vars | Expected resources table (2 Lambdas, 2 roles, 2 logs, 5 alarms, EventBridge, SQS DLQ, DynamoDB, SNS, Budget); compare plan; troubleshoot permission/quota; live output captured only after execution |
| 6. Application deployment / Triển khai ứng dụng | Understand ZIP package and Python runtime configuration | Explain Archive ZIP source and Lambda env; Console/CLI read-only configuration checks; source snippets for both handlers and orchestrator pipeline | Check runtime, handler, package hash, env names (not values); expected config exact; evidence package manifest/hash and Lambda configuration after real deployment |
| 7. Monitoring & failure detection / Giám sát | Interpret Lambda Errors, alarm state, EventBridge delivery | Invoke test Demo Lambda only after explicit approval; inspect CloudWatch logs/alarm/EventBridge rule using Console/CLI | Expected Demo `KeyError`, alarm ALARM and filtered event; confirm not inferred until live evidence; troubleshoot metric period/alarm transitions; capture sanitized screenshots |
| 8. Diagnosis & analysis / Chẩn đoán | Explain evidence collection, log bounds/redaction, Bedrock response schema | Trace `collect_evidence` → prompt/model → `response_validation`; show mock fixture and representative code; explain untrusted input | Offline expected schema-valid result vs live model result clearly separated; verify model request metadata without logging prompt/secrets; troubleshoot access/throttle/invalid JSON |
| 9. Automated remediation / Đề xuất khắc phục | Understand narrow patch boundary and PR-only behavior | Walk branch provenance/lease/marker, static assignment patch, GitHub PR workflow; review Terraform patch validator and example diff | Expected PR branch and exact allowed diff, no merge/deploy; live PR status evidence required; troubleshoot duplicate/closed/unactionable/manual recovery outcomes |
| 10. Testing & failure simulation / Kiểm thử | Distinguish unit, fake integration, and AWS E2E | Run 198 offline tests (record actual output); fixtures/mock; after separate authorization simulate duplicate, bad response, lease collision, ambiguous PR, DLQ; no destructive production test | `pytest`; approved CLI/console checks; expected pass counts; provide test matrix and `NOT VERIFIED` cells for unrun cases; evidence of each injected outcome |
| 11. Verification & results / Xác minh | Define what counts as recovery vs PR creation | Check Orchestrator logs/correlation, GitHub branch+PR, CloudWatch alarm, Lambda post-merge only if separately approved | Success criteria per stage; service recovery only proven by post-change health checks; screenshots/log timestamps, redact token/IDs per policy |
| 12. Troubleshooting / Xử lý lỗi | Diagnose IAM, model, event, lease, GitHub, network failures | Map errors to docs troubleshooting; console checks and safe describe commands; distinguish recoverable vs manual recovery | Expected resolution paths; never delete marker/redrive blindly; include known issues / account-specific unknowns |
| 13. Cleanup / Dọn dẹp | Understand retention, costs, credential revocation, safe resource teardown | **Must redesign** steps for `prevent_destroy` table/DLQ; inspect and disposition leases/markers/PRs; revoke token; remove resources via approved reviewed change | Current `terraform destroy` guide conflicts with lifecycle guards—do not publish as verified procedure until reconciled and tested; evidence of actual teardown and billing review |
| 14. Self-Assessment / Tự đánh giá | Assess architecture, safety and limits | Bilingual quiz/checklist: event flow, least privilege, prompt/evidence, PR boundary, idempotency limits, costs, remediation vs recovery | Answer key/criteria; learner must identify at least one residual race and validate test outputs; no unsupported certification claims |
| 15. Sharing & Feedback / Chia sẻ | Collect learner experience and reproducibility feedback | Bilingual feedback form/links, issues or lessons learned, template compliance | Expected: feedback channel works; screenshots only if actual form/site built; include no personal or secret data |

### 8.3 Website/evidence assets still needed

- Fork/template provenance, website framework and build/deploy path are absent from current inventory. Need implement later after audit approval.
- Create diagram from verified infrastructure and differentiate architecture diagram from application flow.
- Produce original high-quality images/screenshots; do not create screenshots suggesting live AWS deployment before it happens.
- Convert and cross-link modules to website navigation; keep Terraform/code downloads sourced from repository; label runnable commands with account/Region, cost and authorization warnings.
- Maintain English/Vietnamese parity, captions/alt text, version compatibility, expected output and troubleshooting per lab.
- Capture evidence only after authorized AWS deployment; redact account IDs/tokens/parameter values and distinguish AWS-created resource screenshots from mock/fixture output.
- Submission date: determine official workshop review/mộc date and schedule internal freeze/submission at least 15 days beforehand; date currently unknown.

## 9. Gap Analysis

| ID | Hạng mục | Hiện trạng | Vấn đề | Mức độ | Hướng xử lý |
|---|---|---|---|---|---|
| P0-01 | Deployment authorization & target | No owner-approved account, Region, deployer, change window, stop/rollback authority evidenced | Không biết nơi/quyền nào được phép triển khai; không có explicit authorization | **P0** | Lấy approval/account/Region/cost cap/approver/change authority bằng process riêng trước mọi resource creation |
| P0-02 | Terraform state + owner gates | Default local backend; R1-1 maintainer review/R1-5 owner risk disposition pending in latest offline reports | Không có secure remote state/locking/recovery; owner chưa chấp thuận residual risks | **P0** | Thiết kế/review backend+locking+backup/migration; đóng maintainer và owner gates trước deploy |
| P1-01 | FCAJ full requirements & template provenance | Website template/fork absent; exact requirements unread | Không thể chứng minh compliance; web submission criteria chưa đủ bằng chứng | **P1** | Cung cấp PDF/full page; xác minh template chính thức, fork riêng và acceptance criteria |
| P1-02 | AWS integration/live readiness | No live AWS/Bedrock/GitHub/Lambda/E2E evidence | HCL/unit pass không chứng minh real IAM/model/API/event/runtime/cost | **P1** | Sau P0 approvals, controlled deployment+verification theo plan mục 7; không chạy từ audit |
| P1-03 | Cleanup lifecycle conflict | cleanup/docs instruct destroy while DynamoDB and SQS DLQ `prevent_destroy=true` | Workshop teardown không thể hoàn tất theo hướng dẫn hiện có; dễ để lại cost/resources | **P1** | Thiết kế safe retirement, review durable marker/leases, reconcile docs, test trong disposable approved account |
| P1-04 | Cost/resource docs stale | cost docs mô tả 1 alarm và bỏ DynamoDB/SQS/SNS/Budget; README/workshop counts/test module references cũ | Ước tính/cleanup/prerequisites sai hoặc thiếu resources đang có trong HCL | **P1** | Đồng bộ inventory/cost calculator/retention/cleanup sau khi account/Region và pricing được chốt |
| P1-05 | Security ownership | GitHub PAT scope/rotation, branch rules, Bedrock data governance, KMS/account boundaries unverified | Permission/secret/data controls chưa được xác nhận ở deployment target | **P1** | Approve least-privilege PAT, protected branch, human reviewers, secret/KMS and evidence sensitivity |
| P2-01 | Bilingual workshop website | Markdown draft có song ngữ từng phần; không phải website, parity chưa đủ | Không đáp ứng đầu vào user-confirmed website/bilingual deliverable | **P2** | Sau khi xác minh template/criteria, xây site riêng với Việt/Anh đồng bộ |
| P2-02 | Workshop diagrams/media | ASCII flow có; AWS architecture diagram/images không thấy | Thiếu nội dung trực quan/asset chất lượng cao yêu cầu | **P2** | Tạo diagram chính xác từ HCL/source và ảnh gốc; evidence live chỉ sau deploy |
| P2-03 | Cleanup & operational rehearsal | DLQ/manual recovery/marker procedures có docs nhưng chưa diễn tập live; SNS not confirmed | Operator readiness không có bằng chứng | **P2** | Trong sandbox, test alarms/DLQ/manual reconcile/cleanup và lưu evidence |
| P2-04 | Test/CI portability | 198 tests pass local Windows; không thấy CI workflow; clean-host/Linux not verified in this run | Repeatability outside current environment còn chưa chứng minh | **P2** | Sau khi thay đổi được phê duyệt, chạy clean environment/CI + documented reproducible commands |
| P3-01 | Screenshots/results evidence | Checklist hiện là template checklist, chưa thấy evidence images/results | Workshop evidence collection chưa hoàn tất | **P3** | Thu thập sanitized outputs/screenshots từng acceptance gate sau khi live test |
| P3-02 | Submission timing | Date đóng mộc/submission unknown | Không kiểm soát được 15-day lead time | **P3** | Lấy ngày chính thức; lên schedule nội bộ với buffer tối thiểu 15 ngày |

## 10. Recommended Deployment Roadmap

| Phase | Mục tiêu/công việc | Dependencies / điều kiện bắt đầu | Acceptance criteria | Bằng chứng cần thu thập |
|---|---|---|---|---|
| **A. Resolve Deployment Blockers** | Owner chọn account/Region/operator; phê duyệt cost/stop/rollback; chốt backend/locking/state; đóng maintainer review và risk disposition; chốt GitHub PAT/reviewers, Bedrock model/data controls | Bắt đầu ngay dưới dạng quyết định/documentation; **không tạo AWS resource** | P0-01/P0-02 resolved bằng approvals; P1 security owners identified; no unresolved authorization | Decision records, target account/Region, budget cap, backend design, reviewer/rollback contacts, risk sign-off |
| **B. Infrastructure Finalization** | Chốt Terraform resources/versions/IAM/backend plan; reconcile cleanup lifecycle; cập nhật inventory/cost assumptions và runbooks | Phase A approved; source changes separately authorized/reviewed | IaC review + validate passes; state/cleanup design understood; plan review checklist and cost projection complete | Reviewed diff/lock file, fmt/validate outputs, backend tests, cost estimate, cleanup plan; chưa apply |
| **C. AWS Deployment** | Deploy reviewed stack từ clean protected workspace; SSM token provision separately; confirm SNS | Phase B accepted + explicit deployment authorization and change window | Correct account/Region; expected resources only; SNS confirmed; budget configured; no unexpected IAM/replacement | Approved plan/apply record, sanitized outputs, resource inventory, SNS confirmation, budget configuration |
| **D. Integration and Verification** | Verify Lambda runtime/package, IAM effective behavior, SSM token retrieval without reveal, Bedrock Converse, EventBridge alarm path, GitHub PR | Phase C stable; test repo/token/model and isolated alarm approved | Event-to-PR flow completed in test repo; logs sanitized; model/network/IAM valid; PR is human-review only | Timestamped sanitized logs, alarm/event evidence, IAM review, model status/latency/usage, PR URL/identity, package hashes |
| **E. Failure Simulation and Reliability Validation** | Test duplicate events/concurrency, timeout after side effect, lease expiry, PR ambiguity/closed state, EventBridge retry/DLQ/manual recovery, budget/alarms, post-change health | Phase D; sandbox and cost stop limit; recovery operator available | Failure matrix outcomes match documented controls; DLQ/manual recovery practiced; no blind replay; recovery scope explicitly approved | Test matrix, CloudWatch/SQS/DynamoDB observations, runbook records, cost and stop-condition evidence, residual risk dispositions |
| **F. Workshop Documentation** | Fork FCAJ template, build website, bilingual modules, verified architecture diagram/images, code downloads, Self-Assessment/Sharing & Feedback, cleanup steps | Official FCAJ requirements/template verified; phases C–E evidence available for live claims | Each page bilingual; every code step reproducible; expected vs actual clearly marked; no unsupported completion statement; teardown accurate | Website preview/repo, template provenance, image/source rights, diagram, command outputs, screenshots, cleanup verification |
| **G. Final Review and Evidence Collection** | Independent technical/security review, link/translation/content checks, evidence redaction, submission package/calendar | Phase F complete; official submission date known | Full FCAJ requirements checklist passes; independent reviewer signs; submit with ≥15-day margin | Requirements traceability matrix, bilingual/accessibility review, security approval, evidence archive, submission acknowledgement/calendar |

## 11. Risks and Open Questions

### Risks

1. **Unsafe or incomplete state handling:** no remote backend/locking; state can contain infrastructure details. Keep deployment blocked until approved state handling exists.
2. **A PR is not service recovery:** change is not applied by agent; post-merge/deploy health verification is an owner/operator workflow.
3. **Ambiguous distributed side effects:** DynamoDB cannot atomically commit GitHub PR; leases and durable marker reduce duplicate risk but not exactly-once. Manual unresolved marker can block repeat processing.
4. **Secret/prompt safety is heuristic:** pattern redaction and structured schema cannot guarantee no novel secret or prompt injection; human review and model data rules remain essential.
5. **Cost and lifecycle:** Bedrock variable charges; CloudWatch, DynamoDB, SQS, SNS and budgets add costs; budget alerts are not enforcement. Protected resources can remain after a standard destroy attempt.
6. **Documentation drift:** several existing workshop docs still describe older resource/test counts and cleanup behavior; using them as verified operational instructions can mislead learners.
7. **FCAJ compliance deadline:** official criteria/template and date are not available in evidence; 15-day submission lead time cannot yet be scheduled.

### Open questions for owner

- Can you provide the `Project - FCAJ Rules.pdf` or full Project Requirements text, plus the official close-stamp/submission date?
- Confirm official FCAJ template repository/branch and the authorized project repository fork.
- Which AWS account and Region are approved, and who owns deploy/stop/rollback?
- Which remote Terraform backend/locking/backup design is authorized? Is there historical state/SSM ownership to migrate (not inspected)?
- Who accepts residual concurrency/PR lifecycle/redaction/model data risks, and which GitHub branch protections/reviewers will enforce human approval?
- Which GitHub fine-grained token permission scope/expiry/rotation owner and SSM/KMS key will be used?
- Is direct Nova Lite available with adequate Converse quota in the target Region? What budget limit and workshop lifetime are acceptable?
- How should cleanup handle `prevent_destroy` table/DLQ while preserving unresolved incident markers and audit evidence?

## 12. Final Readiness Assessment

### Direct answers

- **Is the project ready to deploy to AWS?** **No.** Offline source/tests/IaC are useful preparation evidence, not authorization or live validation.
- **Blockers before deployment?** Secure remote Terraform state/locking; approved account/Region/operator/cost/rollback; maintainer and owner gates; approved GitHub/model/secret/data-handling setup; review of exact plan and cleanup/lifecycle design.
- **What is implemented?** Python Demo + Orchestrator; Terraform resources for Lambda/IAM/CloudWatch/EventBridge/DynamoDB/SQS/SNS/Budget; event/evidence/model/schema/patch/GitHub-PR flow; offline fixtures/tests; bilingual Markdown workshop drafts and runbooks.
- **What is simulated or locally verified only?** 198 pytest cases; mock model; fake CloudWatch/GitHub/DynamoDB/Bedrock clients; Terraform static validation; historical archive build checks. No AWS/GitHub/Bedrock runtime or infrastructure has been proven by this audit.
- **What must be ready before resource creation?** Target and authority, remote state, reviewed variables/model/Region, budget/cost controls, SSM token scope/rotation, branch protections/human reviewer, approvals, deployment and rollback plan.
- **What Workshop can start now?** Content architecture and bilingual lesson drafts, project-specific flow/learning objectives, CLI snippets marked as prospective, requirements traceability and website shell once template is confirmed. Architecture diagram can be drafted from IaC but must be labeled source-derived/un-deployed.
- **What must wait for live deployment?** Screenshots/results claiming deployed resources, alarm/event/Bedrock/GitHub end-to-end success, actual costs, service recovery, failure simulation on AWS, operational cleanup evidence and any result stated as “verified on AWS”.

### Audit disposition

**Offline checks observed:** 198 tests passed; Terraform formatting and validation passed.  
**AWS deployment readiness:** **NOT READY — P0 gates remain open.**  
**Workshop submission readiness:** **NOT READY — full FCAJ requirements/template not verified; website/assets/live evidence absent.**  
**Repository changes:** This report only. No source, Terraform, IAM or configuration edited; no infrastructure changes; no commit/push. Stop here for owner review; no implementation/remediation is started by this audit.

---

## Evidence references

- [Project README](../README.md)
- [Terraform IAM](../terraform/iam.tf), [EventBridge and DLQ](../terraform/eventbridge.tf), [DynamoDB coordination](../terraform/coordination.tf), [operations resources](../terraform/operations.tf)
- [Orchestrator entry point](../lambda/orchestrator/handler.py), [coordination lease](../lambda/orchestrator/coordination.py), [model client](../lambda/orchestrator/model_client.py), [patch validator](../lambda/orchestrator/patch_validation.py)
- [Offline finalization report](reports/offline-finalization-report.md), [post-R2 remediation report](reports/post-r2-remediation-report.md), [deployment readiness plan](planning/aws-deployment-readiness.md)
- [Workshop draft](../workshop/README.vi-en.md), [deployment guide](../workshop/deployment.md), [cleanup guide](../workshop/cleanup.md), [testing guide](../workshop/testing.md), [security guide](security.md), [cost guide](cost-estimation.md)
- FCAJ pages requested but not independently accessible: https://hcm-rules.awsfcaj.com/project, https://hcm-rules.awsfcaj.com/project/requirement, https://workshop-sample.awsfcaj.com/5-workshop/
- Template search lead, not independently verified as the required starter: https://github.com/thienluhoan/fcj-workshop-template


## Post-audit implementation addendum — 2026-12-11

This addendum records work performed after the read-only audit above; the dated audit observations and their original evidence counts remain a historical snapshot, not the current documentation disposition.

- The audit identified the cleanup conflict, stale inventory, and missing backend design. Subsequent repository-local edits updated `workshop/cleanup.md`, `workshop/deployment.md`, `workshop/prerequisites.md`, `workshop/testing.md`, `workshop/evidence-checklist.md`, `workshop/README.vi-en.md`, `README.md`, `summary.md`, and `docs/cost-estimation.md`. In particular, the cleanup guide now treats DynamoDB/DLQ `prevent_destroy` as a deliberate retirement gate and does not present generic `terraform destroy` as a verified procedure.
- Added a separate, unprovisioned backend bootstrap root and state design at `terraform/bootstrap/` and `docs/planning/terraform-state-backend.md`. No backend was enabled, initialized, or migrated.
- Added documentation contract tests; final offline verification after these updates passed 206 tests across 16 modules. Root Terraform formatting and validation passed; bootstrap formatting passed, but its validation/init were deliberately not run.
- Existing ZIPs were inspected read-only, with archive integrity passing and source matching after line-ending normalization. This was not a package rebuild or live Lambda test.
- Workshop now includes a source-derived Mermaid flow/architecture diagram and a bilingual module outline, but remains Markdown only. It is not an FCAJ-template website, and no formal AWS Architecture Diagram, image set, live screenshots, or FCAJ compliance claim is made.
- Current phase-by-phase status and owner gates are maintained in [the Phase A–G readiness report](reports/phase-a-g-readiness-report.md) and [the completion tracker](planning/end-to-end-completion-tracker.md). Overall readiness remains **NOT READY** for AWS deployment and FCAJ submission.

No original audit entries were silently retroactively changed. Claims about FCAJ requirements/template remain `NOT VERIFIED` because the source pages could not be loaded during the browser research attempt; do not retry with another model without user direction.
