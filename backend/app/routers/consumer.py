import datetime as dt

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Consumer
from ..schemas.consumer import (
    AnswerIn, CompletionOut, ConsumerOut, DiaryEntryOut, DiaryOverview, HomeOut, ParticipationOut, ProgressOut,
)
from ..services import consumer as svc

router = APIRouter(prefix="/consumer", tags=["consumer"])


def current_consumer(x_consumer_code: str | None = Header(default=None), db: Session = Depends(get_db)) -> Consumer:
    """PROTOTYPE sign-in: the browser says which fictional consumer it is. There is no password.
    A real deployment would replace this with proper authentication."""
    if not x_consumer_code:
        raise HTTPException(401, "Choose a demo consumer first.")
    consumer = db.scalar(select(Consumer).where(Consumer.code == x_consumer_code))
    if consumer is None:
        raise HTTPException(401, "Unknown consumer. Please choose a demo consumer again.")
    return consumer


def parse_day(value: str | None) -> dt.date:
    try:
        return dt.date.fromisoformat(value) if value else dt.datetime.now(dt.timezone.utc).date()
    except ValueError:
        raise HTTPException(422, "Dates look like 2026-12-31.")


@router.get("/demo-profiles")
def demo_profiles(db: Session = Depends(get_db)):
    return svc.demo_profiles(db)


@router.get("/me", response_model=ConsumerOut)
def me(consumer: Consumer = Depends(current_consumer)):
    return svc.consumer_out(consumer)


@router.get("/home", response_model=HomeOut)
def home(today: str | None = None, consumer: Consumer = Depends(current_consumer), db: Session = Depends(get_db)):
    return svc.home(db, consumer, parse_day(today))


@router.get("/participations/{participation_id}", response_model=ParticipationOut)
def get_participation(participation_id: int, consumer: Consumer = Depends(current_consumer), db: Session = Depends(get_db)):
    return svc.participation_payload(db, svc.own_participation(db, consumer, participation_id))


@router.put("/participations/{participation_id}/answers/{question_id}", response_model=ProgressOut)
def put_answer(participation_id: int, question_id: int, answer: AnswerIn,
               consumer: Consumer = Depends(current_consumer), db: Session = Depends(get_db)):
    return svc.save_answer(db, svc.own_participation(db, consumer, participation_id), question_id, answer)


@router.post("/participations/{participation_id}/complete", response_model=CompletionOut)
def complete(participation_id: int, consumer: Consumer = Depends(current_consumer), db: Session = Depends(get_db)):
    return svc.complete(db, svc.own_participation(db, consumer, participation_id))


@router.get("/diary", response_model=DiaryOverview)
def diary(today: str | None = None, consumer: Consumer = Depends(current_consumer), db: Session = Depends(get_db)):
    return svc.diary_overview(db, consumer, parse_day(today))


@router.post("/diary", response_model=DiaryEntryOut)
async def save_diary(
    mood: int = Form(...), skin_rating: int = Form(...), entry_date: str | None = Form(None), note: str | None = Form(None),
    note_via_voice: bool = Form(False), photo_consent: bool = Form(False), remove_photo: bool = Form(False),
    photo: UploadFile | None = File(None),
    consumer: Consumer = Depends(current_consumer), db: Session = Depends(get_db),
):
    return await svc.save_diary(
        db, consumer, entry_date=parse_day(entry_date), mood=mood, skin_rating=skin_rating, note=note,
        note_via_voice=note_via_voice, photo_consent=photo_consent, photo=photo, remove_photo=remove_photo,
    )


@router.get("/diary/photos/{filename}")
def diary_photo(filename: str):
    """Photos are served by their random, unguessable name (prototype). They are never listed publicly."""
    return FileResponse(svc.photo_path(filename), headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})
