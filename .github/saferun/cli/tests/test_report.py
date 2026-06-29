from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ghcp_saferun.config import load_config
from ghcp_saferun.report import write_failure_report
from ghcp_saferun.runner import CommandResult, ValidationResult
from ghcp_saferun.state import compute_workspace_state


class ReportTests(unittest.TestCase):
    def test_failure_report_redacts_secret_like_values(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_dir = root / ".github" / "saferun"
            config_dir.mkdir(parents=True)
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
                status="failed",
                started_at="2026-06-29T00:00:00+00:00",
                completed_at="2026-06-29T00:00:01+00:00",
                commands=[CommandResult("validate-1", "bad", 1, "token=abc123\n", "")],
            )

            path = write_failure_report(config, state, result)
            content = path.read_text(encoding="utf-8")

            self.assertIn("token=[REDACTED]", content)
            self.assertNotIn("abc123", content)


if __name__ == "__main__":
    unittest.main()
