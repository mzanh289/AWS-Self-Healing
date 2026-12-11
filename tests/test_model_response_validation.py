"""Unit tests for model response schema validation and Mock/Bedrock model clients."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from config import OrchestratorConfig  # noqa: E402
from errors import (  # noqa: E402
    ConfigurationError,
    ModelInvocationError,
    ResponseValidationError,
)
from evidence import EvidenceBundle, LogEvidence  # noqa: E402
from incident import IncidentContext  # noqa: E402
from model_client import (  # noqa: E402
    BedrockModelClient,
    MockModelClient,
    create_model_client,
)
from prompt import build_structured_prompt  # noqa: E402
from response_validation import (  # noqa: E402
    ValidatedModelResponse,
    parse_and_validate_response,
)

FIXTURES_DIR = REPO_ROOT / "fixtures"

REQUIRED_KEYS = (
    "incident_summary",
    "root_cause",
    "evidence",
    "proposed_changes",
    "test_plan",
    "risk_level",
    "requires_human_approval",
)


def _load_valid_response_dict() -> dict[str, Any]:
    return json.loads(
        (FIXTURES_DIR / "model_response_valid.json").read_text(encoding="utf-8")
    )


def _make_sample_prompt():
    incident = IncidentContext(
        incident_id="20261206t123456z-abcd1234",
        correlation_id="corr-model-1",
        alarm_name="aws-self-healing-agent-demo-errors",
        alarm_state="ALARM",
        state_reason="Threshold Crossed",
        state_changed_at="2026-12-06T12:34:56.000+0000",
        aws_account_id="123456789012",
        aws_region="us-east-1",
        function_name="aws-self-healing-agent-demo",
        log_group_name="/aws/lambda/aws-self-healing-agent-demo",
        event_id="evt-1",
    )
    logs = LogEvidence(
        log_group=incident.log_group_name,
        lines=("[ERROR] KeyError: 'REQUIRED_BUCKET'",),
        truncated=False,
        exception_summary="KeyError: 'REQUIRED_BUCKET'",
    )
    evidence = EvidenceBundle(
        incident=incident,
        logs=logs,
        files={
            "lambda/demo/handler.py": 'bucket = os.environ["REQUIRED_BUCKET"]\n',
            "terraform/demo_lambda.tf": 'REQUIRED_BUKET = "self-healing-demo"\n',
        },
    )
    return build_structured_prompt(
        evidence,
        allowed_files=["lambda/demo/handler.py", "terraform/demo_lambda.tf"],
        max_input_chars=12000,
    )


class FakeBedrockRuntimeClient:
    """Duck-typed Bedrock Runtime client for offline converse() tests."""

    def __init__(self, responses: list[dict[str, Any] | Exception]) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def converse(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        next_item = self._responses.pop(0)
        if isinstance(next_item, Exception):
            raise next_item
        return next_item


def test_valid_model_response_fixture_and_fenced_json_validate() -> None:
    """Canonical model_response_valid.json and markdown-fenced JSON pass validation."""
    raw_text = (FIXTURES_DIR / "model_response_valid.json").read_text(encoding="utf-8")

    validated = parse_and_validate_response(raw_text)
    assert isinstance(validated, ValidatedModelResponse)
    assert validated.requires_human_approval is True
    assert validated.risk_level in {"low", "medium", "high"}
    assert len(validated.proposed_changes) >= 1
    assert "REQUIRED_BUKET" in validated.proposed_changes[0].old_text
    assert "REQUIRED_BUCKET" in validated.proposed_changes[0].new_text

    fenced = f"```json\n{raw_text}\n```"
    validated_fenced = parse_and_validate_response(fenced)
    assert validated_fenced == validated


def test_invalid_model_response_fixture_is_rejected() -> None:
    """Canonical model_response_invalid.json fails validation."""
    raw_text = (FIXTURES_DIR / "model_response_invalid.json").read_text(encoding="utf-8")

    with pytest.raises(ResponseValidationError):
        parse_and_validate_response(raw_text)


def test_rejects_duplicate_json_object_keys() -> None:
    """Duplicate JSON keys fail closed instead of silently choosing the last value."""
    valid_json = (FIXTURES_DIR / "model_response_valid.json").read_text(encoding="utf-8")
    duplicate_top_level = valid_json.replace(
        '"risk_level": "low",', '"risk_level": "low",\n  "risk_level": "high",', 1
    )
    duplicate_nested = valid_json.replace(
        '"source": "cloudwatch_logs",',
        '"source": "cloudwatch_logs", "source": "duplicate",',
        1,
    )

    for duplicate_json in (duplicate_top_level, duplicate_nested):
        with pytest.raises(ResponseValidationError, match="duplicate JSON object key"):
            parse_and_validate_response(duplicate_json)


@pytest.mark.parametrize("missing_key", REQUIRED_KEYS)
def test_rejects_missing_required_keys(missing_key: str) -> None:
    """Omitting any of the 7 required schema keys raises ResponseValidationError."""
    payload = _load_valid_response_dict()
    del payload[missing_key]

    with pytest.raises(ResponseValidationError):
        parse_and_validate_response(payload)


def test_rejects_extra_keys_and_invalid_values() -> None:
    """Extra keys, false approval, no-op diff, invalid risk_level, and bad JSON fail."""
    extra = _load_valid_response_dict()
    extra["unexpected_key"] = "nope"
    with pytest.raises(ResponseValidationError):
        parse_and_validate_response(extra)

    false_approval = _load_valid_response_dict()
    false_approval["requires_human_approval"] = False
    with pytest.raises(ResponseValidationError):
        parse_and_validate_response(false_approval)

    noop_diff = copy.deepcopy(_load_valid_response_dict())
    noop_diff["proposed_changes"][0]["new_text"] = noop_diff["proposed_changes"][0][
        "old_text"
    ]
    with pytest.raises(ResponseValidationError):
        parse_and_validate_response(noop_diff)

    bad_risk = _load_valid_response_dict()
    bad_risk["risk_level"] = "critical"
    with pytest.raises(ResponseValidationError):
        parse_and_validate_response(bad_risk)

    with pytest.raises(ResponseValidationError):
        parse_and_validate_response("{not valid json")

    with pytest.raises(ResponseValidationError):
        parse_and_validate_response("[]")


def test_response_validator_rejects_oversized_fields_and_lists() -> None:
    payload = _load_valid_response_dict()
    payload["incident_summary"] = "x" * 2001
    with pytest.raises(ResponseValidationError, match="2000 characters"):
        parse_and_validate_response(payload)

    payload = _load_valid_response_dict()
    payload["test_plan"] = payload["test_plan"] * 11
    with pytest.raises(ResponseValidationError, match="10 items"):
        parse_and_validate_response(payload)

    payload = _load_valid_response_dict()
    with pytest.raises(ResponseValidationError, match="character budget"):
        parse_and_validate_response(json.dumps(payload) + (" " * 20_001))


def test_mock_model_client_returns_valid_patch_proposal() -> None:
    """MockModelClient emits valid 7-key JSON proposing REQUIRED_BUKET -> REQUIRED_BUCKET."""
    config = OrchestratorConfig.from_env({"MODEL_MODE": "mock"})
    client = create_model_client(config)
    assert isinstance(client, MockModelClient)

    raw_output = client.invoke(_make_sample_prompt())
    validated = parse_and_validate_response(raw_output)
    assert validated.requires_human_approval is True
    assert any(
        c.file == "terraform/demo_lambda.tf"
        and "REQUIRED_BUKET" in c.old_text
        and "REQUIRED_BUCKET" in c.new_text
        for c in validated.proposed_changes
    )


def test_bedrock_model_client_requires_model_id_and_retries_transient_errors() -> None:
    """BedrockModelClient requires model_id, invokes Converse, and retries safely."""
    with pytest.raises((ModelInvocationError, ConfigurationError, ValueError)):
        BedrockModelClient(model_id="", region="us-east-1", max_output_tokens=1500)

    valid_json_text = (FIXTURES_DIR / "model_response_valid.json").read_text(
        encoding="utf-8"
    )
    fake_runtime = FakeBedrockRuntimeClient(
        responses=[
            TimeoutError("transient timeout"),
            {
                "output": {
                    "message": {
                        "content": [{"text": valid_json_text}],
                    }
                }
            },
        ]
    )

    config = OrchestratorConfig.from_env(
        {
            "MODEL_MODE": "bedrock",
            "BEDROCK_MODEL_ID": "amazon.nova-lite-v1:0",
            "AWS_REGION": "us-east-1",
        }
    )
    client = create_model_client(config, bedrock_client=fake_runtime)
    assert isinstance(client, BedrockModelClient)

    output = client.invoke(_make_sample_prompt())
    assert parse_and_validate_response(output).requires_human_approval is True
    assert len(fake_runtime.calls) == 2
    assert fake_runtime.calls[0]["modelId"] == "amazon.nova-lite-v1:0"
    assert fake_runtime.calls[0]["inferenceConfig"]["temperature"] == 0.0
    assert fake_runtime.calls[0]["inferenceConfig"]["maxTokens"] == 1500


def test_bedrock_client_has_bounded_timeouts_within_lambda_budget(monkeypatch) -> None:
    """Only the adapter's two total network attempts fit the model retry budget."""
    from types import ModuleType

    captured: dict[str, Any] = {}

    class FakeConfig:
        def __init__(self, **kwargs: Any) -> None:
            self.options = kwargs

    def fake_client(service_name: str, *, region_name: str, config: Any) -> object:
        captured.update(service=service_name, region=region_name, config=config)
        return object()

    boto3_module = ModuleType("boto3")
    boto3_module.client = fake_client  # type: ignore[attr-defined]
    botocore_module = ModuleType("botocore")
    botocore_module.__path__ = []  # type: ignore[attr-defined]
    config_module = ModuleType("botocore.config")
    config_module.Config = FakeConfig  # type: ignore[attr-defined]

    monkeypatch.setitem(sys.modules, "boto3", boto3_module)
    monkeypatch.setitem(sys.modules, "botocore", botocore_module)
    monkeypatch.setitem(sys.modules, "botocore.config", config_module)

    client = BedrockModelClient("amazon.nova-lite-v1:0")
    client._default_client()

    assert client.max_retries == 1
    assert captured["service"] == "bedrock-runtime"
    assert captured["region"] == "us-east-1"
    assert captured["config"].options == {
        "connect_timeout": 3,
        "read_timeout": 20,
        "retries": {"max_attempts": 0},
    }


def test_bedrock_model_client_raises_after_exhausting_retries() -> None:
    """Persistent Bedrock errors raise ModelInvocationError without infinite retries."""
    failing_runtime = FakeBedrockRuntimeClient(
        responses=[
            RuntimeError("err 1"),
            RuntimeError("err 2"),
            RuntimeError("err 3"),
        ]
    )
    client = BedrockModelClient(
        model_id="amazon.nova-lite-v1:0",
        region="us-east-1",
        max_output_tokens=1500,
        bedrock_client=failing_runtime,
        max_retries=2,
    )

    with pytest.raises(ModelInvocationError):
        client.invoke(_make_sample_prompt())
    assert len(failing_runtime.calls) <= 3
