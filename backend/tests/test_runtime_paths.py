from pathlib import Path

from app.core.config import _resolve_relative_paths


def test_relative_sqlite_path_moves_into_data_dir(tmp_path: Path) -> None:
    data = {
        "app": {
            "data_dir": str(tmp_path / "ProgramData" / "Gamerr"),
            "database_url": "sqlite:///./gamerr.db",
        }
    }

    resolved = _resolve_relative_paths(data, tmp_path)

    assert resolved["app"]["database_url"].startswith("sqlite:///")
    assert "ProgramData" in resolved["app"]["database_url"]
    assert resolved["app"]["log_dir"].endswith("logs")


def test_relative_library_roots_are_resolved_from_config_directory(tmp_path: Path) -> None:
    config_dir = tmp_path / "config"
    sample_root = config_dir / "library"
    sample_root.mkdir(parents=True)
    data = {
        "app": {
            "data_dir": str(tmp_path / "ProgramData" / "Gamerr"),
        },
        "library": {
            "roots": [
                {"name": "Local", "path": "./library", "console": None},
            ]
        },
    }

    resolved = _resolve_relative_paths(data, config_dir)

    assert resolved["library"]["roots"][0]["path"] == str(sample_root.resolve())
