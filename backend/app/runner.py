from __future__ import annotations

import argparse
import logging
import uvicorn

from app.bootstrap import build_app
from app.core.config import get_settings
from app.service_tools import initialize_runtime_layout
from app.tray import run_tray_server


def main() -> None:
    args = _parse_args()
    settings = get_settings()
    if args.init_runtime:
        initialize_runtime_layout()
        return

    app = build_app()
    logger = logging.getLogger("gamerr.runner")
    logger.info("Starting Gamerr", extra={"tray_mode": args.tray, "port": settings.app.port})
    if args.tray:
        run_tray_server(app, settings, open_browser=not args.no_browser)
        return

    try:
        uvicorn.run(
            app,
            host=settings.app.host,
            port=settings.app.port,
            reload=False,
            log_level=settings.app.log_level.lower(),
            log_config=None,
        )
    except Exception:
        logger.exception("Gamerr server startup failed")
        raise


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gamerr application runner")
    parser.add_argument("--init-runtime", action="store_true", help="Create ProgramData runtime directories and default config")
    parser.add_argument("--tray", action="store_true", help="Run Gamerr as a tray application")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the browser")
    return parser.parse_args()


if __name__ == "__main__":
    main()
