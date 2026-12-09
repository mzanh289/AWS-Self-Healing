"""Unit tests for the fault-injected Demo Lambda handler."""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_HANDLER_PATH = REPO_ROOT / "lambda" / "demo" / "handler.py"


def _load_demo_handler() -> ModuleType:
    """Load lambda/demo/handler.py without colliding with orchestrator handler."""
    spec = importlib.util.spec_from_file_location("demo_handler", DEMO_HANDLER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_demo_handler_raises_key_error_when_required_bucket_missing(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Missing REQUIRED_BUCKET raises KeyError and logs error without secrets."""
    monkeypatch.delenv("REQUIRED_BUCKET", raising=False)
    monkeypatch.setenv("UNRELATED_SECRET", "super-secret-token-value")
    demo_handler = _load_demo_handler()

    with caplog.at_level(logging.INFO):
        with pytest.raises(KeyError) as exc_info:
            demo_handler.handler({}, SimpleNamespace(aws_request_id="req-missing-1"))

    assert "REQUIRED_BUCKET" in str(exc_info.value)
    assert any(record.levelno >= logging.ERROR for record in caplog.records)
    assert "REQUIRED_BUCKET" in caplog.text
    assert "super-secret-token-value" not in caplog.text


def test_demo_handler_raises_key_error_when_only_typo_var_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Intentional Terraform typo REQUIRED_BUKET still triggers KeyError."""
    monkeypatch.delenv("REQUIRED_BUCKET", raising=False)
    monkeypatch.setenv("REQUIRED_BUKET", "self-healing-demo")
    demo_handler = _load_demo_handler()

    with pytest.raises(KeyError) as exc_info:
        demo_handler.handler(None, None)

    assert "REQUIRED_BUCKET" in str(exc_info.value)


def test_demo_handler_returns_200_when_required_bucket_set(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Valid REQUIRED_BUCKET returns statusCode 200 and logs safe metadata."""
    monkeypatch.setenv("REQUIRED_BUCKET", "self-healing-demo")
    monkeypatch.setenv("UNRELATED_SECRET", "ghp_should_never_appear_in_logs")
    demo_handler = _load_demo_handler()

    with caplog.at_level(logging.INFO):
        response = demo_handler.handler(
            {"probe": "ok"},
            SimpleNamespace(aws_request_id="req-ok-123"),
        )

    assert response == {"statusCode": 200, "bucket": "self-healing-demo"}
    assert any(record.levelno == logging.INFO for record in caplog.records)
    assert "req-ok-123" in caplog.text
    assert "ghp_should_never_appear_in_logs" not in caplog.text


def test_demo_handler_handles_none_event_and_none_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Handler works cleanly when event and context are None."""
    monkeypatch.setenv("REQUIRED_BUCKET", "demo-bucket-name")
    demo_handler = _load_demo_handler()

    response = demo_handler.handler(None, None)

    assert response == {"statusCode": 200, "bucket": "demo-bucket-name"}
