from pydantic import BaseModel


class JobRunResource(BaseModel):
    id: int
    job_type: str
    status: str
    started_at: str | None = None
    finished_at: str | None = None
    message: str | None = None

