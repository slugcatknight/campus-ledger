"""SQLite 存取：解析数据库路径、建表、写入、查询。

除了这里，其它模块不要直接写 SQL。
"""

import os
import sqlite3
from pathlib import Path
from typing import Iterable, NamedTuple

SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    date         TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    note         TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_records_date ON records(date);
"""

DEFAULT_DB_FILE = "ledger.db"
ENV_VAR = "LEDGER_DB"

_COLUMNS = "id, date, category, amount_cents, note"


class Record(NamedTuple):
    """一条记账记录。金额是「分」。"""

    id: int
    date: str
    category: str
    amount_cents: int
    note: str


def resolve_db_path(cli_value=None, environ=None) -> Path:
    """按优先级解析数据库文件路径：``--db`` > 环境变量 ``LEDGER_DB`` > 当前目录 ``ledger.db``。"""
    env = os.environ if environ is None else environ
    if cli_value:
        return Path(cli_value).expanduser()
    from_env = env.get(ENV_VAR)
    if from_env:
        return Path(from_env).expanduser()
    return Path(DEFAULT_DB_FILE)


def connect(db_path) -> sqlite3.Connection:
    """打开连接，必要时先建好数据库文件所在的目录。"""
    path = Path(db_path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """建表建索引。可以重复调用，不会破坏已有数据。"""
    conn.executescript(SCHEMA)
    conn.commit()


def add_record(conn: sqlite3.Connection, date: str, category: str, amount_cents: int, note: str) -> int:
    """插入一条记录，返回它的编号。"""
    cur = conn.execute(
        "INSERT INTO records (date, category, amount_cents, note) VALUES (?, ?, ?, ?)",
        (date, category, amount_cents, note),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_recent(conn: sqlite3.Connection, limit: int = 10) -> list:
    """最近的记录：按日期从新到旧，同一天里后记的在前。"""
    rows = conn.execute(
        f"SELECT {_COLUMNS} FROM records ORDER BY date DESC, id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [_as_record(row) for row in rows]


def all_records(conn: sqlite3.Connection) -> list:
    """全部记录：按日期从旧到新，导出用。"""
    rows = conn.execute(f"SELECT {_COLUMNS} FROM records ORDER BY date ASC, id ASC").fetchall()
    return [_as_record(row) for row in rows]


def month_records(conn: sqlite3.Connection, month: str) -> list:
    """某个月的全部记录（``month`` 形如 ``2026-12``）。"""
    rows = conn.execute(
        f"SELECT {_COLUMNS} FROM records WHERE substr(date, 1, 7) = ? ORDER BY date ASC, id ASC",
        (month,),
    ).fetchall()
    return [_as_record(row) for row in rows]


def insert_many(conn: sqlite3.Connection, records: Iterable[tuple]) -> None:
    """批量插入 ``(date, category, amount_cents, note)``，测试和演示用。"""
    conn.executemany(
        "INSERT INTO records (date, category, amount_cents, note) VALUES (?, ?, ?, ?)",
        list(records),
    )
    conn.commit()


def _as_record(row: sqlite3.Row) -> Record:
    return Record(
        id=row["id"],
        date=row["date"],
        category=row["category"],
        amount_cents=row["amount_cents"],
        note=row["note"],
    )
