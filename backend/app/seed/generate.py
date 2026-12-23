"""Generates the FICTIONAL dataset. Deterministic: the same SEED always produces the same data.

How the patterns arise (so they are real, not hand-written):
  1. Every product has formula attributes; they are normalised to 0..1 (see `normalised`).
  2. Every consumer has a preferred "heaviness" that depends on skin type, climate and age.
  3. Rating = baseline - mismatch penalties (too heavy for oily skin, too much fragrance for sensitive
     skin, low pH sting, white cast on deeper tones) + benefits (right product for the concern) + noise.
  4. Descriptors are chosen from the vocabulary using the formula links (heavy formulas -> "heavy",
     "greasy"), shifted by the consumer's skin and climate, then by how happy they were.
  5. The comment text is assembled from the chosen descriptors.
"""

import math
import random
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import Base, SessionLocal, engine
from ..models import (
    Consumer, ConsumerConcern, Product, Review, ReviewDescriptor, SeedInfo, VocabularyFormulaLink, VocabularyTerm,
)
from . import reference as ref

SEED = 2026
N_CONSUMERS = 300
N_REVIEWS = 1500
ANCHOR = date(2026, 12, 1)  # reviews are spread over the 12 months before this date
VERSION = "1"
USAGE_WEEKS = [1, 2, 4, 8, 12]
USAGE_WEEK_WEIGHTS = [0.30, 0.15, 0.25, 0.20, 0.10]


# ----------------------------------------------------------------------------- small helpers
def clip(x, lo, hi):
    return max(lo, min(hi, x))


def pick(rng, weights):
    keys = list(weights)
    return rng.choices(keys, [weights[k] for k in keys])[0]


def pick_distinct(rng, weights, k):
    weights, out = dict(weights), []
    for _ in range(min(k, len(weights))):
        choice = pick(rng, weights)
        out.append(choice)
        del weights[choice]
    return out


def cap(text):
    return text[:1].upper() + text[1:]


# ----------------------------------------------------------------------------- consumers
def make_consumer_specs(rng, n):
    specs = []
    for i in range(1, n + 1):
        age = pick(rng, ref.AGE_BANDS)
        if rng.random() < ref.INDIA_SHARE:
            city, climate, _ = rng.choices(ref.INDIA_CITIES, [c[2] for c in ref.INDIA_CITIES])[0]
            country = "India"
        else:
            country, city, climate, _ = rng.choices(ref.GLOBAL_CITIES, [c[3] for c in ref.GLOBAL_CITIES])[0]

        skin_w = dict(ref.SKIN_TYPES)
        if climate == "humid":
            skin_w["oily"] *= 1.3
        if climate == "dry":
            skin_w["dry"] *= 1.4
        if age in ("45-54", "55+"):
            skin_w["dry"] *= 1.5
            skin_w["oily"] *= 0.6
        if age == "18-24":
            skin_w["oily"] *= 1.4
        skin = pick(rng, skin_w)

        tone = rng.choices([1, 2, 3, 4, 5, 6], ref.TONE_BY_COUNTRY.get(country, ref.TONE_DEFAULT))[0]

        cw = {c: 1.0 for c in ref.CONCERNS}
        for concern, m in ref.CONCERN_BY_SKIN[skin].items():
            cw[concern] *= m
        cw["fine lines"] *= {"18-24": 0.2, "25-34": 0.7, "35-44": 2, "45-54": 4, "55+": 5}[age]
        cw["acne & breakouts"] *= {"18-24": 1.8, "25-34": 1.2, "45-54": 0.4, "55+": 0.4}.get(age, 1)
        if age in ("35-44", "45-54", "55+"):
            cw["dark spots"] *= 1.5
        if country == "India":
            cw["dark spots"] *= 1.8
            cw["tanning & sun damage"] *= 2.5
            cw["uneven skin tone"] *= 1.8
        if tone >= 4:
            cw["dark spots"] *= 1.4
            cw["uneven skin tone"] *= 1.3
        if climate == "humid":
            cw["acne & breakouts"] *= 1.3
        concerns = pick_distinct(rng, cw, rng.choices([1, 2, 3], [0.35, 0.45, 0.20])[0])

        specs.append(dict(
            code=f"GL-C{i:04d}", age_band=age, skin_type=skin, fitzpatrick=tone,
            skin_tone=ref.FITZPATRICK_LABELS[tone], country=country, region=city, climate=climate,
            concerns=concerns,
        ))
    return specs


