"""Unit tests for GitHub payloads, SSM token loading, GitHubClient, and run_pipeline."""

from __future__ import annotations

import base64
import io
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR_DIR = REPO_ROOT / "lambda" / "orchestrator"
if str(ORCHESTRATOR_DIR) not in sys.path:
    sys.path.insert(0, str(ORCHESTRATOR_DIR))

from config import OrchestratorConfig  # noqa: E402
from errors import (  # noqa: E402
    ConfigurationError,
    EventValidationError,
    GitHubClientError,
)
import github_client as github_module  # noqa: E402
from github_client import (  # noqa: E402
    GitHubClient,
    build_commit_payload,
    build_pull_request_payload,
    format_pr_body,
    load_github_token,
)
from handler import run_pipeline  # noqa: E402
from incident import build_incident_context  # noqa: E402
from patch_validation import ValidatedFilePatch  # noqa: E402
from response_validation import parse_and_validate_response  # noqa: E402

FIXTURES_DIR = REPO_ROOT / "fixtures"


class FakeSSMClient:
    """Duck-typed SSM client for offline token loading tests (no boto3)."""

    def __init__(self, value: str | None = None, error: Exception | None = None) -> None:
        self._value = value
        self._error = error
        self.calls: list[dict[str, Any]] = []

    def get_parameter(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if self._error is not None:
            raise self._error
        return {"Parameter": {"Name": kwargs["Name"], "Value": self._value}}


class FakeHTTPResponse:
    """Minimal context-managed response returned by FakeHTTPOpener."""

    def __init__(self, status: int, body: Any) -> None:
        self.status = status
        raw = body if isinstance(body, (bytes, bytearray)) else json.dumps(body).encode("utf-8")
        self._raw = bytes(raw)

    def read(self) -> bytes:
        return self._raw

    def getcode(self) -> int:
        return self.status

    def __enter__(self) -> FakeHTTPResponse:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None


class FakeHTTPOpener:
    """Callable opener matching urllib.request.urlopen behavior."""

    def __init__(self, responder: Any) -> None:
        self._responder = responder
        self.requests: list[urllib.request.Request] = []

    def __call__(self, request: urllib.request.Request, timeout: float = 10.0) -> FakeHTTPResponse:
        self.requests.append(request)
        result = self._responder(request)
        if isinstance(result, Exception):
            raise result
        return result


class FakeLogsClient:
    """Duck-typed CloudWatch Logs client returning fixture log events."""

    def __init__(self, events: list[dict[str, Any]]) -> None:
        self._events = events
        self.calls: list[dict[str, Any]] = []

    def filter_log_events(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {"events": self._events}


class InMemoryGitHubClient:
    """Duck-typed GitHubClient tracking branches, commits, and PRs for run_pipeline."""

    def __init__(
        self,
        *,
        base_files: dict[str, str],
        existing_branches: dict[str, dict[str, str]] | None = None,
        open_prs: list[dict[str, Any]] | None = None,
    ) -> None:
        self.base_files = dict(base_files)
        self.existing_branches: dict[str, dict[str, str]] = (
            {} if existing_branches is None else {k: dict(v) for k, v in existing_branches.items()}
        )
        self.open_prs: list[dict[str, Any]] = [] if open_prs is None else list(open_prs)
        self.created_branches: list[str] = []
        self.commits: list[tuple[str, list[ValidatedFilePatch], str]] = []
        self.created_prs: list[dict[str, str]] = []

    def get_file_content(self, path: str, ref: str | None = None) -> dict[str, str]:
        if ref and ref in self.existing_branches and path in self.existing_branches[ref]:
            return {
                "path": path,
                "content": self.existing_branches[ref][path],
                "sha": f"sha-{ref}-{path}",
            }
        return {
            "path": path,
            "content": self.base_files[path],
            "sha": f"sha-main-{path}",
        }

    def branch_exists(self, branch_name: str) -> bool:
        return branch_name in self.existing_branches

    def verify_branch_provenance(self, branch_name: str, expected_paths: list[str]) -> bool:
        return branch_name in self.existing_branches

    def find_open_pull_request(self, branch_name: str) -> dict[str, Any] | None:
        for pr in self.open_prs:
            if pr.get("head_branch") == branch_name:
                return pr
        return None

    def get_base_branch_sha(self) -> str:
        return "base-sha-0001"

    def create_branch(self, branch_name: str) -> dict[str, Any]:
        self.created_branches.append(branch_name)
        self.existing_branches[branch_name] = dict(self.base_files)
        return {"ref": f"refs/heads/{branch_name}"}

    def commit_file_changes(
        self,
        branch_name: str,
        patches: list[ValidatedFilePatch],
        commit_message: str,
    ) -> list[dict[str, Any]]:
        self.commits.append((branch_name, list(patches), commit_message))
        for patch in patches:
            self.existing_branches.setdefault(branch_name, dict(self.base_files))[
                patch.file
            ] = patch.updated_content
        return [{"commit": {"sha": "commit-sha-1"}}]

    def create_pull_request(
        self,
        title: str,
        head_branch: str,
        body: str,
        base_branch: str | None = None,
    ) -> dict[str, Any]:
        pr = {
            "number": len(self.open_prs) + 1,
            "html_url": f"https://github.com/example/repo/pull/{len(self.open_prs) + 1}",
            "title": title,
            "head_branch": head_branch,
            "base_branch": base_branch or "main",
            "body": body,
        }
        self.open_prs.append(pr)
        self.created_prs.append(pr)
        return pr


def _http_error(url: str, code: int, body: dict[str, Any]) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url=url,
        code=code,
        msg=f"HTTP {code}",
        hdrs=None,
        fp=io.BytesIO(json.dumps(body).encode("utf-8")),
    )


def test_format_pr_body_contains_all_required_sections_and_redacts_secrets() -> None:
    """PR body has all 8 headings, human-review notice, and zero leaked secrets."""
    alarm_event = json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))
    config = OrchestratorConfig.from_env({"MODEL_MODE": "mock"})
    incident = build_incident_context(alarm_event, config, correlation_id="corr-pr-1")

    valid_dict = json.loads(
        (FIXTURES_DIR / "model_response_valid.json").read_text(encoding="utf-8")
    )
    valid_dict["incident_summary"] += " token=ghp_1234567890abcdef1234567890abcdef1234"
    response = parse_and_validate_response(valid_dict)

    broken_tf = (FIXTURES_DIR / "broken_lambda.tf").read_text(encoding="utf-8")
    patches = [
        ValidatedFilePatch(
            file="terraform/demo_lambda.tf",
            original_content=broken_tf,
            updated_content=broken_tf.replace("REQUIRED_BUKET", "REQUIRED_BUCKET", 1),
            reason="Align env var name with handler",
        )
    ]

    body = format_pr_body(incident, response, patches)

    required_headings = [
        "## Incident Summary",
        "## Root Cause",
        "## Evidence",
        "## Proposed Fix",
        "## Files Changed",
        "## Test Plan",
        "## Risk and Limitations",
        "## Human Approval Required",
    ]
    for heading in required_headings:
        assert heading in body

    assert "reviewed by a human" in body.lower()
    assert "ghp_1234567890abcdef1234567890abcdef1234" not in body


