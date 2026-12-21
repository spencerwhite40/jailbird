"""jb.prepare: before a playbook runs, gather every file its tools need for the chosen host, prove each one by
SHA-256, and (optionally) stage them on the host computer.

Where files come from, in order: the repo's own toolbox (manifest.json `filename`, checked against its sha256),
then the home vault store (data/vault/blobs/<sha256>, re-hashed). Which files: every manifest entry for the
playbook's tools whose platform fits the host OS (a Windows host gets the .exe/Windows builds, a Mac the macOS
builds; IPAs and device-side debs go with every host, they're installed from it). Nothing is downloaded from the
internet here: a missing file is reported with where the vault index says it came from.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from . import knowledge as kn
from . import vault
from .config import Settings

HOST_PLATFORMS = {"windows": {"windows", "win", "win32", "win64"}, "macos": {"mac", "macos", "osx"},
                  "linux": {"linux"}}
EVERY_HOST = {"ios", "device", "ipa", "iphoneos", "any", "all", None, ""}


def _platform_of(e: dict) -> str | None:
    p = (e.get("platform") or "").lower() or None
    if p:
        return p
    f = (e.get("filename") or "").lower()
    if f.endswith((".exe", ".msi")) or "windows" in f or "win32" in f or "win64" in f:
        return "windows"
    if f.endswith((".dmg", ".pkg")) or "macos" in f or "_mac" in f or "-mac" in f or "osx" in f:
        return "macos"
    if "linux" in f:
        return "linux"
    if f.endswith((".ipa", ".tipa", ".deb")):
        return "ios"
    return None


def host_os(playbook_key: str) -> str:
    profile = playbook_key.rsplit("|", 1)[-1]
    p = kn.repo_root() / "toolbox/hosts/profiles" / f"{profile}.json"
    return json.loads(p.read_text()).get("host_os", "windows") if p.exists() else "windows"


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gather(settings: Settings, pb: dict) -> dict[str, Any]:
    os_ = host_os(pb["key"])
    tools = sorted({ph.get("tool") for ph in pb["doc"].get("phases", []) if ph.get("tool")})
    root = kn.repo_root()
    cat = vault.catalog(settings)
    files, missing = [], []
    for tool in tools:
        entries = kn.vault_search(tool, 200).get("manifest", [])
        entries = [e for e in entries if (e.get("tool") or "").lower() == tool.lower()]
        fit = [e for e in entries if _platform_of(e) in EVERY_HOST or _platform_of(e) in HOST_PLATFORMS.get(os_, set())]
        if not fit:
            missing.append({"tool": tool, "reason": f"no archived file for a {os_} host"})
        for e in fit:
            want = e.get("sha256")
            src, where = None, None
            repo_file = root / e["filename"] if e.get("filename") else None
            if repo_file and repo_file.exists() and want and _sha(repo_file) == want:
                src, where = repo_file, "repo"
            elif want and want in cat:
                blob = settings.data_dir / "vault" / "blobs" / want
                if blob.exists() and _sha(blob) == want:
                    src, where = blob, "vault"
            row = {"tool": tool, "id": e.get("id"), "file": Path(e.get("filename") or e.get("id") or "x").name,
                   "platform": _platform_of(e), "sha256": want, "bytes": e.get("size_bytes"),
                   "environment_setup": e.get("environment_setup")}
            if src:
                files.append({**row, "source": where, "path": str(src)})
            else:
                missing.append({**row, "reason": "not in the repo or the vault store (or its hash changed)"})
    return {"playbook": pb["id"], "key": pb["key"], "host_os": os_, "tools": tools, "ready": not missing,
            "files": files, "missing": missing}
