from __future__ import annotations

import os

from flask import Blueprint, abort, flash, g, redirect, render_template, request, send_file, url_for
from sqlalchemy import func, select

from database.db import db, transaction
from models.discount import Discount
from models.order import ORDER_STATUSES, STATUS_LABELS
from models.product import Category, Product
from models.user import User
from services import backup_service, discount_service, order_service, product_service
from utils.exceptions import JsonFileError, OrderNotFoundError, ShopSphereError
from utils.json_handler import loads_json
from utils.security import require_admin

bp = Blueprint("admin", __name__, url_prefix="/admin")


bp.before_request(require_admin)


def _get_or_404(model, object_id: int):
    obj = db.session.get(model, object_id)
    if obj is None:
        abort(404)
    return obj


@bp.route("/")
def dashboard():
    return render_template("admin/dashboard.html", stats=order_service.dashboard_stats(), labels=STATUS_LABELS)


@bp.route("/products")
def products():
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category", type=int)
    stmt = select(Product).order_by(Product.created_at.desc())
    if q:
        stmt = stmt.where(Product.name.ilike(f"%{q}%"))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    return render_template(
        "admin/products.html",
        products=list(db.session.scalars(stmt)),
        categories=product_service.list_categories(),
        q=q,
        category_id=category_id,
    )


@bp.route("/products/new", methods=["GET", "POST"])
def product_new():
    form = {"is_active": True, "stock": 10, "sale_percent": 0}
    errors: list[str] = []
    if request.method == "POST":
        form = request.form.to_dict()
        try:
            product = product_service.create_product(form)
            flash(f"პროდუქტი „{product.name}“ დაემატა.", "success")
            return redirect(url_for("admin.products"))
        except ShopSphereError as exc:
            errors = exc.errors or [exc.message]
    return render_template(
        "admin/product_form.html", form=form, errors=errors, product=None,
        categories=product_service.list_categories(),
    ), (400 if errors else 200)


@bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
def product_edit(product_id: int):
    product = _get_or_404(Product, product_id)
    form = product.to_dict()
    errors: list[str] = []
    if request.method == "POST":
        form = request.form.to_dict()
        try:
            product_service.update_product(product, form)
            flash("ცვლილებები შენახულია.", "success")
            return redirect(url_for("admin.products"))
        except ShopSphereError as exc:
            errors = exc.errors or [exc.message]
    return render_template(
        "admin/product_form.html", form=form, errors=errors, product=product,
        categories=product_service.list_categories(),
    ), (400 if errors else 200)


@bp.route("/products/<int:product_id>/delete", methods=["POST"])
def product_delete(product_id: int):
    product = _get_or_404(Product, product_id)
    try:
        outcome = product_service.delete_product(product)
        flash("პროდუქტი წაიშალა." if outcome == "deleted"
              else "პროდუქტი შეკვეთებშია, ამიტომ დაიმალა კატალოგიდან.", "info")
    except ShopSphereError as exc:
        flash(exc.message, "error")
    return redirect(url_for("admin.products"))


@bp.route("/products/bulk-price", methods=["POST"])
def products_bulk_price():
    ids = [int(i) for i in request.form.getlist("product_ids") if i.isdigit()]
    try:
        percent = int(request.form.get("percent", "0"))
        count = product_service.bulk_adjust_prices(ids, percent)
        flash(f"{count} პროდუქტის ფასი შეიცვალა {percent:+d}%-ით.", "success")
    except ValueError:
        flash("პროცენტი უნდა იყოს მთელი რიცხვი.", "error")
    except ShopSphereError as exc:
        flash(exc.message, "error")
    return redirect(url_for("admin.products"))


@bp.route("/categories", methods=["GET", "POST"])
def categories():
    edit_id = request.args.get("edit", type=int)
    editing = db.session.get(Category, edit_id) if edit_id else None
    errors: list[str] = []
    if request.method == "POST":
        target = db.session.get(Category, request.form.get("id", type=int)) if request.form.get("id") else None
        try:
            category = product_service.save_category(request.form, target)
            flash(f"კატეგორია „{category.name}“ შენახულია.", "success")
            return redirect(url_for("admin.categories"))
        except ShopSphereError as exc:
            errors = [exc.message]
            editing = target
    return render_template(
        "admin/categories.html",
        categories=product_service.list_categories(),
        counts=dict(db.session.execute(select(Product.category_id, func.count(Product.id)).group_by(Product.category_id)).all()),
        editing=editing,
        errors=errors,
    ), (400 if errors else 200)


@bp.route("/categories/<int:category_id>/delete", methods=["POST"])
def category_delete(category_id: int):
    category = _get_or_404(Category, category_id)
    try:
        product_service.delete_category(category)
        flash("კატეგორია წაიშალა.", "info")
    except ShopSphereError as exc:
        flash(exc.message, "error")
    return redirect(url_for("admin.categories"))


@bp.route("/discounts")
def discounts():
    return render_template("admin/discounts.html", discounts=discount_service.list_discounts())


