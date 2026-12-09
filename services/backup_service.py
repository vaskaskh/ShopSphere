from __future__ import annotations

import os

from flask import current_app
from sqlalchemy import select

from database.db import db, transaction
from models.discount import Discount
from models.order import Order
from models.product import Category, Product
from models.user import User
from utils.exceptions import JsonFileError, ValidationError
from utils.helpers import export_orders_to_json, utcnow
from utils.json_handler import write_json
from utils.validators import validate_product


def _export_path(prefix: str) -> str:
    stamp = utcnow().strftime("%Y%m%d-%H%M%S")
    return os.path.join(current_app.config["EXPORT_DIR"], f"{prefix}-{stamp}.json")


def export_orders() -> str:
    path = _export_path("orders")
    export_orders_to_json(db.session.scalars(select(Order).order_by(Order.id)), path)
    return path


def export_products() -> str:
    path = _export_path("products")
    products = [p.to_dict() for p in db.session.scalars(select(Product).order_by(Product.id))]
    write_json(path, {"type": "products", "exported_at": utcnow(), "count": len(products), "items": products})
    return path


def full_backup() -> str:
    path = _export_path("backup")
    data = {
        "type": "full_backup",
        "exported_at": utcnow(),
        "categories": [c.to_dict() for c in db.session.scalars(select(Category))],
        "products": [p.to_dict() for p in db.session.scalars(select(Product))],
        "discounts": [d.to_dict() for d in db.session.scalars(select(Discount))],
        "users": [u.to_dict() for u in db.session.scalars(select(User))],
        "orders": [o.to_dict() for o in db.session.scalars(select(Order))],
    }
    write_json(path, data)
    return path


def list_exports() -> list[dict]:
    directory = current_app.config["EXPORT_DIR"]
    if not os.path.isdir(directory):
        return []
    files = [f for f in os.listdir(directory) if f.endswith(".json") and not f.startswith(".")]
    return sorted(
        ({"name": f, "size": os.path.getsize(os.path.join(directory, f))} for f in files),
        key=lambda item: item["name"],
        reverse=True,
    )


def resolve_export(name: str) -> str:
    directory = os.path.abspath(current_app.config["EXPORT_DIR"])
    path = os.path.abspath(os.path.join(directory, name))
    if os.path.dirname(path) != directory or not name.endswith(".json") or not os.path.isfile(path):
        raise JsonFileError("ფაილი ვერ მოიძებნა.")
    return path


def import_products(payload) -> dict:
    items = payload.get("items") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        raise JsonFileError("JSON უნდა შეიცავდეს პროდუქტების სიას (items).")

    categories = {c.slug: c.id for c in db.session.scalars(select(Category))}
    result = {"created": 0, "updated": 0, "skipped": []}
    with transaction():
        for index, raw in enumerate(items, start=1):
            if not isinstance(raw, dict):
                result["skipped"].append(f"#{index}: არასწორი ჩანაწერი")
                continue
            data = dict(raw)
            if "category" in data and data.get("category") in categories:
                data["category_id"] = categories[data["category"]]
            try:
                cleaned = validate_product(data)
                if cleaned["category_id"] not in categories.values():
                    raise ValidationError("კატეგორია არ არსებობს")
            except ValidationError as exc:
                result["skipped"].append(f"#{index} ({data.get('name', '—')}): {exc.message}")
                continue
            product = db.session.scalar(select(Product).where(Product.name == cleaned["name"]))
            if product is None:
                product = Product()
                db.session.add(product)
                result["created"] += 1
            else:
                result["updated"] += 1
            for key in ("name", "brand", "description", "sale_percent", "stock", "image_url",
                        "is_featured", "is_active", "category_id"):
                setattr(product, key, cleaned[key])
            product.price = cleaned["price"]
    return result

