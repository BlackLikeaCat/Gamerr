from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import AppConfig, AppSettings, ConsoleConfig, LibraryConfig, LibraryRootConfig, PreferencesConfig
from app.db.base import Base
from app.db.init_db import seed_initial_data
from app.models import Console, Game, JobRun, RomFile
from app.services.catalog import CatalogService


def test_catalog_lists_seeded_consoles_and_roots(tmp_path: Path) -> None:
    rom_root = tmp_path / "roms" / "nes"
    rom_root.mkdir(parents=True)
    (rom_root / "Super Mario Bros. (USA).nes").write_bytes(b"rom")

    engine = create_engine(f"sqlite:///{tmp_path / 'catalog.db'}", future=True)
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
        preferences=PreferencesConfig(preferred_regions=["USA"]),
    )

    with Session(engine) as session:
        seed_initial_data(session, settings)
        console = session.query(Console).filter_by(slug="nes").one()
        session.add(
            Game(
                console_id=console.id,
                title="Super Mario Bros.",
                normalized_title="super mario bros.",
            )
        )
        session.add(JobRun(job_type="scan", status="completed", message="scan ok"))
        session.commit()

        service = CatalogService(settings, session)
        consoles = service.list_consoles()
        roots = service.list_library_roots()
        jobs = service.list_jobs()
        summary = service.library_summary()
        persisted_roms = session.query(RomFile).all()
        rom_resources = service.list_rom_files()

    assert consoles[0].slug == "nes"
    assert consoles[0].game_count == 1
    assert roots[0].name == "NES Root"
    assert jobs[0].job_type == "scan"
    assert summary.total_roms == 1
    assert summary.matched_roms == 1
    assert summary.consoles[0].missing_titles == 0
    assert len(persisted_roms) == 1
    assert summary.consoles[0].console_slug == "nes"
    games = service.list_games()
    assert games[0].best_match_provenance == "title_fallback"
    assert games[0].title_fallback_roms == 1
    assert rom_resources[0].match_provenance == "title_fallback"
    assert rom_resources[0].game_title == "Super Mario Bros."
