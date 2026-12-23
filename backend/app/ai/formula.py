"""Voice-to-Formula: from the words consumers use to suggested formula tweaks.

The evidence and the confidence score are COMPUTED here from the database (reviews, the beauty vocabulary and its
formula links). Gemini then explains each suggestion in plain language and is not allowed to change a number.

How a suggestion is worked out
  For every word (term) used in reviews of a product we measure:
    prevalence = share of reviews using the word,    gap = average stars with the word minus without it (shrunk for small samples)
  The vocabulary table says which formula property drives a word, in which direction, and how strongly (weight 0..1).
  Moving property P up by one step changes how often each linked word is said, so its effect on ratings is
      weight x direction x prevalence x gap          (summed over the linked words)
  If the sum is positive, raising P is associated with happier reviews; if negative, lowering P is.
  These are associations in review data, not proof of cause: the screen says so.
"""

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import FORMULA_PROPERTIES, Product, VocabularyFormulaLink, VocabularyTerm
from .common import INJECTION_RULE, clip, dumps, meta, run, unmatched_numbers
from .corpus import diverse, load_comments, quote

MIN_REVIEWS = 30      # fewer reviews than this and we say there is not enough to go on
MIN_TERM_N = 8        # a word needs this many reviews before it counts
MIN_BENEFIT = 0.03    # below this the pull on ratings is too small to suggest a change
SHRINK = 10           # gap x n/(n+10): a gap seen in 8 reviews counts for less than the same gap in 80

PROPS = {  # `step` is the size of a first bench trial (a starting point to test, not a prediction)
    "viscosity": dict(label="Viscosity", attr="viscosity_mpas", step=0.15, relative=True),
    "oil_water_ratio": dict(label="Oil phase", attr="oil_water_ratio", step=0.10, relative=True),
    "fragrance_level": dict(label="Fragrance level", attr="fragrance_level", step=1.0, relative=False),
    "ph": dict(label="pH", attr="ph", step=0.2, relative=False),
}

# Formulation rules of thumb. Static text written by us, not found in the data: shown with that label.
CAUTIONS = {
    "viscosity": "Changing viscosity changes spreadability and skin feel: re-test stability.",
    "oil_water_ratio": "Changing the oil phase changes emulsion stability and skin feel: re-run stability tests.",
    "fragrance_level": "Less fragrance can read as lower quality to some consumers and changes the preservation load: check both.",
    "ph": "Any pH change needs stability and preservative-efficacy re-testing.",
}
CATEGORY_CAUTIONS = {
    ("serum", "ph"): "Vitamin C (ascorbic acid) is only stable at low pH, roughly below 3.5. Raising pH risks losing potency.",
    ("sunscreen", "viscosity"): "UV filters need an even film: confirm SPF after any viscosity change.",
    ("sunscreen", "oil_water_ratio"): "UV-filter solubility depends on the oil phase: confirm SPF after any change.",
}

SYSTEM = (
    "You are a formulation-science communicator. You explain, in plain language for a cosmetic formulation scientist, why "
    "consumer review data suggests a formula tweak. The evidence and numbers are already computed: you must NOT change, add "
    "or recompute any number, and you may only use numbers that appear in the data. Describe associations, never proven causes. "
    + INJECTION_RULE + " Reply with JSON only."
)


def _fmt(prop: str, value: float) -> str:
    return {"viscosity": f"{value:,.0f} mPa·s", "oil_water_ratio": f"{value * 100:.0f}% oil phase" if abs(value * 100 - round(value * 100)) < 0.05
            else f"{value * 100:.1f}% oil phase", "fragrance_level": f"{value:.1f} out of 10", "ph": f"pH {value:.1f}"}[prop]


def _trial(prop: str, current: float, direction: int) -> tuple[float, str]:
    cfg = PROPS[prop]
    new = current * (1 + direction * cfg["step"]) if cfg["relative"] else current + direction * cfg["step"]
    if prop == "fragrance_level":
        new = min(10.0, max(0.0, new))
    if prop == "ph":
        new = max(2.5, new)
    pct = f" ({'+' if direction > 0 else '−'}{cfg['step'] * 100:.0f}%)" if cfg["relative"] else ""
    return new, f"{_fmt(prop, new)}{pct}"


