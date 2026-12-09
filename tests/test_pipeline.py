"""Offline full-pipeline tests using fake Logs, Bedrock, and GitHub clients."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from config import OrchestratorConfig  # noqa: E402
from errors import (  # noqa: E402
    EvidenceCollectionError,
    EventValidationError,
    GitHubClientError,
    ModelInvocationError,
    ResponseValidationError,
)
from handler import run_pipeline  # noqa: E402
from incident import build_branch_name, build_incident_context  # noqa: E402
from patch_validation import ValidatedFilePatch  # noqa: E402

FIXTURES_DIR = REPO_ROOT / "fixtures"


class FakeLogsClient:
    """Fake CloudWatch Logs client with call tracking and no network behavior."""

    def __init__(self, events: list[dict[str, Any]]) -> None:
        self.events = events
        self.calls: list[dict[str, Any]] = []

    def filter_log_events(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {"events": self.events}


class FakeBedrockClient:
    """Fake Converse client for deterministic model invocation tests."""

    def __init__(self, response: dict[str, Any] | Exception) -> None:
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def converse(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


class FakeGitHubClient:
    """In-memory GitHub substitute covering evidence, branch, commit, and PR calls."""

    def __init__(
        self,
        base_files: dict[str, str],
        *,
        branches: dict[str, dict[str, str]] | None = None,
        open_prs: list[dict[str, Any]] | None = None,
        fail_on: str | None = None,
    ) -> None:
        self.base_files = dict(base_files)
        self.branches = {
            branch: dict(files) for branch, files in (branches or {}).items()
        }
        self.open_prs = list(open_prs or [])
        self.fail_on = fail_on
        self.calls: list[tuple[str, str]] = []
        self.created_branches: list[str] = []
        self.commits: list[tuple[str, list[ValidatedFilePatch], str]] = []
        self.created_prs: list[dict[str, Any]] = []

    def _fail(self, operation: str) -> None:
        if self.fail_on == operation:
            raise GitHubClientError(f"fake GitHub failure at {operation}")

    def get_file_content(self, path: str, ref: str | None = None) -> dict[str, str]:
        operation = "evidence" if ref == "main" else "branch_content"
        self._fail(operation)
        self.calls.append((operation, path))
        files = self.branches.get(ref, self.base_files) if ref else self.base_files
        return {
            "path": path,
            "content": files[path],
            "sha": f"sha-{ref or 'main'}-{path}",
        }

    def branch_exists(self, branch_name: str) -> bool:
        self._fail("branch")
        self.calls.append(("branch_exists", branch_name))
        return branch_name in self.branches

    def find_open_pull_request(self, branch_name: str) -> dict[str, Any] | None:
        self._fail("duplicate_check")
        self.calls.append(("duplicate_check", branch_name))
        for pr in self.open_prs:
            if pr.get("head_branch") == branch_name or pr.get("head") == branch_name:
                return pr
        return None

    def create_branch(self, branch_name: str) -> dict[str, Any]:
        self._fail("branch")
        self.calls.append(("create_branch", branch_name))
        self.created_branches.append(branch_name)
        self.branches[branch_name] = dict(self.base_files)
        return {"ref": f"refs/heads/{branch_name}"}

    def commit_file_changes(
        self,
        branch_name: str,
        patches: list[ValidatedFilePatch],
        commit_message: str,
    ) -> list[dict[str, Any]]:
        self._fail("commit")
        self.calls.append(("commit", branch_name))
        self.commits.append((branch_name, list(patches), commit_message))
        branch_files = self.branches.setdefault(branch_name, dict(self.base_files))
        for patch in patches:
            branch_files[patch.file] = patch.updated_content
        return [{"commit": {"sha": f"commit-{len(self.commits)}"}}]

    def create_pull_request(
        self,
        title: str,
        head_branch: str,
        body: str,
        base_branch: str | None = None,
    ) -> dict[str, Any]:
        self._fail("pull_request")
        self.calls.append(("pull_request", head_branch))
        pr = {
            "number": len(self.open_prs) + 1,
            "html_url": f"https://example.invalid/pull/{len(self.open_prs) + 1}",
            "title": title,
            "head_branch": head_branch,
            "base_branch": base_branch or "main",
            "body": body,
        }
        self.open_prs.append(pr)
        self.created_prs.append(pr)
        return pr


def _load_event() -> dict[str, Any]:
    return json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))


def _load_files() -> dict[str, str]:
    return {
        "lambda/demo/handler.py": (
            FIXTURES_DIR / "broken_lambda.py"
        ).read_text(encoding="utf-8"),
        "terraform/demo_lambda.tf": (
            FIXTURES_DIR / "broken_lambda.tf"
        ).read_text(encoding="utf-8"),
    }


def _load_log_events() -> list[dict[str, Any]]:
    return [
        {"timestamp": 1765024490000 + index, "message": line}
        for index, line in enumerate(
            (FIXTURES_DIR / "demo_error.log").read_text(encoding="utf-8").splitlines()
        )
        if line.strip()
    ]


def _mock_config() -> OrchestratorConfig:
    return OrchestratorConfig.from_env(
        {
            "MODEL_MODE": "mock",
            "GITHUB_OWNER": "example-owner",
            "GITHUB_REPOSITORY": "example-repository",
            "GITHUB_BASE_BRANCH": "main",
            "ALLOWED_FILES": "lambda/demo/handler.py,terraform/demo_lambda.tf",
        }
    )


def _bedrock_config() -> OrchestratorConfig:
    config = _mock_config()
    return OrchestratorConfig.from_env(
        {
            "MODEL_MODE": "bedrock",
            "BEDROCK_MODEL_ID": "fake-model-id",
            "GITHUB_OWNER": config.github_owner,
            "GITHUB_REPOSITORY": config.github_repository,
            "GITHUB_BASE_BRANCH": config.github_base_branch,
            "ALLOWED_FILES": ",".join(config.allowed_files),
        }
    )


def _fake_converse_response() -> dict[str, Any]:
    response_text = (FIXTURES_DIR / "model_response_valid.json").read_text(encoding="utf-8")
    return {"output": {"message": {"content": [{"text": response_text}]}}}


def _run_kwargs(
    *,
    config: OrchestratorConfig,
    logs: FakeLogsClient,
    github: FakeGitHubClient,
    bedrock: FakeBedrockClient | None = None,
    mock_response: str | None = None,
) -> dict[str, Any]:
    return {
        "config": config,
        "logs_client": logs,
        "github_client": github,
        "bedrock_client": bedrock,
        "mock_response": mock_response,
        "correlation_id": "corr-pipeline-test",
    }


def test_invalid_event_stops_before_logs_model_or_github_side_effects() -> None:
    """An invalid alarm cannot reach evidence, model, branch, commit, or PR stages."""
    event = _load_event()
    event["detail"]["state"]["value"] = "OK"
    logs = FakeLogsClient(_load_log_events())
    github = FakeGitHubClient(_load_files())
    bedrock = FakeBedrockClient(_fake_converse_response())

    with pytest.raises(EventValidationError):
        run_pipeline(
            event,
            **_run_kwargs(
                config=_bedrock_config(),
                logs=logs,
                github=github,
                bedrock=bedrock,
            ),
        )

    assert logs.calls == []
    assert bedrock.calls == []
    assert github.calls == []
    assert github.created_branches == []
    assert github.commits == []
    assert github.created_prs == []


def test_duplicate_pr_stops_before_evidence_and_model() -> None:
    """An existing open PR is returned before logs, files, model, or writes are touched."""
    event = _load_event()
    config = _bedrock_config()
    incident = build_incident_context(event, config, correlation_id="corr-duplicate")
    branch_name = build_branch_name(incident.incident_id)
    logs = FakeLogsClient(_load_log_events())
    github = FakeGitHubClient(
        _load_files(),
        open_prs=[
            {
                "number": 19,
                "html_url": "https://example.invalid/pull/19",
                "head_branch": branch_name,
            }
        ],
    )
    bedrock = FakeBedrockClient(_fake_converse_response())

    result = run_pipeline(
        event,
        **_run_kwargs(config=config, logs=logs, github=github, bedrock=bedrock),
    )

    assert result["status"] == "duplicate"
    assert result["pull_request_number"] == 19
    assert logs.calls == []
    assert bedrock.calls == []
    assert github.calls == [("duplicate_check", branch_name)]
    assert github.commits == []
    assert github.created_prs == []


def test_success_creates_expected_branch_commit_and_human_review_pr() -> None:
    """The offline happy path creates one branch, one safe commit, and one open PR."""
    config = _mock_config()
    logs = FakeLogsClient(_load_log_events())
    github = FakeGitHubClient(_load_files())

    result = run_pipeline(
        _load_event(),
        **_run_kwargs(config=config, logs=logs, github=github),
    )

    assert result["status"] == "created"
    assert len(github.created_branches) == 1
    assert len(github.commits) == 1
    assert len(github.created_prs) == 1
    branch_name = github.created_branches[0]
    assert branch_name == result["branch_name"]
    assert branch_name.startswith("agent/incident-lambda-env-")
    assert github.commits[0][0] == branch_name
    assert github.commits[0][1][0].file == "terraform/demo_lambda.tf"
    assert "REQUIRED_BUCKET" in github.branches[branch_name]["terraform/demo_lambda.tf"]
    assert "REQUIRED_BUKET" not in github.branches[branch_name]["terraform/demo_lambda.tf"]

    pr = github.created_prs[0]
    assert pr["head_branch"] == branch_name
    assert pr["base_branch"] == "main"
    assert "## Human Approval Required" in pr["body"]
    assert "must be reviewed by a human" in pr["body"]
    assert all(operation != "merge" for operation, _ in github.calls)


def test_retry_reuses_patched_branch_without_duplicate_commit() -> None:
    """A reused branch whose content already matches the patch receives no second commit."""
    event = _load_event()
    config = _mock_config()
    incident = build_incident_context(event, config, correlation_id="corr-retry")
    branch_name = build_branch_name(incident.incident_id)
    patched_files = _load_files()
    patched_files["terraform/demo_lambda.tf"] = patched_files[
        "terraform/demo_lambda.tf"
    ].replace("REQUIRED_BUKET", "REQUIRED_BUCKET", 1)
    logs = FakeLogsClient(_load_log_events())
    github = FakeGitHubClient(
        _load_files(),
        branches={branch_name: patched_files},
    )

    result = run_pipeline(
        event,
        **_run_kwargs(config=config, logs=logs, github=github),
    )

    assert result["status"] == "created"
    assert github.created_branches == []
    assert github.commits == []
    assert len(github.created_prs) == 1
    assert ("branch_exists", branch_name) in github.calls
    assert ("branch_content", "terraform/demo_lambda.tf") in github.calls


@pytest.mark.parametrize(
    ("failure_stage", "config_kind", "expected_exception"),
    [
        ("evidence", "mock", EvidenceCollectionError),
        ("model", "bedrock", ModelInvocationError),
        ("branch", "mock", GitHubClientError),
        ("commit", "mock", GitHubClientError),
        ("pull_request", "mock", GitHubClientError),
    ],
)
def test_injected_pipeline_failures_stop_without_later_side_effects(
    failure_stage: str,
    config_kind: str,
    expected_exception: type[Exception],
) -> None:
    """Injected failures stop the pipeline and never report a successful PR."""
    config = _bedrock_config() if config_kind == "bedrock" else _mock_config()
    events = [] if failure_stage == "evidence" else _load_log_events()
    logs = FakeLogsClient(events)
    github = FakeGitHubClient(_load_files(), fail_on=failure_stage)
    bedrock = (
        FakeBedrockClient(RuntimeError("fake model outage"))
        if config_kind == "bedrock"
        else None
    )

    with pytest.raises(expected_exception):
        run_pipeline(
            _load_event(),
            **_run_kwargs(
                config=config,
                logs=logs,
                github=github,
                bedrock=bedrock,
            ),
        )

    assert github.created_prs == []
    if failure_stage in {"evidence", "model"}:
        assert github.created_branches == []
        assert github.commits == []
    elif failure_stage == "branch":
        assert github.commits == []
    elif failure_stage == "commit":
        assert len(github.created_branches) == 1
        assert github.commits == []
    elif failure_stage == "pull_request":
        assert len(github.created_branches) == 1
        assert len(github.commits) == 1


def test_invalid_model_response_fails_before_branch_creation() -> None:
    """Strict schema rejection is fail-closed before any GitHub write."""
    logs = FakeLogsClient(_load_log_events())
    github = FakeGitHubClient(_load_files())

    with pytest.raises(ResponseValidationError):
        run_pipeline(
            _load_event(),
            **_run_kwargs(
                config=_mock_config(),
                logs=logs,
                github=github,
                mock_response=json.dumps({"unexpected": True}),
            ),
        )

    assert github.created_branches == []
    assert github.commits == []
    assert github.created_prs == []
