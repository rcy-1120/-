# AI_Prompts_Log

> 负责人：吴卓凡（部分F · AI 日志 / 测试验收 / 演示）  
> 记录范围：本项目从分工文档到可运行演示器的本次实际构建过程。  
> 真实性说明：下面的提示词依据本次实际工作指令整理为可读的任务卡，不虚构为某个独立聊天产品的逐字会话；“AI 原始输出”保留当时真实首版代码 / 截图 / 报错的关键片段；“人工修正”是随后真实实施的改动；验证结果均来自实际运行的测试或截图复查。

## 0. Vibe Coding 使用概况

- 本项目把 Vibe Coding 作为主要构建方式之一：先由成员角色拆清目标与边界，再让 AI 生成小步代码、文档初稿或测试，最后由提交人实际运行、审查、修正并留痕。
- 实际构建顺序：分工与需求 → 核心算法（TDD）→ 步骤状态与 UI（TDD + 截图复查）→ 入口 / 脚本 / 干净环境验证 → 文档、验收与演示材料。
- 所有 AI 产出都经过了人工判断；界面初版和入口首版均出现真实问题并被修正，未删改失败记录。
- 核心算法、UI、测试和文档均由本次构建过程直接生成并经实际命令 / 截图验证，未复制网上现成项目。

---

## 记录 1：分工文档初稿缺少 Vibe Coding 约定与真实姓名

### 任务背景

用户先要求产出一份六人分工的 Markdown 文档，部分正式名称暂不提供，稍后再填；随后补充“大部分人做这个都需要用 Vibe Coding”，最后给出组长与成员姓名。

### 原始提示词（整理）

```text
为“进位制转换步骤演示器”写一份六人分工 Markdown 文档，包含六个人的分工；
各部分的正式名称稍后再给，先保留占位，不要现在开工写程序。
```

后续人工补充指令：

```text
再加一个部分：大部分人做这个都需要用 Vibe Coding。
组长：任程扬  姚辉  郭子毅  王晨曦  王明翰  吴卓凡
```

### AI 原始输出（关键片段）

初版 v0.1 的元信息与分工表：

```markdown
| 文档版本 | v0.1（分工框架稿） |
| 成员1 | 部分A【名称待补】 | 组长 / 仓库 Owner / 统筹 | ... |
| 成员2 | 部分B【名称待补】 | 需求分析 / 文档负责人 | ... |
...
```

问题：只把 AI 日志作为成员6的职责，未说明 **大部分成员的开发工作都会采用 Vibe Coding**；成员仍是占位编号，部分名称待补。

### 人工发现与修正

1. 需求方明确指出“大部分人需要用 Vibe Coding”，不能只写成一个人的 AI 日志工作。
2. 在文档中新增独立第 5 节 **Vibe Coding 使用约定**，写明它是主要生产方式之一，并补充规则、工作流、各成员把关重点、提示词模板与留痕底线。
3. 需求方给出六位成员姓名后，按“任程扬为组长”回填：

```diff
- | 成员1 | 部分A【名称待补】 | 组长 / 仓库 Owner / 统筹 |
+ | 任程扬（组长） | 部分A【名称待补】 | 组长 / 仓库 Owner / 统筹 |
- | 成员2 | 部分B【名称待补】 | 需求分析 / 文档负责人 |
+ | 姚辉 | 部分B【名称待补】 | 需求分析 / 文档负责人 |
...（郭子毅、王晨曦、王明翰、吴卓凡同理）
```

4. 全局替换原“成员1～成员6”引用并同步表格、交接、验收与回填区；Vibe Coding 段落中把“郭子毅～王明翰等开发岗位”改为更清楚的三岗并列。

### 验证

- 用文本检查脚本确认：六个姓名均有引用；旧“成员1～成员6”占位为 0；表格列数一致；文档版本更新为 v0.3。
- 之后完成全流程时，把正式部分名称回填为六项实际方向，版本更新为 v0.4。

