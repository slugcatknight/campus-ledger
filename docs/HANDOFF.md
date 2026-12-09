# 交接记录

- 更新时间：2026-12-09

- 更新者（工具 + 模型）：Claude Code

- 分支和所基于的提交：`feat/add-list`，基于 `8f7641c`（docs: 添加 AGENTS.md、交接模板和 handoff 技能）

## 1. 现在做到哪

完成 plan 里程碑 1 的 **1.1 金额处理**：

- `campus_ledger/money.py`：`parse_cents(text) -> int`（用 `decimal.Decimal`，支持整数/1~2 位小数，负数/空/非数字/超两位小数抛 `ValueError`）、`format_cents(cents) -> str`（恒两位小数）。
- `tests/test_money.py`：25 个用例全绿。
- 为让 pytest 能 import 包，加了 `campus_ledger/__init__.py` 和根目录 `conftest.py`（后者把项目根加入 `sys.path`；到 3.1 加 `pythonpath=["."]` 后可移除）。

其余任务（1.2~3.4）未开始。

## 2. 下一步（按顺序，写到能直接照做）

做 plan 的 **1.2 建库与种子**，不要越过：

1. 写 `campus_ledger/db.py`：`get_db_path(args_db, env)`（`--db` > 环境变量 `CAMPUS_LEDGER_DB` > `~/.campus-ledger/ledger.db`，目录自动创建）、`connect(db_path)`（`row_factory=Row`、外键开启）、`init_db(conn)`（建表 + 种子，幂等）。
2. 写 `campus_ledger/categories.py`：预设分类常量与种子逻辑（支出 8 + 收入 5 = 13 条）。
3. 先写 `tests/test_db.py` 再实现，见 plan 1.2 的验证项。
4. 跑 `./.venv/Scripts/python -m pytest -q` 全绿后，把 plan 1.2 勾掉。

## 3. 怎么验证

`./.venv/Scripts/python -m pytest -q` → 当前 **25 passed**，全绿。

## 4. 已定的决定（不要推翻，有异议先问）

- 包名用 `campus_ledger`（spec.md 与 plan.md 一致，都是 `campus_ledger`；AGENTS.md 目录段落误写成 `ledger/`，见第 7 节待确认）。
- 金额以「分」存整数；显示再换算元。
- 金额文本用 `decimal.Decimal` 换算，非法金额抛 `ValueError`。
- 测试库用 pytest `tmp_path`，不落项目目录 `*.db`。

## 5. 试过但不行的路

- 无。仅确认：用 `python -m pytest` 时项目根不会自动进 `sys.path`，需根目录 `conftest.py` 兜底（已加）。

## 6. 已知问题

- `AGENTS.md` 的「目录」「常用命令」把包写成了 `ledger/`、`python -m ledger`，与 spec/plan 的 `campus_ledger` 不一致，需要统一。

## 7. 待确认的事

- 包名统一为 `campus_ledger` 还是 `ledger`？目前按 `campus_ledger` 实现（spec/plan 一致）。
