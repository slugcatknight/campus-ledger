"""统计函数的测试。

这里用 ``stats.`` 前缀调用，而不是 from ... import：函数还没写的时候，
得到的是几条失败的用例，而不是整个文件收集失败。
"""

import pytest

from ledger import stats
from ledger.store import Record


def rec(date, category, cents, note="测试"):
    return Record(id=0, date=date, category=category, amount_cents=cents, note=note)


RECORDS = [
    rec("2026-12-01", "餐饮", 1250),
    rec("2026-12-02", "餐饮", 1200),
    rec("2026-12-03", "学习", 4500),
    rec("2026-12-03", "日用", 600),
    rec("2026-11-30", "餐饮", 800),
]


# ---------- 2.1 sum_by_month ----------


def test_按月合计_只统计目标月():
    assert stats.sum_by_month(RECORDS, "2026-12") == 1250 + 1200 + 4500 + 600


def test_按月合计_换一个月也对():
    assert stats.sum_by_month(RECORDS, "2026-11") == 800


def test_按月合计_没有记录的月份是零():
    assert stats.sum_by_month(RECORDS, "2020-01") == 0


def test_按月合计_空列表是零():
    assert stats.sum_by_month([], "2026-12") == 0


def test_按月合计_前缀月份不误匹配():
    # "2026-1" 会被 startswith 误匹配 2026-10/11/12；精确比较只统计 2026-01，数据里没有，故为 0
    records = [
        rec("2026-10-01", "餐饮", 1000),
        rec("2026-11-01", "餐饮", 2000),
        rec("2026-12-01", "餐饮", 3000),
    ]
    assert stats.sum_by_month(records, "2026-1") == 0

# ---------- 2.2 sum_by_category ----------


def test_按分类汇总_正常():
    totals = stats.sum_by_category(RECORDS, "2026-12")
    assert totals == {"餐饮": 2450, "学习": 4500, "日用": 600}


def test_按分类汇总_只统计目标月():
    assert stats.sum_by_category(RECORDS, "2026-11") == {"餐饮": 800}


def test_按分类汇总_空月份返回空字典():
    assert stats.sum_by_category(RECORDS, "2020-01") == {}


def test_按分类汇总_前缀月份不误匹配():
    # 同上，"2026-1" 不应误匹配 2026-10/11/12
    records = [
        rec("2026-10-01", "餐饮", 1000),
        rec("2026-11-01", "学习", 2000),
        rec("2026-12-01", "日用", 3000),
    ]
    assert stats.sum_by_category(records, "2026-1") == {}


def test_分类排序_金额从大到小():
    totals = stats.sum_by_category(RECORDS, "2026-12")
    assert stats.sorted_totals(totals) == [("学习", 4500), ("餐饮", 2450), ("日用", 600)]


def test_分类排序_金额相同按分类名():
    records = [
        rec("2026-12-01", "饮食", 100),
        rec("2026-12-01", "交通", 100),
        rec("2026-12-01", "学习", 300),
    ]
    assert stats.sorted_totals(stats.sum_by_category(records, "2026-12")) == [
        ("学习", 300),
        ("交通", 100),
        ("饮食", 100),
    ]
