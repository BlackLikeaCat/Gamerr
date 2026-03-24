from __future__ import annotations

from io import BytesIO
import logging
from pathlib import Path
from threading import Event, Thread
import base64
import time
import webbrowser

from fastapi import FastAPI
import pystray
import uvicorn
from PIL import Image, ImageDraw

from app.core.config import AppSettings


ICON_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAIAAAAlC+aJAAAA2klEQVR4nO3YwQqCQBRA0dH4/7+8"
    "dAsMdqQ2LxyitD0zM8MTh1JmQghhQv7T1vY85M4W4g1n0s4p3t7z1v9w0p2m3qkY5d1p5q7rj8p4C"
    "wAIAAwADAAMAAwADAAMAAwADANN4Qj5G5k8s7mK1h3Zb0p2V2x7a5J6w7m0Q4aWmPqN5Y4u2jYQxH"
    "O9q3h8Q2m7j2p4b1S0u0Xv8t0g7S3xQ0A5r9mW1sR+3X3rQbK9g7uP4Wv8rYh4f5c0dR3xq8jJ7QdD"
    "9TQY7Vg3s2w8pC4t9rM7oQYAAwADAAMAAwADAAMAAwADAAPgASb4Wv1x+V0AAAAASUVORK5CYII="
)


logger = logging.getLogger("gamerr.tray")


def run_tray_server(app: FastAPI, settings: AppSettings, open_browser: bool = True) -> None:
    server = _build_server(app, settings)
    server_started = Event()
    stop_requested = Event()

    def serve() -> None:
        server_started.set()
        try:
            logger.info("Starting tray-hosted server", extra={"port": settings.app.port})
            server.run()
        except Exception:
            logger.exception("Tray-hosted server crashed")
            raise
        finally:
            stop_requested.set()

    server_thread = Thread(target=serve, name="gamerr-uvicorn", daemon=True)
    server_thread.start()

    if open_browser:
        _open_browser_when_ready(settings)

    icon = pystray.Icon(
        "Gamerr",
        _build_icon(),
        "Gamerr",
        menu=pystray.Menu(
            pystray.MenuItem("Open Gamerr", lambda icon, item: _open_browser(settings)),
            pystray.MenuItem("Exit", lambda icon, item: _shutdown(icon, server)),
        ),
    )

    server_started.wait(timeout=5)
    icon.run()
    stop_requested.wait(timeout=5)


def _build_server(app: FastAPI, settings: AppSettings) -> uvicorn.Server:
    config = uvicorn.Config(
        app,
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        log_level=settings.app.log_level.lower(),
        log_config=None,
    )
    return uvicorn.Server(config)


def _build_icon() -> Image.Image:
    try:
        return Image.open(BytesIO(base64.b64decode(ICON_PNG_BASE64)))
    except Exception:
        image = Image.new("RGBA", (64, 64), (10, 16, 22, 255))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((8, 8, 56, 56), radius=14, fill=(26, 46, 71, 255), outline=(103, 184, 255, 255))
        draw.text((20, 18), "G", fill=(128, 255, 202, 255))
        return image


def _open_browser_when_ready(settings: AppSettings) -> None:
    def delayed_open() -> None:
        for _ in range(40):
            time.sleep(0.25)
            try:
                _open_browser(settings)
                return
            except Exception:
                continue

    Thread(target=delayed_open, name="gamerr-browser", daemon=True).start()


def _open_browser(settings: AppSettings) -> None:
    webbrowser.open(_build_url(settings), new=2)


def _build_url(settings: AppSettings) -> str:
    host = "localhost" if settings.app.host in {"0.0.0.0", "::"} else settings.app.host
    return f"http://{host}:{settings.app.port}"


def _shutdown(icon: pystray.Icon, server: uvicorn.Server) -> None:
    server.should_exit = True
    icon.stop()
