from __future__ import annotations

import os
import sys
from decimal import Decimal

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import create_app
from database.db import db
from models import Category, Discount, Product, User
from utils.helpers import utcnow


@pytest.fixture()
def app(tmp_path):
    os.environ["EXPORT_DIR"] = str(tmp_path / "exports")
    application = create_app("testing")
    application.config["EXPORT_DIR"] = str(tmp_path / "exports")
    with application.app_context():
        db.drop_all()
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def sample_data(app):
    from datetime import timedelta

    clothing = Category(name="ტანსაცმელი", slug="clothing", description="")
    tech = Category(name="ელექტრონიკა", slug="electronics", description="")
    db.session.add_all([clothing, tech])
    db.session.flush()

    def product(name, price, stock, category, sale=0, featured=False):
        p = Product(name=name, brand="Test", description=f"{name} აღწერა", stock=stock,
                    sale_percent=sale, category=category, is_featured=featured,
                    image_url="https://images.unsplash.com/photo-1?w=10")
        p.price = Decimal(price)
        db.session.add(p)
        return p

    shirt = product("მაისური", "50.00", 10, clothing)
    jacket = product("ქურთუკი", "200.00", 3, clothing, sale=20, featured=True)
    phone = product("სმარტფონი", "1000.00", 5, tech)
    product("ამოწურული ნათურა", "80.00", 0, tech)

    now = utcnow()
    save10 = Discount(code="SAVE10", description="10%", discount_type="percentage", is_active=True,
                      expires_at=now + timedelta(days=30))
    save10.value, save10.min_order = Decimal("10"), Decimal("100")
    fixed = Discount(code="MINUS20", description="20 ₾", discount_type="fixed", is_active=True)
    fixed.value, fixed.min_order = Decimal("20"), Decimal("0")
    expired = Discount(code="OLD50", description="old", discount_type="fixed", is_active=True,
                       expires_at=now - timedelta(days=1))
    expired.value, expired.min_order = Decimal("50"), Decimal("0")
    db.session.add_all([save10, fixed, expired])

    admin = User(email="admin@test.ge", full_name="ადმინ ტესტი", role="admin")
    admin.password = "Admin12345"
    customer = User(email="user@test.ge", full_name="ნინო ბერიძე", role="customer")
    customer.password = "User12345"
    db.session.add_all([admin, customer])
    db.session.commit()
    return {"shirt": shirt, "jacket": jacket, "phone": phone, "admin": admin, "customer": customer}


def login(client, email="user@test.ge", password="User12345"):
    return client.post("/login", data={"email": email, "password": password}, follow_redirects=False)


@pytest.fixture()
def logged_in(client, sample_data):
    login(client)
    return client


@pytest.fixture()
def admin_client(client, sample_data):
    login(client, "admin@test.ge", "Admin12345")
    return client


CHECKOUT_FORM = {
    "full_name": "ნინო ბერიძე",
    "email": "user@test.ge",
    "phone": "555 12 34 56",
    "city": "თბილისი",
    "address": "რუსთაველის გამზ. 12",
    "note": "",
    "payment_method": "card",
}
