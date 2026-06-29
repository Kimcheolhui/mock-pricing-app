from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from ghcp_saferun.cli import main
from ghcp_saferun.config import load_config
from ghcp_saferun.evidence import write_evidence
from ghcp_saferun.runner import CommandResult, ValidationResult
from ghcp_saferun.state import compute_workspace_state


class CliTests(unittest.TestCase):
    def test_pr_create_forwards_create_once(self) -> None:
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
            fake_bin = root / "bin"
            fake_bin.mkdir()
            output_path = root / "gh-args.txt"
            gh_path = fake_bin / "gh"
            gh_path.write_text(
                "#!/usr/bin/env sh\n"
                "printf '%s\\n' \"$@\" > \"$GH_ARGS_OUT\"\n",
                encoding="utf-8",
            )
            gh_path.chmod(0o755)

            config = load_config(root)
            state = compute_workspace_state(config)
            write_evidence(
                config,
                state,
                ValidationResult(
                    status="passed",
                    started_at="2026-06-29T00:00:00+00:00",
                    completed_at="2026-06-29T00:00:01+00:00",
                    commands=[CommandResult("validate-1", "echo ok", 0, "ok\n", "")],
                ),
                "local",
            )

            old_path = os.environ.get("PATH", "")
            old_out = os.environ.get("GH_ARGS_OUT")
            os.environ["PATH"] = f"{fake_bin}{os.pathsep}{old_path}"
            os.environ["GH_ARGS_OUT"] = str(output_path)
            try:
                exit_code = main(["--repo-root", str(root), "pr-create", "create", "--title", "demo"])
            finally:
                os.environ["PATH"] = old_path
                if old_out is None:
                    os.environ.pop("GH_ARGS_OUT", None)
                else:
                    os.environ["GH_ARGS_OUT"] = old_out

            self.assertEqual(exit_code, 0)
            self.assertEqual(output_path.read_text(encoding="utf-8").splitlines(), ["pr", "create", "--title", "demo"])

    def test_pre_pr_runs_agent_selected_commands(self) -> None:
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
    - echo config-default
""".strip(),
                encoding="utf-8",
            )
            config = load_config(root)
            state = compute_workspace_state(config)

            exit_code = main(
                [
                    "--repo-root",
                    str(root),
                    "pre-pr",
                    "--runner",
                    "local",
                    "--command",
                    "echo agent-selected",
                ]
            )

            evidence = json.loads((config.evidence_dir / f"{state.state_id}.json").read_text(encoding="utf-8"))
            self.assertEqual(exit_code, 0)
            self.assertEqual(evidence["commands"][0]["command"], "echo agent-selected")
            self.assertEqual(evidence["agentAssessment"]["mode"], "dynamic-output-review")


if __name__ == "__main__":
    unittest.main()
