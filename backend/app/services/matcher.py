from __future__ import annotations

import hashlib
import re
import zlib
from pathlib import Path
import zipfile

import py7zr

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import AppSettings
from app.models import Console, DatEntry, DatRomHash, Game, LibraryRoot, RomFile
from app.schemas.scanner import ScanResponse, ScannedRom


class LibraryMatcher:
    def __init__(self, settings: AppSettings, session: Session) -> None:
        self.settings = settings
        self.session = session
        self.console_lookup = {
            console.slug: console
            for console in session.scalars(select(Console)).all()
        }
        self.root_lookup = {
            root.path: root
            for root in session.scalars(select(LibraryRoot)).all()
        }

    def sync_scan(self, scan_response: ScanResponse) -> ScanResponse:
        for rom in scan_response.roms:
            crc32, md5, sha1 = _calculate_file_hashes(rom.file_path)
            rom.crc32 = crc32
            rom.md5 = md5
            rom.sha1 = sha1
            self._upsert_rom_file(rom)

        self.session.commit()
        self.session.expire_all()

        matched_files = 0
        by_console: dict[str, int] = {}
        for rom in scan_response.roms:
            match = self.match_rom(rom)
            rom.normalized_title = match["normalized_title"]
            rom.match_status = match["match_status"]
            rom.match_provenance = match["match_provenance"]
            rom.game_id = match["game_id"]
            rom.game_title = match["game_title"]
            rom.dat_entry_id = match["dat_entry_id"]
            if match["match_status"] == "matched":
                matched_files += 1
                if rom.console_slug:
                    by_console[rom.console_slug] = by_console.get(rom.console_slug, 0) + 1

        scan_response.summary.matched_files = matched_files
        scan_response.summary.unmatched_files = scan_response.summary.total_files - matched_files
        scan_response.summary.by_console = by_console
        return scan_response

    def match_rom(self, rom: ScannedRom) -> dict[str, int | str | None]:
        normalized_title = _normalize_title_from_name(rom.file_name)
        rom_file = self.session.scalar(select(RomFile).where(RomFile.file_path == rom.file_path))
        if rom_file and rom_file.game:
            return {
                "normalized_title": normalized_title,
                "match_status": "matched",
                "match_provenance": rom_file.match_provenance or "unknown",
                "game_id": rom_file.game_id,
                "game_title": rom_file.game.title,
                "dat_entry_id": rom_file.game.dat_entries[0].id if rom_file.game.dat_entries else None,
            }

        if not rom.console_slug or rom.console_slug not in self.console_lookup:
            return {
                "normalized_title": normalized_title,
                "match_status": "unmatched",
                "match_provenance": "unmatched",
                "game_id": None,
                "game_title": None,
                "dat_entry_id": None,
            }

        console = self.console_lookup[rom.console_slug]
        dat_hash_match, provenance = self._match_by_hash(console.id, rom)
        if dat_hash_match is not None:
            if rom_file:
                rom_file.game_id = dat_hash_match.id
                rom_file.console_id = console.id
                rom_file.match_provenance = provenance
                rom_file.is_unmatched = False
            return {
                "normalized_title": normalized_title,
                "match_status": "matched",
                "match_provenance": provenance,
                "game_id": dat_hash_match.id,
                "game_title": dat_hash_match.title,
                "dat_entry_id": dat_hash_match.dat_entries[0].id if dat_hash_match.dat_entries else None,
            }

        game = self.session.scalar(
            select(Game).where(
                Game.console_id == console.id,
                Game.normalized_title == normalized_title,
            )
        )
        if game is None:
            return {
                "normalized_title": normalized_title,
                "match_status": "unmatched",
                "match_provenance": "unmatched",
                "game_id": None,
                "game_title": None,
                "dat_entry_id": None,
            }

        if rom_file:
            rom_file.game_id = game.id
            rom_file.console_id = console.id
            rom_file.match_provenance = "title_fallback"
            rom_file.is_unmatched = False
        return {
            "normalized_title": normalized_title,
            "match_status": "matched",
            "match_provenance": "title_fallback",
            "game_id": game.id,
            "game_title": game.title,
            "dat_entry_id": game.dat_entries[0].id if game.dat_entries else None,
        }

    def _upsert_rom_file(self, rom: ScannedRom) -> None:
        root = self.root_lookup.get(_root_path_from_rom(self.settings, rom))
        existing = self.session.scalar(select(RomFile).where(RomFile.file_path == rom.file_path))
        console = self.console_lookup.get(rom.console_slug) if rom.console_slug else None
        normalized_title = _normalize_title_from_name(rom.file_name)
        game_id = None
        if console:
            hash_game, provenance = self._match_by_hash(console.id, rom)
            game = hash_game or self.session.scalar(
                select(Game).where(
                    Game.console_id == console.id,
                    Game.normalized_title == normalized_title,
                )
            )
            game_id = game.id if game else None
            match_provenance = provenance if hash_game else ("title_fallback" if game else "unmatched")
        else:
            match_provenance = "unmatched"

        if existing:
            existing.library_root_id = root.id if root else existing.library_root_id
            existing.console_id = console.id if console else None
            existing.game_id = game_id
            existing.relative_path = rom.relative_path
            existing.file_name = rom.file_name
            existing.extension = rom.extension
            existing.size_bytes = rom.size_bytes
            existing.crc32 = rom.crc32
            existing.md5 = rom.md5
            existing.sha1 = rom.sha1
            existing.match_provenance = match_provenance
            existing.is_unmatched = game_id is None
            return

        if root is None:
            return

        self.session.add(
            RomFile(
                library_root_id=root.id,
                console_id=console.id if console else None,
                game_id=game_id,
                file_path=rom.file_path,
                relative_path=rom.relative_path,
                file_name=rom.file_name,
                extension=rom.extension,
                size_bytes=rom.size_bytes,
                crc32=rom.crc32,
                md5=rom.md5,
                sha1=rom.sha1,
                match_provenance=match_provenance,
                is_unmatched=game_id is None,
            )
        )

    def _match_by_hash(self, console_id: int, rom: ScannedRom) -> tuple[Game | None, str]:
        if rom.sha1:
            dat_hash = self.session.scalar(
                select(DatRomHash)
                .join(DatRomHash.dat_entry)
                .join(Game, DatEntry.game_id == Game.id)
                .where(
                    DatRomHash.sha1 == rom.sha1,
                    Game.console_id == console_id,
                )
            )
            if dat_hash and dat_hash.dat_entry.game:
                return dat_hash.dat_entry.game, "hash_sha1"

        if rom.md5:
            dat_hash = self.session.scalar(
                select(DatRomHash)
                .join(DatRomHash.dat_entry)
                .join(Game, DatEntry.game_id == Game.id)
                .where(
                    DatRomHash.md5 == rom.md5,
                    Game.console_id == console_id,
                )
            )
            if dat_hash and dat_hash.dat_entry.game:
                return dat_hash.dat_entry.game, "hash_md5"

        if rom.crc32:
            dat_hash = self.session.scalar(
                select(DatRomHash)
                .join(DatRomHash.dat_entry)
                .join(Game, DatEntry.game_id == Game.id)
                .where(
                    DatRomHash.crc32 == rom.crc32,
                    Game.console_id == console_id,
                )
            )
            if dat_hash and dat_hash.dat_entry.game:
                return dat_hash.dat_entry.game, "hash_crc32"

        return None, "unmatched"


