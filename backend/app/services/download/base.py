from __future__ import annotations

from abc import ABC, abstractmethod


class IndexerAdapter(ABC):
    name: str

    @abstractmethod
    def is_enabled(self) -> bool:
        raise NotImplementedError


class DownloadClientAdapter(ABC):
    name: str

    @abstractmethod
    def is_enabled(self) -> bool:
        raise NotImplementedError
