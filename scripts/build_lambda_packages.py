"""Build deterministic, source-only AWS Lambda ZIP artifacts.

This offline builder intentionally packages Python source files only. Unexpected
non-Python files fail closed so secrets, local data, fixtures, or build output are
never silently added to a deployment archive.
"""

from __future__ import annotations

import argparse
import ast
import os
from pathlib import Path
import tempfile
import zipfile


_EPOCH = (1980, 1, 1, 0, 0, 0)
_PACKAGE_SOURCES = {
    "demo_lambda": Path("lambda/demo"),
    "orchestrator_lambda": Path("lambda/orchestrator"),
}


def package_python_tree(source_dir: Path, target_path: Path, *, force: bool = False) -> Path:
    """Write a reproducible ZIP of a flat Python Lambda source tree.

    Existing targets are never replaced unless the caller explicitly passes
    ``force=True``. The source tree may contain `__pycache__`, which is ignored;
    every other included file must be `.py`.
    """
    source_dir = Path(source_dir)
    target_path = Path(target_path)
    if not source_dir.is_dir():
        raise FileNotFoundError(f"Lambda source directory does not exist: {source_dir}")
    if target_path.exists() and not force:
        raise FileExistsError(f"Refusing to overwrite existing artifact: {target_path}")

    sources: list[Path] = []
    unexpected: list[Path] = []
    for path in sorted(source_dir.rglob("*")):
        relative = path.relative_to(source_dir)
        if "__pycache__" in relative.parts:
            continue
        if path.is_symlink():
            unexpected.append(relative)
        elif path.is_file() and path.suffix == ".py":
            sources.append(path)
        elif path.is_file():
            unexpected.append(relative)

    if unexpected:
        display = ", ".join(str(path).replace("\\", "/") for path in unexpected[:5])
        raise ValueError(f"unexpected non-Python or linked source file(s): {display}")
    if not sources:
        raise ValueError(f"No Python files found in Lambda source directory: {source_dir}")
    for path in sources:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    target_path.parent.mkdir(parents=True, exist_ok=True)
    # Write a sibling temporary file and atomically publish only after ZIP close.
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{target_path.name}.", suffix=".tmp", dir=target_path.parent
    )
    os.close(fd)
    try:
        with zipfile.ZipFile(
            temporary_name, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as archive:
            for path in sources:
                relative = path.relative_to(source_dir).as_posix()
                info = zipfile.ZipInfo(relative, date_time=_EPOCH)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, path.read_bytes())

        if force:
            Path(temporary_name).replace(target_path)
        else:
            # Hard-link publication is atomic and fails if a concurrent writer
            # created the destination after the initial existence check.
            os.link(temporary_name, target_path)
            Path(temporary_name).unlink()
    finally:
        Path(temporary_name).unlink(missing_ok=True)
    return target_path


def build_all(repo_root: Path, output_dir: Path, *, force: bool = False) -> list[Path]:
    repo_root = Path(repo_root).resolve()
    output_dir = Path(output_dir)
    if not output_dir.is_absolute():
        output_dir = (repo_root / output_dir).resolve()
    return [
        package_python_tree(repo_root / source, output_dir / f"{name}.zip", force=force)
        for name, source in _PACKAGE_SOURCES.items()
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "terraform" / ".builds" / "phase-l",
        help="Output directory (default: terraform/.builds/phase-l)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Explicitly replace existing package files; inspect outputs first.",
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    for artifact in build_all(repo_root, args.output_dir, force=args.force):
        print(f"Built {artifact}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
