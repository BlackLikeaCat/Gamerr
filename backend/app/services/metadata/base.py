from __future__ import annotations

from abc import ABC, abstractmethod

from app.core.config import AppSettings, ProviderCredentialConfig
from app.schemas.metadata import MetadataResult, MetadataSearchQuery, ProviderStatus


class MetadataProviderError(Exception):
    pass


class MetadataProvider(ABC):
    provider_name: str

    def __init__(self, settings: AppSettings, credentials: ProviderCredentialConfig) -> None:
        self.settings = settings
        self.credentials = credentials

    @abstractmethod
    def is_available(self) -> ProviderStatus:
        raise NotImplementedError

    @abstractmethod
    def search(self, query: MetadataSearchQuery) -> list[MetadataResult]:
        raise NotImplementedError
