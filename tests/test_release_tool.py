import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from src import __version__
from tools.package_release import build_release

ROOT = Path(__file__).resolve().parents[1]


class ReleaseToolTests(unittest.TestCase):
    def test_release_archive_is_complete_reproducible_and_clean(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            first = build_release(folder / "first.zip", root=ROOT)
            second = build_release(folder / "second.zip", root=ROOT)

            self.assertEqual(first["sha256"], second["sha256"])
            self.assertEqual(first["bytes"], second["bytes"])
            self.assertEqual(first["files"], second["files"])
            self.assertEqual(first["top_name"], f"radix-lab-v{__version__}")

            archive_path = Path(first["archive"])
            digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
            self.assertEqual(digest, first["sha256"])
            checksum = Path(first["checksum_file"]).read_text(encoding="utf-8")
            self.assertEqual(checksum, f"{digest}  first.zip\n")

            with zipfile.ZipFile(archive_path) as archive:
                self.assertIsNone(archive.testzip())
                names = archive.namelist()
            prefix = f"radix-lab-v{__version__}/"
            self.assertTrue(all(name.startswith(prefix) for name in names))
            relative = {name[len(prefix):] for name in names}
            expected_members = {
                "README.md",
                "main.py",
                "src/converter.py",
                "src/report.py",
                "src/practice.py",
                "web/index.html",
                "web/进位制转换步骤演示器.html",
                "tools/radix_cli.py",
                "examples/classroom_cases.json",
                "课堂资源/闯关练习单.md",
                ".github/workflows/ci.yml",
            }
            self.assertTrue(expected_members.issubset(relative), expected_members - relative)
            self.assertFalse(any("/.git/" in name or name.endswith(".pyc") for name in names))
            self.assertFalse(any("/__pycache__/" in name or "/dist/" in name for name in names))


if __name__ == "__main__":
    unittest.main()
