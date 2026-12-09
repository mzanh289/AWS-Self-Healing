"""Unit tests for deterministic incident IDs, branch naming, and IncidentContext."""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from config import OrchestratorConfig  # noqa: E402
from errors import EventValidationError  # noqa: E402
from incident import (  # noqa: E402
    build_branch_name,
    build_incident_context,
    derive_incident_id,
)

FIXTURES_DIR = REPO_ROOT / "fixtures"


def _load_alarm_fixture() -> dict[str, Any]:
    return json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))


def test_derive_incident_id_is_deterministic_and_branch_safe() -> None:
    """Same alarm name and timestamp yield identical lowercase slug."""
    incident_a = derive_incident_id(
        "aws-self-healing-agent-demo-errors",
        "2026-12-06T12:34:56.000+0000",
    )
    incident_b = derive_incident_id(
        "aws-self-healing-agent-demo-errors",
        "2026-12-06T12:34:56.000+0000",
    )

    assert incident_a == incident_b
    assert re.fullmatch(r"^[a-z0-9-]+$", incident_a)
    assert re.fullmatch(r"^20261206t123456z-[0-9a-f]{8}$", incident_a)


def test_derive_incident_id_fallback_on_unparseable_timestamp() -> None:
    """Unparseable timestamp still produces deterministic branch-safe hash slug."""
    incident_id = derive_incident_id("demo-alarm", "not-a-valid-iso-timestamp")
    assert re.fullmatch(r"^[a-z0-9-]+$", incident_id)
    assert len(incident_id) == 12


def test_derive_incident_id_differs_across_inputs() -> None:
    """Different alarms or timestamps yield distinct incident IDs."""
    id_1 = derive_incident_id("alarm-a", "2026-12-06T12:34:56Z")
    id_2 = derive_incident_id("alarm-b", "2026-12-06T12:34:56Z")
    id_3 = derive_incident_id("alarm-a", "2026-12-06T12:35:56Z")

    assert len({id_1, id_2, id_3}) == 3


def test_build_branch_name_formats_and_validates() -> None:
    """Branch names use agent/incident-lambda-env-<id> and reject unsafe IDs."""
    assert build_branch_name("20261206t123456z-abcd1234") == (
        "agent/incident-lambda-env-20261206t123456z-abcd1234"
    )

    for bad_id in ["", "UPPERCASE", "has space", "../escape", "a/b"]:
        with pytest.raises((EventValidationError, ValueError)):
            build_branch_name(bad_id)


def test_build_incident_context_and_duplicate_delivery_determinism() -> None:
    """Duplicate EventBridge deliveries produce identical incident_id and branch."""
    event_1 = _load_alarm_fixture()
    event_2 = copy.deepcopy(event_1)
    event_2["id"] = "duplicate-delivery-event-id-999"

    config = OrchestratorConfig.from_env({"MODEL_MODE": "mock"})
    ctx_1 = build_incident_context(event_1, config, correlation_id="corr-001")
    ctx_2 = build_incident_context(event_2, config)

    assert ctx_1.correlation_id == "corr-001"
    assert ctx_2.correlation_id != ""
    assert ctx_1.incident_id == ctx_2.incident_id
    assert build_branch_name(ctx_1.incident_id) == build_branch_name(ctx_2.incident_id)
    assert ctx_1.log_group_name == config.target_log_group_name
    assert ctx_1.function_name == config.target_function_name
    assert ctx_1.alarm_state == "ALARM"
