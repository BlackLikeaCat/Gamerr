from __future__ import annotations

from datetime import datetime, UTC
from pathlib import Path
import hashlib
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Console, DatEntry, DatRomHash, DatSource, Game, JobRun
from app.schemas.dat_api import DatImportRequest, DatImportResponse
from app.services.dat.parser import DatParser


class DatImporter:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.parser = DatParser()

    def import_file(self, request: DatImportRequest) -> DatImportResponse:
        dat_path = Path(request.file_path)
        if not dat_path.exists():
            raise FileNotFoundError(f"DAT file not found: {request.file_path}")

        job = JobRun(
            job_type="dat_import",
            status="running",
            started_at=datetime.now(UTC),
            message=f"Importing {dat_path.name}",
        )
        self.session.add(job)
        self.session.flush()

        parsed = self.parser.parse_file(dat_path)
        file_hash = hashlib.sha1(dat_path.read_bytes()).hexdigest()
        source = DatSource(
            name=parsed.summary.source_name or dat_path.stem,
            description=parsed.summary.source_description,
            version=parsed.summary.source_version,
            source_type=request.source_type,
            file_path=str(dat_path),
            file_hash=file_hash,
        )
        self.session.add(source)
        self.session.flush()

        console = None
        if request.console_slug:
            console = self.session.scalar(select(Console).where(Console.slug == request.console_slug))

        for game_entry in parsed.games:
            game = self._get_or_create_game(console.id if console else None, game_entry.title, game_entry)
            dat_entry = DatEntry(
                dat_source_id=source.id,
                game_id=game.id if game else None,
                source_id=game_entry.source_id,
                title=game_entry.title,
                normalized_title=_normalize_title(game_entry.title),
                description=game_entry.description,
                year=game_entry.year,
                manufacturer=game_entry.manufacturer,
                category=game_entry.category,
                regions="|".join(game_entry.regions) if game_entry.regions else None,
                versions="|".join(game_entry.versions) if game_entry.versions else None,
                dump_flags="|".join(game_entry.dump_flags) if game_entry.dump_flags else None,
            )
            self.session.add(dat_entry)
            self.session.flush()

            for rom in game_entry.roms:
                self.session.add(
                    DatRomHash(
                        dat_entry_id=dat_entry.id,
                        rom_name=rom.name,
                        size_bytes=rom.size,
                        crc32=rom.crc,
                        md5=rom.md5,
                        sha1=rom.sha1,
                        status=rom.status,
                    )
                )

        job.status = "completed"
        job.finished_at = datetime.now(UTC)
        job.message = f"Imported {parsed.summary.total_games} titles from {dat_path.name}"
        self.session.commit()

        return DatImportResponse(
            job_id=job.id,
            dat_source_id=source.id,
            summary=parsed.summary,
        )

    def _get_or_create_game(self, console_id: int | None, title: str, game_entry) -> Game | None:
        if console_id is None:
            return None

        normalized_title = _normalize_title(title)
        game = self.session.scalar(
            select(Game).where(
                Game.console_id == console_id,
                Game.normalized_title == normalized_title,
            )
        )
        if game:
            return game

        release_year = int(game_entry.year) if game_entry.year and game_entry.year.isdigit() else None
        game = Game(
            console_id=console_id,
            title=title,
            normalized_title=normalized_title,
            release_year=release_year,
            developer=game_entry.manufacturer,
            publisher=game_entry.manufacturer,
            genre=game_entry.category,
            region_summary="|".join(game_entry.regions) if game_entry.regions else None,
            version_summary="|".join(game_entry.versions) if game_entry.versions else None,
        )
        self.session.add(game)
        self.session.flush()
        return game


def _normalize_title(value: str) -> str:
    stripped = re.sub(r"\[.*?\]|\(.*?\)", "", value)
    return re.sub(r"\s{2,}", " ", stripped).strip().lower()
