from fastapi import APIRouter, Depends

from app.core.config import AppSettings, get_settings
from app.schemas.metadata import MetadataSearchQuery, MetadataSearchResponse
from app.services.metadata.service import MetadataService

router = APIRouter(prefix="/metadata", tags=["metadata"])


@router.post("/search", response_model=MetadataSearchResponse)
def search_metadata(
    query: MetadataSearchQuery,
    settings: AppSettings = Depends(get_settings),
) -> MetadataSearchResponse:
    service = MetadataService(settings)
    return service.search(query)
