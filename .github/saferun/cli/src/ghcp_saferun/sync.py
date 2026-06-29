from __future__ import annotations

import io
import tarfile
from pathlib import Path

from .config import SafeRunConfig
from .state import _is_excluded


def build_sync_manifest(config: SafeRunConfig) -> list[str]:
    files: list[str] = []
    for path in sorted(config.repo_root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(config.repo_root).as_posix()
        if not _is_excluded(relative, config.sync_exclude):
            files.append(relative)
    return files


def build_workspace_archive(config: SafeRunConfig) -> tuple[bytes, list[str]]:
    manifest = build_sync_manifest(config)
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for relative in manifest:
            path = config.repo_root / relative
            archive.add(path, arcname=relative, recursive=False)
    return buffer.getvalue(), manifest
