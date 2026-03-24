from sqlalchemy.orm import Session

from app.core.config import AppSettings
from app.db.base import Base
from app.models import Console, LibraryRoot


def create_schema(engine) -> None:
    Base.metadata.create_all(bind=engine)


def seed_initial_data(session: Session, settings: AppSettings) -> None:
    existing_consoles = {
        console.slug: console
        for console in session.query(Console).all()
    }

    for slug, console_config in settings.library.consoles.items():
        if slug not in existing_consoles:
            session.add(Console(slug=slug, name=console_config.name))

    session.flush()

    console_lookup = {
        console.slug: console
        for console in session.query(Console).all()
    }
    existing_roots = {
        root.path: root
        for root in session.query(LibraryRoot).all()
    }

    for root_config in settings.library.roots:
        if root_config.path in existing_roots:
            root = existing_roots[root_config.path]
            root.name = root_config.name
            root.console = console_lookup.get(root_config.console) if root_config.console else None
            root.is_enabled = True
            continue

        session.add(
            LibraryRoot(
                name=root_config.name,
                path=root_config.path,
                console=console_lookup.get(root_config.console) if root_config.console else None,
                is_enabled=True,
            )
        )

    session.commit()