---

## 记录 2：核心算法表达式冗余，10 以下数字也附注“记作”

### 任务背景

在 TDD 红–绿循环下实现 `src/converter.py`，覆盖 2–16 进制、正负号、整数 / 小数、精确 `Fraction`、截断和按权展开。

### 原始提示词（整理）

```text
用 Python 标准库实现进位制转换核心，UI 无关、结果可测试：
1. 输入校验 2–16 进制，支持整数、有限小数、负数、最多 32 位数字、小数精度 1–20；
2. 整数按“除基取余、余数逆序”；小数按“乘基取整、整数位顺序”；
3. 每一步输出中文算式与解释、结构化 meta；
4. 用 Fraction 精确计算；达到精度上限仍未终止时标记截断并给出按权展开差值；
5. 先写失败的 unittest，再实现到通过。
```

### AI 原始输出（关键片段）

首版实现通过了 25 项单测，但整数 / 小数的算式对所有数字都写“（记作 x）”：

```python
# 首版整数算式
f"{current} ÷ {target_base} = {quotient} …… 余 {remainder}（记作 {digit}）"

# 首版小数算式
f"{format_fraction(before)} × {target_base} = {format_fraction(product)} "
f"→ 取整 {integer_part}（记作 {digit}），余下 {format_fraction(next_fraction)}"
```

实际界面复查时，`0.5 × 2 = 1 → 取整 1（记作 1），余下 0` 中“记作 1”对 10 以下数字完全重复，且全角括号让 17pt 算式在中间换行，影响可读性。

### 人工发现与修正

人工判断：10 以下数字本身已经是数字字符，无需再写“记作”；只有余数 / 取整位 ≥10 时才需要附注字母 `A–F`。修改实现：

```diff
+ digit_note = f"（{digit}）" if remainder >= 10 else ""
  expression=(
      f"{current} ÷ {target_base} = {quotient} …… "
-     f"余 {remainder}（记作 {digit}）"
+     f"余 {remainder}{digit_note}"
  )

+ digit_note = f"（{digit}）" if integer_part >= 10 else ""
  expression=(
      f"{format_fraction(before)} × {target_base} = "
-     f"{format_fraction(product)} → 取整 {integer_part}（记作 {digit}），"
+     f"{format_fraction(product)} → 取整 {integer_part}{digit_note}，"
      f"余下 {format_fraction(next_fraction)}"
  )
```

同步更新单测断言，并新增专门覆盖两位数字母附注的测试：

```python
def test_hex_digits_are_annotated_in_step_expressions(self):
    integer_result = convert("255", 10, 16)
    self.assertEqual(integer_result.integer_steps[0].expression,
                     "255 ÷ 16 = 15 …… 余 15（F）")
    fraction_result = convert("0.9375", 10, 16)
    self.assertEqual(fraction_result.result, "0.F")
    self.assertEqual(fraction_result.fraction_steps[0].expression,
                     "0.9375 × 16 = 15 → 取整 15（F），余下 0")
```

### 验证

- 核心单测增至 26 项通过，覆盖十六进制字母附注、小数、截断、负号、非法输入。
- 最终全量 54 项通过；界面截图 03 中算式变为两行清晰的 `0.5 × 2 = 1` / `→ 取整 1，余下 0`。

---

## 记录 3：Tkinter 界面初稿在 1360×860 下出现裁剪与生硬换行

### 任务背景

在核心算法和步骤状态完成后，用 Tkinter 实现三栏桌面界面，要求“整数取余 / 小数取整 / 按权验算”三阶段清晰，有步骤导航、自动播放、快速示例、错误与截断提示。

### 原始提示词（整理）

```text
按三栏做 Tkinter 界面：左侧输入与示例，中间分步算式、阶段标签、进度与
上一步/下一步/播放/重置，右侧显示大号结果、统计与按权验算；
支持 1360×860、中文雅黑、等宽数字、绿/橙/紫阶段配色；
界面只消费 ConversionResult，不重新计算；错误时显示原因并清空状态。
```

