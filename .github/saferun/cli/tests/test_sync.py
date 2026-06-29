from __future__ import annotations

import tarfile
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from ghcp_saferun.config import load_config
from ghcp_saferun.sync import build_workspace_archive


class SyncTests(unittest.TestCase):
    def test_workspace_archive_excludes_secret_and_includes_source(self) -> None:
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
            (root / "src").mkdir()
            (root / "src" / "app.py").write_text("print('ok')\n", encoding="utf-8")
            (root / ".env").write_text("TOKEN=secret\n", encoding="utf-8")

            archive_bytes, manifest = build_workspace_archive(load_config(root))
            names = tarfile.open(fileobj=BytesIO(archive_bytes)).getnames()

            self.assertIn("src/app.py", manifest)
            self.assertIn("src/app.py", names)
            self.assertNotIn(".env", manifest)
            self.assertNotIn(".env", names)


if __name__ == "__main__":
    unittest.main()
