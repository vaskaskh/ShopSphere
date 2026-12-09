from __future__ import annotations

from werkzeug.security import check_password_hash, generate_password_hash

from database.db import db
from models.base import BaseModel

ROLES: tuple[str, ...] = ("customer", "admin")


class User(BaseModel):
    __tablename__ = "users"
    __table_args__ = (db.CheckConstraint(f"role IN {ROLES}", name="ck_users_role"),)

    email = db.Column(db.String(254), nullable=False, unique=True, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(32))
    address = db.Column(db.String(255))
    city = db.Column(db.String(80))
    _password_hash = db.Column("password_hash", db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    orders = db.relationship("Order", back_populates="user", order_by="Order.created_at.desc()", lazy="select")
    cart = db.relationship("Cart", back_populates="user", uselist=False, cascade="all, delete-orphan")

    @property
    def password(self):
        raise AttributeError("პაროლის წაკითხვა შეუძლებელია — ინახება მხოლოდ ჰეში.")

    @password.setter
    def password(self, raw_password: str) -> None:
        self._password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return bool(self._password_hash) and check_password_hash(self._password_hash, raw_password or "")

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def first_name(self) -> str:
        return (self.full_name or "").split(" ")[0]

    @property
    def initials(self) -> str:
        parts = (self.full_name or "?").split()
        return "".join(p[0] for p in parts[:2]).upper()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "phone": self.phone,
            "address": self.address,
            "city": self.city,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at,
        }
