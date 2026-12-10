"""Regression tests for Gate 2 empirical edge-case and security findings."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from config import DEFAULT_ALLOWED_FILES, OrchestratorConfig  # noqa: E402
from errors import PatchValidationError  # noqa: E402
from evidence import parse_log_events  # noqa: E402
from incident import build_incident_context  # noqa: E402
from logging_utils import STAGE_RECEIVED, StructuredLogger  # noqa: E402
from patch_validation import validate_and_apply_patches  # noqa: E402
from redaction import contains_secret, redact_text  # noqa: E402
from response_validation import (  # noqa: E402
    EvidenceItem,
    ProposedChange,
    ValidatedModelResponse,
)

FIXTURES_DIR = REPO_ROOT / "fixtures"


def test_redact_text_does_not_corrupt_empty_quoted_secret_fields() -> None:
    """Empty quoted secret assignments (e.g. JSON '') must not eat subsequent fields."""
    json_payload = '{"password": "", "ok": 1}'
    single_quoted = "password='', user='alice'"

    assert contains_secret(json_payload) is False
    assert redact_text(json_payload) == json_payload

    assert contains_secret(single_quoted) is False
    assert redact_text(single_quoted) == single_quoted


def test_build_incident_context_falls_back_to_event_time_when_state_timestamp_is_blank_or_non_str() -> None:
    """build_incident_context must use the same timestamp fallback logic as validate_alarm_event."""
    base_event = json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))
    config = OrchestratorConfig.from_env({"MODEL_MODE": "mock"})

    ws_event = copy.deepcopy(base_event)
    ws_event["detail"]["state"]["timestamp"] = "   "
    ws_event["time"] = "2026-12-06T12:00:00Z"
    ctx_ws = build_incident_context(ws_event, config, correlation_id="corr-ws")
    assert ctx_ws.state_changed_at == "2026-12-06T12:00:00.000000Z"

    int_event = copy.deepcopy(base_event)
    int_event["detail"]["state"]["timestamp"] = 12345
    int_event["time"] = "2026-12-06T12:00:00Z"
    ctx_int = build_incident_context(int_event, config, correlation_id="corr-int")
    assert ctx_int.state_changed_at == "2026-12-06T12:00:00.000000Z"


def test_structured_logger_drops_extended_secret_keys_without_false_positives() -> None:
    """StructuredLogger must drop github_token/access_token/aws_secret_access_key while keeping safe keys."""
    emitted: list[str] = []
    logger = StructuredLogger(emit_fn=emitted.append)

    logger.info(
        STAGE_RECEIVED,
        correlation_id="corr-sec-1",
        details={
            "github_token": "raw-unprefixed-secret-1",
            "access_token": "raw-unprefixed-secret-2",
            "auth_token": "raw-unprefixed-secret-3",
            "aws_secret_access_key": "raw-unprefixed-secret-4",
            "secret_access_key": "raw-unprefixed-secret-5",
            "secret_key": "raw-unprefixed-secret-6",
            "passwd": "raw-unprefixed-secret-7",
            "apikey": "raw-unprefixed-secret-8",
            "github_token_parameter_name": "/aws-self-healing-agent/github-token",
            "max_output_tokens": 1500,
        },
    )

    payload = emitted[-1]
    for idx in range(1, 9):
        assert f"raw-unprefixed-secret-{idx}" not in payload

    parsed = json.loads(payload)
    assert parsed["details"]["github_token_parameter_name"] == "/aws-self-healing-agent/github-token"
    assert parsed["details"]["max_output_tokens"] == 1500


def test_parse_log_events_retains_error_line_when_max_chars_is_tight() -> None:
    """Even when len(raw_lines) <= max_lines, tight max_chars must prioritize error lines."""
    events = [
        {"message": "START RequestId: 11111111-2222-3333-4444-555555555555 Version: $LATEST"},
        {"message": "INFO " + ("A" * 120)},
        {"message": "KeyError: 'REQUIRED_BUCKET'"},
    ]

    evidence = parse_log_events(
        events,
        log_group="/aws/lambda/aws-self-healing-agent-demo",
        max_lines=50,
        max_chars=80,
    )

    assert "KeyError" in "\n".join(evidence.lines)
    assert "KeyError" in evidence.exception_summary


def test_patch_validator_rejects_old_text_inside_multiline_block_comment() -> None:
    """Matches inside /* ... */ HCL block comments in variables = { ... } must be rejected."""
    tf_with_block_comment = (
        'resource "aws_lambda_function" "demo" {\n'
        "  environment {\n"
        "    variables = {\n"
        "      /*\n"
        '      REQUIRED_BUKET = "self-healing-demo"\n'
        "      */\n"
        '      OTHER_VAR = "1"\n'
        "    }\n"
        "  }\n"
        "}\n"
    )
    response = ValidatedModelResponse(
        incident_summary="Demo Lambda failed with KeyError: 'REQUIRED_BUCKET'.",
        root_cause="REQUIRED_BUKET typo in terraform/demo_lambda.tf.",
        evidence=(EvidenceItem(source="cloudwatch_logs", detail="KeyError: 'REQUIRED_BUCKET'"),),
        proposed_changes=(
            ProposedChange(
                file="terraform/demo_lambda.tf",
                old_text='REQUIRED_BUKET = "self-healing-demo"',
                new_text='REQUIRED_BUCKET = "self-healing-demo"',
                reason="Fix typo.",
            ),
        ),
        test_plan=("Run pytest -q",),
        risk_level="low",
        requires_human_approval=True,
    )

    with pytest.raises(PatchValidationError):
        validate_and_apply_patches(
            response,
            current_files={"terraform/demo_lambda.tf": tf_with_block_comment},
            allowed_files=DEFAULT_ALLOWED_FILES,
        )


def test_redact_text_masks_full_secret_when_value_contains_escaped_quotes() -> None:
    """Escaped quotes inside quoted secrets or JSON Authorization headers must not leak trailing secret characters."""
    double_quoted = r'{"password": "abc\"secret_tail", "ok": 1}'
    redacted_double = redact_text(double_quoted)
    assert "secret_tail" not in redacted_double
    assert redacted_double == '{"password": "[REDACTED]", "ok": 1}'
    assert redact_text(redacted_double) == redacted_double

    single_quoted = r"password='abc\'secret_tail', user='alice'"
    redacted_single = redact_text(single_quoted)
    assert "secret_tail" not in redacted_single
    assert redacted_single == "password='[REDACTED]', user='alice'"
    assert redact_text(redacted_single) == redacted_single

    json_auth = r'{"Authorization": "Bearer abc\"secret_tail"}'
    redacted_auth = redact_text(json_auth)
    assert "secret_tail" not in redacted_auth
    assert redacted_auth == '{"Authorization": "[REDACTED_AUTH_HEADER]"}'
    assert redact_text(redacted_auth) == redacted_auth

