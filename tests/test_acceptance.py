"""Black-box acceptance checks owned by the test/acceptance role."""

import unittest
from fractions import Fraction

from src.converter import ConversionError, convert, parse_number

DIGITS = "0123456789ABCDEF"


def evaluate_in_base(text: str, base: int) -> Fraction:
    """Independent reference evaluator used by acceptance tests."""

    sign = -1 if text.startswith("-") else 1
    body = text.lstrip("+-")
    if "." in body:
        integer_text, fractional_text = body.split(".", 1)
    else:
        integer_text, fractional_text = body, ""
    integer_value = 0
    for char in integer_text or "0":
        integer_value = integer_value * base + DIGITS.index(char)
    fractional_value = Fraction(0)
    if fractional_text:
        numerator = 0
        for char in fractional_text:
            numerator = numerator * base + DIGITS.index(char)
        fractional_value = Fraction(numerator, base ** len(fractional_text))
    return sign * (Fraction(integer_value) + fractional_value)


def encode_in_base(value: int, base: int) -> str:
    if value == 0:
        return "0"
    digits = []
    while value:
        value, remainder = divmod(value, base)
        digits.append(DIGITS[remainder])
    return "".join(reversed(digits))


class AcceptanceTests(unittest.TestCase):
    def test_all_base_pairs_for_representative_integers(self):
        checked = 0
        for source_base in range(2, 17):
            for value in (0, 1, 2, source_base - 1, source_base, source_base + 1, 255):
                raw = encode_in_base(value, source_base)
                for target_base in range(2, 17):
                    with self.subTest(
                        raw=raw,
                        source=source_base,
                        target=target_base,
                        value=value,
                    ):
                        result = convert(raw, source_base, target_base)
                        self.assertFalse(result.truncated)
                        self.assertEqual(
                            evaluate_in_base(result.result, target_base), value
                        )
                        self.assertEqual(result.verification_total, value)
                        checked += 1
        self.assertEqual(checked, 15 * 7 * 15)

    def test_all_base_pairs_for_small_fractions(self):
        for source_base in range(2, 17):
            raw = "1.1"
            original = evaluate_in_base(raw, source_base)
            for target_base in range(2, 17):
                with self.subTest(source=source_base, target=target_base):
                    result = convert(raw, source_base, target_base, max_precision=20)
                    evaluated = evaluate_in_base(result.result, target_base)
                    if result.truncated:
                        tolerance = Fraction(1, target_base**20)
                        self.assertLess(abs(evaluated - original), tolerance)
                    else:
                        self.assertEqual(evaluated, original)
                    self.assertEqual(result.verification_total, evaluated)
                    self.assertEqual(
                        result.verification_steps[-1].meta["exact"],
                        not result.truncated,
                    )

    def test_sign_round_trip_across_bases(self):
        cases = [
            ("-1010.1", 2, 10),
            ("-A.8", 16, 10),
            ("-777", 8, 16),
            ("-123.45", 10, 7),
            ("-F.F", 16, 15),
        ]
        for raw, source_base, target_base in cases:
            with self.subTest(raw=raw):
                result = convert(raw, source_base, target_base, max_precision=20)
                actual = evaluate_in_base(result.result, target_base)
                original = evaluate_in_base(raw, source_base)
                if result.truncated:
                    self.assertLess(
                        abs(actual - original),
                        Fraction(1, target_base**20),
                    )
                else:
                    self.assertEqual(actual, original)
                self.assertEqual(result.is_negative, raw.startswith("-"))

    def test_step_sequence_reconstructs_exact_result(self):
        cases = [
            ("10", 10, 2, 12),
            ("10.5", 10, 2, 12),
            ("255", 10, 16, 12),
            ("A.8", 16, 2, 12),
            ("-10.5", 10, 2, 12),
            ("0.1", 10, 2, 8),
            ("0", 10, 7, 12),
            ("FEDCBA9876543210", 16, 3, 20),
        ]
        for raw, source_base, target_base, precision in cases:
            with self.subTest(raw=raw, target=target_base):
                result = convert(raw, source_base, target_base, precision)
                kinds = [step.kind for step in result.steps]
                self.assertIn(kinds[0], {"integer_zero", "integer_division"})
                self.assertEqual(kinds[-1], "verify_sum")
                self.assertLessEqual(
                    kinds.count("fraction_multiply"), precision
                )
                self.assertEqual(
                    len(result.verification_steps),
                    len(result.integer_digits)
                    + len(result.fractional_digits)
                    + 1,
                )
                reconstructed = "".join(result.integer_digits)
                if result.fractional_digits:
                    reconstructed += "." + "".join(result.fractional_digits)
                if result.is_negative:
                    reconstructed = "-" + reconstructed
                self.assertEqual(reconstructed, result.result)

    def test_known_teaching_cases(self):
        self.assertEqual(convert("255", 10, 16).result, "FF")
        self.assertEqual(convert("10.5", 10, 2).result, "1010.1")
        self.assertEqual(convert("A.8", 16, 2).result, "1010.1")
        self.assertEqual(convert("-10.5", 10, 2).result, "-1010.1")
        self.assertEqual(convert("0.5", 10, 2).result, "0.1")

    def test_precision_contract_at_lower_and_upper_bounds(self):
        one_digit = convert("0.1", 10, 2, max_precision=1)
        self.assertEqual(one_digit.result, "0.0")
        self.assertTrue(one_digit.truncated)
        self.assertEqual(one_digit.display_result, "≈ 0.0")

        max_digits = convert("0.1", 10, 2, max_precision=20)
        self.assertEqual(len(max_digits.fractional_digits), 20)
        self.assertTrue(max_digits.truncated)
        self.assertEqual(
            len(max_digits.verification_steps),
            len(max_digits.integer_digits) + 20 + 1,
        )

    def test_invalid_inputs_never_return_partial_result(self):
        invalid_cases = [
            ("", 10, 2, 12),
            ("12", 2, 10, 12),
            ("1.2.3", 10, 2, 12),
            ("G", 16, 2, 12),
            ("1" * 33, 2, 10, 12),
        ]
        for raw, source_base, target_base, precision in invalid_cases:
            with self.subTest(raw=raw):
                with self.assertRaises(ConversionError):
                    convert(raw, source_base, target_base, precision)

    def test_result_can_be_reparsed_in_target_base(self):
        for raw, source_base, target_base in (
            ("10.5", 10, 2),
            ("255.75", 10, 16),
            ("123.45", 8, 16),
        ):
            result = convert(raw, source_base, target_base, max_precision=20)
            reparsed = parse_number(result.result, target_base)
            evaluated = evaluate_in_base(result.result, target_base)
            self.assertEqual(reparsed.magnitude, abs(evaluated))
            if not result.truncated:
                self.assertEqual(reparsed.magnitude, result.magnitude)


if __name__ == "__main__":
    unittest.main()
