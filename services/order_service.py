from __future__ import annotations

import secrets
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from database.db import db, transaction
from models.discount import Discount
from models.order import ORDER_STATUSES, PAYMENT_METHODS, STATUS_TRANSITIONS, Order, OrderItem
from models.product import Product
from models.user import User
from services import cart_service, nisia_service
from utils.exceptions import (
    EmptyCartError,
    InsufficientStockError,
    InvalidDiscountError,
    OrderNotFoundError,
    ValidationError,
)
from utils.functional_utils import revenue_by_day, sum_decimals
from utils.helpers import generate_order_number, money_to_cents, quantize_money, utcnow
from utils.validators import validate_email, validate_name, validate_phone


def validate_checkout_form(form: dict) -> dict:
    errors: dict[str, str] = {}
    cleaned: dict = {}
    checks = (
        ("full_name", lambda v: validate_name(v, "სახელი და გვარი")),
        ("email", validate_email),
        ("phone", validate_phone),
        ("city", lambda v: validate_name(v, "ქალაქი", 80)),
        ("address", lambda v: validate_name(v, "მისამართი", 255)),
    )
    for field_name, validator in checks:
        try:
            cleaned[field_name] = validator(form.get(field_name, ""))
        except ValidationError as exc:
            errors[field_name] = exc.message
    cleaned["note"] = (form.get("note") or "").strip()[:500]
    method = form.get("payment_method", "card")
    if method not in PAYMENT_METHODS:
        errors["payment_method"] = "აირჩიეთ გადახდის მეთოდი."
    cleaned["payment_method"] = method
    if errors:
        exc = ValidationError(next(iter(errors.values())), errors=list(errors.values()))
        exc.field_errors = errors
        raise exc
    return cleaned


def simulate_payment(method: str, amount_cents: int) -> tuple[str, str | None]:
    if amount_cents < 0:
        raise ValidationError("გადასახდელი თანხა არასწორია.")
    if method == "card":
        return "paid", f"SIM-{secrets.token_hex(6).upper()}"
    return "unpaid", None


def place_order(user: User, form: dict) -> Order:
    data = validate_checkout_form(form)
    summary = cart_service.build_summary()
    if summary.is_empty:
        raise EmptyCartError()
    if summary.coupon_error:
        raise InvalidDiscountError(summary.coupon_error)

    with transaction():
        product_ids = sorted(line.product.id for line in summary.lines)
        locked = {
            p.id: p
            for p in db.session.scalars(
                select(Product).where(Product.id.in_(product_ids)).with_for_update()
            )
        }

        order = Order(
            order_number=generate_order_number(),
            user_id=user.id,
            status="pending",
            full_name=data["full_name"],
            email=data["email"],
            phone=data["phone"],
            city=data["city"],
            address=data["address"],
            note=data["note"],
            payment_method=data["payment_method"],
        )

        for line in summary.lines:
            product = locked.get(line.product.id)
            if product is None or not product.is_active:
                raise InsufficientStockError(message=f"„{line.product.name}“ აღარ არის ხელმისაწვდომი.")
            if product.stock < line.quantity:
                raise InsufficientStockError(product.name, product.stock)
            product.stock -= line.quantity
            order.items.append(
                OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    product_image=product.image_url,
                    unit_price_cents=money_to_cents(product.final_price),
                    original_price_cents=product.price_cents,
                    quantity=line.quantity,
                )
            )

        if summary.coupon is not None:
            coupon = db.session.get(Discount, summary.coupon.id, with_for_update=True)
            coupon.validate_for(summary.subtotal)
            coupon.times_used += 1
            order.discount_code = coupon.code

        order.subtotal_cents = money_to_cents(summary.subtotal)
        order.savings_cents = money_to_cents(summary.product_savings)
        order.discount_cents = money_to_cents(summary.coupon_discount)
        order.shipping_cents = money_to_cents(summary.shipping)
        order.total_cents = money_to_cents(summary.total)

        if order.payment_method == nisia_service.NISIA_METHOD:
            nisia_service.lock_user(user)
            nisia_service.check_credit(user, order.total)

        payment_status, reference = simulate_payment(order.payment_method, order.total_cents)
        order.payment_status = payment_status
        order.payment_reference = reference
        if payment_status == "paid":
            order.status = "paid"

        user.phone = user.phone or data["phone"]
        user.city = user.city or data["city"]
        user.address = user.address or data["address"]

        db.session.add(order)
        if user.cart is not None:
            user.cart.clear()

    cart_service.clear_cart()
    return order


