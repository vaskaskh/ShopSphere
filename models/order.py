from __future__ import annotations

from decimal import Decimal

from database.db import db
from models.base import BaseModel
from utils.helpers import cents_to_money

ORDER_STATUSES: tuple[str, ...] = ("pending", "paid", "processing", "shipped", "delivered", "cancelled")

STATUS_LABELS: dict[str, tuple[str, str]] = {
    "pending": ("მოლოდინში", "amber"),
    "paid": ("გადახდილი", "blue"),
    "processing": ("მუშავდება", "violet"),
    "shipped": ("გაგზავნილი", "indigo"),
    "delivered": ("მიწოდებული", "green"),
    "cancelled": ("გაუქმებული", "red"),
}

STATUS_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"paid", "processing", "cancelled"},
    "paid": {"processing", "shipped", "cancelled"},
    "processing": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}

PAYMENT_METHODS: dict[str, str] = {
    "card": "ბარათით გადახდა (სიმულაცია)",
    "cash": "გადახდა კურიერთან",
    "nisia": "ნისიად — ჩამიწერე რვეულში",
}

PAYMENT_STATUSES: dict[str, str] = {
    "unpaid": "გადაუხდელი",
    "paid": "გადახდილი",
    "refunded": "დაბრუნებული",
}


class Order(BaseModel):
    __tablename__ = "orders"
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending','paid','processing','shipped','delivered','cancelled')", name="ck_orders_status"
        ),
        db.CheckConstraint("subtotal_cents >= 0", name="ck_orders_subtotal"),
        db.CheckConstraint("discount_cents >= 0", name="ck_orders_discount"),
        db.CheckConstraint("shipping_cents >= 0", name="ck_orders_shipping"),
        db.CheckConstraint("total_cents >= 0", name="ck_orders_total"),
        db.Index("ix_orders_user_created", "user_id", "created_at"),
    )

    order_number = db.Column(db.String(32), nullable=False, unique=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)

    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), nullable=False)
    phone = db.Column(db.String(32), nullable=False)
    city = db.Column(db.String(80), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    note = db.Column(db.String(500), nullable=False, default="")

    payment_method = db.Column(db.String(20), nullable=False, default="card")
    payment_status = db.Column(db.String(20), nullable=False, default="unpaid")
    payment_reference = db.Column(db.String(64))

    subtotal_cents = db.Column(db.Integer, nullable=False, default=0)
    savings_cents = db.Column(db.Integer, nullable=False, default=0)
    discount_cents = db.Column(db.Integer, nullable=False, default=0)
    shipping_cents = db.Column(db.Integer, nullable=False, default=0)
    total_cents = db.Column(db.Integer, nullable=False, default=0)
    discount_code = db.Column(db.String(32))

    user = db.relationship("User", back_populates="orders")
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan", order_by="OrderItem.id")

    subtotal = property(lambda self: cents_to_money(self.subtotal_cents))
    savings = property(lambda self: cents_to_money(self.savings_cents))
    discount = property(lambda self: cents_to_money(self.discount_cents))
    shipping = property(lambda self: cents_to_money(self.shipping_cents))
    total = property(lambda self: cents_to_money(self.total_cents))

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, (self.status, "gray"))[0]

    @property
    def status_color(self) -> str:
        return STATUS_LABELS.get(self.status, (self.status, "gray"))[1]

    @property
    def payment_method_label(self) -> str:
        return PAYMENT_METHODS.get(self.payment_method, self.payment_method)

    @property
    def payment_status_label(self) -> str:
        return PAYMENT_STATUSES.get(self.payment_status, self.payment_status)

    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)

    @property
    def allowed_transitions(self) -> list[str]:
        return [s for s in ORDER_STATUSES if s in STATUS_TRANSITIONS.get(self.status, set())]

    @property
    def can_be_cancelled_by_customer(self) -> bool:
        return self.status in {"pending", "paid"}

    @property
    def progress_steps(self) -> list[tuple[str, str, bool]]:
        flow = ("pending", "paid", "processing", "shipped", "delivered")
        if self.status == "cancelled":
            return [("pending", STATUS_LABELS["pending"][0], True), ("cancelled", STATUS_LABELS["cancelled"][0], True)]
        reached = flow.index(self.status) if self.status in flow else 0
        return [(key, STATUS_LABELS[key][0], i <= reached) for i, key in enumerate(flow)]

    def to_dict(self) -> dict:
        return {
            "order_number": self.order_number,
            "user_id": self.user_id,
            "status": self.status,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "city": self.city,
            "address": self.address,
            "note": self.note,
            "payment_method": self.payment_method,
            "payment_status": self.payment_status,
            "subtotal": self.subtotal,
            "savings": self.savings,
            "discount": self.discount,
            "discount_code": self.discount_code,
            "shipping": self.shipping,
            "total": self.total,
            "created_at": self.created_at,
            "items": [item.to_dict() for item in self.items],
        }


class OrderItem(BaseModel):
    __tablename__ = "order_items"
    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),
        db.CheckConstraint("unit_price_cents >= 0", name="ck_order_items_price"),
    )

    order_id = db.Column(db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="SET NULL"), index=True)
    product_name = db.Column(db.String(160), nullable=False)
    product_image = db.Column(db.String(500), nullable=False, default="")
    unit_price_cents = db.Column(db.Integer, nullable=False)
    original_price_cents = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product", back_populates="order_items")

    @property
    def unit_price(self) -> Decimal:
        return cents_to_money(self.unit_price_cents)

    @property
    def original_price(self) -> Decimal:
        return cents_to_money(self.original_price_cents)

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "unit_price": self.unit_price,
            "original_price": self.original_price,
            "quantity": self.quantity,
            "line_total": self.line_total,
        }
