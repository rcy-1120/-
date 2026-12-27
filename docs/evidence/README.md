# 验证证据索引

| 文件 | 内容 | 生成方式 |
| --- | --- | --- |
| `self_check.txt` | 无窗口自检输出 `SELF_CHECK_OK ...` | `python -X utf8 main.py --self-check` |
| `unittest_output.txt` | 全部 54 项自动化测试逐项结果 | `python -X utf8 -m unittest discover -s tests -v` |
| `verify_run.txt` | 编译检查 + 自检 + 全部测试的一键脚本日志 | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verify.ps1` |
| `clean_run.txt` | 复制到全新临时目录、删缓存后复跑自检与 54 项测试 | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\clean_run_check.ps1` |
| `ai_ui_first_draft.png` | Tkinter 首版真实截图：阶段标签挤压、范围卡与图例被裁剪 | 构建过程中 Pillow 实际抓图，作为 AI 修正记录保留；当前界面请看 `docs/screenshots/` |

> 说明：本次验证环境为 Windows、Python 3.10.3、Tk 8.6；日志保留实际运行输出，不手工编辑测试结果。`scripts/capture_screenshots.py` 末尾偶见 Tcl / Pillow 退出提示，不影响 PNG 与主程序测试，常规启动和 unittest 无此提示。
