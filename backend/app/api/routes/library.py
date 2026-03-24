from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import AppSettings, get_settings
from app.db.session import get_db_session
from app.schemas.library import (
    ConsoleResource,
    GameResource,
    LibraryRootResource,
    LibrarySummaryResponse,
    RomFileResource,
)
from app.services.catalog import CatalogService

router = APIRouter(tags=["library"])


@router.get("/library/summary", response_model=LibrarySummaryResponse)
def get_library_summary(
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> LibrarySummaryResponse:
    return CatalogService(settings, session).library_summary()


@router.get("/consoles", response_model=list[ConsoleResource])
def list_consoles(
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> list[ConsoleResource]:
    return CatalogService(settings, session).list_consoles()


@router.get("/library-roots", response_model=list[LibraryRootResource])
def list_library_roots(
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> list[LibraryRootResource]:
    return CatalogService(settings, session).list_library_roots()


@router.get("/games", response_model=list[GameResource])
def list_games(
    console: str | None = None,
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> list[GameResource]:
    return CatalogService(settings, session).list_games(console)


@router.get("/roms", response_model=list[RomFileResource])
def list_roms(
    console: str | None = None,
    settings: AppSettings = Depends(get_settings),
    session: Session = Depends(get_db_session),
) -> list[RomFileResource]:
    return CatalogService(settings, session).list_rom_files(console)
