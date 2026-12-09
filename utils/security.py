from __future__ import annotations

import hmac
import secrets
from functools import wraps
from urllib.parse import urlparse

from flask import abort, current_app, flash, g, redirect, request, session, url_for

from utils.exceptions import AuthorizationError

CSRF_SESSION_KEY = "_csrf_token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})


def get_csrf_token() -> str:
    token = session.get(CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        session[CSRF_SESSION_KEY] = token
    return token


def csrf_protect():
    if not current_app.config.get("CSRF_ENABLED", True) or request.method in SAFE_METHODS:
        return None
    expected = session.get(CSRF_SESSION_KEY)
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
    if not expected or not sent or not hmac.compare_digest(expected, sent):
        abort(400, description="უსაფრთხოების ტოკენი არასწორია ან ვადაგასულია. განაახლეთ გვერდი.")
    return None


def load_current_user():
    from database.db import db
    from models.user import User

    g.user = None
    user_id = session.get("user_id")
    if user_id is not None:
        user = db.session.get(User, user_id)
        if user is None or not user.is_active:
            session.pop("user_id", None)
        else:
            g.user = user


def is_safe_redirect(target: str | None) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.netloc and not parsed.scheme and target.startswith("/") and not target.startswith("//")


def _redirect_to_login():
    flash("გასაგრძელებლად გაიარეთ ავტორიზაცია.", "info")
    return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))


def login_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            return _redirect_to_login()
        return view(*args, **kwargs)

    return wrapped


def require_admin():
    user = g.get("user")
    if user is None:
        return _redirect_to_login()
    if not user.is_admin:
        raise AuthorizationError()
    return None
