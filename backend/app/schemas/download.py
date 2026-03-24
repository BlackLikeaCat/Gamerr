from pydantic import BaseModel, Field


class DownloadQueueItemResource(BaseModel):
    id: int
    game_id: int | None = None
    title: str
    console_slug: str | None = None
    status: str
    source_type: str
    indexer_name: str | None = None
    download_client_name: str | None = None
    release_name: str | None = None
    size_bytes: int | None = None
    error_message: str | None = None
    requested_at: str | None = None
    completed_at: str | None = None


class DownloadQueueSummary(BaseModel):
    total: int = 0
    queued: int = 0
    grabbed: int = 0
    completed: int = 0
    failed: int = 0


class DownloadQueueResponse(BaseModel):
    summary: DownloadQueueSummary
    clients: list[str] = Field(default_factory=list)
    indexers: list[str] = Field(default_factory=list)
    items: list[DownloadQueueItemResource] = Field(default_factory=list)


class QueueEnqueueRequest(BaseModel):
    title: str
    console_slug: str | None = None
    game_id: int | None = None
    source_type: str = "manual"
    release_name: str | None = None
    download_url: str | None = None
    size_bytes: int | None = None


class QueueEnqueueResponse(BaseModel):
    item: DownloadQueueItemResource
