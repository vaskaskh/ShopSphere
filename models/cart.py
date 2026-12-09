from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from database.db import db
from models.base import BaseModel
from utils.exceptions import InsufficientStockError, ValidationError
from utils.functional_utils import count_items
from utils.helpers import calculate_total


class Cart(BaseModel):
    __tablename__ = "carts"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)

    user = db.relationship("User", back_populates="cart")
    items = db.relationship(
        "CartItem", back_populates="cart", cascade="all, delete-orphan", order_by="CartItem.id"
    )

    def find_item(self, product_id: int):
        return next((item for item in self.items if item.product_id == product_id), None)

    def add_product(self, product, quantity: int = 1) -> "CartItem":
        if quantity < 1:
            raise ValidationError("რაოდენობა უნდა იყოს მინიმუმ 1.")
        item = self.find_item(product.id)
        new_quantity = (item.quantity if item else 0) + quantity
        if not product.has_stock(new_quantity):
            raise InsufficientStockError(product.name, product.stock)
        if item is None:
            item = CartItem(product=product, quantity=quantity)
            self.items.append(item)
        else:
            item.quantity = new_quantity
        return item

    def set_quantity(self, product, quantity: int) -> None:
        item = self.find_item(product.id)
        if item is None:
            return
        if quantity <= 0:
            self.items.remove(item)
            return
        if not product.has_stock(quantity):
            raise InsufficientStockError(product.name, product.stock)
        item.quantity = quantity

    def remove_product(self, product_id: int) -> None:
        item = self.find_item(product_id)
        if item is not None:
            self.items.remove(item)

    def clear(self) -> None:
        self.items.clear()

    @property
    def subtotal(self) -> Decimal:
        return calculate_total(self.items)

    @property
    def item_count(self) -> int:
        return count_items(self.items)

    def to_dict(self) -> dict:
        return {"id": self.id, "user_id": self.user_id, "items": [i.to_dict() for i in self.items]}


class CartItem(BaseModel):
    __tablename__ = "cart_items"
    __table_args__ = (
        db.UniqueConstraint("cart_id", "product_id", name="uq_cart_items_cart_product"),
        db.CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive"),
    )

    cart_id = db.Column(db.Integer, db.ForeignKey("carts.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False, default=1)

    cart = db.relationship("Cart", back_populates="items")
    product = db.relationship("Product", back_populates="cart_items")

    @property
    def unit_price(self) -> Decimal:
        return self.product.final_price

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity

    def to_dict(self) -> dict:
        return {"product_id": self.product_id, "quantity": self.quantity}


@dataclass
class CartLine:

    product: object
    quantity: int

    @property
    def product_id(self) -> int:
        return self.product.id

    @property
    def unit_price(self) -> Decimal:
        return self.product.final_price

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity
