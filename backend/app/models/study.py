import datetime as dt

from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base, utcnow


class Study(Base):
    """A product test a consumer can take (built by an Insights Specialist in a later phase)."""

    __tablename__ = "studies"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(10), default="live")  # draft | live | closed
    est_minutes: Mapped[int] = mapped_column(default=4)
    created_at: Mapped[dt.datetime] = mapped_column(default=utcnow)
    # Added with the Study Builder (nullable / defaulted so older databases upgrade in place)
    kind: Mapped[str] = mapped_column(String(12), default="survey", server_default="survey")  # survey | ab_concept | blind_test
    public_title: Mapped[str | None] = mapped_column(String(120))  # what consumers see (hides product names in blind tests)
    settings: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))  # blind sample codes, A/B concepts, audience


class StudyQuestion(Base):
    __tablename__ = "study_questions"
    __table_args__ = (
        UniqueConstraint("study_id", "position", name="uq_question_position"),
        CheckConstraint("kind IN ('emoji','slider','single','multi','text')", name="ck_question_kind"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    study_id: Mapped[int] = mapped_column(ForeignKey("studies.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]  # 1-based order
    kind: Mapped[str] = mapped_column(String(10))
    prompt: Mapped[str] = mapped_column(String(240))
    help_text: Mapped[str | None] = mapped_column(String(240))
    required: Mapped[bool] = mapped_column(default=True)
    # kind-specific settings: emoji/single/multi -> options (+ max_select); slider -> min, max, labels
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    # which formula property this question informs (viscosity, oil_water_ratio, fragrance_level, ph), if any
    formula_property: Mapped[str | None] = mapped_column(String(20))
    # Which test arm the question is about: a blind sample ("Sample 417") or a concept ("Concept A"); None for shared questions
    arm: Mapped[str | None] = mapped_column(String(40))
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"))


class Participation(Base):
    """One consumer's attempt at one study. Also acts as the 'response' that holds their answers."""

    __tablename__ = "participations"
    __table_args__ = (UniqueConstraint("study_id", "consumer_id", name="uq_participation"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    study_id: Mapped[int] = mapped_column(ForeignKey("studies.id", ondelete="CASCADE"), index=True)
    consumer_id: Mapped[int] = mapped_column(ForeignKey("consumers.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="invited")  # invited | in_progress | completed
    started_at: Mapped[dt.datetime | None]
    completed_at: Mapped[dt.datetime | None]


class Answer(Base):
    __tablename__ = "answers"
    __table_args__ = (UniqueConstraint("participation_id", "question_id", name="uq_answer"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    participation_id: Mapped[int] = mapped_column(ForeignKey("participations.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("study_questions.id", ondelete="CASCADE"), index=True)
    number: Mapped[float | None]  # emoji rating or slider value
    text: Mapped[str | None] = mapped_column(Text)
    choices: Mapped[list | None] = mapped_column(JSON(none_as_null=True))  # SQL NULL, not the JSON text 'null'  # selected option values (single or multi)
    via_voice: Mapped[bool] = mapped_column(default=False)  # voice dictation was used for this answer
    answered_at: Mapped[dt.datetime] = mapped_column(default=utcnow, onupdate=utcnow)
