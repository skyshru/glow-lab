import datetime as dt

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base, utcnow


class DiaryEntry(Base):
    """Daily skin diary: quick ratings plus an optional photo (only with explicit consent)."""

    __tablename__ = "diary_entries"
    __table_args__ = (
        UniqueConstraint("consumer_id", "entry_date", name="uq_diary_day"),
        CheckConstraint("mood BETWEEN 1 AND 5", name="ck_diary_mood"),
        CheckConstraint("skin_rating BETWEEN 1 AND 5", name="ck_diary_skin"),
        CheckConstraint("photo_filename IS NULL OR photo_consent = 1", name="ck_diary_photo_needs_consent"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    consumer_id: Mapped[int] = mapped_column(ForeignKey("consumers.id", ondelete="CASCADE"), index=True)
    entry_date: Mapped[dt.date]  # the consumer's local date, sent by the browser
    mood: Mapped[int]
    skin_rating: Mapped[int]
    note: Mapped[str | None] = mapped_column(Text)
    note_via_voice: Mapped[bool] = mapped_column(default=False)
    photo_filename: Mapped[str | None] = mapped_column(String(48))  # random name inside data/uploads, never the original
    photo_consent: Mapped[bool] = mapped_column(default=False)
    photo_consent_at: Mapped[dt.datetime | None]
    created_at: Mapped[dt.datetime] = mapped_column(default=utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(default=utcnow, onupdate=utcnow)
