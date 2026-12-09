from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from database.db import db, transaction
from models.order import OrderItem
from models.product import Category, Product
from utils.exceptions import ProductNotFoundError, ValidationError
from utils.functional_utils import SORT_OPTIONS, filter_products, sort_products
from utils.helpers import parse_int, to_decimal
from utils.validators import validate_image_url, validate_product


@dataclass
class CatalogFilters:
    query: str = ""
    category_slugs: set[str] = field(default_factory=set)
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    in_stock: bool = False
    on_sale: bool = False
    sort: str = "newest"
    page: int = 1

    @classmethod
    def from_args(cls, args) -> "CatalogFilters":
        def price(name):
            raw = (args.get(name) or "").strip()
            if not raw:
                return None
            try:
                value = to_decimal(raw)
                return value if value >= 0 else None
            except ValidationError:
                return None

        sort = args.get("sort", "newest")
        return cls(
            query=(args.get("q") or "").strip()[:100],
            category_slugs=set(filter(None, args.getlist("category"))),
            min_price=price("min_price"),
            max_price=price("max_price"),
            in_stock=args.get("in_stock") == "1",
            on_sale=args.get("on_sale") == "1",
            sort=sort if sort in SORT_OPTIONS else "newest",
            page=parse_int(args.get("page"), 1, minimum=1) or 1,
        )

    @property
    def is_filtered(self) -> bool:
        return bool(self.query or self.category_slugs or self.min_price is not None
                    or self.max_price is not None or self.in_stock or self.on_sale)


def _active_products_query():
    return (
        select(Product)
        .where(Product.is_active.is_(True))
        .options(selectinload(Product.category))
    )


def all_active_products() -> list[Product]:
    return list(db.session.scalars(_active_products_query()))


def get_product(product_id: int, *, include_inactive: bool = False) -> Product:
    product = db.session.get(Product, product_id)
    if product is None or (not product.is_active and not include_inactive):
        raise ProductNotFoundError()
    return product


def list_categories() -> list[Category]:
    return list(db.session.scalars(select(Category).order_by(Category.sort_order, Category.name)))


def get_category_by_slug(slug: str) -> Category | None:
    return db.session.scalar(select(Category).where(Category.slug == slug))


def category_counts() -> dict[int, int]:
    rows = db.session.execute(
        select(Product.category_id, func.count(Product.id))
        .where(Product.is_active.is_(True))
        .group_by(Product.category_id)
    )
    return {category_id: count for category_id, count in rows}