### AI 原始输出（关键片段）

首版可运行并通过 7 项 UI 冒烟测试，但真实截图暴露了下列问题（保留首版截图：[docs/evidence/ai_ui_first_draft.png](docs/evidence/ai_ui_first_draft.png)）：

1. 阶段标签单行文字在 1360×860 下溢出：`① 整数·除基取余 4 步` 与 `② 小数·乘基取整 1 步` 相互挤压。
2. 整数算式 `10 ÷ 2 = 5 …… 余` 后换行，数字 `0（记作 0）` 被甩到下一行。
3. 左栏“演示范围”卡片的下半部分被卡片底边裁掉。
4. 右栏颜色图例第三项与读数口诀被底边裁掉；`✓ 验算通过：与原数精确一致` 在 276px 宽度下把对勾单独折成一行。
5. 分数步骤里，公式卡占用过多高度导致下方“小数位暂存”提示被控制条遮住。
6. 输入错误后左侧错误框展开，进一步挤掉范围卡片。

### 人工发现与修正

按“先保证信息完整，再压缩次要元素”的原则做了一轮真实 UI 修正：

1. 阶段标签改成两行居中：`① 整数部分` / `除基取余 · 4 步`，字号 8pt、`pady=5`。
2. 让标签根据自身 `<Configure>` 宽度更新 `wraplength`，而不是按外卡片估计：

```diff
- self.center_card.bind("<Configure>", self._on_center_resize)
+ self.expression_label.bind("<Configure>", self._on_wrap_label)
+ self.explanation_label.bind("<Configure>", self._on_wrap_label)
```

3. 表达式展示逻辑按语义换行，避免在数字或括号中间断开：

```python
def display_expression(expression: str) -> str:
    if " → 取整" in expression:
        return expression.replace(" → 取整", "\n→ 取整", 1)
    if " + " in expression and len(expression) > 24 and " = " in expression:
        left, right = expression.rsplit(" = ", 1)
        return f"{left}\n= {right}"
    return expression
```

后续补充测试又发现一个边界：较长的整数除法（如 `4095 ÷ 16 = 255 …… 余 15（F）`）也会被“超过 24 字符且含等号”误拆，因此在最终条件中加入 `" + " in expression`，只对求和式在等号前换行；新增 `test_display_expression_breaks_only_at_semantic_boundaries` 固定此行为（UI 冒烟测试最终为 10 项）。

4. 压缩左栏：说明改短句、范围卡改两行；错误时 `_hide_scope()`，成功或清空时 `_show_scope()`。
5. 右栏：图例从三行竖排改为单行横向 `颜色 ■整数取余 ■小数取整 ■按权验算`；结果字号按长度自适应；近似横幅缩成一行；验算状态简化为“✓ 验算通过 / ≈ 近似结果”。
6. 压缩各处上下间距与字号，但不减少必要信息；重新用真实 Tk 窗口抓取 7 张截图逐张复查。

```diff
- self.verify_status_var.set("✓ 验算通过：与原数精确一致")
+ self.verify_status_var.set("✓ 验算通过")
+ detail = f"与原数精确一致：按权展开求和 = {total}，等于原数绝对值 {magnitude}。"

- f"近似结果：小数部分达到上限 {result.max_precision} 位，仍有余下小数，结果已截断。"
+ f"≈ 近似结果：小数位达到上限 {result.max_precision} 位"
```

### 验证

- UI 冒烟测试由 7 项扩充为 9 项（最终补 1 项表达式换行边界测试，共 10 项），新增清空后有效输入恢复、按钮 `invoke()` 路径、范围卡恢复等断言。
- 重新生成 7 张 1360×860 截图并人工查看：阶段标签、算式、暂存条、错误框、截断横幅、图例与口诀均完整显示，无横向 / 纵向裁剪。
- 最终全量 54 项通过；干净副本复跑同样通过。

