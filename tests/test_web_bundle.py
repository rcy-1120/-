import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class WebBundleTests(unittest.TestCase):
    def test_committed_single_file_bundle_matches_modular_sources(self):
        completed = subprocess.run(
            [sys.executable, "-X", "utf8", str(WEB / "build_single.py"), "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("WEB_BUNDLE_OK", completed.stdout)

    def test_modular_html_wires_scripts_buttons_and_accessible_status(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        for script in ("core.js", "report.js", "app.js"):
            self.assertIn(f'<script src="{script}"></script>', html)
        for element_id in (
            "copyResultButton",
            "copyReportButton",
            "exportReportButton",
            "shareButton",
            "actionStatus",
        ):
            self.assertIn(f'id="{element_id}"', html)
        self.assertIn('role="status"', html)
        self.assertIn('aria-live="polite"', html)

    def test_single_file_is_self_contained_and_contains_report_features(self):
        bundle = (WEB / "进位制转换步骤演示器.html").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r'<script src="', bundle)), 0)
        self.assertEqual(len(re.findall(r'<link[^>]+href="styles\.css"', bundle)), 0)
        self.assertIn("RadixReport", bundle)
        self.assertIn("copyResultButton", bundle)
        self.assertIn("buildShareUrl", bundle)
        self.assertIn("Markdown 报告", bundle)
        self.assertIn("<style>", bundle)


if __name__ == "__main__":
    unittest.main()
