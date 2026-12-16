from __future__ import annotations

from decimal import Decimal

from database.db import db
from models.base import BaseModel
from models.discount import NoDiscount, PercentageDiscount
from utils.helpers import cents_to_money, quantize_money, to_decimal

LOW_STOCK_THRESHOLD = 5


class Category(BaseModel):
    __tablename__ = "categories"

    name = db.Column(db.String(80), nullable=False, unique=True)
    slug = db.Column(db.String(80), nullable=False, unique=True, index=True)
    description = db.Column(db.String(255), nullable=False, default="")
    image_url = db.Column(db.String(500), nullable=False, default="")
    sort_order = db.Column(db.Integer, nullable=False, default=0)

    products = db.relationship("Product", back_populates="category", lazy="select")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "image_url": self.image_url,
            "sort_order": self.sort_order,
        }


class Product(BaseModel):
    __tablename__ = "products"
    __table_args__ = (
        db.CheckConstraint("price_cents > 0", name="ck_products_price_positive"),
        db.CheckConstraint("stock >= 0", name="ck_products_stock_non_negative"),
        db.CheckConstraint("sale_percent >= 0 AND sale_percent <= 90", name="ck_products_sale_range"),
        db.Index("ix_products_category_active", "category_id", "is_active"),
    )

    name = db.Column(db.String(160), nullable=False, index=True)
    brand = db.Column(db.String(80), nullable=False, default="")
    description = db.Column(db.Text, nullable=False, default="")
    price_cents = db.Column(db.Integer, nullable=False)
    sale_percent = db.Column(db.Integer, nullable=False, default=0)
    stock = db.Column(db.Integer, nullable=False, default=0)
    image_url = db.Column(db.String(500), nullable=False, default="")
    is_featured = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False)

    category = db.relationship("Category", back_populates="products")
    cart_items = db.relationship("CartItem", back_populates="product", cascade="all, delete-orphan")
    order_items = db.relationship("OrderItem", back_populates="product", passive_deletes=True)

    @property
    def price(self) -> Decimal:
        return cents_to_money(self.price_cents)

    @price.setter
    def price(self, amount) -> None:
        amount = quantize_money(to_decimal(amount))
        self.price_cents = int(amount * 100)

    @property
    def discount_strategy(self):
        return PercentageDiscount(self.sale_percent) if self.sale_percent else NoDiscount()

    @property
    def final_price(self) -> Decimal:
        return self.discount_strategy.apply(self.price)

    @property
    def savings(self) -> Decimal:
        return self.price - self.final_price

    @property
    def is_on_sale(self) -> bool:
        return self.sale_percent > 0

    @property
    def in_stock(self) -> bool:
        return self.stock > 0

    @property
    def is_low_stock(self) -> bool:
        return 0 < self.stock <= LOW_STOCK_THRESHOLD

    @property
    def stock_label(self) -> str:
        if self.stock <= 0:
            return "ამოწურულია"
        if self.is_low_stock:
            return f"დარჩა მხოლოდ {self.stock} ცალი"
        return "მარაგშია"

    def has_stock(self, quantity: int) -> bool:
        return self.is_active and self.stock >= quantity

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "brand": self.brand,
            "description": self.description,
            "price": self.price,
            "sale_percent": self.sale_percent,
            "final_price": self.final_price,
            "stock": self.stock,
            "image_url": self.image_url,
            "is_featured": self.is_featured,
            "is_active": self.is_active,
            "category_id": self.category_id,
            "category": self.category.slug if self.category else None,
            "created_at": self.created_at,
        }