# ----------------------------------------------------------------------------- formula maths
def normalised(p):
    """Formula attributes on a common 0..1 scale (viscosity on a log scale)."""
    return {
        "viscosity": clip((math.log10(p["viscosity_mpas"]) - 2.5) / 2.5, 0, 1),
        "oil_water_ratio": clip(p["oil_water_ratio"] / 0.4, 0, 1),
        "fragrance_level": p["fragrance_level"] / 10,
        "ph": clip((p["ph"] - 3) / 4, 0, 1),  # 0 = pH 3 (very acidic), 1 = pH 7
    }


def heaviness(norm):
    return 0.5 * norm["viscosity"] + 0.5 * norm["oil_water_ratio"]


CATEGORY_SHIFT = {"serum": -0.12, "cream": 0.05, "sunscreen": -0.05}  # what people expect of each product type
CATEGORY_BASELINE = {"serum": 0.0, "cream": 0.05, "sunscreen": -0.05}


def heaviness_target(c):
    """How heavy a product this consumer likes (0 = water-light, 1 = very rich)."""
    t = {"oily": 0.25, "combination": 0.40, "normal": 0.50, "dry": 0.72, "sensitive": 0.50}[c["skin_type"]]
    t += {"humid": -0.10, "hot": -0.05, "temperate": 0.0, "dry": 0.10}[c["climate"]]
    t += {"18-24": -0.04, "25-34": 0.0, "35-44": 0.0, "45-54": 0.06, "55+": 0.10}[c["age_band"]]
    return t


def fragrance_preference(c):
    if c["skin_type"] == "sensitive":
        return 1.0
    return {"India": 4.5, "United Arab Emirates": 6.0, "Saudi Arabia": 6.0, "Japan": 2.5}.get(c["country"], 3.5)


# ----------------------------------------------------------------------------- one review
def simulate_rating(rng, c, p, norm, weeks):
    cat = p["category"]
    diff = heaviness(norm) - (heaviness_target(c) + CATEGORY_SHIFT[cat])
    if diff > 0:  # too heavy: punished hard, especially by oily skin and in humidity
        penalty = 3.4 * diff**2 * (1.3 if c["skin_type"] == "oily" else 1.0) * (1.15 if c["climate"] == "humid" else 1.0)
    else:  # too light: mild, dry skin notices more
        penalty = 1.5 * diff**2 * (1.2 if c["skin_type"] == "dry" else 1.0)
    penalty = min(penalty, 2.5)

    penalty += min(1.2, 0.09 * max(0.0, p["fragrance_level"] - fragrance_preference(c)) ** 2)

    acid = max(0.0, 4.5 - p["ph"]) / 1.3  # 1.0 for the vitamin C serum, 0 for neutral products
    adapt = 1.0 if weeks <= 2 else 0.6 if weeks <= 4 else 0.3  # skin adapts to actives
    penalty += acid * (0.9 if c["skin_type"] == "sensitive" else 0.15) * adapt

    if cat == "sunscreen":  # white cast: a pigment/filter issue that these four properties do not capture
        penalty += {1: 0, 2: 0, 3: 0.05, 4: 0.25, 5: 0.5, 6: 0.55}[c["fitzpatrick"]]

    bonus = 0.0
    helped = set(c["concerns"]) & ref.CONCERN_HELPED[cat]
    if helped:
        bonus += 0.4
        if cat == "serum":
            bonus += 0.3 * min(weeks, 8) / 8  # brightening takes weeks
        if cat == "cream" and weeks >= 4:
            bonus += 0.2
    if weeks == 1:
        bonus += 0.1  # honeymoon effect

    score = 4.1 + CATEGORY_BASELINE[cat] - penalty + bonus + rng.gauss(0, 0.7)
    return int(clip(round(score), 1, 5))


