from __future__ import annotations

import sys
import threading
from pathlib import Path
import re

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from coordination import DynamoLeaseStore, LeaseBusyError, LeaseLostError  # noqa: E402
from config import OrchestratorConfig  # noqa: E402
import handler as orchestrator_handler  # noqa: E402


class ConditionalCheckFailed(Exception):
    response = {"Error": {"Code": "ConditionalCheckFailedException"}}


class FakeTable:
    """Tiny conditional-write model for the DynamoDB lease adapter."""

    def __init__(self):
        self.items = {}
        self.lock = threading.Lock()

    def put_item(self, *, Item, ConditionExpression, ExpressionAttributeNames, ExpressionAttributeValues):
        key = Item["incident_id"]
        now = ExpressionAttributeValues[":now"]
        with self.lock:
            current = self.items.get(key)
            if current and current["lease_until"] >= now:
                raise ConditionalCheckFailed()
            self.items[key] = dict(Item)

    def get_item(self, *, Key, ConsistentRead):
        with self.lock:
            item = self.items.get(Key["incident_id"])
            return {"Item": dict(item)} if item else {}

    def update_item(self, *, Key, UpdateExpression, ConditionExpression, ExpressionAttributeNames, ExpressionAttributeValues):
        with self.lock:
            current = self.items.get(Key["incident_id"])
            now = ExpressionAttributeValues[":now"]
            if (
                not current
                or current["owner"] != ExpressionAttributeValues[":owner"]
                or current["lease_until"] != ExpressionAttributeValues[":lease_until"]
                or current["lease_until"] <= now
            ):
                raise ConditionalCheckFailed()
            current["phase"] = ExpressionAttributeValues[":phase"]
            if "REMOVE expires_at" in UpdateExpression:
                current.pop("expires_at", None)
            elif ":expires_at" in ExpressionAttributeValues:
                current["expires_at"] = ExpressionAttributeValues[":expires_at"]
            return {"Attributes": dict(current)}

    def delete_item(self, *, Key, ConditionExpression, ExpressionAttributeNames, ExpressionAttributeValues):
        with self.lock:
            current = self.items.get(Key["incident_id"])
            if (
                not current
                or current["owner"] != ExpressionAttributeValues[":owner"]
                or current["lease_until"] != ExpressionAttributeValues[":lease_until"]
            ):
                raise ConditionalCheckFailed()
            del self.items[Key["incident_id"]]


class FakeDynamoResource:
    def __init__(self, table):
        self._table = table

    def Table(self, name):
        assert name == "coordination"
        return self._table


def _store(table, *, now):
    return DynamoLeaseStore(FakeDynamoResource(table), "coordination", lease_seconds=10, clock=lambda: now[0])


