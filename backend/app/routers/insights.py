"""Insights Specialist API.  PROTOTYPE: no sign-in. A real deployment must restrict these to staff accounts."""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas.insights import AudienceIn, DraftIn, StudyIn
from ..services import builder, insights

router = APIRouter(prefix="/insights", tags=["insights"])


def filters_from_query(
    skin_type: list[str] = Query(default=[]), tone: list[str] = Query(default=[]),
    age: list[str] = Query(default=[]), region: list[str] = Query(default=[]),
) -> dict:
    return dict(skin_type=skin_type, tone=tone, age=age, region=region)


# ----------------------------------------------------------------------------- dashboard and export
@router.get("/dashboard")
def dashboard(study_id: int | None = None, filters: dict = Depends(filters_from_query), db: Session = Depends(get_db)):
    return insights.dashboard(db, study_id, filters)


@router.get("/export.csv")
def export_csv(study_id: int | None = None, format: str = "long", filters: dict = Depends(filters_from_query),
               db: Session = Depends(get_db)):
    filename, data = insights.export_csv(db, study_id, filters, format)
    return Response(data, media_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="{filename}"', "X-Content-Type-Options": "nosniff"})


# ----------------------------------------------------------------------------- study builder
@router.get("/templates")
def templates():
    return builder.templates()


@router.get("/products")
def products(db: Session = Depends(get_db)):
    return builder.products(db)


@router.post("/templates/{template_id}/draft")
def draft(template_id: str, body: DraftIn, db: Session = Depends(get_db)):
    return builder.make_draft(db, template_id, body)


@router.get("/studies")
def list_studies(db: Session = Depends(get_db)):
    return builder.list_studies(db)


@router.post("/studies")
def create_study(body: StudyIn, db: Session = Depends(get_db)):
    return {"id": builder.create_study(db, body).id}


@router.get("/studies/{study_id}")
def get_study(study_id: int, db: Session = Depends(get_db)):
    return builder.study_detail(db, builder.get_study_or_404(db, study_id))


@router.put("/studies/{study_id}")
def update_study(study_id: int, body: StudyIn, db: Session = Depends(get_db)):
    return {"id": builder.update_study(db, builder.get_study_or_404(db, study_id), body).id}


@router.delete("/studies/{study_id}")
def delete_study(study_id: int, db: Session = Depends(get_db)):
    builder.delete_draft(db, builder.get_study_or_404(db, study_id))
    return {"deleted": study_id}


@router.post("/audience/preview")
def audience_preview(body: AudienceIn, db: Session = Depends(get_db)):
    return {"count": builder.audience_count(db, body)}


@router.post("/studies/{study_id}/publish")
def publish(study_id: int, body: AudienceIn, db: Session = Depends(get_db)):
    return builder.publish(db, builder.get_study_or_404(db, study_id), body)


@router.post("/studies/{study_id}/close")
def close(study_id: int, db: Session = Depends(get_db)):
    return builder.close(db, builder.get_study_or_404(db, study_id))
