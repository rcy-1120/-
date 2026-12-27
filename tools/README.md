# 工具链说明

`tools/` 提供与界面无关的自动化入口，方便老师批量出报告、学生自查或小组持续验证。

## 1. `radix_cli.py`

所有命令均在仓库根目录运行；Windows 建议加 `-X utf8`。

### 单题转换

```powershell
python -X utf8 tools/radix_cli.py convert 10.5 -t 2
python -X utf8 tools/radix_cli.py convert 0.1 -p 8 --format markdown -o dist/0.1.md
python -X utf8 tools/radix_cli.py convert A.8 -f 16 -t 2 --format json
```

- `-f/--from-base`：源进制（默认 10）
- `-t/--to-base`：目标进制（默认 2）
- `-p/--precision`：小数最大位数（默认 12）
- `--format text|markdown|json`：终端摘要、完整 Markdown 报告或结构化 JSON
- `-o/--output`：写入 UTF-8 文件；省略则输出到标准输出
- 输入非法时返回退出码 `2`，标准错误包含稳定错误码（如 `INVALID_DIGIT`）

### 用例对拍

```powershell
python -X utf8 tools/radix_cli.py check-examples examples/classroom_cases.json
```

核对 `expected_result`、`expected_display_result`、`expected_truncated`、`expected_steps`，全部一致时输出 `EXAMPLES_OK count=14` 并返回 0。

### 批量转换

```powershell
python -X utf8 tools/radix_cli.py batch examples/sample_batch.csv --out-dir dist/batch --combined dist/batch.md
python -X utf8 tools/radix_cli.py batch examples/classroom_cases.json --out-dir dist/json --format json
```

支持 `.json`（含 `cases` 数组或直接为数组）与 `.csv`；每行至少要有 `input`、`source_base`、`target_base`，可选 `precision`、`expected_result`、`id`。有一题不匹配时仍会处理其余题，但最终退出码为 `1`。

### 可复现练习单

```powershell
python -X utf8 tools/radix_cli.py practice --count 8 --seed 20261227 --out-dir 课堂资源
python -X utf8 tools/radix_cli.py practice --count 10 --seed 7 --level hard
```

- `--count`：1–30，默认 8
- `--seed`：任意整数；同种子、同参数得到同一份题单和答案
- `--level`：`all` / `mixed` / `basic` / `medium` / `hard`
- 指定 `--out-dir` 时分别写“学生版”和“参考答案”；不指定则直接打印到终端

## 2. `package_release.py`

```powershell
python -X utf8 tools/package_release.py
```

在 `dist/` 生成 `radix-lab-v2.0.0.zip` 与同名 `.sha256` 校验文件。归档排除 `.git`、`dist`、虚拟环境、字节码缓存与临时文件，使用固定时间戳，正常重复构建得到相同 SHA-256。可用 `-o` 改变输出路径。

## 3. 测试对应

| 工具模块 | 测试文件 |
| --- | --- |
| `radix_cli.py` 单题 / 批处理 / 练习 | `tests/test_cli.py` |
| `package_release.py` | `tests/test_release_tool.py` |
| 报告与练习底层 | `tests/test_report.py`、`tests/test_practice.py`、`tests/test_examples.py` |
