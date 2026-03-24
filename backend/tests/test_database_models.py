from pathlib import Path

from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import AppConfig, AppSettings, ConsoleConfig, LibraryConfig, LibraryRootConfig
from app.db.init_db import create_schema, seed_initial_data
from app.db.base import Base
from app.models import Console, LibraryRoot


def test_schema_contains_core_tables(tmp_path: Path) -> None:
    database_file = tmp_path / "schema.db"
    engine = create_engine(f"sqlite:///{database_file}", future=True)
    create_schema(engine)

    table_names = set(inspect(engine).get_table_names())

    assert "consoles" in table_names
    assert "library_roots" in table_names
    assert "games" in table_names
    assert "dat_entries" in table_names
    assert "dat_rom_hashes" in table_names
    assert "download_queue_items" in table_names
    assert "rom_files" in table_names
    assert "game_metadata" in table_names
    assert "job_runs" in table_names


def test_seed_initial_data_creates_consoles_and_roots(tmp_path: Path) -> None:
    database_file = tmp_path / "seed.db"
    engine = create_engine(f"sqlite:///{database_file}", future=True)
    Base.metadata.create_all(engine)

    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(
            roots=[
                LibraryRootConfig(name="NES Root", path="C:/roms/nes", console="nes"),
                LibraryRootConfig(name="Mixed Root", path="C:/roms/mixed", console=None),
            ],
            consoles={
                "nes": ConsoleConfig(
                    name="Nintendo Entertainment System",
                    aliases=["nes"],
                    extensions=[".nes"],
                    folder_names=["nes"],
                ),
                "genesis": ConsoleConfig(
                    name="Sega Genesis",
                    aliases=["genesis"],
                    extensions=[".bin"],
                    folder_names=["genesis"],
                ),
            },
        ),
    )

    with Session(engine) as session:
        seed_initial_data(session, settings)

    with Session(engine) as session:
        consoles = session.scalars(select(Console).order_by(Console.slug)).all()
        roots = session.scalars(
            select(LibraryRoot)
            .options(selectinload(LibraryRoot.console))
            .order_by(LibraryRoot.name)
        ).all()

    assert [console.slug for console in consoles] == ["genesis", "nes"]
    assert roots[0].console is None
    assert roots[1].console.slug == "nes"
