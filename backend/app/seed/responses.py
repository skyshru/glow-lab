"""Realistic PAST responses to the seeded studies (FICTIONAL), so the Insights dashboard has data on day one.

Answers come from the same model as the reviews (generate.py): how well the product's formula suits the consumer's
skin and climate drives the overall rating, the sensory sliders, the descriptive words and purchase intent.
The four demo consumers are left alone so the Consumer experience still has studies waiting for them."""

import random
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import utcnow
from ..models import Answer, Consumer, Participation, Product, Study, StudyQuestion
from . import reference as ref
from .generate import SEED, clip, normalised, pick_descriptors, simulate_rating, write_comment

LINKS = {term: v[3] for term, v in ref.VOCABULARY.items()}
PRODUCT_BY_SLUG = {p["slug"]: p for p in ref.PRODUCTS}
TONE_WHITE_CAST = {1: 0.3, 2: 0.6, 3: 1.5, 4: 3.0, 5: 5.5, 6: 6.5}
INTENT_BY_RATING = {
    5: {"definitely": 70, "probably": 30},
    4: {"definitely": 20, "probably": 55, "not_sure": 25},
    3: {"probably": 30, "not_sure": 40, "probably_not": 30},
    2: {"not_sure": 20, "probably_not": 50, "no": 30},
    1: {"probably_not": 30, "no": 70},
}


def _spec(c: Consumer) -> dict:
    return dict(code=c.code, age_band=c.age_band, skin_type=c.skin_type, fitzpatrick=c.fitzpatrick, country=c.country,
                region=c.region, climate=c.climate, concerns=[x.concern for x in c.concerns])


def _slider(rng, q, c, p, norm) -> int:
    prop, inverse = q.formula_property, q.config.get("formula_direction", 1) < 0
    if prop == "viscosity":
        base = 10 * (1 - norm["viscosity"]) if inverse else 10 * norm["viscosity"]
    elif prop == "oil_water_ratio":
        base = 8 * norm["oil_water_ratio"] + {"oily": 1.5, "combination": 0.5, "dry": -1.0}.get(c["skin_type"], 0)
        base += {"humid": 0.8, "hot": 0.4}.get(c["climate"], 0)
    elif prop == "ph":  # tingling: only low-pH products sting, sensitive skin much more
        acid = max(0.0, 4.5 - p["ph"]) / 1.3
        base = 10 * acid * (0.5 if c["skin_type"] == "sensitive" else 0.22) + 0.3
    elif prop == "fragrance_level":
        base = 10 * norm["fragrance_level"] + (1.5 if c["skin_type"] == "sensitive" else 0)
    else:  # white cast
        base = TONE_WHITE_CAST[c["fitzpatrick"]]
    return int(clip(round(base + rng.gauss(0, 1.3)), 0, 10))


def _answer_for(rng, q, c, p, norm, rating, terms):
    """Returns the Answer column values for one question, or None to skip an optional question."""
    cfg = q.config
    if q.kind == "emoji":
        n = rating if cfg.get("role") == "overall" else int(clip(round(rating + rng.gauss(0, 0.8)), 1, 5))
        return dict(number=float(n))
    if q.kind == "slider":
        return dict(number=float(_slider(rng, q, c, p, norm)))
    if q.kind == "multi":
        allowed = [o["value"] for o in cfg["options"]]
        picked = [t for t in terms if t in allowed][: cfg.get("max_select", 4)] or [rng.choice(allowed)]
        return dict(choices=picked)
    if q.kind == "single":
        if cfg.get("role") == "intent":
            w = INTENT_BY_RATING[rating]
            return dict(choices=[rng.choices(list(w), list(w.values()))[0]])
        return dict(choices=[rng.choice([o["value"] for o in cfg["options"]])])
    if q.kind == "text":
        if rng.random() < 0.4:
            return dict(text=write_comment(rng, c, p, rating, 4, terms)[: cfg.get("max_length", 600)], via_voice=rng.random() < 0.25)
        return None
    return None


def seed_responses(db: Session, seed: int = SEED) -> int:
    from ..services.consumer import demo_profiles  # local import: services import models, not the seed

    rng = random.Random(seed + 1)
    demo = {d["code"] for d in demo_profiles(db)}
    now = utcnow()
    products = {p.id: PRODUCT_BY_SLUG[p.slug] for p in db.scalars(select(Product))}
    studies = {s.id: s for s in db.scalars(select(Study))}
    questions: dict[int, list[StudyQuestion]] = {}
    for q in db.scalars(select(StudyQuestion).order_by(StudyQuestion.study_id, StudyQuestion.position)):
        questions.setdefault(q.study_id, []).append(q)
    consumers = {c.id: c for c in db.scalars(select(Consumer))}

    made = 0
    for part in db.scalars(select(Participation).order_by(Participation.id)):
        consumer = consumers[part.consumer_id]
        if consumer.code in demo:
            continue
        roll = rng.random()
        if roll >= 0.70:
            continue  # stays "invited"
        completed = roll < 0.62
        study = studies[part.study_id]
        qs = questions[study.id]
        c, p = _spec(consumer), products[study.product_id]
        norm = normalised(p)
        rating = simulate_rating(rng, c, p, norm, weeks=4)
        terms = pick_descriptors(rng, c, p, norm, rating, LINKS)

        days_ago = (rng.random() ** 1.4) * 27
        started = now - timedelta(days=days_ago, minutes=rng.randint(3, 25))
        upto = len(qs) if completed else rng.randint(2, len(qs) - 2)
        for i, q in enumerate(qs[:upto]):
            values = _answer_for(rng, q, c, p, norm, rating, terms)
            if values is None:
                continue
            db.add(Answer(participation_id=part.id, question_id=q.id, answered_at=started + timedelta(seconds=25 * (i + 1)),
                          number=values.get("number"), text=values.get("text"), choices=values.get("choices"),
                          via_voice=values.get("via_voice", False)))
            made += 1
        part.status = "completed" if completed else "in_progress"
        part.started_at = started
        part.completed_at = started + timedelta(seconds=25 * upto + 20) if completed else None
    db.commit()
    return made
