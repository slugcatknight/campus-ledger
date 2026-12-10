# campus-ledger

校园记账本：一个使用 Python 标准库和 SQLite 的命令行记账工具，支持记录开销、查看列表、按月统计和导出 CSV。

## 安装

需要已安装 Python。运行时没有第三方依赖；`requirements-dev.txt` 中的 pytest 只用于运行测试。

在项目根目录创建虚拟环境并安装开发依赖。

Windows（PowerShell 或 Git Bash）：

```console
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements-dev.txt
```

macOS / Linux：

```console
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements-dev.txt
```

无需激活虚拟环境，直接使用其中的 Python 即可。下文示例使用 Windows 路径；macOS / Linux 请把 `./.venv/Scripts/python` 换成 `./.venv/bin/python`。

## 数据库

默认数据库是当前目录下的 `ledger.db`。可以用全局参数 `--db 路径` 指定其他文件，也可以用环境变量 `LEDGER_DB` 指定；两者同时存在时，`--db` 优先。`--db` 要放在子命令之前。

下面的示例从一个空的 `demo.db` 开始，所有示例输出均为实际运行结果。按顺序执行即可复现，结束后可删除生成的 `demo.db` 和 `demo.csv`。

## add：记一笔

用法：

```console
./.venv/Scripts/python -m ledger [--db 路径] add <金额> <说明> [-c 分类] [-d YYYY-MM-DD]
```

金额单位为元，必须是正数且最多有两位小数。分类默认为“其他”，日期默认为今天。

先添加三条示例记录：

```console
./.venv/Scripts/python -m ledger --db demo.db add 12.5 午饭 -c 餐饮 -d 2026-12-01
./.venv/Scripts/python -m ledger --db demo.db add 3 打印 -c 学习 -d 2026-12-02
./.venv/Scripts/python -m ledger --db demo.db add 25 教材 -c 学习 -d 2026-11-30
```

实际输出：

```text
已记录 #1：2026-12-01 餐饮 12.50 元 午饭
已记录 #2：2026-12-02 学习 3.00 元 打印
已记录 #3：2026-11-30 学习 25.00 元 教材
```

## list：查看最近的记录

用法：

```console
./.venv/Scripts/python -m ledger [--db 路径] list [-n 条数]
```

默认显示最近 10 条，`-n` 可指定条数。记录按日期从新到旧排列，同一天中后添加的记录在前。

```console
./.venv/Scripts/python -m ledger --db demo.db list -n 3
```

实际输出：

```text
   #  日期        分类      金额(元)  说明
   2  2026-12-02  学习          3.00  打印
   1  2026-12-01  餐饮         12.50  午饭
   3  2026-11-30  学习         25.00  教材
```

## stats：按月统计

用法：

```console
./.venv/Scripts/python -m ledger [--db 路径] stats [-m YYYY-MM]
```

不指定月份时统计本月。输出先给出总笔数和总金额，再按分类金额从大到小排列；金额相同时按分类名排序。

```console
./.venv/Scripts/python -m ledger --db demo.db stats -m 2026-12
```

实际输出：

```text
2026-12 共 2 笔，合计 15.50 元
  餐饮         12.50 元
  学习          3.00 元
```

## export：导出 CSV

用法：

```console
./.venv/Scripts/python -m ledger [--db 路径] export <文件路径> [-m YYYY-MM]
```

不指定月份时导出全部记录，指定月份时只导出该月。记录按日期从旧到新排列；目标文件已存在时会被覆盖，目标父目录必须已经存在。CSV 使用带 BOM 的 UTF-8 编码。

```console
./.venv/Scripts/python -m ledger --db demo.db export demo.csv -m 2026-12
```

实际输出：

```text
已导出 2 条记录到 demo.csv
```

实际生成的 `demo.csv` 内容如下（文件开头另有 BOM）：

```csv
日期,分类,金额(元),说明
2026-12-01,餐饮,12.50,午饭
2026-12-02,学习,3.00,打印
```

## 运行测试

Windows（PowerShell 或 Git Bash）：

```console
./.venv/Scripts/python -m pytest -q
```

macOS / Linux：

```console
./.venv/bin/python -m pytest -q
```

测试使用 pytest 的临时目录创建数据库和导出文件，不会读写项目目录下的 `ledger.db`。
