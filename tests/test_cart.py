from decimal import Decimal

from database.db import db
from models import Cart, Product
from tests.conftest import login


def add(client, product, qty=1, json=False):
    headers = {"Accept": "application/json"} if json else {}
    return client.post("/cart/add", data={"product_id": product.id, "quantity": qty}, headers=headers)


def test_empty_cart_state(client, sample_data):
    html = client.get("/cart/").get_data(as_text=True)
    assert "თქვენი კალათა ცარიელია" in html


def test_guest_add_update_remove(client, sample_data):
    shirt, jacket = sample_data["shirt"], sample_data["jacket"]
    add(client, shirt, 2)
    add(client, jacket, 1)
    with client.session_transaction() as sess:
        assert sess["cart"] == {str(shirt.id): 2, str(jacket.id): 1}
    html = client.get("/cart/").get_data(as_text=True)
    assert "260.00 ₾" in html

    client.post("/cart/update", data={"product_id": shirt.id, "quantity": 3})
    with client.session_transaction() as sess:
        assert sess["cart"][str(shirt.id)] == 3
    client.post("/cart/update", data={"product_id": shirt.id, "quantity": 0})
    client.post("/cart/remove", data={"product_id": jacket.id})
    with client.session_transaction() as sess:
        assert sess["cart"] == {}


def test_ajax_add_returns_json_count(client, sample_data):
    response = add(client, sample_data["shirt"], 2, json=True)
    data = response.get_json()
    assert data["ok"] is True and data["count"] == 2
    assert client.get("/cart/count").get_json()["count"] == 2


def test_cannot_exceed_stock(client, sample_data):
    jacket = sample_data["jacket"]
    add(client, jacket, 3)
    response = add(client, jacket, 1, json=True)
    assert response.status_code == 409
    assert "მარაგში" in response.get_json()["message"]


def test_out_of_stock_and_missing_product(client, sample_data):
    lamp = db.session.scalar(db.select(Product).where(Product.stock == 0))
    assert add(client, lamp, 1, json=True).status_code == 409
    response = client.post("/cart/add", data={"product_id": 9999, "quantity": 1}, headers={"Accept": "application/json"})
    assert response.status_code == 404


def test_invalid_quantity(client, sample_data):
    response = add(client, sample_data["shirt"], "abc", json=True)
    assert response.status_code == 400
    response = add(client, sample_data["shirt"], 0, json=True)
    assert response.status_code == 400


def test_logged_in_cart_is_persisted_in_database(logged_in, sample_data):
    add(logged_in, sample_data["phone"], 2)
    cart = db.session.scalar(db.select(Cart).where(Cart.user_id == sample_data["customer"].id))
    assert cart is not None and cart.item_count == 2
    assert cart.subtotal == Decimal("2000.00")


def test_guest_cart_merges_on_login(client, sample_data):
    add(client, sample_data["shirt"], 2)
    login(client)
    cart = db.session.scalar(db.select(Cart).where(Cart.user_id == sample_data["customer"].id))
    assert cart.item_count == 2
    with client.session_transaction() as sess:
        assert "cart" not in sess


def test_summary_shipping_rules(client, sample_data):
    add(client, sample_data["shirt"], 1)
    html = client.get("/cart/").get_data(as_text=True)
    assert "57.00 ₾" in html
    add(client, sample_data["shirt"], 2)
    html = client.get("/cart/").get_data(as_text=True)
    assert "უფასო" in html and "150.00 ₾" in html


def test_clear_cart(client, sample_data):
    add(client, sample_data["shirt"], 1)
    client.post("/cart/clear")
    assert "ცარიელია" in client.get("/cart/").get_data(as_text=True)
