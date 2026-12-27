import csv
import json
import unittest
from pathlib import Path

from src.converter import convert

ROOT = Path(__file__).resolve().parents[1]


class ClassroomExamplesTests(unittest.TestCase):
    def test_json_examples_match_converter_on_every_contract_field(self):
        payload = json.loads((ROOT / "examples" / "classroom_cases.json").read_text(encoding="utf-8"))
        cases = payload["cases"]
        self.assertEqual(payload["version"], "2.0")
        self.assertEqual(len(cases), 14)
        self.assertEqual(len({case["id"] for case in cases}), 14)

        for case in cases:
            with self.subTest(case=case["id"]):
                result = convert(
                    case["input"],
                    case["source_base"],
                    case["target_base"],
                    case["precision"],
                )
                self.assertEqual(result.result, case["expected_result"])
                self.assertEqual(result.display_result, case["expected_display_result"])
                self.assertEqual(result.truncated, case["expected_truncated"])
                self.assertEqual(len(result.steps), case["expected_steps"])
                self.assertTrue(case["title"])

    def test_csv_batch_examples_match_converter(self):
        path = ROOT / "examples" / "sample_batch.csv"
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 5)
        for row in rows:
            with self.subTest(case=row["id"]):
                result = convert(
                    row["input"],
                    int(row["source_base"]),
                    int(row["target_base"]),
                    int(row["precision"]),
                )
                self.assertEqual(result.result, row["expected_result"])

    def test_generated_demo_report_and_classroom_resources_are_not_stale(self):
        from src.practice import LEVEL_ALIASES, generate_exercises, render_answer_key, render_worksheet
        from src.report import render_markdown

        demo = (ROOT / "examples" / "demo_report.md").read_text(encoding="utf-8")
        self.assertEqual(demo, render_markdown(convert("10.5", 10, 2, 12)))

        items = generate_exercises(8, seed=20261227, levels=LEVEL_ALIASES["all"])
        self.assertEqual(
            (ROOT / "课堂资源" / "闯关练习单.md").read_text(encoding="utf-8").rstrip("\n"),
            render_worksheet(items).rstrip("\n"),
        )
        self.assertEqual(
            (ROOT / "课堂资源" / "闯关练习单_参考答案.md").read_text(encoding="utf-8").rstrip("\n"),
            render_answer_key(items).rstrip("\n"),
        )


if __name__ == "__main__":
    unittest.main()
