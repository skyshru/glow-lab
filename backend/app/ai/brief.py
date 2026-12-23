"""The Insight Brief: one page for a formulation scientist about one product.

    1. Top consumer needs     what people say is missing, with real quotes          (themes: Gemini or fixed rules)
    2. The evidence           ratings, and the words that move ratings               (computed from the database)
    3. Recommended tweaks     what to change first, confidence, what to test         (computed numbers; Gemini words)
    4. The risks              trade-offs, who could lose out, what the data cannot see (computed + labelled rules of thumb)

It is assembled from the same cached pieces as the Glow AI screens, so it costs no extra Gemini calls once those exist,
and the PDF is built from exactly the same data as the page. Each section says whether it is AI-generated or built by rules.
"""

from collections import defaultdict

from sqlalchemy.orm import Session

from ..db import utcnow
from ..models import Product
from ..regions import TONE_BANDS
from ..services import scientist as sci
from . import fairness
from . import formula as fm
from . import themes as th
from .common import LABEL_AI, LABEL_SAMPLE
from .corpus import load_comments

RULE_OF_THUMB = "rule of thumb, not from the data"


def _part_meta(name: str, m: dict) -> dict:
    return dict(name=name, source=m["source"], label=m["label"], model=m.get("model"), generated_at=m.get("generated_at"), notice=m.get("notice"))


def _overall_meta(parts: list[dict]) -> dict:
    sources = {p["source"] for p in parts}
    any_ai = bool(sources & {"live", "cached"})
    src = "sample" if not any_ai else ("mixed" if "sample" in sources else ("live" if "live" in sources else "cached"))
    notices = [p["notice"] for p in parts if p.get("notice")]
    # "saved 3 days ago" must describe the AI answers we reuse, not the moment the page was put together
    stamps = sorted(p["generated_at"] for p in parts if p["source"] in ("live", "cached") and p.get("generated_at"))
    return dict(source=src, label=LABEL_AI if any_ai else LABEL_SAMPLE, parts=parts,
                generated_at=stamps[0] if stamps else utcnow().isoformat(timespec="seconds") + "Z",
                notice=" ".join(dict.fromkeys(notices)) or None,
                model=next((p["model"] for p in parts if p["source"] in ("live", "cached") and p.get("model")), None))


# --------------------------------------------------------------------------- 1. needs
def _needs(themes: dict) -> tuple[list[dict], list[dict], str]:
    """The three themes that matter most to a scientist: what is going wrong (negative or mixed), biggest first.
    A product people mostly love has no such themes, so we show what they value most instead, and say so."""
    ts = themes.get("themes", [])
    wanting = sorted([t for t in ts if t["sentiment"] in ("negative", "mixed")], key=lambda t: -t["mentions"])[:3]
    kind = "unmet"
    if not wanting:
        wanting, kind = sorted(ts, key=lambda t: -t["mentions"])[:3], "valued"
    used: set[str] = set()

    def pick(t: dict) -> dict:
        # the same comment often fits several themes: prefer quotes not already shown, so the page isn't repetitive
        fresh = [q for q in t["quotes"] if q["ref"] not in used]
        quotes = fresh[:2] or t["quotes"][:1]  # better one quote than the same quote twice (unless there is nothing else)
        used.update(q["ref"] for q in quotes)
        return dict(name=t["name"], summary=t["summary"], sentiment=t["sentiment"], mentions=t["mentions"], share=t["share"],
                    avg_rating=t["avg_rating"], skew=t["skew"], rating_check=t.get("rating_check"), quotes=quotes)

    shown = [pick(t) for t in wanting]
    names = {t["name"] for t in wanting}
    keep = sorted([t for t in ts if t["sentiment"] == "positive" and t["name"] not in names], key=lambda t: -t["mentions"])[:3]
    return shown, [dict(name=t["name"], share=t["share"], avg_rating=t["avg_rating"], mentions=t["mentions"]) for t in keep], kind


