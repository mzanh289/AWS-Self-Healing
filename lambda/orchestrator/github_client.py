"""SSM token loader, GitHub REST API client (stdlib urllib), and PR formatting helpers."""

from __future__ import annotations

import base64
import json
import time
from typing import Any, Mapping, Sequence
import urllib.error
import urllib.parse
import urllib.request

from errors import GitHubClientError
from incident import IncidentContext
from patch_validation import ValidatedFilePatch
from redaction import redact_text
from response_validation import ValidatedModelResponse

_PLACEHOLDER_TOKEN_VALUE = "INITIALIZE_MANUALLY"
_RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({429, 500, 502, 503, 504})


def _default_ssm_client(region: str) -> Any:
    """Lazily create a boto3 SSM client when not injected."""
    import boto3
    from botocore.config import Config as BotoConfig

    return boto3.client(
        "ssm",
        region_name=region,
        config=BotoConfig(
            connect_timeout=5,
            read_timeout=10,
            retries={"max_attempts": 2},
        ),
    )


def load_github_token(
    parameter_name: str,
    ssm_client: Any = None,
    region: str = "us-east-1",
) -> str:
    """Load the GitHub token from SSM Parameter Store at runtime without exposing it."""
    if not isinstance(parameter_name, str) or not parameter_name.strip():
        raise GitHubClientError("GITHUB_TOKEN_PARAMETER_NAME must be non-empty")

    client = ssm_client if ssm_client is not None else _default_ssm_client(region)
    try:
        response = client.get_parameter(Name=parameter_name.strip(), WithDecryption=True)
    except Exception as exc:
        raise GitHubClientError(
            f"Failed to read GitHub token parameter {parameter_name!r} ({type(exc).__name__})"
        ) from exc

    parameter = response.get("Parameter") if isinstance(response, Mapping) else None
    raw_value = parameter.get("Value") if isinstance(parameter, Mapping) else None
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise GitHubClientError(
            f"GitHub token parameter {parameter_name!r} is missing or empty"
        )

    token = raw_value.strip()
    if token == _PLACEHOLDER_TOKEN_VALUE:
        raise GitHubClientError(
            f"GitHub token parameter {parameter_name!r} still contains placeholder value"
        )
    return token


def build_commit_payload(
    path: str,
    updated_content: str,
    blob_sha: str,
    branch_name: str,
    commit_message: str,
) -> dict[str, Any]:
    """Build the GitHub Contents API PUT payload with UTF-8 base64 content."""
    if not path.strip():
        raise GitHubClientError("Commit path must be non-empty")
    if not blob_sha.strip():
        raise GitHubClientError("Commit blob_sha must be non-empty")
    if not branch_name.strip():
        raise GitHubClientError("Commit branch_name must be non-empty")
    if not commit_message.strip():
        raise GitHubClientError("Commit message must be non-empty")

    encoded_content = base64.b64encode(updated_content.encode("utf-8")).decode("ascii")
    return {
        "message": commit_message,
        "content": encoded_content,
        "sha": blob_sha,
        "branch": branch_name,
    }


def build_pull_request_payload(
    title: str,
    head_branch: str,
    base_branch: str,
    body: str,
) -> dict[str, Any]:
    """Build the GitHub Pulls API POST payload."""
    if not title.strip() or not head_branch.strip() or not base_branch.strip():
        raise GitHubClientError("PR title, head_branch, and base_branch must be non-empty")
    return {
        "title": title,
        "head": head_branch,
        "base": base_branch,
        "body": body,
    }


def format_pr_body(
    incident: IncidentContext,
    response: ValidatedModelResponse,
    patches: Sequence[ValidatedFilePatch],
) -> str:
    """Format the Pull Request body with all 8 required sections and human-approval notice."""
    evidence_lines = "\n".join(
        f"- **{item.source}**: {item.detail}" for item in response.evidence
    )
    proposed_fix_lines = "\n".join(
        f"- `{change.file}`: {change.reason}\n"
        f"  ```diff\n"
        f"  - {change.old_text.strip()}\n"
        f"  + {change.new_text.strip()}\n"
        f"  ```"
        for change in response.proposed_changes
    )
    files_changed_lines = "\n".join(f"- `{patch.file}`" for patch in patches)
    test_plan_lines = "\n".join(f"- [ ] {step}" for step in response.test_plan)

    raw_body = (
        f"## Incident Summary\n\n"
        f"{response.incident_summary}\n\n"
        f"- **Incident ID**: `{incident.incident_id}`\n"
        f"- **Correlation ID**: `{incident.correlation_id}`\n"
        f"- **Alarm**: `{incident.alarm_name}` (`{incident.alarm_state}`)\n"
        f"- **Target Lambda**: `{incident.function_name}`\n"
        f"- **Changed At**: `{incident.state_changed_at}`\n\n"
        f"## Root Cause\n\n"
        f"{response.root_cause}\n\n"
        f"## Evidence\n\n"
        f"{evidence_lines}\n\n"
        f"## Proposed Fix\n\n"
        f"{proposed_fix_lines}\n\n"
        f"## Files Changed\n\n"
        f"{files_changed_lines}\n\n"
        f"## Test Plan\n\n"
        f"{test_plan_lines}\n\n"
        f"## Risk and Limitations\n\n"
        f"- **Risk Level**: `{response.risk_level}`\n"
        f"- Analysis is limited to allowlisted files and bounded CloudWatch log lines.\n"
        f"- No automated terraform apply, merge, or production deployment is performed.\n\n"
        f"## Human Approval Required\n\n"
        f"This Pull Request was generated by an automated remediation agent.\n"
        f"It must be reviewed by a human before merge or deployment.\n"
    )
    return redact_text(raw_body)


