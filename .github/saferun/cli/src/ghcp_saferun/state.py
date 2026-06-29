from __future__ import annotations

import fnmatch
import hashlib
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from .config import SafeRunConfig


@dataclass(frozen=True)
class WorkspaceState:
    state_id: str
    branch: str
    base_commit: str
    tracked_diff_hash: str
    untracked_hash: str
    policy_hash: str

    def to_json(self) -> dict[str, str]:
        return asdict(self)


def compute_workspace_state(config: SafeRunConfig) -> WorkspaceState:
    branch = _git_output(config.repo_root, ["rev-parse", "--abbrev-ref", "HEAD"]) or "no-git"
    base_commit = _git_output(config.repo_root, ["rev-parse", "HEAD"]) or "no-git"
    tracked_diff = _tracked_diff(config.repo_root)
    if tracked_diff is None:
        tracked_diff = _directory_snapshot(config.repo_root, config.sync_exclude)
    tracked_diff_hash = _hash_text(tracked_diff)
    untracked_hash = _hash_text(_untracked_snapshot(config.repo_root, config.sync_exclude))
    policy_hash = _hash_bytes(config.path.read_bytes())

    state_material = "\n".join([branch, base_commit, tracked_diff_hash, untracked_hash, policy_hash])
    state_id = hashlib.sha256(state_material.encode("utf-8")).hexdigest()[:12]

    return WorkspaceState(
        state_id=state_id,
        branch=branch,
        base_commit=base_commit,
        tracked_diff_hash=tracked_diff_hash,
        untracked_hash=untracked_hash,
        policy_hash=policy_hash,
    )


def _git_output(repo_root: Path, args: list[str]) -> str | None:
    try:
        result = subprocess.run(["git", *args], cwd=repo_root, text=True, capture_output=True, check=True)
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip()


def _tracked_diff(repo_root: Path) -> str | None:
    try:
        unstaged = subprocess.run(["git", "diff", "--binary", "HEAD"], cwd=repo_root, text=True, capture_output=True, check=True).stdout
        staged = subprocess.run(["git", "diff", "--cached", "--binary", "HEAD"], cwd=repo_root, text=True, capture_output=True, check=True).stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None
    return staged + unstaged


def _untracked_snapshot(repo_root: Path, exclude_patterns: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=repo_root,
            text=True,
            capture_output=True,
            check=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return ""

    lines: list[str] = []
    for relative in sorted(filter(None, result.stdout.splitlines())):
        path = repo_root / relative
        if path.is_file() and not _is_excluded(relative, exclude_patterns):
            lines.append(f"{relative}\0{_hash_bytes(path.read_bytes())}")
    return "\n".join(lines)


def _directory_snapshot(repo_root: Path, exclude_patterns: list[str]) -> str:
    lines: list[str] = []
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(repo_root).as_posix()
        if _is_excluded(relative, exclude_patterns):
            continue
        lines.append(f"{relative}\0{_hash_bytes(path.read_bytes())}")
    return "\n".join(lines)


def _is_excluded(relative: str, exclude_patterns: list[str]) -> bool:
    normalized = relative[2:] if relative.startswith("./") else relative
    for pattern in exclude_patterns:
        clean = pattern.rstrip("/")
        if pattern.endswith("/") and (
            normalized == clean
            or normalized.startswith(clean + "/")
            or fnmatch.fnmatch(normalized, clean + "/*")
            or fnmatch.fnmatch(normalized, clean)
        ):
            return True
        if fnmatch.fnmatch(normalized, pattern) or fnmatch.fnmatch(Path(normalized).name, pattern):
            return True
    return False


def _hash_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _hash_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()
