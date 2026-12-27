# 进位制转换 · 步骤演示器 <sub>v2.0.0</sub>

> **不只给出答案，还把“除基取余、乘基取整、按权展开验算”逐步摊开。**  
> 六人小组完整交付的 v2.0 提升版：Python + Tkinter 桌面版、离线网页版、命令行 / 报告工具链、分层练习题库与可打印课堂资源。

![桌面版主界面](docs/screenshots/01_main_integer_step.png)

## v2.0 亮点

- **桌面端更顺手**：三栏界面新增“复制结果 / 导出报告”；长算式按真实像素宽度在运算符处自动重排，17–11pt 自适应字号；修复报错恢复后的左栏空白与裁剪。
- **离线网页版进仓库**：`web/` 同时提供模块化页面与单文件 `web/进位制转换步骤演示器.html`，支持响应式布局、阶段直达、复制结果 / 报告、导出 Markdown、分享当前步骤链接。
- **可复现练习引擎**：`src/practice.py` 按种子生成基础 / 进阶 / 挑战题，全部回代核心算法校验；支持宽容自动判分，一键输出学生版与教师版。
- **报告与自动化**：`src/report.py` 生成 Markdown / JSON 完整报告；`tools/radix_cli.py` 支持单题、批量 JSON / CSV、用例对拍、练习单生成；`tools/package_release.py` 产出可复现发布包。
- **可验证的质量**：Python 95 项 + Node 20 项 + 14 道课堂用例对拍，本地与干净副本均通过；GitHub Actions 工作流覆盖 Python 3.10 / 3.12 × Ubuntu / Windows 与网页检查。

## 新增目录一览

```text
web/                 # 网页版源码、单文件产物、报告/分享逻辑、Node 测试、预览
tools/               # radix_cli.py 命令行、package_release.py 发布打包、工具说明
examples/            # 14 道标准用例、CSV 批次、Markdown 报告样例
课堂资源/             # 可直接打印的闯关练习单、教师参考答案、使用说明
.github/workflows/   # GitHub Actions 持续集成
```

完整变化与验证边界见 [v2.0 提升说明](docs/v2.0提升说明.md) 与 [CHANGELOG](CHANGELOG.md)。

## 快速开始

### 1. 桌面版（Python 3.10+ / Tkinter）

```powershell
# 在仓库根目录执行
python -X utf8 main.py

# 无窗口快速自检
python -X utf8 main.py --self-check

# 或使用启动脚本
.\scripts\run.ps1
```

默认打开 `10.5`（十进制 → 二进制）：右侧显示 `1010.1`，中间逐次展示 `10 ÷ 2 = 5 …… 余 0`。无第三方运行时依赖；Windows 官方 Python 自带 Tkinter，部分 Linux 发行版需安装 `python3-tk`。

### 2. 网页版（无需安装）

- 直接双击离线单文件：[web/进位制转换步骤演示器.html](web/进位制转换步骤演示器.html)
- 或打开模块化开发版：[web/index.html](web/index.html)

![网页版布局预览](web/preview.png)

> 网页版新增的结果工具条位于结果卡底部；`web/preview.png` 保留为原版布局预览，打开页面即可看到 2.0 按钮。

### 3. 命令行、练习单与报告

```powershell
# 单题转换 / 完整 Markdown 报告 / 结构化 JSON
python -X utf8 tools/radix_cli.py convert 10.5 -t 2
python -X utf8 tools/radix_cli.py convert 0.1 -p 8 --format markdown -o dist/0.1.md
python -X utf8 tools/radix_cli.py convert A.8 -f 16 -t 2 --format json

# 核对 14 道标准课堂用例
python -X utf8 tools/radix_cli.py check-examples examples/classroom_cases.json

# 批量转换 CSV，输出每题报告 + 合并报告
python -X utf8 tools/radix_cli.py batch examples/sample_batch.csv --out-dir dist/batch --combined dist/batch.md

# 重新生成同种子练习单（学生版 + 参考答案）
python -X utf8 tools/radix_cli.py practice --count 8 --seed 20261227 --out-dir 课堂资源

# 生成可复现发布 zip 和 SHA-256
python -X utf8 tools/package_release.py
```

详细参数与退出码见 [tools/README.md](tools/README.md)。

![截断求和的语义换行与最终合计](docs/screenshots/08_truncated_verification.png)

## 功能详解

### 演算与可视化

- **2–16 进制任意互转**：数字 `10–15` 用 `A–F`，输入不区分大小写；最多 32 位数字。
- **精确有理数**：核心使用 `fractions.Fraction`，不依赖二进制浮点，因此步骤判断、截断与差值都精确。
- **整数除基取余**：保留每次的商与余数，余数暂存从低到高，最终逆序读取。
- **小数乘基取整**：逐位乘基取整，小数位按产生顺序从左到右；达到精度上限明确标 `≈`，不四舍五入、不冒充精确值。
- **按权展开验算**：逐项累计位权贡献并自动求和，比较原数绝对值；近似态给出精确差值。
- **三阶段配色**：整数绿、小数橙、验算紫；步骤卡、暂存条、进度与图例一致。
- **完整交互**：上一步 / 下一步 / 自动播放 / 重置；快捷键 `←` `→`、空格、`Home` `End`；输入错误就地中文提示；四组快速示例。

