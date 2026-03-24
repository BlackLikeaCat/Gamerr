from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import AppSettings, get_settings
from app.db.session import get_db_session
from app.schemas.scanner import ScanResponse
from app.services.matcher import LibraryMatcher
from app.services.scanner.service import LibraryScanner

router = APIRouter(prefix="/scanner", tags=["scanner"])


@router.post("/run", response_model=ScanResponse)
def run_scan(
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> ScanResponse:
    scanner = LibraryScanner(settings)
    scan_response = scanner.scan()
    return LibraryMatcher(settings, session).sync_scan(scan_response)
