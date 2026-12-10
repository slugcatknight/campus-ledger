"""数据库存取的测试。"""

import sqlite3
from pathlib import Path

import pytest

from ledger import store


@pytest.fixture()
def conn(tmp_path):
    connection = store.connect(tmp_path / "test.db")
    store.init_db(connection)
    yield connection
    connection.close()


def test_路径优先级_命令行最高(tmp_path):
    env = {"LEDGER_DB": str(tmp_path / "from-env.db")}
    assert store.resolve_db_path(str(tmp_path / "cli.db"), env) == tmp_path / "cli.db"


def test_路径优先级_环境变量其次(tmp_path):
    env = {"LEDGER_DB": str(tmp_path / "from-env.db")}
    assert store.resolve_db_path(None, env) == tmp_path / "from-env.db"


def test_路径优先级_默认是当前目录(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert store.resolve_db_path(None, {}) == Path("ledger.db")


def test_环境变量为空时按默认处理(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert store.resolve_db_path(None, {"LEDGER_DB": ""}) == Path("ledger.db")


def test_connect_会自动建目录(tmp_path):
    db = tmp_path / "a" / "b" / "ledger.db"
    conn = store.connect(db)
    try:
        assert db.exists()
    finally:
        conn.close()


def test_init_db_建出_records_表(conn):
    names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "records" in names


def test_init_db_可以重复调用(conn):
    store.add_record(conn, "2026-12-01", "餐饮", 1250, "午饭")
    store.init_db(conn)  # 不应报错，也不应清空数据
    assert len(store.all_records(conn)) == 1


def test_add_record_返回自增编号(conn):
    first = store.add_record(conn, "2026-12-01", "餐饮", 1250, "午饭")
    second = store.add_record(conn, "2026-12-02", "学习", 4500, "教材")
    assert (first, second) == (1, 2)


def test_add_record_字段原样存下(conn):
    rid = store.add_record(conn, "2026-12-03", "日用", 600, "洗衣液")
    record = store.all_records(conn)[0]
    assert record == store.Record(rid, "2026-12-03", "日用", 600, "洗衣液")


def test_add_record_中文说明不会乱码(conn):
    store.add_record(conn, "2026-12-01", "餐饮", 800, "奶茶（热的）")
    assert store.all_records(conn)[0].note == "奶茶（热的）"


def test_add_record_金额为零被数据库拒绝(conn):
    with pytest.raises(sqlite3.IntegrityError):
        store.add_record(conn, "2026-12-01", "餐饮", 0, "免费")


def test_list_recent_空库返回空列表(conn):
    assert store.list_recent(conn) == []


def test_list_recent_按日期从新到旧(conn):
    store.insert_many(
        conn,
        [
            ("2026-12-01", "餐饮", 1250, "午饭"),
            ("2026-12-03", "学习", 4500, "教材"),
            ("2026-12-02", "餐饮", 1200, "晚饭"),
        ],
    )
    assert [r.date for r in store.list_recent(conn)] == ["2026-12-03", "2026-12-02", "2026-12-01"]


def test_list_recent_同一天后记的在前(conn):
    store.insert_many(
        conn,
        [
            ("2026-12-03", "学习", 4500, "教材"),
            ("2026-12-03", "日用", 600, "洗衣液"),
        ],
    )
    assert [r.note for r in store.list_recent(conn)] == ["洗衣液", "教材"]


def test_list_recent_受条数限制(conn):
    store.insert_many(conn, [(f"2026-12-{day:02d}", "餐饮", 100, f"第{day}天") for day in range(1, 8)])
    assert len(store.list_recent(conn, limit=3)) == 3


def test_all_records_按日期从旧到新(conn):
    store.insert_many(
        conn,
        [
            ("2026-12-03", "学习", 4500, "教材"),
            ("2026-12-01", "餐饮", 1250, "午饭"),
        ],
    )
    assert [r.date for r in store.all_records(conn)] == ["2026-12-01", "2026-12-03"]


def test_month_records_只取目标月(conn):
    store.insert_many(
        conn,
        [
            ("2026-12-01", "餐饮", 1250, "午饭"),
            ("2026-11-30", "餐饮", 800, "奶茶"),
            ("2026-12-03", "学习", 4500, "教材"),
        ],
    )
    assert [r.note for r in store.month_records(conn, "2026-12")] == ["午饭", "教材"]
    assert store.month_records(conn, "2020-01") == []


def test_内存数据库也能用():
    conn = store.connect(":memory:")
    try:
        store.init_db(conn)
        store.add_record(conn, "2026-12-01", "餐饮", 1250, "午饭")
        assert len(store.all_records(conn)) == 1
    finally:
        conn.close()
