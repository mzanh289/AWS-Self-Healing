"""Two-mode inference client adapter (mock and Amazon Bedrock Converse)."""

from __future__ import annotations

import json
import time
from typing import Any, Mapping, Protocol

from config import OrchestratorConfig
from errors import ModelInvocationError
from prompt import PromptPayload

_TRANSIENT_ERROR_CODES: frozenset[str] = frozenset(
    {
        "ThrottlingException",
        "ServiceUnavailableException",
        "InternalServerException",
        "ModelTimeoutException",
        "RequestTimeout",
        "TooManyRequestsException",
    }
)


class ModelClientProtocol(Protocol):
    """Protocol implemented by offline mock and Bedrock model adapters."""

    def invoke(self, prompt: PromptPayload) -> str:
        """Invoke the model with a structured prompt and return raw text output."""
        ...


class MockModelClient:
    """Deterministic offline model adapter for local unit testing and mock runs."""

    def __init__(self, custom_response: str | Mapping[str, Any] | None = None) -> None:
        self._custom_response = custom_response

    def invoke(self, prompt: PromptPayload) -> str:
        """Return a deterministic remediation JSON response without network calls."""
        if isinstance(self._custom_response, str):
            return self._custom_response
        if isinstance(self._custom_response, Mapping):
            return json.dumps(dict(self._custom_response))

        payload = {
            "incident_summary": (
                "Demo Lambda failed with KeyError: 'REQUIRED_BUCKET' due to a "
                "misspelled environment variable key in Terraform."
            ),
            "root_cause": (
                "lambda/demo/handler.py reads os.environ['REQUIRED_BUCKET'], while "
                "terraform/demo_lambda.tf defines REQUIRED_BUKET instead of REQUIRED_BUCKET."
            ),
            "evidence": [
                {
                    "source": "CloudWatch Logs",
                    "detail": "Lambda execution failed with KeyError: 'REQUIRED_BUCKET'.",
                },
                {
                    "source": "lambda/demo/handler.py",
                    "detail": "Handler accesses os.environ[\"REQUIRED_BUCKET\"].",
                },
                {
                    "source": "terraform/demo_lambda.tf",
                    "detail": "Environment block sets REQUIRED_BUKET = \"self-healing-demo\".",
                },
            ],
            "proposed_changes": [
                {
                    "file": "terraform/demo_lambda.tf",
                    "old_text": 'REQUIRED_BUKET = "self-healing-demo"',
                    "new_text": 'REQUIRED_BUCKET = "self-healing-demo"',
                    "reason": "Fix environment variable typo to match Demo Lambda handler expectation.",
                }
            ],
            "test_plan": [
                "Run terraform plan to verify only the environment variable key changes.",
                "Run unit tests verifying Demo Lambda returns HTTP 200 when REQUIRED_BUCKET is set.",
                "After human-approved apply, invoke Demo Lambda and confirm no KeyError occurs.",
            ],
            "risk_level": "low",
            "requires_human_approval": True,
        }
        return json.dumps(payload)


def _is_transient_error(exc: Exception) -> bool:
    """Determine whether an exception from Bedrock runtime is safe to retry."""
    name = type(exc).__name__
    if name in _TRANSIENT_ERROR_CODES or name in {"EndpointConnectionError", "ReadTimeoutError", "TimeoutError"}:
        return True
    response = getattr(exc, "response", None)
    if isinstance(response, Mapping):
        error_info = response.get("Error")
        if isinstance(error_info, Mapping) and error_info.get("Code") in _TRANSIENT_ERROR_CODES:
            return True
        metadata = response.get("ResponseMetadata")
        if isinstance(metadata, Mapping):
            status = metadata.get("HTTPStatusCode")
            if status in {429, 500, 502, 503, 504}:
                return True
    return False


