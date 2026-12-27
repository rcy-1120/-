import unittest
from fractions import Fraction

from src.converter import (
    ConversionError,
    convert,
    format_fraction,
    parse_number,
)


class FormatFractionTests(unittest.TestCase):
    def test_terminating_values_use_plain_decimal(self):
        self.assertEqual(format_fraction(Fraction(0)), "0")
        self.assertEqual(format_fraction(Fraction(21, 2)), "10.5")
        self.assertEqual(format_fraction(Fraction(-5, 2)), "-2.5")

    def test_non_terminating_values_stay_exact_fractions(self):
        self.assertEqual(format_fraction(Fraction(1, 3)), "1/3")
        self.assertEqual(format_fraction(Fraction(7, 6)), "7/6")


class IntegerConversionTests(unittest.TestCase):
    def test_decimal_10_to_binary_keeps_remainders_in_reverse_order(self):
        result = convert("10", 10, 2)

        self.assertEqual(result.result, "1010")
        self.assertEqual(result.integer_digits, ("1", "0", "1", "0"))
        self.assertEqual(
            [step.meta["remainder"] for step in result.integer_steps],
            [0, 1, 0, 1],
        )
        self.assertEqual(
            [step.meta["digit"] for step in result.integer_steps],
            ["0", "1", "0", "1"],
        )
        self.assertEqual(result.integer_steps[0].kind, "integer_division")
        self.assertEqual(result.integer_steps[0].stage, "integer")
        self.assertEqual(
            result.integer_steps[0].expression,
            "10 ÷ 2 = 5 …… 余 0",
        )
        self.assertEqual(result.fraction_steps, ())
        self.assertFalse(result.truncated)
        self.assertEqual(result.display_result, "1010")
        self.assertEqual(result.verification_steps[-1].kind, "verify_sum")
        self.assertEqual(result.verification_total, 10)
        self.assertIn("一致", result.verification_steps[-1].explanation)

    def test_decimal_255_to_hex_uses_uppercase_digits(self):
        result = convert("255", 10, 16)

        self.assertEqual(result.result, "FF")
        self.assertEqual(result.integer_digits, ("F", "F"))
        self.assertEqual(
            [step.meta["digit"] for step in result.integer_steps],
            ["F", "F"],
        )
        self.assertEqual(result.verification_total, 255)

    def test_zero_integer_produces_one_explicit_zero_step(self):
        result = convert("0", 10, 16)

        self.assertEqual(result.result, "0")
        self.assertEqual(result.integer_digits, ("0",))
        self.assertEqual(len(result.integer_steps), 1)
        self.assertEqual(result.integer_steps[0].kind, "integer_zero")
        self.assertEqual(result.fraction_steps, ())
        self.assertEqual(result.verification_total, 0)


class FractionConversionTests(unittest.TestCase):
    def test_decimal_10_point_5_to_binary_combines_both_parts(self):
        result = convert("10.5", 10, 2)

        self.assertEqual(result.result, "1010.1")
        self.assertEqual(result.integer_digits, ("1", "0", "1", "0"))
        self.assertEqual(result.fractional_digits, ("1",))
        self.assertEqual(len(result.fraction_steps), 1)
        step = result.fraction_steps[0]
        self.assertEqual(step.kind, "fraction_multiply")
        self.assertEqual(step.stage, "fraction")
        self.assertEqual(step.meta["digit"], "1")
        self.assertEqual(step.meta["digit_value"], 1)
        self.assertEqual(step.meta["before"], Fraction(1, 2))
        self.assertEqual(step.meta["product"], Fraction(1))
        self.assertEqual(step.meta["next_fraction"], Fraction(0))
        self.assertEqual(
            step.expression,
            "0.5 × 2 = 1 → 取整 1，余下 0",
        )
        self.assertEqual(len(result.verification_steps), 6)
        self.assertEqual(len(result.steps), 11)
        self.assertEqual(result.verification_total, Fraction(21, 2))
        self.assertEqual(result.verification_steps[-1].meta["difference"], 0)
        self.assertTrue(result.verification_steps[-1].meta["exact"])

    def test_half_decimal_to_binary_starts_with_zero_integer(self):
        result = convert(".5", 10, 2)

        self.assertEqual(result.result, "0.1")
        self.assertEqual(result.integer_steps[0].kind, "integer_zero")
        self.assertEqual(result.fractional_digits, ("1",))

    def test_hex_fraction_to_binary_uses_exact_rational_arithmetic(self):
        result = convert("a.8", 16, 2)

        self.assertEqual(result.result, "1010.1")
        self.assertFalse(result.is_negative)
        self.assertFalse(result.truncated)
        self.assertEqual(result.verification_total, Fraction(21, 2))

    def test_hex_digits_are_annotated_in_step_expressions(self):
        integer_result = convert("255", 10, 16)
        self.assertEqual(
            integer_result.integer_steps[0].expression,
            "255 ÷ 16 = 15 …… 余 15（F）",
        )
        fraction_result = convert("0.9375", 10, 16)
        self.assertEqual(fraction_result.result, "0.F")
        self.assertEqual(
            fraction_result.fraction_steps[0].expression,
            "0.9375 × 16 = 15 → 取整 15（F），余下 0",
        )

    def test_non_terminating_fraction_is_marked_as_truncated_approximation(self):
        result = convert("0.1", 10, 2, max_precision=8)

        self.assertEqual(result.result, "0.00011001")
        self.assertEqual(len(result.fractional_digits), 8)
        self.assertEqual(len(result.fraction_steps), 8)
        self.assertTrue(result.truncated)
        self.assertEqual(result.display_result, "≈ 0.00011001")
        self.assertLess(result.verification_total, Fraction(1, 10))
        summary = result.verification_steps[-1]
        self.assertEqual(summary.kind, "verify_sum")
        self.assertFalse(summary.meta["exact"])
        self.assertEqual(
            summary.meta["difference"],
            Fraction(1, 10) - result.verification_total,
        )
        self.assertIn("截断", summary.explanation)

    def test_base_three_fraction_formats_exact_fraction_in_steps(self):
        result = convert("0.1", 3, 10, max_precision=6)

        self.assertEqual(result.result, "0.333333")
        self.assertTrue(result.truncated)
        self.assertEqual(result.fractional_digits, ("3",) * 6)
        self.assertIn("1/3", result.fraction_steps[0].expression)


