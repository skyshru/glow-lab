from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    """Used by the front end's Hello page to prove the whole stack is connected."""
    db.execute(text("SELECT 1"))
    return {"app": "Glow Lab", "status": "ok", "message": "Hello Glow Lab", "database": "ok"}