def pick_descriptors(rng, c, p, norm, rating, links):
    scores = {}
    for term, (_, valence, _, _) in ref.VOCABULARY.items():
        z = sum(w * d * (2 * norm[prop] - 1) for prop, d, w in links[term])
        s = 1.8 * z
        s += ref.SKIN_BIAS[c["skin_type"]].get(term, 0)
        s += ref.CLIMATE_BIAS[c["climate"]].get(term, 0)
        s += 0.6 * (rating - 3) / 2 * {"positive": 1, "negative": -1, "neutral": 0}[valence]
        if term == "white cast":
            s = (-1.2 + {3: 0.3, 4: 1.2, 5: 2.4, 6: 2.8}.get(c["fitzpatrick"], -2.0)) if p["category"] == "sunscreen" else -9
        if term == "pilling" and p["category"] == "sunscreen":
            s += 0.5  # sunscreen is usually layered over other skincare
        scores[term] = s + rng.gauss(0, 1.25)  # real consumers are noisy

    wanted = rng.choice([2, 3, 3, 4])
    chosen = []
    for term in sorted(scores, key=scores.get, reverse=True):
        if any((term, o) in CONFLICT_SET or (o, term) in CONFLICT_SET for o in chosen):
            continue
        chosen.append(term)
        if len(chosen) == wanted:
            break
    return chosen


CONFLICT_SET = set(ref.CONFLICTS)


def write_comment(rng, c, p, rating, weeks, terms):
    clauses = [rng.choice(ref.PHRASES[t]) for t in terms]
    sentences = []
    if rng.random() < 0.4:
        sentences.append(f"On my {c['skin_type']} skin: {clauses[0]}.")
    else:
        sentences.append(f"{cap(clauses[0])}.")
    rest = clauses[1:]
    if len(rest) >= 2:
        sentences.append(f"{cap(rest[0])} and {rest[1]}.")
        sentences.extend(f"{cap(x)}." for x in rest[2:])
    elif rest:
        sentences.append(f"{cap(rest[0])}.")
    if rng.random() < 0.25 and c["climate"] in ("humid", "hot"):
        sentences.insert(0, "Using it in this humid weather.")
    helped = [x for x in c["concerns"] if x in ref.CONCERN_HELPED[p["category"]]]
    if helped and rng.random() < 0.5:
        if rating >= 4:
            sentences.append(f"It's helping with my {helped[0]}.")
        elif rating <= 2:
            sentences.append(f"Did nothing for my {helped[0]}.")
    sentences.append(rng.choice(ref.CLOSERS[rating]))
    text = " ".join(sentences)
    if weeks >= 4:
        text = f"Week {weeks}: {text}"
    return text


def write_title(terms):
    return f"{cap(terms[0])}, {terms[1]}"


def sigmoid(x):
    return 1 / (1 + math.exp(-x))


