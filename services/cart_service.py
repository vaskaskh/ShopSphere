from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from flask import current_app, g, session
from sqlalchemy import select

from database.db import db, transaction
from models.cart import Cart, CartLine
from models.discount import Discount
from models.product import Product
from services.discount_service import find_discount
from utils.exceptions import InsufficientStockError, InvalidDiscountError, ProductNotFoundError
from utils.functional_utils import cart_savings, count_items, unique_category_names
from utils.helpers import ZERO, calculate_total, quantize_money, to_decimal
from utils.validators import validate_quantity

MAX_QTY = 99


@dataclass
class CartSummary:
    lines: list = field(default_factory=list)
    subtotal: Decimal = ZERO
    original_subtotal: Decimal = ZERO
    product_savings: Decimal = ZERO
    coupon: Discount | None = None
    coupon_discount: Decimal = ZERO
    coupon_error: str | None = None
    shipping: Decimal = ZERO
    free_shipping_threshold: Decimal = ZERO
    total: Decimal = ZERO
    item_count: int = 0
    categories: set = field(default_factory=set)

    @property
    def total_savings(self) -> Decimal:
        return self.product_savings + self.coupon_discount

    @property
    def is_empty(self) -> bool:
        return not self.lines

    @property
    def amount_to_free_shipping(self) -> Decimal:
        return max(self.free_shipping_threshold - self.subtotal, ZERO)

    @property
    def free_shipping_progress(self) -> int:
        if self.free_shipping_threshold <= 0:
            return 100
        return min(100, int(self.subtotal / self.free_shipping_threshold * 100))


def _user_cart(create: bool = False) -> Cart | None:
    user = g.get("user")
    if user is None:
        return None
    cart = user.cart
    if cart is None and create:
        cart = Cart(user_id=user.id)
        db.session.add(cart)
        user.cart = cart
    return cart


def _session_cart() -> dict:
    raw = session.get("cart") or {}
    return {str(k): int(v) for k, v in raw.items() if str(k).isdigit() and int(v) > 0}


def _save_session_cart(cart: dict) -> None:
    session["cart"] = cart
    session.modified = True


def _load_product(product_id) -> Product:
    try:
        product = db.session.get(Product, int(product_id))
    except (TypeError, ValueError) as exc:
        raise ProductNotFoundError() from exc
    if product is None or not product.is_active:
        raise ProductNotFoundError()
    return product


def get_lines() -> list:
    cart = _user_cart()
    if g.get("user") is not None:
        return [item for item in (cart.items if cart else []) if item.product.is_active]

    data = _session_cart()
    if not data:
        return []
    ids = [int(pid) for pid in data]
    products = {p.id: p for p in db.session.scalars(select(Product).where(Product.id.in_(ids)))}
    return [CartLine(products[int(pid)], qty) for pid, qty in data.items()
            if int(pid) in products and products[int(pid)].is_active]


def item_count() -> int:
    if g.get("user") is not None:
        cart = _user_cart()
        return cart.item_count if cart else 0
    return sum(_session_cart().values())


def add_item(product_id, quantity=1) -> Product:
    product = _load_product(product_id)
    quantity = validate_quantity(quantity, MAX_QTY)

    if g.get("user") is not None:
        with transaction():
            _user_cart(create=True).add_product(product, quantity)
        return product

    data = _session_cart()
    new_qty = data.get(str(product.id), 0) + quantity
    if new_qty > MAX_QTY:
        raise InsufficientStockError(message=f"ერთი პროდუქტის მაქსიმალური რაოდენობაა {MAX_QTY}.")
    if not product.has_stock(new_qty):
        raise InsufficientStockError(product.name, product.stock)
    data[str(product.id)] = new_qty
    _save_session_cart(data)
    return product


def update_item(product_id, quantity) -> None:
    product = _load_product(product_id)
    quantity = 0 if str(quantity).strip() == "0" else validate_quantity(quantity, MAX_QTY)

    if g.get("user") is not None:
        cart = _user_cart()
        if cart is not None:
            with transaction():
                cart.set_quantity(product, quantity)
        return

    data = _session_cart()
    if str(product.id) not in data:
        return
    if quantity == 0:
        data.pop(str(product.id))
    else:
        if not product.has_stock(quantity):
            raise InsufficientStockError(product.name, product.stock)
        data[str(product.id)] = quantity
    _save_session_cart(data)


def remove_item(product_id) -> None:
    try:
        pid = int(product_id)
    except (TypeError, ValueError) as exc:
        raise ProductNotFoundError() from exc
    if g.get("user") is not None:
        cart = _user_cart()
        if cart is not None:
            with transaction():
                cart.remove_product(pid)
        return
    data = _session_cart()
    data.pop(str(pid), None)
    _save_session_cart(data)


def clear_cart() -> None:
    if g.get("user") is not None:
        cart = _user_cart()
        if cart is not None:
            with transaction():
                cart.clear()
    session.pop("cart", None)
    session.pop("coupon", None)


def merge_session_cart(user) -> int:
    data = _session_cart()
    if not data:
        return 0
    merged = 0
    with transaction():
        cart = user.cart
        if cart is None:
            cart = Cart(user_id=user.id)
            db.session.add(cart)
            user.cart = cart
        for pid, qty in data.items():
            product = db.session.get(Product, int(pid))
            if product is None or not product.is_active or product.stock <= 0:
                continue
            existing = cart.find_item(product.id)
            allowed = min(product.stock, MAX_QTY) - (existing.quantity if existing else 0)
            if allowed > 0:
                cart.add_product(product, min(qty, allowed))
                merged += 1
    session.pop("cart", None)
    return merged


def shipping_for(subtotal: Decimal) -> Decimal:
    threshold = to_decimal(current_app.config["FREE_SHIPPING_THRESHOLD"])
    fee = to_decimal(current_app.config["SHIPPING_FEE"])
    if subtotal <= 0 or subtotal >= threshold:
        return ZERO
    return quantize_money(fee)


def build_summary(lines: list | None = None, coupon_code: str | None = None) -> CartSummary:
    lines = get_lines() if lines is None else lines
    coupon_code = session.get("coupon") if coupon_code is None else coupon_code

    subtotal = calculate_total(lines)
    product_savings = cart_savings(lines)
    summary = CartSummary(
        lines=lines,
        subtotal=subtotal,
        original_subtotal=subtotal + product_savings,
        product_savings=product_savings,
        item_count=count_items(lines),
        categories=unique_category_names(lines),
        free_shipping_threshold=to_decimal(current_app.config["FREE_SHIPPING_THRESHOLD"]),
    )

    if coupon_code and lines:
        discount = find_discount(coupon_code)
        try:
            if discount is None:
                raise InvalidDiscountError("ასეთი კუპონი არ არსებობს.")
            discount.validate_for(subtotal)
            summary.coupon = discount
            summary.coupon_discount = discount.calculate(subtotal)
        except InvalidDiscountError as exc:
            summary.coupon_error = exc.message

    summary.shipping = shipping_for(subtotal)
    summary.total = max(quantize_money(subtotal - summary.coupon_discount + summary.shipping), ZERO)
    return summary
