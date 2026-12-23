"""Study Builder: templates, validation, saving drafts, publishing to an audience, closing."""

import math
import secrets

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import question_bank as qb
from ..models import Consumer, Participation, Product, Study, StudyQuestion, VocabularyTerm
from ..regions import AGE_BANDS, REGION_GROUPS, SKIN_TYPES
from ..schemas.insights import AudienceIn, DraftIn, StudyIn
from ..seed.studies import add_study_questions


def products(db: Session) -> list[dict]:
    return [dict(id=p.id, slug=p.slug, name=p.name, category=p.category) for p in db.scalars(select(Product).order_by(Product.id))]


def templates() -> list[dict]:
    return qb.TEMPLATES


def make_draft(db: Session, template_id: str, body: DraftIn) -> dict:
    """Build the starting questions for a template. Nothing is saved yet: the specialist edits, then saves."""
    definitions = {t.term: t.definition for t in db.scalars(select(VocabularyTerm))}

    def product(pid):
        p = db.get(Product, pid) if pid else None
        if p is None:
            raise HTTPException(422, "Please choose a product.")
        return p

    if template_id == "survey":
        p = product(body.product_id)
        return qb.survey_template(p.category, p.name, definitions, p.id)
    if template_id == "blind_test":
        chosen = [product(body.product_id)] + ([product(body.product_b_id)] if body.product_b_id else [])
        if len(chosen) == 2 and chosen[0].id == chosen[1].id:
            raise HTTPException(422, "Choose two different products to compare.")
        codes = set()
        while len(codes) < len(chosen):
            codes.add(str(100 + secrets.randbelow(900)))  # neutral 3-digit codes
        samples = [dict(code=c, category=p.category, product_id=p.id, name=p.name) for c, p in zip(sorted(codes), chosen)]
        return qb.blind_template(samples, definitions)
    if template_id == "ab_concept":
        if not (body.concept_a and body.concept_b):
            raise HTTPException(422, "Please describe both concepts.")
        return qb.ab_template(body.concept_a.model_dump(), body.concept_b.model_dump())
    raise HTTPException(404, "Unknown template")


# ----------------------------------------------------------------------------- validation
def _clean(text, limit):
    return (text or "").strip()[:limit]


def normalise_question(q) -> dict:
    cfg, bad = dict(q.config or {}), lambda msg: HTTPException(422, msg)
    out = {}
    if q.kind == "emoji":
        options = cfg.get("options") or qb.FACES
        if not 3 <= len(options) <= 7:
            raise bad("A face rating needs 3 to 7 faces.")
        out["options"] = [dict(value=i, emoji=_clean(o.get("emoji"), 8) or qb.FACES[min(i - 1, 4)]["emoji"],
                               label=_clean(o.get("label"), 40) or f"Option {i}") for i, o in enumerate(options, start=1)]
    elif q.kind == "slider":
        out.update(min=0, max=10, step=1, min_label=_clean(cfg.get("min_label"), 40), max_label=_clean(cfg.get("max_label"), 40))
        if cfg.get("formula_direction") in (1, -1) and q.formula_property:
            out["formula_direction"] = cfg["formula_direction"]
    elif q.kind in ("single", "multi"):
        options, seen = [], set()
        for o in cfg.get("options") or []:
            label = _clean(o.get("label"), 80)
            if not label:
                continue
            value = _clean(o.get("value"), 40) or qb.slugify(label)
            while value in seen:
                value += "_"
            seen.add(value)
            options.append(dict(value=value, label=label, **({"hint": _clean(o["hint"], 200)} if o.get("hint") else {})))
        if not (2 <= len(options) <= (16 if q.kind == "multi" else 8)):
            raise bad("A choice question needs between 2 and " + ("16" if q.kind == "multi" else "8") + " options.")
        out["options"] = options
        if q.kind == "multi":
            out["max_select"] = max(1, min(int(cfg.get("max_select") or 4), len(options)))
    else:
        out["max_length"] = max(50, min(int(cfg.get("max_length") or 600), 2000))
    if cfg.get("role") in qb.ROLES and q.kind in ("emoji", "single"):
        out["role"] = cfg["role"]
    return dict(kind=q.kind, prompt=_clean(q.prompt, 240), help_text=_clean(q.help_text, 240) or None,
                required=bool(q.required) if q.kind != "text" else bool(q.required), config=out,
                formula_property=q.formula_property if q.kind == "slider" else None,
                arm=_clean(q.arm, 40) or None, product_id=q.product_id)


def _write_questions(db: Session, study: Study, body: StudyIn) -> None:
    questions = [normalise_question(q) for q in body.questions]
    if not any(q["required"] for q in questions):
        raise HTTPException(422, "At least one question must be required.")
    db.execute(delete(StudyQuestion).where(StudyQuestion.study_id == study.id))
    db.flush()
    add_study_questions(db, study.id, questions)  # list order = position, so drag-and-drop order is what's saved
    study.est_minutes = max(1, math.ceil(len(questions) * 0.45))


