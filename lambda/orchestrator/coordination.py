"""DynamoDB-backed, per-incident leases for serializing remediation workflows.

A lease is deliberately longer than the Lambda's configured hard timeout. DynamoDB
TTL is only garbage collection; conditional acquisition compares the lease timestamp
so delayed TTL deletion cannot block recovery or grant an early takeover.
"""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any, Callable
import uuid


class CoordinationError(RuntimeError):
    """Coordination store failed or returned an ambiguous result."""


class LeaseBusyError(CoordinationError):
    """Another invocation currently owns the incident lease."""


class LeaseLostError(CoordinationError):
    """This invocation no longer owns a valid lease."""


@dataclass(frozen=True)
class Lease:
    incident_id: str
    owner: str
    lease_until: int
    recovery_required: bool = False


class DynamoLeaseStore:
    """Conditional DynamoDB lease adapter; store failures fail closed."""

    def __init__(
        self,
        dynamodb_resource: Any,
        table_name: str,
        *,
        lease_seconds: int,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if lease_seconds < 1:
            raise ValueError("lease_seconds must be positive")
        if not table_name.strip():
            raise ValueError("table_name must not be empty")
        self._table = dynamodb_resource.Table(table_name)
        self._lease_seconds = lease_seconds
        self._clock = clock

    def acquire(self, incident_id: str, owner: str | None = None) -> Lease:
        if not incident_id.strip():
            raise ValueError("incident_id must not be empty")
        current = int(self._clock())
        lease_owner = owner or str(uuid.uuid4())
        try:
            response = self._table.get_item(
                Key={"incident_id": incident_id}, ConsistentRead=True
            )
        except Exception:
            raise CoordinationError("coordination store acquisition read failed") from None
        previous = response.get("Item") if isinstance(response, dict) else None
        if previous and previous.get("lease_until", current) >= current:
            raise LeaseBusyError("incident is already being processed")
        recovery_required = bool(previous and previous.get("phase") == "pr_create_pending")
        lease = Lease(
            incident_id=incident_id,
            owner=lease_owner,
            lease_until=current + self._lease_seconds,
            recovery_required=recovery_required,
        )
        item = {
            "incident_id": lease.incident_id,
            "owner": lease.owner,
            "lease_until": lease.lease_until,
            "phase": "pr_create_pending" if recovery_required else "active",
        }
        # Do not attach a TTL to unresolved PR-create intent; it must survive until
        # positive reconciliation or explicit operator disposition.
        if not recovery_required:
            item["expires_at"] = lease.lease_until
        try:
            self._table.put_item(
                Item=item,
                ConditionExpression="attribute_not_exists(#incident_id) OR #lease_until < :now",
                ExpressionAttributeNames={
                    "#incident_id": "incident_id",
                    "#lease_until": "lease_until",
                },
                ExpressionAttributeValues={":now": current},
            )
        except Exception as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code")
            if code == "ConditionalCheckFailedException":
                raise LeaseBusyError("incident is already being processed") from None
            # Do not retry an ambiguous conditional write here: caller must fail closed.
            raise CoordinationError("coordination store acquisition failed") from None
        return lease

    def assert_owned(self, lease: Lease) -> None:
        try:
            response = self._table.get_item(
                Key={"incident_id": lease.incident_id}, ConsistentRead=True
            )
        except Exception:
            raise CoordinationError("coordination store ownership check failed") from None
        item = response.get("Item") if isinstance(response, dict) else None
        now = int(self._clock())
        if (
            not isinstance(item, dict)
            or item.get("owner") != lease.owner
            or item.get("lease_until") != lease.lease_until
            or lease.lease_until <= now
        ):
            raise LeaseLostError("incident lease is no longer owned")

    def begin_pr_create(self, lease: Lease) -> None:
        """Persist intent before non-idempotent PR creation; retain on ambiguity."""
        self._set_phase(lease, "pr_create_pending")

    def resolve_pr_create(self, lease: Lease) -> None:
        """Clear the uncertainty marker after GitHub state is positively reconciled."""
        self._set_phase(lease, "active")

    def _set_phase(self, lease: Lease, phase: str) -> None:
        self.assert_owned(lease)
        update_expression = (
            "SET #phase = :phase REMOVE expires_at"
            if phase == "pr_create_pending"
            else "SET #phase = :phase, expires_at = :expires_at"
        )
        values = {
            ":phase": phase,
            ":owner": lease.owner,
            ":lease_until": lease.lease_until,
            ":now": int(self._clock()),
        }
        if phase != "pr_create_pending":
            values[":expires_at"] = lease.lease_until
        try:
            self._table.update_item(
                Key={"incident_id": lease.incident_id},
                UpdateExpression=update_expression,
                ConditionExpression="#owner = :owner AND #lease_until = :lease_until AND #lease_until > :now",
                ExpressionAttributeNames={
                    "#phase": "phase",
                    "#owner": "owner",
                    "#lease_until": "lease_until",
                },
                ExpressionAttributeValues=values,
            )
        except Exception:
            raise CoordinationError("coordination store phase update failed") from None

    def release(self, lease: Lease) -> None:
        self.assert_owned(lease)
        try:
            current = self._table.get_item(
                Key={"incident_id": lease.incident_id}, ConsistentRead=True
            ).get("Item")
            if isinstance(current, dict) and current.get("phase") == "pr_create_pending":
                # Leave a durable marker so retries must reconcile GitHub before writes.
                return
            self._table.delete_item(
                Key={"incident_id": lease.incident_id},
                ConditionExpression="#owner = :owner AND #lease_until = :lease_until",
                ExpressionAttributeNames={
                    "#owner": "owner",
                    "#lease_until": "lease_until",
                },
                ExpressionAttributeValues={
                    ":owner": lease.owner,
                    ":lease_until": lease.lease_until,
                },
            )
        except Exception as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code")
            if code == "ConditionalCheckFailedException":
                raise LeaseLostError("incident lease could not be released by this owner") from None
            raise CoordinationError("coordination store release failed") from None
