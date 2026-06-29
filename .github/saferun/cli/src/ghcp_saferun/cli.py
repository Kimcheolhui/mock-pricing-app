from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import ConfigError, load_config
from .evidence import get_status, write_evidence
from .pr_gate import run_pr_gate
from .report import write_failure_report
from .runner import AcaSandboxesRunner, LocalMockRunner, RunnerError
from .state import compute_workspace_state


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ghcp-saferun")
    parser.add_argument("--repo-root", type=Path, default=None)
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="Run SafeRun validation for the current workspace state.")
    validate_parser.add_argument("--runner", choices=["local", "aca"], default="local")
    validate_parser.add_argument(
        "--command",
        action="append",
        dest="commands",
        help="Validation command selected by the agent. Repeat to run multiple commands instead of config defaults.",
    )

    status_parser = subparsers.add_parser("status", help="Check whether the current workspace state has green evidence.")
    status_parser.add_argument("--quiet", action="store_true")

    pre_pr_parser = subparsers.add_parser("pre-pr", help="Run the required agent-planned sandbox validation before PR creation.")
    pre_pr_parser.add_argument("--runner", choices=["local", "aca"], default="aca")
    pre_pr_parser.add_argument(
        "--command",
        action="append",
        dest="commands",
        help="Validation command selected by the agent. Repeat to run multiple commands instead of config defaults.",
    )

    pr_parser = subparsers.add_parser("pr-create", help="Run gh pr create only when SafeRun evidence is green.")
    pr_parser.add_argument("gh_args", nargs=argparse.REMAINDER)

    args = parser.parse_args(argv)

    try:
        config = load_config(args.repo_root)
        state = compute_workspace_state(config)
    except ConfigError as error:
        print(f"SafeRun config error: {error}", file=sys.stderr)
        return 2

    if args.command == "validate":
        return _validate(config, state, args.runner, args.commands)
    if args.command == "status":
        return _status(config, state, quiet=args.quiet)
    if args.command == "pre-pr":
        print("SafeRun pre-PR validation: running agent-selected commands before PR creation.")
        print("The agent must inspect the sandbox output and evidence before opening a PR.")
        return _validate(config, state, args.runner, args.commands)
    if args.command == "pr-create":
        gh_args = args.gh_args[1:] if args.gh_args[:1] == ["--"] else args.gh_args
        if not gh_args or gh_args[0].startswith("-"):
            gh_args = ["create", *gh_args]
        return run_pr_gate(config, state, gh_args)
    return 2


def _validate(config, state, runner_name: str, commands: list[str] | None = None) -> int:
    runner = AcaSandboxesRunner(config) if runner_name == "aca" else LocalMockRunner()
    selected_commands = commands or config.validate_commands
    try:
        result = runner.run(config.repo_root, selected_commands)
    except RunnerError as error:
        print(f"SafeRun runner error: {error}", file=sys.stderr)
        return 2
    evidence_path = write_evidence(config, state, result, runner.name)
    if result.status == "passed":
        failure_path = config.runtime_dir / "latest-failure.md"
        if failure_path.exists():
            failure_path.unlink()
        print("SafeRun validation passed.")
        print(f"State: {state.state_id}")
        print(f"Evidence: {evidence_path}")
        return 0

    report_path = write_failure_report(config, state, result)
    print("SafeRun validation failed.", file=sys.stderr)
    print(f"State: {state.state_id}", file=sys.stderr)
    print(f"Failure report: {report_path}", file=sys.stderr)
    return 1


def _status(config, state, quiet: bool) -> int:
    status = get_status(config, state)
    if quiet:
        return 0 if status["green"] else 1

    if status["green"]:
        print("SafeRun status: green")
        print(f"State: {status['stateId']}")
        print(f"Evidence: {status['evidence']}")
        return 0

    print("SafeRun status: stale")
    print(f"State: {status['stateId']}")
    for reason in status["reasons"]:
        print(f"Reason: {reason}")
    print('Run: .github/saferun/bin/ghcp-saferun pre-pr --runner aca --command "<selected validation command>"')
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