def test_pr_body_enforces_utf8_byte_limit(monkeypatch):
    event = json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))
    incident = build_incident_context(event, OrchestratorConfig.from_env({"MODEL_MODE": "mock"}))
    payload = json.loads((FIXTURES_DIR / "model_response_valid.json").read_text(encoding="utf-8"))
    response = parse_and_validate_response(payload)
    monkeypatch.setattr(github_module, "MAX_PR_BODY_BYTES", 100)

    with pytest.raises(GitHubClientError, match="byte limit"):
        format_pr_body(incident, response, [])


def test_pr_body_renders_model_text_inertly() -> None:
    event = json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))
    incident = build_incident_context(
        event, OrchestratorConfig.from_env({"MODEL_MODE": "mock"}), correlation_id="corr-safe"
    )
    payload = json.loads((FIXTURES_DIR / "model_response_valid.json").read_text(encoding="utf-8"))
    payload["incident_summary"] = "Click [here](https://evil.example) @everyone\n## Fake section <img src=x>"
    payload["root_cause"] = "`code` **bold**"
    payload["evidence"][0]["detail"] = "[phish](https://evil.example)"
    response = parse_and_validate_response(payload)
    body = format_pr_body(incident, response, [])
    assert "[here](https://evil.example)" not in body
    assert r"\@everyone" in body
    assert "<img" not in body
    assert "## Fake section" not in body
    assert "Click \\[here\\]\\(https://evil\\.example\\)" in body
    assert "## Human Approval Required" in body


