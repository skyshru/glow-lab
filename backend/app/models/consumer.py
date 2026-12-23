from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base


class Consumer(Base):
    """A FICTIONAL consumer. Pseudonymous code only: no name, email, phone or exact location."""

    __tablename__ = "consumers"
    __table_args__ = (CheckConstraint("fitzpatrick BETWEEN 1 AND 6", name="ck_consumer_fitzpatrick"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(12), unique=True)  # e.g. GL-C0001
    age_band: Mapped[str] = mapped_column(String(8), index=True)  # 18-24, 25-34, ...
    skin_type: Mapped[str] = mapped_column(String(16), index=True)  # oily, dry, combination, normal, sensitive
    fitzpatrick: Mapped[int]  # skin tone on the Fitzpatrick scale, 1 (very fair) to 6 (deep brown)
    skin_tone: Mapped[str] = mapped_column(String(24))  # label for the Fitzpatrick type
    country: Mapped[str] = mapped_column(String(40), index=True)
    region: Mapped[str] = mapped_column(String(40))  # city / metro area only
    climate: Mapped[str] = mapped_column(String(12), index=True)  # humid, hot, dry, temperate

    concerns: Mapped[list["ConsumerConcern"]] = relationship(cascade="all, delete-orphan")


class ConsumerConcern(Base):
    __tablename__ = "consumer_concerns"

    consumer_id: Mapped[int] = mapped_column(ForeignKey("consumers.id", ondelete="CASCADE"), primary_key=True)
    concern: Mapped[str] = mapped_column(String(40), primary_key=True)
