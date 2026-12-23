"""Builds the /api/summary payload: counts, distributions, and checks that the planted patterns exist."""

from collections import defaultdict

from sqlalchemy import distinct, func, select, text
from sqlalchemy.orm import Session

from ..models import (
    Consumer, ConsumerConcern, Product, Review, ReviewDescriptor, SeedInfo, VocabularyFormulaLink, VocabularyTerm,
)


def _count(db: Session, model) -> int:
    return db.scalar(select(func.count()).select_from(model)) or 0


def _distribution(db: Session, column, limit: int | None = None) -> dict:
    q = select(column, func.count()).group_by(column).order_by(func.count().desc(), column)
    if limit:
        q = q.limit(limit)
    return {k: n for k, n in db.execute(q).all()}


def _review_scope(stmt, *conds):
    """Join reviews to consumers and products so any check can filter on either."""
    return stmt.select_from(Review).join(Consumer, Consumer.id == Review.consumer_id).join(
        Product, Product.id == Review.product_id
    ).where(*conds)


def _avg_rating(db: Session, *conds) -> float:
    return round(db.scalar(_review_scope(select(func.avg(Review.rating)), *conds)) or 0, 2)


def _mention_rate(db: Session, terms: list[str], *conds) -> float:
    """Share of the matching reviews that used at least one of the given terms."""
    total = db.scalar(_review_scope(select(func.count(Review.id)), *conds)) or 0
    hits = db.scalar(
        _review_scope(select(func.count(distinct(Review.id))), *conds)
        .join(ReviewDescriptor, ReviewDescriptor.review_id == Review.id)
        .join(VocabularyTerm, VocabularyTerm.id == ReviewDescriptor.term_id)
        .where(VocabularyTerm.term.in_(terms))
    ) or 0
    return round(hits / total, 3) if total else 0.0


def _pattern_checks(db: Session) -> list[dict]:
    cream, serum, sun = Product.category == "cream", Product.category == "serum", Product.category == "sunscreen"
    checks = []

    a, b = _avg_rating(db, cream, Consumer.skin_type == "oily"), _avg_rating(db, cream, Consumer.skin_type == "dry")
    checks.append(dict(
        id="oily-skin-dislikes-heavy-cream", title="Oily-skin users rate the rich cream lower",
        group_a="Oily skin, cream (avg stars)", value_a=a, group_b="Dry skin, cream (avg stars)", value_b=b,
        expectation="oily at least 0.5 stars lower", passed=a <= b - 0.5,
    ))

    a = _mention_rate(db, ["greasy", "heavy"], cream, Consumer.skin_type == "oily")
    b = _mention_rate(db, ["greasy", "heavy"], cream, Consumer.skin_type == "dry")
    checks.append(dict(
        id="oily-skin-says-greasy-heavy", title="Oily-skin users call the cream greasy or heavy more often",
        group_a="Oily skin (share of cream reviews)", value_a=a, group_b="Dry skin (share of cream reviews)", value_b=b,
        expectation="oily at least 20 points higher", passed=a >= b + 0.20,
    ))

    a = _mention_rate(db, ["tingling"], serum, Consumer.skin_type == "sensitive")
    b = _mention_rate(db, ["tingling"], serum, Consumer.skin_type != "sensitive")
    checks.append(dict(
        id="sensitive-skin-feels-vitamin-c-tingle", title="Sensitive skin reports tingling from the low-pH serum",
        group_a="Sensitive skin (share of serum reviews)", value_a=a, group_b="Other skin types (share of serum reviews)", value_b=b,
        expectation="at least 1.5 times as often", passed=b > 0 and a >= 1.5 * b,
    ))

    a = _mention_rate(db, ["sticky"], Consumer.climate == "humid")
    b = _mention_rate(db, ["sticky"], Consumer.climate == "dry")
    checks.append(dict(
        id="humid-climate-says-sticky", title="Consumers in humid climates say 'sticky' more often",
        group_a="Humid climate (share of reviews)", value_a=a, group_b="Dry climate (share of reviews)", value_b=b,
        expectation="at least 1.3 times as often", passed=b > 0 and a >= 1.3 * b,
    ))

    a = _mention_rate(db, ["white cast"], sun, Consumer.fitzpatrick >= 5)
    b = _mention_rate(db, ["white cast"], sun, Consumer.fitzpatrick <= 2)
    checks.append(dict(
        id="deeper-tones-report-white-cast", title="Deeper skin tones report a white cast on the sunscreen",
        group_a="Fitzpatrick V-VI (share of sunscreen reviews)", value_a=a, group_b="Fitzpatrick I-II (share of sunscreen reviews)", value_b=b,
        expectation="at least 15 points higher", passed=a >= b + 0.15,
    ))
    return checks