def test_build_commit_and_pull_request_payloads() -> None:
    """Commit payload encodes UTF-8 content as base64 ASCII and PR payload sets branches."""
    content = 'REQUIRED_BUCKET = "self-healing-demo" # utf8: tiếng Việt\n'
    commit_payload = build_commit_payload(
        path="terraform/demo_lambda.tf",
        updated_content=content,
        blob_sha="blob-sha-123",
        branch_name="agent/incident-lambda-env-abc",
        commit_message="fix: align Lambda environment variable",
    )

    assert commit_payload["message"] == "fix: align Lambda environment variable"
    assert commit_payload["sha"] == "blob-sha-123"
    assert commit_payload["branch"] == "agent/incident-lambda-env-abc"
    assert base64.b64decode(commit_payload["content"]).decode("utf-8") == content

    pr_payload = build_pull_request_payload(
        title="fix: align REQUIRED_BUCKET",
        head_branch="agent/incident-lambda-env-abc",
        base_branch="main",
        body="## Human Approval Required",
    )
    assert pr_payload["title"] == "fix: align REQUIRED_BUCKET"
    assert pr_payload["head"] == "agent/incident-lambda-env-abc"
    assert pr_payload["base"] == "main"
    assert pr_payload["body"] == "## Human Approval Required"


def test_load_github_token_reads_ssm_and_rejects_placeholder_without_leak() -> None:
    """load_github_token rejects INITIALIZE_MANUALLY, empty values, and SSM errors."""
    ssm = FakeSSMClient(value="ghp_test_token_value_1234567890abcdef")
    token = load_github_token("/aws-self-healing-agent/github-token", ssm_client=ssm)
    assert token == "ghp_test_token_value_1234567890abcdef"
    assert ssm.calls[0]["WithDecryption"] is True

    for bad_value in ("INITIALIZE_MANUALLY", "", "   "):
        bad_ssm = FakeSSMClient(value=bad_value)
        with pytest.raises((GitHubClientError, ConfigurationError)):
            load_github_token("/aws-self-healing-agent/github-token", ssm_client=bad_ssm)

    err_ssm = FakeSSMClient(error=RuntimeError("AccessDenied ghp_secret_in_err_12345678"))
    with pytest.raises((GitHubClientError, ConfigurationError)) as exc_info:
        load_github_token("/aws-self-healing-agent/github-token", ssm_client=err_ssm)
    assert "ghp_secret_in_err_12345678" not in str(exc_info.value)


def test_create_branch_reconciles_concurrent_branch_creation_conflict() -> None:
    branch = "agent/incident-lambda-env-test"

    def responder(req: urllib.request.Request) -> Any:
        if req.get_method() == "POST":
            return _http_error(req.full_url, 422, {"message": "Reference already exists"})
        if req.get_method() == "GET" and "/git/ref/heads/main" in req.full_url:
            return FakeHTTPResponse(200, {"object": {"sha": "main-sha"}})
        if req.get_method() == "GET" and "/git/ref/heads/" in req.full_url:
            return FakeHTTPResponse(200, {"ref": f"refs/heads/{branch}"})
        return _http_error(req.full_url, 404, {"message": "unexpected"})

    opener = FakeHTTPOpener(responder)
    client = GitHubClient("owner", "repo", "token", http_opener=opener)

    result = client.create_branch(branch)

    assert result["ref"] == f"refs/heads/{branch}"
    assert len(opener.requests) == 3  # base SHA, failed create, then existence check


@pytest.mark.parametrize(("status", "expected"), [("ahead", True), ("identical", True), ("diverged", False), ("behind", False)])
def test_branch_provenance_requires_branch_comparable_to_configured_base(status: str, expected: bool) -> None:
    branch = "agent/incident-lambda-env-test"
    opener = FakeHTTPOpener(lambda req: FakeHTTPResponse(200, {
        "status": status,
        "total_commits": 1,
        "files": [{"filename": "terraform/demo_lambda.tf"}],
    }))
    client = GitHubClient("owner", "repo", "token", base_branch="main", http_opener=opener)
    assert client.verify_branch_provenance(branch, ["terraform/demo_lambda.tf"]) is expected
    assert "/compare/main...agent%2Fincident-lambda-env-test" in opener.requests[0].full_url


