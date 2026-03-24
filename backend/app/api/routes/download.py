from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import AppSettings, get_settings
from app.db.session import get_db_session
from app.schemas.download import DownloadQueueResponse, QueueEnqueueRequest, QueueEnqueueResponse
from app.services.download.service import DownloadQueueService

router = APIRouter(prefix="/downloads", tags=["downloads"])


@router.get("/queue", response_model=DownloadQueueResponse)
def get_download_queue(
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> DownloadQueueResponse:
    return DownloadQueueService(settings, session).list_queue()


@router.post("/queue", response_model=QueueEnqueueResponse)
def enqueue_download(
    request: QueueEnqueueRequest,
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> QueueEnqueueResponse:
    return DownloadQueueService(settings, session).enqueue(request)
