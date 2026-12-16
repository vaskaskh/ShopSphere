from __future__ import annotations

import secrets
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Iterable

from utils.exceptions import ValidationError

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
HUNDRED = Decimal("100")


def to_decimal(value, field: str = "თანხა") -> Decimal:
    if isinstance(value, Decimal):
        return value
    try:
        text = str(value).strip().replace(",", ".").replace("₾", "").replace(" ", "")
        result = Decimal(text)
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValidationError(f"{field}: არასწორი რიცხვითი მნიშვნელობა.") from exc
    if not result.is_finite():
        raise ValidationError(f"{field}: არასწორი რიცხვითი მნიშვნელობა.")
    return result


def quantize_money(amount: Decimal) -> Decimal:
    return to_decimal(amount).quantize(CENT, rounding=ROUND_HALF_UP)


def money_to_cents(amount) -> int:
    return int(quantize_money(to_decimal(amount)) * HUNDRED)


def cents_to_money(cents: int | None) -> Decimal:
    return (Decimal(int(cents or 0)) / HUNDRED).quantize(CENT)


def format_price(amount) -> str:
    value = quantize_money(to_decimal(amount))
    return f"{value:,.2f}".replace(",", " ") + " ₾"


def calculate_total(items: Iterable) -> Decimal:
    from utils.functional_utils import sum_decimals

    def line(item) -> Decimal:
        if isinstance(item, tuple):
            price, qty = item
        else:
            price, qty = item.unit_price, item.quantity
        return to_decimal(price) * int(qty)

    return quantize_money(sum_decimals(map(line, items)))


def calculate_discount(subtotal, discount_type: str, value) -> Decimal:
    from models.discount import build_strategy

    subtotal = to_decimal(subtotal)
    if subtotal < 0:
        raise ValidationError("ჯამი უარყოფითი ვერ იქნება.")
    strategy = build_strategy(discount_type, to_decimal(value))
    return strategy.calculate(subtotal)


def generate_order_number(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return f"SS-{now:%Y%m%d}-{secrets.token_hex(3).upper()}"


def export_orders_to_json(orders: Iterable, path: str) -> int:
    from utils.json_handler import write_json

    payload = [order.to_dict() for order in orders]
    write_json(path, {"type": "orders", "exported_at": utcnow().isoformat(), "count": len(payload), "items": payload})
    return len(payload)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def format_datetime(value: datetime | None) -> str:
    if value is None:
        return "—"
    months = ("იან", "თებ", "მარ", "აპრ", "მაი", "ივნ", "ივლ", "აგვ", "სექ", "ოქტ", "ნოე", "დეკ")
    value = as_utc(value)
    return f"{value.day} {months[value.month - 1]} {value.year}, {value:%H:%M}"


TRUTHY: frozenset[str] = frozenset({"1", "true", "on", "yes"})


def parse_bool(value) -> bool:
    return str(value).strip().lower() in TRUTHY


def parse_int(value, default: int | None = None, *, minimum: int | None = None, maximum: int | None = None):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    if minimum is not None and number < minimum:
        return default
    if maximum is not None and number > maximum:
        return default
    return number
