from pathlib import Path

from app.core.config import AppSettings, AppConfig, ConsoleConfig, LibraryConfig, LibraryRootConfig
from app.services.scanner.service import LibraryScanner


def test_scanner_detects_console_from_folder_and_extension(tmp_path: Path) -> None:
    nes_dir = tmp_path / "Nintendo" / "NES"
    nes_dir.mkdir(parents=True)
    rom_file = nes_dir / "Super Mario Bros.nes"
    rom_file.write_bytes(b"rom")

    unknown_dir = tmp_path / "misc"
    unknown_dir.mkdir()
    skipped_file = unknown_dir / "notes.txt"
    skipped_file.write_text("ignore me", encoding="utf-8")

    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(
            roots=[LibraryRootConfig(name="TestRoot", path=str(tmp_path))],
            consoles={
                "nes": ConsoleConfig(
                    name="Nintendo Entertainment System",
                    aliases=["nes"],
                    extensions=[".nes"],
                    folder_names=["NES"],
                )
            },
        ),
    )

    result = LibraryScanner(settings).scan()

    assert result.summary.total_files == 1
    assert result.summary.matched_files == 1
    assert result.summary.skipped_files == 1
    assert result.summary.by_console == {"nes": 1}
    assert result.roms[0].console_slug == "nes"
    assert result.roms[0].detection_source == "folder_name"


def test_scanner_uses_root_console_override(tmp_path: Path) -> None:
    genesis_dir = tmp_path / "collection"
    genesis_dir.mkdir(parents=True)
    rom_file = genesis_dir / "Sonic.bin"
    rom_file.write_bytes(b"abc")

    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(
            roots=[LibraryRootConfig(name="GenesisRoot", path=str(tmp_path), console="genesis")],
            consoles={
                "genesis": ConsoleConfig(
                    name="Sega Genesis",
                    aliases=["genesis"],
                    extensions=[".bin"],
                    folder_names=[],
                )
            },
        ),
    )

    result = LibraryScanner(settings).scan()

    assert result.summary.total_files == 1
    assert result.roms[0].console_slug == "genesis"
    assert result.roms[0].detection_source == "root_override"

