from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

MONEY = Decimal("0.01")


def to_money(value: Decimal | int | float | str) -> Decimal:
    return Decimal(str(value)).quantize(MONEY, rounding=ROUND_HALF_UP)


def discounted_price(price: Decimal, discount_percent: Decimal) -> Decimal:
    discount = Decimal("1") - (Decimal(discount_percent) / Decimal("100"))
    return to_money(Decimal(price) * discount)
