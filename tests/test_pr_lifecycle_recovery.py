from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from config import OrchestratorConfig  # noqa: E402
from coordination import Lease  # noqa: E402
from errors import GitHubClientError  # noqa: E402
from handler import run_pipeline  # noqa: E402
from incident import build_branch_name, build_incident_context  # noqa: E402
from test_pipeline import FakeGitHubClient, FakeLogsClient, _load_event, _load_files, _load_log_events, _mock_config


class RecoveryStore:
    def __init__(self):
        self.pending = True
        self.resolved = False

    def acquire(self, incident_id, owner):
        return Lease(incident_id, owner, 9_999_999_999, recovery_required=self.pending)

    def assert_owned(self, lease):
        return None

    def resolve_pr_create(self, lease):
        self.pending = False
        self.resolved = True

    def begin_pr_create(self, lease):
        self.pending = True

    def release(self, lease):
        return None


def test_unresolved_pr_create_marker_fails_closed_without_github_writes():
    github = FakeGitHubClient(_load_files())
    store = RecoveryStore()

    result = run_pipeline(
        _load_event(),
        config=_mock_config(),
        logs_client=FakeLogsClient(_load_log_events()),
        github_client=github,
        coordination_store=store,
    )

    assert result["status"] == "manual_recovery_required"
    assert github.created_branches == []
    assert github.commits == []
    assert github.created_prs == []
    assert store.pending is True


def test_pr_closed_by_external_actor_during_create_is_reconciled_without_reopen():
    event = _load_event()
    config = _mock_config()
    incident = build_incident_context(event, config)
    branch = build_branch_name(incident.incident_id)

    class ExternalCloseGitHub(FakeGitHubClient):
        def create_pull_request(self, *args, **kwargs):
            self.closed_prs.append({
                "number": 77,
                "html_url": "https://example.invalid/pull/77",
                "head_branch": branch,
                "merged_at": None,
            })
            raise GitHubClientError("synthetic 422 after concurrent close", status_code=422)

    github = ExternalCloseGitHub(_load_files())
    store = RecoveryStore()
    store.pending = False
    result = run_pipeline(
        event,
        config=config,
        logs_client=FakeLogsClient(_load_log_events()),
        github_client=github,
        coordination_store=store,
    )

    assert result["status"] == "closed_pr"
    assert github.created_prs == []
    assert store.resolved is True


def test_lost_lease_stops_before_any_github_operation():
    from coordination import LeaseLostError

    class LostStore(RecoveryStore):
        def __init__(self):
            self.pending = False
            self.resolved = False

        def assert_owned(self, lease):
            raise LeaseLostError("replaced by a newer owner")

    github = FakeGitHubClient(_load_files())
    with pytest.raises(LeaseLostError):
        run_pipeline(
            _load_event(),
            config=_mock_config(),
            logs_client=FakeLogsClient(_load_log_events()),
            github_client=github,
            coordination_store=LostStore(),
        )

    assert github.calls == []
    assert github.created_branches == []
    assert github.commits == []
    assert github.created_prs == []


def test_pr_merged_by_external_actor_during_workflow_is_not_replaced():
    event = _load_event()
    config = _mock_config()
    incident = build_incident_context(event, config)
    branch = build_branch_name(incident.incident_id)

    class MergeDuringRunGitHub(FakeGitHubClient):
        def __init__(self):
            super().__init__(_load_files())
            self.closed_checks = 0

        def find_closed_pull_request(self, branch_name):
            self.closed_checks += 1
            if self.closed_checks >= 2:
                return {
                    "number": 99,
                    "html_url": "https://example.invalid/pull/99",
                    "head_branch": branch,
                    "merged_at": "2026-12-10T12:00:00Z",
                }
            return None

    github = MergeDuringRunGitHub()
    result = run_pipeline(
        event,
        config=config,
        logs_client=FakeLogsClient(_load_log_events()),
        github_client=github,
    )

    assert result["status"] == "merged_pr"
    assert github.created_prs == []


def test_matching_pr_head_sha_change_is_not_accepted_as_duplicate():
    event = _load_event()
    config = _mock_config()
    incident = build_incident_context(event, config)
    branch = build_branch_name(incident.incident_id)
    github = FakeGitHubClient(
        _load_files(), open_prs=[{
            "number": 88,
            "html_url": "https://example.invalid/pull/88",
            "head": {"ref": branch, "sha": "old-sha"},
        }],
    )
    github.verify_pull_request_identity = lambda pr, head, base: False

    result = run_pipeline(
        event,
        config=config,
        logs_client=FakeLogsClient(_load_log_events()),
        github_client=github,
    )

    assert result["status"] == "unactionable_pr"
    assert github.created_branches == []
    assert github.commits == []
    assert github.created_prs == []
