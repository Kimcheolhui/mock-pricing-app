from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .config import SafeRunConfig
from .runner import ValidationResult
from .state import WorkspaceState


def write_evidence(config: SafeRunConfig, state: WorkspaceState, result: ValidationResult, runner_name: str) -> Path:
    config.evidence_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "stateId": state.state_id,
        "branch": state.branch,
        "baseCommit": state.base_commit,
        "trackedDiffHash": state.tracked_diff_hash,
        "untrackedHash": state.untracked_hash,
        "policyHash": state.policy_hash,
        "runner": runner_name,
        "result": {
            "status": result.status,
            "startedAt": result.started_at,
            "completedAt": result.completed_at,
        },
        "commands": [asdict(command) for command in result.commands],
        "agentAssessment": {
            "mode": "dynamic-output-review",
            "requiredBeforePr": True,
            "decision": "pass" if result.status == "passed" else "fail",
            "summary": _assessment_summary(result.status),
        },
    }
    path = config.evidence_dir / f"{state.state_id}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def get_status(config: SafeRunConfig, state: WorkspaceState) -> dict[str, Any]:
    path = config.evidence_dir / f"{state.state_id}.json"
    if not path.exists():
        return {"green": False, "stateId": state.state_id, "reasons": ["no evidence for current workspace state"]}

    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("policyHash") != state.policy_hash:
        return {"green": False, "stateId": state.state_id, "evidence": str(path), "reasons": ["policy hash mismatch"]}

    result_status = (payload.get("result") or {}).get("status")
    if result_status != "passed":
        return {"green": False, "stateId": state.state_id, "evidence": str(path), "reasons": [f"evidence result is {result_status}"]}

    return {"green": True, "stateId": state.state_id, "evidence": str(path), "reasons": []}


def _assessment_summary(status: str) -> str:
    if status == "passed":
        return "Sandbox commands completed successfully. The agent must inspect the dynamic output before opening a PR."
    return "One or more sandbox commands failed. The agent must inspect latest-failure.md before opening a PR."
