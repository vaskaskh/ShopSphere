from __future__ import annotations

from database.db import db
from models.base import BaseModel


class NewsletterSubscriber(BaseModel):
    __tablename__ = "newsletter_subscribers"

    email = db.Column(db.String(254), nullable=False, unique=True, index=True)

    def to_dict(self) -> dict:
        return {"id": self.id, "email": self.email, "created_at": self.created_at}
