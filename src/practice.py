"""Deterministic classroom exercise generation, grading and worksheet output.

Every generated exercise is verified through :func:`src.converter.convert`.
The same seed therefore produces the same paper and answer key, which makes
the module suitable for printable worksheets and reproducible tests.
"""

from __future__ import annotations

import random
import unicodedata
from dataclasses import dataclass
from typing import Iterable, Sequence

from .converter import (
    DEFAULT_PRECISION,
    ConversionResult,
    convert,
    format_fraction,
)

LEVEL_BASIC = "基础"
LEVEL_INTERMEDIATE = "进阶"
LEVEL_CHALLENGE = "挑战"
LEVELS: tuple[str, ...] = (LEVEL_BASIC, LEVEL_INTERMEDIATE, LEVEL_CHALLENGE)
LEVEL_ALIASES = {
    "all": LEVELS,
    "mixed": LEVELS,
    "basic": (LEVEL_BASIC,),
    "easy": (LEVEL_BASIC,),
    "medium": (LEVEL_INTERMEDIATE,),
    "intermediate": (LEVEL_INTERMEDIATE,),
    "hard": (LEVEL_CHALLENGE,),
    "challenge": (LEVEL_CHALLENGE,),
}

BASE_NAMES = {2: "二进制", 8: "八进制", 10: "十进制", 16: "十六进制"}
SECTION_NUMBERS = {LEVEL_BASIC: "一", LEVEL_INTERMEDIATE: "二", LEVEL_CHALLENGE: "三"}


@dataclass(frozen=True)
class PracticeItem:
    """One exercise plus its verified answer and feedback."""

    level: str
    prompt: str
    input_value: str
    source_base: int
    target_base: int
    precision: int
    expected_result: str
    display_result: str
    truncated: bool
    step_count: int
    hint: str
    verification: str


def _base_name(base: int) -> str:
    return BASE_NAMES.get(base, f"{base} 进制")


def _int_to_base(value: int, base: int) -> str:
    digits = "0123456789ABCDEF"
    if value == 0:
        return "0"
    out: list[str] = []
    while value:
        value, remainder = divmod(value, base)
        out.append(digits[remainder])
    return "".join(reversed(out))


def _verification_note(result: ConversionResult) -> str:
    summary = result.verification_steps[-1].meta
    total = format_fraction(summary["total"])
    if summary["exact"]:
        return f"按权展开求和为 {total}，与原数绝对值一致，结果精确。"
    difference = format_fraction(summary["difference"])
    return (
        f"当前结果只是原数绝对值 {format_fraction(result.magnitude)} 的 "
        f"{result.max_precision} 位截断近似；显示结果的按权展开值是 {total}，"
        f"与原数相差 {difference}。"
    )


def _make_item(
    level: str,
    raw: str,
    source_base: int,
    target_base: int,
    precision: int,
    hint: str,
    *,
    expect_truncated: bool,
) -> PracticeItem:
    result = convert(raw, source_base, target_base, precision)
    if result.truncated != expect_truncated:
        raise ValueError(
            f"exercise contract mismatch for {raw} ({source_base}->{target_base}): "
            f"truncated={result.truncated}, expected={expect_truncated}"
        )
    direction = f"{_base_name(source_base)} → {_base_name(target_base)}"
    prompt = f"把 `{raw}`（{_base_name(source_base)}）转换为{_base_name(target_base)}，写出转换结果。"
    if result.truncated:
        prompt += f"（小数最多保留 {precision} 位，结果按上限截断）"
    return PracticeItem(
        level=level,
        prompt=prompt,
        input_value=raw,
        source_base=source_base,
        target_base=target_base,
        precision=precision,
        expected_result=result.result,
        display_result=result.display_result,
        truncated=result.truncated,
        step_count=len(result.steps),
        hint=f"{direction}。{hint}",
        verification=_verification_note(result),
    )