---

## 记录 4：集成入口首版没有 `--self-check`，测试先红后绿

### 任务背景

成员E（集成）需要在 `main.py` 提供无窗口自检入口，供验证脚本和干净环境复跑使用。

### 原始提示词（整理）

```text
在 main.py 中提供 run_self_check() 与 `--self-check` 命令行模式：
创建隐藏窗口、加载默认 10.5（10→2）示例、检查结果/步数/初始状态，
成功时打印 SELF_CHECK_OK 并返回 0；不要进入 mainloop。
```

### AI 原始输出 / 失败证据

入口首版只有 `create_app()` 与 `main()` 主循环，没有 `run_self_check`。先写的集成测试立即失败：

```text
ImportError: cannot import name 'run_self_check' from 'main'
```

### 人工修正

补上 `import sys`、`run_self_check()` 与 CLI 分支：

```diff
+ import sys
+
+ def run_self_check() -> tuple[bool, str]:
+     _enable_windows_dpi_awareness()
+     root, app = create_app()
+     root.withdraw()
+     try:
+         root.update_idletasks()
+         result = app.current_result
+         state = app.state
+         ok = (
+             result is not None
+             and result.result == "1010.1"
+             and len(result.steps) == 11
+             and state is not None and state.index == 0
+             and app.step_title_var.get() == "第 1 次除基"
+         )
+         summary = (...)
+         return ok, summary
+     finally:
+         app.close()
+
  def main(argv=None) -> int:
      args = sys.argv[1:] if argv is None else argv
+     if "--self-check" in args:
+         ok, summary = run_self_check()
+         print(("SELF_CHECK_OK " if ok else "SELF_CHECK_FAILED ") + summary)
+         return 0 if ok else 1
      root, _app = create_app()
      root.mainloop()
      return 0
```

同时发现早期集成测试在同一个进程内创建多个 Tk root 会在退出时触发 Tcl 提示；调整为自检函数 + CLI 子进程两种独立路径，并让 UI 测试共享一个隐藏 root，输出恢复干净。

### 验证

- 集成测试 2 项通过，CLI 输出：

```text
SELF_CHECK_OK input=10.5 base=10->2 result=1010.1 steps=11 state=ready
```

- 干净副本脚本 `scripts/clean_run_check.ps1` 同样输出 `CLEAN_RUN_OK`。
- 最终全量 54 项通过，证据见 `docs/evidence/self_check.txt`、`docs/evidence/clean_run.txt`。

---

## 汇总：AI 产出如何被人工把关

| 记录 | AI 初版问题 | 人工动作 | 回归证据 |
| --- | --- | --- | --- |
| 1 分工文档 | 缺 Vibe Coding 主干说明、成员为占位 | 增补第 5 节、按真实姓名回填、校验表格与占位 | v0.4 分工文档、`TEAM.md` |
| 2 算法表达式 | 10 以下数字冗余“记作”导致算式冗长 / 换行 | 仅 ≥10 时附注字母，更新并新增单测 | 26 项核心单测、最终 54 项 |
| 3 Tkinter 初稿 | 多处在 1360×860 被裁剪 / 换行生硬 | 改两行标签、语义换行、压间距、横向图例、错误隐藏范围、回归截图 | 10 项 UI 冒烟、7 张截图、54 项总量 |
| 4 集成入口 | 缺 `run_self_check`，测试 ImportError | 先红后绿补入口与 CLI，处理测试 Tk root 噪声 | 2 项集成、自检 / 干净副本日志 |

**结论：** Vibe Coding 提高了构建速度，但真正保证交付质量的是“小步生成、实际运行、测试与截图复核、保留错误并修正”的闭环。上述记录没有把 AI 初稿包装成一次成功，也没有删除失败证据。
