from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import SafeRunConfig
from .sync import build_workspace_archive


@dataclass(frozen=True)
class CommandResult:
    name: str
    command: str
    exit_code: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class ValidationResult:
    status: str
    started_at: str
    completed_at: str
    commands: list[CommandResult]


class RunnerError(RuntimeError):
    """Raised when a validation runner cannot start or complete setup."""


class LocalMockRunner:
    """Runs configured validation commands locally for Phase 2 control-flow tests."""

    name = "local"

    def run(self, repo_root: Path, commands: list[str]) -> ValidationResult:
        started_at = _now()
        results: list[CommandResult] = []
        status = "passed"
        env = os.environ.copy()
        env["SAFERUN_PYTHON"] = sys.executable

        for index, command in enumerate(commands, start=1):
            completed = subprocess.run(command, cwd=repo_root, shell=True, text=True, capture_output=True, env=env)
            result = CommandResult(
                name=f"validate-{index}",
                command=command,
                exit_code=completed.returncode,
                stdout=completed.stdout,
                stderr=completed.stderr,
            )
            results.append(result)
            if completed.returncode != 0:
                status = "failed"
                break

        return ValidationResult(status=status, started_at=started_at, completed_at=_now(), commands=results)


class AcaSandboxesRunner:
    """Runs validation commands inside a Standard ACA Sandbox using the Python SDK."""

    name = "aca"

    def __init__(self, config: SafeRunConfig) -> None:
        self.config = config

    def run(self, repo_root: Path, commands: list[str]) -> ValidationResult:
        try:
            from azure.containerapps.sandbox import SandboxGroupClient, endpoint_for_region
            from azure.identity import DefaultAzureCredential
        except ImportError as error:
            raise RunnerError(
                "ACA runner requires azure-containerapps-sandbox and azure-identity. "
                "Install them with: python -m pip install -e .github/saferun/cli[aca]"
            ) from error

        sandbox_config: dict[str, Any] = self.config.raw.get("sandbox", {})
        required_fields = ["region", "subscriptionId", "resourceGroup", "sandboxGroup"]
        missing = [field for field in required_fields if not sandbox_config.get(field)]
        if missing:
            joined = ", ".join(f"sandbox.{field}" for field in missing)
            raise RunnerError(f"ACA runner config is missing required fields: {joined}")

        client = SandboxGroupClient(
            endpoint_for_region(sandbox_config["region"]),
            DefaultAzureCredential(),
            subscription_id=sandbox_config["subscriptionId"],
            resource_group=sandbox_config["resourceGroup"],
            sandbox_group=sandbox_config["sandboxGroup"],
        )

        started_at = _now()
        results: list[CommandResult] = []
        status = "passed"
        sandbox = None
        sandbox_id = None

        try:
            created_sandbox = client.begin_create_sandbox(
                disk=sandbox_config.get("diskImage", "ubuntu"),
                labels={"purpose": "copilot-saferun"},
                auto_suspend_seconds=int(sandbox_config.get("autoSuspendSeconds", 300)),
            ).result()
            sandbox_id, sandbox = _sandbox_client_from_created(client, created_sandbox)
            archive_bytes, _manifest = build_workspace_archive(self.config)
            sandbox.write_file("/tmp/saferun-workspace.tar", archive_bytes, create_dirs=True)
            setup_result = sandbox.exec("rm -rf /workspace && mkdir -p /workspace && tar -xf /tmp/saferun-workspace.tar -C /workspace")
            setup_exit = _exit_code(setup_result)
            results.append(
                CommandResult(
                    name="setup-workspace",
                    command="upload workspace archive",
                    exit_code=setup_exit,
                    stdout=getattr(setup_result, "stdout", ""),
                    stderr=getattr(setup_result, "stderr", ""),
                )
            )
            if setup_exit != 0:
                status = "failed"
                return ValidationResult(status=status, started_at=started_at, completed_at=_now(), commands=results)

            for index, command in enumerate(commands, start=1):
                sandbox_command = f"SAFERUN_PYTHON=python3 {command}"
                completed = sandbox.exec(sandbox_command, working_directory="/workspace")
                exit_code = _exit_code(completed)
                results.append(
                    CommandResult(
                        name=f"validate-{index}",
                        command=command,
                        exit_code=exit_code,
                        stdout=getattr(completed, "stdout", ""),
                        stderr=getattr(completed, "stderr", ""),
                    )
                )
                if exit_code != 0:
                    status = "failed"
                    break
        finally:
            if sandbox is not None:
                _delete_sandbox(client, sandbox, sandbox_id)

        return ValidationResult(status=status, started_at=started_at, completed_at=_now(), commands=results)


def _exit_code(result: Any) -> int:
    value = getattr(result, "exit_code", None)
    if value is None:
        value = getattr(result, "exitCode", None)
    if value is None:
        value = getattr(result, "return_code", None)
    return int(value or 0)


def _sandbox_client_from_created(group_client: Any, created_sandbox: Any) -> tuple[str | None, Any]:
    if hasattr(created_sandbox, "exec") and hasattr(created_sandbox, "write_file"):
        sandbox_id = getattr(created_sandbox, "sandbox_id", None)
        if sandbox_id is None and hasattr(created_sandbox, "get"):
            sandbox_id = getattr(created_sandbox.get(), "id", None)
        return sandbox_id, created_sandbox

    sandbox_id = getattr(created_sandbox, "id", None)
    if sandbox_id:
        return sandbox_id, group_client.get_sandbox_client(sandbox_id)

    raise RunnerError("ACA runner could not resolve a sandbox client from the create result.")


def _delete_sandbox(group_client: Any, sandbox: Any, sandbox_id: str | None) -> None:
    if hasattr(sandbox, "begin_delete"):
        sandbox.begin_delete().result()
        return
    if sandbox_id:
        group_client.begin_delete_sandbox(sandbox_id).result()
        return
    raise RunnerError("ACA runner could not delete sandbox because no delete method or id is available.")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
