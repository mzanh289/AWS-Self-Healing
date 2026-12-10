"""Secret detection and idempotent redaction utilities."""

from __future__ import annotations

import base64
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
_API_TOKEN_PATTERN = re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")
_JWT_PATTERN = re.compile(r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\b")
_AUTH_HEADER_JSON_PATTERN = re.compile(
    r'(?i)("Authorization"\s*:\s*")(?:Bearer|Basic|Token)\s+(?!\[REDACTED)(?:\\[^\r\n]|[^"\\\r\n])+(")'
)
_AUTH_HEADER_TEXT_PATTERN = re.compile(
    r"(?i)\b(Authorization\s*:\s*)(?:Bearer|Basic|Token)\s+(?!\[REDACTED)[^\s,;\"'\r\n]+"
)
_BEARER_VALUE_PATTERN = re.compile(
    r"(?i)\b(Bearer\s+)(?!\[REDACTED)[A-Za-z0-9._~+/=-]{8,}"
)
_DATABASE_URL_PATTERN = re.compile(
    r"(?i)\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|rediss)://[^\s\"'<>]+"
)

_SECRET_KEYS = (
    r"aws_secret_access_key|aws_session_token|secret_access_key|secret_key|client_secret|"
    r"github_token|access_token|auth_token|token|db_password|database_password|password|passwd|api_key|apikey"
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
_BASE64_CANDIDATE_PATTERN = re.compile(r"(?<![A-Za-z0-9+/_-])[A-Za-z0-9+/_-]{24,}={0,2}(?![A-Za-z0-9+/_-])")
_KNOWN_SECRET_PATTERNS = (
    _PRIVATE_KEY_HEADER_PATTERN,
    _GITHUB_TOKEN_PATTERN,
    _AWS_ACCESS_KEY_PATTERN,
    _API_TOKEN_PATTERN,
    _JWT_PATTERN,
    _DATABASE_URL_PATTERN,
    _AUTH_HEADER_TEXT_PATTERN,
    _DOUBLE_QUOTED_SECRET_ASSIGN_PATTERN,
    _SINGLE_QUOTED_SECRET_ASSIGN_PATTERN,
    _UNQUOTED_SECRET_ASSIGN_PATTERN,
)


def _decoded_known_secret(text: str) -> bool:
    for match in _BASE64_CANDIDATE_PATTERN.finditer(text):
        candidate = match.group(0)
        try:
            decoded = base64.b64decode(candidate + "=" * (-len(candidate) % 4)).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            continue
        if any(pattern.search(decoded) for pattern in _KNOWN_SECRET_PATTERNS):
            return True
    return False


def _has_fragmented_known_secret(text: str) -> bool:
    lines = text.splitlines()
    prefix_patterns = (
        _GITHUB_TOKEN_PATTERN,
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{4,}"),
        re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{8,}"),
        re.compile(r"\beyJ[A-Za-z0-9_-]{5,}\."),
    )
    for index, line in enumerate(lines[:-1]):
        current = line.rstrip()
        following = lines[index + 1].lstrip()
        if not following or not re.match(r"[A-Za-z0-9_]", following):
            continue
        for pattern in prefix_patterns:
            match = pattern.search(current)
            if match and match.end() == len(current):
                return True
    return False


def redact_text(text: str) -> str:
    """Idempotently redact tokens, access keys, auth headers, private keys, and secrets."""
    if not text:
        return text
    if _has_fragmented_known_secret(text):
        return "[REDACTED_FRAGMENTED_SECRET]"
    if _decoded_known_secret(text):
        text = _BASE64_CANDIDATE_PATTERN.sub("[REDACTED_ENCODED_SECRET]", text)

    redacted = _PRIVATE_KEY_PATTERN.sub("[REDACTED_PRIVATE_KEY]", text)
    redacted = _PRIVATE_KEY_HEADER_PATTERN.sub("[REDACTED_PRIVATE_KEY]", redacted)
    redacted = _GITHUB_TOKEN_PATTERN.sub("[REDACTED_GITHUB_TOKEN]", redacted)
    redacted = _AWS_ACCESS_KEY_PATTERN.sub("[REDACTED_AWS_ACCESS_KEY]", redacted)
    redacted = _API_TOKEN_PATTERN.sub("[REDACTED_API_TOKEN]", redacted)
    redacted = _JWT_PATTERN.sub("[REDACTED_JWT]", redacted)
    redacted = _DATABASE_URL_PATTERN.sub("[REDACTED_DATABASE_URL]", redacted)
    redacted = _AUTH_HEADER_JSON_PATTERN.sub(r"\1[REDACTED_AUTH_HEADER]\2", redacted)
    redacted = _AUTH_HEADER_TEXT_PATTERN.sub(r"\1[REDACTED_AUTH_HEADER]", redacted)
    redacted = _BEARER_VALUE_PATTERN.sub(r"\1[REDACTED_AUTH_HEADER]", redacted)
    redacted = _DOUBLE_QUOTED_SECRET_ASSIGN_PATTERN.sub(r'\1\2\1\3"[REDACTED]"', redacted)
    redacted = _SINGLE_QUOTED_SECRET_ASSIGN_PATTERN.sub(r"\1\2\1\3'[REDACTED]'", redacted)
    redacted = _UNQUOTED_SECRET_ASSIGN_PATTERN.sub(r"\1=[REDACTED]", redacted)
    return redacted


def contains_secret(text: str) -> bool:
    """Return True if unredacted secret patterns are detected in text."""
    if not text:
        return False

    patterns = (*_KNOWN_SECRET_PATTERNS, _AUTH_HEADER_JSON_PATTERN, _BEARER_VALUE_PATTERN)
    return (
        any(pattern.search(text) is not None for pattern in patterns)
        or _decoded_known_secret(text)
        or _has_fragmented_known_secret(text)
    )


def redact_log_lines(lines: Sequence[str]) -> list[str]:
    """Redact a sequence of log lines."""
    return [redact_text(line) for line in lines]
