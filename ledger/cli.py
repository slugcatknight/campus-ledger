"""命令行入口：解析参数、校验输入、打印结果。

这个模块只管"把用户的输入变成调用"，具体存取在 store.py，统计在 stats.py。
"""

import argparse
import contextlib
import sys
from datetime import date, datetime

from . import store
from .errors import LedgerError
from .money import format_cents, parse_cents

DEFAULT_CATEGORY = "其他"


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


def open_db(args):
    """打开数据库并确保表已经建好。"""
    conn = store.connect(store.resolve_db_path(args.db))
    store.init_db(conn)
    return conn
