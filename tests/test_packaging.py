from __future__ import annotations

from pathlib import Path
import sys
import time
import zipfile

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.build_lambda_packages import package_python_tree  # noqa: E402


def test_package_is_deterministic_and_excludes_bytecode(tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "__pycache__").mkdir(parents=True)
    (source / "handler.py").write_text("def handler(event, context): return {}\n", encoding="utf-8")
    (source / "__pycache__" / "handler.pyc").write_bytes(b"not runtime source")
    first = tmp_path / "one.zip"
    second = tmp_path / "two.zip"

    package_python_tree(source, first)
    time.sleep(0.01)
    package_python_tree(source, second)

    assert first.read_bytes() == second.read_bytes()
    with zipfile.ZipFile(first) as archive:
        assert archive.namelist() == ["handler.py"]
        assert archive.testzip() is None


def test_package_rejects_unexpected_non_python_source(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "handler.py").write_text("pass\n", encoding="utf-8")
    (source / ".env").write_text("DO NOT PACKAGE\n", encoding="utf-8")

    with pytest.raises(ValueError, match="unexpected non-Python"):
        package_python_tree(source, tmp_path / "package.zip")


def test_package_rejects_python_syntax_errors_before_publishing(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "handler.py").write_text("def broken(:\\n", encoding="utf-8")

    with pytest.raises(SyntaxError):
        package_python_tree(source, tmp_path / "package.zip")

    assert not (tmp_path / "package.zip").exists()


def test_package_refuses_to_overwrite_existing_artifact(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "handler.py").write_text("pass\n", encoding="utf-8")
    target = tmp_path / "package.zip"
    target.write_bytes(b"user artifact")

    with pytest.raises(FileExistsError):
        package_python_tree(source, target)

    assert target.read_bytes() == b"user artifact"
