"""金额在「元」的文本和「分」的整数之间转换。

内部一律用「分」的整数存金额，显示时再换算成元，避免浮点误差。
"""

import re
from decimal import Decimal

from .errors import LedgerError

# 合法写法：整数部分加 1~2 位小数。正负号先照收，交给下面统一判"必须大于 0"。
_PLAIN = re.compile(r"[+-]?\d+(?:\.\d{1,2})?")
# 能看出"小数位太多"的写法，单独给一条更好懂的报错。
_TOO_MANY_DECIMALS = re.compile(r"[+-]?\d+\.\d{3,}")


def parse_cents(text: str) -> int:
    """把「元」的文本解析成「分」的整数。

    金额必须大于 0；空、非数字、负数、超过两位小数都抛 ``LedgerError``。
    """
    s = "" if text is None else str(text).strip()
    if not s:
        raise LedgerError("金额不能为空")
    if _TOO_MANY_DECIMALS.fullmatch(s):
        raise LedgerError(f"金额最多两位小数：{text}")
    if not _PLAIN.fullmatch(s):
        raise LedgerError(f"金额必须是数字：{text}")

    cents = int(Decimal(s) * 100)
    if cents <= 0:
        raise LedgerError(f"金额必须大于 0：{text}")
    return cents


def format_cents(cents: int) -> str:
    """把「分」的整数格式化成「元」的文本，固定两位小数。"""
    cents = int(cents)
    sign = "-" if cents < 0 else ""
    yuan, fen = divmod(abs(cents), 100)
    return f"{sign}{yuan}.{fen:02d}"
