from pydantic import BaseModel, Field


class DuplicateCandidate(BaseModel):
    file_path: str
    file_name: str
    console_slug: str | None = None
    normalized_title: str
    regions: list[str] = Field(default_factory=list)
    versions: list[str] = Field(default_factory=list)
    dump_flags: list[str] = Field(default_factory=list)
    preference_score: int = 0
    is_preferred_copy: bool = False


class DuplicateGroup(BaseModel):
    group_key: str
    console_slug: str | None = None
    title: str
    preferred_file_path: str | None = None
    candidates: list[DuplicateCandidate] = Field(default_factory=list)


class RegionIssue(BaseModel):
    file_path: str
    file_name: str
    console_slug: str | None = None
    normalized_title: str
    regions: list[str] = Field(default_factory=list)
    dump_flags: list[str] = Field(default_factory=list)
    issue_types: list[str] = Field(default_factory=list)


class DuplicateAnalysisSummary(BaseModel):
    total_files: int = 0
    duplicate_groups: int = 0
    duplicate_files: int = 0
    flagged_region_issues: int = 0


class DuplicateAnalysisResponse(BaseModel):
    summary: DuplicateAnalysisSummary
    groups: list[DuplicateGroup] = Field(default_factory=list)
    region_issues: list[RegionIssue] = Field(default_factory=list)
