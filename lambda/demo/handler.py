"""Demo AWS Lambda handler with an intentional environment variable dependency.

The handler reads ``os.environ["REQUIRED_BUCKET"]`` directly so that a missing or
misspelled variable (such as ``REQUIRED_BUKET`` in Terraform) raises a
deterministic ``KeyError`` for the self-healing remediation pipeline.
"""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def handler(event: dict[str, Any] | None, context: Any) -> dict[str, Any]:
    """Handle an invocation and require the ``REQUIRED_BUCKET`` env var.

    Args:
        event: Optional Lambda event payload.
        context: AWS Lambda context object (or local stub).

    Returns:
        Dictionary containing ``statusCode`` 200 and the configured ``bucket``.

    Raises:
        KeyError: When ``REQUIRED_BUCKET`` is absent from the environment.
    """
    aws_request_id = getattr(context, "aws_request_id", "local")
    has_required_bucket = "REQUIRED_BUCKET" in os.environ
    has_event_payload = bool(event)

    logger.info(
        "Demo Lambda invoked: request_id=%s has_event=%s required_bucket_present=%s",
        aws_request_id,
        has_event_payload,
        has_required_bucket,
    )

    try:
        bucket_name = os.environ["REQUIRED_BUCKET"]
    except KeyError:
        logger.error(
            "Configuration error: required environment variable REQUIRED_BUCKET is missing "
            "(request_id=%s).",
            aws_request_id,
        )
        raise

    logger.info(
        "Demo Lambda succeeded: request_id=%s bucket=%s",
        aws_request_id,
        bucket_name,
    )
    return {
        "statusCode": 200,
        "bucket": bucket_name,
    }
