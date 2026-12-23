"""Seeded product-test studies (FICTIONAL), one per product, invitations for consumers who used the product,
and realistic past responses so the Insights dashboard has something to show."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Participation, Product, Review, Study, StudyQuestion, VocabularyTerm
from ..question_bank import standard_questions, tag

STUDIES = [
    dict(slug="radiance-c-serum", category="serum", title="Radiance C Serum: 4-week product test", est_minutes=4,
         description="Tell us how the vitamin C serum feels and performs on your skin."),
    dict(slug="aqua-cushion-cream", category="cream", title="Aqua Cushion Cream: first impressions", est_minutes=4,
         description="Share how the hydrating cream feels, from first touch to a few hours later."),
    dict(slug="daily-shield-spf50", category="sunscreen", title="Daily Shield SPF 50: texture and finish", est_minutes=4,
         description="Help us make a sunscreen you'll actually enjoy wearing every day."),
]


def add_study_questions(db: Session, study_id: int, questions: list[dict]) -> None:
    for position, q in enumerate(questions, start=1):
        db.add(StudyQuestion(
            study_id=study_id, position=position, kind=q["kind"], prompt=q["prompt"], help_text=q.get("help_text"),
            required=q.get("required", True), config=q.get("config") or {}, formula_property=q.get("formula_property"),
            arm=q.get("arm"), product_id=q.get("product_id"),
        ))


def ensure_studies(db: Session) -> bool:
    """Create the studies, questions, invitations and past responses if there are no studies yet (idempotent).

    A consumer is invited to the study of every product they have reviewed."""
    if db.scalar(select(Study.id).limit(1)) is not None:
        return False
    products = {p.slug: p for p in db.scalars(select(Product))}
    definitions = {t.term: t.definition for t in db.scalars(select(VocabularyTerm))}

    study_by_product_id = {}
    for spec in STUDIES:
        product = products[spec["slug"]]
        study = Study(title=spec["title"], description=spec["description"], est_minutes=spec["est_minutes"],
                      product_id=product.id, status="live", kind="survey")
        db.add(study)
        db.flush()  # gives the study an id
        add_study_questions(db, study.id, tag(standard_questions(spec["category"], product.name, definitions), product_id=product.id))
        study_by_product_id[product.id] = study

    pairs = db.execute(select(Review.consumer_id, Review.product_id).distinct().order_by(Review.consumer_id, Review.product_id))
    for consumer_id, product_id in pairs.all():
        db.add(Participation(study_id=study_by_product_id[product_id].id, consumer_id=consumer_id, status="invited"))
    db.commit()

    from .responses import seed_responses

    seed_responses(db)
    return True
