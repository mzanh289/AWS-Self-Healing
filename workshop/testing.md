# Hướng dẫn kiểm thử (Testing Guide)

Tài liệu này gồm hai phần: (1) Kiểm thử cục bộ offline không cần AWS/GitHub và (2) Kiểm thử End-to-End (E2E) thủ công trên AWS sau khi bạn tự triển khai hạ tầng.

> **Lưu ý xác minh:** Toàn bộ bài test offline (`pytest`, `compileall`, JSON fixtures, `MODEL_MODE=mock`) chạy trực tiếp trên máy cục bộ. Các bước tích hợp thực tế với AWS Lambda, CloudWatch, EventBridge, SSM, Amazon Bedrock và GitHub **chưa được kiểm chứng trực tiếp tại môi trường phát triển vì không có credentials thật**; bạn cần chạy thủ công sau khi hoàn thành `workshop/deployment.md`.

---

## Phần A: Kiểm thử Offline tại máy cục bộ (Zero AWS/GitHub APIs)

### 1. Chạy toàn bộ bộ unit test (13 files)

Dùng môi trường cô lập của repository (ví dụ `.venv\\Scripts\\python.exe` trên Windows) và không cài pytest global:

```powershell
.venv\\Scripts\\python.exe -m pytest -q
```

Bộ test bao gồm:
- `tests/test_demo_handler.py` — kiểm tra `KeyError` khi thiếu `REQUIRED_BUCKET` (kể cả khi `REQUIRED_BUKET` tồn tại) và trả về `200` khi đủ biến.
- `tests/test_event_validation.py` — kiểm tra chấp nhận `fixtures/alarm_event.json` và từ chối event sai nguồn/trạng thái/alarm name.
- `tests/test_incident_context.py` — kiểm tra tính xác định của `incident_id`, `branch_name` và `correlation_id`.
- `tests/test_log_parsing.py` — kiểm tra phân tích `fixtures/demo_error.log`, cắt giới hạn dòng/ký tự và báo lỗi nếu log rỗng.
- `tests/test_redaction.py` — kiểm tra che GitHub token, AWS Access Key, header `Authorization`, secret key và private key.
- `tests/test_prompt_builder.py` — kiểm tra tách biệt `SYSTEM POLICY` và `INCIDENT DATA`, gắn nhãn file và giới hạn `max_input_chars`.
- `tests/test_model_response_validation.py` — kiểm tra `fixtures/model_response_valid.json` và từ chối `fixtures/model_response_invalid.json`.
- `tests/test_patch_validation.py` — kiểm tra patch hợp lệ từ `fixtures/broken_lambda.tf` -> `REQUIRED_BUCKET`, và từ chối path traversal, file ngoài allowlist, lệnh shell nguy hiểm.
- `tests/test_gate2_regressions.py` — regression cho redaction, structured logging, timestamp fallback, tight evidence bounds và HCL comment safety.
- `tests/test_github_payload.py` — kiểm tra format PR body 8 mục, payload commit, `load_github_token` từ chối `INITIALIZE_MANUALLY`, chống trùng lặp PR và client retry bằng fake HTTP.
- `tests/test_config_contract.py` — kiểm tra defaults, environment keys, limits, region fallback và mock-vs-Bedrock mode gate mà không parse Terraform.
- `tests/test_pipeline.py` — kiểm tra fake full pipeline: invalid event, duplicate PR before evidence/model, successful branch/commit/PR, branch retry without duplicate commit, strict response failure và injected fail-closed errors.
- `tests/test_infrastructure_contract.py` — kiểm tra kiến trúc Lambda, environment contract, IAM Bedrock direct-model scope, SSM boundary và packaging-related Terraform settings.

### 2. Kiểm tra biên dịch bytecode & JSON fixtures

```powershell
python -m compileall lambda tests
python -m json.tool fixtures/alarm_event.json > $null
python -m json.tool fixtures/model_response_valid.json > $null
python -m json.tool fixtures/model_response_invalid.json > $null
```

### 3. Chạy mô phỏng pipeline cục bộ với `MODEL_MODE=mock`

Bộ test dùng fake CloudWatch Logs, fake Bedrock Converse và in-memory GitHub; không gọi AWS, Bedrock hoặc GitHub thật. `MODEL_MODE=mock` là lựa chọn offline mặc định. `MODEL_MODE=bedrock` chỉ kiểm tra adapter generic Converse bằng fake client; model ID cụ thể và quyền truy cập live chưa được xác minh.

Bạn có thể chạy nhanh pipeline trong Python với `MODEL_MODE=mock` và client giả lập (không gọi AWS hay GitHub thật):

```powershell
$env:MODEL_MODE = "mock"
$env:PYTHONPATH = "lambda/orchestrator"
python -c "
import json
from pathlib import Path
from config import OrchestratorConfig
from model_client import create_model_client
from prompt import build_structured_prompt
from incident import build_incident_context
from evidence import EvidenceBundle, parse_log_events
from response_validation import parse_and_validate_response
from patch_validation import validate_and_apply_patches

cfg = OrchestratorConfig.from_env({'MODEL_MODE': 'mock'})
event = json.loads(Path('fixtures/alarm_event.json').read_text(encoding='utf-8'))
ctx = build_incident_context(event, cfg)
log_ev = parse_log_events([{'message': Path('fixtures/demo_error.log').read_text(encoding='utf-8')}], cfg.target_log_group_name, cfg.max_log_lines, cfg.max_input_chars)
files = {
    'lambda/demo/handler.py': Path('fixtures/broken_lambda.py').read_text(encoding='utf-8'),
    'terraform/demo_lambda.tf': Path('fixtures/broken_lambda.tf').read_text(encoding='utf-8'),
}
prompt = build_structured_prompt(EvidenceBundle(ctx, log_ev, files), cfg.allowed_files, cfg.max_input_chars)
raw = create_model_client(cfg).invoke(prompt)
resp = parse_and_validate_response(raw)
patches = validate_and_apply_patches(resp, files, cfg.allowed_files, cfg.max_patch_chars)
print('Branch:', f'agent/incident-lambda-env-{ctx.incident_id}')
print('Patched file:', patches[0].file)
print('Contains REQUIRED_BUCKET:', 'REQUIRED_BUCKET' in patches[0].updated_content)
"
```

