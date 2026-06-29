from __future__ import annotations

import subprocess
import sys

from .config import SafeRunConfig
from .evidence import get_status
from .state import WorkspaceState


def run_pr_gate(config: SafeRunConfig, state: WorkspaceState, gh_args: list[str]) -> int:
    status = get_status(config, state)
    if not status["green"]:
        print("Blocked: no green Copilot SafeRun evidence for current workspace state.", file=sys.stderr)
        print(f"State: {status['stateId']}", file=sys.stderr)
        for reason in status["reasons"]:
            print(f"Reason: {reason}", file=sys.stderr)
        print('Run: .github/saferun/bin/ghcp-saferun pre-pr --runner aca --command "<selected validation command>"', file=sys.stderr)
        return 2

    command = ["gh", "pr", *gh_args]
    return subprocess.run(command).returncode
