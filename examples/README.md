# 课堂示例与回归用例

本目录提供可直接运行的“题目 + 预期结果”数据，既可用于课堂演示，也可作为算法回归基线。

| 文件 | 用途 |
| --- | --- |
| `classroom_cases.json` | 14 道覆盖整数、小数、负数、字母、截断近似、前导零、32 位边界的标准用例 |
| `sample_batch.csv` | 5 道 CSV 批处理示例，演示表格软件也能维护题库 |
| `demo_report.md` | 由 `tools/radix_cli.py` 根据默认示例生成的完整 Markdown 报告样例 |

## 用例字段

| 字段 | 含义 |
| --- | --- |
| `id` / `title` | 用例编号与课堂讲解标题 |
| `input` | 源进制下的原始输入文本 |
| `source_base` / `target_base` | 2–16 的源进制与目标进制 |
| `precision` | 小数最大位数（1–20） |
| `expected_result` | 不带 `≈` 前缀的原始结果位串 |
| `expected_display_result` | 界面展示文本；截断时带 `≈ ` 前缀 |
| `expected_truncated` | 是否因达到小数位上限而截断 |
| `expected_steps` | 含验算在内的总演示步数 |

## 运行方式

```powershell
# 核对全部 JSON 用例
python -X utf8 tools/radix_cli.py check-examples examples/classroom_cases.json

# 批量转换 CSV 并输出每道题的 Markdown 报告
python -X utf8 tools/radix_cli.py batch examples/sample_batch.csv --out-dir dist/batch-reports

# 重新生成报告样例
python -X utf8 tools/radix_cli.py convert 10.5 -t 2 --format markdown -o examples/demo_report.md
```

`tests/test_examples.py` 会在 Python 单元测试中再次读取本目录的 JSON 与 CSV，确认文档里的预期值与核心算法一致。
