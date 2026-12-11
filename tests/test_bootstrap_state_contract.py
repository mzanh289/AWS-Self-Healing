from __future__ import annotations

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_TERRAFORM = REPO_ROOT / "terraform"
BOOTSTRAP = APP_TERRAFORM / "bootstrap"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _required_version(path: Path) -> tuple[int, ...]:
    source = _read(path)
    match = re.search(r'required_version\s*=\s*">=\s*([0-9.]+)"', source)
    assert match is not None, f"Terraform minimum version not declared in {path}"
    return tuple(int(part) for part in match.group(1).split("."))


def test_application_and_bootstrap_roots_require_native_s3_lockfile_version() -> None:
    assert _required_version(APP_TERRAFORM / "versions.tf") >= (1, 10, 0)
    assert _required_version(BOOTSTRAP / "versions.tf") >= (1, 10, 0)


def test_bootstrap_rejects_s3_reserved_bucket_name_prefixes_and_suffixes() -> None:
    variables = _read(BOOTSTRAP / "variables.tf")
    bucket_block = re.search(
        r'variable\s+"state_bucket_name"\s*\{(?P<body>.*?)\n\}', variables, re.S
    )
    assert bucket_block is not None
    body = bucket_block.group("body")
    for reserved in ("xn--", "sthree-", "amzn-s3-demo-"):
        assert f'!startswith(var.state_bucket_name, "{reserved}")' in body
    for reserved in ("-s3alias", "--ol-s3", "--x-s3", "--table-s3"):
        assert f'!endswith(var.state_bucket_name, "{reserved}")' in body


def test_application_root_does_not_enable_remote_backend_before_approval() -> None:
    root_sources = "\n".join(
        path.read_text(encoding="utf-8") for path in APP_TERRAFORM.glob("*.tf")
    )
    assert not re.search(r'backend\s+"s3"', root_sources)


def test_bootstrap_root_stays_backendless_and_protected() -> None:
    sources = "\n".join(
        path.read_text(encoding="utf-8") for path in BOOTSTRAP.glob("*.tf")
    )
    assert not re.search(r'backend\s+"s3"', sources)
    assert "prevent_destroy = true" in sources
    assert "force_destroy = false" in sources
