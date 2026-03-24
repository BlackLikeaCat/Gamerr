from pydantic import BaseModel, Field


class ScannedRom(BaseModel):
    file_path: str
    root_name: str
    file_name: str
    relative_path: str
    extension: str
    size_bytes: int
    console_slug: str | None = None
    console_name: str | None = None
    detection_source: str | None = None
    crc32: str | None = None
    md5: str | None = None
    sha1: str | None = None
    normalized_title: str | None = None
    match_status: str = "unmatched"
    match_provenance: str = "unmatched"
    game_id: int | None = None
    game_title: str | None = None
    dat_entry_id: int | None = None


class ScanSummary(BaseModel):
    total_files: int = 0
    matched_files: int = 0
    unmatched_files: int = 0
    skipped_files: int = 0
    by_console: dict[str, int] = Field(default_factory=dict)


class ScanResponse(BaseModel):
    summary: ScanSummary
    roms: list[ScannedRom]
    warnings: list[str] = Field(default_factory=list)
