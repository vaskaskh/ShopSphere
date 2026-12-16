import io
import json
import os
from decimal import Decimal

import pytest

from app import create_app
from database.db import db
from models import Order, Product
from services import backup_service
from utils.exceptions import JsonFileError, ValidationError
from utils.functional_utils import apply_percentage, count_items, sum_decimals
from utils.helpers import calculate_total, format_price, generate_order_number, to_decimal
from utils.json_handler import read_json, write_json
from utils.validators import validate_email, validate_phone


def test_404_page_is_georgian(client, sample_data):
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert "გვერდი ვერ მოიძებნა" in response.get_data(as_text=True)


def test_csrf_protection_blocks_forged_post(sample_data, app):
    app.config["CSRF_ENABLED"] = True
    client = app.test_client()
    response = client.post("/login", data={"email": "user@test.ge", "password": "User12345"})
    assert response.status_code == 400
    assert "ტოკენი" in response.get_data(as_text=True)

    client.get("/login")
    with client.session_transaction() as sess:
        token = sess["_csrf_token"]
    response = client.post("/login", data={"email": "user@test.ge", "password": "User12345", "csrf_token": token})
    assert response.status_code == 302


def test_unexpected_errors_show_safe_message(app, client, sample_data, monkeypatch):
    from services import product_service

    def boom(*_args, **_kwargs):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(product_service, "search_catalog", boom)
    app.config["PROPAGATE_EXCEPTIONS"] = False
    response = client.get("/products")
    assert response.status_code == 500
    body = response.get_data(as_text=True)
    assert "secret internal detail" not in body and "სერვერის შეცდომა" in body


def test_missing_database_url_raises(monkeypatch):
    from config import Config

    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", None)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app("development")


def test_security_headers(client, sample_data):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"


def test_write_and_read_json_roundtrip(tmp_path):
    path = tmp_path / "data.json"
    write_json(str(path), {"price": Decimal("19.90"), "name": "მაისური", "tags": {"b", "a"}})
    data = read_json(str(path))
    assert data == {"price": "19.90", "name": "მაისური", "tags": ["a", "b"]}


def test_read_json_errors(tmp_path):
    with pytest.raises(JsonFileError, match="ვერ მოიძებნა"):
        read_json(str(tmp_path / "missing.json"))
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    with pytest.raises(JsonFileError, match="JSON"):
        read_json(str(broken))


def test_export_and_import_products(app, sample_data):
    path = backup_service.export_products()
    assert os.path.isfile(path)
    payload = read_json(path)
    assert payload["count"] == 4

    payload["items"][0]["stock"] = 99
    payload["items"].append({"name": "იმპორტირებული", "price": "15", "stock": 2, "category": "clothing"})
    payload["items"].append({"name": "", "price": "-1"})
    result = backup_service.import_products(payload)
    assert result["created"] == 1 and result["updated"] == 4 and len(result["skipped"]) == 1
    assert db.session.scalar(db.select(Product).where(Product.name == "იმპორტირებული")) is not None


def test_full_backup_excludes_password_hashes(app, sample_data):
    path = backup_service.full_backup()
    raw = open(path, encoding="utf-8").read()
    assert "password" not in raw
    data = json.loads(raw)
    assert {"categories", "products", "discounts", "users", "orders"} <= data.keys()


def test_admin_backup_endpoints(admin_client, sample_data, app):
    response = admin_client.post("/admin/backups/export/orders", follow_redirects=True)
    assert "ფაილი შეიქმნა" in response.get_data(as_text=True)
    name = backup_service.list_exports()[0]["name"]
    download = admin_client.get(f"/admin/backups/download/{name}")
    assert download.status_code == 200 and download.mimetype == "application/json"
    assert admin_client.get("/admin/backups/download/..%2F..%2Fapp.py").status_code == 404

    upload = {"file": (io.BytesIO(b"{broken"), "bad.json")}
    response = admin_client.post("/admin/backups/import", data=upload, content_type="multipart/form-data", follow_redirects=True)
    assert "JSON" in response.get_data(as_text=True)


def test_export_orders_to_json_helper(app, sample_data, tmp_path):
    from utils.helpers import export_orders_to_json

    uid = sample_data["customer"].id
    db.session.add(Order(order_number="SS-X", user_id=uid, full_name="ა", email="a@b.ge", phone="1", city="თ", address="ქ",
                         total_cents=1234))
    db.session.commit()
    count = export_orders_to_json(db.session.scalars(db.select(Order)), str(tmp_path / "orders.json"))
    assert count == 1
    assert read_json(str(tmp_path / "orders.json"))["items"][0]["total"] == "12.34"


def test_calculate_total_with_tuples_and_objects():
    assert calculate_total([(Decimal("10.50"), 2), (Decimal("4.25"), 4)]) == Decimal("38.00")
    assert calculate_total([]) == Decimal("0.00")


def test_functional_helpers():
    assert sum_decimals([Decimal("1.10"), Decimal("2.20")]) == Decimal("3.30")
    assert apply_percentage([Decimal("100"), Decimal("50")], -10) == [Decimal("90.00"), Decimal("45.00")]
    assert apply_percentage([Decimal("10")], -100) == [Decimal("0.00")]

    class Line:
        def __init__(self, q):
            self.quantity = q
    assert count_items([Line(2), Line(3)]) == 5


def test_validators_and_formatting():
    assert validate_email("  Nino@Mail.GE ") == "nino@mail.ge"
    assert validate_phone("+995 555-12-34-56") == "+995 555 12 34 56"
    with pytest.raises(ValidationError):
        validate_phone("12345")
    assert format_price(Decimal("1250.5")) == "1 250.50 ₾"
    with pytest.raises(ValidationError):
        to_decimal("abc")
    with pytest.raises(ValidationError):
        to_decimal("NaN")


def test_generate_order_number_is_unique():
    numbers = {generate_order_number() for _ in range(200)}
    assert len(numbers) == 200
    assert all(n.startswith("SS-") and len(n) == 18 for n in numbers)


def test_database_url_normalization():
    from config import normalize_database_url

    assert normalize_database_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert normalize_database_url("postgresql://u:p@h/db?sslmode=require").startswith("postgresql+psycopg://")
    assert normalize_database_url(None) is None
