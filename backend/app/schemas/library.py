from pydantic import BaseModel, Field


class ConsoleStats(BaseModel):
    console_slug: str
    console_name: str
    total_games: int = 0
    matched_files: int = 0
    missing_titles: int = 0
    duplicate_groups: int = 0


class LibrarySummaryResponse(BaseModel):
    total_roms: int = 0
    matched_roms: int = 0
    unmatched_roms: int = 0
    duplicate_groups: int = 0
    duplicate_files: int = 0
    region_issues: int = 0
    consoles: list[ConsoleStats] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ConsoleResource(BaseModel):
    id: int
    slug: str
    name: str
    root_count: int = 0
    game_count: int = 0


class LibraryRootResource(BaseModel):
    id: int
    name: str
    path: str
    console_slug: str | None = None
    is_enabled: bool


class GameResource(BaseModel):
    id: int
    console_slug: str
    title: str
    normalized_title: str
    release_year: int | None = None
    developer: str | None = None
    publisher: str | None = None
    genre: str | None = None
    region_summary: str | None = None
    version_summary: str | None = None
    metadata_count: int = 0
    rom_count: int = 0
    best_match_provenance: str | None = None
    hash_verified_roms: int = 0
    title_fallback_roms: int = 0
    unmatched_roms: int = 0


class RomFileResource(BaseModel):
    id: int
    file_name: str
    file_path: str
    relative_path: str
    console_slug: str | None = None
    game_title: str | None = None
    size_bytes: int
    crc32: str | None = None
    md5: str | None = None
    sha1: str | None = None
    match_provenance: str | None = None
    is_unmatched: bool