def _basic_exercise(rng: random.Random) -> PracticeItem:
    pairs = ((10, 2), (10, 16), (2, 10), (10, 8), (8, 10), (16, 2), (2, 16), (16, 10))
    source_base, target_base = rng.choice(pairs)
    value = rng.randint(5, 1023)
    raw = _int_to_base(value, source_base)
    return _make_item(
        LEVEL_BASIC,
        raw,
        source_base,
        target_base,
        DEFAULT_PRECISION,
        "整数部分不断除以目标进制，余数从下往上读。",
        expect_truncated=False,
    )


def _intermediate_exercise(rng: random.Random) -> PracticeItem:
    mode = rng.randrange(4)
    hint = "小数部分不断乘目标进制，依次取整数部分；这道题的小数部分会乘到 0。"
    if mode == 0:
        # Finite decimal fractions whose reduced denominator is a power of two.
        raw = f"{rng.randint(1, 63)}.{rng.choice(('5', '25', '75', '125', '375', '625', '875'))}"
        return _make_item(
            LEVEL_INTERMEDIATE,
            raw,
            10,
            rng.choice((2, 4, 8, 16)),
            DEFAULT_PRECISION,
            hint,
            expect_truncated=False,
        )
    if mode == 1:
        # Any finite hexadecimal fraction is a power-of-two fraction.
        fraction = rng.choice("123456789ABCDEF") + "".join(
            rng.choice("0123456789ABCDEF") for _ in range(rng.choice((0, 1)))
        )
        raw = f"{_int_to_base(rng.randint(1, 4095), 16)}.{fraction}"
        return _make_item(
            LEVEL_INTERMEDIATE,
            raw,
            16,
            rng.choice((2, 8, 10)),
            DEFAULT_PRECISION,
            hint + "字母 A–F 表示 10–15，读数时按对应数值计算。",
            expect_truncated=False,
        )
    if mode == 2:
        fraction = rng.choice("01") + "".join(
            rng.choice("01") for _ in range(rng.randint(1, 3))
        )
        if set(fraction) == {"0"}:
            fraction = fraction[:-1] + "1"
        raw = f"{_int_to_base(rng.randint(1, 63), 2)}.{fraction}"
        return _make_item(
            LEVEL_INTERMEDIATE,
            raw,
            2,
            rng.choice((8, 10, 16)),
            DEFAULT_PRECISION,
            hint,
            expect_truncated=False,
        )
    fraction = rng.choice("1234567") + "".join(
        rng.choice("01234567") for _ in range(rng.choice((0, 1)))
    )
    raw = f"{_int_to_base(rng.randint(1, 255), 8)}.{fraction}"
    return _make_item(
        LEVEL_INTERMEDIATE,
        raw,
        8,
        rng.choice((2, 10, 16)),
        DEFAULT_PRECISION,
        hint,
        expect_truncated=False,
    )


