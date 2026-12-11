"""Strict JSON schema and policy validation for model responses."""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any, Mapping

from errors import ResponseValidationError

_REQUIRED_TOP_LEVEL_KEYS: frozenset[str] = frozenset(
    {
        "incident_summary",
        "root_cause",
        "evidence",
        "proposed_changes",
        "test_plan",
        "risk_level",
        "requires_human_approval",
    }
)
_VALID_RISK_LEVELS: frozenset[str] = frozenset({"low", "medium", "high"})
_MAX_RESPONSE_CHARS = 20_000
_MAX_TEXT_FIELD_CHARS = 2_000
_MAX_EVIDENCE_ITEMS = 10
_MAX_PROPOSED_CHANGES = 5
_MAX_TEST_PLAN_ITEMS = 10
_MARKDOWN_FENCE_PATTERN = re.compile(
    r"^\s*```(?:json)?\s*([\s\S]*?)\s*```\s*$",
    re.IGNORECASE,
)


class _DuplicateJSONKeyError(ValueError):
    """Raised when any JSON object repeats a member name."""


def _unique_object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build JSON objects only when every member name is unique."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateJSONKeyError(key)
        result[key] = value
    return result


@dataclass(frozen=True)
class EvidenceItem:
    """Single piece of incident evidence cited by the model."""

    source: str
    detail: str


@dataclass(frozen=True)
class ProposedChange:
    """Single proposed text replacement in an allowlisted file."""

    file: str
    old_text: str
    new_text: str
    reason: str


@dataclass(frozen=True)
class ValidatedModelResponse:
    """Validated, strongly typed model remediation proposal."""

    incident_summary: str
    root_cause: str
    evidence: tuple[EvidenceItem, ...]
    proposed_changes: tuple[ProposedChange, ...]
    test_plan: tuple[str, ...]
    risk_level: str
    requires_human_approval: bool


def _strip_json_fences(raw_text: str) -> str:
    """Strip optional markdown ```json fences around a JSON response."""
    stripped = raw_text.strip()
    match = _MARKDOWN_FENCE_PATTERN.match(stripped)
    if match:
        return match.group(1).strip()
    return stripped