---

## Ranh giới vận hành và rủi ro còn lại / Operational Boundaries and Residual Risks

- EventBridge delivery is at-least-once/best-effort. The Orchestrator supports sequential duplicate and retry checks through the deterministic branch, open-PR lookup and content comparison; it does not provide a durable concurrent lock.
- If a Pull Request is closed while its branch remains, an operator must review or remove the retained branch before retrying. The MVP does not auto-delete branches or auto-recover closed PRs.
- Redaction is heuristic and bounded. It covers known token/key/header patterns but is not a guarantee for novel encodings; keep evidence allowlists narrow and never intentionally provide secrets.
- `ALLOWED_FILES` controls evidence reads. Patch validation is narrower: only allowlisted Terraform environment assignments are patchable. The demo Python handler is evidence-only.
- Every generated change remains a human-reviewed Pull Request. The Orchestrator has no auto-merge, `terraform apply`, or deployment path.

These limitations require named owner/security acceptance before live deployment; this guide does not grant deployment authorization.

---

## Phần B: Kiểm thử End-to-End (E2E) thủ công trên AWS

Thực hiện sau khi hoàn tất `terraform apply` và nạp GitHub token vào SSM (`workshop/deployment.md`):

### Bước 1: Kích hoạt lỗi trên Demo Lambda

```powershell
aws lambda invoke `
  --function-name aws-self-healing-agent-demo `
  --payload '{}' `
  --cli-binary-format raw-in-base64-out `
  --region us-east-1 `
  response.json
Get-Content response.json
```

Kỳ vọng: `aws lambda invoke` trả về `"FunctionError": "Unhandled"` và `response.json` ghi nhận `KeyError` (`'REQUIRED_BUCKET'`). Xóa `response.json` sau khi kiểm tra xong.

### Bước 2: Xác nhận CloudWatch Logs và CloudWatch Alarm

1. Kiểm tra log của Demo Lambda:
   ```powershell
   aws logs tail /aws/lambda/aws-self-healing-agent-demo --since 10m --region us-east-1
   ```
   Xác nhận có dòng `[ERROR] Missing required environment variable: REQUIRED_BUCKET` và `KeyError: 'REQUIRED_BUCKET'`.
2. Theo dõi trạng thái Alarm (đợi 1–2 phút để metric `Errors` được đánh giá):
   ```powershell
   aws cloudwatch describe-alarms `
     --alarm-names aws-self-healing-agent-demo-errors `
     --region us-east-1 `
     --query "MetricAlarms[0].{State:StateValue,Reason:StateReason}"
   ```
   Kỳ vọng: `State` chuyển sang `ALARM`.

### Bước 3: Xác nhận EventBridge và Orchestrator Lambda Logs

Kiểm tra log cấu trúc của Orchestrator Lambda:

```powershell
aws logs tail /aws/lambda/aws-self-healing-agent-orchestrator --since 10m --region us-east-1
```

Xác nhận chuỗi trạng thái JSON theo thứ tự trong cùng một `correlation_id`:
- `RECEIVED` -> `VALIDATED` -> `EVIDENCE_COLLECTED` -> `MODEL_INVOKED` -> `MODEL_RESPONSE_VALIDATED` -> `BRANCH_CREATED` -> `COMMIT_CREATED` -> `PULL_REQUEST_CREATED`.
- Kiểm tra tuyệt đối **không có** token GitHub, `Authorization` header, AWS key hoặc nội dung prompt/raw response nhạy cảm trong log.

### Bước 4: Kiểm tra Pull Request trên GitHub

Mở repository GitHub của bạn:
1. Kiểm tra nhánh mới có dạng `agent/incident-lambda-env-<incident-id>`.
2. Kiểm tra commit với diff chính xác trong `terraform/demo_lambda.tf`: đổi `REQUIRED_BUKET = "self-healing-demo"` thành `REQUIRED_BUCKET = "self-healing-demo"`.
3. Kiểm tra Pull Request có đầy đủ 8 mục (`Incident Summary`, `Root Cause`, `Evidence`, `Proposed Fix`, `Files Changed`, `Test Plan`, `Risk and Limitations`, `Human Approval Required`) kèm thông báo yêu cầu con người phê duyệt trước khi merge/deploy.
4. **Không tự động merge** nếu bạn đang giữ nguyên trạng thái để chụp bằng chứng (`workshop/evidence-checklist.md`).

### Bước 5: Kiểm thử các tình huống Negative (Tùy chọn)

- Gửi trùng sự kiện Alarm với cùng `alarmName` và `timestamp`: Orchestrator trả về `status = "duplicate"` và không gọi Bedrock hay tạo PR thứ hai.
- Tạm thời đặt giá trị SSM parameter về `"INITIALIZE_MANUALLY"`: Orchestrator phải ghi nhận trạng thái `FAILED` an toàn mà không làm lộ giá trị parameter.
