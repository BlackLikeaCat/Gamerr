from fastapi import APIRouter, Depends

from app.core.config import AppSettings, get_settings
from app.schemas.duplicates import DuplicateAnalysisResponse
from app.services.duplicates.service import DuplicateDetector
from app.services.scanner.service import LibraryScanner

router = APIRouter(prefix="/duplicates", tags=["duplicates"])


@router.post("/analyze", response_model=DuplicateAnalysisResponse)
def analyze_duplicates(settings: AppSettings = Depends(get_settings)) -> DuplicateAnalysisResponse:
    scan_response = LibraryScanner(settings).scan()
    return DuplicateDetector(settings).analyze(scan_response)
