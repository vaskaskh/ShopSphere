from datetime import timedelta
from decimal import Decimal

from database.db import db
from models import Order
from services import nisia_service
from tests.conftest import CHECKOUT_FORM
from utils.helpers import utcnow


def nisia_checkout(client, product, quantity=1):
    client.post("/cart/add", data={"product_id": product.id, "quantity": quantity})
    return client.post("/checkout", data={**CHECKOUT_FORM, "payment_method": "nisia"})


def test_nisia_order_is_written_to_notebook(logged_in, sample_data):
    response = nisia_checkout(logged_in, sample_data["shirt"])
    assert response.status_code == 302
    order = db.session.scalar(db.select(Order))
    assert order.payment_method == "nisia"
    assert order.status == "pending" and order.payment_status == "unpaid"
    assert nisia_service.current_debt(sample_data["customer"]) == Decimal("57.00")

    page = logged_in.get("/nisia").get_data(as_text=True)
    assert order.order_number in page and "57.00 ₾" in page and "გასტუმრება" in page


def test_nisia_over_limit_is_rejected_and_stock_kept(logged_in, sample_data):
    phone = sample_data["phone"]
    response = nisia_checkout(logged_in, phone)
    assert response.status_code == 400
    assert "ჯერ ძველი ვალი გადაიხადე" in response.get_data(as_text=True)
    assert db.session.scalar(db.select(db.func.count(Order.id))) == 0
    db.session.refresh(phone)
    assert phone.stock == 5


def test_nisia_limit_counts_previous_debt(logged_in, sample_data):
    nisia_checkout(logged_in, sample_data["shirt"], quantity=3)
    assert nisia_service.current_debt(sample_data["customer"]) == Decimal("150.00")
    response = nisia_checkout(logged_in, sample_data["shirt"], quantity=1)
    assert response.status_code == 400
    assert "50.00 ₾" in response.get_data(as_text=True)
    assert db.session.scalar(db.select(db.func.count(Order.id))) == 1


def test_overdue_debt_blocks_new_nisia(logged_in, sample_data):
    nisia_checkout(logged_in, sample_data["shirt"])
    order = db.session.scalar(db.select(Order))
    order.created_at = utcnow() - timedelta(days=31)
    db.session.commit()
    assert nisia_service.is_overdue(order)

    response = nisia_checkout(logged_in, sample_data["shirt"])
    assert response.status_code == 400
    assert "30 დღეზე მეტია გელოდები" in response.get_data(as_text=True)
    assert "ვადა გავიდა!" in logged_in.get("/nisia").get_data(as_text=True)


def test_settle_one_entry_marks_order_paid(logged_in, sample_data):
    nisia_checkout(logged_in, sample_data["shirt"])
    order = db.session.scalar(db.select(Order))
    response = logged_in.post("/nisia/settle", data={"order_number": order.order_number}, follow_redirects=True)
    assert "ხაზი გადაუსვა" in response.get_data(as_text=True)
    db.session.refresh(order)
    assert order.payment_status == "paid" and order.status == "paid"
    assert order.payment_reference.startswith("NIS-")
    assert nisia_service.current_debt(sample_data["customer"]) == Decimal("0.00")


def test_settle_rejects_foreign_or_missing_entries(logged_in, sample_data):
    response = logged_in.post("/nisia/settle", data={"order_number": "SS-NOPE"}, follow_redirects=True)
    assert "ასეთი ჩანაწერი რვეულში არ არის" in response.get_data(as_text=True)
    response = logged_in.post("/nisia/settle", follow_redirects=True)
    assert "გადასახდელი არაფერი გიწერია" in response.get_data(as_text=True)


def test_cancelled_nisia_order_is_not_debt(logged_in, sample_data):
    nisia_checkout(logged_in, sample_data["shirt"])
    order = db.session.scalar(db.select(Order))
    logged_in.post(f"/orders/{order.order_number}/cancel")
    assert nisia_service.current_debt(sample_data["customer"]) == Decimal("0.00")
    assert "წაშლილია" in logged_in.get("/nisia").get_data(as_text=True)


def test_seller_mood_follows_debt():
    assert "სუფთაა" in nisia_service.seller_comment(Decimal("0"))
    assert "გენდობი" in nisia_service.seller_comment(Decimal("120"))
    assert "ხელფასის" in nisia_service.seller_comment(Decimal("185"))
    assert "ნაღდი ფული" in nisia_service.seller_comment(Decimal("200"))


def test_nisia_page_requires_login(client, sample_data):
    response = client.get("/nisia")
    assert response.status_code == 302 and "/login" in response.headers["Location"]