def build_summary(db: Session) -> dict:
    seed = {row.key: row.value for row in db.scalars(select(SeedInfo))}

    counts = dict(
        consumers=_count(db, Consumer), consumer_concern_records=_count(db, ConsumerConcern),
        products=_count(db, Product), reviews=_count(db, Review),
        review_descriptor_links=_count(db, ReviewDescriptor), vocabulary_terms=_count(db, VocabularyTerm),
        vocabulary_formula_links=_count(db, VocabularyFormulaLink),
    )

    tone_labels = {f: label for f, label in db.execute(select(Consumer.fitzpatrick, Consumer.skin_tone).distinct())}
    tone = _distribution(db, Consumer.fitzpatrick)
    n_consumers = counts["consumers"] or 1
    india = db.scalar(select(func.count()).select_from(Consumer).where(Consumer.country == "India")) or 0
    consumers = dict(
        by_age_band=dict(sorted(_distribution(db, Consumer.age_band).items())),
        by_skin_type=_distribution(db, Consumer.skin_type),
        by_skin_tone={f"{k} - {tone_labels[k]}": tone[k] for k in sorted(tone)},
        by_country=_distribution(db, Consumer.country),
        india_share=round(india / n_consumers, 2),
        top_regions=_distribution(db, Consumer.region, limit=8),
        top_concerns=_distribution(db, ConsumerConcern.concern),
        stored_fields=[c.name for c in Consumer.__table__.columns],
    )

    top_terms = defaultdict(list)
    for pid, term, n in db.execute(
        select(Review.product_id, VocabularyTerm.term, func.count())
        .join(ReviewDescriptor, ReviewDescriptor.review_id == Review.id)
        .join(VocabularyTerm, VocabularyTerm.id == ReviewDescriptor.term_id)
        .group_by(Review.product_id, VocabularyTerm.term)
        .order_by(func.count().desc())
    ):
        top_terms[pid].append({"term": term, "mentions": n})

    products = []
    for p in db.scalars(select(Product).order_by(Product.id)):
        n, avg, repurchase = db.execute(
            select(func.count(), func.avg(Review.rating), func.avg(Review.would_repurchase)).where(Review.product_id == p.id)
        ).one()
        products.append(dict(
            slug=p.slug, name=p.name, category=p.category,
            formula=dict(viscosity_mpas=p.viscosity_mpas, oil_water_ratio=p.oil_water_ratio,
                         fragrance_level=p.fragrance_level, ph=p.ph),
            review_count=n, avg_rating=round(avg or 0, 2), repurchase_rate=round(repurchase or 0, 2),
            top_descriptors=top_terms[p.id][:6],
        ))

    matrix = defaultdict(dict)
    for slug, skin, avg in db.execute(
        select(Product.slug, Consumer.skin_type, func.avg(Review.rating))
        .select_from(Review).join(Consumer, Consumer.id == Review.consumer_id).join(Product, Product.id == Review.product_id)
        .group_by(Product.slug, Consumer.skin_type).order_by(Product.slug, Consumer.skin_type)
    ):
        matrix[slug][skin] = round(avg, 2)

    ratings = dict(
        overall_avg=_avg_rating(db),
        distribution={str(k): v for k, v in sorted(_distribution(db, Review.rating).items())},
        avg_by_product_and_skin_type=dict(matrix),
    )

    links = defaultdict(list)
    for term, prop, direction, weight in db.execute(
        select(VocabularyTerm.term, VocabularyFormulaLink.property, VocabularyFormulaLink.direction, VocabularyFormulaLink.weight)
        .join(VocabularyFormulaLink, VocabularyFormulaLink.term_id == VocabularyTerm.id)
        .order_by(VocabularyTerm.id, VocabularyFormulaLink.weight.desc())
    ):
        links[term].append(f"{'higher' if direction > 0 else 'lower'} {prop} (weight {weight})")
    unmapped = [t for t in db.scalars(select(VocabularyTerm.term).order_by(VocabularyTerm.id)) if t not in links]
    vocabulary = dict(
        terms=counts["vocabulary_terms"], by_category=_distribution(db, VocabularyTerm.category),
        terms_without_formula_link=unmapped,
        example_links={t: links[t] for t in ("greasy", "lightweight", "tingling", "strong scent") if t in links},
    )

    integrity = dict(
        consumers_without_reviews=db.scalar(
            select(func.count()).select_from(Consumer).where(~Consumer.id.in_(select(Review.consumer_id)))
        ) or 0,
        reviews_without_descriptors=db.scalar(
            select(func.count()).select_from(Review).where(~Review.id.in_(select(ReviewDescriptor.review_id)))
        ) or 0,
        foreign_key_violations=len(db.execute(text("PRAGMA foreign_key_check")).all()),
    )

    return dict(
        mock_data_notice=seed.get("notice", "ALL DATA IS FICTIONAL MOCK DATA."),
        seed={k: v for k, v in seed.items() if k != "notice"},
        counts=counts, consumers=consumers, products=products, ratings=ratings, vocabulary=vocabulary,
        pattern_checks=_pattern_checks(db), integrity=integrity,
    )
