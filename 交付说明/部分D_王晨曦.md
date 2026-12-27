# 部分D 交付说明 · 王晨曦

> 项目：进位制转换步骤演示器  
> 负责人：王晨曦（成员）  
> 部分：部分D · 界面与交互可视化  
> 团队映射：任程扬（A/组长）、姚辉（B）、郭子毅（C）、王晨曦（D）、王明翰（E）、吴卓凡（F）

## 1. 本包定位

负责 Tkinter 三栏界面、步骤状态导航、自动播放、阶段配色、错误 / 空态 / 截断展示、快捷键与真实截图。

## 2. 已交付内容

- `src/step_state.py`：与 Tk 无关的步骤索引、边界、跳转、进度；8 项单测；
- `src/ui.py`：三栏卡片、三阶段绿 / 橙 / 紫可视化、余数 / 小数位暂存条、位权累计、结果字号自适应、就地错误提示、自动播放、键盘快捷键；
- `tests/test_ui_smoke.py` 10 项：默认场景、错误态、清空恢复、截断横幅、按钮 `invoke`、自动播放、表达式语义换行边界；
- `scripts/capture_screenshots.py` 与 `docs/screenshots/` 7 张当前版本实抓截图；
- `docs/界面与交互说明.md`：布局、色板、状态、交互、修正记录、验证与限制。

## 3. 包内文件（相对项目根目录 `base-converter/`）

- `src/__init__.py`
- `src/ui.py`
- `src/step_state.py`
- `tests/__init__.py`
- `tests/test_step_state.py`
- `tests/test_ui_smoke.py`
- `scripts/capture_screenshots.py`
- `docs/界面与交互说明.md`
- `docs/screenshots/01_main_integer_step.png`
- `docs/screenshots/02_integer_remainders.png`
- `docs/screenshots/03_fraction_step.png`
- `docs/screenshots/04_verification.png`
- `docs/screenshots/05_truncated_approximation.png`
- `docs/screenshots/06_hex_to_binary.png`
- `docs/screenshots/07_invalid_input.png`

## 4. 验证结果

UI 冒烟 10 项 + 步骤状态 8 项通过；7 张 1360×860 截图人工复查无裁剪；完整项目 54 项通过。本包为分工切片，单独运行 UI 测试需要叠加 C 包的 `src/converter.py`。

## 5. 交接对象与接口

从郭子毅只读消费步骤数据；向王明翰提交 UI / 状态模块与集成问题；向姚辉提供当前版本截图；向吴卓凡提供界面验收与演示素材。

## 6. 待小组在远程 / 线下完成

Linux / macOS 与更多 DPI 的实机回归未执行；当前只验证 Windows Tk 8.6。

## 7. 如何使用本包

- 本压缩包是**分工切片**，内部路径与完整项目 `base-converter/` 一致，`交付说明/` 目录只是说明材料、不参与运行。
- 把六个压缩包全部解压到同一个空目录并允许合并同名公共文件（`src/__init__.py`、`tests/__init__.py`、证据日志等为完全相同的公共 / 共享副本），即可重建完整项目。
- 重建后在根目录执行 `python -X utf8 main.py --self-check` 与 `python -X utf8 -m unittest discover -s tests -v`。
- 本包中的 `.md` 链接按完整项目路径书写；单独打开某份文档时若链接指向其他包的文件，请先解压全部六包。