def get_order_for_user(user: User, order_number: str) -> Order:
    order = db.session.scalar(
        select(Order).where(Order.order_number == order_number).options(selectinload(Order.items))
    )
    if order is None or (order.user_id != user.id and not user.is_admin):
        raise OrderNotFoundError()
    return order


def get_order(order_id: int) -> Order:
    order = db.session.get(Order, order_id)
    if order is None:
        raise OrderNotFoundError()
    return order


def _restock(order: Order) -> None:
    for item in order.items:
        if item.product is not None:
            item.product.stock += item.quantity


def update_status(order: Order, new_status: str) -> Order:
    if new_status not in ORDER_STATUSES:
        raise ValidationError("უცნობი სტატუსი.")
    if new_status == order.status:
        return order
    if new_status not in STATUS_TRANSITIONS.get(order.status, set()):
        raise ValidationError(f"სტატუსის შეცვლა „{order.status_label}“-დან შეუძლებელია.")
    with transaction():
        if new_status == "cancelled":
            _restock(order)
            if order.payment_status == "paid":
                order.payment_status = "refunded"
        if new_status in {"paid", "delivered"} and order.payment_status == "unpaid":
            order.payment_status = "paid"
        order.status = new_status
    return order


def cancel_by_customer(user: User, order: Order) -> Order:
    if order.user_id != user.id:
        raise OrderNotFoundError()
    if not order.can_be_cancelled_by_customer:
        raise ValidationError("ამ ეტაპზე შეკვეთის გაუქმება შეუძლებელია.")
    return update_status(order, "cancelled")


def list_orders(status: str | None = None, query: str | None = None) -> list[Order]:
    stmt = select(Order).options(selectinload(Order.items)).order_by(Order.created_at.desc())
    if status in ORDER_STATUSES:
        stmt = stmt.where(Order.status == status)
    if query:
        like = f"%{query.strip()}%"
        stmt = stmt.where(Order.order_number.ilike(like) | Order.email.ilike(like) | Order.full_name.ilike(like))
    return list(db.session.scalars(stmt))


def dashboard_stats(days: int = 14) -> dict:
    orders = list(db.session.scalars(select(Order).order_by(Order.created_at.desc())))
    valid = [o for o in orders if o.status != "cancelled"]
    revenue = sum_decimals(o.total for o in valid)
    today = utcnow().date()
    day_list = [today - timedelta(days=i) for i in range(days - 1, -1, -1)]
    series = revenue_by_day(valid, day_list)
    peak = max((value for _d, value in series), default=0) or 1
    status_counts = {s: 0 for s in ORDER_STATUSES}
    for o in orders:
        status_counts[o.status] = status_counts.get(o.status, 0) + 1

    top_rows = db.session.execute(
        select(OrderItem.product_name, func.sum(OrderItem.quantity).label("qty"))
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.status != "cancelled")
        .group_by(OrderItem.product_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
    ).all()

    return {
        "revenue": revenue,
        "order_count": len(orders),
        "average_order": quantize_money(revenue / len(valid)) if valid else revenue,
        "user_count": db.session.scalar(select(func.count(User.id))),
        "product_count": db.session.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True))),
        "low_stock": list(db.session.scalars(
            select(Product).where(Product.is_active.is_(True), Product.stock <= 5).order_by(Product.stock)
        )),
        "recent_orders": orders[:6],
        "series": [(d, v, int(v / peak * 100)) for d, v in series],
        "status_counts": status_counts,
        "top_products": top_rows,
    }
