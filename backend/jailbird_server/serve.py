"""Run both listeners in one process: HTTPS (everything) and plain HTTP (legacy check-in only)."""
from __future__ import annotations

import asyncio

import uvicorn

from .app import create_app
from .config import Settings
from .tls import ensure_certs


async def serve(settings: Settings, http_legacy: bool = True) -> None:
    _, crt, key = ensure_certs(settings)
    main = create_app(settings, "https")
    from .scheduler import start
    start(settings, main.state.firmware)          # recurring jobs (blobs, signing watch, alerts)
    servers = [uvicorn.Server(uvicorn.Config(main, host=settings.bind_host,
                                             port=settings.https_port, ssl_certfile=crt, ssl_keyfile=key,
                                             log_level="info", proxy_headers=False))]
    if http_legacy:
        servers.append(uvicorn.Server(uvicorn.Config(create_app(settings, "http-legacy"), host=settings.bind_host,
                                                     port=settings.http_port, log_level="info",
                                                     proxy_headers=False)))
    await asyncio.gather(*(s.serve() for s in servers))


def _file_logging(settings: Settings) -> None:
    """Also keep the server log in the data folder (rotated, 5 x 2 MB) so backend_logs can read it."""
    import logging
    from logging.handlers import RotatingFileHandler
    d = settings.data_dir / "logs"
    d.mkdir(parents=True, exist_ok=True)
    h = RotatingFileHandler(d / "backend.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "jailbird"):
        logging.getLogger(name).addHandler(h)


def run(settings: Settings, http_legacy: bool = True) -> None:
    _file_logging(settings)
    asyncio.run(serve(settings, http_legacy))
