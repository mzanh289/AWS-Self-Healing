"""Unit tests for CloudWatch log parsing, bounded truncation, and fake LogsClient."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from errors import EvidenceCollectionError  # noqa: E402
from evidence import (  # noqa: E402
    LogEvidence,
    fetch_allowlisted_files,
    fetch_recent_logs,
    parse_log_events,
)

FIXTURES_DIR = REPO_ROOT / "fixtures"


class FakeLogsClient:
    """Duck-typed CloudWatch Logs client for offline tests (no boto3)."""

    def __init__(self, pages: list[dict[str, Any]], error: Exception | None = None) -> None:
        self._pages = pages
        self._error = error
        self.calls: list[dict[str, Any]] = []

    def filter_log_events(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if self._error is not None:
            raise self._error
        page_index = len(self.calls) - 1
        if page_index < len(self._pages):
            return self._pages[page_index]
        return {"events": []}


class FakeGitHubClient:
    """Minimal duck-typed GitHub client for allowlisted file collection."""

    def __init__(self, files: dict[str, str], fail_on: str | None = None) -> None:
        self._files = files
        self._fail_on = fail_on
        self.requested: list[tuple[str, str | None]] = []

    def get_file_content(self, path: str, ref: str | None = None) -> dict[str, str]:
        self.requested.append((path, ref))
        if self._fail_on == path or path not in self._files:
            raise RuntimeError(f"Failed to read {path}")
        return {"path": path, "content": self._files[path], "sha": "deadbeef"}


def _load_demo_log_events() -> list[dict[str, Any]]:
    raw_lines = (FIXTURES_DIR / "demo_error.log").read_text(encoding="utf-8").splitlines()
    return [
        {"timestamp": 1765024490000 + idx * 100, "message": line}
        for idx, line in enumerate(raw_lines)
        if line.strip()
    ]


def test_parse_demo_error_log_fixture_extracts_key_error() -> None:
    """Fixture demo_error.log yields KeyError exception_summary and log lines."""
    events = _load_demo_log_events()

    evidence = parse_log_events(
        events,
        log_group="/aws/lambda/aws-self-healing-agent-demo",
        max_lines=50,
        max_chars=12000,
    )

    assert isinstance(evidence, LogEvidence)
    assert evidence.log_group == "/aws/lambda/aws-self-healing-agent-demo"
    assert len(evidence.lines) > 0
    assert "KeyError" in evidence.exception_summary
    assert "REQUIRED_BUCKET" in evidence.exception_summary
    assert any("REQUIRED_BUCKET" in line for line in evidence.lines)


def test_parse_log_events_prioritizes_errors_and_bounds_lines_and_chars() -> None:
    """Exception context is prioritized when truncating by max_lines and max_chars."""
    events = [
        {"timestamp": 1000 + i, "message": f"INFO normal startup noise line {i}"}
        for i in range(30)
    ]
    events.extend(
        [
            {"timestamp": 2001, "message": "[ERROR] KeyError: 'REQUIRED_BUCKET'"},
            {"timestamp": 2002, "message": 'Traceback (most recent call last): File "handler.py", line 22'},
            {"timestamp": 2003, "message": "END RequestId: abc-123"},
        ]
    )

    bounded_lines = parse_log_events(
        events,
        log_group="/aws/lambda/demo",
        max_lines=5,
        max_chars=5000,
    )
    assert bounded_lines.truncated is True
    assert len(bounded_lines.lines) <= 5
    assert any("KeyError" in line for line in bounded_lines.lines)

    bounded_chars = parse_log_events(
        events,
        log_group="/aws/lambda/demo",
        max_lines=50,
        max_chars=160,
    )
    assert bounded_chars.truncated is True
    assert sum(len(line) for line in bounded_chars.lines) <= 160


def test_multiline_fragmented_token_is_removed_before_log_lines_are_split() -> None:
    evidence = parse_log_events(
        [{"message": "ERROR secret starts ghp_AbCd1234\nEfGh5678IjKl9012 continuation"}],
        log_group="/aws/lambda/demo",
        max_lines=20,
        max_chars=1000,
    )

    joined = "\\n".join(evidence.lines)
    assert "EfGh5678IjKl9012" not in joined
    assert "REDACTED_FRAGMENTED_SECRET" in joined


def test_parse_log_events_redacts_embedded_secrets() -> None:
    """Secrets in log lines must be redacted before leaving evidence module."""
    events = [
        {
            "timestamp": 1000,
            "message": "[ERROR] KeyError: 'REQUIRED_BUCKET' token=ghp_1234567890abcdef1234567890abcdef1234",
        }
    ]
    evidence = parse_log_events(
        events,
        log_group="/aws/lambda/demo",
        max_lines=10,
        max_chars=2000,
    )
    joined = "\n".join(evidence.lines) + "\n" + evidence.exception_summary
    assert "ghp_1234567890abcdef1234567890abcdef1234" not in joined
    assert "[REDACTED" in joined


def test_fetch_recent_logs_supports_pagination_with_fake_client() -> None:
    """Fake LogsClient pagination works without boto3."""
    pages = [
        {
            "events": [{"timestamp": 1000, "message": "START RequestId: r1"}],
            "nextToken": "page-2",
        },
        {
            "events": [
                {"timestamp": 1001, "message": "[ERROR] KeyError: 'REQUIRED_BUCKET'"},
                {"timestamp": 1002, "message": "END RequestId: r1"},
            ]
        },
    ]
    fake_client = FakeLogsClient(pages=pages)

    evidence = fetch_recent_logs(
        logs_client=fake_client,
        log_group_name="/aws/lambda/aws-self-healing-agent-demo",
        state_changed_at="2026-12-06T12:34:56.000+0000",
        lookback_minutes=15,
        max_lines=50,
        max_chars=12000,
    )

    assert len(fake_client.calls) == 2
    assert fake_client.calls[0]["logGroupName"] == "/aws/lambda/aws-self-healing-agent-demo"
    assert fake_client.calls[1]["nextToken"] == "page-2"
    assert "KeyError" in evidence.exception_summary


def test_fetch_recent_logs_bounds_pagination_to_at_most_three_rounds() -> None:
    """Pagination must stop after at most 3 rounds even if nextToken persists."""
    pages = [
        {"events": [{"timestamp": 1000, "message": "START"}], "nextToken": "t2"},
        {"events": [{"timestamp": 1001, "message": "[ERROR] KeyError: 'REQUIRED_BUCKET'"}], "nextToken": "t3"},
        {"events": [{"timestamp": 1002, "message": "END"}], "nextToken": "t4"},
        {"events": [{"timestamp": 1003, "message": "SHOULD NOT FETCH"}], "nextToken": "t5"},
    ]
    fake_client = FakeLogsClient(pages=pages)

    evidence = fetch_recent_logs(
        logs_client=fake_client,
        log_group_name="/aws/lambda/demo",
        state_changed_at="2026-12-06T12:34:56Z",
        lookback_minutes=15,
        max_lines=50,
        max_chars=12000,
    )

    assert len(fake_client.calls) <= 3
    assert all("SHOULD NOT FETCH" not in line for line in evidence.lines)


def test_fetch_recent_logs_raises_on_empty_logs_missing_error_or_client_error() -> None:
    """Missing logs, non-error logs, and client failures raise EvidenceCollectionError."""
    empty_client = FakeLogsClient(pages=[{"events": []}])
    with pytest.raises(EvidenceCollectionError):
        fetch_recent_logs(
            logs_client=empty_client,
            log_group_name="/aws/lambda/demo",
            state_changed_at="2026-12-06T12:34:56Z",
            lookback_minutes=15,
            max_lines=50,
            max_chars=12000,
        )

    no_error_client = FakeLogsClient(
        pages=[
            {
                "events": [
                    {"timestamp": 1000, "message": "START RequestId: r1"},
                    {"timestamp": 1001, "message": "INFO invocation succeeded"},
                ]
            }
        ]
    )
    with pytest.raises(EvidenceCollectionError):
        fetch_recent_logs(
            logs_client=no_error_client,
            log_group_name="/aws/lambda/demo",
            state_changed_at="2026-12-06T12:34:56Z",
            lookback_minutes=15,
            max_lines=50,
            max_chars=12000,
        )

    broken_client = FakeLogsClient(pages=[], error=RuntimeError("CloudWatch throttled"))
    with pytest.raises(EvidenceCollectionError):
        fetch_recent_logs(
            logs_client=broken_client,
            log_group_name="/aws/lambda/demo",
            state_changed_at="2026-12-06T12:34:56Z",
            lookback_minutes=15,
            max_lines=50,
            max_chars=12000,
        )


def test_fetch_allowlisted_files_redacts_and_raises_on_error() -> None:
    """fetch_allowlisted_files fetches only allowlisted paths and redacts secrets."""
    gh = FakeGitHubClient(
        files={
            "lambda/demo/handler.py": "print('ok')\n# token=ghp_1234567890abcdef1234567890abcdef1234",
            "terraform/demo_lambda.tf": 'REQUIRED_BUKET = "self-healing-demo"',
        }
    )
    files = fetch_allowlisted_files(
        gh,
        allowed_files=["lambda/demo/handler.py", "terraform/demo_lambda.tf"],
        ref="main",
        max_total_chars=8000,
    )

    assert list(files.keys()) == ["lambda/demo/handler.py", "terraform/demo_lambda.tf"]
    assert "ghp_1234567890abcdef1234567890abcdef1234" not in files["lambda/demo/handler.py"]

    failing_gh = FakeGitHubClient(files={"lambda/demo/handler.py": "ok"}, fail_on="lambda/demo/handler.py")
    with pytest.raises(EvidenceCollectionError):
        fetch_allowlisted_files(
            failing_gh,
            allowed_files=["lambda/demo/handler.py"],
            ref="main",
            max_total_chars=8000,
        )
