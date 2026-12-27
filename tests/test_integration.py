import subprocess
import sys
import unittest
from pathlib import Path

from main import run_self_check

ROOT = Path(__file__).resolve().parents[1]


class IntegrationTests(unittest.TestCase):
    def test_self_check_function_exercises_default_scene(self):
        ok, summary = run_self_check()
        self.assertTrue(ok)
        self.assertIn("10.5", summary)
        self.assertIn("1010.1", summary)
        self.assertIn("11", summary)

    def test_self_check_cli_returns_zero_and_prints_marker(self):
        completed = subprocess.run(
            [sys.executable, "-X", "utf8", "main.py", "--self-check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("SELF_CHECK_OK", completed.stdout)

if __name__ == "__main__":
    unittest.main()
