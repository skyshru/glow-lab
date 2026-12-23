"""Consumer-side logic: home, product-test answers, diary. Validation lives here so the router stays thin."""

import datetime as dt
import io
import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from ..db import DATA_DIR, utcnow
from ..models import Answer, Consumer, DiaryEntry, Participation, Product, Review, Study, StudyQuestion
from ..schemas.consumer import AnswerIn

UPLOAD_DIR = DATA_DIR / "uploads"
MAX_PHOTO_BYTES = 5 * 1024 * 1024
PHOTO_NAME = re.compile(r"^[0-9a-f]{32}\.(jpg|png|webp)$")
MAX_PHOTO_SIDE = 1600
Image.MAX_IMAGE_PIXELS = 40_000_000  # refuse "decompression bomb" files


# ----------------------------------------------------------------------------- consumer
def consumer_out(c: Consumer) -> dict:
    return dict(
        code=c.code, age_band=c.age_band, skin_type=c.skin_type, skin_tone=c.skin_tone, country=c.country, region=c.region,
        label=f"{c.skin_type.capitalize()} skin · {c.region} · {c.age_band}",
    )


def demo_profiles(db: Session) -> list[dict]:
    """A few varied fictional consumers to sign in as. Picked by trait, so they are stable between seeds."""
    wanted = [
        ("Oily skin in a humid city", Consumer.skin_type == "oily", Consumer.climate == "humid", Consumer.country == "India"),
        ("Dry skin in North India", Consumer.skin_type == "dry", Consumer.country == "India", Consumer.climate == "dry"),
        ("Sensitive skin", Consumer.skin_type == "sensitive", Consumer.country == "India"),
        ("Deep skin tone, abroad", Consumer.fitzpatrick >= 5, Consumer.country != "India"),
    ]
    out, seen = [], set()
    for title, *conds in wanted:
        # Stable: based on the seed data (products reviewed), not on studies, which specialists keep adding
        has_study = select(Review.consumer_id).group_by(Review.consumer_id).having(func.count(distinct(Review.product_id)) >= 2)
        c = db.scalars(select(Consumer).where(*conds, Consumer.id.in_(has_study)).order_by(Consumer.id)).first()
        if c and c.code not in seen:
            seen.add(c.code)
            out.append({**consumer_out(c), "title": title})
    return out


# ----------------------------------------------------------------------------- studies
def _study_card(db: Session, p: Participation) -> dict:
    study = db.get(Study, p.study_id)
    # Blind and concept tests must not reveal which product it is
    product = db.get(Product, study.product_id) if study.product_id and study.kind == "survey" else None
    total = db.scalar(select(func.count()).select_from(StudyQuestion).where(StudyQuestion.study_id == study.id)) or 0
    answered = db.scalar(select(func.count()).select_from(Answer).where(Answer.participation_id == p.id)) or 0
    return dict(
        participation_id=p.id, study_id=study.id, title=study.public_title or study.title, description=study.description,
        est_minutes=study.est_minutes, status=p.status, questions_total=total, questions_answered=answered,
        product=dict(slug=product.slug, name=product.name, category=product.category) if product else None,
    )


def own_participation(db: Session, consumer: Consumer, participation_id: int) -> Participation:
    p = db.get(Participation, participation_id)
    if p is None or p.consumer_id != consumer.id:
        raise HTTPException(404, "Study not found")
    return p


def participation_payload(db: Session, p: Participation) -> dict:
    questions = db.scalars(select(StudyQuestion).where(StudyQuestion.study_id == p.study_id).order_by(StudyQuestion.position)).all()
    answers = {
        a.question_id: dict(number=a.number, text=a.text, choices=a.choices, via_voice=a.via_voice)
        for a in db.scalars(select(Answer).where(Answer.participation_id == p.id))
    }
    study = db.get(Study, p.study_id)
    return dict(
        participation_id=p.id, status=p.status, study=_study_card(db, p), intro=study.description,
        questions=[dict(id=q.id, position=q.position, kind=q.kind, prompt=q.prompt, help_text=q.help_text,
                        required=q.required, config={k: v for k, v in q.config.items() if k not in ("role", "formula_direction")},
                        arm=q.arm) for q in questions],
        answers=answers,
    )