### 桌面版 v2.0 细化

| 能力 | 说明 |
| --- | --- |
| 复制结果 | 一键复制当前显示结果；近似结果保留 `≈`；无有效结果自动禁用 |
| 导出报告 | 原生保存对话框导出 Markdown；程序化接口 `ConverterApp.export_markdown(path)` |
| 自适应公式 | 用真实字体像素宽度测量，在 `+`、`→ 取整`、`=` 处断行，选择总高度最小且不溢出的 17–11pt 字号 |
| 高 DPI 完整布局 | 修复长求和式挤压、右栏工具溢出、错误恢复后左栏空白 / 范围卡裁剪 |
| 版本截图 | `docs/screenshots/` 8 张 1360×860 实抓图，新增 `08_truncated_verification.png` |

### 网页版 2.0

- `core.js`：浏览器与 Node 共用的精确核心（`BigInt + Frac`）。
- `report.js`：Markdown 报告、文件名清洗、分享链接参数编解码。
- `app.js`：三栏 / 两栏 / 单栏响应式布局、阶段标签直达、自动播放、四个结果工具、打开链接恢复步骤。
- `build_single.py --check`：CI 检查单文件与模块化源码同步。
- 分享参数示例：`#radix=1&input=10.5&from=10&to=2&precision=12&step=5`。

### 练习、判分与报告

- `generate_exercises(count, seed, levels)`：确定性生成 1–30 题；每个题目与答案均由 `convert()` 校验。
- `grade_answer(item, submitted)`：宽容处理大小写、全角数字、Unicode 负号、前导 / 末尾零、多余空格与 `≈` 前缀。
- `render_worksheet()` / `render_answer_key()`：学生版不含答案；教师版含答案速查、步数、读数提示、验算说明与评分建议。
- `report_to_dict()` / `render_markdown()` / `write_report()`：摘要、步骤索引、精确结论、近似警示，支持 JSON / Markdown。

### 课堂示例与资源

- [examples/classroom_cases.json](examples/classroom_cases.json)：14 道，覆盖默认、整数、字母、近似、负数、零、前导零、32 位边界与五进制→三进制循环小数。
- [examples/sample_batch.csv](examples/sample_batch.csv)：5 道 CSV 批处理示例。
- [examples/demo_report.md](examples/demo_report.md)：真实 CLI 生成的完整报告样例。
- [课堂资源/闯关练习单.md](课堂资源/闯关练习单.md)：8 题学生版；[参考答案](课堂资源/闯关练习单_参考答案.md) 单独成文件。

## 项目结构

```text
.
├── main.py                         # 桌面入口、DPI 适配、--self-check
├── requirements.txt                # 运行/可选开发工具说明
├── README.md / CHANGELOG.md / TEAM.md / AI_Prompts_Log.md
├── src/
│   ├── converter.py                # 纯转换与步骤生成（Fraction 精确运算）
│   ├── step_state.py               # 步骤导航状态
│   ├── report.py                   # [v2] Markdown / JSON 报告
│   ├── practice.py                 # [v2] 分层题库、判分、练习单渲染
│   └── ui.py                       # Tkinter 三栏界面 + v2 工具/自适应公式/恢复修复
├── web/                            # [v2] 模块化 + 单文件网页版、report.js、Node 测试、预览
├── tools/                          # [v2] CLI、发布打包、工具说明
├── examples/                       # [v2] 课堂用例、CSV、报告样例
├── 课堂资源/                       # [v2] 学生版、教师版、使用说明
├── tests/
│   ├── test_converter.py           # 核心算法 26
│   ├── test_acceptance.py          # 黑盒对拍 8
│   ├── test_step_state.py          # 导航状态 8
│   ├── test_ui_smoke.py            # 界面与交互 16（原 10 + v2 6）
│   ├── test_integration.py         # 入口自检 2
│   └── test_report.py / test_practice.py / test_cli.py / test_examples.py /
│       test_web_bundle.py / test_release_tool.py   # [v2] 共 41
├── scripts/
│   ├── run.ps1 / run.bat           # 桌面启动
│   ├── verify.ps1                  # [v2] 编译 + 自检 + 95 测试 + 14 用例 + 网页检查
│   ├── clean_run_check.ps1         # [v2] 干净副本复验（排除 .git / dist / 缓存）
│   └── capture_screenshots.py      # 真实 Tk 窗口截图（需 Pillow，可选）
├── docs/
│   ├── v2.0提升说明.md             # [v2] 提升清单、实测数据与边界
│   ├── 需求与设计文档.md / 算法说明.md / 界面与交互说明.md / 集成与运行说明.md
│   ├── 协作与仓库规范.md / 冲突演示脚本.md / 里程碑与任务看板.md / 提交检查清单.md
│   ├── 术语表.md / 验收测试报告.md / 演示讲稿与答辩.md / 答辩问题清单.md
│   ├── screenshots/                # 8 张 v2 桌面截图
│   └── evidence/                   # 原始证据 + v2_* 验证日志
├── 交付说明/                       # 六位成员原始分工说明
└── .github/                        # Issue / PR 模板 + [v2] workflows/ci.yml
```

