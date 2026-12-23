"""Skin-tone check: does what the Insight Brief says for "all reviewers" hold across skin-tone bands?

Pooled numbers are weighted towards whoever is most numerous (medium tones are about half the reviews), so a problem that mostly
affects a smaller group can hide in the average. This looks for four things and reports each plainly, with its numbers:
  1. who is in the sample (a band with under 20% of the reviews),
  2. a band that rates the product clearly differently (0.3 stars or more from everyone else),
  3. a formula tweak the evidence points in OPPOSITE directions for in two bands, or a different first lever,
  4. words used far more in one band (20 points or more), which a pooled prevalence of, say, 14% would hide.
Bands are the Fitzpatrick types grouped as Light (I-II), Medium (III-IV) and Deep (V-VI). This is a screening check on small groups, not
a significance test: it says "look here", and every flag says how many reviews it rests on.
"""

from collections import defaultdict

from sqlalchemy.orm import Session

from ..regions import TONE_BANDS
from . import formula as fm

MIN_BAND = 60          # fewer reviews than this in a band and we do not compare it (too noisy)
THIN_SHARE = 0.20      # a band under this share of the reviews is "thinly represented"
RATING_GAP = 0.3       # stars
WORD_SPREAD = 0.20     # 20 percentage points between the most and least using band
MIN_WORD_SHARE = 0.08  # ignore words almost nobody says


def _pct(x: float) -> str:
    return f"{round(x * 100)}%"


def check(db: Session, product_id: int, reviews: list[dict], base: dict) -> dict:
    """`reviews` are this product's reviews; `base` is the all-reviewer analysis from formula.analyse."""
    n_all = len(reviews)
    by_band = {t: [r for r in reviews if r["seg"]["tone"] == t] for t in TONE_BANDS}
    bands, flags = [], []
    for t, (label, _) in TONE_BANDS.items():
        rs = by_band[t]
        rest = [r["rating"] for b, other in by_band.items() if b != t for r in other]
        avg = sum(r["rating"] for r in rs) / len(rs) if rs else None
        rest_avg = sum(rest) / len(rest) if rest else None
        bands.append(dict(tone=t, label=label, n=len(rs), share=round(len(rs) / n_all, 3) if n_all else 0, avg=round(avg, 2) if avg is not None else None,
                          enough=len(rs) >= MIN_BAND))
        if n_all and len(rs) / n_all < THIN_SHARE:
            flags.append(dict(kind="fairness", title=f"{label} reviewers are thinly represented", source="data",
                              text=f"Only {_pct(len(rs) / n_all)} of the reviews ({len(rs)} of {n_all}) come from {label} skin, so the pooled results lean towards the other bands "
                                   f"and findings for this group are less certain."))
        if avg is not None and rest_avg is not None and len(rs) >= MIN_BAND and abs(avg - rest_avg) >= RATING_GAP:
            word = "lower" if avg < rest_avg else "higher"
            flags.append(dict(kind="fairness", title=f"{label} reviewers rate this product {abs(avg - rest_avg):.1f} stars {word}", source="data",
                              text=f"{label} reviewers average {avg:.2f} stars ({len(rs)} reviews) against {rest_avg:.2f} for everyone else. "
                                   f"The all-reviewer average of {base['avg_rating']:.2f} hides this" + (", so check what is driving it before choosing a tweak." if avg < rest_avg else ".")))

    # 3. do the tweaks agree across bands?
    per_band: dict[str, dict] = {}
    for t in TONE_BANDS:
        if len(by_band[t]) >= MIN_BAND:
            a = fm.analyse(db, product_id, None, tone=t, reviews=by_band[t])
            if a:
                per_band[t] = {r["property"]: r for r in a["recommendations"]}
    overall = {r["property"]: r for r in base["recommendations"]}
    label_of = {t: lab for t, (lab, _) in TONE_BANDS.items()}
    for prop in fm.PROPS:
        dirs = {t: recs[prop]["direction"] for t, recs in per_band.items() if prop in recs}
        if len(set(dirs.values())) > 1:
            up = [label_of[t] for t, d in dirs.items() if d == "increase"]
            down = [label_of[t] for t, d in dirs.items() if d == "decrease"]
            flags.append(dict(kind="fairness", title=f"{fm.PROPS[prop]['label']}: the evidence points opposite ways by skin tone", source="data",
                              text=f"For {', '.join(up)} reviewers the evidence points to raising {fm.PROPS[prop]['label'].lower()}; for {', '.join(down)} reviewers, lowering it "
                                   f"(each group has {MIN_BAND}+ reviews). A single change could help one group and hurt the other: test it with both before adopting it.",
                              insight=f"{product_id}:{prop}:{overall[prop]['direction']}" if prop in overall else None))
    if overall and per_band:
        top_all = base["recommendations"][0]
        differ = []
        for t, recs in per_band.items():
            if recs:
                best = max(recs.values(), key=lambda r: r["confidence"]["score"])
                if best["property"] != top_all["property"]:
                    differ.append(f"{label_of[t]}: {best['label'].lower()}, score {best['confidence']['score']} from {len(by_band[t])} reviews")
        if differ:
            flags.append(dict(kind="fairness", title="The first lever to try differs by skin tone", source="data",
                              text=f"Across all reviewers the strongest tweak is {top_all['label'].lower()} (score {top_all['confidence']['score']} from {n_all} reviews). "
                                   f"For some bands a different property comes first: {'; '.join(differ)}. Treat the order as a starting point, not a verdict."))

    # 4. words used much more by one band
    terms = defaultdict(lambda: defaultdict(int))
    for r in reviews:
        for w in set(r["terms"]):
            terms[w][r["seg"]["tone"]] += 1
    eligible = [t for t in TONE_BANDS if len(by_band[t]) >= MIN_BAND]
    skewed = []
    for w, counts in terms.items():
        if len(eligible) < 2 or sum(counts.values()) / n_all < MIN_WORD_SHARE:
            continue
        share = {t: counts.get(t, 0) / len(by_band[t]) for t in eligible}
        hi, lo = max(share, key=share.get), min(share, key=share.get)
        if share[hi] - share[lo] >= WORD_SPREAD:
            overall_share = sum(counts.values()) / n_all
            skewed.append((share[hi] - share[lo], w, hi, lo, share, overall_share))
    for spread, w, hi, lo, share, overall_share in sorted(skewed, reverse=True)[:3]:
        parts = ", ".join(f"{_pct(share[t])} of {label_of[t]}" for t in eligible)
        flags.append(dict(kind="fairness", title=f"“{w}” is mostly a {label_of[hi]} reviewers' complaint" if (w in {u['term'] for u in base['unmapped']}) else f"“{w}” is used very differently by skin tone",
                          source="data",
                          text=f"“{w}” appears in {parts} reviews: {_pct(overall_share)} overall hides a {round(spread * 100)}-point gap. "
                               f"{'The vocabulary links it to no formula property, so none of the four tweaks addresses it.' if w in {u['term'] for u in base['unmapped']} else 'Tweaks built on the pooled numbers weigh it by the overall share.'}"))
    return dict(bands=bands, flags=flags, min_band=MIN_BAND,
                note=f"Skin-tone bands group Fitzpatrick types I-VI (self-reported in the mock data). Bands with fewer than {MIN_BAND} reviews are not compared. "
                     "This is a screening check, not a significance test.")
