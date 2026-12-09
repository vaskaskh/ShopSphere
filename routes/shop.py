from __future__ import annotations

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from database.db import db, transaction
from models.newsletter import NewsletterSubscriber
from services import product_service
from utils.exceptions import DatabaseError, ProductNotFoundError, ValidationError
from utils.functional_utils import SORT_OPTIONS
from utils.security import is_safe_redirect
from utils.validators import validate_email

bp = Blueprint("shop", __name__)

INFO_PAGES: dict[str, dict] = {
    "about": {
        "title": "ჩვენ შესახებ",
        "lead": "ShopSphere არის თანამედროვე ონლაინ მაღაზია, სადაც ხარისხი, დიზაინი და მოხერხებულობა ერთ სივრცეშია.",
        "sections": [
            ("ჩვენი მისია", "ვთავაზობთ ფრთხილად შერჩეულ პროდუქტებს — ტანსაცმლიდან ელექტრონიკამდე — გამჭვირვალე ფასებითა და სწრაფი მიწოდებით მთელ საქართველოში."),
            ("რატომ ჩვენ", "ყველა პროდუქტი გადის ხარისხის შემოწმებას, ფასები მოცემულია ლარში დამატებითი გადასახადების გარეშე, ხოლო შეკვეთის სტატუსი ყოველთვის ხელმისაწვდომია თქვენს პროფილში."),
        ],
    },
    "delivery": {
        "title": "მიწოდება",
        "lead": "შეკვეთებს ვაწვდით საქართველოს ყველა ქალაქში.",
        "sections": [
            ("ვადები", "თბილისში — 1–2 სამუშაო დღე, რეგიონებში — 2–4 სამუშაო დღე."),
            ("ღირებულება", "150 ₾-ზე მეტი ღირებულების შეკვეთის მიწოდება უფასოა. სხვა შემთხვევაში მიწოდების საფასურია 7 ₾."),
            ("შეკვეთის თვალყურის დევნება", "შეკვეთის სტატუსი (მოლოდინში, გადახდილი, მუშავდება, გაგზავნილი, მიწოდებული) ჩანს გვერდზე „ჩემი შეკვეთები“."),
        ],
    },
    "returns": {
        "title": "დაბრუნება და გაცვლა",
        "lead": "თუ პროდუქტი არ მოგეწონათ, შეგიძლიათ დააბრუნოთ 14 დღის განმავლობაში.",
        "sections": [
            ("პირობები", "პროდუქტი უნდა იყოს გამოუყენებელი, ორიგინალ შეფუთვაში და თან ახლდეს შეკვეთის ნომერი."),
            ("თანხის დაბრუნება", "თანხა ბრუნდება იმავე გადახდის მეთოდით 5 სამუშაო დღის განმავლობაში."),
            ("გაუქმება", "გადახდილი ან მოლოდინში მყოფი შეკვეთის გაუქმება შეგიძლიათ თავად, შეკვეთის დეტალების გვერდიდან."),
        ],
    },
    "privacy": {
        "title": "კონფიდენციალურობა",
        "lead": "თქვენი პერსონალური მონაცემების დაცვა ჩვენი პრიორიტეტია.",
        "sections": [
            ("რა მონაცემებს ვინახავთ", "სახელს, ელ-ფოსტას, ტელეფონს და მიწოდების მისამართს — მხოლოდ შეკვეთის შესასრულებლად."),
            ("უსაფრთხოება", "პაროლები ინახება მხოლოდ დაშიფრული ჰეშის სახით, ხოლო ყველა ფორმა დაცულია CSRF ტოკენით. ბარათის მონაცემებს არ ვინახავთ."),
        ],
    },
}


@bp.route("/")
def index():
    categories = product_service.list_categories()
    return render_template(
        "index.html",
        featured=product_service.featured_products(8),
        arrivals=product_service.new_arrivals(4),
        discounted=product_service.discounted_products(4),
        categories=categories,
        counts=product_service.category_counts(),
    )


@bp.route("/products")
def products():
    filters = product_service.CatalogFilters.from_args(request.args)
    result = product_service.search_catalog(filters, current_app.config["PRODUCTS_PER_PAGE"])
    return render_template("products.html", filters=filters, sort_options=SORT_OPTIONS, **result)


@bp.route("/category/<slug>")
def category(slug: str):
    if product_service.get_category_by_slug(slug) is None:
        abort(404)
    return redirect(url_for("shop.products", category=slug))


@bp.route("/product/<int:product_id>")
def product_detail(product_id: int):
    try:
        product = product_service.get_product(product_id)
    except ProductNotFoundError:
        abort(404)
    return render_template(
        "product_detail.html", product=product, related=product_service.related_products(product)
    )


@bp.route("/newsletter", methods=["POST"])
def newsletter():
    back = request.form.get("next")
    target = back if is_safe_redirect(back) else url_for("shop.index")
    try:
        email = validate_email(request.form.get("email", ""))
        if db.session.query(NewsletterSubscriber).filter_by(email=email).first():
            flash("ეს ელ-ფოსტა უკვე გამოწერილია. მადლობა!", "info")
        else:
            with transaction():
                db.session.add(NewsletterSubscriber(email=email))
            flash("გმადლობთ! სიახლეებს პირველი შეიტყობთ.", "success")
    except (ValidationError, DatabaseError) as exc:
        flash(exc.message, "error")
    return redirect(target + "#newsletter" if target == url_for("shop.index") else target)


@bp.route("/info/<page>")
def info(page: str):
    content = INFO_PAGES.get(page)
    if content is None:
        abort(404)
    return render_template("info.html", page=content, slug=page, pages=INFO_PAGES)