@bp.route("/discounts/new", methods=["GET", "POST"])
@bp.route("/discounts/<int:discount_id>/edit", methods=["GET", "POST"])
def discount_form(discount_id: int | None = None):
    discount = _get_or_404(Discount, discount_id) if discount_id else None
    form = discount.to_dict() if discount else {"discount_type": "percentage", "is_active": True, "min_order": "0"}
    errors: list[str] = []
    if request.method == "POST":
        form = request.form.to_dict()
        try:
            saved = discount_service.save_discount(form, discount)
            flash(f"კუპონი {saved.code} შენახულია.", "success")
            return redirect(url_for("admin.discounts"))
        except ShopSphereError as exc:
            errors = [exc.message]
    return render_template("admin/discount_form.html", form=form, discount=discount, errors=errors), (
        400 if errors else 200
    )


@bp.route("/discounts/<int:discount_id>/toggle", methods=["POST"])
def discount_toggle(discount_id: int):
    discount = discount_service.toggle_discount(_get_or_404(Discount, discount_id))
    flash(f"კუპონი {discount.code} {'ჩაირთო' if discount.is_active else 'გაითიშა'}.", "info")
    return redirect(url_for("admin.discounts"))


@bp.route("/discounts/<int:discount_id>/delete", methods=["POST"])
def discount_delete(discount_id: int):
    discount = _get_or_404(Discount, discount_id)
    discount_service.delete_discount(discount)
    flash("კუპონი წაიშალა.", "info")
    return redirect(url_for("admin.discounts"))


@bp.route("/orders")
def orders():
    status = request.args.get("status") or None
    q = (request.args.get("q") or "").strip()
    return render_template(
        "admin/orders.html",
        orders=order_service.list_orders(status, q),
        statuses=ORDER_STATUSES,
        labels=STATUS_LABELS,
        status=status,
        q=q,
    )


@bp.route("/orders/<int:order_id>", methods=["GET", "POST"])
def order_detail(order_id: int):
    try:
        order = order_service.get_order(order_id)
    except OrderNotFoundError:
        abort(404)
    if request.method == "POST":
        try:
            order_service.update_status(order, request.form.get("status", ""))
            flash(f"სტატუსი განახლდა: {order.status_label}.", "success")
        except ShopSphereError as exc:
            flash(exc.message, "error")
        return redirect(url_for("admin.order_detail", order_id=order.id))
    return render_template("admin/order_detail.html", order=order, labels=STATUS_LABELS)


@bp.route("/users")
def users():
    q = (request.args.get("q") or "").strip()
    stmt = select(User).order_by(User.created_at.desc())
    if q:
        stmt = stmt.where(User.email.ilike(f"%{q}%") | User.full_name.ilike(f"%{q}%"))
    users_list = list(db.session.scalars(stmt))
    order_counts = dict(db.session.execute(
        select(User.id, func.count()).join(User.orders).group_by(User.id)
    ).all())
    return render_template("admin/users.html", users=users_list, order_counts=order_counts, q=q)


@bp.route("/users/<int:user_id>/<action>", methods=["POST"])
def user_action(user_id: int, action: str):
    user = _get_or_404(User, user_id)
    if user.id == g.user.id:
        flash("საკუთარი ანგარიშის როლს ან სტატუსს ვერ შეცვლით.", "error")
        return redirect(url_for("admin.users"))
    with transaction():
        if action == "toggle-role":
            user.role = "customer" if user.is_admin else "admin"
            message = f"{user.email} — ახალი როლი: {'ადმინისტრატორი' if user.is_admin else 'მომხმარებელი'}."
        elif action == "toggle-active":
            user.is_active = not user.is_active
            message = f"{user.email} {'გააქტიურდა' if user.is_active else 'დაიბლოკა'}."
        else:
            abort(404)
    flash(message, "success")
    return redirect(url_for("admin.users"))


@bp.route("/backups")
def backups():
    return render_template("admin/backups.html", exports=backup_service.list_exports())


@bp.route("/backups/export/<kind>", methods=["POST"])
def backup_export(kind: str):
    exporters = {
        "orders": backup_service.export_orders,
        "products": backup_service.export_products,
        "full": backup_service.full_backup,
    }
    exporter = exporters.get(kind)
    if exporter is None:
        abort(404)
    try:
        path = exporter()
        flash(f"ფაილი შეიქმნა: {os.path.basename(path)}", "success")
    except JsonFileError as exc:
        flash(exc.message, "error")
    return redirect(url_for("admin.backups"))


@bp.route("/backups/download/<path:name>")
def backup_download(name: str):
    try:
        path = backup_service.resolve_export(name)
    except JsonFileError:
        abort(404)
    return send_file(path, mimetype="application/json", as_attachment=True, download_name=os.path.basename(path))


@bp.route("/backups/import", methods=["POST"])
def backup_import():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        flash("აირჩიეთ JSON ფაილი.", "error")
        return redirect(url_for("admin.backups"))
    try:
        if not upload.filename.lower().endswith(".json"):
            raise JsonFileError("დასაშვებია მხოლოდ .json ფაილი.")
        result = backup_service.import_products(loads_json(upload.read()))
        flash(f"იმპორტი დასრულდა: ახალი {result['created']}, განახლებული {result['updated']}, "
              f"გამოტოვებული {len(result['skipped'])}.", "success")
        for line in result["skipped"][:5]:
            flash(line, "error")
    except ShopSphereError as exc:
        flash(exc.message, "error")
    finally:
        upload.close()
    return redirect(url_for("admin.backups"))
