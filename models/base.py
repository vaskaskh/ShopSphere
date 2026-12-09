from __future__ import annotations

from database.db import db
from utils.helpers import utcnow


class BaseModel(db.Model):
    __abstract__ = True

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        raise NotImplementedError(f"{type(self).__name__} უნდა განსაზღვროს to_dict()")

    def __repr__(self) -> str:
        return f"<{type(self).__name__} id={self.id}>"