# --------------------------------------------------------------------------- 2. evidence
def _ratings(db: Session, product_id: int) -> dict:
    reviews = [c for c in load_comments(db, product_id) if c["kind"] in ("review", "diary_review")]
    by_skin: dict[str, list[int]] = defaultdict(list)
    for r in reviews:
        by_skin[r["skin_type"]].append(r["rating"])
    skin = sorted([dict(skin_type=s, n=len(v), avg=round(sum(v) / len(v), 2)) for s, v in by_skin.items()], key=lambda x: x["avg"])
    again = [r["repurchase"] for r in reviews if r["repurchase"] is not None]
    return dict(by_skin_type=skin, would_repurchase=round(sum(again) / len(again), 3) if again else None,
                lowest=skin[0] if skin else None, highest=skin[-1] if skin else None)


def _word_rows(recs: list[dict], unmapped: list[dict]) -> list[dict]:
    rows: dict[str, dict] = {}
    for r in recs:
        for kind, group in (("supports", r["drivers"]), ("trade-off", r["tradeoffs"])):
            for t in group:
                rows.setdefault(t["term"], dict(word=t["term"], n=t["n"], prevalence=t["prevalence"], avg_with=t["avg_with"],
                                                avg_without=t["avg_without"], gap=t["gap"], lever=f"{r['label']} ({r['direction']})", role=kind))
    for u in unmapped:
        rows.setdefault(u["term"], dict(word=u["term"], n=u["n"], prevalence=u["prevalence"], avg_with=None, avg_without=None, gap=u["gap"],
                                        lever="None of the four levers", role="outside"))
    return sorted(rows.values(), key=lambda x: -abs(x["gap"]) * x["prevalence"])


# --------------------------------------------------------------------------- 4. risks
def _segment_risk(reviews: list[dict], rec: dict) -> list[dict]:
    """Who uses the words that pull the other way (the trade-offs) much more than everyone else? A tweak could hit them harder.
    Checked for skin type and for skin-tone band."""
    words = {t["term"] for t in rec["tradeoffs"]}
    if not words or not reviews:
        return []
    share = lambda items: sum(1 for r in items if words & set(r["terms"])) / len(items)
    overall, out = share(reviews), []
    quoted = " or ".join(f"“{w}”" for w in sorted(words))
    for dim, label_of in (("skin_type", lambda v: f"{v.capitalize()}-skin"), ("tone", lambda v: f"{TONE_BANDS[v][0]}")):
        best = None
        for val in {r["seg"][dim] for r in reviews}:
            seg = [r for r in reviews if r["seg"][dim] == val]
            if len(seg) < 20:
                continue
            sh = share(seg)
            if sh >= 0.15 and sh >= overall * 1.3 and (best is None or sh > best[1]):
                best = (val, sh, len(seg))
        if best:
            who = label_of(best[0])
            out.append(dict(kind="who", title=f"{who} reviewers could lose out", source="data",
                            text=f"{who} reviewers use {quoted} in {round(best[1] * 100)}% of their reviews, against {round(overall * 100)}% overall. "
                                 f"Those words pull the other way from this tweak, so it may suit this group less ({best[2]} reviews).",
                            insight=sci.insight_key(rec["product_id"], rec["property"], rec["direction"])))
    return out


