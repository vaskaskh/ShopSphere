from decimal import Decimal

from database.db import db
from models import Discount, Order, Product
from tests.conftest import CHECKOUT_FORM


def checkout(client, **overrides):
    return client.post("/checkout", data={**CHECKOUT_FORM, **overrides})


def test_checkout_requires_login(client, sample_data):
    response = client.get("/checkout")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_checkout_with_empty_cart_redirects(logged_in):
    response = logged_in.get("/checkout")
    assert response.status_code == 302 and "/cart" in response.headers["Location"]


def test_full_order_flow_with_coupon(logged_in, sample_data):
    shirt, jacket = sample_data["shirt"], sample_data["jacket"]
    logged_in.post("/cart/add", data={"product_id": shirt.id, "quantity": 2})
    logged_in.post("/cart/add", data={"product_id": jacket.id, "quantity": 1})
    logged_in.post("/cart/coupon", data={"code": "SAVE10"})

    response = checkout(logged_in)
    assert response.status_code == 302
    order = db.session.scalar(db.select(Order))
    assert order.order_number.startswith("SS-")
    assert order.subtotal == Decimal("260.00")
    assert order.savings == Decimal("40.00")
    assert order.discount == Decimal("26.00")
    assert order.shipping == Decimal("0.00")
    assert order.total == Decimal("234.00")
    assert order.status == "paid" and order.payment_status == "paid"
    assert order.discount_code == "SAVE10"
    assert len(order.items) == 2

    db.session.refresh(shirt)
    db.session.refresh(jacket)
    assert shirt.stock == 8 and jacket.stock == 2
    assert db.session.scalar(db.select(Discount).where(Discount.code == "SAVE10")).times_used == 1
    assert sample_data["customer"].cart.item_count == 0

    success = logged_in.get(response.headers["Location"]).get_data(as_text=True)
    assert order.order_number in success
    assert order.order_number in logged_in.get("/orders").get_data(as_text=True)
    assert "234.00 ₾" in logged_in.get(f"/orders/{order.order_number}").get_data(as_text=True)


def test_cash_payment_is_pending(logged_in, sample_data):
    logged_in.post("/cart/add", data={"product_id": sample_data["shirt"].id, "quantity": 1})
    checkout(logged_in, payment_method="cash")
    order = db.session.scalar(db.select(Order))
    assert order.status == "pending" and order.payment_status == "unpaid"
    assert order.shipping == Decimal("7.00") and order.total == Decimal("57.00")


def test_checkout_validation_errors(logged_in, sample_data):
    logged_in.post("/cart/add", data={"product_id": sample_data["shirt"].id, "quantity": 1})
    response = checkout(logged_in, phone="123", email="bad")
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert "ტელეფონის ნომერი" in html and "ელ-ფოსტის ფორმატი" in html
    assert db.session.scalar(db.select(db.func.count(Order.id))) == 0


def test_insufficient_stock_rolls_back(logged_in, sample_data):
    jacket = sample_data["jacket"]
    logged_in.post("/cart/add", data={"product_id": jacket.id, "quantity": 3})
    jacket.stock = 1
    db.session.commit()
    response = checkout(logged_in)
    assert response.status_code == 302 and "/cart" in response.headers["Location"]
    assert db.session.scalar(db.select(db.func.count(Order.id))) == 0
    db.session.refresh(jacket)
    assert jacket.stock == 1


def test_customer_can_cancel_and_stock_restores(logged_in, sample_data):
    shirt = sample_data["shirt"]
    logged_in.post("/cart/add", data={"product_id": shirt.id, "quantity": 4})
    checkout(logged_in)
    order = db.session.scalar(db.select(Order))
    db.session.refresh(shirt)
    assert shirt.stock == 6
    logged_in.post(f"/orders/{order.order_number}/cancel")
    db.session.refresh(order)
    db.session.refresh(shirt)
    assert order.status == "cancelled" and order.payment_status == "refunded"
    assert shirt.stock == 10


