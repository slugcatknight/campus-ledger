# 交接记录

- 更新时间：2026-12-10 19:30
- 更新者（工具 + 模型）：Claude Code + 主模型 A（DeepSeek-V4-Pro）
- 分支和所基于的提交：`feat/stats`，基于 `3519fa7`（工作区里有未提交的改动，随本次 wip 提交一起入库）

## 1. 现在做到哪

- M1（`add`、`list`）已完成，已合并到 `main`，标签 `m1`。
- M2 的 2.1 `sum_by_month()` 已完成并提交（`3519fa7`）。
- M2 的 2.2 只做了一半：`tests/test_stats.py` 里补了 5 个 `sum_by_category()` 的用例，`ledger/stats.py` 里还没有这个函数，所以这 5 个用例全部失败。
- 2.3 `stats` 命令还没开始，`ledger/cli.py` 里没有任何 stats 相关的代码。

## 2. 下一步（按顺序，写到能直接照做）

1. 在 `ledger/stats.py` 里实现 `sum_by_category(records, month) -> dict[str, int]`：遍历传进来的记录，只看 `record.date.startswith(month)` 的，按 `record.category` 把 `record.amount_cents` 累加；**该月没有记录时返回空字典 `{}`**（不是 `None`）。不要动测试。验证：`./.venv/Scripts/python -m pytest -q` 全部通过（应为 94 passed）。
2. 把 `docs/plan.md` 的 2.2 勾掉，提交。
3. 做 2.3：在 `ledger/cli.py` 里加 `cmd_stats()` 和 `stats` 子命令（`-m 月份`，默认本月），输出格式照 `docs/spec.md` 第 4 节；月份必须是 `YYYY-MM` 且是真实存在的月份（`2026-13` 要报错）。写法参照同文件里的 `cmd_list()`，表格用 `format_table()` 同一套对齐函数。先在 `tests/test_cli.py` 里写测试。

## 3. 怎么验证

- `./.venv/Scripts/python -m pytest -q`：现在 **89 passed、5 failed**，失败的 5 条都在 `tests/test_stats.py`，全是 `AttributeError: module 'ledger.stats' has no attribute 'sum_by_category'`。
- 2.3 做完后手动运行：`./.venv/Scripts/python -m ledger --db demo.db stats -m 2026-12`

## 4. 已定的决定（不要推翻，有异议先问）

- 金额以"分"为单位存成整数，显示用 `format_cents()` 换算成两位小数的元。
- 用户输入有误一律抛 `LedgerError`，由 `cli.main()` 统一在标准错误打印"错误：…"并返回退出码 2；不要在别处 `sys.exit()`。
- `stats.py` 里只放纯函数，不访问数据库；取数据用 `store.month_records()` / `store.all_records()`，再交给统计函数。
- 分类统计的排序规则：金额从大到小，金额相同按分类名（`stats.sorted_totals()`）。
- 表格按显示宽度对齐，中文算两列（`cli._display_width()` / `cli._pad()`），列宽常量在 `cli.py` 顶部。
- 包名是 `ledger`，命令是 `python -m ledger`。不要退回之前被删掉的 `campus_ledger` 包。
- 测试里的数据库一律用 pytest 的 `tmp_path`，不要读写项目目录下的 `ledger.db`。

## 5. 试过但不行的路

- 一开始用的是 `campus_ledger` 包 + 交互式菜单（支出/收入、分类表、删除修改、分类管理），和手册参考版的 `docs/spec.md` 对不上，任务 6 要用的八条命令（`stats -m`、`list -n`、`add 0` 等）根本跑不出来。已在 `b04c70d` 按参考版重建为 `ledger/` 包 + 子命令结构，旧代码留在 `_backup_own_design` 目录，没有进仓库。
- 这台机器上直接跑 `python -m pytest` 会以退出码 1 结束，报 `PermissionError: ...pytest-of-tianyi\pytest-current`。那是 `%TEMP%` 里一个属主是管理员的坏符号链接，不是代码问题；把 `TEMP` 指到别的目录或用 `--basetemp` 就正常。

## 6. 已知问题

- 2.3 的 `stats` 命令还没写，`docs/spec.md` 第 4 节的输出格式只有文字描述，还没有任何实现。
- README 还没写（计划 3.2）。
- 没在 Windows 命令行里验证过 `export` 的 CSV 编码（还没实现）。
- PowerShell 里直接跑 `python -m ledger list` 时，控制台编码不是 UTF-8 会显示乱码；加 `$env:PYTHONIOENCODING="utf-8"` 或 `chcp 65001` 后正常。

## 7. 待确认的事

- 统计结果要不要显示各分类占比？`docs/spec.md` 写的是本期不显示，要加得先改需求。
- `add` 的 `-c` 传入一个从没出现过的分类名，现在会直接收下（没有分类白名单）。要不要限制成预设的几个分类？
