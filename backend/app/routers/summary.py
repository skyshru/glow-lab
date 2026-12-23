from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas.summary import Summary
from ..services.summary import build_summary

router = APIRouter(tags=["summary"])


@router.get("/summary", response_model=Summary)
def summary(db: Session = Depends(get_db)):
    """Proof that the mock data layer works: counts, distributions, per-product results and pattern checks."""
    return build_summary(db)
