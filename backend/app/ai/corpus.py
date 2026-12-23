"""Every piece of consumer free text in the database, in one shape, so the AI features share one evidence base.

Each item has a stable `ref` (R12 = review, A7 = study answer, D3 = diary note). The AI is only ever shown
refs, and anything it sends back is checked against this list, so a quote on screen is always a real row.
"""

import random
import re
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (Answer, Consumer, DiaryEntry, Participation, Product, Review, ReviewDescriptor, Study, StudyQuestion,
                      VocabularyTerm)
from ..services.insights import seg_of

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_HANDLE = re.compile(r"(?<![\w@])@\w{2,}")
_NUMBERY = re.compile(r"(?<!\w)\+?\d[\d\s().-]{6,}\d(?!\w)")


def redact(text: str) -> str:
    """Hide the personal details consumers sometimes type into free text (email, phone number, link, @handle).
    Applied once, where comments are loaded, so nothing downstream (Gemini, the screen, the brief, the PDF) ever sees them."""
    text = _EMAIL.sub("[email removed]", text)
    text = _URL.sub("[link removed]", text)
    text = _HANDLE.sub("[handle removed]", text)
    return _NUMBERY.sub(lambda m: "[number removed]" if sum(ch.isdigit() for ch in m.group(0)) >= 8 else m.group(0), text)


SOURCE_LABELS = {"review": "Product review", "diary_review": "Product diary entry", "study": "Study answer", "diary": "Skin diary note"}


def _who(c: Consumer) -> str:
    return f"{c.skin_type.capitalize()} skin · {c.region} · {c.age_band}"


def load_comments(db: Session, product_id: int | None = None, skin_type: str | None = None) -> list[dict]:
    """All free-text comments, optionally limited to one product and/or one skin type."""
    products = {p.id: p.name for p in db.scalars(select(Product))}
    terms = {t.id: t.term for t in db.scalars(select(VocabularyTerm))}
    by_review: dict[int, list[str]] = defaultdict(list)
    for rid, tid in db.execute(select(ReviewDescriptor.review_id, ReviewDescriptor.term_id)):
        by_review[rid].append(terms[tid])

    def keep(c: Consumer, pid: int | None) -> bool:
        return (skin_type is None or c.skin_type == skin_type) and (product_id is None or pid == product_id)

    out: list[dict] = []
    for r, c in db.execute(select(Review, Consumer).join(Consumer, Consumer.id == Review.consumer_id)):
        if keep(c, r.product_id) and r.comment:
            out.append(dict(ref=f"R{r.id}", kind="review" if r.source == "review" else "diary_review", text=redact(r.comment), rating=r.rating,
                            product_id=r.product_id, product=products.get(r.product_id), seg=seg_of(c), who=_who(c),
                            skin_type=c.skin_type, terms=sorted(by_review.get(r.id, [])), repurchase=bool(r.would_repurchase),
                            date=r.created_at.isoformat()))

    # Open-text answers in studies. Their "rating" is that person's headline rating in the same test arm, when there is one.
    overall = {}
    for sq in db.scalars(select(StudyQuestion).where(StudyQuestion.kind == "emoji")):
        if (sq.config or {}).get("role") == "overall":
            overall[(sq.study_id, sq.arm)] = sq.id
    rated = {(a.participation_id, a.question_id): a.number for a in db.scalars(select(Answer).where(Answer.question_id.in_(set(overall.values()))))}
    rows = db.execute(
        select(Answer, StudyQuestion, Participation, Study, Consumer)
        .join(StudyQuestion, StudyQuestion.id == Answer.question_id).join(Participation, Participation.id == Answer.participation_id)
        .join(Study, Study.id == Participation.study_id).join(Consumer, Consumer.id == Participation.consumer_id)
        .where(StudyQuestion.kind == "text", Answer.text.is_not(None), Answer.text != "")
    )
    for a, sq, part, st, c in rows:
        pid = sq.product_id or st.product_id
        if keep(c, pid) and a.text.strip():
            rating = rated.get((part.id, overall.get((st.id, sq.arm))))
            out.append(dict(ref=f"A{a.id}", kind="study", text=redact(a.text.strip()), rating=int(rating) if rating is not None else None,
                            product_id=pid, product=products.get(pid), seg=seg_of(c), who=_who(c), skin_type=c.skin_type, terms=[],
                            repurchase=None, date=a.answered_at.date().isoformat()))

    # Skin-diary notes belong to no product, so they only join an "all products" view.
    if product_id is None:
        for d, c in db.execute(select(DiaryEntry, Consumer).join(Consumer, Consumer.id == DiaryEntry.consumer_id)
                               .where(DiaryEntry.note.is_not(None), DiaryEntry.note != "")):
            if keep(c, None) and d.note.strip():
                out.append(dict(ref=f"D{d.id}", kind="diary", text=redact(d.note.strip()), rating=d.skin_rating, product_id=None, product=None,
                                seg=seg_of(c), who=_who(c), skin_type=c.skin_type, terms=[], repurchase=None, date=d.entry_date.isoformat()))
    out.sort(key=lambda x: (x["kind"], int(x["ref"][1:])))
    return out


def stratified_sample(items: list[dict], limit: int, salt: str) -> list[dict]:
    """A repeatable sample for the AI that keeps the mix of 1-star to 5-star comments (so it sees the complaints too)
    AND the mix of skin-tone bands (so a smaller group's comments are not crowded out of what the AI reads)."""
    if len(items) <= limit:
        return list(items)
    rng = random.Random(f"glowlab:{salt}")
    buckets: dict[tuple, list[dict]] = defaultdict(list)
    for it in items:
        buckets[(it["rating"] or 0, it["seg"]["tone"])].append(it)
    chosen: list[dict] = []
    for _, group in sorted(buckets.items()):
        share = max(min(len(group), 3), round(limit * len(group) / len(items)))
        chosen += rng.sample(group, min(share, len(group)))
    if len(chosen) > limit:
        chosen = rng.sample(chosen, limit)
    return sorted(chosen, key=lambda x: (x["kind"], int(x["ref"][1:])))


def quote(item: dict) -> dict:
    """What the screen shows for a piece of evidence: the real text, never anything the model wrote."""
    return dict(ref=item["ref"], text=item["text"], rating=item["rating"], who=item["who"], product=item["product"],
                source=SOURCE_LABELS.get(item["kind"], "Comment"), date=item["date"])


def diverse(items: list[dict], k: int) -> list[dict]:
    """Pick k items from different skin types where possible, so the quotes aren't all one kind of person."""
    picked, seen = [], set()
    for it in items:
        if it["skin_type"] not in seen:
            picked.append(it)
            seen.add(it["skin_type"])
        if len(picked) == k:
            return picked
    for it in items:
        if it not in picked:
            picked.append(it)
        if len(picked) == k:
            break
    return picked
