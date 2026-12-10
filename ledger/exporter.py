"""CSV 导出：只负责格式化记录和写文件，不访问数据库。"""

import csv
from pathlib import Path

from .errors import LedgerError
from .money import format_cents


def export_csv(records, file_path) -> None:
    """把记录按固定列顺序写成带 BOM 的 UTF-8 CSV。"""
    path = Path(file_path)
    if not path.parent.is_dir():
        raise LedgerError(f"目标父目录不存在或不是目录：{path.parent}")

    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["日期", "分类", "金额(元)", "说明"])
        for record in records:
            writer.writerow(
                [record.date, record.category, format_cents(record.amount_cents), record.note]
            )
