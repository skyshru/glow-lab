"""AI endpoints. PROTOTYPE: no sign-in (like the Insights API), so the app caps how fast the Gemini quota can be spent."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai import ask as ask_mod
from ..ai import formula as formula_mod
from ..ai import gemini
from ..ai import themes as themes_mod
from ..db import get_db
from ..models import Product
from ..regions import SKIN_TYPES

router = APIRouter(prefix="/ai", tags=["ai"])


class ScopeIn(BaseModel):
    product_id: int | None = None
    skin_type: str | None = None
    refresh: bool = False


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=1500)


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=ask_mod.MAX_QUESTION)
    history: list[Turn] = Field(default_factory=list, max_length=8)
    refresh: bool = False


def _check(db: Session, scope: ScopeIn, need_product: bool) -> None:
    if scope.skin_type is not None and scope.skin_type not in SKIN_TYPES:
        raise HTTPException(422, "Unknown skin type")
    if scope.product_id is not None and db.get(Product, scope.product_id) is None:
        raise HTTPException(404, "Product not found")
    if need_product and scope.product_id is None:
        raise HTTPException(422, "Pick a product")


@router.get("/status")
def status(db: Session = Depends(get_db)):
    """Never returns the key itself, only whether one is set."""
    live = gemini.configured()
    products = [dict(id=p.id, name=p.name, category=p.category) for p in db.scalars(select(Product).order_by(Product.id))]
    return dict(live=live, model=gemini.current_model() if live else None, provider="Google Gemini", products=products,
                skin_types=SKIN_TYPES, label="AI-generated, review before use")


@router.post("/test")
def test_connection():
    if not gemini.configured():
        raise HTTPException(400, "No Gemini key is set. Add GEMINI_API_KEY to the .env file in the project folder, then restart the app.")
    try:
        return gemini.test_connection()
    except gemini.GeminiError as e:
        raise HTTPException(502, e.message)


@router.post("/themes")
def themes(body: ScopeIn, db: Session = Depends(get_db)):
    _check(db, body, need_product=False)
    return themes_mod.themes(db, body.product_id, body.skin_type, body.refresh)


@router.post("/formula")
def formula(body: ScopeIn, db: Session = Depends(get_db)):
    _check(db, body, need_product=True)
    return formula_mod.formula(db, body.product_id, body.skin_type, body.refresh)


@router.post("/ask")
def ask(body: AskIn, db: Session = Depends(get_db)):
    return ask_mod.ask(db, body.question, [t.model_dump() for t in body.history], body.refresh)
