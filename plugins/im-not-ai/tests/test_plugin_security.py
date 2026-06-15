"""Security regression tests for the Codex plugin adapter."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = PROJECT_ROOT / "skills" / "humanize-korean" / "SKILL.md"
PREPARE_SCRIPT = PROJECT_ROOT / "scripts" / "prepare_monolith_input.py"


class PluginInstructionSecurityTests(unittest.TestCase):
    def test_skill_uses_plugin_relative_prepare_script(self) -> None:
        skill = SKILL_PATH.read_text(encoding="utf-8")

        self.assertIn("../../scripts/prepare_monolith_input.py", skill)
        self.assertIn("Do not run a workspace-local `scripts/prepare_monolith_input.py`", skill)
        self.assertNotIn("run `scripts/prepare_monolith_input.py", skill)


class PrepareMonolithInputPathTests(unittest.TestCase):
    def _run_prepare(self, *args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(PREPARE_SCRIPT), *args],
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_run_dir_must_stay_under_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            outside = tmp / "outside"

            result = self._run_prepare(
                "--run-dir",
                str(outside),
                "--text",
                "오늘 비가 왔다.",
                cwd=tmp,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("_workspace", result.stderr + result.stdout)
            self.assertFalse((outside / "01_input.txt").exists())

    def test_workspace_relative_run_dir_is_written_under_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            run_dir = f"_workspace/{tmp.name}-001"
            result = self._run_prepare(
                "--run-dir",
                run_dir,
                "--text",
                "오늘 비가 왔다.",
                cwd=tmp,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((tmp / run_dir / "01_input.txt").exists())
            self.assertTrue((tmp / run_dir / "01_input_with_metrics.txt").exists())
            self.assertFalse((PROJECT_ROOT / run_dir / "01_input.txt").exists())


if __name__ == "__main__":
    unittest.main()