def _normalize_title_from_name(file_name: str) -> str:
    stem = file_name.rsplit(".", 1)[0]
    stripped = re.sub(r"\[.*?\]|\(.*?\)", "", stem)
    return re.sub(r"\s{2,}", " ", stripped).strip().lower()


def _root_path_from_rom(settings: AppSettings, rom: ScannedRom) -> str | None:
    for root in settings.library.roots:
        if rom.root_name == root.name:
            return root.path
    return None


def _calculate_file_hashes(file_path: str) -> tuple[str, str, str]:
    suffix = Path(file_path).suffix.lower()
    if suffix == ".zip":
        payload = _read_zip_payload(file_path)
        return _calculate_bytes_hashes(payload)
    if suffix == ".7z":
        payload = _read_7z_payload(file_path)
        return _calculate_bytes_hashes(payload)

    crc = 0
    md5 = hashlib.md5()
    sha1 = hashlib.sha1()

    with Path(file_path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            crc = zlib.crc32(chunk, crc)
            md5.update(chunk)
            sha1.update(chunk)

    return f"{crc & 0xFFFFFFFF:08x}", md5.hexdigest(), sha1.hexdigest()


def _calculate_bytes_hashes(payload: bytes) -> tuple[str, str, str]:
    crc = zlib.crc32(payload)
    md5 = hashlib.md5(payload)
    sha1 = hashlib.sha1(payload)
    return f"{crc & 0xFFFFFFFF:08x}", md5.hexdigest(), sha1.hexdigest()


def _read_zip_payload(file_path: str) -> bytes:
    with zipfile.ZipFile(file_path, "r") as archive:
        member = _select_archive_member(archive.infolist(), lambda item: item.filename, lambda item: item.file_size)
        with archive.open(member, "r") as handle:
            return handle.read()


def _read_7z_payload(file_path: str) -> bytes:
    with py7zr.SevenZipFile(file_path, mode="r") as archive:
        members = archive.list()
        member = _select_archive_member(members, lambda item: item.filename, lambda item: item.uncompressed)
        extracted = archive.readall()
        payload = extracted.get(member.filename)
        if payload is None:
            raise FileNotFoundError(f"Unable to read 7z member: {member.filename}")
        return payload.read()


def _select_archive_member(items, name_getter, size_getter):
    candidates = []
    for item in items:
        name = name_getter(item)
        lower_name = name.lower()
        if lower_name.endswith("/"):
            continue
        if any(lower_name.endswith(ignored) for ignored in (".txt", ".nfo", ".sfv", ".jpg", ".png", ".cue", ".m3u")):
            continue
        candidates.append(item)

    if not candidates:
        raise FileNotFoundError("No ROM payload found in archive")

    return max(candidates, key=lambda item: (size_getter(item) or 0, name_getter(item).lower()))