def _require_non_empty_str(value: Any, field_name: str) -> str:
    """Validate that a field is a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise ResponseValidationError(f"Field '{field_name}' must be a non-empty string")
    stripped = value.strip()
    if len(stripped) > _MAX_TEXT_FIELD_CHARS:
        raise ResponseValidationError(f"Field '{field_name}' exceeds {_MAX_TEXT_FIELD_CHARS} characters")
    return stripped


def parse_and_validate_response(
    raw_response: str | Mapping[str, Any],
) -> ValidatedModelResponse:
    """Parse and validate the model's strict 7-key JSON remediation output."""
    if isinstance(raw_response, str):
        if len(raw_response) > _MAX_RESPONSE_CHARS:
            raise ResponseValidationError("Model response exceeds maximum character budget")
        cleaned = _strip_json_fences(raw_response)
        if not cleaned:
            raise ResponseValidationError("Model response is empty")
        try:
            parsed: Any = json.loads(cleaned, object_pairs_hook=_unique_object_pairs)
        except _DuplicateJSONKeyError as exc:
            raise ResponseValidationError(
                "Model response contains duplicate JSON object key"
            ) from exc
        except json.JSONDecodeError as exc:
            raise ResponseValidationError("Model response is not valid JSON") from exc
    elif isinstance(raw_response, Mapping):
        try:
            if len(json.dumps(raw_response, ensure_ascii=False)) > _MAX_RESPONSE_CHARS:
                raise ResponseValidationError("Model response exceeds maximum character budget")
        except (TypeError, ValueError) as exc:
            raise ResponseValidationError("Model response is not JSON-serializable") from exc
        parsed = dict(raw_response)
    else:
        raise ResponseValidationError("Model response must be a JSON string or mapping")

    if not isinstance(parsed, Mapping):
        raise ResponseValidationError("Model response JSON root must be an object")

    actual_keys = set(parsed.keys())
    if actual_keys != _REQUIRED_TOP_LEVEL_KEYS:
        missing = sorted(_REQUIRED_TOP_LEVEL_KEYS - actual_keys)
        extra = sorted(actual_keys - _REQUIRED_TOP_LEVEL_KEYS)
        raise ResponseValidationError(
            f"Model response keys mismatch (missing={missing}, extra={extra})"
        )

    incident_summary = _require_non_empty_str(parsed["incident_summary"], "incident_summary")
    root_cause = _require_non_empty_str(parsed["root_cause"], "root_cause")

    raw_evidence = parsed["evidence"]
    if not isinstance(raw_evidence, list) or not raw_evidence:
        raise ResponseValidationError("Field 'evidence' must be a non-empty list")
    if len(raw_evidence) > _MAX_EVIDENCE_ITEMS:
        raise ResponseValidationError(f"Field 'evidence' exceeds {_MAX_EVIDENCE_ITEMS} items")
    evidence_items: list[EvidenceItem] = []
    for idx, item in enumerate(raw_evidence):
        if not isinstance(item, Mapping):
            raise ResponseValidationError(f"evidence[{idx}] must be an object")
        if set(item.keys()) != {"source", "detail"}:
            raise ResponseValidationError(
                f"evidence[{idx}] must contain exact keys ['detail', 'source']"
            )
        evidence_items.append(
            EvidenceItem(
                source=_require_non_empty_str(item["source"], f"evidence[{idx}].source"),
                detail=_require_non_empty_str(item["detail"], f"evidence[{idx}].detail"),
            )
        )

    raw_changes = parsed["proposed_changes"]
    if not isinstance(raw_changes, list) or not raw_changes:
        raise ResponseValidationError("Field 'proposed_changes' must be a non-empty list")
    if len(raw_changes) > _MAX_PROPOSED_CHANGES:
        raise ResponseValidationError(f"Field 'proposed_changes' exceeds {_MAX_PROPOSED_CHANGES} items")
    proposed_changes: list[ProposedChange] = []
    for idx, item in enumerate(raw_changes):
        if not isinstance(item, Mapping):
            raise ResponseValidationError(f"proposed_changes[{idx}] must be an object")
        if set(item.keys()) != {"file", "old_text", "new_text", "reason"}:
            raise ResponseValidationError(
                f"proposed_changes[{idx}] must contain exact keys ['file', 'new_text', 'old_text', 'reason']"
            )
        file_path = _require_non_empty_str(item["file"], f"proposed_changes[{idx}].file")
        old_text = item["old_text"]
        new_text = item["new_text"]
        if not isinstance(old_text, str) or not old_text.strip():
            raise ResponseValidationError(
                f"proposed_changes[{idx}].old_text must be a non-empty string"
            )
        if not isinstance(new_text, str) or not new_text.strip():
            raise ResponseValidationError(
                f"proposed_changes[{idx}].new_text must be a non-empty string"
            )
        if old_text == new_text:
            raise ResponseValidationError(
                f"proposed_changes[{idx}] must have old_text != new_text"
            )
        reason = _require_non_empty_str(item["reason"], f"proposed_changes[{idx}].reason")
        proposed_changes.append(
            ProposedChange(
                file=file_path,
                old_text=old_text,
                new_text=new_text,
                reason=reason,
            )
        )

    raw_test_plan = parsed["test_plan"]
    if not isinstance(raw_test_plan, list) or not raw_test_plan:
        raise ResponseValidationError("Field 'test_plan' must be a non-empty list")
    if len(raw_test_plan) > _MAX_TEST_PLAN_ITEMS:
        raise ResponseValidationError(f"Field 'test_plan' exceeds {_MAX_TEST_PLAN_ITEMS} items")
    test_plan_items = tuple(
        _require_non_empty_str(step, f"test_plan[{idx}]")
        for idx, step in enumerate(raw_test_plan)
    )

    risk_level = parsed["risk_level"]
    if not isinstance(risk_level, str) or risk_level not in _VALID_RISK_LEVELS:
        raise ResponseValidationError(
            f"Field 'risk_level' must be one of {sorted(_VALID_RISK_LEVELS)}, got {risk_level!r}"
        )

    requires_human_approval = parsed["requires_human_approval"]
    if not isinstance(requires_human_approval, bool) or requires_human_approval is not True:
        raise ResponseValidationError("Field 'requires_human_approval' must be boolean true")

    return ValidatedModelResponse(
        incident_summary=incident_summary,
        root_cause=root_cause,
        evidence=tuple(evidence_items),
        proposed_changes=tuple(proposed_changes),
        test_plan=test_plan_items,
        risk_level=risk_level,
        requires_human_approval=True,
    )
