"""Scientist endpoints. PROTOTYPE: no sign-in (like the Insights and AI APIs); `by` records which demo role pressed a button."""

import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..ai import brief as brief_mod
from ..db import get_db, utcnow
from ..models import Product
from ..services import brief_pdf
from ..services import scientist as sci

router = APIRouter(prefix="/scientist", tags=["scientist"])


class StatusIn(BaseModel):
    key: str = Field(min_length=3, max_length=80, pattern=r"^\d+:[a-z_]+:(increase|decrease)$")
    status: str
    note: str | None = Field(default=None, max_length=sci.MAX_NOTE)
    by: str | None = None


class BriefIn(BaseModel):
    product_id: int
    refresh: bool = False


def _product(db: Session, product_id: int) -> Product:
    p = db.get(Product, product_id)
    if p is None:
        raise HTTPException(404, "Product not found")
    return p


@router.get("/insights")
def insights(db: Session = Depends(get_db)):
    """Every recommended tweak with its saved decision. Computed from the database: no AI call, instant."""
    return sci.board(db)


@router.post("/insights/status")
def set_status(body: StatusIn, db: Session = Depends(get_db)):
    try:
        return sci.set_status(db, body.key, body.status, body.note, body.by)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except sci.InsightGone as e:
        raise HTTPException(404, str(e))


@router.post("/brief")
def brief(body: BriefIn, db: Session = Depends(get_db)):
    _product(db, body.product_id)
    return brief_mod.build(db, body.product_id, body.refresh)


@router.get("/brief/{product_id}/pdf")
def brief_pdf_download(product_id: int, db: Session = Depends(get_db)):
    p = _product(db, product_id)
    data = brief_pdf.render(brief_mod.build(db, product_id))
    slug = re.sub(r"[^a-z0-9]+", "-", p.name.lower()).strip("-")
    name = f"glow-lab-insight-brief-{slug}-{utcnow().date().isoformat()}.pdf"
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})
