"""In-memory patch validation enforcing allowlists, Terraform env-var scope, and safety rules."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
import posixpath
import re
from typing import Mapping, Sequence

from errors import PatchValidationError
from redaction import contains_secret
from response_validation import ValidatedModelResponse

_ENV_VAR_LINE_PATTERN = re.compile(
    r'^\s*[A-Z][A-Z0-9_]*\s*=\s*(?:"[^"\r\n]*"|[0-9]+|true|false)\s*$'
)
_TERRAFORM_TEMPLATE_MARKER = re.compile(r"\$|%\{")
_FORBIDDEN_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(role|handler|runtime|timeout|memory_size|function_name|filename|"
        r"source_code_hash|resource|data|module|provider|terraform|provisioner)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(local-exec|remote-exec|aws_iam_|administratoraccess|iam:\*|"
        r"terraform\s+apply|terraform\s+destroy|auto_merge|auto-merge|"
        r"auto-deploy|auto_deploy|gh\s+pr\s+merge|git\s+push|rm\s+-rf|"
        r"curl\s+|wget\s+|bash\s+-c|sh\s+-c|os\.system|subprocess|"
        r"eval\s*\(|exec\s*\()",
        re.IGNORECASE,
    ),
)


@dataclass(frozen=True)
class ValidatedFilePatch:
    """Validated in-memory patch ready to be committed to an agent branch."""

    file: str
    original_content: str
    updated_content: str
    reason: str


def _validate_target_path(path: str, allowed_files: Sequence[str]) -> str:
    """Validate target file path against traversal, absolute paths, allowlist, and .tf rule."""
    if not isinstance(path, str) or not path.strip():
        raise PatchValidationError("Patch file path must be a non-empty string")
    if "\\" in path or path.startswith("/") or ":" in path:
        raise PatchValidationError(f"Absolute or Windows path is forbidden: {path!r}")
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or posixpath.normpath(path) != path:
        raise PatchValidationError(f"Path traversal or unnormalized path is forbidden: {path!r}")
    if path not in allowed_files:
        raise PatchValidationError(f"Target file is not in ALLOWED_FILES: {path!r}")
    if not path.endswith(".tf"):
        raise PatchValidationError(
            f"MVP patch validator only permits Terraform (.tf) environment variable edits, got {path!r}"
        )
    return path


def _find_env_vars_and_comment_spans(
    tf_content: str,
) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Locate `environment { ... variables = { ... } }` spans and comment spans in HCL."""
    env_var_spans: list[tuple[int, int]] = []
    comment_spans: list[tuple[int, int]] = []
    stack: list[tuple[str, int]] = []
    header_buf: list[str] = []

    i = 0
    n = len(tf_content)
    in_string = False
    in_line_comment = False
    in_block_comment = False
    comment_start = -1

    while i < n:
        ch = tf_content[i]
        nxt = tf_content[i + 1] if i + 1 < n else ""

        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
                comment_spans.append((comment_start, i))
                header_buf.append(ch)
            i += 1
            continue

        if in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                comment_spans.append((comment_start, i + 2))
                i += 2
            else:
                i += 1
            continue

        if in_string:
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue

        if ch == "#":
            in_line_comment = True
            comment_start = i
            i += 1
            continue
        if ch == "/" and nxt == "/":
            in_line_comment = True
            comment_start = i
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_block_comment = True
            comment_start = i
            i += 2
            continue
        if ch == '"':
            in_string = True
            header_buf.append(ch)
            i += 1
            continue

        if ch == "{":
            header = "".join(header_buf).strip()
            stack.append((header, i))
            header_buf.clear()
            i += 1
            continue

        if ch == "}":
            if stack:
                frame_header, open_pos = stack.pop()
                if (
                    re.search(r"\bvariables\s*=\s*$", frame_header)
                    and stack
                    and re.search(r"\benvironment\s*$", stack[-1][0])
                ):
                    env_var_spans.append((open_pos + 1, i))
            header_buf.clear()
            i += 1
            continue

        header_buf.append(ch)
        i += 1

    if in_line_comment or in_block_comment:
        comment_spans.append((comment_start, n))

    return env_var_spans, comment_spans