def _challenge_exercise(rng: random.Random) -> PracticeItem:
    mode = rng.randrange(5)
    if mode == 0:
        raw = f"{rng.randint(1, 15)}.{rng.choice(('1', '2', '3', '6', '7', '9'))}"
        precision = rng.choice((6, 8, 10))
        return _make_item(
            LEVEL_CHALLENGE,
            raw,
            10,
            rng.choice((2, 4, 8)),
            precision,
            "小数部分不会乘到 0：算到上限后停止，结果只是近似值，记得写“≈”。",
            expect_truncated=True,
        )
    if mode == 1:
        raw = f"{rng.randint(1, 20)}.{rng.choice(('1', '3', '7', '9'))}"
        precision = rng.choice((5, 6, 8))
        return _make_item(
            LEVEL_CHALLENGE,
            raw,
            10,
            rng.choice((3, 6, 7, 12, 14)),
            precision,
            "换到非 2、5 因子相关的进制时，小数部分可能循环；到精度上限就截断。",
            expect_truncated=True,
        )
    if mode == 2:
        raw = (
            f"{_int_to_base(rng.randint(1, 20), 3)}."
            f"{rng.choice(('1', '2', '11', '21'))}"
        )
        precision = rng.choice((5, 6, 8))
        return _make_item(
            LEVEL_CHALLENGE,
            raw,
            3,
            rng.choice((2, 5, 10)),
            precision,
            "三进制数字只允许 0、1、2；分母含因数 3，转换后可能无限循环。",
            expect_truncated=True,
        )
    if mode == 3:
        raw = f"-{rng.randint(1, 15)}.{rng.choice(('1', '3', '7'))}"
        precision = rng.choice((6, 8, 10))
        return _make_item(
            LEVEL_CHALLENGE,
            raw,
            10,
            rng.choice((2, 4, 8)),
            precision,
            "先按绝对值演算，最后保留负号；小数部分不会乘到 0，结果前要写“≈”。",
            expect_truncated=True,
        )
    fraction = rng.choice("123456789ABCDEF") + "".join(
        rng.choice("0123456789ABCDEF") for _ in range(rng.choice((0, 1)))
    )
    raw = "-" + _int_to_base(rng.randint(1, 511), 16) + "." + fraction
    return _make_item(
        LEVEL_CHALLENGE,
        raw,
        16,
        10,
        DEFAULT_PRECISION,
        "先按绝对值演算，最后保留负号；这道题的小数部分能乘到 0，结果是精确值。",
        expect_truncated=False,
    )


def _normalize_levels(levels: Iterable[str] | None) -> tuple[str, ...]:
    if levels is None:
        return LEVELS
    if isinstance(levels, str):
        requested = [levels]
    else:
        requested = list(levels)
    if not requested:
        raise ValueError("至少需要选择一个练习层级。")
    invalid = [level for level in requested if level not in LEVELS]
    if invalid:
        raise ValueError(f"未知练习层级：{', '.join(map(str, invalid))}")
    return tuple(level for level in LEVELS if level in requested)


def generate_exercises(
    count: int = 8, seed: int = 2026, levels: Iterable[str] | None = None
) -> tuple[PracticeItem, ...]:
    """Generate ``count`` deterministic, converter-verified exercises."""

    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 30:
        raise ValueError("题目数量必须是 1 到 30 之间的整数。")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("随机种子必须是整数。")
    selected = _normalize_levels(levels)
    rng = random.Random(seed)
    factories = {
        LEVEL_BASIC: _basic_exercise,
        LEVEL_INTERMEDIATE: _intermediate_exercise,
        LEVEL_CHALLENGE: _challenge_exercise,
    }
    base_count, extra = divmod(count, len(selected))
    items: list[PracticeItem] = []
    seen: set[str] = set()
    for index, level in enumerate(selected):
        wanted = base_count + (1 if index < extra else 0)
        produced = 0
        attempts = 0
        while produced < wanted:
            attempts += 1
            if attempts > 200:
                raise RuntimeError(f"无法为“{level}”生成足够的不重复题目。")
            item = factories[level](rng)
            if item.prompt in seen:
                continue
            seen.add(item.prompt)
            items.append(item)
            produced += 1
    return tuple(items)


def normalize_answer(text: str) -> str:
    """Normalize a learner's typed answer for tolerant, exact comparison."""

    if not isinstance(text, str):
        return ""
    normalized = unicodedata.normalize("NFKC", text).strip().upper()
    normalized = normalized.replace("−", "-").replace("–", "-")
    normalized = normalized.lstrip("≈").strip()
    normalized = "".join(normalized.split())
    if normalized.startswith("+"):
        normalized = normalized[1:]
    negative = normalized.startswith("-")
    if negative:
        normalized = normalized[1:]
    if not normalized or normalized.count(".") > 1:
        return normalized if not negative else "-" + normalized
    integer_part, dot, fractional_part = normalized.partition(".")
    integer_part = integer_part.lstrip("0") or "0"
    fractional_part = fractional_part.rstrip("0") if dot else ""
    canonical = integer_part + ("." + fractional_part if fractional_part else "")
    if canonical == "0":
        return "0"
    return ("-" if negative else "") + canonical


