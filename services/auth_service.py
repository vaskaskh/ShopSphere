from __future__ import annotations

from flask import session
from sqlalchemy import func, select

from database.db import db, transaction
from models.user import User
from utils.exceptions import AuthenticationError, ValidationError
from utils.validators import validate_email, validate_name, validate_password, validate_phone


def find_user_by_email(email: str) -> User | None:
    return db.session.scalar(select(User).where(func.lower(User.email) == email.lower()))


def register_user(full_name: str, email: str, password: str, confirm: str | None = None) -> User:
    full_name = validate_name(full_name, "სახელი და გვარი")
    email = validate_email(email)
    validate_password(password, confirm)
    if find_user_by_email(email) is not None:
        raise ValidationError("ამ ელ-ფოსტით მომხმარებელი უკვე რეგისტრირებულია.")

    user = User(full_name=full_name, email=email, role="customer")
    user.password = password
    with transaction():
        db.session.add(user)
    return user


def authenticate(email: str, password: str) -> User:
    try:
        email = validate_email(email)
    except ValidationError as exc:
        raise AuthenticationError() from exc
    user = find_user_by_email(email)
    if user is None or not user.check_password(password):
        raise AuthenticationError()
    if not user.is_active:
        raise AuthenticationError("ანგარიში დაბლოკილია. დაუკავშირდით მხარდაჭერას.")
    return user


def login_user(user: User) -> None:
    guest_cart = session.get("cart", {})
    coupon = session.get("coupon")
    session.clear()
    session.permanent = True
    session["user_id"] = user.id
    if guest_cart:
        session["cart"] = guest_cart
    if coupon:
        session["coupon"] = coupon


def logout_user() -> None:
    session.clear()


def update_profile(user: User, data: dict) -> User:
    full_name = validate_name(data.get("full_name", ""), "სახელი და გვარი")
    phone_raw = (data.get("phone") or "").strip()
    phone = validate_phone(phone_raw) if phone_raw else None
    city = " ".join((data.get("city") or "").split())[:80] or None
    address = " ".join((data.get("address") or "").split())[:255] or None
    with transaction():
        user.full_name = full_name
        user.phone = phone
        user.city = city
        user.address = address
    return user


def change_password(user: User, current: str, new: str, confirm: str) -> None:
    if not user.check_password(current):
        raise ValidationError("მიმდინარე პაროლი არასწორია.")
    validate_password(new, confirm)
    with transaction():
        user.password = new
