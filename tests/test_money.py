"""金额换算的测试。"""

import pytest

from ledger.errors import LedgerError
from ledger.money import format_cents, parse_cents


@pytest.mark.parametrize(
    "text, cents",
    [
        ("1", 100),
        ("12", 1200),
        ("12.5", 1250),
        ("12.50", 1250),
        ("12.05", 1205),
        ("0.01", 1),
        ("0.1", 10),
        ("999999", 99999900),
        ("  12.5  ", 1250),  # 前后空白要去掉
    ],
)
def test_parse_cents_正常输入(text, cents):
    assert parse_cents(text) == cents


@pytest.mark.parametrize(
    "text",
    ["", "   ", "abc", "12元", "1.234", "1.", ".5", "-1", "-0.5", "1,000", "1e3", "0", "0.00"],
)
def test_parse_cents_非法输入(text):
    with pytest.raises(LedgerError):
        parse_cents(text)


def test_parse_cents_超过两位小数给出专门提示():
    with pytest.raises(LedgerError, match="最多两位小数"):
        parse_cents("1.234")


def test_parse_cents_零和负数提示大于零():
    with pytest.raises(LedgerError, match="大于 0"):
        parse_cents("0")
    with pytest.raises(LedgerError, match="必须大于 0"):
        parse_cents("-1")


def test_parse_cents_非数字提示():
    with pytest.raises(LedgerError, match="必须是数字"):
        parse_cents("午饭")


@pytest.mark.parametrize(
    "cents, text",
    [
        (0, "0.00"),
        (1, "0.01"),
        (10, "0.10"),
        (100, "1.00"),
        (1250, "12.50"),
        (1205, "12.05"),
        (99999900, "999999.00"),
        (-1250, "-12.50"),
    ],
)
def test_format_cents(cents, text):
    assert format_cents(cents) == text


@pytest.mark.parametrize("text", ["1", "12.5", "0.01", "999999.99"])
def test_解析和格式化能来回换(text):
    cents = parse_cents(text)
    assert parse_cents(format_cents(cents)) == cents
