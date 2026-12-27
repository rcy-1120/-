# 部分C 交付说明 · 郭子毅

> 项目：进位制转换步骤演示器  
> 负责人：郭子毅（成员）  
> 部分：部分C · 核心算法与步骤生成  
> 团队映射：任程扬（A/组长）、姚辉（B）、郭子毅（C）、王晨曦（D）、王明翰（E）、吴卓凡（F）

## 1. 本包定位

负责 2–16 进制精确转换、整数 / 小数/负数处理、可回放步骤生成、按权展开验算、错误码与核心单测。

## 2. 已交付内容

- `src/converter.py`：`parse_number`、`format_fraction`、`convert`、`ConversionError`、`Step`、`ConversionResult`；
- 实现除基取余（余数逆序）、乘基取整（整数位顺序）、零 / 负数 / 字母 / 截断 / 精确按权展开；
- 10 个稳定错误码与中文提示；输入 32 位数字上限、1–20 位小数精度；
- `tests/test_converter.py` 26 项单测全部通过；
- `docs/算法说明.md`：公式、伪代码、不变量、步骤示例、错误码、复杂度与测试矩阵。

## 3. 包内文件（相对项目根目录 `base-converter/`）

- `src/__init__.py`
- `src/converter.py`
- `tests/__init__.py`
- `tests/test_converter.py`
- `docs/算法说明.md`

## 4. 验证结果

在本包目录中（含 `src/__init__.py` 与 `tests/__init__.py`）可执行 `python -X utf8 -m unittest tests.test_converter -v`，26 项通过；叠加完整项目后 54 项全部通过。

## 5. 交接对象与接口

向王晨曦 / 王明翰提供 `ConversionResult`、`Step.meta` 与错误码契约；向姚辉提供算法说明与术语；向吴卓凡提供边界用例与验收预期。

## 6. 待小组在远程 / 线下完成

无已知算法阻断缺陷；若未来扩展循环节、科学计数法，按需求流程先补测试。

## 7. 如何使用本包

- 本压缩包是**分工切片**，内部路径与完整项目 `base-converter/` 一致，`交付说明/` 目录只是说明材料、不参与运行。
- 把六个压缩包全部解压到同一个空目录并允许合并同名公共文件（`src/__init__.py`、`tests/__init__.py`、证据日志等为完全相同的公共 / 共享副本），即可重建完整项目。
- 重建后在根目录执行 `python -X utf8 main.py --self-check` 与 `python -X utf8 -m unittest discover -s tests -v`。
- 本包中的 `.md` 链接按完整项目路径书写；单独打开某份文档时若链接指向其他包的文件，请先解压全部六包。
