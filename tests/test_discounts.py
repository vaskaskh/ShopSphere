from datetime import timedelta
from decimal import Decimal

import pytest

from database.db import db
from models import DiscountStrategy, FixedAmountDiscount, NoDiscount, PercentageDiscount
from services import discount_service
from utils.exceptions import InvalidDiscountError, ValidationError
from utils.helpers import calculate_discount, utcnow


def test_percentage_discount_example_from_spec():
    assert PercentageDiscount(20).apply(Decimal("200")) == Decimal("160.00")


def test_coupon_example_from_spec():
    assert calculate_discount(Decimal("500"), "percentage", 10) == Decimal("50.00")
    assert PercentageDiscount(10).apply(Decimal("500")) == Decimal("450.00")


def test_fixed_discount_never_goes_negative():
    strategy = FixedAmountDiscount(Decimal("50"))
    assert strategy.calculate(Decimal("30")) == Decimal("30.00")
    assert strategy.apply(Decimal("30")) == Decimal("0.00")


def test_polymorphism_same_interface():
    strategies: list[DiscountStrategy] = [PercentageDiscount(25), FixedAmountDiscount(40), NoDiscount()]
    results = [s.apply(Decimal("200")) for s in strategies]
    assert results == [Decimal("150.00"), Decimal("160.00"), Decimal("200.00")]
    assert all(isinstance(s.describe(), str) for s in strategies)


def test_abstract_class_cannot_be_instantiated():
    with pytest.raises(TypeError):
        DiscountStrategy()


@pytest.mark.parametrize("bad", [0, -5, 101])
def test_invalid_percentage_rejected(bad):
    with pytest.raises(ValidationError):
        PercentageDiscount(bad)


def test_decimal_precision_no_float_errors():
    assert PercentageDiscount(15).calculate(Decimal("19.99")) == Decimal("3.00")
    assert calculate_discount(Decimal("33.33"), "percentage", Decimal("33.3")) == Decimal("11.10")


def test_discount_model_validation(app, sample_data):
    save10 = discount_service.find_discount("save10")
    assert save10.calculate(Decimal("500")) == Decimal("50.00")
    with pytest.raises(InvalidDiscountError, match="მინიმუმ"):
        save10.validate_for(Decimal("99.99"))
    with pytest.raises(InvalidDiscountError, match="ვადა"):
        discount_service.get_valid_discount("OLD50", Decimal("500"))
    with pytest.raises(InvalidDiscountError, match="არ არსებობს"):
        discount_service.get_valid_discount("NOPE", Decimal("500"))
    save10.is_active = False
    db.session.commit()
    with pytest.raises(InvalidDiscountError, match="გამორთულია"):
        save10.validate_for(Decimal("500"))


def test_usage_limit_and_future_start(app, sample_data):
    d = discount_service.find_discount("MINUS20")
    d.usage_limit, d.times_used = 1, 1
    db.session.commit()
    with pytest.raises(InvalidDiscountError, match="ლიმიტი"):
        d.validate_for(Decimal("100"))
    d.usage_limit, d.starts_at = None, utcnow() + timedelta(days=2)
    db.session.commit()
    with pytest.raises(InvalidDiscountError, match="ჯერ არ არის"):
        d.validate_for(Decimal("100"))


def test_apply_coupon_through_cart(client, sample_data):
    client.post("/cart/add", data={"product_id": sample_data["phone"].id, "quantity": 1})
    response = client.post("/cart/coupon", data={"code": "save10"}, follow_redirects=True)
    html = response.get_data(as_text=True)
    assert "გააქტიურდა" in html
    assert "−100.00 ₾" in html and "900.00 ₾" in html

    response = client.post("/cart/coupon/remove", follow_redirects=True)
    assert "1 000.00 ₾" in response.get_data(as_text=True)


def test_invalid_coupon_message(client, sample_data):
    client.post("/cart/add", data={"product_id": sample_data["shirt"].id, "quantity": 1})
    html = client.post("/cart/coupon", data={"code": "SAVE10"}, follow_redirects=True).get_data(as_text=True)
    assert "მინიმუმ" in html
    with client.session_transaction() as sess:
        assert "coupon" not in sess


def test_admin_discount_crud(admin_client, sample_data):
    response = admin_client.post("/admin/discounts/new", data={
        "code": "winter15", "discount_type": "percentage", "value": "15", "min_order": "50",
        "description": "ზამთარი", "is_active": "1",
    })
    assert response.status_code == 302
    d = discount_service.find_discount("WINTER15")
    assert d is not None and d.value == Decimal("15.00")

    response = admin_client.post("/admin/discounts/new", data={"code": "BAD", "discount_type": "percentage", "value": "150"})
    assert response.status_code == 400

    admin_client.post(f"/admin/discounts/{d.id}/toggle")
    db.session.refresh(d)
    assert d.is_active is False
    admin_client.post(f"/admin/discounts/{d.id}/delete")
    assert discount_service.find_discount("WINTER15") is None
