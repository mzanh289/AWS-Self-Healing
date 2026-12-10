"""Unit tests for EventBridge CloudWatch Alarm validation and config bounds."""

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
from errors import ConfigurationError, EventValidationError  # noqa: E402
from incident import build_incident_context, validate_alarm_event  # noqa: E402

FIXTURES_DIR = REPO_ROOT / "fixtures"


def _load_alarm_fixture() -> dict[str, Any]:
    return json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))


def test_valid_alarm_event_fixture_passes_validation() -> None:
    """Canonical alarm_event.json fixture validates cleanly."""
    event = _load_alarm_fixture()

    validate_alarm_event(
        event,
        expected_alarm_name="aws-self-healing-agent-demo-errors",
        expected_function_name="aws-self-healing-agent-demo",
    )

    config = OrchestratorConfig.from_env({"MODEL_MODE": "mock"})
    ctx = build_incident_context(event, config)
    assert ctx.alarm_name == "aws-self-healing-agent-demo-errors"
    assert ctx.alarm_state == "ALARM"
    assert ctx.function_name == "aws-self-healing-agent-demo"


def test_rejects_invalid_event_source() -> None:
    """Non-CloudWatch event sources must be rejected."""
    event = _load_alarm_fixture()
    event["source"] = "aws.ec2"

    with pytest.raises(EventValidationError):
        validate_alarm_event(event, expected_alarm_name="aws-self-healing-agent-demo-errors")


def test_rejects_invalid_detail_type() -> None:
    """Unexpected EventBridge detail-type must be rejected."""
    event = _load_alarm_fixture()
    event["detail-type"] = "Scheduled Event"

    with pytest.raises(EventValidationError):
        validate_alarm_event(event, expected_alarm_name="aws-self-healing-agent-demo-errors")


@pytest.mark.parametrize("state_value", ["OK", "INSUFFICIENT_DATA", "UNKNOWN", ""])
def test_rejects_non_alarm_states(state_value: str) -> None:
    """Only state.value == 'ALARM' may trigger remediation."""
    event = _load_alarm_fixture()
    event["detail"]["state"]["value"] = state_value

    with pytest.raises(EventValidationError):
        validate_alarm_event(event, expected_alarm_name="aws-self-healing-agent-demo-errors")


def test_rejects_wrong_alarm_name() -> None:
    """Events for unrelated alarms must be rejected."""
    event = _load_alarm_fixture()
    event["detail"]["alarmName"] = "unrelated-alarm"

    with pytest.raises(EventValidationError):
        validate_alarm_event(event, expected_alarm_name="aws-self-healing-agent-demo-errors")


def test_rejects_missing_detail_and_missing_state() -> None:
    """Missing detail or detail.state raises EventValidationError."""
    event_no_detail = _load_alarm_fixture()
    del event_no_detail["detail"]
    with pytest.raises(EventValidationError):
        validate_alarm_event(
            event_no_detail,
            expected_alarm_name="aws-self-healing-agent-demo-errors",
        )

    event_no_state = _load_alarm_fixture()
    del event_no_state["detail"]["state"]
    with pytest.raises(EventValidationError):
        validate_alarm_event(
            event_no_state,
            expected_alarm_name="aws-self-healing-agent-demo-errors",
        )


def test_rejects_missing_timestamp() -> None:
    """Event without detail.state.timestamp and event.time must be rejected."""
    event = _load_alarm_fixture()
    event.pop("time", None)
    event["detail"]["state"].pop("timestamp", None)

    with pytest.raises(EventValidationError):
        validate_alarm_event(event, expected_alarm_name="aws-self-healing-agent-demo-errors")


def test_rejects_mismatched_function_name_dimension() -> None:
    """Mismatched FunctionName metric dimension must fail validation."""
    event = copy.deepcopy(_load_alarm_fixture())
    metrics = event["detail"]["configuration"]["metrics"]
    metrics[0]["metricStat"]["metric"]["dimensions"]["FunctionName"] = "some-other-lambda"

    with pytest.raises(EventValidationError):
        validate_alarm_event(
            event,
            expected_alarm_name="aws-self-healing-agent-demo-errors",
            expected_function_name="aws-self-healing-agent-demo",
        )


@pytest.mark.parametrize(
    "mutator",
    [
        lambda event: event["detail"]["configuration"]["metrics"][0]["metricStat"]["metric"].pop("dimensions"),
        lambda event: event["detail"]["configuration"].update({"metrics": [{"metricStat": {}}]}),
        lambda event: event["detail"]["configuration"].update({"metrics": []}),
    ],
)
def test_rejects_missing_or_malformed_function_name_dimension(mutator: Any) -> None:
    """Expected-function validation must fail closed when no usable dimension is present."""
    event = _load_alarm_fixture()
    mutator(event)

    with pytest.raises(EventValidationError):
        validate_alarm_event(
            event,
            expected_alarm_name="aws-self-healing-agent-demo-errors",
            expected_function_name="aws-self-healing-agent-demo",
        )


def test_equivalent_timestamp_instants_normalize_to_identical_incident_identity() -> None:
    config = OrchestratorConfig.from_env({"MODEL_MODE": "mock"})
    first = _load_alarm_fixture()
    second = copy.deepcopy(first)
    first["detail"]["state"]["timestamp"] = "2026-12-10T12:00:00Z"
    second["detail"]["state"]["timestamp"] = "2026-12-10T12:00:00+00:00"
    one = build_incident_context(first, config)
    two = build_incident_context(second, config)
    assert one.incident_id == two.incident_id
    assert one.state_changed_at == two.state_changed_at == "2026-12-10T12:00:00.000000Z"


@pytest.mark.parametrize("bad_timestamp", ["not-a-time", "2026-13-40T99:99:99Z"])
def test_rejects_malformed_nonempty_state_timestamp_even_with_event_time(bad_timestamp: str) -> None:
    event = _load_alarm_fixture()
    event["detail"]["state"]["timestamp"] = bad_timestamp
    with pytest.raises(EventValidationError, match="ISO-8601"):
        validate_alarm_event(event, expected_alarm_name="aws-self-healing-agent-demo-errors")


def test_config_from_env_validation_rejects_invalid_settings() -> None:
    """OrchestratorConfig validates model_mode, bedrock_model_id, and integer bounds."""
    with pytest.raises(ConfigurationError):
        OrchestratorConfig.from_env({"MODEL_MODE": "invalid-mode"})

    with pytest.raises(ConfigurationError):
        OrchestratorConfig.from_env({"MODEL_MODE": "bedrock", "BEDROCK_MODEL_ID": ""})

    with pytest.raises(ConfigurationError):
        OrchestratorConfig.from_env({"MODEL_MODE": "mock", "MAX_LOG_LINES": "0"})

    with pytest.raises(ConfigurationError):
        OrchestratorConfig.from_env({"MODEL_MODE": "mock", "MAX_INPUT_CHARS": "-5"})
