from __future__ import annotations

import logging

from app.core.config import AppSettings
from app.schemas.metadata import MetadataResult, MetadataSearchQuery, MetadataSearchResponse
from app.services.metadata.providers import build_provider_map


logger = logging.getLogger(__name__)


class MetadataService:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self.providers = build_provider_map(settings)

    def search(self, query: MetadataSearchQuery) -> MetadataSearchResponse:
        statuses = []
        warnings: list[str] = []
        results: list[MetadataResult] = []

        for provider in self.providers.values():
            status = provider.is_available()
            statuses.append(status)
            if not status.available:
                warnings.append(f"{status.provider}: {status.reason}")
                continue

            try:
                results.extend(provider.search(query))
            except Exception as exc:
                logger.exception("Metadata provider failed", extra={"provider": status.provider})
                warnings.append(f"{status.provider}: request failed: {exc}")

        results.sort(key=lambda item: item.confidence, reverse=True)
        return MetadataSearchResponse(
            query=query,
            statuses=statuses,
            results=results,
            warnings=warnings,
        )
