"""Runtime configuration loading and validation for the Orchestrator Lambda."""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Mapping

from errors import ConfigurationError

DEFAULT_ALLOWED_FILES: tuple[str, ...] = (
    "lambda/demo/handler.py",
    "terraform/demo_lambda.tf",
    "terraform/variables.tf",
)
VALID_MODEL_MODES: frozenset[str] = frozenset({"mock", "bedrock"})


def _parse_positive_int(
    env: Mapping[str, str],
    key: str,
    default: int,
    *,
    minimum: int = 1,
) -> int:
    """Parse an integer environment variable and enforce a lower bound."""
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError(f"Environment variable {key} must be an integer") from exc
    if value < minimum:
        raise ConfigurationError(
            f"Environment variable {key} must be >= {minimum}, got {value}"
        )
    return value


def _parse_allowed_files(raw: str | None) -> tuple[str, ...]:
    """Parse comma-separated allowlisted repository file paths."""
    if raw is None:
        return DEFAULT_ALLOWED_FILES
    items = tuple(part.strip() for part in raw.split(",") if part.strip())
    if not items:
        raise ConfigurationError("ALLOWED_FILES must contain at least one file path")
    return items


@dataclass(frozen=True)
class OrchestratorConfig:
    """Immutable configuration object for the Orchestrator pipeline."""

    project_name: str = "aws-self-healing-agent"
    target_function_name: str = "aws-self-healing-agent-demo"
    target_log_group_name: str = "/aws/lambda/aws-self-healing-agent-demo"
    expected_alarm_name: str = "aws-self-healing-agent-demo-errors"
    aws_region: str = "us-east-1"
    model_mode: str = "mock"
    bedrock_model_id: str = ""
    bedrock_max_output_tokens: int = 1500
    log_lookback_minutes: int = 15
    max_log_lines: int = 50
    max_input_chars: int = 12000
    max_patch_chars: int = 2000
    allowed_files: tuple[str, ...] = DEFAULT_ALLOWED_FILES
    github_owner: str = ""
    github_repository: str = ""
    github_base_branch: str = "main"
    github_token_parameter_name: str = "/aws-self-healing-agent/github-token"
    github_api_base_url: str = "https://api.github.com"
    coordination_table_name: str = ""
    coordination_lease_seconds: int = 180

    def __post_init__(self) -> None:
        if self.model_mode not in VALID_MODEL_MODES:
            raise ConfigurationError(
                f"MODEL_MODE must be one of {sorted(VALID_MODEL_MODES)}, got {self.model_mode!r}"
            )
        if self.model_mode == "bedrock" and not self.bedrock_model_id.strip():
            raise ConfigurationError(
                "BEDROCK_MODEL_ID must be non-empty when MODEL_MODE is 'bedrock'"
            )
        if self.bedrock_max_output_tokens < 128:
            raise ConfigurationError("bedrock_max_output_tokens must be >= 128")
        if self.log_lookback_minutes < 1:
            raise ConfigurationError("log_lookback_minutes must be >= 1")
        if self.max_log_lines < 1:
            raise ConfigurationError("max_log_lines must be >= 1")
        if self.max_input_chars < 1000:
            raise ConfigurationError("max_input_chars must be >= 1000")
        if self.max_patch_chars < 1:
            raise ConfigurationError("max_patch_chars must be >= 1")
        if not self.allowed_files:
            raise ConfigurationError("allowed_files must not be empty")
        if self.coordination_lease_seconds < 1:
            raise ConfigurationError("coordination_lease_seconds must be positive")

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> OrchestratorConfig:
        """Build and validate OrchestratorConfig from environment variables."""
        env_map: Mapping[str, str] = os.environ if env is None else env

        project_name = (env_map.get("PROJECT_NAME") or "aws-self-healing-agent").strip()
        target_function_name = (
            env_map.get("TARGET_FUNCTION_NAME") or f"{project_name}-demo"
        ).strip()
        target_log_group_name = (
            env_map.get("TARGET_LOG_GROUP_NAME") or f"/aws/lambda/{target_function_name}"
        ).strip()
        expected_alarm_name = (
            env_map.get("EXPECTED_ALARM_NAME") or f"{project_name}-demo-errors"
        ).strip()
        aws_region = (
            env_map.get("AWS_REGION")
            or env_map.get("AWS_DEFAULT_REGION")
            or "us-east-1"
        ).strip()
        model_mode = (env_map.get("MODEL_MODE") or "mock").strip().lower()
        bedrock_model_id = (env_map.get("BEDROCK_MODEL_ID") or "").strip()

        bedrock_max_output_tokens = _parse_positive_int(
            env_map, "BEDROCK_MAX_OUTPUT_TOKENS", 1500, minimum=128
        )
        log_lookback_minutes = _parse_positive_int(
            env_map, "LOG_LOOKBACK_MINUTES", 15
        )
        max_log_lines = _parse_positive_int(env_map, "MAX_LOG_LINES", 50)
        max_input_chars = _parse_positive_int(
            env_map, "MAX_INPUT_CHARS", 12000, minimum=1000
        )
        max_patch_chars = _parse_positive_int(env_map, "MAX_PATCH_CHARS", 2000)
        allowed_files = _parse_allowed_files(env_map.get("ALLOWED_FILES"))

        github_owner = (env_map.get("GITHUB_OWNER") or "").strip()
        github_repository = (env_map.get("GITHUB_REPOSITORY") or "").strip()
        github_base_branch = (env_map.get("GITHUB_BASE_BRANCH") or "main").strip()
        github_token_parameter_name = (
            env_map.get("GITHUB_TOKEN_PARAMETER_NAME")
            or "/aws-self-healing-agent/github-token"
        ).strip()
        github_api_base_url = (
            (env_map.get("GITHUB_API_BASE_URL") or "https://api.github.com")
            .strip()
            .rstrip("/")
        )
        coordination_table_name = (env_map.get("COORDINATION_TABLE_NAME") or "").strip()
        coordination_lease_seconds = _parse_positive_int(
            env_map, "COORDINATION_LEASE_SECONDS", 180
        )

        return cls(
            project_name=project_name,
            target_function_name=target_function_name,
            target_log_group_name=target_log_group_name,
            expected_alarm_name=expected_alarm_name,
            aws_region=aws_region,
            model_mode=model_mode,
            bedrock_model_id=bedrock_model_id,
            bedrock_max_output_tokens=bedrock_max_output_tokens,
            log_lookback_minutes=log_lookback_minutes,
            max_log_lines=max_log_lines,
            max_input_chars=max_input_chars,
            max_patch_chars=max_patch_chars,
            allowed_files=allowed_files,
            github_owner=github_owner,
            github_repository=github_repository,
            github_base_branch=github_base_branch,
            github_token_parameter_name=github_token_parameter_name,
            github_api_base_url=github_api_base_url,
            coordination_table_name=coordination_table_name,
            coordination_lease_seconds=coordination_lease_seconds,
        )
