from __future__ import annotations

import secrets
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from database.db import db, transaction
from models.order import Order
from models.user import User
from utils.exceptions import NisiaLimitError, OrderNotFoundError, ValidationError
from utils.functional_utils import sum_decimals
from utils.helpers import ZERO, as_utc, format_price, quantize_money, utcnow

NISIA_METHOD = "nisia"
NISIA_LIMIT = Decimal("200.00")
OVERDUE_DAYS = 30

SELLER_MOODS: tuple[tuple[int, str], ...] = (
    (0, "რვეული სუფთაა — ასეთ მყიდველს რა ჯობია! 🙂"),
    (50, "არაუშავს, შენ გენდობი. როცა შეძლებ, მაშინ მოიტანე."),
    (90, "ცოტა ბევრი კი დაგროვდა… ხელფასის მერე შემოიარე, ხომ?"),
    (100, "ახლა მხოლოდ ნაღდი ფული, ძმაო. რვეული სავსეა!"),
)


def is_open(order: Order) -> bool:
    return order.payment_method == NISIA_METHOD and order.payment_status == "unpaid" and order.status != "cancelled"


def is_overdue(order: Order, now: datetime | None = None) -> bool:
    now = now or utcnow()
    return is_open(order) and as_utc(order.created_at) < now - timedelta(days=OVERDUE_DAYS)


def entries_for(user: User) -> list[Order]:
    return list(db.session.scalars(
        select(Order)
        .where(Order.user_id == user.id, Order.payment_method == NISIA_METHOD)
        .order_by(Order.created_at.desc())
    ))


def open_entries(user: User) -> list[Order]:
    return list(filter(is_open, entries_for(user)))


def current_debt(user: User) -> Decimal:
    return quantize_money(sum_decimals(map(lambda o: o.total, open_entries(user))))


def debt_percent(debt: Decimal) -> int:
    return min(100, int(debt / NISIA_LIMIT * 100))


def seller_comment(debt: Decimal) -> str:
    percent = debt_percent(debt)
    eligible = [text for threshold, text in SELLER_MOODS if percent >= threshold]
    return eligible[-1]


def check_credit(user: User, amount: Decimal) -> None:
    entries = open_entries(user)
    if any(map(is_overdue, entries)):
        raise NisiaLimitError(
            f"{OVERDUE_DAYS} დღეზე მეტია გელოდები, შვილო! ჯერ ძველი ვალი გაისტუმრე და მერე ისევ ჩაგიწერ."
        )
    debt = quantize_money(sum_decimals(map(lambda o: o.total, entries)))
    if debt + amount > NISIA_LIMIT:
        left = max(NISIA_LIMIT - debt, ZERO)
        raise NisiaLimitError(
            f"ჯერ ძველი ვალი გადაიხადე, შვილო! რვეულში უკვე {format_price(debt)} გიწერია, "
            f"ლიმიტი {format_price(NISIA_LIMIT)}-ია — კიდევ მხოლოდ {format_price(left)} შემიძლია ჩაგიწერო."
        )


def lock_user(user: User) -> None:
    db.session.execute(select(User.id).where(User.id == user.id).with_for_update())


def settle(user: User, order_number: str | None = None) -> list[Order]:
    targets = open_entries(user)
    if order_number is not None:
        targets = [o for o in targets if o.order_number == order_number]
        if not targets:
            raise OrderNotFoundError("ასეთი ჩანაწერი რვეულში არ არის.")
    if not targets:
        raise ValidationError("რვეულში გადასახდელი არაფერი გიწერია.")
    with transaction():
        for order in targets:
            order.payment_status = "paid"
            order.payment_reference = f"NIS-{secrets.token_hex(5).upper()}"
            if order.status == "pending":
                order.status = "paid"
    return targets


def notebook(user: User) -> dict:
    entries = entries_for(user)
    debt = quantize_money(sum_decimals(map(lambda o: o.total, filter(is_open, entries))))
    now = utcnow()
    return {
        "entries": [
            {
                "order": o,
                "open": is_open(o),
                "overdue": is_overdue(o, now),
                "due": as_utc(o.created_at) + timedelta(days=OVERDUE_DAYS),
            }
            for o in entries
        ],
        "debt": debt,
        "limit": NISIA_LIMIT,
        "left": max(NISIA_LIMIT - debt, ZERO),
        "percent": debt_percent(debt),
        "comment": seller_comment(debt),
        "overdue_days": OVERDUE_DAYS,
    }
