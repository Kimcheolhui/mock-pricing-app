from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


DEFAULT_EXCLUDES = [
    ".git/",
    ".venv/",
    "node_modules/",
    "dist/",
    "build/",
    ".env",
    ".env.*",
    ".azure/",
    ".ssh/",
    "__pycache__/",
    "*.egg-info/",
    "*.pyc",
    ".github/saferun/runtime/",
]


class ConfigError(ValueError):
    """Raised when SafeRun configuration is invalid."""


@dataclass(frozen=True)
class SafeRunConfig:
    repo_root: Path
    path: Path
    raw: dict[str, Any]
    validate_commands: list[str]
    sync_exclude: list[str]

    @property
    def runtime_dir(self) -> Path:
        return self.repo_root / ".github" / "saferun" / "runtime"

    @property
    def evidence_dir(self) -> Path:
        return self.runtime_dir / "evidence"

    @property
    def reports_dir(self) -> Path:
        return self.runtime_dir / "reports"


def find_repo_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / ".github" / "saferun" / "sandbox-validation.yaml").exists():
            return candidate
    raise ConfigError("Could not find .github/saferun/sandbox-validation.yaml from current directory.")


def load_config(repo_root: Path | None = None) -> SafeRunConfig:
    root = (repo_root or find_repo_root()).resolve()
    path = root / ".github" / "saferun" / "sandbox-validation.yaml"
    if not path.exists():
        raise ConfigError(f"Missing SafeRun config: {path}")

    try:
        with path.open("r", encoding="utf-8") as handle:
            raw = yaml.safe_load(handle) or {}
    except yaml.YAMLError as error:
        raise ConfigError(f"Could not parse SafeRun config {path}: {error}") from error

    if not isinstance(raw, dict):
        raise ConfigError("SafeRun config must be a YAML mapping.")

    sandbox = raw.get("sandbox")
    if not isinstance(sandbox, dict):
        raise ConfigError("SafeRun config requires a 'sandbox' mapping.")

    commands = raw.get("commands")
    if not isinstance(commands, dict):
        raise ConfigError("SafeRun config requires a 'commands' mapping.")

    validate_commands = commands.get("validate")
    if not isinstance(validate_commands, list) or not all(isinstance(item, str) for item in validate_commands):
        raise ConfigError("SafeRun config requires commands.validate as a list of strings.")

    sync = raw.get("sync") or {}
    if not isinstance(sync, dict):
        raise ConfigError("SafeRun config 'sync' must be a mapping when present.")

    configured_excludes = sync.get("exclude") or []
    if not isinstance(configured_excludes, list) or not all(isinstance(item, str) for item in configured_excludes):
        raise ConfigError("SafeRun config sync.exclude must be a list of strings.")

    sync_exclude = list(dict.fromkeys([*DEFAULT_EXCLUDES, *configured_excludes]))

    return SafeRunConfig(
        repo_root=root,
        path=path,
        raw=raw,
        validate_commands=validate_commands,
        sync_exclude=sync_exclude,
    )
