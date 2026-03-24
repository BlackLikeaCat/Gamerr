from functools import lru_cache
from pathlib import Path
from typing import Any
import os
import sys

import yaml
from pydantic import BaseModel, Field


class AppConfig(BaseModel):
    name: str = "Gamerr"
    host: str = "0.0.0.0"
    port: int = 8080
    log_level: str = "INFO"
    database_url: str | None = None
    data_dir: str | None = None
    log_dir: str | None = None
    config_path: str | None = None


class LibraryRootConfig(BaseModel):
    name: str
    path: str
    console: str | None = None


class ConsoleConfig(BaseModel):
    name: str
    aliases: list[str] = Field(default_factory=list)
    extensions: list[str] = Field(default_factory=list)
    folder_names: list[str] = Field(default_factory=list)


class LibraryConfig(BaseModel):
    roots: list[LibraryRootConfig] = Field(default_factory=list)
    consoles: dict[str, ConsoleConfig] = Field(default_factory=dict)


class PreferencesConfig(BaseModel):
    preferred_regions: list[str] = Field(default_factory=list)
    preferred_languages: list[str] = Field(default_factory=list)


class ProviderCredentialConfig(BaseModel):
    enabled: bool = False
    client_id: str | None = None
    client_secret: str | None = None
    username: str | None = None
    password: str | None = None
    api_key: str | None = None


class ProvidersConfig(BaseModel):
    igdb: ProviderCredentialConfig = Field(default_factory=ProviderCredentialConfig)
    screenscraper: ProviderCredentialConfig = Field(default_factory=ProviderCredentialConfig)
    thegamesdb: ProviderCredentialConfig = Field(default_factory=ProviderCredentialConfig)
    mobygames: ProviderCredentialConfig = Field(default_factory=ProviderCredentialConfig)


class DownloadsConfig(BaseModel):
    enabled: bool = False
    clients: list[dict[str, Any]] = Field(default_factory=list)
    indexers: list[dict[str, Any]] = Field(default_factory=list)


class AppSettings(BaseModel):
    app: AppConfig = Field(default_factory=AppConfig)
    library: LibraryConfig = Field(default_factory=LibraryConfig)
    preferences: PreferencesConfig = Field(default_factory=PreferencesConfig)
    providers: ProvidersConfig = Field(default_factory=ProvidersConfig)
    downloads: DownloadsConfig = Field(default_factory=DownloadsConfig)


def get_default_data_dir() -> Path:
    configured = os.getenv("GAMERR_DATA_DIR")
    if configured:
        return Path(configured)

    if os.name == "nt":
        program_data = os.getenv("PROGRAMDATA")
        if program_data:
            return Path(program_data) / "Gamerr"

    return _project_root() / ".gamerr-data"


def get_default_config_path() -> Path:
    configured = os.getenv("GAMERR_CONFIG_PATH")
    if configured:
        return Path(configured)

    installer_path = get_default_data_dir() / "config.yaml"
    if installer_path.exists():
        return installer_path

    return _project_root() / "config.yaml"


def _project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[3]


def _resolve_config_path() -> Path:
    return get_default_config_path()


def _read_config() -> dict[str, Any]:
    config_path = _resolve_config_path()
    if not config_path.exists():
        return _build_default_config(config_path)

    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    return _resolve_relative_paths(data, config_path.parent)


def _resolve_relative_paths(data: dict[str, Any], base_path: Path) -> dict[str, Any]:
    data.setdefault("app", {})
    data["app"].setdefault("data_dir", str(get_default_data_dir()))
    data["app"].setdefault("log_dir", str(Path(data["app"]["data_dir"]) / "logs"))
    data["app"].setdefault("config_path", str(_resolve_config_path()))
    data["app"]["database_url"] = _resolve_database_url(data["app"], base_path)

    library = data.get("library", {})
    for root in library.get("roots", []):
        path_value = root.get("path")
        if path_value and not Path(path_value).is_absolute():
            root["path"] = str((base_path / path_value).resolve())
    return data


def _resolve_database_url(app_data: dict[str, Any], base_path: Path) -> str:
    configured = app_data.get("database_url")
    if not configured:
        return f"sqlite:///{(Path(app_data['data_dir']) / 'gamerr.db').resolve().as_posix()}"

    if configured.startswith("sqlite:///./"):
        relative = configured.removeprefix("sqlite:///./")
        return f"sqlite:///{(Path(app_data['data_dir']) / relative).resolve().as_posix()}"

    if configured.startswith("sqlite:///") and not Path(configured.removeprefix("sqlite:///")).is_absolute():
        relative = configured.removeprefix("sqlite:///")
        return f"sqlite:///{(base_path / relative).resolve().as_posix()}"

    return configured


def _build_default_config(config_path: Path) -> dict[str, Any]:
    data_dir = get_default_data_dir()
    return {
        "app": {
            "name": "Gamerr",
            "host": "0.0.0.0",
            "port": 8080,
            "log_level": "INFO",
            "data_dir": str(data_dir),
            "log_dir": str(data_dir / "logs"),
            "config_path": str(config_path),
            "database_url": f"sqlite:///{(data_dir / 'gamerr.db').resolve().as_posix()}",
        }
    }


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings.model_validate(_read_config())
