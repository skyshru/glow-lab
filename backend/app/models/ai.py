import datetime as dt

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base, utcnow


class AiOutput(Base):
    """A saved AI answer, keyed by a hash of everything that went into the prompt.

    Same data + same question = same key, so repeat views cost no API calls (the free tier is small),
    and when Gemini is unreachable the last real answer can still be shown."""

    __tablename__ = "ai_outputs"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(12), index=True)  # themes | formula | ask
    cache_key: Mapped[str] = mapped_column(String(64), unique=True)
    payload: Mapped[dict] = mapped_column(JSON)
    model: Mapped[str] = mapped_column(String(60))
    created_at: Mapped[dt.datetime] = mapped_column(default=utcnow)
