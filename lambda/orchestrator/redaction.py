"""Secret detection and idempotent redaction utilities."""

from __future__ import annotations

import re
from typing import Sequence

_PRIVATE_KEY_PATTERN = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"
)
_PRIVATE_KEY_HEADER_PATTERN = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
_GITHUB_TOKEN_PATTERN = re.compile(
    r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{4,}|github_pat_[A-Za-z0-9_]{4,}"
)
_AWS_ACCESS_KEY_PATTERN = re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")
_AUTH_HEADER_JSON_PATTERN = re.compile(
    r'(?i)("Authorization"\s*:\s*")(?:Bearer|Basic|Token)\s+(?!\[REDACTED)(?:\\[^\r\n]|[^"\\\r\n])+(")'
)
_AUTH_HEADER_TEXT_PATTERN = re.compile(
    r"(?i)\b(Authorization\s*:\s*)(?:Bearer|Basic|Token)\s+(?!\[REDACTED)[^\s,;\"'\r\n]+"
)

_SECRET_KEYS = (
    r"aws_secret_access_key|secret_access_key|secret_key|"
    r"github_token|access_token|auth_token|token|password|passwd|api_key|apikey"
)

_DOUBLE_QUOTED_SECRET_ASSIGN_PATTERN = re.compile(
    rf"""(?i)(["']?)\b({_SECRET_KEYS})\b\1(\s*[:=]\s*)"(?!\[REDACTED)(?:\\[^\r\n]|[^"\\\r\n])+" """.rstrip()
)
_SINGLE_QUOTED_SECRET_ASSIGN_PATTERN = re.compile(
    rf"""(?i)(["']?)\b({_SECRET_KEYS})\b\1(\s*[:=]\s*)'(?!\[REDACTED)(?:\\[^\r\n]|[^'\\\r\n])+'"""
)
_UNQUOTED_SECRET_ASSIGN_PATTERN = re.compile(
    rf"""(?i)\b({_SECRET_KEYS})\b\s*[:=]\s*(?!["'])(?!\[REDACTED)([^\s,;\}}\]\r\n]+)"""
)


def redact_text(text: str) -> str:
    """Idempotently redact tokens, access keys, auth headers, private keys, and secrets."""
    if not text:
        return text

    redacted = _PRIVATE_KEY_PATTERN.sub("[REDACTED_PRIVATE_KEY]", text)
    redacted = _PRIVATE_KEY_HEADER_PATTERN.sub("[REDACTED_PRIVATE_KEY]", redacted)
    redacted = _GITHUB_TOKEN_PATTERN.sub("[REDACTED_GITHUB_TOKEN]", redacted)
    redacted = _AWS_ACCESS_KEY_PATTERN.sub("[REDACTED_AWS_ACCESS_KEY]", redacted)
    redacted = _AUTH_HEADER_JSON_PATTERN.sub(r"\1[REDACTED_AUTH_HEADER]\2", redacted)
    redacted = _AUTH_HEADER_TEXT_PATTERN.sub(r"\1[REDACTED_AUTH_HEADER]", redacted)
    redacted = _DOUBLE_QUOTED_SECRET_ASSIGN_PATTERN.sub(r'\1\2\1\3"[REDACTED]"', redacted)
    redacted = _SINGLE_QUOTED_SECRET_ASSIGN_PATTERN.sub(r"\1\2\1\3'[REDACTED]'", redacted)
    redacted = _UNQUOTED_SECRET_ASSIGN_PATTERN.sub(r"\1=[REDACTED]", redacted)
    return redacted


def contains_secret(text: str) -> bool:
    """Return True if unredacted secret patterns are detected in text."""
    if not text:
        return False

    patterns = (
        _PRIVATE_KEY_HEADER_PATTERN,
        _GITHUB_TOKEN_PATTERN,
        _AWS_ACCESS_KEY_PATTERN,
        _AUTH_HEADER_JSON_PATTERN,
        _AUTH_HEADER_TEXT_PATTERN,
        _DOUBLE_QUOTED_SECRET_ASSIGN_PATTERN,
        _SINGLE_QUOTED_SECRET_ASSIGN_PATTERN,
        _UNQUOTED_SECRET_ASSIGN_PATTERN,
    )
    return any(pattern.search(text) is not None for pattern in patterns)


def redact_log_lines(lines: Sequence[str]) -> list[str]:
    """Redact a sequence of log lines."""
    return [redact_text(line) for line in lines]
