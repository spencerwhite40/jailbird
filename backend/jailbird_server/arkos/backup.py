"""Copies of the records. The database is copied with SQLite's own online backup (safe while the server runs) into
<data>/backups/ark-<time>/ with settings.json, the newest KEEP are kept, and when `backup_dir` is set (a removable
drive, a second disk) the same folder is copied there too. Restoring is `jailbird restore <folder>` with the server
stopped. The library index is not copied: it is rebuilt from the library folders."""
from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from ..config import Settings

KEEP = 14


def _dirs(root: Path) -> list[Path]:
    return sorted([p for p in root.glob("ark-*") if p.is_dir() and (p / "jailbird.db").exists()])


def run(settings: Settings, now: datetime | None = None) -> dict[str, Any]:
    cfg = Settings.load(settings.data_dir).arkos or {}
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    root = settings.data_dir / "backups"
    dest, n = root / f"ark-{stamp}", 1
    while dest.exists():                      # two backups in the same second
        n += 1
        dest = root / f"ark-{stamp}-{n}"
    dest.mkdir(parents=True)
    src = sqlite3.connect(settings.db_path)
    out = sqlite3.connect(dest / "jailbird.db")
    try:
        src.backup(out)
        ok = out.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        out.close()
        src.close()
    if ok != "ok":
        shutil.rmtree(dest, ignore_errors=True)
        raise RuntimeError(f"backup failed its integrity check: {ok}")
    if settings.settings_path.exists():
        shutil.copy2(settings.settings_path, dest / "settings.json")
    keep = int(cfg.get("backup_keep", KEEP))
    for old in _dirs(root)[:-keep]:
        shutil.rmtree(old, ignore_errors=True)
    result = {"folder": str(dest), "bytes": (dest / "jailbird.db").stat().st_size, "kept": len(_dirs(root)), "copied_to": None,
              "copy_error": None}
    extra = cfg.get("backup_dir")
    if extra:
        target = Path(extra).expanduser()
        try:
            if not target.is_dir():
                raise OSError(f"{target} is not there (drive unplugged?)")
            shutil.copytree(dest, target / dest.name)
            for old in _dirs(target)[:-keep]:
                shutil.rmtree(old, ignore_errors=True)
            result["copied_to"] = str(target / dest.name)
        except OSError as e:
            result["copy_error"] = str(e)
    return result


def listing(settings: Settings) -> list[dict[str, Any]]:
    return [{"folder": str(p), "name": p.name, "bytes": (p / "jailbird.db").stat().st_size}
            for p in reversed(_dirs(settings.data_dir / "backups"))]


def restore(settings: Settings, folder: Path) -> dict[str, Any]:
    """Put a backup back. The server must be stopped. The current database is kept beside it as jailbird.db.before-restore."""
    src = Path(folder) / "jailbird.db"
    if not src.exists():
        raise FileNotFoundError(f"{src} not found")
    con = sqlite3.connect(src)
    try:
        ok = con.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        con.close()
    if ok != "ok":
        raise RuntimeError(f"that backup is damaged: {ok}")
    saved = None
    if settings.db_path.exists():
        saved = settings.db_path.with_name("jailbird.db.before-restore")
        shutil.copy2(settings.db_path, saved)
    for extra in ("-wal", "-shm"):
        Path(str(settings.db_path) + extra).unlink(missing_ok=True)
    shutil.copy2(src, settings.db_path)
    return {"restored_from": str(folder), "previous_kept_as": str(saved) if saved else None}