def test_branch_provenance_rejects_unexpected_changed_paths() -> None:
    opener = FakeHTTPOpener(lambda req: FakeHTTPResponse(200, {
        "status": "ahead", "total_commits": 1,
        "files": [{"filename": "terraform/iam.tf"}],
    }))
    client = GitHubClient("owner", "repo", "token", http_opener=opener)
    assert not client.verify_branch_provenance(
        "agent/incident-lambda-env-test", ["terraform/demo_lambda.tf"]
    )


@pytest.mark.parametrize(
    "mutate,expected",
    [
        ({}, True),
        ({"head_ref": "other"}, False),
        ({"head_sha": ""}, False),
        ({"head_repo": "other/repo"}, False),
        ({"base_ref": "release"}, False),
        ({"base_repo": "other/repo"}, False),
        ({"state": "missing"}, False),
    ],
)
def test_pull_request_identity_requires_repository_branch_base_and_sha(mutate, expected):
    client = GitHubClient("owner", "repo", "token", base_branch="main")
    values = {
        "head_ref": "agent/incident-123",
        "head_sha": "abc123",
        "head_repo": "owner/repo",
        "base_ref": "main",
        "base_repo": "owner/repo",
    }
    values.update(mutate)
    pull = {
        "state": values.get("state", "open"),
        "head": {"ref": values["head_ref"], "sha": values["head_sha"], "repo": {"full_name": values["head_repo"]}},
        "base": {"ref": values["base_ref"], "repo": {"full_name": values["base_repo"]}},
    }

    assert client.verify_pull_request_identity(pull, "agent/incident-123", "main") is expected


@pytest.mark.parametrize(
    "remote_sha,expected",
    [("same-sha", True), ("newer-sha", False), (None, False)],
)
def test_pull_request_head_must_match_current_branch_ref(remote_sha, expected):
    branch = "agent/incident-lambda-env-test"

    def responder(req):
        if req.get_method() == "GET" and "/git/ref/heads/" in req.full_url:
            if remote_sha is None:
                return _http_error(req.full_url, 404, {"message": "Not Found"})
            return FakeHTTPResponse(200, {"object": {"sha": remote_sha}})
        return _http_error(req.full_url, 404, {"message": "unexpected"})

    client = GitHubClient("owner", "repo", "token", http_opener=FakeHTTPOpener(responder))
    pull = {"head": {"sha": "same-sha"}}

    assert client.verify_pull_request_head_current(pull, branch) is expected


def test_github_write_operations_call_ownership_guard_after_preflight_reads():
    order = []

    def responder(req):
        order.append(req.get_method())
        if req.get_method() == "GET":
            return FakeHTTPResponse(200, {"object": {"sha": "base-sha"}})
        return FakeHTTPResponse(201, {"number": 1})

    client = GitHubClient("owner", "repo", "token", http_opener=FakeHTTPOpener(responder))
    guard = lambda: order.append("GUARD")

    client.create_branch("agent/incident-test", before_write=guard)
    assert order == ["GET", "GUARD", "POST"]
    order.clear()
    client.create_pull_request("title", "agent/incident-test", "body", before_write=guard)
    assert order == ["GUARD", "POST"]


def test_create_pull_request_reconciles_duplicate_creation_conflict() -> None:
    branch = "agent/incident-lambda-env-test"

    def responder(req: urllib.request.Request) -> Any:
        if req.get_method() == "POST":
            return _http_error(req.full_url, 422, {"message": "Validation Failed"})
        if req.get_method() == "GET" and "/pulls?" in req.full_url:
            return FakeHTTPResponse(200, [{"number": 17, "head": {"ref": branch}}])
        return _http_error(req.full_url, 404, {"message": "unexpected"})

    opener = FakeHTTPOpener(responder)
    client = GitHubClient("owner", "repo", "token", http_opener=opener)

    result = client.create_pull_request("title", branch, "body")

    assert result["number"] == 17
    assert len(opener.requests) == 2


