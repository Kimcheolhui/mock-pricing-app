from __future__ import annotations

import tempfile
import unittest
import subprocess
from pathlib import Path

from ghcp_saferun.config import load_config
from ghcp_saferun.state import compute_workspace_state


class StateTests(unittest.TestCase):
    def test_state_changes_for_included_file_and_ignores_excluded_file(self) -> None:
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
sync:
  exclude:
    - .env
""".strip(),
                encoding="utf-8",
            )
            config = load_config(root)
            (root / "app.py").write_text("print('one')\n", encoding="utf-8")

            first = compute_workspace_state(config)
            (root / "app.py").write_text("print('two')\n", encoding="utf-8")
            second = compute_workspace_state(config)
            (root / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
            third = compute_workspace_state(config)

            self.assertNotEqual(first.state_id, second.state_id)
            self.assertEqual(second.state_id, third.state_id)

    def test_empty_git_diff_does_not_fall_back_to_directory_snapshot(self) -> None:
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
sync:
  exclude:
    - .pytest_cache/
""".strip(),
                encoding="utf-8",
            )
            (root / ".gitignore").write_text(".pytest_cache/\n", encoding="utf-8")
            (root / "app.py").write_text("print('ok')\n", encoding="utf-8")
            subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test User"], cwd=root, check=True)
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-m", "initial"], cwd=root, check=True, capture_output=True)
            config = load_config(root)

            first = compute_workspace_state(config)
            cache_dir = root / ".pytest_cache" / "v" / "cache"
            cache_dir.mkdir(parents=True)
            (cache_dir / "nodeids").write_text("[]\n", encoding="utf-8")
            second = compute_workspace_state(config)

            self.assertEqual(first.state_id, second.state_id)


if __name__ == "__main__":
    unittest.main()
