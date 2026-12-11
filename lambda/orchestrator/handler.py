"""Orchestrator Lambda entrypoint and controlled incident remediation pipeline."""

from __future__ import annotations

from typing import Any, Callable, Mapping
import uuid

from config import OrchestratorConfig
from coordination import CoordinationError, DynamoLeaseStore, LeaseBusyError, Lease
from errors import ConfigurationError, GitHubClientError, OrchestratorError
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


def _historical_pr_status(pr: Mapping[str, Any]) -> str:
    return "merged_pr" if pr.get("merged_at") else "closed_pr"


def _open_pr_status(pr: Mapping[str, Any]) -> str:
    head = pr.get("head")
    if isinstance(head, Mapping):
        if not head.get("ref") or not head.get("sha"):
            return "unactionable_pr"
    elif not pr.get("head_branch") and not pr.get("head"):
        return "unactionable_pr"
    return "duplicate"


def _pr_identity_valid(client: Any, pr: Mapping[str, Any], branch: str, base: str) -> bool:
    verifier = getattr(client, "verify_pull_request_identity", None)
    if callable(verifier) and not verifier(pr, branch, base):
        return False
    head_verifier = getattr(client, "verify_pull_request_head_current", None)
    return not callable(head_verifier) or bool(head_verifier(pr, branch))


def _pr_outcome(
    client: Any,
    pr: Mapping[str, Any],
    *,
    branch: str,
    base: str,
    historical: bool,
) -> str:
    if not _pr_identity_valid(client, pr, branch, base):
        return "unactionable_pr"
    return _historical_pr_status(pr) if historical else _open_pr_status(pr)


def _lease_write_guard(
    client: Any, store: Any, lease: Lease | None
) -> Callable[[], None] | None:
    if isinstance(client, GitHubClient) and store is not None and lease is not None:
        return lambda: store.assert_owned(lease)
    return None


def _manual_recovery_result(incident_id: str, branch_name: str, correlation_id: str) -> dict[str, Any]:
    return {
        "status": "manual_recovery_required",
        "incident_id": incident_id,
        "branch_name": branch_name,
        "correlation_id": correlation_id,
    }


