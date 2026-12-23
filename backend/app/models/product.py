from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base


class Product(Base):
    """A FICTIONAL prototype product with measurable formula attributes."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(16))  # serum, cream, sunscreen
    description: Mapped[str] = mapped_column(Text)
    key_actives: Mapped[str] = mapped_column(String(160))

    # Formula attributes (the levers a scientist can change)
    viscosity_mpas: Mapped[float]  # viscosity in mPa·s (higher = thicker)
    oil_water_ratio: Mapped[float]  # oil-phase fraction of the formula, 0 to 1 (0.25 = 25% oil phase)
    fragrance_level: Mapped[float]  # 0 (none) to 10 (very strong)
    ph: Mapped[float]
