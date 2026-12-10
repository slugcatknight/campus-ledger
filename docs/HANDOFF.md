# 交接记录

- 更新时间：2026-12-10
- 更新者（工具 + 模型）：CodeArts + kimi-k3.1-pro
- 分支和所基于的提交：`main`，HEAD `606d169`；工作区仅有 `docs/HANDOFF.md` 的未提交修改，`v1.0.0` 标签尚未创建

## 1. 现在做到哪

- 项目已到终态，三个里程碑全部完成并合并进 `main`，当前可准备发布 `v1.0.0`。
- M1（`add`、`list`）在 `cdbce98` 合并进 `main`，标签 `m1`。
- M2 三个任务全部完成，在 `45782d6` 合并进 `main`，标签 `m2`：
  - 2.1 `sum_by_month()`：`3519fa7`
  - 2.2 `sum_by_category()`：`8649524`（中间 `51db859` 是 wip 提交）
  - 2.3 `stats` 命令：`7730a21`
  - 复查修复（按月统计用精确月份匹配，避免 `2026-01` 误匹配到 `2026-10`）：`8785ca7`
- M3 两个任务全部完成，在 `5abc9c3` 合并进 `main`：
  - 3.1 `ledger/exporter.py` 和 `export` 命令：`081bb41`
  - 3.2 `README.md` 使用说明：`fece56d`
- 当前支持 `add`、`list`、`stats [-m YYYY-MM]` 和 `export <文件路径> [-m YYYY-MM]`。`stats` 默认统计本月，无记录时输出 `<月份> 没有记录。`；`export` 默认导出全部，指定月份时只导出该月。
- CSV 使用 `utf-8-sig`，表头为 `日期,分类,金额(元),说明`，已存在文件直接覆盖；空月份成功导出只有表头的文件，父目录不存在或不是目录时抛 `LedgerError`，不自动建目录。
- `README.md` 已包含安装、数据库、四个命令和测试说明，示例及输出来自临时数据库的实际运行。
- HEAD 后续提交 `606d169` 固定了 pytest 临时目录，绕开本机 `%TEMP%` 的坏符号链接。

## 2. 下一步

1. 发布 `v1.0.0`：先由用户决定是否提交本次 `docs/HANDOFF.md` 修改，再在实际发布提交上运行 `git tag v1.0.0`；若直接发布当前 HEAD，则运行 `git tag v1.0.0 606d169`。用 `git show v1.0.0` 核对标签，不要自行推送。
2. 可选想法（未做）：统计结果显示各分类占比。当前 `docs/spec.md` 明确本期不显示，须先由用户确认调整需求，再改 `ledger/cli.py` 的 `cmd_stats()`，必要时在 `ledger/stats.py` 增加纯计算函数，并更新 `tests/test_cli.py`、`tests/test_stats.py`；用 `./.venv/Scripts/python -m pytest -q` 验证。
3. 可选想法（未做）：把 `add -c` 限制为预设分类白名单。先由用户确定分类名单，再改 `ledger/cli.py` 的 `cmd_add()` 和 `build_parser()` 帮助文本，并更新 `tests/test_cli.py`；用 `./.venv/Scripts/python -m pytest -q` 验证。

## 3. 怎么验证

- 全量测试（2026-12-10 本次实测）：`./.venv/Scripts/python -m pytest -q` → **120 passed**（1.37s），无失败。
- 手动验证时用 `--db` 指向临时文件，不要读写项目目录下的 `ledger.db`。
- Excel 实际打开 CSV 已验过：表头显示"日期,分类,金额(元),说明"，中文正常；自动化测试只覆盖 BOM 和文件内容。

## 4. 已定的决定（不要推翻，有异议先问）

- 金额以"分"为单位存成整数，显示用 `format_cents()` 换算成两位小数的元。
- 用户输入有误一律抛 `LedgerError`，由 `cli.main()` 统一在标准错误打印"错误：…"并返回退出码 2；不要在别处 `sys.exit()`。
- `stats.py` 里只放纯函数，不访问数据库；取数据用 `store.month_records()` / `store.all_records()`，再交给统计函数。`exporter.py` 同样只做格式化/写文件，不碰数据库。
- `export -m` 指定的月份没有记录时，生成只有表头的 CSV，并提示 `已导出 0 条记录到 <文件路径>`。
- `export` 的目标父目录不存在时抛 `LedgerError`，不自动建目录。
- Excel 实际打开 CSV 的效果由用户手工验证，自动化测试只检查 BOM 和文件内容。
- 分类统计排序规则：金额从大到小，金额相同按分类名（`stats.sorted_totals()`）。
- 表格按显示宽度对齐，中文算两列（`cli._display_width()` / `cli._pad()`），列宽常量在 `cli.py` 顶部。
- `stats` 的分类行格式：不要表头；分类左对齐 10 列，金额右对齐 8 列，金额后一个空格再跟"元"；行首两个空格。这是用户确认过的格式。
- `store.all_records()` 和 `store.month_records()` 都会按日期从旧到新（同一天按 id）排序，`list` 用的是另一个 `store.list_recent()`（从新到旧）。
- 包名是 `ledger`，命令是 `python -m ledger`。不要退回之前被删掉的 `campus_ledger` 包。
- 测试里的数据库和导出文件一律用 pytest 的 `tmp_path`，不要读写项目目录下的 `ledger.db`。
- 不引入第三方运行时依赖；代码注释和提交信息用中文。

## 5. 试过但不行的路

- 一开始用的是 `campus_ledger` 包 + 交互式菜单（支出/收入、分类表、删除修改、分类管理），和手册参考版的 `docs/spec.md` 对不上，任务 6 要用的八条命令（`stats -m`、`list -n`、`add 0` 等）根本跑不出来。已在 `b04c70d` 按参考版重建为 `ledger/` 包 + 子命令结构。旧代码不在当前工作区，也没有进仓库。
- 以前在这台机器上直接跑 `python -m pytest` 会以退出码 1 结束，报 `PermissionError: ...pytest-of-tianyi\pytest-current`，原因是 `%TEMP%` 里一个属主是管理员的坏符号链接，不是代码问题。先用 `--basetemp` 绕开，后来在 `pytest.ini` 里固定 `addopts = --basetemp=.pytest_tmp`（`606d169`），现在普通 `pytest -q` 也是退出码 0。

## 6. 已知问题

- CSV 的 UTF-8 BOM 和文件内容有自动化测试；导出文件也已用 Excel 实际打开验证过，中文正常（A1 显示"日期"，B2 显示"餐饮"）。
- PowerShell 里直接跑 `python -m ledger list` 时，控制台编码不是 UTF-8 会显示乱码；加 `$env:PYTHONIOENCODING="utf-8"` 或 `chcp 65001` 后正常。
- `add -c` 目前会接收任意分类名，没有校验分类是否属于预设白名单；`stats` 也会按这些任意分类名统计。

## 7. 待确认的事

- 无阻塞发布的事项。分类占比和分类白名单只是下一步的候选想法，是否实施由用户决定，不属于当前 `v1.0.0` 已完成范围。
