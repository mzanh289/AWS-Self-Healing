"""Synthetic Demo Lambda fixture matching the controlled fault-injection scenario."""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def handler(event: dict[str, Any] | None, context: Any) -> dict[str, Any]:
    """Read REQUIRED_BUCKET from the environment and return status 200 when present."""
    aws_request_id = getattr(context, "aws_request_id", "local")
    has_required_bucket = "REQUIRED_BUCKET" in os.environ
    logger.info(
        "Demo Lambda invoked request_id=%s required_bucket_present=%s",
        aws_request_id,
        has_required_bucket,
    )

    try:
        bucket_name = os.environ["REQUIRED_BUCKET"]
    except KeyError:
        logger.error(
            "Missing required environment variable: REQUIRED_BUCKET (request_id=%s)",
            aws_request_id,
        )
        raise

    logger.info("Demo Lambda succeeded request_id=%s", aws_request_id)
    return {
        "statusCode": 200,
        "bucket": bucket_name,
    }