def test_non_idempotent_post_is_not_retried_after_server_error() -> None:
    opener = FakeHTTPOpener(lambda req: _http_error(req.full_url, 503, {"message": "unavailable"}))
    client = GitHubClient("owner", "repo", "token", http_opener=opener, max_retries=2)

    with pytest.raises(GitHubClientError):
        client.create_pull_request("title", "branch", "body")

    assert len(opener.requests) == 1


def test_github_client_operations_retries_no_token_leak_and_no_merge_methods() -> None:
    """GitHubClient uses fake HTTP opener, retries 500s, never retries 404, and has no merge/deploy."""
    secret_token = "ghp_super_secret_test_token_9876543210"
    encoded_tf = base64.b64encode(b'REQUIRED_BUKET = "self-healing-demo"\n').decode("ascii")
    attempts: dict[str, int] = {"get": 0}

    def responder(req: urllib.request.Request) -> Any:
        url = req.full_url
        method = req.get_method()
        if method == "GET" and "/contents/terraform/demo_lambda.tf" in url:
            attempts["get"] += 1
            if attempts["get"] == 1:
                return _http_error(url, 500, {"message": "temporary 500"})
            return FakeHTTPResponse(
                200,
                {
                    "path": "terraform/demo_lambda.tf",
                    "content": encoded_tf,
                    "sha": "file-sha-1",
                },
            )
        if method == "GET" and "/git/ref/heads/missing-branch" in url:
            return _http_error(url, 404, {"message": "Not Found"})
        if method == "GET" and "/git/ref/heads/main" in url:
            return FakeHTTPResponse(200, {"object": {"sha": "main-sha-abc"}})
        if method == "GET" and "/pulls?" in url:
            return FakeHTTPResponse(200, [])
        if method == "POST" and url.endswith("/git/refs"):
            return FakeHTTPResponse(201, {"ref": "refs/heads/agent/test"})
        if method == "PUT" and "/contents/terraform/demo_lambda.tf" in url:
            return FakeHTTPResponse(200, {"commit": {"sha": "commit-sha-1"}})
        if method == "POST" and url.endswith("/pulls"):
            return FakeHTTPResponse(
                201,
                {"number": 7, "html_url": "https://github.com/o/r/pull/7"},
            )
        return _http_error(url, 404, {"message": "unexpected"})

    opener = FakeHTTPOpener(responder)
    client = GitHubClient(
        owner="example-owner",
        repository="example-repo",
        base_branch="main",
        token=secret_token,
        http_opener=opener,
    )

    assert secret_token not in repr(client)
    for attr in dir(client):
        assert "merge" not in attr.lower()
        assert "deploy" not in attr.lower()

    file_data = client.get_file_content("terraform/demo_lambda.tf", ref="main")
    assert file_data["content"] == 'REQUIRED_BUKET = "self-healing-demo"\n'
    assert file_data["sha"] == "file-sha-1"
    assert attempts["get"] == 2

    assert client.branch_exists("missing-branch") is False
    # 404 must not be retried multiple times
    not_found_calls = [r for r in opener.requests if "missing-branch" in r.full_url]
    assert len(not_found_calls) == 1

    assert client.find_open_pull_request("agent/test") is None
    client.create_branch("agent/test")

    patch = ValidatedFilePatch(
        file="terraform/demo_lambda.tf",
        original_content='REQUIRED_BUKET = "self-healing-demo"\n',
        updated_content='REQUIRED_BUCKET = "self-healing-demo"\n',
        reason="Fix typo",
    )
    client.commit_file_changes("agent/test", [patch], "fix: align env var")
    pr = client.create_pull_request("fix: align env var", "agent/test", "PR body")
    assert pr["html_url"] == "https://github.com/o/r/pull/7"

    # 401 failure must not leak token in exception message
    auth_fail_client = GitHubClient(
        owner="example-owner",
        repository="example-repo",
        base_branch="main",
        token=secret_token,
        http_opener=FakeHTTPOpener(lambda req: _http_error(req.full_url, 401, {"message": "Bad credentials"})),
    )
    with pytest.raises(GitHubClientError) as exc_info:
        auth_fail_client.get_base_branch_sha()
    assert secret_token not in str(exc_info.value)


