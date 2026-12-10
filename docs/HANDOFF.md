# 交接记录

- 更新时间：2026-12-10
- 更新者（工具 + 模型）：Claude Code + deepseek-v4-pro[1m]
- 分支和所基于的提交：`main`，HEAD `45782d6`（标签 `m2`）；工作区干净，没有未提交的代码

## 1. 现在做到哪

- M1（`add`、`list`）已完成，在 `cdbce98` 合并进 `main`，标签 `m1`。
- M2 三个任务全部完成，在 `45782d6` 合并进 `main`，标签 `m2`：
  - 2.1 `sum_by_month()`：`3519fa7`
  - 2.2 `sum_by_category()`：`8649524`（中间 `51db859` 是 wip 提交）
  - 2.3 `stats` 命令：`7730a21`
  - 复查修复（按月统计用精确月份匹配，避免 `2026-01` 误匹配到 `2026-10`）：`8785ca7`
- 2.3 的行为（`ledger/cli.py` 的 `cmd_stats()`、`parse_month()`，格式见 `docs/spec.md` 第 4 节）：`python -m ledger stats [-m YYYY-MM]`，不填月份用 `date.today()` 的月份；该月无记录时只输出 `<月份> 没有记录。`；`-m` 用 `parse_month()`（`cli.py:123`）校验，非法月份抛 `LedgerError`，由 `main()` 打印"错误：…"并返回 2。
- M3 尚未开始：`ledger/exporter.py` 和 `README.md` 都不存在，`feat/export` 分支也不存在（现有分支只有 `feat/add-list`、`feat/stats`、`main`）。当前在 `main` 分支，工作区干净。

## 2. 下一步（按顺序，写到能直接照做）

1. 开 M3 的分支：`git switch -c feat/export`（从当前 `main` 的 HEAD `45782d6` 切，它已包含 M2）。
2. 做 3.1（需求见 `docs/spec.md` 第 5 节）：
   - 先写测试 `tests/test_exporter.py`（项目约定先写测试），并在 `tests/test_cli.py` 补 `export` 命令的测试。测试里的数据库和导出文件都用 pytest 的 `tmp_path`，不要读写项目目录下的 `ledger.db`。
   - 新建 `ledger/exporter.py`：放纯函数，不访问数据库。用标准库 `csv`，接收 `store.Record` 列表和文件路径，列顺序是 `日期,分类,金额(元),说明`；金额用 `money.format_cents()`（`money.py:36`）换算成元；文件用 `encoding="utf-8-sig"`（带 BOM）和 `newline=""` 打开；目标文件已存在时直接覆盖。
   - 改 `ledger/cli.py`：
     - `build_parser()`（`cli.py:27`）里加 `export` 子命令，参数是一个位置参数文件路径，以及 `-m/--month`（默认 `None`）。
     - 新增 `cmd_export(args)`：给了月份先用已有的 `parse_month()`（`cli.py:123`）校验，再读 `store.month_records(conn, month)`（`store.py:91`）；没给月份读 `store.all_records(conn)`（`store.py:85`，已经按 `date ASC, id ASC` 从旧到新排好，导出直接用，不要另写 SQL）。
     - 调用 `exporter` 写出后打印 `已导出 <N> 条记录到 <文件路径>`，返回 0；用户输入有误统一抛 `LedgerError`。
   - 验证：`./.venv/Scripts/python -m pytest -q`，应为 107 条原有测试全过 + 新增测试全过；再手动跑 `./.venv/Scripts/python -m ledger --db "<临时库路径>" export "<临时 out.csv>" -m 2026-12`，用文本编辑器确认首行有 BOM、列名和顺序正确。
   - 计划里的验证"用 Excel 打开中文不乱码"需要在 Windows 上手工做，未验证。
3. 3.1 完成后勾掉 `docs/plan.md` 的 3.1 并提交。之后做 3.2：写 `README.md`，验证方式是全新克隆后只照 README 操作能跑通。

## 3. 怎么验证