def _apply(study: Study, body: StudyIn):
    study.title = _clean(body.title, 120)
    study.public_title = _clean(body.public_title, 120) or None
    study.description = _clean(body.description, 400)
    study.kind = body.kind
    study.settings = body.settings or {}


def create_study(db: Session, body: StudyIn) -> Study:
    study = Study(title="x", description="", status="draft")
    _apply(study, body)
    db.add(study)
    db.flush()
    pids = {q.product_id for q in body.questions if q.product_id}
    study.product_id = next(iter(pids)) if len(pids) == 1 else None
    _write_questions(db, study, body)
    db.commit()
    return study


def update_study(db: Session, study: Study, body: StudyIn) -> Study:
    if study.status != "draft":
        raise HTTPException(409, "Only drafts can be edited. This study is already published.")
    _apply(study, body)
    pids = {q.product_id for q in body.questions if q.product_id}
    study.product_id = next(iter(pids)) if len(pids) == 1 else None
    _write_questions(db, study, body)
    db.commit()
    return study


def get_study_or_404(db: Session, study_id: int) -> Study:
    study = db.get(Study, study_id)
    if study is None:
        raise HTTPException(404, "Study not found")
    return study


def study_detail(db: Session, study: Study) -> dict:
    qs = db.scalars(select(StudyQuestion).where(StudyQuestion.study_id == study.id).order_by(StudyQuestion.position)).all()
    return dict(
        id=study.id, title=study.title, public_title=study.public_title, description=study.description, kind=study.kind,
        status=study.status, settings=study.settings or {}, est_minutes=study.est_minutes,
        questions=[dict(kind=q.kind, prompt=q.prompt, help_text=q.help_text, required=q.required, config=q.config,
                        formula_property=q.formula_property, arm=q.arm, product_id=q.product_id) for q in qs],
    )


def list_studies(db: Session) -> list[dict]:
    counts = {sid: dict(zip(("invited", "started", "completed"), (inv, st or 0, done or 0))) for sid, inv, st, done in db.execute(
        select(Participation.study_id, func.count(),
               func.sum(Participation.status != "invited"), func.sum(Participation.status == "completed"))
        .group_by(Participation.study_id))}
    nq = dict(db.execute(select(StudyQuestion.study_id, func.count()).group_by(StudyQuestion.study_id)).all())
    names = {p.id: p.name for p in db.scalars(select(Product))}
    out = []
    for s in db.scalars(select(Study).order_by(Study.id.desc())):
        out.append(dict(
            id=s.id, title=s.title, public_title=s.public_title, kind=s.kind, status=s.status,
            product_name=names.get(s.product_id), questions=nq.get(s.id, 0), created_at=s.created_at,
            **counts.get(s.id, dict(invited=0, started=0, completed=0)),
        ))
    return out


# ----------------------------------------------------------------------------- audience, publish, close
def _audience_query(body: AudienceIn):
    q = select(Consumer)
    if body.skin_types:
        q = q.where(Consumer.skin_type.in_([s for s in body.skin_types if s in SKIN_TYPES]))
    if body.age_bands:
        q = q.where(Consumer.age_band.in_([a for a in body.age_bands if a in AGE_BANDS]))
    if body.regions:
        cities = [c for g in body.regions if g in REGION_GROUPS for c in REGION_GROUPS[g][1]]
        q = q.where(Consumer.region.in_(cities))
    return q


def audience_count(db: Session, body: AudienceIn) -> int:
    return db.scalar(select(func.count()).select_from(_audience_query(body).subquery())) or 0


def publish(db: Session, study: Study, body: AudienceIn) -> dict:
    if study.status != "draft":
        raise HTTPException(409, "This study is already published.")
    n_questions = db.scalar(select(func.count()).select_from(StudyQuestion).where(StudyQuestion.study_id == study.id)) or 0
    if n_questions == 0:
        raise HTTPException(422, "Add at least one question before publishing.")
    consumers = db.scalars(_audience_query(body)).all()
    if not consumers:
        raise HTTPException(422, "No consumers match that audience. Widen the audience and try again.")
    have = set(db.scalars(select(Participation.consumer_id).where(Participation.study_id == study.id)))
    for c in consumers:
        if c.id not in have:
            db.add(Participation(study_id=study.id, consumer_id=c.id, status="invited"))
    study.status = "live"
    study.settings = {**(study.settings or {}), "audience": body.model_dump()}
    db.commit()
    return dict(id=study.id, status=study.status, invited=len(consumers))


def close(db: Session, study: Study) -> dict:
    if study.status != "live":
        raise HTTPException(409, "Only live studies can be closed.")
    study.status = "closed"
    db.commit()
    return dict(id=study.id, status=study.status)


def delete_draft(db: Session, study: Study) -> None:
    if study.status != "draft":
        raise HTTPException(409, "Only drafts can be deleted.")
    db.delete(study)
    db.commit()