def _risks(product: Product, a: dict, recs: list[dict], reviews: list[dict], tone_flags: list[dict]) -> list[dict]:
    out: list[dict] = []
    for r in recs:
        about = f"{r['label']} ({r['direction']})"
        for c in r["cautions"]:
            out.append(dict(kind="formulation", title=f"{about}: formulation check", text=c["text"], source=RULE_OF_THUMB, insight=r["key"]))
        for t in r["tradeoffs"][:1]:
            out.append(dict(kind="tradeoff", title=f"{about}: may cost “{t['term']}”", source="data", insight=r["key"],
                            text=f"Reviews that say “{t['term']}” ({round(t['prevalence'] * 100)}% of reviews) average {t['avg_with']:.1f} stars against {t['avg_without']:.1f} without it. "
                                 f"This tweak moves the formula the other way from that word."))
        for k in _segment_risk(reviews, dict(r, product_id=product.id)):
            if not any(o["title"] == k["title"] for o in out):  # the same group often loses out on several tweaks: say it once
                out.append(k)
        if r["confidence"]["level"] != "High":
            out.append(dict(kind="confidence", title=f"{about}: {r['confidence']['level'].lower()} confidence", source="data", insight=r["key"],
                            text=f"The evidence score is {r['confidence']['score']} out of 100. Treat this as a hypothesis for a bench or panel test, not a decision."))
    out += tone_flags  # skin-tone check: who the pooled numbers may hide
    for u in a["unmapped"]:
        out.append(dict(kind="gap", title=f"“{u['term']}” is outside the four levers", source="data",
                        text=f"{round(u['prevalence'] * 100)}% of reviews use “{u['term']}” and those reviews average {abs(u['gap']):.1f} stars lower, but the vocabulary links it to none of "
                             f"viscosity, oil phase, fragrance or pH. A formula tweak here may not fix it; it may need a different ingredient or a claim change."))
    out.append(dict(kind="method", title="These are associations, not causes", source="data",
                    text=f"The tweaks come from how review words relate to star ratings across {a['reviews']} reviews. People who say “heavy” rate lower, but that does not prove the oil phase caused it. "
                         "Confirm each tweak in a bench trial and a consumer panel."))
    out.append(dict(kind="method", title="Prototype data", source="data",
                    text="Every consumer, review and rating in Glow Lab is fictional mock data made for this prototype. Do not use this brief for real decisions."))
    return out


# --------------------------------------------------------------------------- the brief
def build(db: Session, product_id: int, refresh: bool = False) -> dict:
    product = db.get(Product, product_id)
    a = fm.analyse(db, product_id, None)
    base = dict(product=dict(id=product.id, name=product.name, category=product.category), generated_at=utcnow().isoformat(timespec="seconds") + "Z",
                sections=[dict(id="needs", label="Top consumer needs"), dict(id="evidence", label="The evidence"),
                          dict(id="tweaks", label="Recommended formula tweaks"), dict(id="risks", label="The risks")])
    if a is None:
        return dict(base, enough_data=False, reviews=0, notice=f"{product.name} has fewer than {fm.MIN_REVIEWS} reviews, so there is not enough to write a brief.",
                    meta=_overall_meta([]), needs=[], working_well=[], ratings=None, words=[], recommendations=[], risks=[], summary="")

    formula = fm.formula(db, product_id, None, refresh)
    themes = th.themes(db, product_id, None, refresh)
    needs, working, needs_kind = _needs(themes)

    recs = formula["recommendations"]
    decisions = sci.decisions_for(db, [sci.insight_key(product_id, r["property"], r["direction"]) for r in recs])
    recs = [dict(r, key=k, **decisions[k]) for r in recs for k in [sci.insight_key(product_id, r["property"], r["direction"])]]

    parts = [_part_meta("Consumer needs", themes["meta"]), _part_meta("Tweak wording and summary", formula["meta"])]
    ratings = _ratings(db, product_id)
    reviews = [c for c in load_comments(db, product_id) if c["kind"] in ("review", "diary_review")]
    tone_check = fairness.check(db, product_id, reviews, a)
    return dict(
        base, enough_data=True, reviews=a["reviews"], avg_rating=a["avg_rating"], summary=formula.get("summary", ""),
        needs=needs, needs_kind=needs_kind, working_well=working, themes_analysed=themes.get("analysed"), protect=a["protect"], ratings=ratings,
        words=_word_rows(recs, a["unmapped"]), recommendations=recs, unmapped_note=formula.get("unmapped_note", ""),
        risks=_risks(product, a, recs, reviews, tone_check["flags"]), fairness=tone_check, meta=_overall_meta(parts),
        sections_meta=dict(needs=parts[0], tweaks=parts[1]),
    )
