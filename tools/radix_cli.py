#!/usr/bin/env python3
"""Command-line companion for Radix Lab 2.0.

Examples:
    python tools/radix_cli.py convert 10.5 -t 2 --format markdown
    python tools/radix_cli.py check-examples examples/classroom_cases.json
    python tools/radix_cli.py practice --count 8 --seed 20261227 --out-dir 课堂资源
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import __version__  # noqa: E402
from src.converter import (  # noqa: E402
    DEFAULT_PRECISION,
    ConversionError,
    ConversionResult,
    convert,
)
from src.practice import (  # noqa: E402
    LEVEL_ALIASES,
    generate_exercises,
    render_answer_key,
    render_worksheet,
)
from src.report import render_markdown, report_to_dict, write_report  # noqa: E402


def _configure_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _load_cases(path: str | Path) -> list[dict[str, Any]]:
    source = Path(path)
    if not source.is_file():
        raise ValueError(f"找不到用例文件：{source}")
    suffix = source.suffix.lower()
    if suffix == ".json":
        try:
            payload = json.loads(source.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as error:
            raise ValueError(f"JSON 解析失败：{error}") from error
        rows = payload.get("cases") if isinstance(payload, dict) else payload
        if not isinstance(rows, list):
            raise ValueError("JSON 用例文件必须包含 cases 数组。")
    elif suffix == ".csv":
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
    else:
        raise ValueError("只支持 .json 或 .csv 用例文件。")
    if not rows:
        raise ValueError("用例文件为空。")
    return [dict(row) for row in rows]


def _case_id(row: dict[str, Any], index: int) -> str:
    return str(row.get("id") or f"case_{index:02d}")


def _safe_name(text: str) -> str:
    return re.sub(r"[^0-9A-Za-z_.-]+", "_", text).strip("._") or "case"


def _result_for_case(row: dict[str, Any]) -> ConversionResult:
    if "input" not in row or "source_base" not in row or "target_base" not in row:
        raise ValueError("用例必须包含 input、source_base、target_base 字段。")
    precision = row.get("precision", DEFAULT_PRECISION)
    if precision in (None, ""):
        precision = DEFAULT_PRECISION
    return convert(
        str(row["input"]),
        int(row["source_base"]),
        int(row["target_base"]),
        int(precision),
    )


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes", "是"}:
            return True
        if lowered in {"false", "0", "no", "否"}:
            return False
    raise ValueError(f"无法把 {value!r} 解析为布尔值。")


def command_convert(args: argparse.Namespace) -> int:
    try:
        result = convert(args.number, args.source_base, args.target_base, args.precision)
    except ConversionError as error:
        print(f"CONVERSION_ERROR [{error.code}] {error.message}", file=sys.stderr)
        return 2
    if args.format == "json":
        text = json.dumps(report_to_dict(result), ensure_ascii=False, indent=2) + "\n"
    elif args.format == "markdown":
        text = render_markdown(result)
    else:
        nature = "近似（达到精度上限后截断）" if result.truncated else "精确"
        text = (
            f"{result.display_result}\n"
            f"{result.source_base} 进制 → {result.target_base} 进制"
            f" · {len(result.steps)} 步 · {nature}\n"
        )
    if args.output:
        _write_text(Path(args.output), text)
        print(f"已写入：{args.output}")
    else:
        sys.stdout.write(text)
    return 0


def command_check_examples(args: argparse.Namespace) -> int:
    try:
        rows = _load_cases(args.file)
    except ValueError as error:
        print(f"输入有误：{error}", file=sys.stderr)
        return 2
    failed = 0
    for index, row in enumerate(rows, start=1):
        case_id = _case_id(row, index)
        try:
            result = _result_for_case(row)
        except (ConversionError, TypeError, ValueError) as error:
            print(f"FAIL {case_id}: {error}")
            failed += 1
            continue
        mismatches: list[str] = []
        checks = (
            ("expected_result", result.result, str),
            ("expected_display_result", result.display_result, str),
            ("expected_truncated", result.truncated, _as_bool),
            ("expected_steps", len(result.steps), int),
        )
        for field, actual, caster in checks:
            if field not in row or row[field] in (None, ""):
                continue
            try:
                expected = caster(row[field])
            except (TypeError, ValueError) as error:
                mismatches.append(f"{field} 无效（{error}）")
                continue
            if actual != expected:
                mismatches.append(f"{field}: 期望 {expected!r}，实际 {actual!r}")
        if mismatches:
            failed += 1
            print(f"FAIL {case_id}: " + "；".join(mismatches))
        else:
            shown = result.display_result
            print(f"OK   {case_id}: {shown}（{len(result.steps)} 步）")
    if failed:
        print(f"EXAMPLES_FAILED total={len(rows)} failed={failed}")
        return 1
    print(f"EXAMPLES_OK count={len(rows)}")
    return 0


def command_batch(args: argparse.Namespace) -> int:
    try:
        rows = _load_cases(args.input)
    except ValueError as error:
        print(f"输入有误：{error}", file=sys.stderr)
        return 2
    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
    combined_parts: list[str] = ["# 批量转换报告", ""]
    failed = 0
    succeeded = 0
    extension = "json" if args.format == "json" else "md"
    for index, row in enumerate(rows, start=1):
        case_id = _case_id(row, index)
        try:
            result = _result_for_case(row)
        except (ConversionError, TypeError, ValueError) as error:
            failed += 1
            print(f"FAIL {case_id}: {error}")
            continue
        expected = row.get("expected_result")
        if expected not in (None, ""):
            if result.result != str(expected):
                failed += 1
                print(
                    f"FAIL {case_id}: 期望结果 {expected!r}，实际 {result.result!r}"
                )
                continue
        succeeded += 1
        print(f"OK   {case_id}: {result.display_result}（{len(result.steps)} 步）")
        if out_dir is not None:
            target = out_dir / f"{_safe_name(case_id)}.{extension}"
            write_report(result, target, "json" if args.format == "json" else "md")
        if args.format == "markdown":
            combined_parts.extend([f"## {case_id}", "", render_markdown(result), ""])
    if args.combined:
        _write_text(Path(args.combined), "\n".join(combined_parts))
        print(f"合并报告：{args.combined}")
    if out_dir is not None:
        print(f"输出目录：{out_dir}")
    print(f"BATCH_DONE total={len(rows)} ok={succeeded} failed={failed}")
    return 1 if failed else 0


def command_practice(args: argparse.Namespace) -> int:
    if args.level not in LEVEL_ALIASES:
        print(f"未知层级：{args.level}", file=sys.stderr)
        return 2
    try:
        items = generate_exercises(args.count, args.seed, LEVEL_ALIASES[args.level])
    except ValueError as error:
        print(f"生成练习失败：{error}", file=sys.stderr)
        return 2
    worksheet = render_worksheet(items)
    answer_key = render_answer_key(items)
    if args.out_dir:
        out_dir = Path(args.out_dir)
        student_path = out_dir / "闯关练习单.md"
        answer_path = out_dir / "闯关练习单_参考答案.md"
        _write_text(student_path, worksheet + "\n")
        _write_text(answer_path, answer_key + "\n")
        print(f"已生成学生版：{student_path}")
        print(f"已生成教师版：{answer_path}")
        print(f"PRACTICE_OK count={len(items)} seed={args.seed} level={args.level}")
    else:
        sys.stdout.write(worksheet + "\n\n---\n\n" + answer_key)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="radix-cli",
        description="Radix Lab 2.0：进位制转换、报告导出、题库对拍与练习单生成。",
    )
    parser.add_argument("--version", action="version", version=f"Radix Lab {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    convert_parser = subparsers.add_parser("convert", help="转换一个数并输出摘要或完整报告")
    convert_parser.add_argument("number", help="待转换的数，例如 10.5、A.8、-101.01")
    convert_parser.add_argument(
        "-f", "--from-base", dest="source_base", type=int, default=10, help="源进制（默认 10）"
    )
    convert_parser.add_argument(
        "-t", "--to-base", dest="target_base", type=int, default=2, help="目标进制（默认 2）"
    )
    convert_parser.add_argument(
        "-p", "--precision", type=int, default=DEFAULT_PRECISION, help="小数最大位数（默认 12）"
    )
    convert_parser.add_argument(
        "--format", choices=("text", "markdown", "json"), default="text", help="输出格式"
    )
    convert_parser.add_argument("-o", "--output", help="写入文件（UTF-8）而非标准输出")
    convert_parser.set_defaults(handler=command_convert)

    check_parser = subparsers.add_parser("check-examples", help="核对课堂用例中的预期结果")
    check_parser.add_argument("file", help="JSON 或 CSV 用例文件")
    check_parser.set_defaults(handler=command_check_examples)

    batch_parser = subparsers.add_parser("batch", help="批量转换 JSON / CSV 用例并导出报告")
    batch_parser.add_argument("input", help="JSON 或 CSV 输入文件")
    batch_parser.add_argument("--out-dir", help="每道题单独输出报告的目录")
    batch_parser.add_argument("--combined", help="额外写出合并的 Markdown 报告")
    batch_parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    batch_parser.set_defaults(handler=command_batch)

    practice_parser = subparsers.add_parser("practice", help="生成可打印练习单与参考答案")
    practice_parser.add_argument("--count", type=int, default=8, help="题目数量 1–30（默认 8）")
    practice_parser.add_argument("--seed", type=int, default=2026, help="可复现的随机种子")
    practice_parser.add_argument(
        "--level",
        choices=tuple(LEVEL_ALIASES),
        default="all",
        help="练习层级（默认 all）",
    )
    practice_parser.add_argument("--out-dir", help="同时生成学生版与教师版文件的目录")
    practice_parser.set_defaults(handler=command_practice)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_streams()
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return int(args.handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
