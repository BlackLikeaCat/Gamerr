from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class Console(TimestampMixin, Base):
    __tablename__ = "consoles"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)

    library_roots: Mapped[list[LibraryRoot]] = relationship(back_populates="console")
    games: Mapped[list[Game]] = relationship(back_populates="console")
    rom_files: Mapped[list[RomFile]] = relationship(back_populates="console")


class LibraryRoot(TimestampMixin, Base):
    __tablename__ = "library_roots"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    path: Mapped[str] = mapped_column(Text, unique=True)
    console_id: Mapped[int | None] = mapped_column(ForeignKey("consoles.id"))
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    console: Mapped[Console | None] = relationship(back_populates="library_roots")
    rom_files: Mapped[list[RomFile]] = relationship(back_populates="library_root")


class DatSource(TimestampMixin, Base):
    __tablename__ = "dat_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    version: Mapped[str | None] = mapped_column(String(100))
    source_type: Mapped[str] = mapped_column(String(100), default="logiqx", nullable=False)
    file_path: Mapped[str | None] = mapped_column(Text)
    file_hash: Mapped[str | None] = mapped_column(String(128))

    entries: Mapped[list[DatEntry]] = relationship(back_populates="dat_source")


class Game(TimestampMixin, Base):
    __tablename__ = "games"
    __table_args__ = (UniqueConstraint("console_id", "title", name="uq_games_console_title"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    console_id: Mapped[int] = mapped_column(ForeignKey("consoles.id"), index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    normalized_title: Mapped[str] = mapped_column(String(255), index=True)
    release_year: Mapped[int | None] = mapped_column(Integer)
    developer: Mapped[str | None] = mapped_column(String(255))
    publisher: Mapped[str | None] = mapped_column(String(255))
    genre: Mapped[str | None] = mapped_column(String(255))
    region_summary: Mapped[str | None] = mapped_column(String(255))
    version_summary: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default="tracked", nullable=False)

    console: Mapped[Console] = relationship(back_populates="games")
    dat_entries: Mapped[list[DatEntry]] = relationship(back_populates="game")
    rom_files: Mapped[list[RomFile]] = relationship(back_populates="game")
    metadata_records: Mapped[list[GameMetadata]] = relationship(back_populates="game")
    download_queue_items: Mapped[list[DownloadQueueItem]] = relationship(back_populates="game")


class DatEntry(TimestampMixin, Base):
    __tablename__ = "dat_entries"
    __table_args__ = (UniqueConstraint("dat_source_id", "source_id", name="uq_dat_entries_source_source_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    dat_source_id: Mapped[int] = mapped_column(ForeignKey("dat_sources.id"), index=True)
    game_id: Mapped[int | None] = mapped_column(ForeignKey("games.id"), index=True)
    source_id: Mapped[str] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(String(255), index=True)
    normalized_title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    year: Mapped[str | None] = mapped_column(String(50))
    manufacturer: Mapped[str | None] = mapped_column(String(255))
    category: Mapped[str | None] = mapped_column(String(255))
    regions: Mapped[str | None] = mapped_column(String(255))
    versions: Mapped[str | None] = mapped_column(String(255))
    dump_flags: Mapped[str | None] = mapped_column(String(255))

    dat_source: Mapped[DatSource] = relationship(back_populates="entries")
    game: Mapped[Game | None] = relationship(back_populates="dat_entries")
    rom_hashes: Mapped[list[DatRomHash]] = relationship(back_populates="dat_entry")


class DatRomHash(TimestampMixin, Base):
    __tablename__ = "dat_rom_hashes"

    id: Mapped[int] = mapped_column(primary_key=True)
    dat_entry_id: Mapped[int] = mapped_column(ForeignKey("dat_entries.id"), index=True)
    rom_name: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    crc32: Mapped[str | None] = mapped_column(String(32), index=True)
    md5: Mapped[str | None] = mapped_column(String(64), index=True)
    sha1: Mapped[str | None] = mapped_column(String(64), index=True)
    status: Mapped[str | None] = mapped_column(String(50))

    dat_entry: Mapped[DatEntry] = relationship(back_populates="rom_hashes")


class RomFile(TimestampMixin, Base):
    __tablename__ = "rom_files"
    __table_args__ = (UniqueConstraint("file_path", name="uq_rom_files_file_path"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    library_root_id: Mapped[int] = mapped_column(ForeignKey("library_roots.id"), index=True)
    console_id: Mapped[int | None] = mapped_column(ForeignKey("consoles.id"), index=True)
    game_id: Mapped[int | None] = mapped_column(ForeignKey("games.id"), index=True)
    file_path: Mapped[str] = mapped_column(Text)
    relative_path: Mapped[str] = mapped_column(Text)
    file_name: Mapped[str] = mapped_column(String(255), index=True)
    extension: Mapped[str] = mapped_column(String(20))
    size_bytes: Mapped[int] = mapped_column(Integer)
    crc32: Mapped[str | None] = mapped_column(String(32), index=True)
    md5: Mapped[str | None] = mapped_column(String(64), index=True)
    sha1: Mapped[str | None] = mapped_column(String(64), index=True)
    match_provenance: Mapped[str | None] = mapped_column(String(50), index=True)
    region_hint: Mapped[str | None] = mapped_column(String(255))
    duplicate_group_key: Mapped[str | None] = mapped_column(String(255), index=True)
    is_unmatched: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    library_root: Mapped[LibraryRoot] = relationship(back_populates="rom_files")
    console: Mapped[Console | None] = relationship(back_populates="rom_files")
    game: Mapped[Game | None] = relationship(back_populates="rom_files")


class GameMetadata(TimestampMixin, Base):
    __tablename__ = "game_metadata"

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), index=True)
    provider: Mapped[str] = mapped_column(String(100), index=True)
    provider_game_id: Mapped[str | None] = mapped_column(String(255))
    title: Mapped[str | None] = mapped_column(String(255))
    overview: Mapped[str | None] = mapped_column(Text)
    release_year: Mapped[int | None] = mapped_column(Integer)
    developer: Mapped[str | None] = mapped_column(String(255))
    publisher: Mapped[str | None] = mapped_column(String(255))
    genre: Mapped[str | None] = mapped_column(String(255))
    rating: Mapped[int | None] = mapped_column(Integer)
    cover_url: Mapped[str | None] = mapped_column(Text)
    box_art_url: Mapped[str | None] = mapped_column(Text)
    screenshot_urls: Mapped[str | None] = mapped_column(Text)
    raw_payload: Mapped[str | None] = mapped_column(Text)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    game: Mapped[Game] = relationship(back_populates="metadata_records")


class JobRun(TimestampMixin, Base):
    __tablename__ = "job_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_type: Mapped[str] = mapped_column(String(100), index=True)
    status: Mapped[str] = mapped_column(String(50), index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    message: Mapped[str | None] = mapped_column(Text)
    payload: Mapped[str | None] = mapped_column(Text)


class DownloadQueueItem(TimestampMixin, Base):
    __tablename__ = "download_queue_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int | None] = mapped_column(ForeignKey("games.id"), index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    console_slug: Mapped[str | None] = mapped_column(String(100), index=True)
    status: Mapped[str] = mapped_column(String(50), index=True, default="queued", nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)
    indexer_name: Mapped[str | None] = mapped_column(String(255))
    download_client_name: Mapped[str | None] = mapped_column(String(255))
    release_name: Mapped[str | None] = mapped_column(String(255))
    download_url: Mapped[str | None] = mapped_column(Text)
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    error_message: Mapped[str | None] = mapped_column(Text)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    game: Mapped[Game | None] = relationship(back_populates="download_queue_items")
