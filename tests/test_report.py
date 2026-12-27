import json
import tempfile
import unittest
from pathlib import Path

from src import __version__
from src.converter import convert
from src.report import (
    REPORT_SCHEMA_VERSION,
    render_markdown,
    report_to_dict,
    write_report,
)


class ReportDictTests(unittest.TestCase):
    def test_exact_result_serializes_to_json_safe_structured_report(self):
        result = convert("10.5", 10, 2, 12)
        report = report_to_dict(result)
        json.dumps(report, ensure_ascii=False)

        self.assertEqual(report["schema_version"], REPORT_SCHEMA_VERSION)
        self.assertEqual(report["generator"], f"Radix Lab {__version__}")
        summary = report["summary"]
        self.assertEqual(summary["normalized_input"], "10.5")
        self.assertEqual(summary["result"], "1010.1")
        self.assertEqual(summary["display_result"], "1010.1")
        self.assertFalse(summary["truncated"])
        self.assertTrue(summary["exact"])
        self.assertEqual(summary["total_steps"], 11)
        self.assertEqual(summary["verification_total"], "10.5")
        self.assertEqual(summary["difference"], "0")

        self.assertEqual(len(report["steps"]), 11)
        self.assertEqual([step["index"] for step in report["steps"]], list(range(1, 12)))
        self.assertEqual(report["steps"][0]["title"], "第 1 次除基")
        self.assertEqual(report["steps"][-1]["kind"], "verify_sum")
        self.assertEqual(
            report["steps"][-1]["meta"]["total"],
            {"numerator": 21, "denominator": 2},
        )

    def test_truncated_result_exposes_exact_difference_and_flag(self):
        report = report_to_dict(convert("0.1", 10, 2, 8))
        summary = report["summary"]
        self.assertTrue(summary["truncated"])
        self.assertFalse(summary["exact"])
        self.assertEqual(summary["result"], "0.00011001")
        self.assertEqual(summary["display_result"], "≈ 0.00011001")
        self.assertEqual(summary["max_precision"], 8)
        self.assertEqual(summary["difference"], "0.00234375")
        self.assertIn("≈", summary["display_result"])


class MarkdownReportTests(unittest.TestCase):
    def test_exact_markdown_contains_summary_all_steps_and_conclusion(self):
        result = convert("10.5", 10, 2, 12)
        markdown = render_markdown(result)
        self.assertTrue(markdown.startswith("# 进位制转换演算报告\n"))
        self.assertIn("`10.5`", markdown)
        self.assertIn("**`1010.1`**", markdown)
        self.assertIn("✓ 精确结果", markdown)
        self.assertIn("整数部分 · 除基取余（4 步）", markdown)
        self.assertIn("小数部分 · 乘基取整（1 步）", markdown)
        self.assertIn("按权展开 · 验算（6 步）", markdown)
        self.assertNotIn("近似提示", markdown)
        for step in result.steps:
            self.assertIn(step.expression, markdown)
            self.assertIn(step.explanation, markdown)
        self.assertEqual(
            sum(line.startswith(tuple(f"{n}. **" for n in range(1, 12))) for line in markdown.splitlines()),
            11,
        )

    def test_approximate_markdown_warns_and_never_claims_exactness(self):
        result = convert("0.1", 10, 2, 8)
        markdown = render_markdown(result)
        self.assertIn("**`≈ 0.00011001`**", markdown)
        self.assertIn("近似提示", markdown)
        self.assertIn("不是四舍五入", markdown)
        self.assertIn("与原数差值 | 0.00234375", markdown)
        self.assertIn("小数位数上限 | 8 位", markdown)
        self.assertNotIn("✓ 精确结果", markdown)

    def test_negative_markdown_keeps_sign_and_sign_explanation(self):
        markdown = render_markdown(convert("-10.5", 10, 2, 12))
        self.assertIn("**`-1010.1`**", markdown)
        self.assertIn("结果已保留负号", markdown)

    def test_zero_fraction_has_only_applicable_groups(self):
        markdown = render_markdown(convert("255", 10, 16, 12))
        self.assertIn("小数部分 · 乘基取整（0 步）", markdown)
        self.assertIn("本题没有这一类步骤。", markdown)
        self.assertIn("**`FF`**", markdown)


class ReportFileTests(unittest.TestCase):
    def test_write_report_supports_markdown_json_and_text(self):
        result = convert("A.8", 16, 2, 12)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            md = write_report(result, root / "nested" / "report.md")
            js = write_report(result, root / "report.json")
            txt = write_report(result, root / "report.txt")
            explicit = write_report(result, root / "report.data", format="json")

            self.assertTrue(md.read_text(encoding="utf-8").startswith("# 进位制转换演算报告"))
            self.assertEqual(json.loads(js.read_text(encoding="utf-8"))["summary"]["result"], "1010.1")
            self.assertEqual(txt.read_text(encoding="utf-8"), md.read_text(encoding="utf-8"))
            self.assertEqual(explicit.read_text(encoding="utf-8"), js.read_text(encoding="utf-8"))

    def test_unknown_report_format_is_rejected(self):
        result = convert("10", 10, 2, 12)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                write_report(result, Path(directory) / "report.pdf")
            with self.assertRaises(ValueError):
                write_report(result, Path(directory) / "report.out", format="xml")


if __name__ == "__main__":
    unittest.main()
