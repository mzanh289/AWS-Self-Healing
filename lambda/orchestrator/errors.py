"""Custom exception hierarchy for the Orchestrator Lambda pipeline."""

from __future__ import annotations


class OrchestratorError(Exception):
    """Base exception for controlled orchestrator pipeline failures."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "FAILED",
        code: str = "ORCHESTRATOR_ERROR",
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.code = code
        self.message = message


class ConfigurationError(OrchestratorError):
    """Raised when orchestrator environment configuration is invalid."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "RECEIVED",
        code: str = "CONFIGURATION_ERROR",
    ) -> None:
        super().__init__(message, stage=stage, code=code)


class EventValidationError(OrchestratorError):
    """Raised when an incoming EventBridge alarm event fails validation."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "VALIDATED",
        code: str = "EVENT_VALIDATION_ERROR",
    ) -> None:
        super().__init__(message, stage=stage, code=code)


class EvidenceCollectionError(OrchestratorError):
    """Raised when CloudWatch Logs or repository evidence collection fails."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "EVIDENCE_COLLECTED",
        code: str = "EVIDENCE_COLLECTION_ERROR",
    ) -> None:
        super().__init__(message, stage=stage, code=code)


class ModelInvocationError(OrchestratorError):
    """Raised when invoking the configured inference model fails."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "MODEL_INVOKED",
        code: str = "MODEL_INVOCATION_ERROR",
    ) -> None:
        super().__init__(message, stage=stage, code=code)


class ResponseValidationError(OrchestratorError):
    """Raised when the model output violates the expected JSON schema or policy."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "MODEL_RESPONSE_VALIDATED",
        code: str = "RESPONSE_VALIDATION_ERROR",
    ) -> None:
        super().__init__(message, stage=stage, code=code)


class PatchValidationError(OrchestratorError):
    """Raised when proposed file patches violate safety or allowlist constraints."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "MODEL_RESPONSE_VALIDATED",
        code: str = "PATCH_VALIDATION_ERROR",
    ) -> None:
        super().__init__(message, stage=stage, code=code)


class GitHubClientError(OrchestratorError):
    """Raised when reading SSM credentials or calling the GitHub REST API fails."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "PULL_REQUEST_CREATED",
        code: str = "GITHUB_CLIENT_ERROR",
        status_code: int | None = None,
    ) -> None:
        super().__init__(message, stage=stage, code=code)
        self.status_code = status_code
