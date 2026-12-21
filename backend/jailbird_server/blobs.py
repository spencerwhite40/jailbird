"""SHSH blobs: save Apple's signing tickets for a device while a version is still signed, so a later restore or
downgrade to it stays possible (futurerestore / Legacy iOS Kit routes). Uses tsschecker (archived in the vault:
1Conan/tsschecker build 450 for Windows, macOS and Linux). Blobs live in data/blobs/<ECID>/, one folder per
device chip, never on a cloud host.

What a blob needs comes from the device's own USB read (diag_full): ECID (UniqueChipID), the model identifier
and the board config (HardwareModel). Nothing is guessed.
"""
from __future__ import annotations

import hashlib
import os
import plistlib
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .config import Settings

VERSION_RE = re.compile(r"^\d+(\.\d+){1,3}$")


class BlobError(Exception):
    pass


def tsschecker_path(settings: Settings) -> str:
    p = os.environ.get("JAILBIRD_TSSCHECKER") or getattr(settings, "tsschecker", "") or shutil.which("tsschecker")
    if not p or not Path(p).exists():
        raise BlobError("tsschecker not found: put it on PATH or set settings.json \"tsschecker\" "
                        "(the vault has it: vault_search tsschecker, then vault_fetch)")
    return p


def device_params(d) -> dict[str, str]:
    ident = ((d.diagnostics or {}).get("usb") or {}).get("identity") or {}
    ecid = ident.get("UniqueChipID")
    board = ident.get("HardwareModel")
    model = d.product_type or ident.get("ProductType")
    missing = [n for n, v in (("ECID", ecid), ("board config", board), ("model", model)) if not v]
    if missing:
        raise BlobError(f"{d.name}: no {', '.join(missing)} on record yet: plug it in and run diag_full once")
    ecid_hex = f"{ecid:X}" if isinstance(ecid, int) else str(ecid).upper().removeprefix("0X")
    if not re.fullmatch(r"[0-9A-F]{1,16}", ecid_hex):
        raise BlobError("ECID on record is malformed")
    return {"ecid": ecid_hex, "board": str(board).lower(), "model": model}


def folder(settings: Settings, ecid: str) -> Path:
    return settings.data_dir / "blobs" / ecid


def save(settings: Settings, d, versions: list[str], dry_run: bool = False, timeout: float = 120) -> dict[str, Any]:
    p = device_params(d)
    bad = [v for v in versions if not VERSION_RE.match(v)]
    if bad or not versions:
        raise BlobError(f"name versions like 6.1.6 (got {bad or 'none'})")
    dest = folder(settings, p["ecid"])
    cmds = [[tsschecker_path(settings) if not dry_run else "tsschecker", "-d", p["model"], "-B", p["board"],
             "-e", p["ecid"], "-i", v, "-s", "--save-path", str(dest)] for v in versions]
    if dry_run:
        return {"dry_run": True, **p, "dest": str(dest), "commands": [" ".join(c) for c in cmds]}
    dest.mkdir(parents=True, exist_ok=True)
    before = {f.name for f in dest.iterdir()}
    results = []
    for v, cmd in zip(versions, cmds):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            out = (r.stdout + r.stderr)[-2000:]
            results.append({"version": v, "exit_status": r.returncode,
                            "saved": r.returncode == 0 and "saved" in out.lower(), "output": out})
        except subprocess.TimeoutExpired:
            results.append({"version": v, "exit_status": None, "saved": False, "output": "timed out"})
    new = sorted(f.name for f in dest.iterdir() if f.name not in before)
    return {**p, "dest": str(dest), "results": results, "new_files": new}


def inspect(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    info: dict[str, Any] = {"file": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    try:
        pl = plistlib.loads(data)
        info["ticket"] = "img4 (ApImg4Ticket)" if "ApImg4Ticket" in pl else ("APTicket" if "APTicket" in pl else None)
        info["generator"] = pl.get("generator")
        info["valid_structure"] = info["ticket"] is not None
    except Exception:  # noqa: BLE001 - reported, not raised
        info["valid_structure"] = False
    m = re.search(r"_(\d+(?:\.\d+)+)-([0-9A-Za-z]+)_", path.name)
    if m:
        info["version"], info["build"] = m.group(1), m.group(2)
    return info


def listing(settings: Settings, d) -> dict[str, Any]:
    p = device_params(d)
    dest = folder(settings, p["ecid"])
    files = sorted(dest.glob("*.shsh*")) if dest.exists() else []
    return {**p, "dest": str(dest), "count": len(files), "blobs": [inspect(f) for f in files]}