def _confidence(parts_in: dict) -> dict:
    """A transparent 0-100 score. Not a probability: it says how much evidence backs the suggestion."""
    consistency = parts_in["support"] / parts_in["total"] if parts_in["total"] else 0
    sample = min(1.0, parts_in["reviews"] / 60)
    strength = parts_in["link_strength"]
    effect = min(1.0, abs(parts_in["benefit"]) / 0.12)
    score = round(100 * min(0.95, 0.20 * consistency + 0.25 * sample + 0.20 * strength + 0.35 * effect))
    level = "High" if score >= 80 else "Medium" if score >= 55 else "Low"
    return dict(score=score, level=level, parts=[
        dict(name="Words agree on the direction", value=round(consistency, 2), weight=0.20, note="share of the pull that points the same way"),
        dict(name="Enough reviews", value=round(sample, 2), weight=0.25, note=f"{parts_in['reviews']} reviews use the supporting words (60 or more is full marks)"),
        dict(name="Strong vocabulary link", value=round(strength, 2), weight=0.20, note="how firmly the vocabulary ties these words to this property"),
        dict(name="Size of the effect on ratings", value=round(effect, 2), weight=0.35, note="how much the supporting words move star ratings"),
    ])


def analyse(db: Session, product_id: int, skin_type: str | None, tone: str | None = None, reviews: list[dict] | None = None) -> dict | None:
    """The computed evidence. Returns None when there are too few reviews.
    `tone` limits it to one skin-tone band (used by the fairness check); `reviews` lets a caller pass reviews it already loaded."""
    product = db.get(Product, product_id)
    if reviews is None:
        reviews = [c for c in load_comments(db, product_id, skin_type) if c["kind"] in ("review", "diary_review")]
        if tone:
            reviews = [c for c in reviews if c["seg"]["tone"] == tone]
    if len(reviews) < MIN_REVIEWS:
        return None
    vocab = {t.term: t for t in db.scalars(select(VocabularyTerm))}
    name_of = {t.id: term for term, t in vocab.items()}
    links: dict[str, list[dict]] = defaultdict(list)
    for term_id, prop, d, w in db.execute(select(VocabularyFormulaLink.term_id, VocabularyFormulaLink.property,
                                                  VocabularyFormulaLink.direction, VocabularyFormulaLink.weight)):
        links[name_of[term_id]].append(dict(property=prop, direction=d, weight=w))

    n_all = len(reviews)
    mean_all = sum(r["rating"] for r in reviews) / n_all
    stats: dict[str, dict] = {}
    for term, t in vocab.items():
        with_t = [r for r in reviews if term in r["terms"]]
        if len(with_t) < MIN_TERM_N:
            continue
        without = [r for r in reviews if term not in r["terms"]]
        a_with = sum(r["rating"] for r in with_t) / len(with_t)
        a_without = sum(r["rating"] for r in without) / len(without) if without else mean_all
        gap = a_with - a_without
        stats[term] = dict(term=term, category=t.category, definition=t.definition, valence=t.typical_valence, n=len(with_t),
                           prevalence=len(with_t) / n_all, avg_with=a_with, avg_without=a_without, gap=gap,
                           adj_gap=gap * len(with_t) / (len(with_t) + SHRINK), links=links.get(term, []), reviews=with_t)

    def term_evidence(s: dict, prop: str, direction: int, contribution: float) -> dict:
        link = next(l for l in s["links"] if l["property"] == prop)
        pushes = "more" if link["direction"] * direction > 0 else "less"
        # quotes that show the effect: low-rated reviews for a word that drags ratings down, high-rated for one that lifts them
        order = sorted(s["reviews"], key=lambda r: (r["rating"] if s["gap"] < 0 else -r["rating"], r["ref"]))
        return dict(term=s["term"], category=s["category"], definition=s["definition"], n=s["n"], prevalence=round(s["prevalence"], 3),
                    avg_with=round(s["avg_with"], 2), avg_without=round(s["avg_without"], 2), gap=round(s["gap"], 2),
                    link=dict(property=prop, direction=link["direction"], weight=link["weight"]), moving_this_way_makes_people_say=pushes,
                    contribution=round(contribution, 3), quotes=[quote(r) for r in diverse(order, 2)])

    recs = []
    for prop in FORMULA_PROPERTIES:
        contribs = []
        for s in stats.values():
            for l in s["links"]:
                if l["property"] == prop:
                    contribs.append((s, l["weight"] * l["direction"] * s["prevalence"] * s["adj_gap"]))
        total = sum(c for _, c in contribs)
        if abs(total) < MIN_BENEFIT:
            continue
        direction = 1 if total > 0 else -1
        support = sorted([(s, c) for s, c in contribs if c * direction > 0], key=lambda sc: -abs(sc[1]))
        trade = sorted([(s, c) for s, c in contribs if c * direction < 0], key=lambda sc: -abs(sc[1]))
        sup_reviews = {r["ref"] for s, _ in support for r in s["reviews"]}
        top = support[:2]
        current = getattr(product, PROPS[prop]["attr"])
        new, trial_text = _trial(prop, current, direction)
        cautions = [dict(text=CAUTIONS[prop], source="rule of thumb, not from the data")]
        if (product.category, prop) in CATEGORY_CAUTIONS:
            cautions.insert(0, dict(text=CATEGORY_CAUTIONS[(product.category, prop)], source="rule of thumb, not from the data"))
        recs.append(dict(
            property=prop, label=PROPS[prop]["label"], direction="increase" if direction > 0 else "decrease",
            current=current, current_text=_fmt(prop, current), trial=round(new, 3), trial_text=trial_text,
            benefit=round(total, 3),
            confidence=_confidence(dict(support=sum(abs(c) for _, c in support), total=sum(abs(c) for _, c in contribs), reviews=len(sup_reviews),
                                        link_strength=sum(next(l["weight"] for l in s["links"] if l["property"] == prop) for s, _ in top) / len(top),
                                        benefit=total)),
            drivers=[term_evidence(s, prop, direction, c) for s, c in support[:3]],
            tradeoffs=[term_evidence(s, prop, direction, c) for s, c in trade[:2]],
            cautions=cautions,
        ))
    recs.sort(key=lambda r: -r["confidence"]["score"])

    unmapped = [dict(term=s["term"], n=s["n"], prevalence=round(s["prevalence"], 3), gap=round(s["gap"], 2),
                     quotes=[quote(r) for r in diverse(sorted(s["reviews"], key=lambda r: (r["rating"], r["ref"])), 2)])
                for s in stats.values() if not s["links"] and s["gap"] <= -0.3 and s["prevalence"] >= 0.05]
    protect = sorted([s for s in stats.values() if s["gap"] >= 0.3 and s["prevalence"] >= 0.10], key=lambda s: -s["prevalence"] * s["gap"])[:3]
    return dict(
        product=dict(id=product.id, name=product.name, category=product.category),
        scope=dict(skin_type=skin_type, label=f"{product.name}, " + (f"{skin_type}-skin reviewers" if skin_type else "all reviewers")),
        reviews=n_all, avg_rating=round(mean_all, 2), recommendations=recs, unmapped=unmapped,
        protect=[dict(term=s["term"], prevalence=round(s["prevalence"], 3), gap=round(s["gap"], 2),
                      properties=[l["property"] for l in s["links"]]) for s in protect],
    )


