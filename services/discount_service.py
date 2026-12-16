from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from flask import session
from sqlalchemy import select

from database.db import db, transaction
from models.discount import Discount, build_strategy
from utils.exceptions import InvalidDiscountError, ValidationError
from utils.helpers import parse_bool, parse_int, quantize_money, to_decimal
from utils.validators import DISCOUNT_TYPES, validate_discount_code


def find_discount(code: str) -> Discount | None:
    code = (code or "").strip().upper()
    if not code:
        return None
    return db.session.scalar(select(Discount).where(Discount.code == code))


def get_valid_discount(code: str, subtotal: Decimal) -> Discount:
    if not (code or "").strip():
        raise InvalidDiscountError("შეიყვანეთ კუპონის კოდი.")
    discount = find_discount(code)
    if discount is None:
        raise InvalidDiscountError("ასეთი კუპონი არ არსებობს.")
    discount.validate_for(subtotal)
    return discount


def apply_coupon_to_session(code: str, subtotal: Decimal) -> Discount:
    discount = get_valid_discount(code, subtotal)
    session["coupon"] = discount.code
    return discount


def remove_coupon_from_session() -> None:
    session.pop("coupon", None)


def _parse_datetime(raw: str | None) -> datetime | None:
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        value = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValidationError("თარიღის ფორმატი არასწორია.") from exc
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def save_discount(data: dict, discount: Discount | None = None) -> Discount:
    code = validate_discount_code(data.get("code", ""))
    discount_type = data.get("discount_type", "")
    if discount_type not in DISCOUNT_TYPES:
        raise ValidationError("აირჩიეთ ფასდაკლების ტიპი.")
    value = quantize_money(to_decimal(data.get("value", ""), "მნიშვნელობა"))
    build_strategy(discount_type, value)
    min_order = quantize_money(to_decimal(data.get("min_order") or "0", "მინიმალური თანხა"))
    if min_order < 0:
        raise ValidationError("მინიმალური თანხა უარყოფითი ვერ იქნება.")
    starts_at = _parse_datetime(data.get("starts_at"))
    expires_at = _parse_datetime(data.get("expires_at"))
    if starts_at and expires_at and expires_at <= starts_at:
        raise ValidationError("დასრულების თარიღი უნდა იყოს დაწყების შემდეგ.")
    usage_limit = parse_int(data.get("usage_limit"), None, minimum=1)

    duplicate = find_discount(code)
    if duplicate is not None and (discount is None or duplicate.id != discount.id):
        raise ValidationError("ასეთი კოდი უკვე არსებობს.")

    with transaction():
        if discount is None:
            discount = Discount()
            db.session.add(discount)
        discount.code = code
        discount.description = (data.get("description") or "").strip()[:255]
        discount.discount_type = discount_type
        discount.value = value
        discount.min_order = min_order
        discount.starts_at = starts_at
        discount.expires_at = expires_at
        discount.usage_limit = usage_limit
        discount.is_active = parse_bool(data.get("is_active", ""))
    return discount


def toggle_discount(discount: Discount) -> Discount:
    with transaction():
        discount.is_active = not discount.is_active
    return discount


def delete_discount(discount: Discount) -> None:
    with transaction():
        db.session.delete(discount)


def list_discounts() -> list[Discount]:
    return list(db.session.scalars(select(Discount).order_by(Discount.created_at.desc())))
