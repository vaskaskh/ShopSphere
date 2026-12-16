from __future__ import annotations

import logging
import os

import click
from flask import Flask, g, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from config import CONFIGS
from database.db import db, init_db, migrate
from utils.exceptions import ShopSphereError
from utils.helpers import format_datetime, format_price
from utils.security import csrf_protect, get_csrf_token, load_current_user


def create_app(config_name: str | None = None) -> Flask:
    config_name = config_name or os.environ.get("FLASK_ENV_NAME", "development")
    config_class = CONFIGS.get(config_name, CONFIGS["development"])

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError(
            "DATABASE_URL არ არის მითითებული. დააკოპირეთ .env.example → .env და ჩასვით "
            "Neon PostgreSQL-ის კავშირის სტრიქონი (DATABASE_URL is not set)."
        )
    if config_name == "production" and not os.environ.get("SHOPSPHERE_SECRET_KEY"):
        raise RuntimeError("პროდაქშენში SHOPSPHERE_SECRET_KEY სავალდებულოა.")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    os.makedirs(app.config["EXPORT_DIR"], exist_ok=True)

    db.init_app(app)
    import models
    migrate.init_app(app, db, directory=os.path.join(os.path.dirname(__file__), "migrations"))

    from routes import BLUEPRINTS

    for blueprint in BLUEPRINTS:
        app.register_blueprint(blueprint)

    app.before_request(load_current_user)
    app.before_request(csrf_protect)

    _register_template_helpers(app)
    _register_error_handlers(app)
    _register_cli(app)
    return app


def _register_template_helpers(app: Flask) -> None:
    app.jinja_env.filters["price"] = format_price
    app.jinja_env.filters["datetime"] = format_datetime

    @app.context_processor
    def inject_globals():
        from services import cart_service, product_service

        def nav_categories():
            try:
                return product_service.list_categories()
            except Exception:
                app.logger.exception("Could not load categories")
                return []

        def cart_count():
            try:
                return cart_service.item_count()
            except Exception:
                app.logger.exception("Could not load cart count")
                return 0

        return {
            "csrf_token": get_csrf_token,
            "current_user": g.get("user"),
            "nav_categories": nav_categories,
            "cart_count": cart_count,
        }

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response


def _register_error_handlers(app: Flask) -> None:
    messages = {
        400: ("მოთხოვნა არასწორია", "მოთხოვნის დამუშავება ვერ მოხერხდა."),
        403: ("წვდომა შეზღუდულია", "ამ გვერდის სანახავად საჭიროა ადმინისტრატორის უფლებები."),
        404: ("გვერდი ვერ მოიძებნა", "სამწუხაროდ, მოთხოვნილი გვერდი არ არსებობს ან წაშლილია."),
        405: ("მეთოდი დაუშვებელია", "ეს მოქმედება ამ გვერდზე არ არის ხელმისაწვდომი."),
        413: ("ფაილი ძალიან დიდია", "ატვირთული ფაილის მაქსიმალური ზომაა 5 MB."),
        500: ("სერვერის შეცდომა", "დროებითი ხარვეზია. გთხოვთ, სცადოთ ცოტა ხანში."),
    }

    def render_error(code: int, detail: str | None = None):
        title, text = messages.get(code, messages[500])
        if request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": False, "message": detail or text}), code
        return render_template("error.html", code=code, title=title, text=detail or text), code

    @app.errorhandler(HTTPException)
    def handle_http(exc: HTTPException):
        detail = exc.description if exc.code == 400 and "ტოკენი" in (exc.description or "") else None
        return render_error(exc.code or 500, detail)

    @app.errorhandler(ShopSphereError)
    def handle_shop_error(exc: ShopSphereError):
        db.session.rollback()
        return render_error(exc.status_code, exc.message)

    @app.errorhandler(Exception)
    def handle_unexpected(exc: Exception):
        db.session.rollback()
        app.logger.exception("Unhandled error: %s", exc)
        return render_error(500)


def _register_cli(app: Flask) -> None:
    @app.cli.command("init-db")
    @click.option("--drop", is_flag=True, help="არსებული ცხრილების წაშლა (ფრთხილად!)")
    @click.option("--yes", is_flag=True, help="--drop-ის დადასტურება კითხვის გარეშე")
    def init_db_command(drop: bool, yes: bool):
        if drop:
            if os.environ.get("FLASK_ENV_NAME") == "production":
                raise click.ClickException("პროდაქშენში --drop აკრძალულია.")
            if not yes:
                click.confirm("ყველა ცხრილი და მონაცემი წაიშლება. გავაგრძელოთ?", abort=True)
        init_db(drop=drop)
        click.echo("ცხრილები შეიქმნა.")

    @app.cli.command("seed")
    @click.option("--if-empty", is_flag=True, help="მხოლოდ მაშინ, თუ ბაზა ცარიელია (Render-ის deploy-სთვის)")
    def seed_command(if_empty: bool):
        from database.seed import seed

        summary = seed(only_if_empty=if_empty)
        click.echo(summary)

    @app.cli.command("export-backup")
    def export_backup_command():
        from services.backup_service import full_backup

        click.echo(full_backup())


if __name__ == "__main__":
    create_app().run(debug=os.environ.get("FLASK_DEBUG") == "1")