def validate_answer(q: StudyQuestion, a: AnswerIn) -> dict:
    """Check an answer against its question and return the columns to store."""
    cfg, bad = q.config, lambda msg: HTTPException(422, msg)
    if q.kind == "emoji":
        if a.number is None or a.number not in {o["value"] for o in cfg["options"]}:
            raise bad("Please pick one of the faces.")
        return dict(number=a.number, text=None, choices=None)
    if q.kind == "slider":
        if a.number is None or not cfg["min"] <= a.number <= cfg["max"]:
            raise bad(f"Please choose a value from {cfg['min']} to {cfg['max']}.")
        return dict(number=a.number, text=None, choices=None)
    values = {o["value"] for o in cfg.get("options", [])}
    if q.kind == "single":
        if not a.choices or len(a.choices) != 1 or a.choices[0] not in values:
            raise bad("Please pick one option.")
        return dict(number=None, text=None, choices=a.choices)
    if q.kind == "multi":
        picked = list(dict.fromkeys(a.choices or []))
        if not 1 <= len(picked) <= cfg.get("max_select", 4) or not set(picked) <= values:
            raise bad(f"Please pick between 1 and {cfg.get('max_select', 4)} options.")
        return dict(number=None, text=None, choices=picked)
    if q.kind == "text":
        text = (a.text or "").strip()
        if not text or len(text) > cfg.get("max_length", 600):
            raise bad(f"Please write between 1 and {cfg.get('max_length', 600)} characters.")
        return dict(number=None, text=text, choices=None)
    raise bad("Unknown question type.")


def save_answer(db: Session, p: Participation, question_id: int, a: AnswerIn) -> dict:
    if p.status == "completed":
        raise HTTPException(409, "This study is already complete. Thank you!")
    if db.get(Study, p.study_id).status != "live":
        raise HTTPException(409, "This study has closed. Thank you for taking part!")
    q = db.get(StudyQuestion, question_id)
    if q is None or q.study_id != p.study_id:
        raise HTTPException(404, "Question not found")
    values = validate_answer(q, a)
    row = db.scalar(select(Answer).where(Answer.participation_id == p.id, Answer.question_id == q.id))
    if row is None:
        row = Answer(participation_id=p.id, question_id=q.id)
        db.add(row)
    row.number, row.text, row.choices = values["number"], values["text"], values["choices"]
    row.via_voice = bool(a.via_voice and q.kind == "text")
    row.answered_at = utcnow()
    if p.status == "invited":
        p.status, p.started_at = "in_progress", utcnow()
    db.commit()
    return progress(db, p)


def progress(db: Session, p: Participation) -> dict:
    total = db.scalar(select(func.count()).select_from(StudyQuestion).where(StudyQuestion.study_id == p.study_id)) or 0
    answered = db.scalar(select(func.count()).select_from(Answer).where(Answer.participation_id == p.id)) or 0
    return dict(status=p.status, answered=answered, total=total)


def complete(db: Session, p: Participation) -> dict:
    required = db.scalars(select(StudyQuestion).where(StudyQuestion.study_id == p.study_id, StudyQuestion.required)).all()
    done = set(db.scalars(select(Answer.question_id).where(Answer.participation_id == p.id)))
    missing = [q.position for q in required if q.id not in done]
    if missing:
        raise HTTPException(422, f"Please answer question {', '.join(map(str, missing))} first.")
    if p.status != "completed":
        p.status, p.completed_at = "completed", utcnow()
        db.commit()
    card = _study_card(db, p)
    return dict(status=p.status, study_title=card["title"], product_name=card["product"]["name"] if card["product"] else None,
                answered=card["questions_answered"], total=card["questions_total"])


# ----------------------------------------------------------------------------- diary
def diary_out(e: DiaryEntry) -> dict:
    return dict(
        id=e.id, entry_date=e.entry_date, mood=e.mood, skin_rating=e.skin_rating, note=e.note,
        note_via_voice=e.note_via_voice,
        photo_url=f"/api/consumer/diary/photos/{e.photo_filename}" if e.photo_filename else None,
        photo_consent=e.photo_consent,
    )


def streak(days: set[dt.date], today: dt.date) -> int:
    day = today if today in days else today - dt.timedelta(days=1)
    n = 0
    while day in days:
        n += 1
        day -= dt.timedelta(days=1)
    return n


def diary_overview(db: Session, consumer: Consumer, today: dt.date) -> dict:
    entries = db.scalars(select(DiaryEntry).where(DiaryEntry.consumer_id == consumer.id).order_by(DiaryEntry.entry_date.desc())).all()
    return dict(
        today=diary_out(next(e for e in entries if e.entry_date == today)) if any(e.entry_date == today for e in entries) else None,
        streak=streak({e.entry_date for e in entries}, today),
        recent=[diary_out(e) for e in entries[:7]],
    )


