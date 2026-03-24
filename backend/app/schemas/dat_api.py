from pydantic import BaseModel

from app.schemas.dat import DatImportSummary


class DatImportRequest(BaseModel):
    file_path: str
    console_slug: str | None = None
    source_type: str = "logiqx"


class DatImportResponse(BaseModel):
    job_id: int
    dat_source_id: int
    summary: DatImportSummary