# --------------------------------------------------------------------------- wording
def _facts(a: dict) -> dict:
    """The compact, number-bearing facts the model is allowed to talk about (no quotes: it never needs to write them)."""
    def term(t):
        return dict(word=t["term"], used_in_pct_of_reviews=round(t["prevalence"] * 100), avg_stars_with=t["avg_with"],
                    avg_stars_without=t["avg_without"], star_gap=t["gap"],
                    vocabulary_link=f"{t['link']['property']} {'+' if t['link']['direction'] > 0 else '-'} (weight {t['link']['weight']})",
                    moving_this_way_makes_people_say=t["moving_this_way_makes_people_say"])
    return dict(product=a["product"]["name"], category=a["product"]["category"], audience=a["scope"]["label"], reviews=a["reviews"], avg_rating=a["avg_rating"],
                suggestions=[dict(property=r["property"], direction=r["direction"], now=r["current_text"], first_trial=r["trial_text"],
                                  confidence=r["confidence"]["score"], supporting_words=[term(t) for t in r["drivers"]],
                                  trade_off_words=[term(t) for t in r["tradeoffs"]], formulation_cautions=[c["text"] for c in r["cautions"]])
                             for r in a["recommendations"]],
                words_outside_the_four_properties=[dict(word=u["term"], used_in_pct_of_reviews=round(u["prevalence"] * 100), star_gap=u["gap"])
                                                   for u in a["unmapped"]])


def _prompt(facts: dict) -> str:
    return f"""Facts (computed from the database):
<facts>
{dumps(facts)}
</facts>

For EACH suggestion write, for a formulation scientist:
- "headline": one imperative sentence (max 25 words) using the exact "now" and "first_trial" values
- "rationale": 1 to 2 sentences (max 55 words) naming the supporting words and the star gap, as an association
- "tradeoff": at most 1 sentence on the trade_off_words and cautions (empty string if none)
- "bench_test": one sentence proposing a quick consumer or bench check (do not invent numbers)
Also give "summary": 1 to 2 sentences (max 45 words) on the overall picture, and "unmapped_note": 1 sentence on the words outside the four properties (empty string if none).

Return exactly: {{"summary": "", "unmapped_note": "", "suggestions": [{{"property": "", "headline": "", "rationale": "", "tradeoff": "", "bench_test": ""}}]}}
The "property" values must be exactly those in the facts.
Mention SPF or UV filters only if the product category in the facts is "sunscreen"; never for other products."""


