"""CSV 导出函数的测试。"""

import csv

import pytest

from ledger import exporter
from ledger.errors import LedgerError
from ledger.store import Record


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.reader(file))


def test_导出csv_带BOM且覆盖写入正确内容(tmp_path):
    output = tmp_path / "records.csv"
    output.write_text("旧内容", encoding="utf-8")
    records = [
        Record(1, "2026-12-01", "餐饮", 1250, '午饭, "加蛋"'),
        Record(2, "2026-12-02", "日用", 600, "洗衣液"),
    ]

    exporter.export_csv(records, output)

    assert output.read_bytes().startswith(b"\xef\xbb\xbf")
    assert read_csv(output) == [
        ["日期", "分类", "金额(元)", "说明"],
        ["2026-12-01", "餐饮", "12.50", '午饭, "加蛋"'],
        ["2026-12-02", "日用", "6.00", "洗衣液"],
    ]


def test_导出csv_空记录只有表头(tmp_path):
    output = tmp_path / "empty.csv"

    exporter.export_csv([], output)

    assert output.read_bytes().startswith(b"\xef\xbb\xbf")
    assert read_csv(output) == [["日期", "分类", "金额(元)", "说明"]]


def test_导出csv_父目录不存在时报错且不建目录(tmp_path):
    output = tmp_path / "不存在的目录" / "records.csv"

    with pytest.raises(LedgerError, match="目录"):
        exporter.export_csv([], output)

    assert not output.parent.exists()