def test_run_pipeline_happy_path_and_idempotency() -> None:
    """Full offline run_pipeline creates PR once, skips duplicates, and reuses partial branches."""
    alarm_event = json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))
    raw_log_lines = (FIXTURES_DIR / "demo_error.log").read_text(encoding="utf-8").splitlines()
    log_events = [
        {"timestamp": 1765024490000 + i, "message": line}
        for i, line in enumerate(raw_log_lines)
        if line.strip()
    ]
    broken_tf = (FIXTURES_DIR / "broken_lambda.tf").read_text(encoding="utf-8")
    broken_py = (FIXTURES_DIR / "broken_lambda.py").read_text(encoding="utf-8")

    config = OrchestratorConfig.from_env(
        {
            "MODEL_MODE": "mock",
            "GITHUB_OWNER": "example-owner",
            "GITHUB_REPOSITORY": "example-repo",
            "GITHUB_BASE_BRANCH": "main",
            "ALLOWED_FILES": "lambda/demo/handler.py,terraform/demo_lambda.tf",
        }
    )

    gh = InMemoryGitHubClient(
        base_files={
            "lambda/demo/handler.py": broken_py,
            "terraform/demo_lambda.tf": broken_tf,
        }
    )
    logs_client = FakeLogsClient(log_events)

    # 1. Happy path creates branch, commit, and PR
    result = run_pipeline(
        alarm_event,
        config=config,
        logs_client=logs_client,
        github_client=gh,
    )
    assert len(gh.created_branches) == 1
    assert len(gh.commits) == 1
    assert len(gh.created_prs) == 1
    branch_name = gh.created_branches[0]
    assert branch_name.startswith("agent/incident-lambda-env-")
    assert "REQUIRED_BUCKET" in gh.existing_branches[branch_name]["terraform/demo_lambda.tf"]
    assert "REQUIRED_BUKET" not in gh.existing_branches[branch_name]["terraform/demo_lambda.tf"]
    assert result["branch_name"] == branch_name
    assert result["pull_request_url"] == gh.created_prs[0]["html_url"]

    # 2. Duplicate EventBridge delivery with existing open PR returns duplicate without re-creating
    dup_result = run_pipeline(
        alarm_event,
        config=config,
        logs_client=logs_client,
        github_client=gh,
    )
    assert dup_result["status"] == "duplicate"
    assert len(gh.created_branches) == 1
    assert len(gh.commits) == 1
    assert len(gh.created_prs) == 1

    # 3. Partial-retry recovery: branch exists with unpatched file, no open PR yet
    partial_gh = InMemoryGitHubClient(
        base_files={
            "lambda/demo/handler.py": broken_py,
            "terraform/demo_lambda.tf": broken_tf,
        },
        existing_branches={
            branch_name: {
                "lambda/demo/handler.py": broken_py,
                "terraform/demo_lambda.tf": broken_tf,
            }
        },
        open_prs=[],
    )
    retry_result = run_pipeline(
        alarm_event,
        config=config,
        logs_client=logs_client,
        github_client=partial_gh,
    )
    assert len(partial_gh.created_branches) == 0
    assert len(partial_gh.commits) == 1
    assert len(partial_gh.created_prs) == 1
    assert retry_result["branch_name"] == branch_name


def test_run_pipeline_invalid_event_stops_before_aws_or_github_calls() -> None:
    """Invalid alarm event must not invoke Logs, SSM, Bedrock, or GitHub."""
    bad_event = json.loads((FIXTURES_DIR / "alarm_event.json").read_text(encoding="utf-8"))
    bad_event["detail"]["state"]["value"] = "OK"

    config = OrchestratorConfig.from_env(
        {
            "MODEL_MODE": "mock",
            "GITHUB_OWNER": "example-owner",
            "GITHUB_REPOSITORY": "example-repo",
        }
    )
    logs_client = FakeLogsClient(events=[])
    ssm_client = FakeSSMClient(value="ghp_unused")
    gh_client = InMemoryGitHubClient(base_files={})

    with pytest.raises(EventValidationError):
        run_pipeline(
            bad_event,
            config=config,
            logs_client=logs_client,
            ssm_client=ssm_client,
            github_client=gh_client,
        )

    assert len(logs_client.calls) == 0
    assert len(ssm_client.calls) == 0
    assert len(gh_client.created_branches) == 0
    assert len(gh_client.created_prs) == 0
