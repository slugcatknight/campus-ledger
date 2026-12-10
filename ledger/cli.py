"""命令行入口：解析参数、校验输入、打印结果。

这个模块只管"把用户的输入变成调用"，具体存取在 store.py，统计在 stats.py。
"""

import argparse
import contextlib
import sys
import unicodedata
from datetime import date, datetime

from . import exporter, stats, store
from .errors import LedgerError
from .money import format_cents, parse_cents

DEFAULT_CATEGORY = "其他"
DEFAULT_LIMIT = 10

# 表格各列的显示宽度。中文占两列，所以按显示宽度算而不是字符个数。
ID_WIDTH = 4
DATE_WIDTH = 10
CATEGORY_WIDTH = 8
AMOUNT_WIDTH = 8
STATS_CATEGORY_WIDTH = 10


def build_parser() -> argparse.ArgumentParser:
    """搭出 argparse 的参数结构。"""
    parser = argparse.ArgumentParser(prog="ledger", description="campus-ledger：命令行记账工具")
    parser.add_argument(
        "--db",
        metavar="路径",
        default=None,
        help="数据库文件路径。默认是当前目录下的 ledger.db，也可以用环境变量 LEDGER_DB 指定",
    )
    sub = parser.add_subparsers(dest="command", metavar="命令")

    add = sub.add_parser("add", help="记一笔")
    add.add_argument("amount", help="金额，单位元，最多两位小数")
    add.add_argument("note", help="说明")
    add.add_argument("-c", "--category", default=DEFAULT_CATEGORY, help=f"分类，默认{DEFAULT_CATEGORY}")
    add.add_argument("-d", "--date", dest="day", default=None, help="日期 YYYY-MM-DD，默认今天")
    add.set_defaults(func=cmd_add)

    list_cmd = sub.add_parser("list", help="看最近的记录")
    list_cmd.add_argument("-n", "--number", dest="limit", default=None, help="显示几条，默认 10")
    list_cmd.set_defaults(func=cmd_list)

    stats_cmd = sub.add_parser("stats", help="按月统计")
    stats_cmd.add_argument("-m", "--month", default=None, help="月份 YYYY-MM，默认本月")
    stats_cmd.set_defaults(func=cmd_stats)

    export_cmd = sub.add_parser("export", help="导出 CSV")
    export_cmd.add_argument("file_path", metavar="文件路径", help="导出的 CSV 文件路径")
    export_cmd.add_argument("-m", "--month", default=None, help="月份 YYYY-MM，默认导出全部")
    export_cmd.set_defaults(func=cmd_export)

    return parser


def main(argv=None) -> int:
    """程序入口。返回退出码：成功 0，用户输入有误 2。"""
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "func", None)
    if handler is None:
        parser.print_help()
        return 0

    try:
        return handler(args)
    except LedgerError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


def cmd_add(args) -> int:
    """记一笔：校验、写库、打印回执。"""
    amount_cents = parse_cents(args.amount)
    note = (args.note or "").strip()
    if not note:
        raise LedgerError("说明不能为空")
    category = (args.category or "").strip() or DEFAULT_CATEGORY
    day = parse_day(args.day) if args.day else date.today().isoformat()

    with contextlib.closing(open_db(args)) as conn:
        record_id = store.add_record(conn, day, category, amount_cents, note)

    print(f"已记录 #{record_id}：{day} {category} {format_cents(amount_cents)} 元 {note}")
    return 0


def cmd_list(args) -> int:
    """看最近的记录。"""
    limit = parse_limit(args.limit) if args.limit is not None else DEFAULT_LIMIT

    with contextlib.closing(open_db(args)) as conn:
        records = store.list_recent(conn, limit)

    print(format_table(records) if records else "还没有记录。")
    return 0


def cmd_stats(args) -> int:
    """按月统计：先一行总额，再按分类从多到少各一行。"""
    month = parse_month(args.month) if args.month is not None else date.today().strftime("%Y-%m")

    with contextlib.closing(open_db(args)) as conn:
        records = store.month_records(conn, month)

    if not records:
        print(f"{month} 没有记录。")
        return 0

    total_cents = stats.sum_by_month(records, month)
    lines = [f"{month} 共 {len(records)} 笔，合计 {format_cents(total_cents)} 元"]
    for category, cents in stats.sorted_totals(stats.sum_by_category(records, month)):
        lines.append(
            "  "
            + _pad(category, STATS_CATEGORY_WIDTH)
            + _pad(format_cents(cents), AMOUNT_WIDTH, "right")
            + " 元"
        )
    print("\n".join(lines))
    return 0


def cmd_export(args) -> int:
    """导出全部或指定月份的记录。"""
    month = parse_month(args.month) if args.month is not None else None

    with contextlib.closing(open_db(args)) as conn:
        records = store.month_records(conn, month) if month is not None else store.all_records(conn)

    exporter.export_csv(records, args.file_path)
    print(f"已导出 {len(records)} 条记录到 {args.file_path}")
    return 0


def parse_month(text: str) -> str:
    """校验 ``YYYY-MM``，并确认这个月真实存在。"""
    s = (text or "").strip()
    try:
        parsed = datetime.strptime(s, "%Y-%m")
    except ValueError:
        raise LedgerError(f"月份应写成 YYYY-MM，并且是真实存在的月份：{text}") from None
    if parsed.strftime("%Y-%m") != s:
        raise LedgerError(f"月份应写成 YYYY-MM，并且是真实存在的月份：{text}")
    return s


def parse_limit(text: str) -> int:
    """条数必须是正整数。"""
    s = ("" if text is None else str(text)).strip()
    try:
        value = int(s)
    except ValueError:
        raise LedgerError(f"条数必须是正整数：{text}") from None
    if value <= 0:
        raise LedgerError(f"条数必须是正整数：{text}")
    return value


def format_table(records) -> str:
    """把记录排成一张表。中文字符占两列，按显示宽度对齐。"""
    header = [_pad("#", ID_WIDTH, "right"), _pad("日期", DATE_WIDTH), _pad("分类", CATEGORY_WIDTH), _pad("金额(元)", AMOUNT_WIDTH, "right"), "说明"]
    lines = ["  ".join(header)]
    for record in records:
        lines.append(
            "  ".join(
                [
                    _pad(str(record.id), ID_WIDTH, "right"),
                    _pad(record.date, DATE_WIDTH),
                    _pad(record.category, CATEGORY_WIDTH),
                    _pad(format_cents(record.amount_cents), AMOUNT_WIDTH, "right"),
                    record.note,
                ]
            )
        )
    return "\n".join(lines)


def parse_day(text: str) -> str:
    """校验 ``YYYY-MM-DD``，并确认这一天真实存在。"""
    s = (text or "").strip()
    try:
        parsed = datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        raise LedgerError(f"日期应写成 YYYY-MM-DD，并且是真实存在的日期：{text}") from None
    if parsed.isoformat() != s:
        raise LedgerError(f"日期应写成 YYYY-MM-DD，并且是真实存在的日期：{text}")
    return s


def _display_width(text: str) -> int:
    """按终端显示宽度算长度：全角字符占两列。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in str(text))


def _pad(text: str, width: int, align: str = "left") -> str:
    """按显示宽度补空格，让表格各列对齐。"""
    padding = " " * max(0, width - _display_width(text))
    return padding + text if align == "right" else text + padding


def open_db(args):
    """打开数据库并确保表已经建好。"""
    conn = store.connect(store.resolve_db_path(args.db))
    store.init_db(conn)
    return conn
