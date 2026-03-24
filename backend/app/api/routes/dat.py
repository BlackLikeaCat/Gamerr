from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.dat_api import DatImportRequest, DatImportResponse
from app.services.dat.importer import DatImporter

router = APIRouter(prefix="/dat", tags=["dat"])


@router.post("/import", response_model=DatImportResponse)
def import_dat(
    request: DatImportRequest,
    session: Session = Depends(get_db_session),
) -> DatImportResponse:
    try:
        return DatImporter(session).import_file(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
