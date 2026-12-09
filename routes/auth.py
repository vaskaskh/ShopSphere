from __future__ import annotations

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from sqlalchemy import select

from database.db import db
from models.order import Order
from services import auth_service, cart_service
from utils.exceptions import AuthenticationError, DatabaseError, ValidationError
from utils.security import is_safe_redirect, login_required

bp = Blueprint("auth", __name__)


def _redirect_after_login():
    target = request.form.get("next") or request.args.get("next")
    return redirect(target if is_safe_redirect(target) else url_for("shop.index"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user is not None:
        return redirect(url_for("shop.index"))
    form = {"full_name": "", "email": ""}
    errors: list[str] = []
    if request.method == "POST":
        form = {"full_name": request.form.get("full_name", ""), "email": request.form.get("email", "")}
        try:
            user = auth_service.register_user(
                form["full_name"], form["email"], request.form.get("password", ""), request.form.get("confirm", "")
            )
            auth_service.login_user(user)
            g.user = user
            cart_service.merge_session_cart(user)
            flash(f"კეთილი იყოს თქვენი მობრძანება, {user.first_name}!", "success")
            return _redirect_after_login()
        except (ValidationError, DatabaseError) as exc:
            errors = exc.errors or [exc.message]
    return render_template("register.html", form=form, errors=errors), (400 if errors else 200)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("shop.index"))
    email = ""
    error = None
    if request.method == "POST":
        email = request.form.get("email", "")
        try:
            user = auth_service.authenticate(email, request.form.get("password", ""))
            auth_service.login_user(user)
            g.user = user
            merged = cart_service.merge_session_cart(user)
            flash(f"გამარჯობა, {user.first_name}!" + (" კალათა შენახულია." if merged else ""), "success")
            if user.is_admin and not (request.form.get("next") or request.args.get("next")):
                return redirect(url_for("admin.dashboard"))
            return _redirect_after_login()
        except AuthenticationError as exc:
            error = exc.message
    return render_template("login.html", email=email, error=error), (401 if error else 200)


@bp.route("/logout", methods=["POST"])
def logout():
    auth_service.logout_user()
    flash("თქვენ გამოხვედით სისტემიდან.", "info")
    return redirect(url_for("shop.index"))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    errors: list[str] = []
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "password":
                auth_service.change_password(
                    g.user, request.form.get("current", ""), request.form.get("new", ""), request.form.get("confirm", "")
                )
                flash("პაროლი წარმატებით შეიცვალა.", "success")
            else:
                auth_service.update_profile(g.user, request.form)
                flash("პროფილი განახლდა.", "success")
            return redirect(url_for("auth.profile"))
        except (ValidationError, DatabaseError) as exc:
            errors = exc.errors or [exc.message]
    recent = list(db.session.scalars(
        select(Order).where(Order.user_id == g.user.id).order_by(Order.created_at.desc()).limit(3)
    ))
    return render_template("profile.html", errors=errors, recent_orders=recent), (400 if errors else 200)
