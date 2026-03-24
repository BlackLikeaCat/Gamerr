from __future__ import annotations

from collections import Counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import AppSettings
from app.models import Console, Game, JobRun, LibraryRoot, RomFile
from app.schemas.library import (
    ConsoleResource,
    ConsoleStats,
    GameResource,
    LibraryRootResource,
    LibrarySummaryResponse,
    RomFileResource,
)
from app.schemas.jobs import JobRunResource
from app.services.duplicates.service import DuplicateDetector
from app.services.matcher import LibraryMatcher
from app.services.scanner.service import LibraryScanner


class CatalogService:
    def __init__(self, settings: AppSettings, session: Session) -> None:
        self.settings = settings
        self.session = session

    def library_summary(self) -> LibrarySummaryResponse:
        scan_response = LibraryMatcher(self.settings, self.session).sync_scan(LibraryScanner(self.settings).scan())
        duplicate_response = DuplicateDetector(self.settings).analyze(scan_response)

        duplicate_group_counts: Counter[str] = Counter()
        for group in duplicate_response.groups:
            if group.console_slug:
                duplicate_group_counts[group.console_slug] += 1

        console_rows = self.session.execute(
            select(
                Console.slug,
                Console.name,
                func.count(Game.id).label("game_count"),
                func.count(func.distinct(RomFile.game_id)).label("matched_game_count"),
            )
            .outerjoin(Game, Game.console_id == Console.id)
            .outerjoin(RomFile, RomFile.game_id == Game.id)
            .group_by(Console.id)
            .order_by(Console.name)
        ).all()

        console_stats = []
        for slug, name, game_count, matched_game_count in console_rows:
            matched_count = scan_response.summary.by_console.get(slug, 0)
            console_stats.append(
                ConsoleStats(
                    console_slug=slug,
                    console_name=name,
                    total_games=game_count,
                    matched_files=matched_count,
                    missing_titles=max(game_count - matched_game_count, 0),
                    duplicate_groups=duplicate_group_counts[slug],
                )
            )

        return LibrarySummaryResponse(
            total_roms=scan_response.summary.total_files,
            matched_roms=scan_response.summary.matched_files,
            unmatched_roms=scan_response.summary.unmatched_files,
            duplicate_groups=duplicate_response.summary.duplicate_groups,
            duplicate_files=duplicate_response.summary.duplicate_files,
            region_issues=duplicate_response.summary.flagged_region_issues,
            consoles=console_stats,
            warnings=scan_response.warnings,
        )

    def list_consoles(self) -> list[ConsoleResource]:
        rows = self.session.execute(
            select(
                Console,
                func.count(LibraryRoot.id).label("root_count"),
                func.count(Game.id).label("game_count"),
            )
            .outerjoin(LibraryRoot, LibraryRoot.console_id == Console.id)
            .outerjoin(Game, Game.console_id == Console.id)
            .group_by(Console.id)
            .order_by(Console.name)
        ).all()

        return [
            ConsoleResource(
                id=console.id,
                slug=console.slug,
                name=console.name,
                root_count=root_count,
                game_count=game_count,
            )
            for console, root_count, game_count in rows
        ]

    def list_library_roots(self) -> list[LibraryRootResource]:
        roots = self.session.scalars(
            select(LibraryRoot)
            .options(selectinload(LibraryRoot.console))
            .order_by(LibraryRoot.name)
        ).all()
        return [
            LibraryRootResource(
                id=root.id,
                name=root.name,
                path=root.path,
                console_slug=root.console.slug if root.console else None,
                is_enabled=root.is_enabled,
            )
            for root in roots
        ]

    def list_games(self, console_slug: str | None = None) -> list[GameResource]:
        query = (
            select(Game)
            .options(selectinload(Game.console), selectinload(Game.metadata_records), selectinload(Game.rom_files))
            .order_by(Game.title)
        )
        if console_slug:
            query = query.join(Console).where(Console.slug == console_slug)

        games = self.session.scalars(query).all()
        return [
            GameResource(
                id=game.id,
                console_slug=game.console.slug,
                title=game.title,
                normalized_title=game.normalized_title,
                release_year=game.release_year,
                developer=game.developer,
                publisher=game.publisher,
                genre=game.genre,
                region_summary=game.region_summary,
                version_summary=game.version_summary,
                metadata_count=len(game.metadata_records),
                rom_count=len(game.rom_files),
                best_match_provenance=_best_match_provenance(game.rom_files),
                hash_verified_roms=sum(1 for rom in game.rom_files if (rom.match_provenance or "").startswith("hash_")),
                title_fallback_roms=sum(1 for rom in game.rom_files if rom.match_provenance == "title_fallback"),
                unmatched_roms=sum(1 for rom in game.rom_files if rom.match_provenance == "unmatched"),
            )
            for game in games
        ]

    def list_rom_files(self, console_slug: str | None = None) -> list[RomFileResource]:
        query = (
            select(RomFile)
            .options(selectinload(RomFile.console), selectinload(RomFile.game))
            .order_by(RomFile.updated_at.desc(), RomFile.file_name)
        )
        if console_slug:
            query = query.join(Console, RomFile.console_id == Console.id).where(Console.slug == console_slug)

        rom_files = self.session.scalars(query).all()
        return [
            RomFileResource(
                id=rom.id,
                file_name=rom.file_name,
                file_path=rom.file_path,
                relative_path=rom.relative_path,
                console_slug=rom.console.slug if rom.console else None,
                game_title=rom.game.title if rom.game else None,
                size_bytes=rom.size_bytes,
                crc32=rom.crc32,
                md5=rom.md5,
                sha1=rom.sha1,
                match_provenance=rom.match_provenance,
                is_unmatched=rom.is_unmatched,
            )
            for rom in rom_files
        ]

    def list_jobs(self) -> list[JobRunResource]:
        jobs = self.session.scalars(select(JobRun).order_by(JobRun.created_at.desc())).all()
        return [
            JobRunResource(
                id=job.id,
                job_type=job.job_type,
                status=job.status,
                started_at=job.started_at.isoformat() if job.started_at else None,
                finished_at=job.finished_at.isoformat() if job.finished_at else None,
                message=job.message,
            )
            for job in jobs
        ]


def _best_match_provenance(rom_files: list[RomFile]) -> str | None:
    if any((rom.match_provenance or "").startswith("hash_") for rom in rom_files):
        return "hash_verified"
    if any(rom.match_provenance == "title_fallback" for rom in rom_files):
        return "title_fallback"
    if rom_files:
        return "unmatched"
    return None