class GitHubClient:
    """Minimal GitHub REST API client supporting only read, branch, commit, and PR operations."""

    def __init__(
        self,
        owner: str,
        repository: str,
        token: str,
        *,
        base_branch: str = "main",
        api_base_url: str = "https://api.github.com",
        timeout_seconds: float = 10.0,
        max_retries: int = 2,
        http_opener: Any = None,
    ) -> None:
        if not owner.strip() or not repository.strip():
            raise GitHubClientError("GitHub owner and repository must be non-empty")
        if not isinstance(token, str) or not token.strip():
            raise GitHubClientError("GitHub token must be non-empty")

        self.owner = owner.strip()
        self.repository = repository.strip()
        self._token = token.strip()
        self.base_branch = base_branch.strip() or "main"
        self.api_base_url = api_base_url.strip().rstrip("/") or "https://api.github.com"
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._http_opener = http_opener if http_opener is not None else urllib.request.urlopen

    def __repr__(self) -> str:
        return (
            f"GitHubClient(owner={self.owner!r}, repository={self.repository!r}, "
            f"base_branch={self.base_branch!r}, token='[REDACTED]')"
        )

    def _safe_error_message(self, message: str) -> str:
        """Ensure token values never appear in exception messages."""
        sanitized = message.replace(self._token, "[REDACTED]")
        return redact_text(sanitized)

    def _request_json(
        self,
        method: str,
        api_path: str,
        *,
        payload: Mapping[str, Any] | None = None,
        query: Mapping[str, str] | None = None,
        allow_404: bool = False,
    ) -> tuple[int, Any]:
        """Execute an authenticated GitHub REST API call with bounded retries."""
        url = f"{self.api_base_url}{api_path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"

        data_bytes: bytes | None = None
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self._token}",
            "User-Agent": "aws-self-healing-agent-mvp",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if payload is not None:
            data_bytes = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        for attempt in range(self.max_retries + 1):
            request = urllib.request.Request(
                url=url,
                data=data_bytes,
                headers=headers,
                method=method,
            )
            try:
                with self._http_opener(request, timeout=self.timeout_seconds) as resp:
                    status = getattr(resp, "status", None)
                    if status is None and hasattr(resp, "getcode"):
                        status = resp.getcode()
                    status_code = int(status or 200)
                    raw_body = resp.read()
                    decoded = raw_body.decode("utf-8") if isinstance(raw_body, (bytes, bytearray)) else str(raw_body)
                    parsed = json.loads(decoded) if decoded.strip() else {}
                    return status_code, parsed
            except urllib.error.HTTPError as exc:
                status_code = int(exc.code)
                if allow_404 and status_code == 404:
                    return 404, None
                if status_code in _RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                    time.sleep(0.25 * (attempt + 1))
                    continue
                raise GitHubClientError(
                    self._safe_error_message(
                        f"GitHub API {method} {api_path} failed with HTTP {status_code}"
                    )
                ) from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if attempt < self.max_retries:
                    time.sleep(0.25 * (attempt + 1))
                    continue
                raise GitHubClientError(
                    self._safe_error_message(
                        f"GitHub API {method} {api_path} network failure ({type(exc).__name__})"
                    )
                ) from exc
            except json.JSONDecodeError as exc:
                raise GitHubClientError(
                    self._safe_error_message(
                        f"GitHub API {method} {api_path} returned invalid JSON"
                    )
                ) from exc

        raise GitHubClientError(
            self._safe_error_message(f"GitHub API {method} {api_path} failed after retries")
        )

    def get_file_content(self, path: str, ref: str | None = None) -> dict[str, str]:
        """Fetch a repository file via GitHub Contents API and decode its UTF-8 content."""
        quoted_path = urllib.parse.quote(path.lstrip("/"), safe="/")
        api_path = f"/repos/{self.owner}/{self.repository}/contents/{quoted_path}"
        query = {"ref": ref} if ref else None
        _, data = self._request_json("GET", api_path, query=query)

        if not isinstance(data, Mapping):
            raise GitHubClientError(f"Unexpected GitHub content response for {path!r}")
        encoded = data.get("content")
        sha = data.get("sha")
        if not isinstance(encoded, str) or not isinstance(sha, str) or not sha:
            raise GitHubClientError(f"Missing content or sha in GitHub response for {path!r}")

        try:
            decoded_bytes = base64.b64decode(encoded.encode("ascii"))
            decoded_text = decoded_bytes.decode("utf-8")
        except Exception as exc:
            raise GitHubClientError(f"Failed to decode GitHub file content for {path!r}") from exc

        return {
            "path": path,
            "content": decoded_text,
            "sha": sha,
        }

    def branch_exists(self, branch_name: str) -> bool:
        """Return True if the branch exists in the repository, False otherwise."""
        quoted_branch = urllib.parse.quote(branch_name, safe="/")
        api_path = f"/repos/{self.owner}/{self.repository}/git/ref/heads/{quoted_branch}"
        status, _ = self._request_json("GET", api_path, allow_404=True)
        return status != 404

    def find_open_pull_request(self, branch_name: str) -> dict[str, Any] | None:
        """Return an open Pull Request for head branch if one already exists."""
        api_path = f"/repos/{self.owner}/{self.repository}/pulls"
        query = {
            "state": "open",
            "head": f"{self.owner}:{branch_name}",
            "base": self.base_branch,
        }
        _, data = self._request_json("GET", api_path, query=query)
        if isinstance(data, list) and data:
            first = data[0]
            if isinstance(first, Mapping):
                return dict(first)
        return None

    def get_base_branch_sha(self, base_branch: str | None = None) -> str:
        """Resolve the current HEAD commit SHA of the base branch."""
        target_branch = base_branch or self.base_branch
        quoted_branch = urllib.parse.quote(target_branch, safe="/")
        api_path = f"/repos/{self.owner}/{self.repository}/git/ref/heads/{quoted_branch}"
        _, data = self._request_json("GET", api_path)
        obj = data.get("object") if isinstance(data, Mapping) else None
        sha = obj.get("sha") if isinstance(obj, Mapping) else None
        if not isinstance(sha, str) or not sha:
            raise GitHubClientError(
                f"Unable to resolve SHA for base branch {target_branch!r}"
            )
        return sha

    def create_branch(self, branch_name: str, base_sha: str | None = None) -> dict[str, Any]:
        """Create a new GitHub branch pointing at base_sha (or base_branch HEAD)."""
        resolved_sha = base_sha or self.get_base_branch_sha()
        api_path = f"/repos/{self.owner}/{self.repository}/git/refs"
        payload = {
            "ref": f"refs/heads/{branch_name}",
            "sha": resolved_sha,
        }
        _, data = self._request_json("POST", api_path, payload=payload)
        return dict(data) if isinstance(data, Mapping) else {}

    def commit_file_changes(
        self,
        branch_name: str,
        patches: Sequence[ValidatedFilePatch],
        commit_message: str,
    ) -> list[dict[str, Any]]:
        """Commit validated file updates to branch_name, resolving each file's current SHA."""
        results: list[dict[str, Any]] = []
        for patch in patches:
            current = self.get_file_content(patch.file, ref=branch_name)
            payload = build_commit_payload(
                patch.file,
                patch.updated_content,
                current["sha"],
                branch_name,
                commit_message,
            )
            quoted_path = urllib.parse.quote(patch.file.lstrip("/"), safe="/")
            api_path = f"/repos/{self.owner}/{self.repository}/contents/{quoted_path}"
            _, data = self._request_json("PUT", api_path, payload=payload)
            results.append(dict(data) if isinstance(data, Mapping) else {})
        return results

    def create_pull_request(
        self,
        title: str,
        head_branch: str,
        body: str,
        base_branch: str | None = None,
    ) -> dict[str, Any]:
        """Open a Pull Request for human review without auto-merging."""
        target_base = base_branch or self.base_branch
        payload = build_pull_request_payload(
            title=title,
            head_branch=head_branch,
            base_branch=target_base,
            body=body,
        )
        api_path = f"/repos/{self.owner}/{self.repository}/pulls"
        _, data = self._request_json("POST", api_path, payload=payload)
        return dict(data) if isinstance(data, Mapping) else {}
