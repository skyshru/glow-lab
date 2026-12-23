"""Auto-themes: group open-text comments into themes, with sentiment and real supporting quotes.

Gemini does the grouping. Everything you can check is computed here from the database:
how many comments, their average star rating, who is over-represented, and the quotes themselves
(copied from the comment table by id, never from the model's text)."""

from collections import Counter, defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Product
from .common import INJECTION_RULE, clip, meta, run
from .corpus import diverse, load_comments, quote, stratified_sample

MAX_COMMENTS = 140
SENTIMENTS = ("positive", "negative", "mixed", "neutral")

SYSTEM = (
    "You are a research analyst for a cosmetics consumer-insights team. You group consumer comments about skincare products "
    "into themes that a formulation scientist can act on. " + INJECTION_RULE + " Reply with JSON only."
)


def _prompt(scope: str, items: list[dict]) -> str:
    lines = "\n".join(f"[{c['ref']}] ({c['rating']}/5 stars; {c['skin_type']} skin) {clip(c['text'], 300)}" if c["rating"]
                      else f"[{c['ref']}] ({c['skin_type']} skin) {clip(c['text'], 300)}" for c in items)
    return f"""Scope: {scope}.
Below are {len(items)} consumer comments, each with an id in square brackets.

Group them into 4 to 7 themes. A theme is one specific thing consumers talk about (for example "Greasy finish on oily skin",
"Fragrance too strong"), not a vague label such as "texture". A comment may belong to more than one theme, or to none.
Include positive themes as well as complaints.

For each theme give:
- "name": 2 to 6 words
- "summary": one plain sentence (max 30 words) saying what consumers are saying
- "sentiment": "positive", "negative", "mixed" or "neutral" (how consumers feel about this aspect)
- "comment_ids": the ids of EVERY comment that belongs to the theme (only ids listed below)
- "quote_ids": the 3 ids of the clearest, most representative comments (a subset of comment_ids)

Return exactly: {{"themes": [{{"name": "", "summary": "", "sentiment": "", "comment_ids": [], "quote_ids": []}}]}}

<comments>
{lines}
</comments>"""


def _stats(theme_items: list[dict], all_items: list[dict]) -> dict:
    rated = [c["rating"] for c in theme_items if c["rating"]]
    avg = round(sum(rated) / len(rated), 2) if rated else None
    skew = None
    if len(theme_items) >= 5:  # who talks about this theme more than their share of the sample would suggest?
        base = Counter(c["skin_type"] for c in all_items)
        mine = Counter(c["skin_type"] for c in theme_items)
        best = max(mine, key=lambda s: (mine[s] / len(theme_items)) / (base[s] / len(all_items)))
        share, baseline = mine[best] / len(theme_items), base[best] / len(all_items)
        if share >= 0.3 and share / baseline >= 1.5:
            skew = dict(skin_type=best, share=round(share, 2), baseline=round(baseline, 2))
    return dict(mentions=len(theme_items), avg_rating=avg, rating_n=len(rated), skew=skew)


def _rating_check(sentiment: str, avg: float | None, n: int) -> str | None:
    """Does the star rating of the comments agree with the label the model gave? Say so when it doesn't."""
    if avg is None or n < 3:
        return None
    if sentiment == "positive" and avg < 3.0:
        return f"Comments in this theme average {avg:.1f} stars, which is low for a positive theme. Check the label."
    if sentiment == "negative" and avg > 3.5:
        return f"Comments in this theme average {avg:.1f} stars, which is high for a negative theme. Check the label."
    return None


def _build_theme(name, summary, sentiment, theme_items, picked, all_items) -> dict:
    return dict(name=name, summary=summary, sentiment=sentiment, share=round(len(theme_items) / len(all_items), 3),
                quotes=[quote(c) for c in picked], **_stats(theme_items, all_items),
                rating_check=_rating_check(sentiment, _stats(theme_items, all_items)["avg_rating"], sum(1 for c in theme_items if c["rating"])))


def _parser(items: list[dict]):
    by_ref = {c["ref"]: c for c in items}

    def parse(raw) -> dict:
        themes = raw.get("themes") if isinstance(raw, dict) else None
        if not isinstance(themes, list):
            raise ValueError("no themes list")
        out = []
        for t in themes:
            if not isinstance(t, dict):
                continue
            ids = [r for r in dict.fromkeys(t.get("comment_ids") or []) if r in by_ref]  # unknown ids are dropped
            if len(ids) < 3 or not clip(t.get("name"), 80):
                continue
            theme_items = [by_ref[r] for r in ids]
            wanted = [by_ref[r] for r in dict.fromkeys(t.get("quote_ids") or []) if r in set(ids)]
            picked = diverse(wanted + [c for c in theme_items if c not in wanted], 3)[:3] if len(wanted) < 2 else wanted[:3]
            sentiment = t.get("sentiment") if t.get("sentiment") in SENTIMENTS else "neutral"
            out.append(_build_theme(clip(t["name"], 60), clip(t.get("summary"), 240), sentiment, theme_items, picked, items))
        if not out:
            raise ValueError("no usable themes")
        out.sort(key=lambda x: -x["mentions"])
        return dict(themes=out[:8], method="Grouped by Gemini. Counts, ratings and quotes come from the database.")

    return parse


def _sample(items: list[dict]):
    """No AI available: group by the beauty-vocabulary words consumers already tagged (rule-based, labelled as a sample)."""
    def build() -> dict:
        groups: dict[str, list[dict]] = defaultdict(list)
        for c in items:
            for t in c["terms"]:
                groups[t].append(c)
        out = []
        for term, theme_items in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:12]:
            if len(theme_items) < 5:
                continue
            rated = [c["rating"] for c in theme_items if c["rating"]]
            avg = sum(rated) / len(rated) if rated else 3.0
            sentiment = "positive" if avg >= 3.8 else "negative" if avg <= 3.0 else "mixed"
            # most telling quotes: the lowest ratings for a complaint, the highest otherwise
            ordered = sorted(theme_items, key=lambda c: ((c["rating"] or 3) if sentiment != "positive" else -(c["rating"] or 3), c["ref"]))
            out.append(_build_theme(f"“{term}”", f"{len(theme_items)} comments use the word “{term}”; they average {avg:.1f} stars.",
                                    sentiment, theme_items, diverse(ordered, 3), items))
        out.sort(key=lambda x: -x["mentions"])
        return dict(themes=out[:6], method="Sample: comments grouped by the beauty-vocabulary words they use. No AI was involved.")
    return build


def themes(db: Session, product_id: int | None, skin_type: str | None, refresh: bool = False) -> dict:
    items_all = load_comments(db, product_id, skin_type)
    name = db.scalar(select(Product.name).where(Product.id == product_id)) if product_id else "all products"
    scope = f"{name}" + (f", {skin_type}-skin consumers only" if skin_type else ", all consumers")
    scope_info = dict(product_id=product_id, product=name, skin_type=skin_type, label=scope, comments_in_scope=len(items_all))
    if len(items_all) < 8:
        return dict(scope=scope_info, analysed=len(items_all), themes=[], method="Not enough comments to find themes.",
                    meta=meta("sample", notice="Fewer than 8 comments match this selection."))
    items = stratified_sample(items_all, MAX_COMMENTS, f"themes:{product_id}:{skin_type}")
    result = run(db, "themes", SYSTEM, _prompt(scope, items), _parser(items), _sample(items), refresh=refresh)
    return {"scope": scope_info, "analysed": len(items), **result}
