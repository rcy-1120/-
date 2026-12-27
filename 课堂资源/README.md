# 课堂资源使用说明

本目录提供可直接打印的课堂闯关材料，均由 `src/practice.py` 生成，并且每道题都经过核心转换器校验。

| 文件 | 发放对象 | 说明 |
| --- | --- | --- |
| `闯关练习单.md` | 学生 | 8 道分层练习，覆盖基础整数、可除尽小数、负数与循环小数截断；不含答案 |
| `闯关练习单_参考答案.md` | 教师 | 含答案速查表、每题步数、读数提示、验算说明与评分建议 |

## 本次生成参数

- 题目数量：8 题（基础 3、进阶 3、挑战 2）
- 随机种子：`20261227`
- 复现命令：`python -X utf8 tools/radix_cli.py practice --count 8 --seed 20261227 --out-dir 课堂资源`

## 使用建议

1. 用 Typora、VS Code、Word 或浏览器打印 `闯关练习单.md`，建议 A4 单页或双面。
2. 先让学生独立完成，再用桌面版或 `web/进位制转换步骤演示器.html` 逐步核对。
3. 对挑战题重点检查两处：截断近似是否写了 `≈`，负数是否保留负号。
4. 更换随机种子即可生成新的一套练习；例如：

   ```powershell
   python -X utf8 tools/radix_cli.py practice --count 12 --seed 20260101 --level mixed --out-dir dist/new-practice
   ```

5. 如需自动判分，可在 Python 中调用 `src.practice.grade_answer(item, submitted)`；它会宽容处理大小写、前导零、末尾零与多余空格。

> 提示：`render_worksheet()` 只输出学生版；`render_answer_key()` 只输出教师版，分发时请勿把参考答案一并打印给学生。
