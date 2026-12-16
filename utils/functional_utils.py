from __future__ import annotations

from collections.abc import Callable, Iterable
from decimal import Decimal
from functools import reduce

from utils.helpers import ZERO, quantize_money

SORT_OPTIONS: dict[str, tuple[str, Callable, bool]] = {
    "newest": ("უახლესი", lambda p: (p.created_at is not None, p.created_at, p.id), True),
    "price_asc": ("ფასი: ზრდადობით", lambda p: p.final_price, False),
    "price_desc": ("ფასი: კლებადობით", lambda p: p.final_price, True),
    "name": ("სახელით (ა–ჰ)", lambda p: p.name.casefold(), False),
    "discount": ("ყველაზე დიდი ფასდაკლება", lambda p: p.sale_percent, True),
}


def filter_products(
    products: Iterable,
    *,
    query: str | None = None,
    category_ids: set[int] | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    in_stock_only: bool = False,
    on_sale_only: bool = False,
) -> list:
    predicates: list[Callable] = [lambda p: p.is_active]
    if query:
        needle = query.casefold().strip()
        predicates.append(
            lambda p: needle in p.name.casefold()
            or needle in (p.description or "").casefold()
            or needle in (p.brand or "").casefold()
            or (p.category is not None and needle in p.category.name.casefold())
        )
    if category_ids:
        predicates.append(lambda p: p.category_id in category_ids)
    if min_price is not None:
        predicates.append(lambda p: p.final_price >= min_price)
    if max_price is not None:
        predicates.append(lambda p: p.final_price <= max_price)
    if in_stock_only:
        predicates.append(lambda p: p.stock > 0)
    if on_sale_only:
        predicates.append(lambda p: p.sale_percent > 0)

    return list(filter(lambda p: all(map(lambda pred: pred(p), predicates)), products))


def sort_products(products: Iterable, sort_key: str = "newest") -> list:
    _label, key_func, reverse = SORT_OPTIONS.get(sort_key, SORT_OPTIONS["newest"])
    return sorted(products, key=key_func, reverse=reverse)


def apply_percentage(prices: Iterable[Decimal], percent: Decimal | int) -> list[Decimal]:
    factor = Decimal(1) + Decimal(percent) / Decimal(100)
    return list(map(lambda price: max(quantize_money(price * factor), ZERO), prices))


def sum_decimals(values: Iterable[Decimal]) -> Decimal:
    return reduce(lambda acc, value: acc + value, values, ZERO)


def count_items(items: Iterable) -> int:
    return reduce(lambda acc, item: acc + item.quantity, items, 0)


def cart_savings(items: Iterable) -> Decimal:
    discounted = filter(lambda item: item.product.sale_percent > 0, items)
    return quantize_money(
        sum_decimals(map(lambda item: (item.product.price - item.unit_price) * item.quantity, discounted))
    )


def unique_category_names(items: Iterable) -> set[str]:
    return {item.product.category.name for item in items if item.product.category is not None}


def revenue_by_day(orders: Iterable, days: list) -> list[tuple]:
    orders = list(orders)
    return list(
        map(
            lambda day: (
                day,
                sum_decimals(
                    map(
                        lambda o: o.total,
                        filter(lambda o: o.created_at is not None and o.created_at.date() == day, orders),
                    )
                ),
            ),
            days,
        )
    )
