from app.core.config import (
    AppConfig,
    AppSettings,
    ConsoleConfig,
    LibraryConfig,
    PreferencesConfig,
    ProviderCredentialConfig,
    ProvidersConfig,
)
from app.schemas.metadata import MetadataSearchQuery
from app.services.metadata.service import MetadataService


def test_metadata_service_reports_unavailable_providers() -> None:
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(consoles={"nes": ConsoleConfig(name="NES")}),
        providers=ProvidersConfig(
            igdb=ProviderCredentialConfig(enabled=True, client_id="abc", client_secret=None),
            screenscraper=ProviderCredentialConfig(enabled=False),
            thegamesdb=ProviderCredentialConfig(enabled=False),
            mobygames=ProviderCredentialConfig(enabled=False),
        ),
    )

    response = MetadataService(settings).search(
        MetadataSearchQuery(title="Super Mario Bros.", console_name="NES")
    )

    igdb_status = next(item for item in response.statuses if item.provider == "igdb")
    assert igdb_status.available is False
    assert "client_secret" in (igdb_status.reason or "")
    assert response.results == []
    assert any("igdb" in warning for warning in response.warnings)


def test_metadata_service_returns_stub_results_for_available_provider() -> None:
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(),
        preferences=PreferencesConfig(preferred_regions=["USA"], preferred_languages=["en"]),
        providers=ProvidersConfig(
            igdb=ProviderCredentialConfig(enabled=True, client_id="abc", client_secret="def"),
            screenscraper=ProviderCredentialConfig(enabled=False),
            thegamesdb=ProviderCredentialConfig(enabled=False),
            mobygames=ProviderCredentialConfig(enabled=False),
        ),
    )

    response = MetadataService(settings).search(
        MetadataSearchQuery(
            title="Chrono Trigger",
            console_name="SNES",
            release_year=1995,
            preferred_regions=["USA"],
            preferred_languages=["en"],
        )
    )

    assert len(response.results) == 1
    assert response.results[0].provider == "igdb"
    assert response.results[0].title == "Chrono Trigger"
    assert response.results[0].release_year == 1995
    assert response.results[0].regions == ["USA"]
    assert response.warnings == [
        "screenscraper: Provider disabled in config.",
        "thegamesdb: Provider disabled in config.",
        "mobygames: Provider disabled in config.",
    ]
