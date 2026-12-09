"""campus_ledger.money 的测试。"""

import pytest

from campus_ledger.money import format_cents, parse_cents


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12", 1200),
        ("12.5", 1250),
        ("12.50", 1250),
        ("0", 0),
        ("0.5", 50),
        ("0.05", 5),
        ("100", 10000),
    ],
)
def test_parse_cents_valid(text, expected):
    assert parse_cents(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "-5",          # 负数
        "-0.01",       # 负数
        "",            # 空串
        "   ",         # 只有空白
        "abc",         # 非数字
        "12,5",        # 非数字（逗号）
        "1e3",         # 非数字（科学计数法）
        "12.34.5",     # 非数字（多个小数点）
        "12.345",      # 三位小数
        "0.001",       # 三位小数
        "12.",         # 小数点后无数字
        ".5",          # 无整数部分
    ],
)
def test_parse_cents_invalid(text):
    with pytest.raises(ValueError):
        parse_cents(text)


@pytest.mark.parametrize(
    ("cents", "expected"),
    [
        (1250, "12.50"),
        (0, "0.00"),
        (5, "0.05"),
        (50, "0.50"),
        (100, "1.00"),
        (12345, "123.45"),
    ],
)
def test_format_cents(cents, expected):
    assert format_cents(cents) == expected