# ----------------------------------------------------------------------------- review planning
def plan_reviews(rng, specs, n):
    """Decide which (consumer, product, usage-week) triples get a review."""
    sets = []
    for c in specs:
        w = {}
        for prod in ref.PRODUCTS:
            aff = ref.PRODUCT_AFFINITY[prod["category"]]
            weight = 1 + sum(aff.get(x, 0) for x in c["concerns"])
            if prod["category"] == "sunscreen" and c["country"] == "India":
                weight *= 1.3
            w[prod["slug"]] = weight
        sets.append(pick_distinct(rng, w, rng.choices([1, 2, 3], [0.35, 0.40, 0.25])[0]))

    propensity = [math.exp(rng.gauss(0, 0.5)) for _ in specs]  # some consumers write more
    used, plans = set(), []

    def add(ci):
        for _ in range(25):
            slug = rng.choice(sets[ci])
            weeks = rng.choices(USAGE_WEEKS, USAGE_WEEK_WEIGHTS)[0]
            if (ci, slug, weeks) not in used:
                used.add((ci, slug, weeks))
                plans.append((ci, slug, weeks))
                return

    for ci in range(len(specs)):  # everyone writes at least one
        add(ci)
    guard = 0
    while len(plans) < n and guard < n * 50:
        add(rng.choices(range(len(specs)), propensity)[0])
        guard += 1
    return plans[:n]


# ----------------------------------------------------------------------------- database
def seed_database(db: Session | None = None, *, reset: bool = False, seed: int = SEED) -> bool:
    """Fill the database with mock data. Returns False (and does nothing) if data exists and reset is False."""
    own = db is None
    db = db or SessionLocal()
    try:
        if reset:
            db.close()
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            db = SessionLocal()
        elif db.scalar(select(Consumer.id).limit(1)) is not None:
            return False

        rng = random.Random(seed)

        # products
        products = {}
        for spec in ref.PRODUCTS:
            row = Product(**spec)
            db.add(row)
            products[spec["slug"]] = row

        # vocabulary and formula links
        terms, links = {}, {}
        for term, (category, valence, definition, mapping) in ref.VOCABULARY.items():
            row = VocabularyTerm(term=term, category=category, typical_valence=valence, definition=definition)
            row.formula_links = [VocabularyFormulaLink(property=p, direction=d, weight=w) for p, d, w in mapping]
            db.add(row)
            terms[term] = row
            links[term] = mapping

        # consumers
        specs = make_consumer_specs(rng, N_CONSUMERS)
        consumers = []
        for s in specs:
            row = Consumer(**{k: v for k, v in s.items() if k != "concerns"})
            row.concerns = [ConsumerConcern(concern=x) for x in s["concerns"]]
            db.add(row)
            consumers.append(row)
        db.flush()  # assigns ids

        # reviews
        prod_by_slug = {p["slug"]: p for p in ref.PRODUCTS}
        norms = {slug: normalised(p) for slug, p in prod_by_slug.items()}
        review_rows, term_rows = [], []
        for ci, slug, weeks in plan_reviews(rng, specs, N_REVIEWS):
            c, p, norm = specs[ci], prod_by_slug[slug], norms[slug]
            rating = simulate_rating(rng, c, p, norm, weeks)
            chosen = pick_descriptors(rng, c, p, norm, rating, links)
            review = Review(
                consumer_id=consumers[ci].id,
                product_id=products[slug].id,
                rating=rating,
                title=write_title(chosen),
                comment=write_comment(rng, c, p, rating, weeks, chosen),
                usage_weeks=weeks,
                source="diary" if weeks >= 2 and rng.random() < 0.7 else "review",
                would_repurchase=rng.random() < sigmoid((rating - 3.2) * 1.6),
                created_at=ANCHOR - timedelta(days=rng.randint(0, 364)),
            )
            review_rows.append((review, chosen))
        db.add_all([r for r, _ in review_rows])
        db.flush()
        for review, chosen in review_rows:
            term_rows.extend(ReviewDescriptor(review_id=review.id, term_id=terms[t].id) for t in chosen)
        db.add_all(term_rows)

        for key, value in {
            "notice": "ALL DATA IS FICTIONAL MOCK DATA. No real people, names or contact details.",
            "seed": str(seed), "version": VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }.items():
            db.merge(SeedInfo(key=key, value=value))
        db.commit()
        from .studies import ensure_studies

        ensure_studies(db)
        return True
    finally:
        if own:
            db.close()
