"""命令行入口的测试：add 命令。"""

from datetime import date
from pathlib import Path

import pytest

from ledger import store
from ledger.cli import main


@pytest.fixture()
def db(tmp_path):
    return str(tmp_path / "test.db")


def run(db_path, *argv):
    """跑一次命令行，返回 (退出码, 标准输出, 标准错误)。"""
    return main(["--db", db_path, *argv])


def test_add_成功输出回执(db, capsys):
    assert run(db, "add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-01") == 0
    out = capsys.readouterr().out
    assert out == "已记录 #1：2026-12-01 餐饮 12.50 元 午饭\n"


def test_add_默认分类是其他(db, capsys):
    run(db, "add", "8", "奶茶", "-d", "2026-11-30")
    assert "其他" in capsys.readouterr().out


def test_add_默认日期是今天(db, capsys):
    run(db, "add", "8", "奶茶")
    assert date.today().isoformat() in capsys.readouterr().out


def test_add_真的写进了数据库(db):
    run(db, "add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-01")
    conn = store.connect(db)
    try:
        records = store.all_records(conn)
    finally:
        conn.close()
    assert [(r.date, r.category, r.amount_cents, r.note) for r in records] == [
        ("2026-12-01", "餐饮", 1250, "午饭")
    ]


def test_add_连续两次编号递增(db, capsys):
    run(db, "add", "1", "甲", "-d", "2026-12-01")
    run(db, "add", "2", "乙", "-d", "2026-12-02")
    out = capsys.readouterr().out
    assert "#1" in out.splitlines()[0]
    assert "#2" in out.splitlines()[1]


@pytest.mark.parametrize(
    "amount",
    ["0", "-1", "abc", "1.234", ""],
)
def test_add_金额非法时报错(db, capsys, amount):
    assert run(db, "add", amount, "午饭") == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("错误：")


def test_add_说明为空时报错(db, capsys):
    assert run(db, "add", "12.5", "   ") == 2
    assert "说明不能为空" in capsys.readouterr().err


@pytest.mark.parametrize("day", ["2026-02-30", "2026-13-01", "2026/12/01", "2026-1-1", "今天"])
def test_add_日期非法时报错(db, capsys, day):
    assert run(db, "add", "12.5", "午饭", "-d", day) == 2
    assert capsys.readouterr().err.startswith("错误：")


def test_add_日期非法时不写库(db):
    run(db, "add", "12.5", "午饭", "-d", "2026-02-30")
    assert not Path(db).exists()  # 校验在打开数据库之前，非法输入连库文件都不会建


def test_没有子命令时打印帮助并返回零(capsys):
    assert main([]) == 0
    assert "add" in capsys.readouterr().out