def _extract_converse_text(response: Mapping[str, Any]) -> str:
    """Extract concatenated text content from a Bedrock Converse response."""
    output = response.get("output")
    if not isinstance(output, Mapping):
        raise ModelInvocationError("Bedrock response missing 'output' object")
    message = output.get("message")
    if not isinstance(message, Mapping):
        raise ModelInvocationError("Bedrock response missing 'output.message' object")
    content = message.get("content")
    if not isinstance(content, list) or not content:
        raise ModelInvocationError("Bedrock response missing 'output.message.content'")

    text_parts: list[str] = []
    for block in content:
        if isinstance(block, Mapping):
            text = block.get("text")
            if isinstance(text, str):
                text_parts.append(text)

    combined = "".join(text_parts).strip()
    if not combined:
        raise ModelInvocationError("Bedrock response contained empty text content")
    return combined


class BedrockModelClient:
    """Amazon Bedrock Converse client with lazy boto3 loading and bounded retries."""

    def __init__(
        self,
        model_id: str,
        region: str = "us-east-1",
        max_output_tokens: int = 1500,
        bedrock_client: Any = None,
        max_retries: int = 1,
    ) -> None:
        if not isinstance(model_id, str) or not model_id.strip():
            raise ModelInvocationError("BEDROCK_MODEL_ID must be non-empty")
        if max_output_tokens < 1:
            raise ModelInvocationError("max_output_tokens must be >= 1")
        if max_retries < 0:
            raise ModelInvocationError("max_retries must be >= 0")

        self.model_id = model_id.strip()
        self.region = region.strip() or "us-east-1"
        self.max_output_tokens = max_output_tokens
        self._bedrock_client = bedrock_client
        self.max_retries = max_retries

    def _default_client(self) -> Any:
        """Lazily create a boto3 bedrock-runtime client when not injected."""
        import boto3
        from botocore.config import Config as BotoConfig

        return boto3.client(
            "bedrock-runtime",
            region_name=self.region,
            config=BotoConfig(
                connect_timeout=3,
                read_timeout=20,
                # The application-level retry loop is the single retry policy.
                retries={"max_attempts": 0},
            ),
        )

    def invoke(self, prompt: PromptPayload) -> str:
        """Invoke Amazon Bedrock Converse with finite retries on transient errors."""
        client = (
            self._bedrock_client
            if self._bedrock_client is not None
            else self._default_client()
        )

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = client.converse(
                    modelId=self.model_id,
                    system=[{"text": prompt.system_prompt}],
                    messages=[
                        {
                            "role": "user",
                            "content": [{"text": prompt.user_prompt}],
                        }
                    ],
                    inferenceConfig={
                        "temperature": 0.0,
                        "maxTokens": self.max_output_tokens,
                    },
                )
                if not isinstance(response, Mapping):
                    raise ModelInvocationError("Bedrock converse returned a non-mapping response")
                return _extract_converse_text(response)
            except ModelInvocationError:
                raise
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries and _is_transient_error(exc):
                    time.sleep(0.25 * (attempt + 1))
                    continue
                raise ModelInvocationError(
                    f"Bedrock invocation failed ({type(exc).__name__})"
                ) from exc

        raise ModelInvocationError(
            f"Bedrock invocation failed after retries ({type(last_exc).__name__})"
        )


def create_model_client(
    config: OrchestratorConfig,
    bedrock_client: Any = None,
    mock_response: str | Mapping[str, Any] | None = None,
) -> ModelClientProtocol:
    """Create the configured model client adapter from OrchestratorConfig."""
    if config.model_mode == "mock":
        return MockModelClient(custom_response=mock_response)
    if config.model_mode == "bedrock":
        return BedrockModelClient(
            model_id=config.bedrock_model_id,
            region=config.aws_region,
            max_output_tokens=config.bedrock_max_output_tokens,
            bedrock_client=bedrock_client,
        )
    raise ModelInvocationError(f"Unsupported model_mode: {config.model_mode!r}")
