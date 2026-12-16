from decimal import Decimal

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from database.db import db, transaction
from database.seed import seed
from models import Cart, CartItem, Category, Discount, Order, Product, User
from utils.exceptions import DatabaseError, ValidationError

EXPECTED_TABLES = {"users", "products", "categories", "carts", "cart_items", "orders", "order_items", "discounts"}


def test_all_required_tables_exist(app):
    tables = set(inspect(db.engine).get_table_names())
    assert EXPECTED_TABLES <= tables


def test_foreign_keys_and_indexes(app):
    insp = inspect(db.engine)
    product_fks = {fk["referred_table"] for fk in insp.get_foreign_keys("products")}
    assert product_fks == {"categories"}
    order_item_fks = {fk["referred_table"] for fk in insp.get_foreign_keys("order_items")}
    assert order_item_fks == {"orders", "products"}
    index_names = {ix["name"] for ix in insp.get_indexes("products")}
    assert "ix_products_category_active" in index_names
    unique_cols = {tuple(u["column_names"]) for u in insp.get_unique_constraints("cart_items")}
    assert ("cart_id", "product_id") in unique_cols


def test_unique_email_constraint(app, sample_data):
    dup = User(email="user@test.ge", full_name="Dup", role="customer")
    dup.password = "Secret123"
    db.session.add(dup)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_check_constraint_negative_stock(app, sample_data):
    shirt = sample_data["shirt"]
    shirt.stock = -1
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_transaction_rolls_back_and_wraps_errors(app, sample_data):
    with pytest.raises(DatabaseError):
        with transaction():
            db.session.add(Category(name="ტანსაცმელი", slug="dup-name"))
    assert db.session.scalar(db.select(db.func.count(Category.id))) == 2

    with pytest.raises(ValidationError):
        with transaction():
            db.session.add(Category(name="დროებითი", slug="temp"))
            raise ValidationError("ბიზნეს შეცდომა")
    assert db.session.scalar(db.select(Category).where(Category.slug == "temp")) is None


def test_relationships(app, sample_data):
    customer, shirt = sample_data["customer"], sample_data["shirt"]
    cart = Cart(user=customer)
    db.session.add(cart)
    cart.add_product(shirt, 2)
    db.session.commit()
    assert customer.cart is cart
    assert cart.items[0].product is shirt
    assert shirt in shirt.category.products
    db.session.delete(customer)
    db.session.commit()
    assert db.session.scalar(db.select(db.func.count(CartItem.id))) == 0


def test_money_stored_as_integer_cents(app, sample_data):
    p = sample_data["jacket"]
    assert p.price_cents == 20000
    p.price = Decimal("19.995")
    assert p.price_cents == 2000 and p.price == Decimal("20.00")


def test_seed_is_idempotent(app):
    message = seed()
    assert "პროდუქტები +25" in message
    assert db.session.scalar(db.select(db.func.count(Product.id))) == 25
    assert db.session.scalar(db.select(db.func.count(Category.id))) == 6
    assert db.session.scalar(db.select(db.func.count(Discount.id))) >= 3
    assert db.session.scalar(db.select(User).where(User.role == "admin")) is not None
    seed()
    assert db.session.scalar(db.select(db.func.count(Product.id))) == 25
    assert "გამოტოვებულია" in seed(only_if_empty=True)


def test_order_number_unique(app, sample_data):
    uid = sample_data["customer"].id
    base = dict(user_id=uid, full_name="ა", email="a@b.ge", phone="1", city="თ", address="ქ")
    db.session.add_all([Order(order_number="SS-1", **base), Order(order_number="SS-1", **base)])
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
