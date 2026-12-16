from __future__ import annotations

import logging
from contextlib import contextmanager

from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from utils.exceptions import DatabaseError, ShopSphereError

logger = logging.getLogger(__name__)
db = SQLAlchemy()
migrate = Migrate(compare_type=True)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _record):
    import sqlite3

    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()


@contextmanager
def transaction():
    status = "commit"
    try:
        yield db.session
        db.session.commit()
    except ShopSphereError:
        status = "rollback"
        db.session.rollback()
        raise
    except IntegrityError as exc:
        status = "rollback"
        db.session.rollback()
        logger.warning("Integrity error: %s", exc.orig)
        raise DatabaseError("ჩანაწერი ეწინააღმდეგება მონაცემთა შეზღუდვებს (მაგ. დუბლიკატი).") from exc
    except SQLAlchemyError as exc:
        status = "rollback"
        db.session.rollback()
        logger.exception("Database error")
        raise DatabaseError() from exc
    finally:
        logger.debug("Transaction finished: %s", status)


def init_db(drop: bool = False) -> None:
    import models

    if drop:
        db.drop_all()
    db.create_all()