class SignAndNormalizationTests(unittest.TestCase):
    def test_negative_number_keeps_sign_and_verifies_magnitude(self):
        result = convert("-10.5", 10, 2)

        self.assertEqual(result.result, "-1010.1")
        self.assertTrue(result.is_negative)
        self.assertEqual(result.value, Fraction(-21, 2))
        self.assertEqual(result.verification_total, Fraction(21, 2))
        self.assertTrue(result.verification_steps[-1].meta["exact"])
        self.assertIn("负号", result.verification_steps[-1].explanation)

    def test_outer_spaces_plus_sign_leading_zeros_and_trailing_zero_normalize(self):
        result = convert("  +00010.5000  ", 10, 10)

        self.assertEqual(result.result, "10.5")
        self.assertEqual(result.normalized_input, "10.5")
        self.assertFalse(result.is_negative)

    def test_zero_with_negative_sign_is_canonicalized_to_positive_zero(self):
        result = convert("-0.000", 10, 2)

        self.assertEqual(result.result, "0")
        self.assertFalse(result.is_negative)

    def test_trailing_radix_point_is_allowed(self):
        self.assertEqual(convert("10.", 10, 2).result, "1010")

    def test_maximum_digit_count_is_accepted(self):
        text = "1" * 32
        self.assertEqual(convert(text, 2, 2).result, text)

    def test_parse_number_exposes_canonical_value(self):
        parsed = parse_number("A.80", 16)
        self.assertEqual(parsed.canonical, "A.8")
        self.assertEqual(parsed.magnitude, Fraction(21, 2))
        self.assertEqual(parsed.integer_value, 10)
        self.assertEqual(parsed.fraction, Fraction(1, 2))


class ValidationTests(unittest.TestCase):
    def assert_code(self, code, raw, source=10, target=2, precision=12):
        with self.assertRaises(ConversionError) as caught:
            convert(raw, source, target, max_precision=precision)
        self.assertEqual(caught.exception.code, code)
        self.assertTrue(caught.exception.message)
        return caught.exception

    def test_empty_and_sign_only_inputs(self):
        for raw in ("", "   ", ".", "-", "+", "+. "):
            with self.subTest(raw=raw):
                self.assert_code("EMPTY_INPUT", raw)

    def test_invalid_digit_for_source_base(self):
        error = self.assert_code("INVALID_DIGIT", "102", source=2)
        self.assertEqual(error.field, "input")
        self.assertIn("2", error.message)
        self.assert_code("INVALID_DIGIT", "8", source=8)
        self.assert_code("INVALID_DIGIT", "A", source=10)
        self.assert_code("INVALID_DIGIT", "F", source=15)

    def test_invalid_character(self):
        self.assert_code("INVALID_CHARACTER", "0x10")
        self.assert_code("INVALID_CHARACTER", "1 0")
        self.assert_code("INVALID_CHARACTER", "12#")
        self.assert_code("INVALID_CHARACTER", "G", source=16)

    def test_multiple_radix_points(self):
        self.assert_code("MULTIPLE_POINTS", "1.2.3")

    def test_sign_must_only_appear_at_the_start(self):
        self.assert_code("INVALID_SIGN_POSITION", "1-0")
        self.assert_code("INVALID_SIGN_POSITION", "--1")
        self.assert_code("INVALID_SIGN_POSITION", "1+0")

    def test_too_many_digits(self):
        self.assert_code("TOO_MANY_DIGITS", "1" * 33, source=2)
        self.assert_code("TOO_MANY_DIGITS", "1." + "1" * 32, source=2)

    def test_invalid_bases(self):
        for bad in (1, 17, 0, -2, True, 2.5, "10"):
            with self.subTest(bad=bad):
                error = self.assert_code(
                    "BASE_OUT_OF_RANGE", "10", source=bad, target=2
                )
                self.assertEqual(error.field, "source_base")
                error = self.assert_code(
                    "BASE_OUT_OF_RANGE", "10", source=10, target=bad
                )
                self.assertEqual(error.field, "target_base")

    def test_invalid_precision(self):
        for bad in (0, 21, True, 2.5, "12"):
            with self.subTest(bad=bad):
                error = self.assert_code(
                    "PRECISION_OUT_OF_RANGE", "10", precision=bad
                )
                self.assertEqual(error.field, "max_precision")

    def test_parse_number_validates_source_base_first(self):
        with self.assertRaises(ConversionError) as caught:
            parse_number("10", 1)
        self.assertEqual(caught.exception.code, "BASE_OUT_OF_RANGE")


if __name__ == "__main__":
    unittest.main()
