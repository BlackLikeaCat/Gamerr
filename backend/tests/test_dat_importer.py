from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.config import AppConfig, AppSettings, ConsoleConfig, LibraryConfig
from app.db.base import Base
from app.db.init_db import seed_initial_data
from app.models import DatEntry, DatSource, Game, JobRun
from app.schemas.dat_api import DatImportRequest
from app.services.dat.importer import DatImporter


DAT_SAMPLE = """
<datafile>
  <header>
    <name>No-Intro Nintendo - NES</name>
    <description>Nintendo Entertainment System</description>
    <version>2026-03-23</version>
  </header>
  <game name="Super Mario Bros. (USA)">
    <description>Super Mario Bros. (USA)</description>
    <year>1985</year>
    <manufacturer>Nintendo</manufacturer>
    <rom name="Super Mario Bros. (USA).nes" size="40976" crc="3337ec46" />
  </game>
</datafile>
""".strip()


def test_dat_importer_persists_source_entries_and_job(tmp_path: Path) -> None:
    dat_path = tmp_path / "nointro.dat"
    dat_path.write_text(DAT_SAMPLE, encoding="utf-8")

    engine = create_engine(f"sqlite:///{tmp_path / 'import.db'}", future=True)
    Base.metadata.create_all(engine)

    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(
            consoles={
                "nes": ConsoleConfig(
                    name="Nintendo Entertainment System",
                    aliases=["nes"],
                    extensions=[".nes"],
                    folder_names=["nes"],
                )
            }
        ),
    )

    with Session(engine) as session:
        seed_initial_data(session, settings)
        response = DatImporter(session).import_file(
            DatImportRequest(file_path=str(dat_path), console_slug="nes")
        )

        source = session.scalar(select(DatSource))
        entry = session.scalar(select(DatEntry))
        game = session.scalar(select(Game))
        job = session.scalar(select(JobRun))

    assert response.summary.total_games == 1
    assert source is not None
    assert entry is not None
    assert game is not None
    assert job is not None
    assert game.normalized_title == "super mario bros."
    assert entry.game_id == game.id
    assert job.status == "completed"
