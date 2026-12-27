import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "tools" / "radix_cli.py"


def run_cli(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(CLI), *map(str, arguments)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )


class CliConvertTests(unittest.TestCase):
    def test_version_and_default_text_conversion(self):
        version = run_cli("--version")
        self.assertEqual(version.returncode, 0, version.stderr)
        self.assertIn("Radix Lab 2.0.0", version.stdout)

        completed = run_cli("convert", "10.5")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout.splitlines()[0], "1010.1")
        self.assertIn("10 进制 → 2 进制", completed.stdout)
        self.assertIn("11 步 · 精确", completed.stdout)

    def test_convert_markdown_and_json_to_files(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            markdown = folder / "reports" / "truncated.md"
            completed = run_cli(
                "convert", "0.1", "-f", "10", "-t", "2", "-p", "8",
                "--format", "markdown", "-o", markdown,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("已写入", completed.stdout)
            content = markdown.read_text(encoding="utf-8")
            self.assertIn("≈ 0.00011001", content)
            self.assertIn("近似提示", content)

            payload_path = folder / "result.json"
            completed = run_cli(
                "convert", "A.8", "-f", "16", "-t", "2", "--format", "json", "-o", payload_path
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = json.loads(payload_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["result"], "1010.1")
            self.assertEqual(len(payload["steps"]), 11)

    def test_invalid_conversion_returns_nonzero_with_stable_code(self):
        completed = run_cli("convert", "102", "-f", "2", "-t", "10")
        self.assertEqual(completed.returncode, 2)
        self.assertIn("INVALID_DIGIT", completed.stderr)
        self.assertIn("数字“2”", completed.stderr)


class CliDataTests(unittest.TestCase):
    def test_check_examples_validates_all_classroom_cases(self):
        completed = run_cli("check-examples", "examples/classroom_cases.json")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("EXAMPLES_OK count=14", completed.stdout)
        self.assertEqual(completed.stdout.count("OK   T"), 14)

    def test_check_examples_reports_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory) / "bad.json"
            bad.write_text(
                json.dumps(
                    {
                        "cases": [
                            {
                                "id": "BAD",
                                "input": "10",
                                "source_base": 10,
                                "target_base": 2,
                                "expected_result": "111",
                                "expected_steps": 99,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            completed = run_cli("check-examples", bad)
            self.assertEqual(completed.returncode, 1)
            self.assertIn("FAIL BAD", completed.stdout)
            self.assertIn("EXAMPLES_FAILED total=1 failed=1", completed.stdout)
            self.assertIn("expected_result", completed.stdout)
            self.assertIn("expected_steps", completed.stdout)

    def test_batch_csv_writes_individual_and_combined_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            out_dir = folder / "reports"
            combined = folder / "combined.md"
            completed = run_cli(
                "batch", "examples/sample_batch.csv",
                "--out-dir", out_dir, "--combined", combined,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("BATCH_DONE total=5 ok=5 failed=0", completed.stdout)
            reports = sorted(path.name for path in out_dir.iterdir())
            self.assertEqual(
                reports,
                ["B01.md", "B02.md", "B03.md", "B04.md", "B05.md"],
            )
            for name in reports:
                self.assertIn("# 进位制转换演算报告", (out_dir / name).read_text(encoding="utf-8"))
            merged = combined.read_text(encoding="utf-8")
            self.assertIn("# 批量转换报告", merged)
            for case_id in ("B01", "B02", "B03", "B04", "B05"):
                self.assertIn(f"## {case_id}", merged)

    def test_batch_json_supports_json_reports_and_detects_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            source = folder / "cases.json"
            source.write_text(
                json.dumps(
                    {
                        "cases": [
                            {
                                "id": "ok-one",
                                "input": "10.5",
                                "source_base": 10,
                                "target_base": 2,
                                "expected_result": "1010.1",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            out_dir = folder / "json"
            completed = run_cli("batch", source, "--out-dir", out_dir, "--format", "json")
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = json.loads((out_dir / "ok-one.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["display_result"], "1010.1")

            source.write_text(
                json.dumps(
                    {
                        "cases": [
                            {
                                "id": "wrong",
                                "input": "10",
                                "source_base": 10,
                                "target_base": 2,
                                "expected_result": "999",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            completed = run_cli("batch", source)
            self.assertEqual(completed.returncode, 1)
            self.assertIn("FAIL wrong", completed.stdout)
            self.assertIn("failed=1", completed.stdout)


class CliPracticeTests(unittest.TestCase):
    def test_practice_writes_student_and_teacher_versions(self):
        with tempfile.TemporaryDirectory() as directory:
            out_dir = Path(directory) / "practice"
            completed = run_cli(
                "practice", "--count", "6", "--seed", "20261227",
                "--level", "mixed", "--out-dir", out_dir,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("PRACTICE_OK count=6 seed=20261227 level=mixed", completed.stdout)
            student = out_dir / "闯关练习单.md"
            answers = out_dir / "闯关练习单_参考答案.md"
            self.assertTrue(student.is_file())
            self.assertTrue(answers.is_file())
            self.assertNotIn("参考答案", student.read_text(encoding="utf-8"))
            self.assertEqual(answers.read_text(encoding="utf-8").count("### "), 6)

    def test_practice_without_output_streams_worksheet_and_answers(self):
        completed = run_cli("practice", "--count", "2", "--seed", "1")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("闯关练习单", completed.stdout)
        self.assertIn("参考答案", completed.stdout)
        self.assertIn("答案速查", completed.stdout)

    def test_invalid_json_input_returns_usage_or_data_error(self):
        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory) / "bad.json"
            bad.write_text("{not valid json", encoding="utf-8")
            completed = run_cli("check-examples", bad)
            self.assertEqual(completed.returncode, 2)
            self.assertIn("JSON 解析失败", completed.stderr)


if __name__ == "__main__":
    unittest.main()
