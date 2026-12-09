"""Orchestrator Lambda entrypoint and controlled incident remediation pipeline."""

from __future__ import annotations

from typing import Any, Mapping
import uuid

from config import OrchestratorConfig
from errors import ConfigurationError, OrchestratorError
from evidence import collect_evidence
from github_client import GitHubClient, format_pr_body, load_github_token
from incident import build_branch_name, build_incident_context
from logging_utils import (
    STAGE_BRANCH_CREATED,
    STAGE_COMMIT_CREATED,
    STAGE_EVIDENCE_COLLECTED,
    STAGE_FAILED,
    STAGE_MODEL_INVOKED,
    STAGE_MODEL_RESPONSE_VALIDATED,
    STAGE_PULL_REQUEST_CREATED,
    STAGE_RECEIVED,
    STAGE_VALIDATED,
    StructuredLogger,
)
from model_client import create_model_client
from patch_validation import validate_and_apply_patches
from prompt import build_structured_prompt
from response_validation import parse_and_validate_response

_DEFAULT_COMMIT_MESSAGE = "fix: align Lambda environment variable with handler expectation"


def run_pipeline(
    event: Mapping[str, Any],
    *,
    config: OrchestratorConfig,
    logs_client: Any = None,
    ssm_client: Any = None,
    bedrock_client: Any = None,
    github_client: Any = None,
    logger: StructuredLogger | None = None,
    correlation_id: str | None = None,
    mock_response: str | Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute the controlled self-healing pipeline with idempotent GitHub handling."""
    active_logger = logger or StructuredLogger()
    corr_id = (
        correlation_id.strip()
        if isinstance(correlation_id, str) and correlation_id.strip()
        else str(uuid.uuid4())
    )
    incident_id = ""

    event_source = event.get("source") if isinstance(event, Mapping) else None
    detail_type = event.get("detail-type") if isinstance(event, Mapping) else None
    active_logger.info(
        STAGE_RECEIVED,
        correlation_id=corr_id,
        details={"source": event_source, "detail_type": detail_type},
    )

    try:
        incident = build_incident_context(event, config, correlation_id=corr_id)
        incident_id = incident.incident_id
        branch_name = build_branch_name(incident_id)
        active_logger.info(
            STAGE_VALIDATED,
            correlation_id=incident.correlation_id,
            incident_id=incident_id,
            details={
                "alarm_name": incident.alarm_name,
                "function_name": incident.function_name,
                "branch_name": branch_name,
            },
        )

        if github_client is None:
            if not config.github_owner.strip() or not config.github_repository.strip():
                raise ConfigurationError(
                    "GITHUB_OWNER and GITHUB_REPOSITORY must be configured"
                )
            token = load_github_token(
                config.github_token_parameter_name,
                ssm_client=ssm_client,
                region=config.aws_region,
            )
            gh_client = GitHubClient(
                owner=config.github_owner,
                repository=config.github_repository,
                token=token,
                base_branch=config.github_base_branch,
                api_base_url=config.github_api_base_url,
            )
        else:
            gh_client = github_client

        # Idempotent duplicate-PR check before invoking the model or modifying GitHub.
        existing_pr = gh_client.find_open_pull_request(branch_name)
        if existing_pr:
            return {
                "status": "duplicate",
                "incident_id": incident_id,
                "branch_name": branch_name,
                "pull_request_url": existing_pr.get("html_url", ""),
                "pull_request_number": existing_pr.get("number"),
                "correlation_id": incident.correlation_id,
            }

        evidence = collect_evidence(
            incident,
            logs_client=logs_client,
            github_client=gh_client,
            allowed_files=config.allowed_files,
            ref=config.github_base_branch,
            lookback_minutes=config.log_lookback_minutes,
            max_lines=config.max_log_lines,
            max_log_chars=config.max_input_chars,
            max_file_chars=config.max_input_chars,
            region=config.aws_region,
        )
        active_logger.info(
            STAGE_EVIDENCE_COLLECTED,
            correlation_id=incident.correlation_id,
            incident_id=incident_id,
            details={
                "log_line_count": len(evidence.logs.lines),
                "logs_truncated": evidence.logs.truncated,
                "file_count": len(evidence.files),
                "exception_summary": evidence.logs.exception_summary,
            },
        )

        prompt = build_structured_prompt(
            evidence,
            allowed_files=config.allowed_files,
            max_input_chars=config.max_input_chars,
        )
        model_client = create_model_client(
            config,
            bedrock_client=bedrock_client,
            mock_response=mock_response,
        )
        raw_response = model_client.invoke(prompt)
        active_logger.info(
            STAGE_MODEL_INVOKED,
            correlation_id=incident.correlation_id,
            incident_id=incident_id,
            details={"model_mode": config.model_mode},
        )

        validated_response = parse_and_validate_response(raw_response)
        patches = validate_and_apply_patches(
            validated_response,
            evidence.files,
            config.allowed_files,
            max_patch_chars=config.max_patch_chars,
        )
        active_logger.info(
            STAGE_MODEL_RESPONSE_VALIDATED,
            correlation_id=incident.correlation_id,
            incident_id=incident_id,
            details={
                "risk_level": validated_response.risk_level,
                "patch_count": len(patches),
                "target_files": [p.file for p in patches],
            },
        )

        # Idempotent branch creation / reuse on partial-failure retries.
        if not gh_client.branch_exists(branch_name):
            gh_client.create_branch(branch_name)
            active_logger.info(
                STAGE_BRANCH_CREATED,
                correlation_id=incident.correlation_id,
                incident_id=incident_id,
                details={"branch_name": branch_name},
            )

        # Commit only files whose content on branch_name does not yet match updated_content.
        pending_patches = []
        for patch in patches:
            current_on_branch = gh_client.get_file_content(patch.file, ref=branch_name)
            if current_on_branch.get("content") != patch.updated_content:
                pending_patches.append(patch)

        if pending_patches:
            gh_client.commit_file_changes(
                branch_name,
                pending_patches,
                _DEFAULT_COMMIT_MESSAGE,
            )
            active_logger.info(
                STAGE_COMMIT_CREATED,
                correlation_id=incident.correlation_id,
                incident_id=incident_id,
                details={
                    "branch_name": branch_name,
                    "files": [p.file for p in pending_patches],
                },
            )

        existing_pr = gh_client.find_open_pull_request(branch_name)
        if existing_pr:
            return {
                "status": "duplicate",
                "incident_id": incident_id,
                "branch_name": branch_name,
                "pull_request_url": existing_pr.get("html_url", ""),
                "pull_request_number": existing_pr.get("number"),
                "correlation_id": incident.correlation_id,
            }

        pr_title = f"fix({incident.function_name}): align environment variable ({incident_id})"
        pr_body = format_pr_body(incident, validated_response, patches)
        created_pr = gh_client.create_pull_request(
            title=pr_title,
            head_branch=branch_name,
            body=pr_body,
            base_branch=config.github_base_branch,
        )
        pr_url = created_pr.get("html_url", "")
        pr_number = created_pr.get("number")
        active_logger.info(
            STAGE_PULL_REQUEST_CREATED,
            correlation_id=incident.correlation_id,
            incident_id=incident_id,
            details={
                "branch_name": branch_name,
                "pull_request_url": pr_url,
                "pull_request_number": pr_number,
            },
        )

        return {
            "status": "created",
            "incident_id": incident_id,
            "branch_name": branch_name,
            "pull_request_url": pr_url,
            "pull_request_number": pr_number,
            "correlation_id": incident.correlation_id,
        }
    except OrchestratorError as exc:
        active_logger.error(
            STAGE_FAILED,
            correlation_id=corr_id,
            incident_id=incident_id,
            details={
                "failed_stage": exc.stage,
                "error_code": exc.code,
                "error": str(exc),
            },
        )
        raise
    except Exception as exc:
        active_logger.error(
            STAGE_FAILED,
            correlation_id=corr_id,
            incident_id=incident_id,
            details={
                "failed_stage": STAGE_FAILED,
                "error_code": "UNEXPECTED_ERROR",
                "error_type": type(exc).__name__,
            },
        )
        raise


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entrypoint for EventBridge CloudWatch Alarm events."""
    config = OrchestratorConfig.from_env()
    request_id = getattr(context, "aws_request_id", None)
    corr_id = request_id if isinstance(request_id, str) and request_id.strip() else None
    return run_pipeline(event, config=config, correlation_id=corr_id)