- 全量测试（2026-12-10 实测）：`./.venv/Scripts/python -m pytest -q` → **107 passed**（0.40s）。
- 不带 `--basetemp` 的 `./.venv/Scripts/python -m pytest -q` 现在也能通过，之前 `%TEMP%` 里的权限问题已不再复现。
- 手动验证时用 `--db` 指向临时文件，不要读写项目目录下的 `ledger.db`。

## 4. 已定的决定（不要推翻，有异议先问）

- 金额以"分"为单位存成整数，显示用 `format_cents()` 换算成两位小数的元。
- 用户输入有误一律抛 `LedgerError`，由 `cli.main()` 统一在标准错误打印"错误：…"并返回退出码 2；不要在别处 `sys.exit()`。
- `stats.py` 里只放纯函数，不访问数据库；取数据用 `store.month_records()` / `store.all_records()`，再交给统计函数。`exporter.py` 同样只做格式化/写文件，不碰数据库。
- 分类统计排序规则：金额从大到小，金额相同按分类名（`stats.sorted_totals()`）。
- 表格按显示宽度对齐，中文算两列（`cli._display_width()` / `cli._pad()`），列宽常量在 `cli.py` 顶部。
- `stats` 的分类行格式：不要表头；分类左对齐 10 列，金额右对齐 8 列，金额后一个空格再跟"元"；行首两个空格。这是用户确认过的格式。
- `store.all_records()` 和 `store.month_records()` 都会按日期从旧到新（同一天按 id）排序，`list` 用的是另一个 `store.list_recent()`（从新到旧）。
- 包名是 `ledger`，命令是 `python -m ledger`。不要退回之前被删掉的 `campus_ledger` 包。
- 测试里的数据库一律用 pytest 的 `tmp_path`，不要读写项目目录下的 `ledger.db`。
- 不引入第三方运行时依赖；代码注释和提交信息用中文。

## 5. 试过但不行的路

- 一开始用的是 `campus_ledger` 包 + 交互式菜单（支出/收入、分类表、删除修改、分类管理），和手册参考版的 `docs/spec.md` 对不上，任务 6 要用的八条命令（`stats -m`、`list -n`、`add 0` 等）根本跑不出来。已在 `b04c70d` 按参考版重建为 `ledger/` 包 + 子命令结构。旧代码不在当前工作区，也没有进仓库。
- 以前在这台机器上直接跑 `python -m pytest` 会以退出码 1 结束，报 `PermissionError: ...pytest-of-tianyi\pytest-current`，原因是 `%TEMP%` 里一个属主是管理员的坏符号链接，不是代码问题；当时用 `--basetemp` 绕开。2026-12-10 复测已不再出现，普通 `pytest -q` 也能通过。

## 6. 已知问题

- `README.md` 还没写（计划 3.2）。
- `export` 还没实现，所以 CSV 的 UTF-8 BOM、中文在 Excel 里是否正常都未验证；也没在 Windows 命令行里实际打开导出文件确认过。
- PowerShell 里直接跑 `python -m ledger list` 时，控制台编码不是 UTF-8 会显示乱码；加 `$env:PYTHONIOENCODING="utf-8"` 或 `chcp 65001` 后正常。
- `stats` 目前会接收任意分类名（`add -c` 没有白名单），没有校验分类是否"预设"。

## 7. 待确认的事

- 统计结果要不要显示各分类占比？`docs/spec.md` 写的是本期不显示，要加得先改需求。
- `add` 的 `-c` 传入一个从没出现过的分类名，现在会直接收下（没有分类白名单）。要不要限制成预设的几个分类？
- `export -m` 指定的月份没有记录时怎么办？`docs/spec.md` 没写。建议输出 `已导出 0 条记录到 <路径>` 并生成只有表头的 CSV，但需要用户确认。
- `export` 的目标文件父目录不存在时，是报 `LedgerError` 还是自动创建目录？`docs/spec.md` 没写。建议报错，需要用户确认。
