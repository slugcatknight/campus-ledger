"""金额在「元」的文本和「分」的整数之间转换。

金额内部统一以「分」为单位的整数存储，显示时再换算成元。
"""

import re
from decimal import Decimal

# 合法的金额文本：非负整数，可选 1~2 位小数。不允许科学计数法、正负号、千分位等。
_AMOUNT_RE = re.compile(r"\d+(?:\.\d{1,2})?")


def parse_cents(text: str) -> int:
    """把「元」的字符串解析成「分」的整数。

    支持整数或 1~2 位小数；负数、空串、非数字、超过两位小数均抛 ValueError。
    """
    s = text.strip()
    if not _AMOUNT_RE.fullmatch(s):
        raise ValueError(f"非法金额：{text!r}（需为非负数，最多两位小数）")
    # 用 Decimal 精确换算，避免浮点误差。
    return int(Decimal(s) * 100)


def format_cents(cents: int) -> str:
    """把「分」的整数格式化成「元」的字符串，恒保留两位小数。"""
    sign = "-" if cents < 0 else ""
    yuan, fen = divmod(abs(int(cents)), 100)
    return f"{sign}{yuan}.{fen:02d}"
