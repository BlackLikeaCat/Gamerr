from pathlib import Path
import hashlib
import zipfile
import zlib

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import AppConfig, AppSettings, ConsoleConfig, LibraryConfig, LibraryRootConfig
from app.db.base import Base
from app.db.init_db import seed_initial_data
from app.models import Console, DatEntry, DatRomHash, DatSource, Game, RomFile
from app.services.matcher import LibraryMatcher
from app.services.scanner.service import LibraryScanner


def test_matcher_links_scanned_rom_to_existing_game_and_persists_rom_file(tmp_path: Path) -> None:
    rom_root = tmp_path / "roms" / "nes"
    rom_root.mkdir(parents=True)
    (rom_root / "Super Mario Bros. (USA).nes").write_bytes(b"rom")

    engine = create_engine(f"sqlite:///{tmp_path / 'matcher.db'}", future=True)
    Base.metadata.create_all(engine)
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(
            roots=[LibraryRootConfig(name="NES Root", path=str(tmp_path / "roms"), console=None)],
            consoles={
                "nes": ConsoleConfig(
                    name="Nintendo Entertainment System",
                    aliases=["nes"],
                    extensions=[".nes"],
                    folder_names=["nes"],
                )
            },
        ),
    )

    with Session(engine) as session:
        seed_initial_data(session, settings)
        console = session.query(Console).filter_by(slug="nes").one()
        game = Game(console_id=console.id, title="Super Mario Bros.", normalized_title="super mario bros.")
        session.add(game)
        session.commit()

        scan_response = LibraryScanner(settings).scan()
        result = LibraryMatcher(settings, session).sync_scan(scan_response)
        rom_file = session.query(RomFile).one()

    assert result.summary.matched_files == 1
    assert result.roms[0].match_status == "matched"
    assert result.roms[0].match_provenance == "title_fallback"
    assert result.roms[0].game_title == "Super Mario Bros."
    assert rom_file.game_id == game.id
    assert rom_file.match_provenance == "title_fallback"
    assert rom_file.is_unmatched is False


def test_matcher_prefers_hash_match_over_bad_filename(tmp_path: Path) -> None:
    rom_root = tmp_path / "roms" / "nes"
    rom_root.mkdir(parents=True)
    rom_bytes = b"hash-match-rom"
    bad_named_rom = rom_root / "Totally Wrong Name.nes"
    bad_named_rom.write_bytes(rom_bytes)

    engine = create_engine(f"sqlite:///{tmp_path / 'matcher-hash.db'}", future=True)
    Base.metadata.create_all(engine)
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(
            roots=[LibraryRootConfig(name="NES Root", path=str(tmp_path / "roms"), console=None)],
            consoles={
                "nes": ConsoleConfig(
                    name="Nintendo Entertainment System",
                    aliases=["nes"],
                    extensions=[".nes"],
                    folder_names=["nes"],
                )
            },
        ),
    )

    crc32 = f"{zlib.crc32(rom_bytes) & 0xFFFFFFFF:08x}"
    md5 = hashlib.md5(rom_bytes).hexdigest()
    sha1 = hashlib.sha1(rom_bytes).hexdigest()

    with Session(engine) as session:
        seed_initial_data(session, settings)
        console = session.query(Console).filter_by(slug="nes").one()
        game = Game(console_id=console.id, title="Real Game", normalized_title="real game")
        session.add(game)
        session.flush()
        source = DatSource(name="No-Intro NES", source_type="logiqx")
        session.add(source)
        session.flush()
        entry = DatEntry(
            dat_source_id=source.id,
            game_id=game.id,
            source_id="Real Game (USA)",
            title="Real Game",
            normalized_title="real game",
        )
        session.add(entry)
        session.flush()
        session.add(
            DatRomHash(
                dat_entry_id=entry.id,
                rom_name="Real Game (USA).nes",
                size_bytes=len(rom_bytes),
                crc32=crc32,
                md5=md5,
                sha1=sha1,
            )
        )
        session.commit()

        scan_response = LibraryScanner(settings).scan()
        result = LibraryMatcher(settings, session).sync_scan(scan_response)
        rom_file = session.query(RomFile).one()

    assert result.summary.matched_files == 1
    assert result.roms[0].game_title == "Real Game"
    assert result.roms[0].match_status == "matched"
    assert result.roms[0].match_provenance == "hash_sha1"
    assert result.roms[0].sha1 == sha1
    assert rom_file.game_id == game.id
    assert rom_file.match_provenance == "hash_sha1"
    assert rom_file.sha1 == sha1


def test_matcher_hashes_zip_payload_for_dat_matching(tmp_path: Path) -> None:
    rom_root = tmp_path / "roms" / "nes"
    rom_root.mkdir(parents=True)
    rom_bytes = b"zip-rom-payload"
    zip_path = rom_root / "Archive Name.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("notes.txt", "ignore")
        archive.writestr("Real Game (USA).nes", rom_bytes)

    engine = create_engine(f"sqlite:///{tmp_path / 'matcher-zip.db'}", future=True)
    Base.metadata.create_all(engine)
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(
            roots=[LibraryRootConfig(name="NES Root", path=str(tmp_path / "roms"), console=None)],
            consoles={
                "nes": ConsoleConfig(
                    name="Nintendo Entertainment System",
                    aliases=["nes"],
                    extensions=[".nes", ".zip"],
                    folder_names=["nes"],
                )
            },
        ),
    )

    crc32 = f"{zlib.crc32(rom_bytes) & 0xFFFFFFFF:08x}"
    md5 = hashlib.md5(rom_bytes).hexdigest()
    sha1 = hashlib.sha1(rom_bytes).hexdigest()

    with Session(engine) as session:
        seed_initial_data(session, settings)
        console = session.query(Console).filter_by(slug="nes").one()
        game = Game(console_id=console.id, title="Real Game", normalized_title="real game")
        session.add(game)
        session.flush()
        source = DatSource(name="No-Intro NES", source_type="logiqx")
        session.add(source)
        session.flush()
        entry = DatEntry(
            dat_source_id=source.id,
            game_id=game.id,
            source_id="Real Game (USA)",
            title="Real Game",
            normalized_title="real game",
        )
        session.add(entry)
        session.flush()
        session.add(
            DatRomHash(
                dat_entry_id=entry.id,
                rom_name="Real Game (USA).nes",
                size_bytes=len(rom_bytes),
                crc32=crc32,
                md5=md5,
                sha1=sha1,
            )
        )
        session.commit()

        scan_response = LibraryScanner(settings).scan()
        result = LibraryMatcher(settings, session).sync_scan(scan_response)
        rom_file = session.query(RomFile).one()

    assert result.summary.matched_files == 1
    assert result.roms[0].game_title == "Real Game"
    assert result.roms[0].match_provenance == "hash_sha1"
    assert result.roms[0].sha1 == sha1
    assert rom_file.game_id == game.id
    assert rom_file.match_provenance == "hash_sha1"