def search_catalog(filters: CatalogFilters, per_page: int = 12) -> dict:
    categories = list_categories()
    slug_to_id = {c.slug: c.id for c in categories}
    category_ids = {slug_to_id[s] for s in filters.category_slugs if s in slug_to_id}

    products = filter_products(
        all_active_products(),
        query=filters.query or None,
        category_ids=category_ids or None,
        min_price=filters.min_price,
        max_price=filters.max_price,
        in_stock_only=filters.in_stock,
        on_sale_only=filters.on_sale,
    )
    products = sort_products(products, filters.sort)

    total = len(products)
    pages = max(1, -(-total // per_page))
    page = min(filters.page, pages)
    start = (page - 1) * per_page
    return {
        "products": products[start:start + per_page],
        "total": total,
        "page": page,
        "pages": pages,
        "categories": categories,
        "counts": category_counts(),
    }


def featured_products(limit: int = 8) -> list[Product]:
    products = [p for p in all_active_products() if p.is_featured]
    return sort_products(products, "newest")[:limit]


def new_arrivals(limit: int = 8) -> list[Product]:
    return sort_products(all_active_products(), "newest")[:limit]


def discounted_products(limit: int = 8) -> list[Product]:
    return sort_products(filter_products(all_active_products(), on_sale_only=True), "discount")[:limit]


def related_products(product: Product, limit: int = 4) -> list[Product]:
    same = [p for p in all_active_products() if p.category_id == product.category_id and p.id != product.id]
    return sort_products(same, "newest")[:limit]


def _ensure_category(category_id: int) -> Category:
    category = db.session.get(Category, category_id)
    if category is None:
        raise ValidationError("არჩეული კატეგორია არ არსებობს.")
    return category


def create_product(data: dict) -> Product:
    cleaned = validate_product(data)
    _ensure_category(cleaned["category_id"])
    product = Product(
        name=cleaned["name"],
        brand=cleaned["brand"],
        description=cleaned["description"],
        sale_percent=cleaned["sale_percent"],
        stock=cleaned["stock"],
        image_url=cleaned["image_url"],
        is_featured=cleaned["is_featured"],
        is_active=cleaned["is_active"],
        category_id=cleaned["category_id"],
    )
    product.price = cleaned["price"]
    with transaction():
        db.session.add(product)
    return product


def update_product(product: Product, data: dict) -> Product:
    cleaned = validate_product(data)
    _ensure_category(cleaned["category_id"])
    with transaction():
        for key in ("name", "brand", "description", "sale_percent", "stock", "image_url",
                    "is_featured", "is_active", "category_id"):
            setattr(product, key, cleaned[key])
        product.price = cleaned["price"]
    return product


def delete_product(product: Product) -> str:
    has_orders = db.session.scalar(select(func.count(OrderItem.id)).where(OrderItem.product_id == product.id))
    with transaction():
        if has_orders:
            product.is_active = False
            return "hidden"
        db.session.delete(product)
        return "deleted"


def bulk_adjust_prices(product_ids: list[int], percent: int) -> int:
    from utils.functional_utils import apply_percentage

    if not -90 <= percent <= 300 or percent == 0:
        raise ValidationError("პროცენტი უნდა იყოს -90-დან 300-მდე (0-ის გარდა).")
    products = list(db.session.scalars(select(Product).where(Product.id.in_(product_ids))))
    if not products:
        raise ValidationError("აირჩიეთ მინიმუმ ერთი პროდუქტი.")
    new_prices = apply_percentage([p.price for p in products], percent)
    with transaction():
        for product, price in zip(products, new_prices):
            product.price = max(price, Decimal("0.01"))
    return len(products)


def slugify(text: str) -> str:
    table = dict(zip(
        "აბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ",
        ["a", "b", "g", "d", "e", "v", "z", "t", "i", "k", "l", "m", "n", "o", "p", "zh", "r", "s", "t", "u",
         "p", "k", "gh", "q", "sh", "ch", "ts", "dz", "ts", "ch", "kh", "j", "h"],
    ))
    latin = "".join(table.get(ch, ch) for ch in text.lower())
    return re.sub(r"[^a-z0-9]+", "-", latin).strip("-")[:80] or "category"


def save_category(data: dict, category: Category | None = None) -> Category:
    name = " ".join((data.get("name") or "").split())
    if len(name) < 2 or len(name) > 80:
        raise ValidationError("კატეგორიის სახელი უნდა იყოს 2–80 სიმბოლო.")
    slug = slugify(data.get("slug") or name)
    image_url = validate_image_url(data.get("image_url"))

    duplicate = db.session.scalar(
        select(Category).where((Category.name == name) | (Category.slug == slug))
    )
    if duplicate is not None and (category is None or duplicate.id != category.id):
        raise ValidationError("ასეთი სახელის ან ბმულის კატეგორია უკვე არსებობს.")

    with transaction():
        if category is None:
            category = Category()
            db.session.add(category)
        category.name = name
        category.slug = slug
        category.description = (data.get("description") or "").strip()[:255]
        category.image_url = image_url
        category.sort_order = parse_int(data.get("sort_order"), 0) or 0
    return category


def delete_category(category: Category) -> None:
    if category.products:
        raise ValidationError("კატეგორიას აქვს პროდუქტები — ჯერ გადაიტანეთ ან წაშალეთ ისინი.")
    with transaction():
        db.session.delete(category)
