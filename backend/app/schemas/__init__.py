from app.schemas.dat import DatGameEntry, DatImportResult, DatImportSummary, RomHashInfo
from app.schemas.dat_api import DatImportRequest, DatImportResponse
from app.schemas.download import (
    DownloadQueueItemResource,
    DownloadQueueResponse,
    DownloadQueueSummary,
    QueueEnqueueRequest,
    QueueEnqueueResponse,
)
from app.schemas.duplicates import (
    DuplicateAnalysisResponse,
    DuplicateAnalysisSummary,
    DuplicateCandidate,
    DuplicateGroup,
    RegionIssue,
)
from app.schemas.jobs import JobRunResource
from app.schemas.library import (
    ConsoleResource,
    ConsoleStats,
    GameResource,
    LibraryRootResource,
    LibrarySummaryResponse,
    RomFileResource,
)
from app.schemas.metadata import (
    MetadataImageSet,
    MetadataResult,
    MetadataSearchQuery,
    MetadataSearchResponse,
    ProviderStatus,
)
from app.schemas.scanner import ScanResponse, ScannedRom, ScanSummary

__all__ = [
    "DatGameEntry",
    "DatImportRequest",
    "DatImportResult",
    "DatImportResponse",
    "DatImportSummary",
    "DownloadQueueItemResource",
    "DownloadQueueResponse",
    "DownloadQueueSummary",
    "DuplicateAnalysisResponse",
    "DuplicateAnalysisSummary",
    "DuplicateCandidate",
    "DuplicateGroup",
    "ConsoleResource",
    "ConsoleStats",
    "GameResource",
    "JobRunResource",
    "LibraryRootResource",
    "LibrarySummaryResponse",
    "RomFileResource",
    "MetadataImageSet",
    "MetadataResult",
    "MetadataSearchQuery",
    "MetadataSearchResponse",
    "ProviderStatus",
    "QueueEnqueueRequest",
    "QueueEnqueueResponse",
    "RegionIssue",
    "RomHashInfo",
    "ScanResponse",
    "ScannedRom",
    "ScanSummary",
]
