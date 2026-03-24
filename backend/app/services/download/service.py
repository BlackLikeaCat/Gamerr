from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import AppSettings
from app.models import DownloadQueueItem
from app.schemas.download import (
    DownloadQueueItemResource,
    DownloadQueueResponse,
    DownloadQueueSummary,
    QueueEnqueueRequest,
    QueueEnqueueResponse,
)
from app.services.download.providers import ConfigDownloadClientAdapter, ConfigIndexerAdapter


class DownloadQueueService:
    def __init__(self, settings: AppSettings, session: Session) -> None:
        self.settings = settings
        self.session = session
        self.indexers = []
        for config in settings.downloads.indexers:
            adapter = ConfigIndexerAdapter(config)
            if adapter.is_enabled():
                self.indexers.append(adapter)

        self.clients = []
        for config in settings.downloads.clients:
            adapter = ConfigDownloadClientAdapter(config)
            if adapter.is_enabled():
                self.clients.append(adapter)

    def list_queue(self) -> DownloadQueueResponse:
        items = self.session.scalars(
            select(DownloadQueueItem).order_by(DownloadQueueItem.requested_at.desc(), DownloadQueueItem.id.desc())
        ).all()

        summary = DownloadQueueSummary(
            total=len(items),
            queued=sum(1 for item in items if item.status == "queued"),
            grabbed=sum(1 for item in items if item.status == "grabbed"),
            completed=sum(1 for item in items if item.status == "completed"),
            failed=sum(1 for item in items if item.status == "failed"),
        )
        return DownloadQueueResponse(
            summary=summary,
            clients=[client.name for client in self.clients],
            indexers=[indexer.name for indexer in self.indexers],
            items=[self._to_resource(item) for item in items],
        )

    def enqueue(self, request: QueueEnqueueRequest) -> QueueEnqueueResponse:
        chosen_indexer = self.indexers[0].name if self.indexers else None
        chosen_client = self.clients[0].name if self.clients else None
        status = "queued" if chosen_client or chosen_indexer else "pending_config"

        item = DownloadQueueItem(
            game_id=request.game_id,
            title=request.title,
            console_slug=request.console_slug,
            status=status,
            source_type=request.source_type,
            indexer_name=chosen_indexer,
            download_client_name=chosen_client,
            release_name=request.release_name or request.title,
            download_url=request.download_url,
            size_bytes=request.size_bytes,
        )
        self.session.add(item)
        self.session.commit()
        self.session.refresh(item)
        return QueueEnqueueResponse(item=self._to_resource(item))

    def mark_failed(self, item_id: int, message: str) -> DownloadQueueItemResource | None:
        item = self.session.get(DownloadQueueItem, item_id)
        if item is None:
            return None
        item.status = "failed"
        item.error_message = message
        item.completed_at = datetime.now(UTC)
        self.session.commit()
        self.session.refresh(item)
        return self._to_resource(item)

    @staticmethod
    def _to_resource(item: DownloadQueueItem) -> DownloadQueueItemResource:
        return DownloadQueueItemResource(
            id=item.id,
            game_id=item.game_id,
            title=item.title,
            console_slug=item.console_slug,
            status=item.status,
            source_type=item.source_type,
            indexer_name=item.indexer_name,
            download_client_name=item.download_client_name,
            release_name=item.release_name,
            size_bytes=item.size_bytes,
            error_message=item.error_message,
            requested_at=item.requested_at.isoformat() if item.requested_at else None,
            completed_at=item.completed_at.isoformat() if item.completed_at else None,
        )
