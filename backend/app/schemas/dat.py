from pydantic import BaseModel, Field


class RomHashInfo(BaseModel):
    name: str
    size: int | None = None
    crc: str | None = None
    md5: str | None = None
    sha1: str | None = None
    status: str | None = None


class DatGameEntry(BaseModel):
    source_id: str
    title: str
    description: str | None = None
    source_name: str | None = None
    console_hint: str | None = None
    year: str | None = None
    manufacturer: str | None = None
    category: str | None = None
    regions: list[str] = Field(default_factory=list)
    versions: list[str] = Field(default_factory=list)
    dump_flags: list[str] = Field(default_factory=list)
    roms: list[RomHashInfo] = Field(default_factory=list)


class DatImportSummary(BaseModel):
    source_name: str | None = None
    source_description: str | None = None
    source_version: str | None = None
    total_games: int = 0
    total_roms: int = 0


class DatImportResult(BaseModel):
    summary: DatImportSummary
    games: list[DatGameEntry] = Field(default_factory=list)

