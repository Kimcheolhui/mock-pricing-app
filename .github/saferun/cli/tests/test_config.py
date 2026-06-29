from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ghcp_saferun.config import ConfigError, load_config


class ConfigTests(unittest.TestCase):
    def test_load_config_merges_default_excludes(self) -> None:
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
    - custom-cache/
""".strip(),
                encoding="utf-8",
            )

            config = load_config(root)

            self.assertEqual(config.validate_commands, ["echo ok"])
            self.assertIn(".env", config.sync_exclude)
            self.assertIn("custom-cache/", config.sync_exclude)

    def test_malformed_yaml_raises_config_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_dir = root / ".github" / "saferun"
            config_dir.mkdir(parents=True)
            (config_dir / "sandbox-validation.yaml").write_text("commands:\n  validate: [bad\n", encoding="utf-8")

            with self.assertRaisesRegex(ConfigError, "Could not parse SafeRun config"):
                load_config(root)


if __name__ == "__main__":
    unittest.main()
