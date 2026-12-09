"""Structured single-line JSON audit logging without secret or prompt leakage."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from typing import Any, Callable, Mapping

from redaction import redact_text

STAGE_RECEIVED = "RECEIVED"
STAGE_VALIDATED = "VALIDATED"
STAGE_EVIDENCE_COLLECTED = "EVIDENCE_COLLECTED"
STAGE_MODEL_INVOKED = "MODEL_INVOKED"
STAGE_MODEL_RESPONSE_VALIDATED = "MODEL_RESPONSE_VALIDATED"
STAGE_BRANCH_CREATED = "BRANCH_CREATED"
STAGE_COMMIT_CREATED = "COMMIT_CREATED"
STAGE_PULL_REQUEST_CREATED = "PULL_REQUEST_CREATED"
STAGE_FAILED = "FAILED"

FORBIDDEN_LOG_KEYS: frozenset[str] = frozenset(
    {
        "authorization",
        "token",
        "github_token",
        "access_token",
        "auth_token",
        "secret",
        "aws_secret_access_key",
        "secret_access_key",
        "secret_key",
        "password",
        "passwd",
        "api_key",
        "apikey",
        "private_key",
        "prompt",
        "raw_response",
        "system_prompt",
        "user_prompt",
    }
)


def _sanitize_value(value: Any) -> Any:
    """Recursively drop forbidden keys and redact string values."""
    if isinstance(value, Mapping):
        sanitized: dict[str, Any] = {}
        for raw_key, item in value.items():
            key_str = str(raw_key)
            if key_str.strip().lower() in FORBIDDEN_LOG_KEYS:
                continue
            sanitized[key_str] = _sanitize_value(item)
        return sanitized
    if isinstance(value, (list, tuple)):
        return [_sanitize_value(item) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return redact_text(str(value))


class StructuredLogger:
    """Emits single-line JSON logs for each orchestrator pipeline stage."""

    def __init__(
        self,
        logger: logging.Logger | None = None,
        *,
        emit_fn: Callable[[str], None] | None = None,
        name: str = "orchestrator",
    ) -> None:
        self._emit_fn = emit_fn
        if logger is not None:
            self._logger = logger
        else:
            self._logger = logging.getLogger(name)
            if self._logger.level == logging.NOTSET:
                self._logger.setLevel(logging.INFO)

    def log_stage(
        self,
        stage: str,
        *,
        correlation_id: str = "",
        incident_id: str = "",
        level: str = "INFO",
        details: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Serialize and emit a structured stage log event."""
        normalized_level = level.upper()
        record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "level": normalized_level,
            "stage": stage,
            "correlation_id": redact_text(correlation_id),
            "incident_id": redact_text(incident_id),
            "details": _sanitize_value(dict(details or {})),
        }
        serialized = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        if self._emit_fn is not None:
            self._emit_fn(serialized)
        else:
            numeric_level = getattr(logging, normalized_level, logging.INFO)
            self._logger.log(numeric_level, serialized)
        return record

    def info(
        self,
        stage: str,
        *,
        correlation_id: str = "",
        incident_id: str = "",
        details: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Emit an INFO-level structured stage log."""
        return self.log_stage(
            stage,
            correlation_id=correlation_id,
            incident_id=incident_id,
            level="INFO",
            details=details,
        )

    def error(
        self,
        stage: str,
        *,
        correlation_id: str = "",
        incident_id: str = "",
        details: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Emit an ERROR-level structured stage log."""
        return self.log_stage(
            stage,
            correlation_id=correlation_id,
            incident_id=incident_id,
            level="ERROR",
            details=details,
        )
