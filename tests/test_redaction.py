"""Unit tests for secret redaction, idempotency, and word-boundary safety."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from redaction import contains_secret, redact_log_lines, redact_text  # noqa: E402


def test_base64_encoded_known_github_token_is_redacted():
    token = "ghp_" + "AbCd1234" * 5
    encoded = base64.b64encode(token.encode()).decode()

    redacted = redact_text("encoded=" + encoded)

    assert token not in redacted
    assert encoded not in redacted
    assert "[REDACTED_ENCODED_SECRET]" in redacted
    assert contains_secret(redacted) is False


def test_whitespace_fragmented_known_token_redacts_entire_fragment():
    fragmented = "credential ghp_AbCd1234\nEfGh5678IjKl9012"

    redacted = redact_text(fragmented)

    assert "ghp_" not in redacted
    assert "AbCd1234" not in redacted
    assert redacted == "[REDACTED_FRAGMENTED_SECRET]"
    assert contains_secret(redacted) is False


@pytest.mark.parametrize(
    ("raw_text", "secret_fragment", "expected_marker"),
    [
        (
            "OpenAI token sk-proj-1234567890abcdefghijklmnopqrstuvwxyzABCDEFGH",
            "sk-proj-1234567890abcdefghijklmnopqrstuvwxyzABCDEFGH",
            "[REDACTED_API_TOKEN]",
        ),
        (
            "JWT eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.signature_value_1234567890",
            "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.signature_value_1234567890",
            "[REDACTED_JWT]",
        ),
        (
            "token ghp_1234567890abcdef1234567890abcdef1234 leaked",
            "ghp_1234567890abcdef1234567890abcdef1234",
            "[REDACTED_GITHUB_TOKEN]",
        ),
        (
            "pat github_pat_11ABCDEFG0123456789_abcdefghijklmnopqrstuvwxyz leaked",
            "github_pat_11ABCDEFG0123456789_abcdefghijklmnopqrstuvwxyz",
            "[REDACTED_GITHUB_TOKEN]",
        ),
        (
            "oauth gho_1234567890abcdef1234567890abcdef1234 leaked",
            "gho_1234567890abcdef1234567890abcdef1234",
            "[REDACTED_GITHUB_TOKEN]",
        ),
        (
            "aws key AKIAIOSFODNN7EXAMPLE in logs",
            "AKIAIOSFODNN7EXAMPLE",
            "[REDACTED_AWS_ACCESS_KEY]",
        ),
        (
            "temp key ASIAIOSFODNN7EXAMPLE in logs",
            "ASIAIOSFODNN7EXAMPLE",
            "[REDACTED_AWS_ACCESS_KEY]",
        ),
        (
            "Authorization: Bearer super-secret-bearer-token-123",
            "super-secret-bearer-token-123",
            "[REDACTED_AUTH_HEADER]",
        ),
        (
            "Authorization: Basic dXNlcjpwYXNzd29yZA==",
            "dXNlcjpwYXNzd29yZA==",
            "[REDACTED_AUTH_HEADER]",
        ),
        ("Bearer opaque-token-12345", "opaque-token-12345", "[REDACTED_AUTH_HEADER]"),
        ("DB_PASSWORD=DemoSecret123!", "DemoSecret123!", "[REDACTED]"),
        ("client_secret: plain-secret-value", "plain-secret-value", "[REDACTED]"),
        ("AWS_SESSION_TOKEN: example-session-token", "example-session-token", "[REDACTED]"),
        (
            "DATABASE_URL=postgresql://alice:DemoPass!23@db.internal:5432/app",
            "postgresql://alice:DemoPass!23@db.internal:5432/app",
            "[REDACTED_DATABASE_URL]",
        ),
        (
            "aws_secret_access_key=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "[REDACTED]",
        ),
        (
            'password: "my-secret-password-99"',
            "my-secret-password-99",
            "[REDACTED]",
        ),
        (
            "api_key=sk-live-secret-99999",
            "sk-live-secret-99999",
            "[REDACTED]",
        ),
        (
            "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA123456\n-----END RSA PRIVATE KEY-----",
            "MIIEowIBAAKCAQEA123456",
            "[REDACTED_PRIVATE_KEY]",
        ),
    ],
)
def test_redact_text_masks_secret_patterns_idempotently(
    raw_text: str,
    secret_fragment: str,
    expected_marker: str,
) -> None:
    """All supported secret patterns are masked and redaction is idempotent."""
    assert contains_secret(raw_text) is True

    redacted_once = redact_text(raw_text)
    redacted_twice = redact_text(redacted_once)

    assert secret_fragment not in redacted_once
    assert expected_marker in redacted_once
    assert redacted_once == redacted_twice
    assert contains_secret(redacted_once) is False


def test_word_boundaries_do_not_falsely_redact_safe_config_keys() -> None:
    """Safe keys like github_token_parameter_name and max_output_tokens stay intact."""
    safe_text = (
        'github_token_parameter_name = "/aws-self-healing-agent/github-token"\n'
        "max_output_tokens = 1500\n"
        'REQUIRED_BUKET = "self-healing-demo"'
    )

    assert contains_secret(safe_text) is False
    assert redact_text(safe_text) == safe_text


def test_redact_log_lines_returns_redacted_list() -> None:
    """redact_log_lines masks secrets across a sequence of log lines."""
    lines = [
        "INFO starting handler",
        "DEBUG Authorization: token ghp_abcdef1234567890abcdef1234567890abcd",
        "ERROR KeyError: 'REQUIRED_BUCKET'",
    ]

    redacted = redact_log_lines(lines)

    assert isinstance(redacted, list)
    assert len(redacted) == 3
    assert redacted[0] == "INFO starting handler"
    assert "ghp_abcdef1234567890abcdef1234567890abcd" not in redacted[1]
    assert redacted[2] == "ERROR KeyError: 'REQUIRED_BUCKET'"
