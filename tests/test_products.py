from decimal import Decimal

import pytest

from services import product_service
from utils.exceptions import ProductNotFoundError, ValidationError
from utils.functional_utils import filter_products, sort_products
from utils.validators import validate_product


def test_homepage_renders_sections(client, sample_data):
    html = client.get("/").get_data(as_text=True)
    assert "გამორჩეული პროდუქტები" in html
    assert "ქურთუკი" in html
    assert "ფასდაკლებული პროდუქტები" in html


def test_catalog_lists_active_products(client, sample_data):
    html = client.get("/products").get_data(as_text=True)
    assert "ნაპოვნია 4 პროდუქტი" in html
    assert "მაისური" in html


def test_catalog_search_category_and_price_filters(client, sample_data):
    assert "ნაპოვნია 1 პროდუქტი" in client.get("/products?q=სმარტ").get_data(as_text=True)
    assert "ნაპოვნია 2 პროდუქტი" in client.get("/products?category=clothing").get_data(as_text=True)
    html = client.get("/products?min_price=100&max_price=500").get_data(as_text=True)
    assert "ნაპოვნია 1 პროდუქტი" in html and "ქურთუკი" in html
    assert "ნაპოვნია 3 პროდუქტი" in client.get("/products?in_stock=1").get_data(as_text=True)
    assert "ნაპოვნია 1 პროდუქტი" in client.get("/products?on_sale=1").get_data(as_text=True)


def test_catalog_handles_garbage_params(client, sample_data):
    response = client.get("/products?min_price=abc&page=-5&sort=drop_table")
    assert response.status_code == 200


def test_product_detail_and_404(client, sample_data):
    html = client.get(f"/product/{sample_data['jacket'].id}").get_data(as_text=True)
    assert "160.00 ₾" in html and "200.00 ₾" in html
    assert client.get("/product/99999").status_code == 404


def test_product_final_price_uses_percentage_strategy(app, sample_data):
    jacket = sample_data["jacket"]
    assert jacket.price == Decimal("200.00")
    assert jacket.final_price == Decimal("160.00")
    assert jacket.savings == Decimal("40.00")
    assert sample_data["shirt"].final_price == Decimal("50.00")


def test_get_product_raises_for_missing(app, sample_data):
    with pytest.raises(ProductNotFoundError):
        product_service.get_product(424242)


def test_filter_and_sort_functional(app, sample_data):
    products = product_service.all_active_products()
    cheap = filter_products(products, max_price=Decimal("100"))
    assert {p.name for p in cheap} == {"მაისური", "ამოწურული ნათურა"}
    ordered = sort_products(products, "price_asc")
    prices = [p.final_price for p in ordered]
    assert prices == sorted(prices)
    assert sort_products(products, "price_desc")[0].name == "სმარტფონი"


def test_validate_product_rules():
    good = validate_product({"name": "ჩანთა", "price": "99.90", "stock": "5", "category_id": "1", "sale_percent": "10"})
    assert good["price"] == Decimal("99.90")
    with pytest.raises(ValidationError) as exc:
        validate_product({"name": "x", "price": "-5", "stock": "-1", "category_id": "", "sale_percent": "95"})
    assert len(exc.value.errors) >= 4
    with pytest.raises(ValidationError):
        validate_product({"name": "ჩანთა", "price": "abc", "stock": "1", "category_id": "1"})
    with pytest.raises(ValidationError):
        validate_product({"name": "ჩანთა", "price": "10", "stock": "1", "category_id": "1", "image_url": "javascript:alert(1)"})


def test_info_pages_and_newsletter(client, sample_data):
    for page in ("about", "delivery", "returns", "privacy"):
        assert client.get(f"/info/{page}").status_code == 200
    assert client.get("/info/unknown").status_code == 404
    response = client.post("/newsletter", data={"email": "fan@test.ge"})
    assert response.status_code == 302
    response = client.post("/newsletter", data={"email": "fan@test.ge"}, follow_redirects=True)
    assert "უკვე გამოწერილია" in response.get_data(as_text=True)


def test_category_redirect(client, sample_data):
    response = client.get("/category/clothing")
    assert response.status_code == 302 and "category=clothing" in response.headers["Location"]
    assert client.get("/category/nope").status_code == 404
