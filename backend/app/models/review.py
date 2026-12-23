import datetime as dt

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base


class Review(Base):
    """A FICTIONAL review or product-diary entry."""

    __tablename__ = "reviews"
    __table_args__ = (CheckConstraint("rating BETWEEN 1 AND 5", name="ck_review_rating"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    consumer_id: Mapped[int] = mapped_column(ForeignKey("consumers.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    rating: Mapped[int]  # 1 to 5 stars
    title: Mapped[str] = mapped_column(String(120))
    comment: Mapped[str] = mapped_column(Text)
    usage_weeks: Mapped[int]  # how long the consumer had used the product at the time
    source: Mapped[str] = mapped_column(String(8))  # review | diary
    would_repurchase: Mapped[bool]
    created_at: Mapped[dt.date]


class ReviewDescriptor(Base):
    """Which vocabulary terms a review used (one row per term)."""

    __tablename__ = "review_descriptors"

    review_id: Mapped[int] = mapped_column(ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True)
    term_id: Mapped[int] = mapped_column(ForeignKey("beauty_vocabulary.id", ondelete="CASCADE"), primary_key=True, index=True)
