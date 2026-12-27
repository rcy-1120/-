# 部分E 交付说明 · 王明翰

> 项目：进位制转换步骤演示器  
> 负责人：王明翰（成员）  
> 部分：部分E · 集成与运行交付  
> 团队映射：任程扬（A/组长）、姚辉（B）、郭子毅（C）、王晨曦（D）、王明翰（E）、吴卓凡（F）

## 1. 本包定位

负责主程序入口、DPI 适配、模块装配、依赖清单、启动 / 验证 / 干净副本脚本、集成回归与运行故障排查。

## 2. 已交付内容

- `main.py`：`create_app()`、`run_self_check()`、`--self-check` CLI、Windows DPI 容错适配；
- `requirements.txt`：无第三方运行时依赖；
- `scripts/run.ps1` / `run.bat` 启动脚本，`verify.ps1` 编译 + 自检 + 测试，`clean_run_check.ps1` 干净副本复跑；
- `tests/test_integration.py` 2 项通过；
- `docs/集成与运行说明.md`：环境、启动、自检、全量验证、模块接线、调试记录、故障排查；
- 实际证据日志：自检 `SELF_CHECK_OK`，全量 54 项通过，干净副本 54 项通过并 `CLEAN_RUN_OK`。

## 3. 包内文件（相对项目根目录 `base-converter/`）

- `main.py`
- `requirements.txt`
- `scripts/run.ps1`
- `scripts/run.bat`
- `scripts/verify.ps1`
- `scripts/clean_run_check.ps1`
- `src/__init__.py`
- `tests/__init__.py`
- `tests/test_integration.py`
- `docs/集成与运行说明.md`
- `docs/evidence/README.md`
- `docs/evidence/self_check.txt`
- `docs/evidence/unittest_output.txt`
- `docs/evidence/verify_run.txt`
- `docs/evidence/clean_run.txt`

## 4. 验证结果

`python -X utf8 main.py --self-check` 成功；`scripts/verify.ps1` 退出码 0；`scripts/clean_run_check.ps1` 退出码 0。本包单独解压缺少 UI / 算法模块，需与 C、D 包叠加后运行完整程序。

## 5. 交接对象与接口

向任程扬汇报合并回归结果；向姚辉提供 README 运行步骤；向吴卓凡提供候选版本与干净环境证据。

## 6. 待小组在远程 / 线下完成

非 Windows 平台未实机验证；未在全新机器重装 Python / Tk（干净副本只验证项目文件与依赖声明）。

## 7. 如何使用本包

- 本压缩包是**分工切片**，内部路径与完整项目 `base-converter/` 一致，`交付说明/` 目录只是说明材料、不参与运行。
- 把六个压缩包全部解压到同一个空目录并允许合并同名公共文件（`src/__init__.py`、`tests/__init__.py`、证据日志等为完全相同的公共 / 共享副本），即可重建完整项目。
- 重建后在根目录执行 `python -X utf8 main.py --self-check` 与 `python -X utf8 -m unittest discover -s tests -v`。
- 本包中的 `.md` 链接按完整项目路径书写；单独打开某份文档时若链接指向其他包的文件，请先解压全部六包。
