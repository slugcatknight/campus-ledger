"""命令行入口的测试：add 命令。"""

from datetime import date
import unicodedata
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


# ---------- list ----------


SAMPLE = [
    ("2026-12-01", "餐饮", 1250, "午饭"),
    ("2026-12-02", "餐饮", 1200, "晚饭"),
    ("2026-12-03", "学习", 4500, "教材"),
    ("2026-12-03", "日用", 600, "洗衣液"),
    ("2026-11-30", "餐饮", 800, "奶茶"),
]


def seed(db_path, rows=SAMPLE):
    conn = store.connect(db_path)
    store.init_db(conn)
    store.insert_many(conn, rows)
    conn.close()


def test_list_空库提示(db, capsys):
    assert run(db, "list") == 0
    assert capsys.readouterr().out == "还没有记录。\n"


def test_list_先显示表头(db, capsys):
    seed(db)
    run(db, "list")
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["#", "日期", "分类", "金额(元)", "说明"]


def test_list_按日期从新到旧(db, capsys):
    seed(db)
    run(db, "list")
    notes = [line.split()[-1] for line in capsys.readouterr().out.splitlines()[1:]]
    assert notes == ["洗衣液", "教材", "晚饭", "午饭", "奶茶"]


def test_list_金额保留两位小数(db, capsys):
    seed(db)
    run(db, "list")
    out = capsys.readouterr().out
    assert "6.00" in out
    assert "45.00" in out


def test_list_默认最多十条(db, capsys):
    rows = [(f"2026-12-{day:02d}", "餐饮", 100, f"第{day}天") for day in range(1, 13)]
    seed(db, rows)
    run(db, "list")
    assert len(capsys.readouterr().out.splitlines()) == 1 + 10


def test_list_n_限制条数(db, capsys):
    seed(db)
    run(db, "list", "-n", "2")
    assert len(capsys.readouterr().out.splitlines()) == 1 + 2


@pytest.mark.parametrize("value", ["0", "-1", "abc", "1.5", ""])
def test_list_n_非法时报错(db, capsys, value):
    assert run(db, "list", "-n", value) == 2
    captured = capsys.readouterr()
    assert captured.err.startswith("错误：")
    assert "正整数" in captured.err


def test_list_中文按显示宽度对齐(db, capsys):
    seed(db)
    run(db, "list")
    lines = capsys.readouterr().out.splitlines()

    def display_width(text):
        return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)

    def column_of(line, token):
        return display_width(line[: line.index(token)])

    def end_column(line, token):
        return column_of(line, token) + display_width(token)

    # 金额是右对齐的：表头"金额(元)"和各行金额的右边界应当落在同一列
    assert end_column(lines[0], "金额(元)") == end_column(lines[1], "6.00")
    assert end_column(lines[0], "金额(元)") == end_column(lines[2], "45.00")


# ---------- stats ----------


def test_stats_空月份只输出一行(db, capsys):
    assert run(db, "stats", "-m", "2026-12") == 0
    assert capsys.readouterr().out == "2026-12 没有记录。\n"


def test_stats_逐行输出格式(db, capsys):
    seed(
        db,
        [
            ("2026-12-01", "学习", 4500, "教材"),
            ("2026-12-02", "餐饮", 2000, "午饭"),
            ("2026-12-03", "日常用品", 600, "洗衣液"),
            ("2026-12-04", "餐饮", 450, "奶茶"),
        ],
    )
    assert run(db, "stats", "-m", "2026-12") == 0
    assert capsys.readouterr().out == (
        "2026-12 共 4 笔，合计 75.50 元\n"
        "  学习         45.00 元\n"
        "  餐饮         24.50 元\n"
        "  日常用品      6.00 元\n"
    )


def test_stats_只统计指定月份(db, capsys):
    seed(db)  # SAMPLE 里既有 2026-11 也有 2026-12
    run(db, "stats", "-m", "2026-12")
    out = capsys.readouterr().out
    assert out.splitlines()[0] == "2026-12 共 4 笔，合计 75.50 元"  # 1250+1200+4500+600
    assert "2026-11" not in out
    assert "奶茶" not in out


def test_stats_分类按金额从大到小(db, capsys):
    seed(db)
    run(db, "stats", "-m", "2026-12")
    categories = [line.strip().split()[0] for line in capsys.readouterr().out.splitlines()[1:]]
    assert categories == ["学习", "餐饮", "日用"]


def test_stats_默认本月(db, capsys):
    today = date.today()
    seed(db, [(today.isoformat(), "餐饮", 100, "午饭")])
    assert run(db, "stats") == 0
    assert capsys.readouterr().out.startswith(f"{today.strftime('%Y-%m')} 共 1 笔，合计 1.00 元\n")


@pytest.mark.parametrize("month", ["2026-13", "2026-1", "2026/12", "2026-12-01", "abcd", ""])
def test_stats_月份非法时报错(db, capsys, month):
    assert run(db, "stats", "-m", month) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("错误：")


def csv_lines(path):
    return path.read_text(encoding="utf-8-sig").splitlines()


def test_export_不给月份导出全部并按日期排序(db, tmp_path, capsys):
    seed(db)
    output = tmp_path / "all.csv"

    assert run(db, "export", str(output)) == 0

    captured = capsys.readouterr()
    assert captured.out == f"已导出 5 条记录到 {output}\n"
    assert captured.err == ""
    assert output.read_bytes().startswith(b"\xef\xbb\xbf")
    assert csv_lines(output) == [
        "日期,分类,金额(元),说明",
        "2026-11-30,餐饮,8.00,奶茶",
        "2026-12-01,餐饮,12.50,午饭",
        "2026-12-02,餐饮,12.00,晚饭",
        "2026-12-03,学习,45.00,教材",
        "2026-12-03,日用,6.00,洗衣液",
    ]


def test_export_指定月份只导出该月(db, tmp_path, capsys):
    seed(db)
    output = tmp_path / "november.csv"

    assert run(db, "export", str(output), "-m", "2026-11") == 0

    assert capsys.readouterr().out == f"已导出 1 条记录到 {output}\n"
    assert csv_lines(output) == [
        "日期,分类,金额(元),说明",
        "2026-11-30,餐饮,8.00,奶茶",
    ]


def test_export_指定月份无记录时只写表头(db, tmp_path, capsys):
    seed(db)
    output = tmp_path / "empty.csv"

    assert run(db, "export", str(output), "-m", "2026-10") == 0

    captured = capsys.readouterr()
    assert captured.out == f"已导出 0 条记录到 {output}\n"
    assert captured.err == ""
    assert csv_lines(output) == ["日期,分类,金额(元),说明"]


@pytest.mark.parametrize("month", ["2026-13", "2026-1", "2026/12", "2026-12-01", "abcd", ""])
def test_export_月份非法时报错且不生成文件(db, tmp_path, capsys, month):
    output = tmp_path / "invalid.csv"

    assert run(db, "export", str(output), "-m", month) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("错误：")
    assert not output.exists()


def test_export_父目录不存在时报错且不建目录(db, tmp_path, capsys):
    output = tmp_path / "不存在的目录" / "records.csv"

    assert run(db, "export", str(output)) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("错误：")
    assert not output.parent.exists()