def _validate_env_var_lines(text: str, label: str) -> None:
    """Verify every non-empty line in text is a valid uppercase env-var assignment."""
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise PatchValidationError(f"{label} must contain at least one environment variable line")
    for line in lines:
        if not _ENV_VAR_LINE_PATTERN.match(line):
            raise PatchValidationError(
                f"{label} contains non-environment-variable or unsafe syntax: {line.strip()!r}"
            )
        # Only static literals are supported. Disallow Terraform's interpolation
        # introducer and escaped interpolation syntax rather than trying to parse HCL.
        if _TERRAFORM_TEMPLATE_MARKER.search(line):
            raise PatchValidationError(f"{label} must use literal values, not Terraform templates")


def _check_forbidden_constructs(text: str, label: str) -> None:
    """Reject dangerous HCL attributes/blocks, IAM escalation, shell, and auto-merge constructs."""
    for pattern in _FORBIDDEN_PATTERNS:
        match = pattern.search(text)
        if match:
            raise PatchValidationError(
                f"{label} contains forbidden construct {match.group(0)!r}"
            )


def validate_and_apply_patches(
    response: ValidatedModelResponse,
    current_files: Mapping[str, str],
    allowed_files: Sequence[str],
    max_patch_chars: int = 2000,
) -> list[ValidatedFilePatch]:
    """Validate proposed changes in-memory and return exact updated file contents."""
    if max_patch_chars < 1:
        raise PatchValidationError("max_patch_chars must be >= 1")
    if not response.proposed_changes:
        raise PatchValidationError("Model response contains no proposed_changes")

    total_patch_chars = sum(
        len(change.old_text) + len(change.new_text)
        for change in response.proposed_changes
    )
    if total_patch_chars > max_patch_chars:
        raise PatchValidationError(
            f"Total patch size {total_patch_chars} exceeds max_patch_chars={max_patch_chars}"
        )

    seen_files: set[str] = set()
    validated_patches: list[ValidatedFilePatch] = []

    for change in response.proposed_changes:
        target_file = _validate_target_path(change.file, allowed_files)
        if target_file in seen_files:
            raise PatchValidationError(f"Duplicate proposed change for file {target_file!r}")
        seen_files.add(target_file)

        if target_file not in current_files:
            raise PatchValidationError(
                f"Target file {target_file!r} was not fetched in current_files"
            )
        original_content = current_files[target_file]

        if contains_secret(change.new_text):
            raise PatchValidationError(
                f"Proposed new_text for {target_file!r} contains a potential secret"
            )

        _check_forbidden_constructs(change.old_text, "old_text")
        _check_forbidden_constructs(change.new_text, "new_text")
        _validate_env_var_lines(change.old_text, "old_text")
        _validate_env_var_lines(change.new_text, "new_text")

        occurrences = original_content.count(change.old_text)
        if occurrences != 1:
            raise PatchValidationError(
                f"old_text in {target_file!r} must match exactly once, found {occurrences}"
            )

        match_start = original_content.index(change.old_text)
        match_end = match_start + len(change.old_text)

        # Ensure the match covers full line content (only whitespace before/after on same line).
        line_start = original_content.rfind("\n", 0, match_start) + 1
        next_newline = original_content.find("\n", match_end)
        line_end = len(original_content) if next_newline == -1 else next_newline
        if original_content[line_start:match_start].strip() != "":
            raise PatchValidationError("old_text must not start mid-statement on a line")
        if original_content[match_end:line_end].strip() != "":
            raise PatchValidationError("old_text must not end mid-statement on a line")

        env_var_spans, comment_spans = _find_env_vars_and_comment_spans(original_content)
        if any(c_start < match_end and match_start < c_end for c_start, c_end in comment_spans):
            raise PatchValidationError(
                f"old_text in {target_file!r} must not overlap HCL comments"
            )
        if not any(span_start <= match_start and match_end <= span_end for span_start, span_end in env_var_spans):
            raise PatchValidationError(
                f"old_text in {target_file!r} must reside inside an `environment {{ ... variables = {{ ... }} }}` block"
            )

        updated_content = original_content.replace(change.old_text, change.new_text, 1)
        validated_patches.append(
            ValidatedFilePatch(
                file=target_file,
                original_content=original_content,
                updated_content=updated_content,
                reason=change.reason,
            )
        )

    return validated_patches
