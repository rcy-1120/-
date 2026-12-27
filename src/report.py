"""Structured and human-readable reports for a conversion result.

The report layer is deliberately independent from Tkinter.  The desktop app,
the command-line tools and the tests all share the same serialization format.
"""

from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path
from typing import Any

from . import __version__
from .converter import ConversionResult, format_fraction

REPORT_SCHEMA_VERSION = "2.0"


def _json_ready(value: Any) -> Any:
    """Convert exact rationals and step metadata into JSON-safe values."""

    if isinstance(value, Fraction):
        return {"numerator": value.numerator, "denominator": value.denominator}
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_ready(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _escape_table(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def report_to_dict(result: ConversionResult) -> dict[str, Any]:
    """Return a deterministic, JSON-serializable report for ``result``."""

    verification = result.verification_steps[-1].meta
    steps: list[dict[str, Any]] = []
    for index, step in enumerate(result.steps, start=1):
        steps.append(
            {
                "index": index,
                "stage": step.stage,
                "kind": step.kind,
                "title": step.title,
                "expression": step.expression,
                "explanation": step.explanation,
                "meta": _json_ready(step.meta),
            }
        )
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "generator": f"Radix Lab {__version__}",
        "summary": {
            "raw_input": result.raw_input,
            "normalized_input": result.normalized_input,
            "source_base": result.source_base,
            "target_base": result.target_base,
            "max_precision": result.max_precision,
            "result": result.result,
            "display_result": result.display_result,
            "truncated": result.truncated,
            "exact": not result.truncated,
            "is_negative": result.is_negative,
            "integer_digit_count": len(result.integer_digits),
            "fractional_digit_count": len(result.fractional_digits),
            "total_steps": len(result.steps),
            "input_value": format_fraction(result.value),
            "magnitude": format_fraction(result.magnitude),
            "verification_total": format_fraction(verification["total"]),
            "difference": format_fraction(verification["difference"]),
        },
        "steps": steps,
    }


def render_markdown(result: ConversionResult) -> str:
    """Render a classroom-friendly Markdown report with every step."""

    verification = result.verification_steps[-1]
    summary = verification.meta
    status = "≈ 近似结果（达到精度上限后截断）" if result.truncated else "✓ 精确结果"
    lines = [
        "# 进位制转换演算报告",
        "",
        f"> 由 Radix Lab {__version__} 自动生成 · 全过程使用精确有理数演算",
        "",
        "## 结果摘要",
        "",
        "| 项目 | 内容 |",
        "| --- | --- |",
        f"| 原始输入 | `{_escape_table(result.raw_input.strip())}` |",
        f"| 规范化输入 | `{_escape_table(result.normalized_input)}` |",
        f"| 转换方向 | {result.source_base} 进制 → {result.target_base} 进制 |",
        f"| 小数位数上限 | {result.max_precision} 位 |",
        f"| 转换结果 | **`{_escape_table(result.display_result)}`** |",
        f"| 结果性质 | {status} |",
        f"| 位数统计 | 整数 {len(result.integer_digits)} 位 · 小数 {len(result.fractional_digits)} 位 |",
        f"| 总步数 | {len(result.steps)} 步 |",
        f"| 按权展开值 | {format_fraction(summary['total'])} |",
        f"| 与原数差值 | {format_fraction(summary['difference'])} |",
        "",
    ]

    if result.truncated:
        lines.extend(
            [
                "> **近似提示**：小数部分在达到上限后仍有剩余，因此结果是截断近似值，"
                "不是四舍五入，也不应当作精确值。",
                "",
            ]
        )

    lines.extend(["## 分步演算", ""])
    groups = (
        ("整数部分 · 除基取余", result.integer_steps),
        ("小数部分 · 乘基取整", result.fraction_steps),
        ("按权展开 · 验算", result.verification_steps),
    )
    step_number = 1
    for heading, group in groups:
        lines.extend([f"### {heading}（{len(group)} 步）", ""])
        if not group:
            lines.extend(["本题没有这一类步骤。", ""])
            continue
        for step in group:
            lines.extend(
                [
                    f"{step_number}. **{step.title}**",
                    "",
                    f"   `{step.expression}`",
                    "",
                    f"   {step.explanation}",
                    "",
                ]
            )
            step_number += 1

    lines.extend(
        [
            "## 验算结论",
            "",
            verification.explanation,
            "",
            "---",
            "",
            "本报告由程序依据精确演算结果生成，适合课堂展示、错题复盘与学习存档。",
            "",
        ]
    )
    return "\n".join(lines)


def write_report(
    result: ConversionResult, path: str | Path, format: str | None = None
) -> Path:
    """Write a Markdown or JSON report and return the written path.

    ``format`` defaults to the destination suffix (``.json``, ``.md`` or
    ``.markdown``).  ``.txt`` is treated as Markdown text for convenience.
    """

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    chosen = (format or destination.suffix.lstrip(".")).lower()
    if chosen == "json":
        payload = json.dumps(report_to_dict(result), ensure_ascii=False, indent=2) + "\n"
    elif chosen in {"md", "markdown", "txt", ""}:
        payload = render_markdown(result)
    else:
        raise ValueError(f"不支持的报告格式：{format or destination.suffix}")
    with destination.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(payload)
    return destination
