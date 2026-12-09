"""Offline runtime configuration contract tests without parsing Terraform."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from config import DEFAULT_ALLOWED_FILES, OrchestratorConfig  # noqa: E402
from errors import ConfigurationError  # noqa: E402


def test_local_defaults_match_the_offline_contract() -> None:
    """Pure Python defaults remain mock-first and preserve stable resource names."""
    config = OrchestratorConfig.from_env({})

    assert config.project_name == "aws-self-healing-agent"
    assert config.target_function_name == "aws-self-healing-agent-demo"
    assert config.target_log_group_name == "/aws/lambda/aws-self-healing-agent-demo"
    assert config.expected_alarm_name == "aws-self-healing-agent-demo-errors"
    assert config.aws_region == "us-east-1"
    assert config.model_mode == "mock"
    assert config.bedrock_model_id == ""
    assert config.max_patch_chars == 2000
    assert config.allowed_files == DEFAULT_ALLOWED_FILES


def test_runtime_environment_keys_override_defaults_without_terraform_parsing() -> None:
    """Runtime contract accepts configured names, region fallback, limits, and GitHub settings."""
    config = OrchestratorConfig.from_env(
        {
            "PROJECT_NAME": "contract-project",
            "TARGET_FUNCTION_NAME": "contract-demo",
            "TARGET_LOG_GROUP_NAME": "/aws/lambda/contract-demo",
            "EXPECTED_ALARM_NAME": "contract-demo-errors",
            "AWS_DEFAULT_REGION": "eu-west-1",
            "MODEL_MODE": "mock",
            "GITHUB_OWNER": "example-owner",
            "GITHUB_REPOSITORY": "example-repository",
            "GITHUB_BASE_BRANCH": "trunk",
            "GITHUB_TOKEN_PARAMETER_NAME": "/contract/github-token",
            "GITHUB_API_BASE_URL": "https://github.example.invalid/",
            "BEDROCK_MAX_OUTPUT_TOKENS": "800",
            "LOG_LOOKBACK_MINUTES": "7",
            "MAX_LOG_LINES": "25",
            "MAX_INPUT_CHARS": "4000",
            "MAX_PATCH_CHARS": "900",
            "ALLOWED_FILES": "terraform/demo_lambda.tf, terraform/variables.tf",
        }
    )

    assert config.target_function_name == "contract-demo"
    assert config.target_log_group_name == "/aws/lambda/contract-demo"
    assert config.expected_alarm_name == "contract-demo-errors"
    assert config.aws_region == "eu-west-1"
    assert config.github_api_base_url == "https://github.example.invalid"
    assert config.github_base_branch == "trunk"
    assert config.bedrock_max_output_tokens == 800
    assert config.log_lookback_minutes == 7
    assert config.max_log_lines == 25
    assert config.max_input_chars == 4000
    assert config.max_patch_chars == 900
    assert config.allowed_files == ("terraform/demo_lambda.tf", "terraform/variables.tf")


def test_aws_region_takes_precedence_over_default_region() -> None:
    """Lambda-injected AWS_REGION is preferred when both region variables exist."""
    config = OrchestratorConfig.from_env(
        {"AWS_REGION": "ap-southeast-1", "AWS_DEFAULT_REGION": "eu-west-1"}
    )
    assert config.aws_region == "ap-southeast-1"


@pytest.mark.parametrize(
    "environment",
    [
        {"BEDROCK_MAX_OUTPUT_TOKENS": "0"},
        {"LOG_LOOKBACK_MINUTES": "0"},
        {"MAX_LOG_LINES": "0"},
        {"MAX_INPUT_CHARS": "0"},
        {"MAX_PATCH_CHARS": "0"},
        {"ALLOWED_FILES": "   "},
    ],
)
def test_invalid_runtime_limits_fail_closed(environment: dict[str, str]) -> None:
    """Invalid limits and empty allowlists cannot silently select unsafe defaults."""
    with pytest.raises(ConfigurationError):
        OrchestratorConfig.from_env(environment)


@pytest.mark.parametrize(
    "environment",
    [
        {"BEDROCK_MAX_OUTPUT_TOKENS": "127"},
        {"MAX_INPUT_CHARS": "999"},
    ],
)
def test_python_rejects_limits_below_terraform_minimums(environment: dict[str, str]) -> None:
    """Python validation must match Terraform's 128-token and 1000-character minima."""
    with pytest.raises(ConfigurationError):
        OrchestratorConfig.from_env(environment)


def test_python_accepts_terraform_minimum_limits() -> None:
    config = OrchestratorConfig.from_env(
        {"BEDROCK_MAX_OUTPUT_TOKENS": "128", "MAX_INPUT_CHARS": "1000"}
    )
    assert config.bedrock_max_output_tokens == 128
    assert config.max_input_chars == 1000


def test_bedrock_mode_requires_an_explicit_model_id_but_does_not_call_bedrock() -> None:
    """The config gate is offline-only and does not infer or verify a model identity."""
    with pytest.raises(ConfigurationError):
        OrchestratorConfig.from_env({"MODEL_MODE": "bedrock"})

    config = OrchestratorConfig.from_env(
        {"MODEL_MODE": "bedrock", "BEDROCK_MODEL_ID": "configured-fake-model"}
    )
    assert config.model_mode == "bedrock"
    assert config.bedrock_model_id == "configured-fake-model"
