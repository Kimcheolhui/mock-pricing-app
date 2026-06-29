from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ghcp_saferun.config import load_config
from ghcp_saferun.evidence import get_status, write_evidence
from ghcp_saferun.runner import CommandResult, ValidationResult
from ghcp_saferun.state import compute_workspace_state


class EvidenceTests(unittest.TestCase):
    def test_passed_evidence_marks_state_green(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_dir = root / ".github" / "saferun"
            config_dir.mkdir(parents=True)
            (config_dir / "runtime" / "evidence").mkdir(parents=True)
            (config_dir / "sandbox-validation.yaml").write_text(
                """
version: 1
sandbox:
  provider: azure-container-apps-sandboxes
commands:
  validate:
    - echo ok
""".strip(),
                encoding="utf-8",
            )
            config = load_config(root)
            state = compute_workspace_state(config)
            result = ValidationResult(
                status="passed",
                started_at="2026-06-29T00:00:00+00:00",
                completed_at="2026-06-29T00:00:01+00:00",
                commands=[CommandResult("validate-1", "echo ok", 0, "ok\n", "")],
            )

            write_evidence(config, state, result, "local")
            status = get_status(config, state)

            self.assertTrue(status["green"])


if __name__ == "__main__":
    unittest.main()
