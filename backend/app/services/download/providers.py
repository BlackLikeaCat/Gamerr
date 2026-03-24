from __future__ import annotations

from app.services.download.base import DownloadClientAdapter, IndexerAdapter


class ConfigIndexerAdapter(IndexerAdapter):
    def __init__(self, config: dict) -> None:
        self.config = config
        self.name = str(config.get("name", "unnamed-indexer"))

    def is_enabled(self) -> bool:
        return bool(self.config.get("enabled", True))


class ConfigDownloadClientAdapter(DownloadClientAdapter):
    def __init__(self, config: dict) -> None:
        self.config = config
        self.name = str(config.get("name", "unnamed-client"))

    def is_enabled(self) -> bool:
        return bool(self.config.get("enabled", True))
