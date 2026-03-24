from __future__ import annotations

from app.core.config import AppSettings, ProviderCredentialConfig
from app.schemas.metadata import MetadataResult, MetadataSearchQuery, ProviderStatus
from app.services.metadata.base import MetadataProvider


class ConfiguredMetadataProvider(MetadataProvider):
    required_fields: tuple[str, ...] = ()
    provider_name = "base"

    def is_available(self) -> ProviderStatus:
        if not self.credentials.enabled:
            return ProviderStatus(
                provider=self.provider_name,
                enabled=False,
                available=False,
                reason="Provider disabled in config.",
            )

        missing_fields = [
            field_name
            for field_name in self.required_fields
            if not getattr(self.credentials, field_name, None)
        ]
        if missing_fields:
            return ProviderStatus(
                provider=self.provider_name,
                enabled=True,
                available=False,
                reason=f"Missing credentials: {', '.join(missing_fields)}.",
            )

        return ProviderStatus(
            provider=self.provider_name,
            enabled=True,
            available=True,
            reason=None,
        )

    def search(self, query: MetadataSearchQuery) -> list[MetadataResult]:
        status = self.is_available()
        if not status.available:
            return []

        return self._build_stub_results(query)

    def _build_stub_results(self, query: MetadataSearchQuery) -> list[MetadataResult]:
        return [
            MetadataResult(
                provider=self.provider_name,
                provider_game_id=f"{self.provider_name}:{query.title.lower().replace(' ', '-')}",
                title=query.title,
                release_year=query.release_year,
                regions=query.preferred_regions[:1],
                raw_payload={"stub": True, "console_name": query.console_name},
                confidence=0.25,
            )
        ]


class IGDBProvider(ConfiguredMetadataProvider):
    provider_name = "igdb"
    required_fields = ("client_id", "client_secret")


class ScreenScraperProvider(ConfiguredMetadataProvider):
    provider_name = "screenscraper"
    required_fields = ("username", "password")


class TheGamesDBProvider(ConfiguredMetadataProvider):
    provider_name = "thegamesdb"
    required_fields = ("api_key",)


class MobyGamesProvider(ConfiguredMetadataProvider):
    provider_name = "mobygames"
    required_fields = ("api_key",)


def build_provider_map(settings: AppSettings) -> dict[str, MetadataProvider]:
    return {
        "igdb": IGDBProvider(settings, settings.providers.igdb),
        "screenscraper": ScreenScraperProvider(settings, settings.providers.screenscraper),
        "thegamesdb": TheGamesDBProvider(settings, settings.providers.thegamesdb),
        "mobygames": MobyGamesProvider(settings, settings.providers.mobygames),
    }