def _headline(r: dict) -> str:
    """Plain-words version of the tweak, for when no AI wording is available: 'Lower the oil phase from 28% to 25.2% (-10%)'."""
    verb = "Lower" if r["direction"] == "decrease" else "Raise"
    prop = r["property"]
    now, trial = r["current"], r["trial"]
    step = f" ({'+' if r['direction'] == 'increase' else '−'}{PROPS[prop]['step'] * 100:.0f}%)" if PROPS[prop]["relative"] else ""
    if prop == "viscosity":
        span, noun = f"{now:,.0f} to {trial:,.0f} mPa·s", "viscosity"
    elif prop == "oil_water_ratio":
        span, noun = f"{_pct1(now)} to {_pct1(trial)}", "the oil phase"
    elif prop == "fragrance_level":
        span, noun = f"{now:.1f} to {trial:.1f} (out of 10)", "the fragrance level"
    else:
        span, noun = f"{now:.1f} to {trial:.1f}", "pH"
    return f"{verb} {noun} from {span}{step} as a first trial."


def _pct1(v: float) -> str:
    return f"{v * 100:.0f}%" if abs(v * 100 - round(v * 100)) < 0.05 else f"{v * 100:.1f}%"


def _template_text(r: dict) -> dict:
    d = r["drivers"][0]
    word = d["term"]
    stars = f"{abs(d['gap']):.1f} stars {'lower' if d['gap'] < 0 else 'higher'}"
    tradeoff = ""
    if r["tradeoffs"]:
        t = r["tradeoffs"][0]
        tradeoff = f"This may also change “{t['term']}” (used in {round(t['prevalence'] * 100)}% of reviews; reviews using it average {t['avg_with']:.1f} stars)."
    return dict(
        headline=_headline(r),
        rationale=(f"Reviews using “{word}” ({round(d['prevalence'] * 100)}% of reviews) rate {stars} than reviews without it "
                   f"({d['avg_with']:.1f} vs {d['avg_without']:.1f}). The vocabulary links “{word}” to {d['link']['property'].replace('_', ' ')}."),
        tradeoff=tradeoff, bench_test="")


template_text = _template_text  # the no-AI wording, also used by the Scientist's insight board


def _assemble(a: dict, words: dict | None, summary: str, unmapped_note: str) -> dict:
    out = dict(a)
    out["recommendations"] = [{**r, **(words.get(r["property"]) if words and words.get(r["property"]) else _template_text(r))}
                              for r in a["recommendations"]]
    best = a["recommendations"][0] if a["recommendations"] else None
    out["summary"] = summary or (f"The strongest signal is {best['label'].lower()}: {best['direction']} it from {best['current_text']} "
                                 f"(confidence {best['confidence']['score']} out of 100)." if best else
                                 "The review words show no formula change with a strong enough pull on ratings.")
    out["unmapped_note"] = unmapped_note
    return out


def _parser(a: dict):
    facts_text = dumps(_facts(a))
    props = {r["property"] for r in a["recommendations"]}

    def parse(raw) -> dict:
        if not isinstance(raw, dict) or not isinstance(raw.get("suggestions"), list):
            raise ValueError("no suggestions list")
        words, flagged = {}, []
        for s in raw["suggestions"]:
            if isinstance(s, dict) and s.get("property") in props:
                w = {k: clip(s.get(k), 320) for k in ("headline", "rationale", "tradeoff", "bench_test")}
                if not w["headline"] or not w["rationale"]:
                    continue
                bad = unmatched_numbers(" ".join(w.values()), facts_text)
                if bad:  # a figure that is not in the computed facts: drop this wording and use our own template
                    flagged.append(s["property"])
                    continue
                words[s["property"]] = w
        if not words and a["recommendations"]:
            raise ValueError("no usable suggestions")
        summary, note = clip(raw.get("summary"), 320), clip(raw.get("unmapped_note"), 240)
        if unmatched_numbers(summary + " " + note, facts_text):
            summary = note = ""
        out = _assemble(a, words, summary, note)
        out["reworded"] = flagged
        return out

    return parse


def formula(db: Session, product_id: int, skin_type: str | None, refresh: bool = False) -> dict:
    a = analyse(db, product_id, skin_type)
    if a is None:
        p = db.get(Product, product_id)
        return dict(product=dict(id=p.id, name=p.name, category=p.category), scope=dict(skin_type=skin_type, label=p.name), reviews=0,
                    recommendations=[], unmapped=[], protect=[], summary="", unmapped_note="",
                    meta=meta("sample", notice=f"Fewer than {MIN_REVIEWS} reviews match this selection, so there is not enough to suggest a change."))
    if not a["recommendations"]:
        return {**_assemble(a, None, "", ""), "meta": meta("sample", notice="The review words show no change with enough pull on ratings, so no AI call was made.")}
    return run(db, "formula", SYSTEM, _prompt(_facts(a)), _parser(a), lambda: _assemble(a, None, "", ""), refresh=refresh, max_tokens=4096)
