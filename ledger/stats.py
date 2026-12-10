"""按月统计。纯函数，不碰数据库：传进来记录列表，返回数字。"""


def sum_by_month(records, month: str) -> int:
    """某个月的支出合计，单位「分」。"""
    return sum(record.amount_cents for record in records if record.date.startswith(month))


def sum_by_category(records, month: str) -> dict:
    """某个月按分类汇总支出，单位「分」。返回「分类 -> 金额」。"""
    totals = {}
    for record in records:
        if record.date.startswith(month):
            totals[record.category] = totals.get(record.category, 0) + record.amount_cents
    return totals


def sorted_totals(totals: dict) -> list:
    """把「分类 -> 金额」按金额从大到小排；金额相同按分类名。"""
    return sorted(totals.items(), key=lambda item: (-item[1], item[0]))
