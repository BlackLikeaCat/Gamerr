from pydantic import BaseModel, Field


class MetadataSearchQuery(BaseModel):
    title: str
    console_name: str | None = None
    release_year: int | None = None
    preferred_regions: list[str] = Field(default_factory=list)
    preferred_languages: list[str] = Field(default_factory=list)


class MetadataImageSet(BaseModel):
    cover_url: str | None = None
    box_art_url: str | None = None
    screenshots: list[str] = Field(default_factory=list)


class MetadataResult(BaseModel):
    provider: str
    provider_game_id: str | None = None
    title: str
    overview: str | None = None
    release_year: int | None = None
    genre: str | None = None
    developer: str | None = None
    publisher: str | None = None
    community_rating: float | None = None
    regions: list[str] = Field(default_factory=list)
    version_notes: list[str] = Field(default_factory=list)
    images: MetadataImageSet = Field(default_factory=MetadataImageSet)
    raw_payload: dict | None = None
    confidence: float = 0.0


class ProviderStatus(BaseModel):
    provider: str
    enabled: bool
    available: bool
    reason: str | None = None


class MetadataSearchResponse(BaseModel):
    query: MetadataSearchQuery
    statuses: list[ProviderStatus] = Field(default_factory=list)
    results: list[MetadataResult] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
