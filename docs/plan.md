# campus-ledger 实施计划（plan）

按 3 个里程碑推进。每个里程碑拆成小任务，每个小任务足够小、一次对话即可完成，并写明**如何验证**。

> 约定：每个任务完成后以 `python -m pytest` 全绿 + 任务内列出的验证项为完成标准。

## 里程碑 1：数据层（无界面，纯逻辑 + 测试）

目标：数据库建表、金额处理、全部增删改查与统计、CSV 导出都已实现并被 pytest 覆盖，暂不涉及任何交互界面。

### 1.1 金额处理 `campus_ledger/money.py` ✅
- 实现 `parse_cents(text) -> int`（用 `decimal.Decimal`，支持整数/1~2 位小数，非法/负数抛异常）与 `format_cents(cents) -> str`。
- **验证**：`tests/test_money.py` 覆盖 `12`→1200、`12.5`→1250、`12.50`→1250、`0`→0、负数/`"abc"`/`""`/三位小数抛异常；`format_cents(1250)=="12.50"`。`pytest` 绿。

### 1.2 建库与种子 `campus_ledger/db.py` + `campus_ledger/categories.py`
- 实现 `get_db_path(args_db, env)` 路径解析（`--db` > 环境变量 > `~/.campus-ledger/ledger.db`，目录自动创建）、`connect(db_path)`（`row_factory=Row`、外键开启）、`init_db(conn)`（建表 + 种子预设分类，幂等不重复）。
- `categories.py` 放预设分类常量与种子逻辑。
- **验证**：`tests/test_db.py` 覆盖建库后两张表存在、预设分类 13 条（支出 8 + 收入 5）已写入、重复 `init_db` 不重复插入、env 变量覆盖默认路径。`pytest` 绿。

### 1.3 记一笔 + 列最近 `campus_ledger/repository.py`
- 实现 `add_record(...)` 与 `list_recent(conn, limit=10)`（按日期倒序、id 倒序，JOIN 出分类名与类型）。
- **验证**：`tests/test_repository.py` 覆盖新增后可查到、字段正确、最近列表排序与条数限制。`pytest` 绿。

### 1.4 按月统计 `campus_ledger/repository.py`
- 实现 `monthly_stats(conn, month)`：支出合计、收入合计、按分类明细（`WHERE substr(date,1,7)=?`）。
- **验证**：覆盖跨月数据只统计目标月、支出/收入分别合计正确、分类小计正确、空月返回零/空。`pytest` 绿。

### 1.5 删除/修改记录 `campus_ledger/repository.py`
- 实现 `update_record(...)`（金额/说明/分类/日期可部分更新）与 `delete_record(conn, record_id)`。
- **验证**：覆盖修改单字段/多字段、删除后记录消失、对不存在 id 的处理。`pytest` 绿。

### 1.6 分类增删 `campus_ledger/repository.py`
- 实现 `add_category(...)`、`delete_category(...)`、`list_categories(...)`，落实删除规则（内置不可删、有记录引用不可删、同类型重名拒绝）。
- **验证**：覆盖新增成功、同类型重名报错、跨类型同名允许、删内置拒绝、删有引用拒绝、删无引用自定义成功。`pytest` 绿。

### 1.7 CSV 导出 `campus_ledger/export.py`
- 实现 `export_csv(conn, path)`：`utf-8-sig`、表头 `日期,收支,分类,说明,金额`、金额纯数字、按日期升序。
- **验证**：`tests/test_export.py` 覆盖文件首行为 BOM+表头、数据行内容与顺序、金额格式（如 `12.50`）。`pytest` 绿。

## 里程碑 2：交互式 CLI（接上数据层）

目标：`python -m campus_ledger` 能进入菜单，各菜单项真正可用，错误输入有提示，核心流程有测试。

### 2.1 菜单骨架 + 入口
- 实现 `campus_ledger/cli.py` 的 `main()` 循环（打印菜单、读数字、分发到各处理函数、`0` 退出、非法选项提示重输）与 `campus_ledger/__main__.py`。
- **验证**：`tests/test_cli.py` 用 `monkeypatch` 打桩 `input` + `capsys` 捕获输出，验证打印菜单、输入 `0` 退出。`pytest` 绿；手动 `python -m campus_ledger` 能显示菜单并退出。

### 2.2 输入辅助函数
- 实现 `prompt_amount`、`prompt_date`（留空默认今天）、`prompt_month`（留空默认当月）、`prompt_choice`、`confirm` 等，复用 `money.py`。
- **验证**：`tests/test_cli.py` 覆盖非法金额/日期重输、留空取默认、确认 y/n。`pytest` 绿。

### 2.3 记一笔流程
- 实现「选收支类型 → 选分类 → 输金额 → 输说明 → 输日期」并调用 `add_record`。
- **验证**：`tests/test_cli.py` 打桩输入完整走一遍，断言数据库新增 1 条且字段正确；非法金额回退重输。`pytest` 绿。

### 2.4 最近记录 + 按月统计展示
- 实现「最近记录」列表渲染与「按月统计」输出（支出/收入合计 + 分类明细）。
- **验证**：`tests/test_cli.py` 断言输出含金额格式 `12.50`、合计与分类小计；空库/空月提示。`pytest` 绿。

### 2.5 导出 CSV + 删除/修改 + 分类管理流程
- 实现「导出 CSV」（默认文件名、覆盖确认）、「删除/修改记录」（按 id、部分字段留空不改、删除确认）、「分类管理」（新增/删除，落实边界提示）。
- **验证**：`tests/test_cli.py` 打桩走通各流程；手动冒烟确认导出的 CSV 可被 Excel 打开不乱码。`pytest` 绿。

### 2.6 CLI 端到端串联
- 补一个从「记一笔 → 列最近 → 按月统计 → 退出」的连贯流程测试，确认状态与输出一致。
- **验证**：`tests/test_cli.py` 该用例绿；手动跑一遍无报错。

## 里程碑 3：打包、文档与收尾

目标：可作为标准 Python 包使用，有 README，边界补强，整体验收通过。

### 3.1 打包配置 `pyproject.toml`
- 写 `[project]` 元数据 + `[project.scripts] campus-ledger = "campus_ledger.cli:main"` + `[tool.pytest.ini_options]`（`testpaths`、`pythonpath=["."]`）。
- **验证**：`python -m pytest` 绿；`pip install -e .` 后命令行有 `campus-ledger` 命令可用（可选验证）。

### 3.2 README
- 写 `README.md`：简介、安装/运行方式、菜单说明、数据存放位置、导出说明。
- **验证**：按 README 步骤从零操作一遍能跑通。

### 3.3 边界与健壮性补强
- 对照 `docs/spec.md` 逐条核对边界（空库提示、非法输入、删除保护、编码、路径解析），补齐遗漏的测试或逻辑。
- **验证**：`python -m pytest` 全绿，`spec.md` 中每个「边界」条目都有对应测试或已实现。

### 3.4 端到端验收
- 手动冒烟：`python -m campus_ledger` 依次走 1→2→3→4→5→6→0；设 `CAMPUS_LEDGER_DB` 指向临时路径验证路径解析；用 Excel 打开导出的 CSV 确认中文与金额正常。
- **验证**：以上手动步骤全部通过，`python -m pytest` 全绿。
