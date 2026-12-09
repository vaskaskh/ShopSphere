from __future__ import annotations

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from services import cart_service, discount_service
from utils.exceptions import ShopSphereError
from utils.helpers import format_price
from utils.security import is_safe_redirect

bp = Blueprint("cart", __name__, url_prefix="/cart")


def _wants_json() -> bool:
    return request.accept_mimetypes.best == "application/json" or request.headers.get("X-Requested-With") == "fetch"


def _summary_payload(message: str, ok: bool = True, status: int = 200):
    summary = cart_service.build_summary()
    return jsonify({
        "ok": ok,
        "message": message,
        "count": summary.item_count,
        "subtotal": format_price(summary.subtotal),
        "total": format_price(summary.total),
    }), status


def _back(default: str):
    target = request.form.get("next")
    return redirect(target if is_safe_redirect(target) else default)


@bp.route("/")
def view():
    summary = cart_service.build_summary()
    if summary.coupon_error:
        flash(summary.coupon_error, "error")
    return render_template("cart.html", summary=summary)


@bp.route("/add", methods=["POST"])
def add():
    try:
        product = cart_service.add_item(request.form.get("product_id"), request.form.get("quantity", 1))
        message = f"„{product.name}“ დაემატა კალათაში."
        if _wants_json():
            return _summary_payload(message)
        flash(message, "success")
    except ShopSphereError as exc:
        if _wants_json():
            return _summary_payload(exc.message, ok=False, status=exc.status_code)
        flash(exc.message, "error")
    return _back(url_for("cart.view"))


@bp.route("/update", methods=["POST"])
def update():
    try:
        cart_service.update_item(request.form.get("product_id"), request.form.get("quantity"))
    except ShopSphereError as exc:
        flash(exc.message, "error")
    return redirect(url_for("cart.view"))


@bp.route("/remove", methods=["POST"])
def remove():
    try:
        cart_service.remove_item(request.form.get("product_id"))
        flash("პროდუქტი წაიშალა კალათიდან.", "info")
    except ShopSphereError as exc:
        flash(exc.message, "error")
    return redirect(url_for("cart.view"))


@bp.route("/clear", methods=["POST"])
def clear():
    cart_service.clear_cart()
    flash("კალათა გასუფთავდა.", "info")
    return redirect(url_for("cart.view"))


@bp.route("/coupon", methods=["POST"])
def apply_coupon():
    summary = cart_service.build_summary(coupon_code="")
    try:
        discount = discount_service.apply_coupon_to_session(request.form.get("code", ""), summary.subtotal)
        flash(f"კუპონი {discount.code} გააქტიურდა ({discount.label}).", "success")
    except ShopSphereError as exc:
        flash(exc.message, "error")
    return _back(url_for("cart.view"))


@bp.route("/coupon/remove", methods=["POST"])
def remove_coupon():
    discount_service.remove_coupon_from_session()
    flash("კუპონი მოიხსნა.", "info")
    return _back(url_for("cart.view"))


@bp.route("/count")
def count():
    return jsonify({"count": cart_service.item_count()})
