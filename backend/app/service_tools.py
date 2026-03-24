from pathlib import Path
import shutil

from app.core.config import get_default_config_path, get_default_data_dir, get_settings


DEFAULT_CONFIG_TEMPLATE = """app:
  name: Gamerr
  host: 0.0.0.0
  port: 8080
  log_level: INFO
  database_url: sqlite:///./gamerr.db

library:
  roots: []
  consoles: {}

preferences:
  preferred_regions: ["USA", "World", "Europe", "Japan"]
  preferred_languages: ["en"]

providers:
  igdb:
    enabled: false
    client_id: null
    client_secret: null
  screenscraper:
    enabled: false
    username: null
    password: null
  thegamesdb:
    enabled: false
    api_key: null
  mobygames:
    enabled: false
    api_key: null

downloads:
  enabled: false
  clients: []
  indexers: []
"""


def initialize_runtime_layout() -> dict[str, str]:
    settings = get_settings()
    data_dir = Path(settings.app.data_dir or get_default_data_dir())
    log_dir = Path(settings.app.log_dir or (data_dir / "logs"))
    config_path = Path(settings.app.config_path or get_default_config_path())

    data_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    config_path.parent.mkdir(parents=True, exist_ok=True)

    if not config_path.exists():
        config_path.write_text(DEFAULT_CONFIG_TEMPLATE, encoding="utf-8")

    return {
        "data_dir": str(data_dir),
        "log_dir": str(log_dir),
        "config_path": str(config_path),
    }


def copy_default_config(destination: str) -> str:
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_text(DEFAULT_CONFIG_TEMPLATE, encoding="utf-8")
    return str(target)


def prepare_programdata_layout() -> dict[str, str]:
    layout = initialize_runtime_layout()
    data_dir = Path(layout["data_dir"])
    (data_dir / "Bin").mkdir(parents=True, exist_ok=True)
    return layout
