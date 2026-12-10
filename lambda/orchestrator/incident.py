"""EventBridge CloudWatch Alarm validation and incident context derivation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import re
from typing import Any, Mapping
import uuid

from config import OrchestratorConfig
from errors import EventValidationError

_INCIDENT_ID_PATTERN = re.compile(r"^[a-z0-9-]+$")


@dataclass(frozen=True)
class IncidentContext:
    """Normalized metadata describing a validated Lambda alarm incident."""

    incident_id: str
    correlation_id: str
    alarm_name: str
    alarm_state: str
    state_reason: str
    state_changed_at: str
    aws_account_id: str
    aws_region: str
    function_name: str
    log_group_name: str
    event_id: str


def _parse_iso_timestamp(timestamp_str: str) -> datetime | None:
    """Parse an ISO-8601 timestamp string into a UTC-aware datetime if valid."""
    cleaned = timestamp_str.strip()
    if not cleaned:
        return None
    if cleaned.endswith("Z"):
        cleaned = f"{cleaned[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(cleaned)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _extract_function_names(detail: Mapping[str, Any]) -> list[str]:
    """Extract FunctionName dimensions from CloudWatch Alarm EventBridge detail."""
    names: list[str] = []

    direct_dims = detail.get("dimensions")
    if isinstance(direct_dims, Mapping):
        fn = direct_dims.get("FunctionName")
        if isinstance(fn, str) and fn.strip():
            names.append(fn.strip())

    config = detail.get("configuration")
    if isinstance(config, Mapping):
        metrics = config.get("metrics")
        if isinstance(metrics, list):
            for entry in metrics:
                if not isinstance(entry, Mapping):
                    continue
                entry_dims = entry.get("dimensions")
                if isinstance(entry_dims, Mapping):
                    fn = entry_dims.get("FunctionName")
                    if isinstance(fn, str) and fn.strip():
                        names.append(fn.strip())
                metric_stat = entry.get("metricStat")
                if isinstance(metric_stat, Mapping):
                    metric = metric_stat.get("metric")
                    if isinstance(metric, Mapping):
                        dims = metric.get("dimensions")
                        if isinstance(dims, Mapping):
                            fn = dims.get("FunctionName")
                            if isinstance(fn, str) and fn.strip():
                                names.append(fn.strip())
    return names


def validate_alarm_event(
    event: Mapping[str, Any],
    expected_alarm_name: str,
    expected_function_name: str | None = None,
) -> None:
    """Validate that an EventBridge event matches the expected CloudWatch Alarm transition."""
    if not isinstance(event, Mapping) or not event:
        raise EventValidationError("Event payload must be a non-empty mapping")

    source = event.get("source")
    if source != "aws.cloudwatch":
        raise EventValidationError(
            f"Unsupported event source: expected 'aws.cloudwatch', got {source!r}"
        )

    detail_type = event.get("detail-type")
    if detail_type != "CloudWatch Alarm State Change":
        raise EventValidationError(
            f"Unsupported detail-type: expected 'CloudWatch Alarm State Change', got {detail_type!r}"
        )

    detail = event.get("detail")
    if not isinstance(detail, Mapping):
        raise EventValidationError("Event 'detail' must be a mapping")

    alarm_name = detail.get("alarmName")
    if not isinstance(alarm_name, str) or alarm_name.strip() != expected_alarm_name:
        raise EventValidationError(
            f"Unexpected alarmName: expected {expected_alarm_name!r}, got {alarm_name!r}"
        )

    state = detail.get("state")
    if not isinstance(state, Mapping):
        raise EventValidationError("Event 'detail.state' must be a mapping")

    state_value = state.get("value")
    if state_value != "ALARM":
        raise EventValidationError(
            f"Alarm state must be 'ALARM', got {state_value!r}"
        )

    state_ts = state.get("timestamp")
    event_ts = event.get("time")
    timestamp_candidate = state_ts if isinstance(state_ts, str) and state_ts.strip() else event_ts
    if not isinstance(timestamp_candidate, str) or not timestamp_candidate.strip():
        raise EventValidationError(
            "Event must include a non-empty timestamp in 'detail.state.timestamp' or 'time'"
        )
    if _parse_iso_timestamp(timestamp_candidate) is None:
        raise EventValidationError("Event timestamp must be a valid ISO-8601 timestamp")

    if expected_function_name:
        function_names = _extract_function_names(detail)
        if not function_names:
            raise EventValidationError(
                "Event must include a usable FunctionName metric dimension"
            )
        if any(fn != expected_function_name for fn in function_names):
            raise EventValidationError(
                f"Mismatched FunctionName dimension: expected {expected_function_name!r}, "
                f"got {function_names!r}"
            )


def derive_incident_id(alarm_name: str, state_changed_at: str) -> str:
    """Derive a deterministic, branch-safe, strictly lowercase incident ID."""
    digest = hashlib.sha256(
        f"{alarm_name.strip()}|{state_changed_at.strip()}".encode("utf-8")
    ).hexdigest()
    parsed = _parse_iso_timestamp(state_changed_at)
    if parsed is not None:
        ts_slug = parsed.strftime("%Y%m%dt%H%M%Sz").lower()
        incident_id = f"{ts_slug}-{digest[:8]}"
    else:
        incident_id = digest[:12]

    if not _INCIDENT_ID_PATTERN.fullmatch(incident_id):
        raise EventValidationError(
            f"Derived incident_id contains invalid characters: {incident_id!r}"
        )
    return incident_id


def build_branch_name(incident_id: str) -> str:
    """Build a deterministic agent branch name from a validated incident ID."""
    if not _INCIDENT_ID_PATTERN.fullmatch(incident_id):
        raise EventValidationError(
            f"incident_id must match ^[a-z0-9-]+$, got {incident_id!r}"
        )
    return f"agent/incident-lambda-env-{incident_id}"


def build_incident_context(
    event: Mapping[str, Any],
    config: OrchestratorConfig,
    correlation_id: str | None = None,
) -> IncidentContext:
    """Validate an EventBridge alarm event and construct an IncidentContext."""
    validate_alarm_event(
        event,
        expected_alarm_name=config.expected_alarm_name,
        expected_function_name=config.target_function_name,
    )

    detail = event["detail"]
    state = detail["state"]
    alarm_name = str(detail["alarmName"]).strip()
    state_ts = state.get("timestamp")
    raw_timestamp = (
        state_ts.strip()
        if isinstance(state_ts, str) and state_ts.strip()
        else str(event.get("time")).strip()
    )
    parsed_timestamp = _parse_iso_timestamp(raw_timestamp)
    if parsed_timestamp is None:
        # Defensive invariant: validation above should have rejected this already.
        raise EventValidationError("Event timestamp must be a valid ISO-8601 timestamp")
    state_changed_at = parsed_timestamp.isoformat(timespec="microseconds").replace("+00:00", "Z")
    state_reason = str(state.get("reason") or "").strip()
    aws_account_id = str(event.get("account") or "").strip()
    aws_region = str(event.get("region") or config.aws_region).strip()
    event_id = str(event.get("id") or "").strip()

    function_names = _extract_function_names(detail)
    function_name = function_names[0] if function_names else config.target_function_name

    incident_id = derive_incident_id(alarm_name, state_changed_at)
    resolved_correlation_id = (
        correlation_id.strip() if correlation_id and correlation_id.strip() else str(uuid.uuid4())
    )

    return IncidentContext(
        incident_id=incident_id,
        correlation_id=resolved_correlation_id,
        alarm_name=alarm_name,
        alarm_state=str(state["value"]),
        state_reason=state_reason,
        state_changed_at=state_changed_at,
        aws_account_id=aws_account_id,
        aws_region=aws_region,
        function_name=function_name,
        log_group_name=config.target_log_group_name,
        event_id=event_id,
    )