def home(db: Session, consumer: Consumer, today: dt.date) -> dict:
    parts = db.scalars(select(Participation).join(Study).where(Participation.consumer_id == consumer.id, Study.status == "live")
                       .order_by(Participation.id)).all()
    order = {"in_progress": 0, "invited": 1, "completed": 2}
    cards = sorted((_study_card(db, p) for p in parts), key=lambda c: order[c["status"]])
    return dict(consumer=consumer_out(consumer), studies=cards, diary=diary_overview(db, consumer, today))


def _sniff_extension(head: bytes) -> str | None:
    """Decide the real file type from its first bytes, not from what the browser claims."""
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def _clean_photo(data: bytes, ext: str) -> bytes:
    """Re-encode the photo so no hidden metadata survives (GPS position, camera serial, timestamps) and it is a real image.
    The browser already does this before uploading; this makes the server safe even when called directly."""
    fmt = {"jpg": "JPEG", "png": "PNG", "webp": "WEBP"}[ext]
    try:
        with Image.open(io.BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im)  # apply the camera's rotation first, since the rotation tag is about to be dropped
            im.load()
            im.thumbnail((MAX_PHOTO_SIDE, MAX_PHOTO_SIDE))
            if fmt == "JPEG" and im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            out = io.BytesIO()
            im.save(out, fmt, **({"quality": 88} if fmt != "PNG" else {}))  # nothing like exif= is passed, so none is written
            return out.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(415, "That file doesn't look like a photo we can read. Please try a JPEG, PNG or WebP.")


async def store_photo(photo: UploadFile) -> str:
    data = await photo.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(413, "That photo is too big (5 MB maximum).")
    ext = _sniff_extension(data[:12])
    if ext is None:
        raise HTTPException(415, "Please upload a JPEG, PNG or WebP photo.")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"  # random: the original filename is never kept
    (UPLOAD_DIR / name).write_bytes(_clean_photo(data, ext))
    return name


def delete_photo_file(name: str | None) -> None:
    if name and PHOTO_NAME.match(name):
        (UPLOAD_DIR / name).unlink(missing_ok=True)


def photo_path(name: str) -> Path:
    if not PHOTO_NAME.match(name) or not (UPLOAD_DIR / name).is_file():
        raise HTTPException(404, "Photo not found")
    return UPLOAD_DIR / name


async def save_diary(db: Session, consumer: Consumer, *, entry_date: dt.date, mood: int, skin_rating: int, note: str | None,
                     note_via_voice: bool, photo_consent: bool, photo: UploadFile | None, remove_photo: bool) -> dict:
    if not (1 <= mood <= 5 and 1 <= skin_rating <= 5):
        raise HTTPException(422, "Ratings must be from 1 to 5.")
    server_today = dt.datetime.now(dt.timezone.utc).date()
    if abs((entry_date - server_today).days) > 2:
        raise HTTPException(422, "That date doesn't look right.")
    note = (note or "").strip()[:600] or None
    has_new_photo = photo is not None and bool(photo.filename)
    if has_new_photo and not photo_consent:
        raise HTTPException(422, "Please tick the consent box before adding a photo.")

    entry = db.scalar(select(DiaryEntry).where(DiaryEntry.consumer_id == consumer.id, DiaryEntry.entry_date == entry_date))
    if entry is None:
        entry = DiaryEntry(consumer_id=consumer.id, entry_date=entry_date, mood=mood, skin_rating=skin_rating)
        db.add(entry)
    new_name = await store_photo(photo) if has_new_photo else None
    old_name = entry.photo_filename

    entry.mood, entry.skin_rating, entry.note, entry.note_via_voice = mood, skin_rating, note, bool(note_via_voice and note)
    if photo_consent and not entry.photo_consent:
        entry.photo_consent_at = utcnow()
    entry.photo_consent = photo_consent
    if new_name:
        entry.photo_filename = new_name
    elif remove_photo or not photo_consent:  # withdrawing consent deletes the photo
        entry.photo_filename = None
    if not photo_consent:
        entry.photo_consent_at = None
    db.commit()
    if old_name and old_name != entry.photo_filename:
        delete_photo_file(old_name)
    return diary_out(entry)
