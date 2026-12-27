#!/usr/bin/env python3
"""Build a reproducible source-and-demo release archive for Radix Lab."""

from __future__ import annotations

import argparse
import calendar
import hashlib
import os
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import __version__  # noqa: E402

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "dist",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}
EXCLUDED_NAMES = {".DS_Store", "Thumbs.db", "debug.log"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".tmp"}
DEFAULT_TIMESTAMP = (2026, 12, 27, 0, 0, 0)


def _source_epoch() -> int:
    raw = os.environ.get("SOURCE_DATE_EPOCH", "").strip()
    if raw.isdigit():
        return int(raw)
    return calendar.timegm((*DEFAULT_TIMESTAMP, 0, 0, 0))


def _files_to_package(root: Path, destination: Path) -> list[Path]:
    selected: list[Path] = []
    resolved_destination = destination.resolve()
    for current, directories, names in os.walk(root):
        current_path = Path(current)
        directories[:] = sorted(
            name
            for name in directories
            if name not in EXCLUDED_DIRS and not name.startswith(".tmp-")
        )
        for name in sorted(names):
            candidate = current_path / name
            if name in EXCLUDED_NAMES or candidate.suffix.lower() in EXCLUDED_SUFFIXES:
                continue
            if candidate.resolve() == resolved_destination:
                continue
            selected.append(candidate)
    return selected


def build_release(output: str | Path | None = None, root: str | Path | None = None) -> dict[str, object]:
    """Create the archive and a sibling ``.sha256`` checksum file."""

    project_root = Path(root or ROOT).resolve()
    version = __version__
    top_name = f"radix-lab-v{version}"
    destination = (
        Path(output).resolve()
        if output is not None
        else project_root / "dist" / f"{top_name}.zip"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    files = _files_to_package(project_root, destination)
    if not files:
        raise RuntimeError("没有找到可打包的项目文件。")

    epoch = _source_epoch()
    date_time = tuple(time.gmtime(epoch)[:6])
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            relative = path.relative_to(project_root).as_posix()
            data = path.read_bytes()
            info = zipfile.ZipInfo(f"{top_name}/{relative}", date_time=date_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100644 & 0xFFFF) << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    checksum_path = destination.with_name(destination.name + ".sha256")
    checksum_path.write_text(f"{digest}  {destination.name}\n", encoding="utf-8", newline="\n")
    return {
        "archive": destination,
        "checksum_file": checksum_path,
        "sha256": digest,
        "files": len(files),
        "bytes": destination.stat().st_size,
        "top_name": top_name,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="打包 Radix Lab 发布归档并生成 SHA-256 校验文件")
    parser.add_argument("-o", "--output", help="输出 zip 路径（默认 dist/radix-lab-v2.0.0.zip）")
    args = parser.parse_args(argv)
    info = build_release(args.output)
    print(
        f"RELEASE_OK archive={info['archive']} files={info['files']} "
        f"bytes={info['bytes']} sha256={info['sha256']}"
    )
    print(f"CHECKSUM_FILE {info['checksum_file']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