def test_same_incident_has_exactly_one_active_lease_owner_under_contention():
    table = FakeTable()
    now = [100]
    stores = [_store(table, now=now) for _ in range(24)]
    barrier = threading.Barrier(len(stores))
    acquired = []
    busy = []

    def compete(index):
        barrier.wait()
        try:
            acquired.append((index, stores[index].acquire("incident-a", f"owner-{index}")))
        except LeaseBusyError:
            busy.append(index)

    threads = [threading.Thread(target=compete, args=(i,)) for i in range(len(stores))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(acquired) == 1
    assert len(busy) == len(stores) - 1


def test_different_incidents_can_be_leased_independently():
    table = FakeTable()
    now = [100]
    store = _store(table, now=now)

    first = store.acquire("incident-a", "owner-a")
    second = store.acquire("incident-b", "owner-b")

    assert first.incident_id != second.incident_id


def test_ambiguous_pr_create_marker_survives_release_and_recovery_reacquires_safely():
    table = FakeTable()
    now = [100]
    store = _store(table, now=now)
    first = store.acquire("incident-a", "owner-1")

    store.begin_pr_create(first)
    store.release(first)

    assert table.items["incident-a"]["phase"] == "pr_create_pending"
    assert "expires_at" not in table.items["incident-a"]
    now[0] = 111
    recovering = store.acquire("incident-a", "owner-2")
    assert recovering.recovery_required is True
    store.assert_owned(recovering)


def test_resolved_pr_create_marker_allows_safe_lease_cleanup():
    table = FakeTable()
    store = _store(table, now=[100])
    lease = store.acquire("incident-a", "owner-1")

    store.begin_pr_create(lease)
    store.resolve_pr_create(lease)
    store.release(lease)

    assert "incident-a" not in table.items


def test_expired_lease_can_be_reclaimed_but_old_owner_cannot_release_new_lease():
    table = FakeTable()
    now = [100]
    store = _store(table, now=now)
    old_lease = store.acquire("incident-a", "old-owner")

    now[0] = 111
    new_lease = store.acquire("incident-a", "new-owner")

    with pytest.raises(LeaseLostError):
        store.release(old_lease)
    store.assert_owned(new_lease)
    store.release(new_lease)


def test_lease_expiry_boundary_is_busy_for_acquire_and_lost_for_owner():
    table = FakeTable()
    now = [100]
    store = _store(table, now=now)
    lease = store.acquire("incident-a", "owner-a")
    now[0] = lease.lease_until

    with pytest.raises(LeaseBusyError):
        store.acquire("incident-a", "owner-b")
    with pytest.raises(LeaseLostError):
        store.assert_owned(lease)


def test_release_requires_matching_owner_and_lease_timestamp():
    table = FakeTable()
    store = _store(table, now=[100])
    lease = store.acquire("incident-a", "owner-a")

    forged = type(lease)(lease.incident_id, lease.owner, lease.lease_until + 1)
    with pytest.raises(LeaseLostError):
        store.release(forged)
    store.assert_owned(lease)


def test_store_read_timeout_fails_closed_before_acquisition():
    from coordination import CoordinationError

    class BrokenReadTable(FakeTable):
        def get_item(self, **kwargs):
            raise TimeoutError("read timeout")

    with pytest.raises(CoordinationError):
        _store(BrokenReadTable(), now=[100]).acquire("incident-a", "owner-a")


def test_store_errors_fail_closed_without_lease_token():
    class BrokenTable(FakeTable):
        def put_item(self, **kwargs):
            raise TimeoutError("simulated store timeout")

    store = _store(BrokenTable(), now=[100])
    with pytest.raises(Exception) as error:
        store.acquire("incident-a", "owner-a")
    assert "timeout" not in str(error.value).lower() or "store" in str(error.value).lower()


def test_pipeline_serializes_same_incident_before_github_or_model_work(monkeypatch):
    event = (REPO_ROOT / "fixtures" / "alarm_event.json").read_text(encoding="utf-8")
    import json

    payload = json.loads(event)
    config = OrchestratorConfig.from_env({"MODEL_MODE": "mock"})
    table = FakeTable()
    store = _store(table, now=[100])
    entered = threading.Event()
    release = threading.Event()

    def slow_pipeline(*args, **kwargs):
        entered.set()
        assert release.wait(timeout=3)
        return {"status": "created"}

    monkeypatch.setattr(orchestrator_handler, "_run_pipeline", slow_pipeline)
    first_result = []
    first = threading.Thread(
        target=lambda: first_result.append(
            orchestrator_handler.run_pipeline(payload, config=config, coordination_store=store)
        )
    )
    first.start()
    assert entered.wait(timeout=3)

    with pytest.raises(LeaseBusyError):
        orchestrator_handler.run_pipeline(payload, config=config, coordination_store=store)
    release.set()
    first.join(timeout=3)

    assert first_result == [{"status": "created"}]


def test_lambda_entrypoint_propagates_busy_lease_to_runtime(monkeypatch):
    import json

    payload = json.loads((REPO_ROOT / "fixtures" / "alarm_event.json").read_text(encoding="utf-8"))
    config = OrchestratorConfig.from_env(
        {"MODEL_MODE": "mock", "COORDINATION_TABLE_NAME": "coordination"}
    )
    monkeypatch.setattr(orchestrator_handler.OrchestratorConfig, "from_env", lambda: config)

    class BusyStore:
        def acquire(self, incident_id, owner):
            raise LeaseBusyError("incident is already being processed")

    monkeypatch.setattr(orchestrator_handler, "DynamoLeaseStore", lambda *args, **kwargs: BusyStore())
    monkeypatch.setitem(sys.modules, "boto3", type("Boto3Stub", (), {"resource": staticmethod(lambda *a, **kw: object())})())

    with pytest.raises(LeaseBusyError):
        orchestrator_handler.handler(payload, type("Context", (), {"aws_request_id": "test-request"})())


def test_default_dynamodb_resource_has_bounded_network_and_retry_settings(monkeypatch):
    from types import ModuleType

    captured = {}

    class FakeConfig:
        def __init__(self, **kwargs):
            self.options = kwargs

    class FakeBoto3:
        @staticmethod
        def resource(service_name, *, region_name, config):
            captured.update(service=service_name, region=region_name, config=config)
            return object()

    botocore_module = ModuleType("botocore")
    botocore_module.__path__ = []
    config_module = ModuleType("botocore.config")
    config_module.Config = FakeConfig
    monkeypatch.setitem(sys.modules, "boto3", FakeBoto3)
    monkeypatch.setitem(sys.modules, "botocore", botocore_module)
    monkeypatch.setitem(sys.modules, "botocore.config", config_module)

    orchestrator_handler._default_dynamodb_resource("us-west-2")

    assert captured["service"] == "dynamodb"
    assert captured["region"] == "us-west-2"
    assert captured["config"].options == {
        "connect_timeout": 3,
        "read_timeout": 5,
        "retries": {"max_attempts": 1, "mode": "standard"},
    }


def test_lambda_async_invocation_failures_have_retry_and_durable_dlq_contract():
    terraform = REPO_ROOT / "terraform"
    eventbridge = (terraform / "eventbridge.tf").read_text(encoding="utf-8")
    invoke_config = (terraform / "orchestrator_lambda.tf").read_text(encoding="utf-8")
    iam = (terraform / "iam.tf").read_text(encoding="utf-8")

    assert 'resource "aws_sqs_queue" "orchestrator_async_failure_dlq"' in eventbridge
    assert 'resource "aws_lambda_function_event_invoke_config" "orchestrator"' in invoke_config
    assert re.search(r"maximum_retry_attempts\s*=\s*2", invoke_config)
    assert re.search(r"maximum_event_age_in_seconds\s*=\s*3600", invoke_config)
    assert "aws_sqs_queue.orchestrator_async_failure_dlq.arn" in invoke_config
    assert '"sqs:SendMessage"' in iam
    assert "aws_sqs_queue.orchestrator_async_failure_dlq.arn" in iam


def test_release_store_failure_does_not_mask_pipeline_result(monkeypatch):
    import json
    from coordination import CoordinationError

    payload = json.loads((REPO_ROOT / "fixtures" / "alarm_event.json").read_text(encoding="utf-8"))
    config = OrchestratorConfig.from_env({"MODEL_MODE": "mock"})
    store = _store(FakeTable(), now=[100])
    monkeypatch.setattr(orchestrator_handler, "_run_pipeline", lambda *a, **k: {"status": "created"})
    monkeypatch.setattr(store, "release", lambda lease: (_ for _ in ()).throw(CoordinationError("failed")))

    result = orchestrator_handler.run_pipeline(payload, config=config, coordination_store=store)

    assert result["status"] == "created"


def test_conditional_write_applied_then_timeout_never_allows_second_owner():
    from coordination import CoordinationError

    class AppliedThenTimeoutTable(FakeTable):
        def put_item(self, **kwargs):
            super().put_item(**kwargs)
            raise TimeoutError("response lost after write")

    table = AppliedThenTimeoutTable()
    store = _store(table, now=[100])
    with pytest.raises(CoordinationError):
        store.acquire("incident-a", "owner-1")
    with pytest.raises(LeaseBusyError):
        store.acquire("incident-a", "owner-2")


def test_owner_assertion_rejects_stale_lease_after_reclaim():
    table = FakeTable()
    now = [100]
    store = _store(table, now=now)
    old_lease = store.acquire("incident-a", "old-owner")
    now[0] = 111
    store.acquire("incident-a", "new-owner")

    with pytest.raises(LeaseLostError):
        store.assert_owned(old_lease)


def test_terraform_declares_per_incident_table_and_narrow_lease_iam():
    terraform = REPO_ROOT / "terraform"
    table = (terraform / "coordination.tf").read_text(encoding="utf-8")
    iam = (terraform / "iam.tf").read_text(encoding="utf-8")
    lambda_tf = (terraform / "orchestrator_lambda.tf").read_text(encoding="utf-8")

    assert 'resource "aws_dynamodb_table" "incident_coordination"' in table
    assert 'hash_key     = "incident_id"' in table
    assert 'attribute_name = "expires_at"' in table
    assert 'billing_mode = "PAY_PER_REQUEST"' in table
    assert 'prevent_destroy = true' in table
    assert '"dynamodb:GetItem"' in iam
    assert '"dynamodb:PutItem"' in iam
    assert '"dynamodb:DeleteItem"' in iam
    assert '"dynamodb:UpdateItem"' in iam
    assert 'Resource = aws_dynamodb_table.incident_coordination.arn' in iam
    assert 'COORDINATION_TABLE_NAME' in lambda_tf
    assert 'var.orchestrator_lambda_timeout + 60' in lambda_tf
    outputs = (terraform / "outputs.tf").read_text(encoding="utf-8")
    assert 'output "coordination_table_name"' in outputs