def test_user_cannot_see_foreign_order(client, logged_in, sample_data):
    logged_in.post("/cart/add", data={"product_id": sample_data["shirt"].id, "quantity": 1})
    checkout(logged_in)
    order = db.session.scalar(db.select(Order))
    logged_in.post("/logout")
    client.post("/register", data={"full_name": "სხვა", "email": "other@test.ge", "password": "Other12345", "confirm": "Other12345"})
    assert client.get(f"/orders/{order.order_number}").status_code == 404


def test_admin_status_transitions(admin_client, sample_data):
    from services import order_service

    customer = sample_data["customer"]
    order = Order(order_number="SS-TEST-1", user_id=customer.id, status="paid", full_name="ნ", email="user@test.ge",
                  phone="+995 555 12 34 56", city="თბილისი", address="ქ.", payment_method="card", payment_status="paid",
                  subtotal_cents=5000, total_cents=5700, shipping_cents=700)
    db.session.add(order)
    db.session.commit()

    assert admin_client.post(f"/admin/orders/{order.id}", data={"status": "shipped"}).status_code == 302
    db.session.refresh(order)
    assert order.status == "shipped"
    admin_client.post(f"/admin/orders/{order.id}", data={"status": "pending"})
    db.session.refresh(order)
    assert order.status == "shipped"
    order_service.update_status(order, "delivered")
    assert order.status == "delivered" and order.allowed_transitions == []


def test_admin_pages_render(admin_client, sample_data):
    for url in ("/admin/", "/admin/products", "/admin/products/new", "/admin/categories", "/admin/discounts",
                "/admin/discounts/new", "/admin/orders", "/admin/orders?status=paid", "/admin/users", "/admin/backups",
                f"/admin/products/{sample_data['shirt'].id}/edit"):
        assert admin_client.get(url).status_code == 200, url


def test_admin_requires_admin_role(client, logged_in, sample_data):
    assert logged_in.get("/admin/").status_code == 403
    assert logged_in.post("/admin/discounts/new", data={}).status_code == 403
    logged_in.post("/logout")
    response = client.get("/admin/products")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_admin_product_crud_and_bulk_price(admin_client, sample_data):
    category_id = sample_data["shirt"].category_id
    response = admin_client.post("/admin/products/new", data={
        "name": "ახალი ჩანთა", "brand": "Atelier", "price": "120.50", "stock": "7", "sale_percent": "0",
        "category_id": category_id, "is_active": "1", "description": "ტესტი",
    })
    assert response.status_code == 302
    product = db.session.scalar(db.select(Product).where(Product.name == "ახალი ჩანთა"))
    assert product.price == Decimal("120.50")

    admin_client.post(f"/admin/products/{product.id}/edit", data={
        "name": "ახალი ჩანთა", "price": "100", "stock": "3", "sale_percent": "10", "category_id": category_id, "is_active": "1",
    })
    db.session.refresh(product)
    assert product.final_price == Decimal("90.00")

    admin_client.post("/admin/products/bulk-price", data={"product_ids": [product.id], "percent": "-10"})
    db.session.refresh(product)
    assert product.price == Decimal("90.00")

    admin_client.post(f"/admin/products/{product.id}/delete")
    assert db.session.get(Product, product.id) is None


def test_admin_category_and_user_management(admin_client, sample_data):
    admin_client.post("/admin/categories", data={"name": "სპორტი", "description": "სპორტული"})
    from models import Category
    category = db.session.scalar(db.select(Category).where(Category.name == "სპორტი"))
    assert category.slug == "sporti"
    admin_client.post(f"/admin/categories/{category.id}/delete")
    assert db.session.get(Category, category.id) is None

    admin_client.post(f"/admin/categories/{sample_data['shirt'].category_id}/delete")
    assert db.session.get(Category, sample_data["shirt"].category_id) is not None

    customer = sample_data["customer"]
    admin_client.post(f"/admin/users/{customer.id}/toggle-active")
    db.session.refresh(customer)
    assert customer.is_active is False
    admin_client.post(f"/admin/users/{customer.id}/toggle-role")
    db.session.refresh(customer)
    assert customer.role == "admin"
