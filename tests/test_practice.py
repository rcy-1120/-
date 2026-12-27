import re
import unittest

from src.converter import convert
from src.practice import (
    LEVEL_ALIASES,
    LEVEL_BASIC,
    LEVEL_CHALLENGE,
    LEVEL_INTERMEDIATE,
    LEVELS,
    PracticeItem,
    generate_exercises,
    grade_answer,
    normalize_answer,
    render_answer_key,
    render_worksheet,
)


class PracticeGenerationTests(unittest.TestCase):
    def test_same_seed_is_reproducible_and_levels_are_balanced(self):
        first = generate_exercises(10, seed=2026)
        second = generate_exercises(10, seed=2026)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 10)
        self.assertEqual([item.level for item in first].count(LEVEL_BASIC), 4)
        self.assertEqual([item.level for item in first].count(LEVEL_INTERMEDIATE), 3)
        self.assertEqual([item.level for item in first].count(LEVEL_CHALLENGE), 3)
        self.assertEqual(len({item.prompt for item in first}), 10)

    def test_different_seed_changes_at_least_one_exercise(self):
        self.assertNotEqual(generate_exercises(8, seed=1), generate_exercises(8, seed=2))

    def test_every_generated_item_matches_converter_across_seeds(self):
        seen_truncated = False
        seen_negative = False
        seen_exact = False
        for seed in (1, 7, 42, 2026, 20261227):
            for item in generate_exercises(12, seed=seed):
                with self.subTest(seed=seed, prompt=item.prompt):
                    result = convert(
                        item.input_value,
                        item.source_base,
                        item.target_base,
                        item.precision,
                    )
                    self.assertEqual(item.expected_result, result.result)
                    self.assertEqual(item.display_result, result.display_result)
                    self.assertEqual(item.truncated, result.truncated)
                    self.assertEqual(item.step_count, len(result.steps))
                    self.assertIn(" → ", item.hint)
                    self.assertTrue(item.hint.endswith("。"))
                    self.assertTrue(item.verification)
                seen_truncated |= item.truncated
                seen_negative |= item.input_value.startswith("-")
                seen_exact |= not item.truncated
        self.assertTrue(seen_exact)
        self.assertTrue(seen_truncated)
        self.assertTrue(seen_negative)

    def test_single_level_aliases_produce_only_requested_level(self):
        basic = generate_exercises(5, seed=3, levels=LEVEL_ALIASES["basic"])
        challenge = generate_exercises(5, seed=3, levels=LEVEL_ALIASES["hard"])
        self.assertTrue(all(item.level == LEVEL_BASIC for item in basic))
        self.assertTrue(all(item.level == LEVEL_CHALLENGE for item in challenge))
        self.assertTrue(all(item.truncated for item in challenge))
        self.assertEqual(len(generate_exercises(30, seed=9, levels=LEVELS)), 30)

    def test_generate_rejects_invalid_count_seed_and_level(self):
        for bad_count in (0, 31, -1, True, 1.5):
            with self.subTest(count=bad_count), self.assertRaises(ValueError):
                generate_exercises(bad_count)
        for bad_seed in (True, "2026", 1.5):
            with self.subTest(seed=bad_seed), self.assertRaises(ValueError):
                generate_exercises(2, seed=bad_seed)
        with self.assertRaises(ValueError):
            generate_exercises(2, levels=[])
        with self.assertRaises(ValueError):
            generate_exercises(2, levels=("基础", "不存在"))


class PracticeGradingTests(unittest.TestCase):
    def make_item(self, display: str, truncated: bool = False) -> PracticeItem:
        return PracticeItem(
            level=LEVEL_BASIC,
            prompt="示例题",
            input_value="x",
            source_base=10,
            target_base=16,
            precision=12,
            expected_result=display.lstrip("≈ "),
            display_result=display,
            truncated=truncated,
            step_count=1,
            hint="提示",
            verification="验算",
        )

    def test_normalization_accepts_tolerant_but_equivalent_answers(self):
        self.assertEqual(normalize_answer("  a.8c "), "A.8C")
        self.assertEqual(normalize_answer("000A.8C00"), "A.8C")
        self.assertEqual(normalize_answer("+A.8C"), "A.8C")
        self.assertEqual(normalize_answer("−1010.100"), "-1010.1")
        self.assertEqual(normalize_answer("－０．０"), "0")
        self.assertEqual(normalize_answer("≈ 0.000110010"), "0.00011001")
        self.assertEqual(normalize_answer("１２．５"), "12.5")
        self.assertEqual(normalize_answer("000"), "0")
        self.assertEqual(normalize_answer(""), "")

    def test_grade_handles_exact_approximate_negative_and_zero(self):
        hex_item = self.make_item("A.8C")
        self.assertTrue(grade_answer(hex_item, "a.8c"))
        self.assertTrue(grade_answer(hex_item, "  +00A.8C00 "))
        self.assertFalse(grade_answer(hex_item, "A.8D"))
        self.assertFalse(grade_answer(hex_item, ""))

        approx_item = self.make_item("≈ 0.00011001", truncated=True)
        self.assertTrue(grade_answer(approx_item, "0.00011001"))
        self.assertTrue(grade_answer(approx_item, "≈0.000110010"))
        self.assertFalse(grade_answer(approx_item, "0.0001101"))

        negative_item = self.make_item("-1010.1")
        self.assertTrue(grade_answer(negative_item, "−1010.100"))
        self.assertFalse(grade_answer(negative_item, "1010.1"))

        zero_item = self.make_item("0")
        self.assertTrue(grade_answer(zero_item, "-0.0"))
        self.assertTrue(grade_answer(zero_item, "+000.000"))
        self.assertFalse(grade_answer(zero_item, "0.1"))


class WorksheetRenderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = generate_exercises(8, seed=20261227)
        cls.worksheet = render_worksheet(cls.items)
        cls.answer_key = render_answer_key(cls.items)

    def test_student_worksheet_is_printable_and_contains_no_answer_key(self):
        self.assertTrue(self.worksheet.startswith("# 进位制转换闯关练习单"))
        self.assertIn("学生版", self.worksheet)
        self.assertIn("姓名", self.worksheet)
        self.assertIn("### 一、基础题", self.worksheet)
        self.assertIn("### 二、进阶题", self.worksheet)
        self.assertIn("### 三、挑战题", self.worksheet)
        self.assertNotIn("参考答案", self.worksheet)
        self.assertNotIn("答案速查", self.worksheet)
        self.assertNotIn("验算说明", self.worksheet)
        numbered = re.findall(r"^\d+\. 把 `", self.worksheet, flags=re.MULTILINE)
        self.assertEqual(len(numbered), 8)

    def test_answer_key_contains_every_answer_and_teaching_notes(self):
        self.assertTrue(self.answer_key.startswith("# 进位制转换闯关练习单 · 参考答案"))
        self.assertIn("答案速查", self.answer_key)
        self.assertIn("分题解析", self.answer_key)
        self.assertIn("读数提示", self.answer_key)
        self.assertIn("验算说明", self.answer_key)
        self.assertEqual(self.answer_key.count("### "), 8)
        for item in self.items:
            self.assertIn(item.display_result, self.answer_key)
        self.assertIn("近似", self.answer_key)

    def test_rendering_rejects_empty_item_sequences(self):
        with self.assertRaises(ValueError):
            render_worksheet(())
        with self.assertRaises(ValueError):
            render_answer_key(())


if __name__ == "__main__":
    unittest.main()
