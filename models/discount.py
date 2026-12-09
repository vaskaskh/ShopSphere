from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal

from database.db import db
from models.base import BaseModel
from utils.exceptions import InvalidDiscountError, ValidationError
from utils.helpers import ZERO, as_utc, cents_to_money, format_price, quantize_money, to_decimal, utcnow


class DiscountStrategy(ABC):

    @abstractmethod
    def calculate(self, amount: Decimal) -> Decimal:
        pass

    @abstractmethod
    def describe(self) -> str:
        pass

    def apply(self, amount: Decimal) -> Decimal:
        amount = to_decimal(amount)
        return max(quantize_money(amount - self.calculate(amount)), ZERO)

    def __repr__(self) -> str:
        return f"<{type(self).__name__}: {self.describe()}>"


class PercentageDiscount(DiscountStrategy):
    def __init__(self, percent):
        percent = to_decimal(percent, "პროცენტი")
        if percent <= 0 or percent > 100:
            raise ValidationError("პროცენტული ფასდაკლება უნდა იყოს 0-დან 100-მდე.")
        self._percent = percent

    @property
    def percent(self) -> Decimal:
        return self._percent

    def calculate(self, amount: Decimal) -> Decimal:
        amount = to_decimal(amount)
        if amount <= 0:
            return ZERO
        return min(quantize_money(amount * self._percent / Decimal(100)), quantize_money(amount))

    def describe(self) -> str:
        return f"-{self._percent.normalize():f}%"


class FixedAmountDiscount(DiscountStrategy):
    def __init__(self, amount):
        amount = to_decimal(amount, "თანხა")
        if amount <= 0:
            raise ValidationError("ფიქსირებული ფასდაკლება უნდა იყოს დადებითი.")
        self._amount = quantize_money(amount)

    @property
    def amount(self) -> Decimal:
        return self._amount

    def calculate(self, amount: Decimal) -> Decimal:
        amount = to_decimal(amount)
        if amount <= 0:
            return ZERO
        return min(self._amount, quantize_money(amount))

    def describe(self) -> str:
        return f"-{format_price(self._amount)}"


class NoDiscount(DiscountStrategy):

    def calculate(self, amount: Decimal) -> Decimal:
        return ZERO

    def describe(self) -> str:
        return "ფასდაკლების გარეშე"


STRATEGIES: dict[str, type[DiscountStrategy]] = {
    "percentage": PercentageDiscount,
    "fixed": FixedAmountDiscount,
}


def build_strategy(discount_type: str, value) -> DiscountStrategy:
    try:
        strategy_cls = STRATEGIES[discount_type]
    except KeyError as exc:
        raise ValidationError("ფასდაკლების უცნობი ტიპი.") from exc
    return strategy_cls(value)


class Discount(BaseModel):

    __tablename__ = "discounts"
    __table_args__ = (
        db.CheckConstraint("discount_type IN ('percentage', 'fixed')", name="ck_discounts_type"),
        db.CheckConstraint("value_hundredths > 0", name="ck_discounts_value_positive"),
        db.CheckConstraint("min_order_cents >= 0", name="ck_discounts_min_order"),
        db.CheckConstraint("times_used >= 0", name="ck_discounts_times_used"),
    )

    code = db.Column(db.String(32), nullable=False, unique=True, index=True)
    description = db.Column(db.String(255), nullable=False, default="")
    discount_type = db.Column(db.String(20), nullable=False)
    value_hundredths = db.Column(db.Integer, nullable=False)
    min_order_cents = db.Column(db.Integer, nullable=False, default=0)
    starts_at = db.Column(db.DateTime(timezone=True))
    expires_at = db.Column(db.DateTime(timezone=True), index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    usage_limit = db.Column(db.Integer)
    times_used = db.Column(db.Integer, nullable=False, default=0)

    @property
    def value(self) -> Decimal:
        return cents_to_money(self.value_hundredths)

    @value.setter
    def value(self, amount) -> None:
        self.value_hundredths = int(quantize_money(to_decimal(amount)) * 100)

    @property
    def min_order(self) -> Decimal:
        return cents_to_money(self.min_order_cents)

    @min_order.setter
    def min_order(self, amount) -> None:
        self.min_order_cents = int(quantize_money(to_decimal(amount)) * 100)

    def strategy(self) -> DiscountStrategy:
        return build_strategy(self.discount_type, self.value)

    @property
    def label(self) -> str:
        return self.strategy().describe()

    @property
    def is_expired(self) -> bool:
        return self.expires_at is not None and as_utc(self.expires_at) < utcnow()

    @property
    def status_label(self) -> str:
        if not self.is_active:
            return "გამორთული"
        if self.is_expired:
            return "ვადაგასული"
        if self.starts_at is not None and as_utc(self.starts_at) > utcnow():
            return "დაგეგმილი"
        if self.usage_limit is not None and self.times_used >= self.usage_limit:
            return "ამოწურული"
        return "აქტიური"

    def validate_for(self, subtotal: Decimal, now: datetime | None = None) -> None:
        now = now or utcnow()
        if not self.is_active:
            raise InvalidDiscountError("ეს კუპონი გამორთულია.")
        if self.starts_at is not None and as_utc(self.starts_at) > now:
            raise InvalidDiscountError("კუპონი ჯერ არ არის აქტიური.")
        if self.expires_at is not None and as_utc(self.expires_at) < now:
            raise InvalidDiscountError("კუპონს ვადა გაუვიდა.")
        if self.usage_limit is not None and self.times_used >= self.usage_limit:
            raise InvalidDiscountError("კუპონის გამოყენების ლიმიტი ამოწურულია.")
        if to_decimal(subtotal) < self.min_order:
            raise InvalidDiscountError(
                f"კუპონი მოქმედებს მინიმუმ {format_price(self.min_order)}-ის შეკვეთაზე."
            )

    def calculate(self, subtotal: Decimal) -> Decimal:
        from utils.helpers import calculate_discount

        return calculate_discount(subtotal, self.discount_type, self.value)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "code": self.code,
            "description": self.description,
            "discount_type": self.discount_type,
            "value": self.value,
            "min_order": self.min_order,
            "starts_at": self.starts_at,
            "expires_at": self.expires_at,
            "is_active": self.is_active,
            "usage_limit": self.usage_limit,
            "times_used": self.times_used,
        }
