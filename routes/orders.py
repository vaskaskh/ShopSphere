from __future__ import annotations

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy import select

from database.db import db
from models.order import PAYMENT_METHODS, Order
from services import cart_service, nisia_service, order_service
from utils.exceptions import (
    EmptyCartError,
    InsufficientStockError,
    InvalidDiscountError,
    NisiaLimitError,
    OrderNotFoundError,
    ShopSphereError,
    ValidationError,
)
from utils.security import login_required

bp = Blueprint("orders", __name__)


@bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    summary = cart_service.build_summary()
    if summary.is_empty:
        flash("კალათა ცარიელია — დაამატეთ პროდუქტები შეკვეთის გასაფორმებლად.", "info")
        return redirect(url_for("cart.view"))

    user = g.user
    form = {
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone or "",
        "city": user.city or "თბილისი",
        "address": user.address or "",
        "note": "",
        "payment_method": "card",
    }
    field_errors: dict[str, str] = {}

    if request.method == "POST":
        form.update({k: request.form.get(k, "") for k in form})
        try:
            order = order_service.place_order(user, request.form)
            return redirect(url_for("orders.success", order_number=order.order_number))
        except NisiaLimitError as exc:
            field_errors = {"payment_method": exc.message}
            flash(exc.message, "error")
        except ValidationError as exc:
            field_errors = getattr(exc, "field_errors", {}) or {"_": exc.message}
            flash("გთხოვთ, შეასწოროთ მონიშნული ველები.", "error")
        except (InsufficientStockError, InvalidDiscountError, EmptyCartError) as exc:
            flash(exc.message, "error")
            return redirect(url_for("cart.view"))
        except ShopSphereError as exc:
            flash(exc.message, "error")
        summary = cart_service.build_summary()

    return render_template(
        "checkout.html", summary=summary, form=form, errors=field_errors, payment_methods=PAYMENT_METHODS,
        nisia_debt=nisia_service.current_debt(user), nisia_limit=nisia_service.NISIA_LIMIT,
    ), (400 if field_errors else 200)


@bp.route("/orders/<order_number>/success")
@login_required
def success(order_number: str):
    try:
        order = order_service.get_order_for_user(g.user, order_number)
    except OrderNotFoundError:
        abort(404)
    return render_template("order_success.html", order=order)


@bp.route("/orders")
@login_required
def history():
    orders = list(db.session.scalars(
        select(Order).where(Order.user_id == g.user.id).order_by(Order.created_at.desc())
    ))
    return render_template("orders.html", orders=orders)


@bp.route("/orders/<order_number>")
@login_required
def detail(order_number: str):
    try:
        order = order_service.get_order_for_user(g.user, order_number)
    except OrderNotFoundError:
        abort(404)
    return render_template("order_detail.html", order=order)


@bp.route("/orders/<order_number>/cancel", methods=["POST"])
@login_required
def cancel(order_number: str):
    try:
        order = order_service.get_order_for_user(g.user, order_number)
        order_service.cancel_by_customer(g.user, order)
        refund = " თანხის დაბრუნება განხორციელდება 5 სამუშაო დღეში." if order.payment_status == "refunded" else ""
        flash("შეკვეთა გაუქმდა." + refund, "success")
    except OrderNotFoundError:
        abort(404)
    except ShopSphereError as exc:
        flash(exc.message, "error")
    return redirect(url_for("orders.detail", order_number=order_number))


@bp.route("/nisia")
@login_required
def nisia():
    return render_template("nisia.html", book=nisia_service.notebook(g.user))


@bp.route("/nisia/settle", methods=["POST"])
@login_required
def nisia_settle():
    order_number = request.form.get("order_number") or None
    try:
        settled = nisia_service.settle(g.user, order_number)
        total = sum(o.total for o in settled)
        flash(f"ვალი გასტუმრებულია ({total:.2f} ₾). გამყიდველმა რვეულში ხაზი გადაუსვა! ✍️", "success")
    except ShopSphereError as exc:
        flash(exc.message, "error")
    return redirect(url_for("orders.nisia"))
