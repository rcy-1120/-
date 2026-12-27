"""Pure conversion and step-generation logic.

This module deliberately has no UI or third-party dependencies.  Every value
is kept as an exact integer or Fraction so the generated steps are reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any

DIGITS = "0123456789ABCDEF"
MIN_BASE = 2
MAX_BASE = 16
MAX_INPUT_DIGITS = 32
MIN_PRECISION = 1
MAX_PRECISION_LIMIT = 20
DEFAULT_PRECISION = 12

STAGE_LABELS = {
    "integer": "整数部分 · 除基取余",
    "fraction": "小数部分 · 乘基取整",
    "verify": "按权展开 · 验算",
}


class ConversionError(ValueError):
    """A validation error with a stable code for UI and tests."""

    def __init__(self, code: str, message: str, field: str = "input"):
        super().__init__(message)
        self.code = code
        self.message = message
        self.field = field


@dataclass(frozen=True)
class ParsedNumber:
    raw_input: str
    canonical: str
    is_negative: bool
    integer_value: int
    fraction: Fraction
    magnitude: Fraction


@dataclass(frozen=True)
class Step:
    kind: str
    stage: str
    title: str
    expression: str
    explanation: str
    meta: dict[str, Any]


@dataclass(frozen=True)
class ConversionResult:
    raw_input: str
    normalized_input: str
    source_base: int
    target_base: int
    max_precision: int
    is_negative: bool
    integer_digits: tuple[str, ...]
    fractional_digits: tuple[str, ...]
    integer_steps: tuple[Step, ...]
    fraction_steps: tuple[Step, ...]
    verification_steps: tuple[Step, ...]
    truncated: bool
    result: str
    magnitude: Fraction

    @property
    def steps(self) -> tuple[Step, ...]:
        return self.integer_steps + self.fraction_steps + self.verification_steps

    @property
    def value(self) -> Fraction:
        return -self.magnitude if self.is_negative else self.magnitude

    @property
    def display_result(self) -> str:
        prefix = "≈ " if self.truncated else ""
        return prefix + self.result

    @property
    def verification_total(self) -> Fraction:
        return self.verification_steps[-1].meta["total"]


def _check_base(base: Any, field: str) -> int:
    label = {
        "source_base": "源进制",
        "target_base": "目标进制",
    }.get(field, "进制")
    if (
        isinstance(base, bool)
        or not isinstance(base, int)
        or not (MIN_BASE <= base <= MAX_BASE)
    ):
        raise ConversionError(
            "BASE_OUT_OF_RANGE",
            f"{label}必须是 {MIN_BASE} 到 {MAX_BASE} 之间的整数。",
            field,
        )
    return base


def _check_precision(max_precision: Any) -> int:
    if (
        isinstance(max_precision, bool)
        or not isinstance(max_precision, int)
        or not (MIN_PRECISION <= max_precision <= MAX_PRECISION_LIMIT)
    ):
        raise ConversionError(
            "PRECISION_OUT_OF_RANGE",
            f"最大小数位数必须是 {MIN_PRECISION} 到 {MAX_PRECISION_LIMIT} 之间的整数。",
            "max_precision",
        )
    return max_precision


def format_fraction(value: Fraction | int) -> str:
    """Format an exact rational: finite decimal when possible, else a/b."""

    value = Fraction(value)
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    value = abs(value)
    numerator, denominator = value.numerator, value.denominator
    if denominator == 1:
        return sign + str(numerator)

    rest = denominator
    twos = fives = 0
    while rest % 2 == 0:
        rest //= 2
        twos += 1
    while rest % 5 == 0:
        rest //= 5
        fives += 1
    if rest != 1:
        return f"{sign}{numerator}/{denominator}"

    places = max(twos, fives)
    scaled = numerator * (10**places // denominator)
    text = str(scaled).zfill(places + 1)
    integer_part, fractional_part = text[:-places], text[-places:].rstrip("0")
    if fractional_part:
        return f"{sign}{integer_part}.{fractional_part}"
    return sign + integer_part


def parse_number(raw: str, base: int) -> ParsedNumber:
    base = _check_base(base, "source_base")
    if not isinstance(raw, str):
        raise ConversionError("INVALID_INPUT", "输入必须是文本。", "input")

    original = raw
    text = raw.strip().upper()
    if not text:
        raise ConversionError("EMPTY_INPUT", "请输入要转换的数。", "input")

    is_negative = False
    if text[0] in "+-":
        is_negative = text[0] == "-"
        text = text[1:]
        if not text:
            raise ConversionError("EMPTY_INPUT", "符号后面还需要数字。", "input")

    for char in text:
        if char in "+-":
            raise ConversionError(
                "INVALID_SIGN_POSITION",
                "正负号只能出现在最前面，且只能有一个。",
                "input",
            )

    if text.count(".") > 1:
        raise ConversionError("MULTIPLE_POINTS", "小数点最多只能出现一次。", "input")

    for char in text:
        if char != "." and char not in DIGITS:
            raise ConversionError(
                "INVALID_CHARACTER",
                "只能输入数字 0–9、字母 A–F、一个小数点和可选的前置正负号。",
                "input",
            )

    digits_only = text.replace(".", "")
    if not digits_only:
        raise ConversionError("EMPTY_INPUT", "请输入至少一位数字。", "input")
    if len(digits_only) > MAX_INPUT_DIGITS:
        raise ConversionError(
            "TOO_MANY_DIGITS",
            f"输入的数字位数不能超过 {MAX_INPUT_DIGITS} 位（不含小数点与符号）。",
            "input",
        )

    if "." in text:
        integer_text, fractional_text = text.split(".", 1)
    else:
        integer_text, fractional_text = text, ""
    integer_text = integer_text or "0"

    for char in digits_only:
        if DIGITS.index(char) >= base:
            raise ConversionError(
                "INVALID_DIGIT",
                f"数字“{char}”在 {base} 进制中无效；该进制可用的最大数字是 {DIGITS[base - 1]}。",
                "input",
            )

    integer_digits = [DIGITS.index(char) for char in integer_text]
    integer_value = 0
    for digit in integer_digits:
        integer_value = integer_value * base + digit

    raw_fraction_digits = [DIGITS.index(char) for char in fractional_text]
    if raw_fraction_digits:
        numerator = 0
        for digit in raw_fraction_digits:
            numerator = numerator * base + digit
        fraction = Fraction(numerator, base ** len(raw_fraction_digits))
    else:
        fraction = Fraction(0)

    normalized_integer_digits = list(integer_digits)
    while len(normalized_integer_digits) > 1 and normalized_integer_digits[0] == 0:
        normalized_integer_digits.pop(0)
    normalized_fraction_digits = list(raw_fraction_digits)
    while normalized_fraction_digits and normalized_fraction_digits[-1] == 0:
        normalized_fraction_digits.pop()

    if integer_value == 0 and fraction == 0:
        is_negative = False

    canonical = (
        ("-" if is_negative else "")
        + "".join(DIGITS[d] for d in normalized_integer_digits)
        + (
            "." + "".join(DIGITS[d] for d in normalized_fraction_digits)
            if normalized_fraction_digits
            else ""
        )
    )
    magnitude = Fraction(integer_value) + fraction
    return ParsedNumber(
        raw_input=original,
        canonical=canonical,
        is_negative=is_negative,
        integer_value=integer_value,
        fraction=fraction,
        magnitude=magnitude,
    )


def _integer_steps(
    integer_value: int, target_base: int
) -> tuple[tuple[Step, ...], tuple[str, ...]]:
    if integer_value == 0:
        step = Step(
            kind="integer_zero",
            stage="integer",
            title="整数部分为 0",
            expression="整数部分 0 → 直接写作 0",
            explanation="整数部分为 0，不需要继续除基，直接记为 0。",
            meta={"digit": "0", "digit_value": 0, "power": 0},
        )
        return (step,), ("0",)

    steps: list[Step] = []
    remainders: list[str] = []
    current = integer_value
    power = 0
    while current > 0:
        quotient, remainder = divmod(current, target_base)
        digit = DIGITS[remainder]
        digit_note = f"（{digit}）" if remainder >= 10 else ""
        steps.append(
            Step(
                kind="integer_division",
                stage="integer",
                title=f"第 {power + 1} 次除基",
                expression=(
                    f"{current} ÷ {target_base} = {quotient} …… "
                    f"余 {remainder}{digit_note}"
                ),
                explanation=(
                    f"余数 {remainder}（数字 {digit}）是整数部分从低到高的第 "
                    f"{power + 1} 位，对应位权 {target_base}^{power}。"
                    "全部除完后，余数要从下往上读取。"
                ),
                meta={
                    "dividend": current,
                    "divisor": target_base,
                    "quotient": quotient,
                    "remainder": remainder,
                    "digit": digit,
                    "digit_value": remainder,
                    "power": power,
                },
            )
        )
        remainders.append(digit)
        current = quotient
        power += 1
    return tuple(steps), tuple(reversed(remainders))


def _fraction_steps(
    fraction: Fraction, target_base: int, max_precision: int
) -> tuple[tuple[Step, ...], tuple[str, ...], Fraction, bool]:
    steps: list[Step] = []
    digits: list[str] = []
    current = fraction
    position = 0

    while current != 0 and position < max_precision:
        before = current
        product = before * target_base
        integer_part = product.numerator // product.denominator
        digit = DIGITS[integer_part]
        next_fraction = product - integer_part
        position += 1
        reached_limit = position == max_precision and next_fraction != 0
        digit_note = f"（{digit}）" if integer_part >= 10 else ""
        if next_fraction == 0:
            explanation = (
                f"取整数部分 {integer_part}（记作 {digit}）作为小数点后第 {position} 位；"
                "余下的小数部分为 0，小数部分到此结束。"
            )
        elif reached_limit:
            explanation = (
                f"取整数部分 {integer_part}（记作 {digit}）作为小数点后第 {position} 位；"
                f"已达到最大精度 {max_precision} 位，余下的小数部分不为 0，结果在此截断。"
            )
        else:
            explanation = (
                f"取整数部分 {integer_part}（记作 {digit}）作为小数点后第 {position} 位；"
                f"余下的小数部分继续乘 {target_base}。"
            )
        steps.append(
            Step(
                kind="fraction_multiply",
                stage="fraction",
                title=f"小数点后第 {position} 位",
                expression=(
                    f"{format_fraction(before)} × {target_base} = "
                    f"{format_fraction(product)} → 取整 {integer_part}{digit_note}，"
                    f"余下 {format_fraction(next_fraction)}"
                ),
                explanation=explanation,
                meta={
                    "before": before,
                    "product": product,
                    "digit_value": integer_part,
                    "digit": digit,
                    "next_fraction": next_fraction,
                    "position": position,
                    "reached_limit": reached_limit,
                },
            )
        )
        digits.append(digit)
        current = next_fraction

    return tuple(steps), tuple(digits), current, current != 0


def _verification_steps(
    integer_digits: tuple[str, ...],
    fractional_digits: tuple[str, ...],
    target_base: int,
    magnitude: Fraction,
    is_negative: bool,
    truncated: bool,
) -> tuple[Step, ...]:
    steps: list[Step] = []
    accumulated = Fraction(0)
    serial = 0

    for index, digit in enumerate(integer_digits):
        exponent = len(integer_digits) - 1 - index
        value = Fraction(DIGITS.index(digit)) * (target_base**exponent)
        accumulated += value
        serial += 1
        steps.append(
            Step(
                kind="verify_term",
                stage="verify",
                title=f"位权项 {serial}",
                expression=f"{digit} × {target_base}^{exponent} = {format_fraction(value)}",
                explanation=(
                    f"整数部分第 {index + 1} 位是 {digit}，位权为 {target_base}^{exponent}，"
                    f"这一位的贡献是 {format_fraction(value)}。"
                ),
                meta={
                    "digit": digit,
                    "digit_value": DIGITS.index(digit),
                    "exponent": exponent,
                    "value": value,
                    "accumulated": accumulated,
                    "part": "integer",
                },
            )
        )

    for index, digit in enumerate(fractional_digits):
        exponent = -(index + 1)
        value = Fraction(DIGITS.index(digit), target_base ** (index + 1))
        accumulated += value
        serial += 1
        steps.append(
            Step(
                kind="verify_term",
                stage="verify",
                title=f"位权项 {serial}",
                expression=f"{digit} × {target_base}^{exponent} = {format_fraction(value)}",
                explanation=(
                    f"小数部分第 {index + 1} 位是 {digit}，位权为 {target_base}^{exponent}，"
                    f"这一位的贡献是 {format_fraction(value)}。"
                ),
                meta={
                    "digit": digit,
                    "digit_value": DIGITS.index(digit),
                    "exponent": exponent,
                    "value": value,
                    "accumulated": accumulated,
                    "part": "fraction",
                },
            )
        )

    terms = [step.meta["value"] for step in steps]
    total = sum(terms, Fraction(0))
    difference = abs(magnitude - total)
    exact = not truncated
    expression = " + ".join(format_fraction(term) for term in terms) + (
        f" = {format_fraction(total)}"
    )
    if truncated:
        explanation = (
            f"按权展开得到 {format_fraction(total)}，与原数绝对值 "
            f"{format_fraction(magnitude)} 相差 {format_fraction(difference)}；"
            "因为小数位数达到上限，当前结果被截断，只是近似值。"
        )
    else:
        explanation = (
            f"所有位权项相加得到 {format_fraction(total)}，与原数绝对值 "
            f"{format_fraction(magnitude)} 一致，验算通过。"
        )
    if is_negative:
        explanation += "原数为负，转换结果已保留负号。"

    steps.append(
        Step(
            kind="verify_sum",
            stage="verify",
            title="求和验算",
            expression=expression,
            explanation=explanation,
            meta={
                "total": total,
                "original_magnitude": magnitude,
                "difference": difference,
                "exact": exact,
                "truncated": truncated,
            },
        )
    )
    return tuple(steps)


def convert(
    raw: str,
    source_base: int,
    target_base: int,
    max_precision: int = DEFAULT_PRECISION,
) -> ConversionResult:
    """Convert a base-2..16 number and return a replayable list of steps.

    The input may contain an optional leading sign, one radix point and up to
    32 significant digits.  Fractional conversion stops at max_precision.
    """

    source_base = _check_base(source_base, "source_base")
    target_base = _check_base(target_base, "target_base")
    max_precision = _check_precision(max_precision)
    parsed = parse_number(raw, source_base)

    integer_steps, integer_digits = _integer_steps(parsed.integer_value, target_base)
    if parsed.fraction == 0:
        fraction_steps: tuple[Step, ...] = ()
        fractional_digits: tuple[str, ...] = ()
        remaining_fraction = Fraction(0)
        truncated = False
    else:
        fraction_steps, fractional_digits, remaining_fraction, truncated = _fraction_steps(
            parsed.fraction, target_base, max_precision
        )

    result_text = "".join(integer_digits)
    if fractional_digits:
        result_text += "." + "".join(fractional_digits)
    if parsed.is_negative:
        result_text = "-" + result_text

    verification_steps = _verification_steps(
        integer_digits,
        fractional_digits,
        target_base,
        parsed.magnitude,
        parsed.is_negative,
        truncated,
    )
    return ConversionResult(
        raw_input=parsed.raw_input,
        normalized_input=parsed.canonical,
        source_base=source_base,
        target_base=target_base,
        max_precision=max_precision,
        is_negative=parsed.is_negative,
        integer_digits=integer_digits,
        fractional_digits=fractional_digits,
        integer_steps=integer_steps,
        fraction_steps=fraction_steps,
        verification_steps=verification_steps,
        truncated=truncated,
        result=result_text,
        magnitude=parsed.magnitude,
    )
