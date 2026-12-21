"""Kill switch. A file in the data folder, so a stop survives restarts and can be set or cleared even when the
database is the problem. While stopped, every admin call that changes anything is refused (HTTP 423); reads,
device check-ins, enrollment and the repo keep working so the fleet stays visible.

Stopping is open to every admin-token holder, Claude included. Resuming is the owner's: the MCP server has no
resume tool; `jailbird control resume` (CLI) or the Command Center does it.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .config import Settings


def _path(settings: Settings) -> Path:
    return settings.data_dir / "STOPPED.json"


def stopped(settings: Settings) -> bool:
    return _path(settings).exists()


def status(settings: Settings) -> dict:
    p = _path(settings)
    if not p.exists():
        return {"stopped": False}
    try:
        return {"stopped": True, **json.loads(p.read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return {"stopped": True, "reason": "(stop file unreadable)"}


def stop(settings: Settings, actor: str, reason: str = "") -> dict:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    _path(settings).write_text(json.dumps({"by": actor, "reason": reason,
                                           "at": datetime.now(timezone.utc).isoformat()}), encoding="utf-8")
    return status(settings)


def resume(settings: Settings, actor: str) -> dict:
    p = _path(settings)
    was = status(settings)
    if p.exists():
        p.unlink()
    return {"stopped": False, "resumed_by": actor, "was": was}
