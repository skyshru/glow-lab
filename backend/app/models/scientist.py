import datetime as dt

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base, utcnow

STATUSES = ("new", "tested", "adopted", "rejected")


class InsightStatus(Base):
    """The team's decision on one recommended formula tweak ("an insight"): Tested, Adopted or Rejected.

    An insight is identified by what it says, not by a row number: "<product id>:<property>:<direction>", for example
    "2:oil_water_ratio:decrease". The same tweak keeps its status when the brief is regenerated, and a tweak the data now
    points the other way on is a different insight. `headline`, `confidence` and `reviews` are a snapshot of what the
    evidence said when the decision was made, so a later change in the data cannot quietly rewrite the history."""

    __tablename__ = "insight_status"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    property: Mapped[str] = mapped_column(String(30))
    direction: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), default="new")  # new | tested | adopted | rejected
    note: Mapped[str | None] = mapped_column(String(500), default=None)
    headline: Mapped[str] = mapped_column(String(300))
    confidence: Mapped[int | None] = mapped_column(default=None)
    reviews: Mapped[int | None] = mapped_column(default=None)
    decided_by: Mapped[str | None] = mapped_column(String(20), default=None)  # which demo role pressed the button
    history: Mapped[list] = mapped_column(JSON, default=list)  # [{status, note, by, at}], oldest first
    created_at: Mapped[dt.datetime] = mapped_column(default=utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(default=utcnow, onupdate=utcnow)
