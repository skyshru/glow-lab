from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base


class SeedInfo(Base):
    """Key/value facts about how the mock data was generated (seed, time, version)."""

    __tablename__ = "seed_info"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[str] = mapped_column(String(400))
