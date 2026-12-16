from __future__ import annotations

import os
import secrets
from datetime import timedelta

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
ON_VERCEL = bool(os.environ.get("VERCEL"))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def normalize_database_url(url: str | None) -> str | None:
    if not url:
        return None
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def engine_options_for(url: str | None) -> dict:
    if url and url.startswith("postgresql"):
        return {
            "pool_pre_ping": True,
            "pool_recycle": 280,
            "pool_size": int(os.environ.get("DB_POOL_SIZE", "1" if ON_VERCEL else "5")),
            "max_overflow": int(os.environ.get("DB_MAX_OVERFLOW", "2" if ON_VERCEL else "5")),
            "pool_timeout": 30,
            "connect_args": {"connect_timeout": 10},
        }
    return {"pool_pre_ping": True}


class Config:
    SECRET_KEY = os.environ.get("SHOPSPHERE_SECRET_KEY") or secrets.token_hex(32)

    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.environ.get("DATABASE_URL"))
    SQLALCHEMY_ENGINE_OPTIONS = engine_options_for(SQLALCHEMY_DATABASE_URI)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    EXPORT_DIR = os.environ.get("EXPORT_DIR") or (
        "/tmp/shopsphere-exports" if ON_VERCEL else os.path.join(BASE_DIR, "exports")
    )
    PRODUCTS_PER_PAGE = 12
    FREE_SHIPPING_THRESHOLD = "150.00"
    SHIPPING_FEE = "7.00"

    SHOW_DEMO_ACCOUNTS = os.environ.get("SHOW_DEMO_ACCOUNTS", "1") == "1"
    DEMO_ACCOUNTS = (
        {
            "role": "admin",
            "label": "ადმინისტრატორი",
            "email": os.environ.get("ADMIN_EMAIL", "admin@shopsphere.ge").lower(),
            "password": os.environ.get("ADMIN_PASSWORD", "Admin12345"),
        },
        {
            "role": "customer",
            "label": "მომხმარებელი",
            "email": "demo@shopsphere.ge",
            "password": "Demo12345",
        },
    )


class ProductionConfig(Config):

    SESSION_COOKIE_SECURE = True


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.environ.get("TEST_DATABASE_URL")) or "sqlite://"
    SQLALCHEMY_ENGINE_OPTIONS = engine_options_for(SQLALCHEMY_DATABASE_URI)
    CSRF_ENABLED = False


CONFIGS = {
    "development": Config,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
