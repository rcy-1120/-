# 部分F 交付说明 · 吴卓凡

> 项目：进位制转换步骤演示器  
> 负责人：吴卓凡（成员）  
> 部分：部分F · AI 日志、测试验收与演示  
> 团队映射：任程扬（A/组长）、姚辉（B）、郭子毅（C）、王晨曦（D）、王明翰（E）、吴卓凡（F）

## 1. 本包定位

负责 AI 提示词与人工修正留痕、独立黑盒验收、缺陷复验、演示讲稿、答辩问题与离线备份材料。

## 2. 已交付内容

- `AI_Prompts_Log.md`：4 条实际修正记录（分工补 Vibe Coding 与姓名、算法算式去冗余、Tkinter 首版裁剪修复、自检入口先红后绿），保留原始问题与 diff；
- `tests/test_acceptance.py` 8 项：1,575 组整数对拍、225 组小数对拍、负数、步骤重建、精度边界、错误输入、重新解析；
- `docs/验收测试报告.md`：环境、复现命令、54 项结果、需求对照、关键用例、残余风险与结论；
- `docs/演示讲稿与答辩.md`：10 页提纲、逐页讲稿、3 个现场演示场景、分工与时间控制、兜底；
- `docs/答辩问题清单.md`：19 个高频问题与回答；
- `docs/evidence/`：真实日志与首版问题截图。

## 3. 包内文件（相对项目根目录 `base-converter/`）

- `AI_Prompts_Log.md`
- `tests/__init__.py`
- `tests/test_acceptance.py`
- `docs/验收测试报告.md`
- `docs/演示讲稿与答辩.md`
- `docs/答辩问题清单.md`
- `docs/evidence/README.md`
- `docs/evidence/ai_ui_first_draft.png`
- `docs/evidence/self_check.txt`
- `docs/evidence/unittest_output.txt`
- `docs/evidence/verify_run.txt`
- `docs/evidence/clean_run.txt`

## 4. 验证结果

验收测试 8 项通过；全量 54 项通过；干净副本 54 项通过；演示材料与当前版本号、截图、测试数量一致。本包单独解压缺少算法 / UI 模块，验收测试需叠加六包后运行。

## 5. 交接对象与接口

向各主责人反馈验收缺陷与复验结论；向任程扬核对提交证据；向姚辉同步文档数据；现场彩排由全员按讲稿执行。

## 6. 待小组在远程 / 线下完成

线下彩排与真实答辩尚未执行；远程 PR / 冲突过程记录由小组补全。

## 7. 如何使用本包

- 本压缩包是**分工切片**，内部路径与完整项目 `base-converter/` 一致，`交付说明/` 目录只是说明材料、不参与运行。
- 把六个压缩包全部解压到同一个空目录并允许合并同名公共文件（`src/__init__.py`、`tests/__init__.py`、证据日志等为完全相同的公共 / 共享副本），即可重建完整项目。
- 重建后在根目录执行 `python -X utf8 main.py --self-check` 与 `python -X utf8 -m unittest discover -s tests -v`。
- 本包中的 `.md` 链接按完整项目路径书写；单独打开某份文档时若链接指向其他包的文件，请先解压全部六包。