def _run_pipeline(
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
    coordination_store: Any = None,
    lease: Lease | None = None,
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
            outcome = _pr_outcome(
                gh_client, existing_pr, branch=branch_name,
                base=config.github_base_branch, historical=False,
            )
            if lease is not None and lease.recovery_required and outcome != "unactionable_pr":
                coordination_store.resolve_pr_create(lease)
            return {
                "status": outcome,
                "incident_id": incident_id,
                "branch_name": branch_name,
                "pull_request_url": existing_pr.get("html_url", ""),
                "pull_request_number": existing_pr.get("number"),
                "correlation_id": incident.correlation_id,
            }

        # A closed PR is not silently reopened or replaced: that could circumvent
        # the repository owner's prior decision. Stop and require manual recovery.
        find_closed = getattr(gh_client, "find_closed_pull_request", None)
        closed_pr = find_closed(branch_name) if callable(find_closed) else None
        if closed_pr:
            outcome = _pr_outcome(
                gh_client, closed_pr, branch=branch_name,
                base=config.github_base_branch, historical=True,
            )
            if lease is not None and lease.recovery_required and outcome != "unactionable_pr":
                coordination_store.resolve_pr_create(lease)
            return {
                "status": outcome,
                "incident_id": incident_id,
                "branch_name": branch_name,
                "pull_request_url": closed_pr.get("html_url", ""),
                "pull_request_number": closed_pr.get("number"),
                "correlation_id": incident.correlation_id,
            }

        # A durable pending marker means an earlier PR-create request may have applied
        # after its caller timed out. Absence in a list response is not proof of failure.
        if lease is not None and lease.recovery_required:
            return _manual_recovery_result(
                incident_id, branch_name, incident.correlation_id
            )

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

        # A stale worker must stop before each external write after losing ownership.
        if coordination_store is not None and lease is not None:
            coordination_store.assert_owned(lease)
        # Idempotent branch creation / reuse on partial-failure retries.
        if not gh_client.branch_exists(branch_name):
            branch_guard = _lease_write_guard(gh_client, coordination_store, lease)
            if branch_guard is not None:
                gh_client.create_branch(branch_name, before_write=branch_guard)
            else:
                if coordination_store is not None and lease is not None:
                    coordination_store.assert_owned(lease)
                gh_client.create_branch(branch_name)
            active_logger.info(
                STAGE_BRANCH_CREATED,
                correlation_id=incident.correlation_id,
                incident_id=incident_id,
                details={"branch_name": branch_name},
            )
        verify_provenance = getattr(gh_client, "verify_branch_provenance", None)
        if not callable(verify_provenance) or not verify_provenance(
            branch_name, [patch.file for patch in patches]
        ):
            raise GitHubClientError("Existing remediation branch provenance could not be verified")

        # Commit only files whose content on branch_name does not yet match updated_content.
        pending_patches = []
        for patch in patches:
            current_on_branch = gh_client.get_file_content(patch.file, ref=branch_name)
            branch_content = current_on_branch.get("content")
            if branch_content not in {patch.original_content, patch.updated_content}:
                raise GitHubClientError(
                    f"Remediation branch contains unexpected content for {patch.file!r}"
                )
            if branch_content != patch.updated_content:
                pending_patches.append(patch)

        if pending_patches:
            if coordination_store is not None and lease is not None:
                coordination_store.assert_owned(lease)
            commit_guard = _lease_write_guard(gh_client, coordination_store, lease)
            if commit_guard is not None:
                gh_client.commit_file_changes(
                    branch_name,
                    pending_patches,
                    _DEFAULT_COMMIT_MESSAGE,
                    before_write=commit_guard,
                )
            else:
                gh_client.commit_file_changes(
                    branch_name, pending_patches, _DEFAULT_COMMIT_MESSAGE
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

        pr_title = f"fix({incident.function_name}): align environment variable ({incident_id})"
        pr_body = format_pr_body(incident, validated_response, patches)

        # Persist intent before the final lifecycle reads. If the process is terminated
        # after this point, the next owner must reconcile, never blindly create.
        if coordination_store is not None and lease is not None:
            coordination_store.assert_owned(lease)
            coordination_store.begin_pr_create(lease)

        existing_pr = gh_client.find_open_pull_request(branch_name)
        if existing_pr:
            outcome = _pr_outcome(
                gh_client, existing_pr, branch=branch_name,
                base=config.github_base_branch, historical=False,
            )
            if outcome != "unactionable_pr" and coordination_store is not None and lease is not None:
                coordination_store.resolve_pr_create(lease)
            return {
                "status": outcome,
                "incident_id": incident_id,
                "branch_name": branch_name,
                "pull_request_url": existing_pr.get("html_url", ""),
                "pull_request_number": existing_pr.get("number"),
                "correlation_id": incident.correlation_id,
            }

        # Recheck closed history immediately before PR creation; this narrows but cannot
        # eliminate the race between this read and GitHub's create-PR operation.
        closed_pr = find_closed(branch_name) if callable(find_closed) else None
        if closed_pr:
            outcome = _pr_outcome(
                gh_client, closed_pr, branch=branch_name,
                base=config.github_base_branch, historical=True,
            )
            if outcome != "unactionable_pr" and coordination_store is not None and lease is not None:
                coordination_store.resolve_pr_create(lease)
            return {
                "status": outcome,
                "incident_id": incident_id,
                "branch_name": branch_name,
                "pull_request_url": closed_pr.get("html_url", ""),
                "pull_request_number": closed_pr.get("number"),
                "correlation_id": incident.correlation_id,
            }

        if coordination_store is not None and lease is not None:
            coordination_store.assert_owned(lease)
        try:
            pr_guard = _lease_write_guard(gh_client, coordination_store, lease)
            if pr_guard is not None:
                created_pr = gh_client.create_pull_request(
                    title=pr_title,
                    head_branch=branch_name,
                    body=pr_body,
                    base_branch=config.github_base_branch,
                    before_write=pr_guard,
                )
            else:
                created_pr = gh_client.create_pull_request(
                    title=pr_title,
                    head_branch=branch_name,
                    body=pr_body,
                    base_branch=config.github_base_branch,
                )
        except Exception:
            # The server may have created the PR before the response was lost (timeout,
            # 5xx, or 422). Reconcile once; if still unknown, retain marker and stop.
            reconciled_open = gh_client.find_open_pull_request(branch_name)
            if reconciled_open:
                status = _pr_outcome(
                    gh_client, reconciled_open, branch=branch_name,
                    base=config.github_base_branch, historical=False,
                )
                if status != "unactionable_pr" and coordination_store is not None and lease is not None:
                    coordination_store.resolve_pr_create(lease)
                return {
                    "status": status,
                    "incident_id": incident_id,
                    "branch_name": branch_name,
                    "pull_request_url": reconciled_open.get("html_url", ""),
                    "pull_request_number": reconciled_open.get("number"),
                    "correlation_id": incident.correlation_id,
                }
            reconciled_closed = find_closed(branch_name) if callable(find_closed) else None
            if reconciled_closed:
                status = _pr_outcome(
                    gh_client, reconciled_closed, branch=branch_name,
                    base=config.github_base_branch, historical=True,
                )
                if status != "unactionable_pr" and coordination_store is not None and lease is not None:
                    coordination_store.resolve_pr_create(lease)
                return {
                    "status": status,
                    "incident_id": incident_id,
                    "branch_name": branch_name,
                    "pull_request_url": reconciled_closed.get("html_url", ""),
                    "pull_request_number": reconciled_closed.get("number"),
                    "correlation_id": incident.correlation_id,
                }
            if coordination_store is None or lease is None:
                raise
            return _manual_recovery_result(
                incident_id, branch_name, incident.correlation_id
            )
        if isinstance(created_pr, Mapping) and not _pr_identity_valid(
            gh_client, created_pr, branch_name, config.github_base_branch
        ):
            return _manual_recovery_result(
                incident_id, branch_name, incident.correlation_id
            )
        created_status = "created"
        if isinstance(created_pr, Mapping):
            if created_pr.get("merged_at"):
                created_status = "merged_pr"
            elif created_pr.get("state") == "closed":
                created_status = "closed_pr"
        if coordination_store is not None and lease is not None:
            coordination_store.resolve_pr_create(lease)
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
            "status": created_status,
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


def run_pipeline(
    event: Mapping[str, Any],
    *,
    config: OrchestratorConfig,
    coordination_store: Any = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Serialize processing per incident when a durable store is supplied.

    Local/unit-test callers may omit coordination_store. The deployed Lambda entrypoint
    always constructs the DynamoDB adapter and fails closed if that configuration fails.
    """
    if coordination_store is None:
        return _run_pipeline(event, config=config, **kwargs)

    incident = build_incident_context(event, config, correlation_id=kwargs.get("correlation_id"))
    owner = str(uuid.uuid4())
    try:
        lease = coordination_store.acquire(incident.incident_id, owner)
    except LeaseBusyError:
        # The deployed EventBridge→Lambda integration is asynchronous. Returning a
        # success-shaped `in_progress` result acknowledges and discards this delivery,
        # even if the current lease owner later fails. Let Lambda's configured async
        # retry policy retry it; exhausted events go to the Lambda failure destination.
        raise

    try:
        coordination_store.assert_owned(lease)
        return _run_pipeline(
            event,
            config=config,
            coordination_store=coordination_store,
            lease=lease,
            **kwargs,
        )
    finally:
        try:
            coordination_store.release(lease)
        except CoordinationError:
            active_logger = kwargs.get("logger") or StructuredLogger()
            active_logger.error(
                "COORDINATION_RELEASE_FAILED",
                correlation_id=incident.correlation_id,
                incident_id=incident.incident_id,
                details={"lease_cleanup": "pending_until_expiry"},
            )


def _default_dynamodb_resource(region: str) -> Any:
    """Create DynamoDB with bounded network timeouts and a single SDK retry."""
    import boto3
    from botocore.config import Config as BotoConfig

    return boto3.resource(
        "dynamodb",
        region_name=region,
        config=BotoConfig(
            connect_timeout=3,
            read_timeout=5,
            retries={"max_attempts": 1, "mode": "standard"},
        ),
    )


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entrypoint for EventBridge CloudWatch Alarm events."""
    config = OrchestratorConfig.from_env()
    table_name = config.coordination_table_name
    if not table_name:
        raise ConfigurationError("COORDINATION_TABLE_NAME must be configured")
    try:
        store = DynamoLeaseStore(
            _default_dynamodb_resource(config.aws_region),
            table_name,
            lease_seconds=config.coordination_lease_seconds,
        )
    except Exception as exc:
        raise ConfigurationError("Unable to initialize incident coordination") from exc
    request_id = getattr(context, "aws_request_id", None)
    corr_id = request_id if isinstance(request_id, str) and request_id.strip() else None
    return run_pipeline(
        event,
        config=config,
        coordination_store=store,
        correlation_id=corr_id,
    )
