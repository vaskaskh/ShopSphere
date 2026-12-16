from __future__ import annotations

import re
from decimal import Decimal

from utils.exceptions import ValidationError
from utils.helpers import parse_bool, quantize_money, to_decimal

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^(\+?995)?5\d{8}$")
CODE_RE = re.compile(r"^[A-Z0-9_-]{3,32}$")

DISCOUNT_TYPES: tuple[str, ...] = ("percentage", "fixed")


def validate_email(email: str) -> str:
    email = (email or "").strip().lower()
    if not email:
        raise ValidationError("ელ-ფოსტა სავალდებულოა.")
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise ValidationError("ელ-ფოსტის ფორმატი არასწორია.")
    return email


def validate_password(password: str, confirm: str | None = None) -> str:
    password = password or ""
    errors: list[str] = []
    if len(password) < 8:
        errors.append("პაროლი უნდა შეიცავდეს მინიმუმ 8 სიმბოლოს.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        errors.append("პაროლი უნდა შეიცავდეს ასოებსაც და ციფრებსაც.")
    if confirm is not None and password != confirm:
        errors.append("პაროლები არ ემთხვევა.")
    if errors:
        raise ValidationError(errors[0], errors=errors)
    return password


def validate_name(name: str, field: str = "სახელი", max_length: int = 120) -> str:
    name = " ".join((name or "").split())
    if len(name) < 2:
        raise ValidationError(f"{field} უნდა შეიცავდეს მინიმუმ 2 სიმბოლოს.")
    if len(name) > max_length:
        raise ValidationError(f"{field} ძალიან გრძელია.")
    return name


def validate_phone(phone: str) -> str:
    cleaned = re.sub(r"[\s\-()]", "", phone or "")
    if not PHONE_RE.match(cleaned):
        raise ValidationError("ტელეფონის ნომერი უნდა იყოს ფორმატით 5XX XXX XXX.")
    digits = cleaned[-9:]
    return f"+995 {digits[:3]} {digits[3:5]} {digits[5:7]} {digits[7:]}"


def validate_quantity(value, maximum: int = 99) -> int:
    try:
        qty = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError("რაოდენობა უნდა იყოს მთელი რიცხვი.") from exc
    if qty < 1 or qty > maximum:
        raise ValidationError(f"რაოდენობა უნდა იყოს 1-დან {maximum}-მდე.")
    return qty


def validate_image_url(url) -> str:
    url = str(url or "").strip()[:500]
    if url and not url.startswith(("https://", "/static/")):
        raise ValidationError("სურათის ბმული უნდა იწყებოდეს https:// ან /static/-ით.")
    return url


def validate_product(data: dict) -> dict:
    errors: list[str] = []
    cleaned: dict = {}

    name = " ".join(str(data.get("name", "")).split())
    if len(name) < 2 or len(name) > 160:
        errors.append("პროდუქტის სახელი უნდა იყოს 2–160 სიმბოლო.")
    cleaned["name"] = name

    cleaned["description"] = str(data.get("description", "")).strip()[:4000]
    cleaned["brand"] = " ".join(str(data.get("brand", "")).split())[:80]

    try:
        price = quantize_money(to_decimal(data.get("price", ""), "ფასი"))
        if price <= 0:
            errors.append("ფასი უნდა იყოს დადებითი.")
        elif price > Decimal("100000"):
            errors.append("ფასი არ უნდა აღემატებოდეს 100 000 ₾-ს.")
        cleaned["price"] = price
    except ValidationError:
        errors.append("ფასი უნდა იყოს რიცხვი (მაგ. 129.90).")

    try:
        stock = int(data.get("stock", 0))
        if stock < 0:
            errors.append("მარაგი უარყოფითი ვერ იქნება.")
        cleaned["stock"] = stock
    except (TypeError, ValueError):
        errors.append("მარაგი უნდა იყოს მთელი რიცხვი.")

    try:
        sale = int(data.get("sale_percent", 0) or 0)
        if not 0 <= sale <= 90:
            errors.append("ფასდაკლება უნდა იყოს 0–90%.")
        cleaned["sale_percent"] = sale
    except (TypeError, ValueError):
        errors.append("ფასდაკლება უნდა იყოს მთელი რიცხვი.")

    try:
        cleaned["category_id"] = int(data.get("category_id"))
    except (TypeError, ValueError):
        errors.append("აირჩიეთ კატეგორია.")

    try:
        cleaned["image_url"] = validate_image_url(data.get("image_url"))
    except ValidationError as exc:
        errors.append(exc.message)

    cleaned["is_featured"] = parse_bool(data.get("is_featured", False))
    cleaned["is_active"] = parse_bool(data.get("is_active", True))

    if errors:
        raise ValidationError(errors[0], errors=errors)
    return cleaned


def validate_discount_code(code: str) -> str:
    code = (code or "").strip().upper()
    if not CODE_RE.match(code):
        raise ValidationError("კოდი უნდა შედგებოდეს 3–32 ლათინური ასოსგან/ციფრისგან.")
    return code
