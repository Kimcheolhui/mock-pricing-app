from __future__ import annotations

import re
from pathlib import Path

from .config import SafeRunConfig
from .runner import CommandResult, ValidationResult
from .state import WorkspaceState


SECRET_PATTERNS = [
    re.compile(r"(?i)(authorization:\s*bearer\s+)[^\s]+"),
    re.compile(r"(?i)((api[_-]?key|token|secret|password)\s*=\s*)[^\s]+"),
]


def write_failure_report(config: SafeRunConfig, state: WorkspaceState, result: ValidationResult) -> Path:
    config.runtime_dir.mkdir(parents=True, exist_ok=True)
    failed = _first_failed(result)
    excerpt = _redact(((failed.stdout if failed else "") + "\n" + (failed.stderr if failed else "")).strip())
    if len(excerpt) > 4000:
        excerpt = excerpt[:4000] + "\n... truncated ..."

    content = "\n".join(
        [
            "# SafeRun Failure",
            "",
            "## Summary",
            "",
            f"- Result: {result.status}",
            f"- Failed command: `{failed.command if failed else 'unknown'}`",
            f"- State: `{state.state_id}`",
            "",
            "## Failure",
            "",
            "```text",
            excerpt or "No command output captured.",
            "```",
            "",
            "## Suggested Fix Direction",
            "",
            'Inspect the failed command output, fix the smallest related issue, and rerun `.github/saferun/bin/ghcp-saferun pre-pr --runner aca --command "<selected validation command>"`.',
            "",
        ]
    )
    path = config.runtime_dir / "latest-failure.md"
    path.write_text(content, encoding="utf-8")
    return path


def _first_failed(result: ValidationResult) -> CommandResult | None:
    for command in result.commands:
        if command.exit_code != 0:
            return command
    return result.commands[-1] if result.commands else None


def _redact(value: str) -> str:
    redacted = value
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub(r"\1[REDACTED]", redacted)
    return redacted
