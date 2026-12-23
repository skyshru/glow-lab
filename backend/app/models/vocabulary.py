from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base

FORMULA_PROPERTIES = ("viscosity", "oil_water_ratio", "fragrance_level", "ph")


class VocabularyTerm(Base):
    """Shared beauty vocabulary: the words consumers use, in one place for everyone."""

    __tablename__ = "beauty_vocabulary"

    id: Mapped[int] = mapped_column(primary_key=True)
    term: Mapped[str] = mapped_column(String(32), unique=True)
    category: Mapped[str] = mapped_column(String(16))  # texture, finish, absorption, scent, sensation, benefit
    typical_valence: Mapped[str] = mapped_column(String(8))  # positive, negative, neutral (for most consumers)
    definition: Mapped[str] = mapped_column(Text)

    formula_links: Mapped[list["VocabularyFormulaLink"]] = relationship(cascade="all, delete-orphan")


class VocabularyFormulaLink(Base):
    """Which formula property tends to drive a descriptor, and in which direction.

    direction +1: raising the property makes consumers say this word more.
    direction -1: lowering the property makes consumers say this word more.
    weight: 0 to 1, how strongly (a scientist's rule of thumb, not a regression).
    A term with no rows here cannot be explained by these four properties.
    """

    __tablename__ = "vocabulary_formula_map"
    __table_args__ = (
        CheckConstraint("direction IN (-1, 1)", name="ck_link_direction"),
        CheckConstraint("weight BETWEEN 0 AND 1", name="ck_link_weight"),
        CheckConstraint(
            "property IN ('viscosity','oil_water_ratio','fragrance_level','ph')", name="ck_link_property"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    term_id: Mapped[int] = mapped_column(ForeignKey("beauty_vocabulary.id", ondelete="CASCADE"), index=True)
    property: Mapped[str] = mapped_column(String(20))
    direction: Mapped[int]
    weight: Mapped[float]
