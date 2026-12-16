from sqlalchemy import inspect, text

from config import CONFIGS, TestingConfig, engine_options_for
from database.db import db
from models import Order, User
from tests.conftest import CHECKOUT_FORM


def test_app_starts_and_database_responds(app, client):
    assert db.session.execute(text("SELECT 1")).scalar() == 1
    assert {bp for bp in app.blueprints} == {"shop", "auth", "cart", "orders", "admin"}
    assert client.get("/").status_code == 200


def test_database_connection_failure_shows_safe_error(monkeypatch):
    from app import create_app

    unreachable = "postgresql+psycopg://user:secret@127.0.0.1:1/shop"

    class BrokenDatabase(TestingConfig):
        SQLALCHEMY_DATABASE_URI = unreachable
        SQLALCHEMY_ENGINE_OPTIONS = {**engine_options_for(unreachable), "connect_args": {"connect_timeout": 2}}

    monkeypatch.setitem(CONFIGS, "broken", BrokenDatabase)
    response = create_app("broken").test_client().get("/products")
    html = response.get_data(as_text=True)
    assert response.status_code == 500
    assert "სერვერის შეცდომა" in html
    assert "secret" not in html and "Traceback" not in html


def test_register_with_empty_inputs(client, app):
    response = client.post("/register", data={"full_name": "", "email": "", "password": "", "confirm": ""})
    assert response.status_code == 400
    assert db.session.scalar(db.select(db.func.count(User.id))) == 0


def test_login_with_empty_inputs(client, sample_data):
    response = client.post("/login", data={"email": "", "password": ""})
    assert response.status_code == 401
    assert "ელ-ფოსტა ან პაროლი არასწორია" in response.get_data(as_text=True)


def test_customer_gets_georgian_403_on_admin(logged_in):
    response = logged_in.get("/admin/users")
    assert response.status_code == 403
    assert "წვდომა" in response.get_data(as_text=True)


def test_negative_quantity_is_rejected_on_add_and_update(client, sample_data):
    shirt = sample_data["shirt"]
    headers = {"Accept": "application/json"}
    assert client.post("/cart/add", data={"product_id": shirt.id, "quantity": -2}, headers=headers).status_code == 400
    client.post("/cart/add", data={"product_id": shirt.id, "quantity": 2})
    client.post("/cart/update", data={"product_id": shirt.id, "quantity": -5})
    client.post("/cart/update", data={"product_id": shirt.id, "quantity": "abc"})
    with client.session_transaction() as sess:
        assert sess["cart"] == {str(shirt.id): 2}


def test_zero_quantity_update_removes_line_for_logged_in_user(logged_in, sample_data):
    shirt = sample_data["shirt"]
    logged_in.post("/cart/add", data={"product_id": shirt.id, "quantity": 2})
    logged_in.post("/cart/update", data={"product_id": shirt.id, "quantity": 0})
    assert sample_data["customer"].cart.item_count == 0


def test_update_beyond_stock_is_rejected(logged_in, sample_data):
    jacket = sample_data["jacket"]
    logged_in.post("/cart/add", data={"product_id": jacket.id, "quantity": 1})
    logged_in.post("/cart/update", data={"product_id": jacket.id, "quantity": 50})
    assert sample_data["customer"].cart.item_count == 1


def test_update_nonexistent_product(client, sample_data):
    response = client.post("/cart/update", data={"product_id": 99999, "quantity": 1}, follow_redirects=True)
    assert "პროდუქტი ვერ მოიძებნა" in response.get_data(as_text=True)


def test_posting_checkout_with_empty_cart_creates_no_order(logged_in, sample_data):
    response = logged_in.post("/checkout", data=CHECKOUT_FORM)
    assert response.status_code == 302 and "/cart" in response.headers["Location"]
    assert db.session.scalar(db.select(db.func.count(Order.id))) == 0


def test_cancel_message_mentions_refund_only_when_paid(logged_in, sample_data):
    logged_in.post("/cart/add", data={"product_id": sample_data["shirt"].id, "quantity": 1})
    logged_in.post("/checkout", data={**CHECKOUT_FORM, "payment_method": "cash"})
    order = db.session.scalar(db.select(Order))
    html = logged_in.post(f"/orders/{order.order_number}/cancel", follow_redirects=True).get_data(as_text=True)
    assert "შეკვეთა გაუქმდა." in html and "თანხის დაბრუნება" not in html


def test_init_db_drop_requires_confirmation(app, sample_data):
    result = app.test_cli_runner().invoke(args=["init-db", "--drop"], input="n\n")
    assert result.exit_code != 0
    assert "users" in inspect(db.engine).get_table_names()
    assert db.session.scalar(db.select(db.func.count(User.id))) == 2


def test_init_db_drop_is_refused_in_production(app, monkeypatch):
    monkeypatch.setenv("FLASK_ENV_NAME", "production")
    result = app.test_cli_runner().invoke(args=["init-db", "--drop", "--yes"])
    assert result.exit_code != 0 and "აკრძალულია" in result.output
