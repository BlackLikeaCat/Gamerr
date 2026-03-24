from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import AppConfig, AppSettings, DownloadsConfig, LibraryConfig
from app.db.base import Base
from app.schemas.download import QueueEnqueueRequest
from app.services.download.service import DownloadQueueService


def test_download_queue_enqueues_with_available_client_and_indexer(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'queue.db'}", future=True)
    Base.metadata.create_all(engine)
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(),
        downloads=DownloadsConfig(
            enabled=True,
            clients=[{"name": "qBittorrent", "enabled": True}],
            indexers=[{"name": "Prowlarr", "enabled": True}],
        ),
    )

    with Session(engine) as session:
        service = DownloadQueueService(settings, session)
        response = service.enqueue(
            QueueEnqueueRequest(
                title="Chrono Trigger",
                console_slug="snes",
                source_type="indexer",
            )
        )
        queue = service.list_queue()

    assert response.item.status == "queued"
    assert response.item.indexer_name == "Prowlarr"
    assert response.item.download_client_name == "qBittorrent"
    assert queue.summary.total == 1
    assert queue.summary.queued == 1


def test_download_queue_marks_pending_when_no_configured_targets(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'queue-empty.db'}", future=True)
    Base.metadata.create_all(engine)
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(),
        downloads=DownloadsConfig(enabled=False, clients=[], indexers=[]),
    )

    with Session(engine) as session:
        service = DownloadQueueService(settings, session)
        response = service.enqueue(QueueEnqueueRequest(title="Panzer Dragoon Saga"))

    assert response.item.status == "pending_config"
