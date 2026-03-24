from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import AppSettings, get_settings
from app.db.session import get_db_session
from app.schemas.jobs import JobRunResource
from app.services.catalog import CatalogService

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobRunResource])
def list_jobs(
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> list[JobRunResource]:
    return CatalogService(settings, session).list_jobs()