def grade_answer(item: PracticeItem, submitted: str) -> bool:
    """Return whether ``submitted`` matches the verified displayed result."""

    expected = normalize_answer(item.display_result)
    return bool(expected) and normalize_answer(submitted) == expected


def _ordered_groups(items: Sequence[PracticeItem]) -> list[tuple[str, list[PracticeItem]]]:
    order = {level: index for index, level in enumerate(LEVELS)}
    groups: dict[str, list[PracticeItem]] = {}
    for item in items:
        groups.setdefault(item.level, []).append(item)
    return sorted(groups.items(), key=lambda pair: order.get(pair[0], len(LEVELS)))


def _paper_header(title: str, note: str) -> list[str]:
    return [
        f"# {title}",
        "",
        f"> Radix Lab 2.0 · {note}",
        "",
        "姓名：____________________　日期：____________　得分：__________",
        "",
        "## 作答说明",
        "",
        "1. 先写转换结果；需要近似时保留题目要求的位数，并在结果前写“≈”。",
        "2. 在草稿区写出关键余数、小数位或位权项，再用按权展开验算。",
        "3. 字母 A–F 表示 10–15；输入和答案中的字母不区分大小写。",
        "",
    ]


def render_worksheet(items: Sequence[PracticeItem], title: str = "进位制转换闯关练习单") -> str:
    """Render a student worksheet without answers."""

    if not items:
        raise ValueError("至少需要一道题才能生成练习单。")
    lines = _paper_header(title, "可打印练习单（学生版）")
    lines.extend(["## 题目", ""])
    number = 1
    for level, group in _ordered_groups(items):
        lines.extend([f"### {SECTION_NUMBERS.get(level, level)}、{level}题（{len(group)} 题）", ""])
        for item in group:
            lines.extend(
                [
                    f"{number}. {item.prompt}",
                    "",
                    "   我的结果：`____________________`　　读数方向：`____________________`",
                    "",
                ]
            )
            number += 1
    lines.extend(
        [
            "---",
            "",
            "自查提示：整数余数从下往上读；小数位从上往下读；最后用按权展开检查结果。",
            "",
        ]
    )
    return "\n".join(lines)


def render_answer_key(
    items: Sequence[PracticeItem], title: str = "进位制转换闯关练习单 · 参考答案"
) -> str:
    """Render an answer key with per-question hints and verification notes."""

    if not items:
        raise ValueError("至少需要一道题才能生成参考答案。")
    lines = [
        f"# {title}",
        "",
        "> Radix Lab 2.0 · 教师版（学生练习单请单独打印，不附带本页）",
        "",
        "## 答案速查",
        "",
        "| 题号 | 层级 | 输入与方向 | 结果 | 步数 | 性质 |",
        "| ---: | --- | --- | --- | ---: | --- |",
    ]
    ordered: list[PracticeItem] = []
    for _level, group in _ordered_groups(items):
        ordered.extend(group)
    for number, item in enumerate(ordered, start=1):
        direction = f"`{item.input_value}` · {item.source_base}→{item.target_base}"
        nature = "近似（截断）" if item.truncated else "精确"
        lines.append(
            f"| {number} | {item.level} | {direction} | `{item.display_result}` | {item.step_count} | {nature} |"
        )
    lines.extend(["", "## 分题解析", ""])
    for number, item in enumerate(ordered, start=1):
        status = "近似值（按上限直接截断，不四舍五入）" if item.truncated else "精确值"
        lines.extend(
            [
                f"### {number}. {item.level}题　`{item.display_result}`",
                "",
                f"- **结果性质：** {status}；共 {item.step_count} 个演示步骤。",
                f"- **读数提示：** {item.hint}",
                f"- **验算说明：** {item.verification}",
                "",
            ]
        )
    lines.extend(
        [
            "---",
            "",
            "评分建议：基础题 4 分、进阶题 5 分、挑战题 6 分；近似题漏写“≈”扣 1 分。",
            "",
        ]
    )
    return "\n".join(lines)