## 验证

```powershell
# 一键完整验证（若 PATH 有 node，同时运行网页测试；否则打印 [web] SKIP，仍验证网页单文件同步）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verify.ps1

# 在临时干净副本复验（不复制 .git、dist、缓存）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\clean_run_check.ps1
```

本地实测摘要（2026-12-27，Windows，Python 3.10.3，Tk 8.6，Node.js 24）：

| 验证项 | 结果 | 证据 |
| --- | --- | --- |
| 桌面无窗口自检 | `SELF_CHECK_OK ... result=1010.1 steps=11 state=ready` | [v2 验证日志](docs/evidence/v2_verify_run.txt) |
| Python unittest | **95 项通过**（基线 54 + 新增 41） | 同上 |
| 课堂用例对拍 | `EXAMPLES_OK count=14` | [用例日志](docs/evidence/v2_examples_check.txt) |
| 网页核心 Node 测试 | 14 项通过 | [网页测试日志](docs/evidence/v2_web_tests.txt) |
| 网页报告 / 分享测试 | 6 项通过 | 同上 |
| 单文件同步 | `WEB_BUNDLE_OK` | 同上 |
| 桌面布局审计（system DPI aware） | 1360×860 与 1280×840 各 46 步，`TOTAL_STEPS_AUDITED=92 CLIPPED_STEPS=0` | [布局审计日志](docs/evidence/v2_ui_geometry.txt) |
| 干净副本 | 95 项 + 14 题 + 网页测试通过，`CLEAN_RUN_OK` | [干净副本日志](docs/evidence/v2_clean_run.txt) |
| 发布包 | `RELEASE_OK`，重复构建 SHA-256 一致 | [发布日志](docs/evidence/v2_release.txt) |

> GitHub Actions 工作流已编写，本地未由远程 runner 执行；首次推送后的实际结果以仓库 Actions 页面为准。网页 2.0 新增按钮未在本轮做真实浏览器点击 E2E，详见提升说明。

## 文档导航

- [v2.0 项目细化与提升说明](docs/v2.0提升说明.md) — 推荐先读
- [更新日志](CHANGELOG.md)
- [需求与设计文档](docs/需求与设计文档.md)
- [算法说明](docs/算法说明.md)
- [界面与交互说明（含 v2 增补）](docs/界面与交互说明.md)
- [集成与运行说明（含 v2 增补）](docs/集成与运行说明.md)
- [网页版说明](web/README.md)
- [工具链说明](tools/README.md)
- [课堂资源使用说明](课堂资源/README.md)
- [验收测试报告（基线）](docs/验收测试报告.md) · [AI 提示词日志](AI_Prompts_Log.md) · [演示讲稿与答辩](docs/演示讲稿与答辩.md)

## 团队分工

| 部分 | 负责人 | 原始负责方向 | v2.0 延伸 |
| --- | --- | --- | --- |
| A | 任程扬（组长） | 项目统筹与仓库规范 | 纳入 CI、统一验证与发布流程 |
| B | 姚辉 | 需求分析与项目文档 | README / 变更日志 / 提升说明同步 |
| C | 郭子毅 | 核心算法与步骤生成 | 报告、练习、CLI 全部复用同一精确核心 |
| D | 王晨曦 | 界面与交互可视化 | 结果工具、自适应换行、高 DPI 与恢复修复 |
| E | 王明翰 | 集成与运行交付 | 多入口整合、干净副本与网页产物校验 |
| F | 吴卓凡 | AI 日志、测试验收与演示 | 95+20 项回归、14 题对拍、课堂资源 |

原始交付说明完整保留在 `交付说明/`，团队映射见 [TEAM.md](TEAM.md)。

## 已知限制

- 数值边界：最多 32 位输入数字、20 位小数，截断不四舍五入、不显示循环节；这是教学场景约束。
- 桌面端仅为鼠标 / 键盘设计，未适配触屏手势与系统高对比度主题；其他平台需确认 Tk 字体回退。
- 网页版无后端 / 账号 / 云同步；分享链接只编码计算参数，不上传数据。剪贴板复制在受限环境可能被拦截，可改用导出下载。
- 网页 2.0 新按钮的纯逻辑、语法与接线已测试，但当前环境未完成真实浏览器 E2E；Firefox / Safari 未实机回归。
- CI 工作流尚未在远程 runner 运行；Node 测试为可选开发依赖，不是桌面版运行依赖。
- 原 `docs/evidence/` 中 v1 日志是 54 项历史证据，不覆盖；v2 结果见 `v2_*` 文件。
