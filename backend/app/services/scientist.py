"""The Scientist's insight board: every recommended formula tweak, and what the team decided about it.

An "insight" is one tweak the data points to, for example "Aqua Cushion Cream: lower the oil phase". The evidence
and the confidence score come from the same computed engine as the Voice-to-Formula screen (no AI is needed to
list them, so the board is instant and costs no Gemini quota). Decisions are saved in the `insight_status` table.
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..ai import formula as fm
from ..db import utcnow
from ..models import STATUSES, InsightStatus, Product

ROLES = ("consumer", "insights", "scientist")
STATUS_LABELS = {"new": "Not reviewed", "tested": "Tested", "adopted": "Adopted", "rejected": "Rejected"}
MAX_NOTE = 500
MAX_HISTORY = 50


class InsightGone(Exception):
    """The tweak named in a request is not one the data points to right now."""


def insight_key(product_id: int, prop: str, direction: str) -> str:
    return f"{product_id}:{prop}:{direction}"


def _item(product: Product, analysis: dict, rec: dict) -> dict:
    top = rec["drivers"][0] if rec["drivers"] else None
    return dict(
        key=insight_key(product.id, rec["property"], rec["direction"]),
        product=dict(id=product.id, name=product.name, category=product.category),
        property=rec["property"], label=rec["label"], direction=rec["direction"],
        headline=fm.template_text(rec)["headline"], current_text=rec["current_text"], trial_text=rec["trial_text"],
        confidence=dict(score=rec["confidence"]["score"], level=rec["confidence"]["level"]),
        reviews=analysis["reviews"],
        because=(dict(word=top["term"], prevalence=top["prevalence"], gap=top["gap"], avg_with=top["avg_with"], avg_without=top["avg_without"])
                 if top else None),
    )


def current_insights(db: Session, only_product: int | None = None) -> list[dict]:
    """Every tweak the data points to today, strongest first. Products with too few reviews contribute none."""
    out = []
    query = select(Product).order_by(Product.id)
    if only_product is not None:
        query = query.where(Product.id == only_product)  # saving one decision only needs that product analysed
    for product in db.scalars(query):
        a = fm.analyse(db, product.id, None)
        if a:
            out += [_item(product, a, r) for r in a["recommendations"]]
    out.sort(key=lambda i: (-i["confidence"]["score"], i["key"]))
    return out


def _decision(row: InsightStatus | None) -> dict:
    if row is None:
        return dict(status="new", status_label=STATUS_LABELS["new"], note=None, decided_by=None, updated_at=None, history=[])
    return dict(status=row.status, status_label=STATUS_LABELS[row.status], note=row.note, decided_by=row.decided_by,
                updated_at=row.updated_at.isoformat(timespec="seconds") + "Z", history=list(row.history or []))


def decisions_for(db: Session, keys: list[str]) -> dict[str, dict]:
    rows = {r.key: r for r in db.scalars(select(InsightStatus).where(InsightStatus.key.in_(keys)))} if keys else {}
    return {k: _decision(rows.get(k)) for k in keys}


def board(db: Session) -> dict:
    items = current_insights(db)
    rows = {r.key: r for r in db.scalars(select(InsightStatus))}
    for it in items:
        it.update(_decision(rows.get(it["key"])))
    live_keys = {it["key"] for it in items}
    # Decisions about a tweak the data no longer points to are kept, so nobody loses the record of what was tried.
    past = []
    products = {p.id: p for p in db.scalars(select(Product))}
    for k, r in rows.items():
        if k not in live_keys and r.status != "new":
            p = products.get(r.product_id)
            past.append(dict(key=k, product=dict(id=r.product_id, name=p.name if p else "Unknown product", category=p.category if p else ""),
                             property=r.property, label=fm.PROPS.get(r.property, {}).get("label", r.property), direction=r.direction,
                             headline=r.headline, confidence=dict(score=r.confidence, level=None), reviews=r.reviews, **_decision(r)))
    counts = {s: sum(1 for it in items if it["status"] == s) for s in STATUSES}
    product_list = [dict(id=p.id, name=p.name, category=p.category, insights=sum(1 for it in items if it["product"]["id"] == p.id))
                    for p in products.values()]
    return dict(items=items, past=past, counts=counts, total=len(items), products=product_list, statuses=[dict(id=s, label=STATUS_LABELS[s]) for s in STATUSES])


def set_status(db: Session, key: str, status: str, note: str | None, role: str | None) -> dict:
    """Save a decision. The server rebuilds the insight from the data (the browser only names it), then snapshots its headline."""
    if status not in STATUSES:
        raise ValueError("Status must be tested, adopted or rejected (or new, to clear it).")
    note = (note or "").strip()[:MAX_NOTE] or None
    role = role if role in ROLES else None
    item = next((i for i in current_insights(db, int(key.split(":")[0])) if i["key"] == key), None)
    for attempt in (1, 2):  # a second tab saving the same new insight at the same instant can win the insert: then update theirs
        row = db.scalar(select(InsightStatus).where(InsightStatus.key == key))
        if item is None and row is None:
            raise InsightGone("That tweak is no longer in the data.")
        if row is None:
            row = InsightStatus(key=key, product_id=item["product"]["id"], property=item["property"], direction=item["direction"],
                                headline=item["headline"][:300], confidence=item["confidence"]["score"], reviews=item["reviews"], history=[])
            db.add(row)
        elif item is not None:  # refresh the snapshot to what the evidence says at the time of this decision
            row.headline, row.confidence, row.reviews = item["headline"][:300], item["confidence"]["score"], item["reviews"]
        row.status, row.note, row.decided_by = status, note, role
        at = utcnow()
        row.history = (list(row.history or []) + [dict(status=status, note=note, by=role, at=at.isoformat(timespec="seconds") + "Z")])[-MAX_HISTORY:]
        row.updated_at = at
        try:
            db.commit()
            break
        except IntegrityError:
            db.rollback()
            if attempt == 2:
                raise
    return dict(key=key, **_decision(row))
