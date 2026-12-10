"""Bounded CloudWatch Logs and allowlisted repository evidence collection."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import posixpath
from pathlib import PurePosixPath
import re
from typing import Any, Mapping, Sequence

from errors import EvidenceCollectionError
from incident import IncidentContext
from redaction import contains_secret, redact_text

_ERROR_MARKER_PATTERN = re.compile(
    r"(Traceback|KeyError|\b\w*Error\b|\b\w*Exception\b|\[ERROR\]|\bERROR\b)"
)
_SPECIFIC_EXCEPTION_PATTERN = re.compile(
    r"([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)\s*:\s*[^\r\n]+)"
)
_MAX_PAGINATION_ROUNDS = 3


@dataclass(frozen=True)
class LogEvidence:
    """Bounded, redacted CloudWatch log excerpt and extracted exception summary."""

    log_group: str
    lines: tuple[str, ...]
    truncated: bool
    exception_summary: str


@dataclass(frozen=True)
class EvidenceBundle:
    """All sanitized evidence passed to the prompt builder."""

    incident: IncidentContext
    logs: LogEvidence
    files: dict[str, str]


def _default_logs_client(region: str) -> Any:
    """Lazily instantiate a boto3 CloudWatch Logs client with bounded timeouts."""
    import boto3
    from botocore.config import Config as BotoConfig

    return boto3.client(
        "logs",
        region_name=region,
        config=BotoConfig(
            connect_timeout=5,
            read_timeout=10,
            retries={"max_attempts": 2},
        ),
    )


def _extract_exception_summary(lines: Sequence[str]) -> str:
    """Extract the most informative error/exception summary line from log lines."""
    specific_matches: list[str] = []
    generic_matches: list[str] = []

    for line in lines:
        spec = _SPECIFIC_EXCEPTION_PATTERN.search(line)
        if spec:
            specific_matches.append(spec.group(1).strip())
        elif _ERROR_MARKER_PATTERN.search(line):
            generic_matches.append(line.strip())

    if specific_matches:
        return specific_matches[-1]
    if generic_matches:
        return generic_matches[-1]
    return ""


def parse_log_events(
    events: Sequence[Mapping[str, Any]],
    log_group: str,
    max_lines: int,
    max_chars: int,
) -> LogEvidence:
    """Extract, redact, prioritize, and bound CloudWatch log event messages."""
    if max_lines < 1 or max_chars < 1:
        raise EvidenceCollectionError("max_lines and max_chars must be >= 1")

    raw_lines: list[str] = []
    for event in events:
        if not isinstance(event, Mapping):
            continue
        message = event.get("message")
        if not isinstance(message, str):
            continue
        # Redact before splitting: a credential fragmented across physical log lines
        # must not leave its continuation visible as a separate evidence item.
        cleaned_message = redact_text(message)
        if contains_secret(cleaned_message):
            raise EvidenceCollectionError("Potential secret remains in collected log evidence")
        for subline in cleaned_message.splitlines():
            cleaned = subline.rstrip()
            if cleaned.strip():
                raw_lines.append(cleaned)

    if not raw_lines:
        return LogEvidence(
            log_group=log_group,
            lines=(),
            truncated=False,
            exception_summary="",
        )

    # Identify error/traceback lines and prioritize them with surrounding context
    # whenever either max_lines or max_chars requires truncation.
    error_indices = [
        idx for idx, line in enumerate(raw_lines) if _ERROR_MARKER_PATTERN.search(line)
    ]
    total_raw_chars = sum(len(line) for line in raw_lines) + max(0, len(raw_lines) - 1)

    if len(raw_lines) <= max_lines and total_raw_chars <= max_chars:
        bounded_lines = raw_lines
        truncated = False
    else:
        truncated = True
        chosen_map: dict[int, str] = {}
        used_chars = 0

        def _try_add_index(idx: int, *, allow_slice_if_empty: bool = False) -> None:
            nonlocal used_chars
            if idx in chosen_map or len(chosen_map) >= max_lines:
                return
            line = raw_lines[idx]
            separator_cost = 1 if chosen_map else 0
            remaining = max_chars - used_chars - separator_cost
            if remaining <= 0:
                return
            if len(line) <= remaining:
                chosen_map[idx] = line
                used_chars += separator_cost + len(line)
            elif allow_slice_if_empty and not chosen_map:
                chosen_map[idx] = line[:remaining]
                used_chars += len(chosen_map[idx])

        if error_indices:
            # 1. Always prioritize error/traceback lines (newest first if budget is tight).
            for idx in reversed(error_indices):
                _try_add_index(idx, allow_slice_if_empty=True)

            # 2. Add surrounding context around errors.
            context_indices: list[int] = []
            seen_context: set[int] = set(error_indices)
            for idx in reversed(error_indices):
                start = max(0, idx - 1)
                end = min(len(raw_lines), idx + 5)
                for ctx_idx in range(start, end):
                    if ctx_idx not in seen_context:
                        seen_context.add(ctx_idx)
                        context_indices.append(ctx_idx)
            for ctx_idx in context_indices:
                _try_add_index(ctx_idx)

            # 3. Fill remaining budget with earlier/other log lines.
            for idx in range(len(raw_lines)):
                _try_add_index(idx)
        else:
            # Without error markers, retain as many trailing lines as fit within budget.
            for idx in range(len(raw_lines) - 1, -1, -1):
                _try_add_index(idx, allow_slice_if_empty=True)

        bounded_lines = [chosen_map[idx] for idx in sorted(chosen_map)]

    exception_summary = _extract_exception_summary(bounded_lines) or _extract_exception_summary(
        raw_lines
    )

    return LogEvidence(
        log_group=log_group,
        lines=tuple(bounded_lines),
        truncated=truncated,
        exception_summary=exception_summary,
    )


def _compute_time_window_ms(state_changed_at: str, lookback_minutes: int) -> tuple[int, int]:
    """Compute (start_ms, end_ms) for CloudWatch Logs FilterLogEvents."""
    cleaned = state_changed_at.strip()
    if cleaned.endswith("Z"):
        cleaned = f"{cleaned[:-1]}+00:00"
    try:
        anchor = datetime.fromisoformat(cleaned)
        if anchor.tzinfo is None:
            anchor = anchor.replace(tzinfo=timezone.utc)
        else:
            anchor = anchor.astimezone(timezone.utc)
    except ValueError:
        anchor = datetime.now(timezone.utc)

    end_dt = anchor + timedelta(minutes=1)
    start_dt = anchor - timedelta(minutes=max(1, lookback_minutes))
    return int(start_dt.timestamp() * 1000), int(end_dt.timestamp() * 1000)


def fetch_recent_logs(
    logs_client: Any | None,
    log_group_name: str,
    state_changed_at: str,
    lookback_minutes: int,
    max_lines: int,
    max_chars: int,
    region: str = "us-east-1",
) -> LogEvidence:
    """Fetch and parse bounded CloudWatch Logs around the incident timestamp."""
    if not log_group_name.strip():
        raise EvidenceCollectionError("log_group_name must not be empty")

    client = logs_client if logs_client is not None else _default_logs_client(region)
    start_ms, end_ms = _compute_time_window_ms(state_changed_at, lookback_minutes)

    collected_events: list[Mapping[str, Any]] = []
    next_token: str | None = None

    try:
        for _ in range(_MAX_PAGINATION_ROUNDS):
            kwargs: dict[str, Any] = {
                "logGroupName": log_group_name,
                "startTime": start_ms,
                "endTime": end_ms,
                "limit": max_lines,
            }
            if next_token:
                kwargs["nextToken"] = next_token

            response = client.filter_log_events(**kwargs)
            batch = response.get("events", []) if isinstance(response, Mapping) else []
            if isinstance(batch, list):
                collected_events.extend(item for item in batch if isinstance(item, Mapping))

            next_token = response.get("nextToken") if isinstance(response, Mapping) else None
            if not next_token or len(collected_events) >= max_lines * 2:
                break
    except EvidenceCollectionError:
        raise
    except Exception as exc:
        raise EvidenceCollectionError(
            f"Failed to query CloudWatch Logs for {log_group_name}: {type(exc).__name__}"
        ) from exc

    evidence = parse_log_events(
        collected_events,
        log_group=log_group_name,
        max_lines=max_lines,
        max_chars=max_chars,
    )
    if not evidence.lines or not evidence.exception_summary:
        raise EvidenceCollectionError(
            f"No actionable error or exception found in logs for {log_group_name}"
        )
    return evidence


def _validate_allowlisted_path(path: str) -> str:
    """Validate that a file path is normalized, relative, and traversal-free."""
    if not isinstance(path, str) or not path.strip():
        raise EvidenceCollectionError("Allowlisted file path must be non-empty")
    if "\\" in path or path.startswith("/") or ":" in path:
        raise EvidenceCollectionError(f"Invalid non-relative file path: {path!r}")
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or posixpath.normpath(path) != path:
        raise EvidenceCollectionError(f"Unsafe file path detected: {path!r}")
    return path


def fetch_allowlisted_files(
    github_client: Any,
    allowed_files: Sequence[str],
    ref: str,
    max_total_chars: int,
) -> dict[str, str]:
    """Fetch, redact, and size-bound only explicitly allowlisted files from GitHub."""
    if not allowed_files:
        raise EvidenceCollectionError("allowed_files must not be empty")
    if max_total_chars < 1:
        raise EvidenceCollectionError("max_total_chars must be >= 1")

    files: dict[str, str] = {}
    remaining_chars = max_total_chars

    for raw_path in allowed_files:
        path = _validate_allowlisted_path(raw_path)
        try:
            result = github_client.get_file_content(path, ref=ref)
        except Exception as exc:
            raise EvidenceCollectionError(
                f"Failed to fetch allowlisted file {path!r}: {type(exc).__name__}"
            ) from exc

        if isinstance(result, Mapping):
            raw_content = result.get("content")
        elif isinstance(result, str):
            raw_content = result
        else:
            raise EvidenceCollectionError(
                f"Unexpected response type when fetching {path!r}"
            )

        if not isinstance(raw_content, str):
            raise EvidenceCollectionError(
                f"File content for {path!r} must be a string"
            )

        redacted_content = redact_text(raw_content)
        if contains_secret(redacted_content):
            raise EvidenceCollectionError(
                f"Potential secret remains in allowlisted evidence file {path!r}"
            )
        if remaining_chars <= 0:
            files[path] = ""
            continue

        if len(redacted_content) > remaining_chars:
            files[path] = redacted_content[:remaining_chars]
            remaining_chars = 0
        else:
            files[path] = redacted_content
            remaining_chars -= len(redacted_content)

    return files


def collect_evidence(
    incident: IncidentContext,
    *,
    logs_client: Any | None,
    github_client: Any,
    allowed_files: Sequence[str],
    ref: str,
    lookback_minutes: int,
    max_lines: int,
    max_log_chars: int,
    max_file_chars: int,
    region: str = "us-east-1",
) -> EvidenceBundle:
    """Collect bounded logs and allowlisted repository files for an incident."""
    logs = fetch_recent_logs(
        logs_client=logs_client,
        log_group_name=incident.log_group_name,
        state_changed_at=incident.state_changed_at,
        lookback_minutes=lookback_minutes,
        max_lines=max_lines,
        max_chars=max_log_chars,
        region=region,
    )
    files = fetch_allowlisted_files(
        github_client=github_client,
        allowed_files=allowed_files,
        ref=ref,
        max_total_chars=max_file_chars,
    )
    return EvidenceBundle(incident=incident, logs=logs, files=files)
