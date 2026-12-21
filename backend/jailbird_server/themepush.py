"""Phase 4: push a theme to the fleet at runtime, no reinstall.

The theming engines (WinterBoard, Anemone, SnowBoard) read the files in /Library/Themes/<Name>.theme, so updating
those files and respringing changes the look on every era. The backend builds the same per-scheme file set the
.deb pipeline makes (repo/theme.py), stores every file once by SHA-256 (served at /assets/<sha256>), and gives each
device a manifest for its package scheme. The ARK agent (`ark theme sync`) downloads only what changed, verifies
every hash, writes into the theme folder and removes files the theme no longer has.

Manifest text (one line each, shell-parseable; paths are relative to the .theme folder and contain no "..",
and come last on the line so they may contain spaces):
  THEME_ID=com.arkproject.theme   NAME=ARK   VERSION=1.0.0   SCHEME=rootless   MANIFEST=<sha256 of the F lines>
  RESPRING=0|1
  F <sha256> <bytes> <relative path>
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from sqlmodel import select

from . import selectors
from .config import Settings
from .db import session
from .models import Device, ThemeAssignment
from .repo.schemes import BY_ARCH, SCHEMES
from .repo.theme import ThemeSource, theme_files


class PushError(ValueError):
    pass


def store(settings: Settings) -> Path:
    p = settings.data_dir / "theme_store"
    (p / "blobs").mkdir(parents=True, exist_ok=True)
    (p / "manifests").mkdir(parents=True, exist_ok=True)
    return p


def _manifest_path(settings: Settings, theme_id: str, version: str, scheme: str) -> Path:
    return store(settings) / "manifests" / f"{theme_id}_{version}_{scheme}.json"


def build_manifests(settings: Settings, source: str) -> dict:
    src = ThemeSource.load(Path(source).expanduser())
    st = store(settings)
    out = {}
    for name, scheme in SCHEMES.items():
        base = scheme.path(f"/Library/Themes/{src.meta['name']}.theme").rstrip("/") + "/"
        files = []
        for f in theme_files(src, scheme):
            rel = f.path[len(base):]
            if not f.path.startswith(base) or ".." in rel.split("/"):
                raise PushError(f"unexpected path {f.path}")
            sha = hashlib.sha256(f.data).hexdigest()
            blob = st / "blobs" / sha
            if not blob.exists():
                blob.write_bytes(f.data)
            files.append({"path": rel, "sha256": sha, "size": len(f.data)})
        files.sort(key=lambda x: x["path"])
        flines = "".join(f"F {x['sha256']} {x['size']} {x['path']}\n" for x in files)
        m = {"theme_id": src.meta["id"], "name": src.meta["name"], "version": src.meta["version"], "scheme": name,
             "manifest": hashlib.sha256(flines.encode()).hexdigest(), "files": files}
        _manifest_path(settings, src.meta["id"], src.meta["version"], name).write_text(json.dumps(m, indent=1))
        out[name] = {"files": len(files), "bytes": sum(x["size"] for x in files), "manifest": m["manifest"]}
    return {"theme_id": src.meta["id"], "name": src.meta["name"], "version": src.meta["version"], "schemes": out}


def push(settings: Settings, source: str, select_: str = "all", respring: bool = False, dry_run: bool = False) -> dict:
    try:
        terms = selectors.parse(select_)
    except selectors.SelectorError as e:
        raise PushError(str(e)) from None
    built = build_manifests(settings, source) if not dry_run else None
    with session(settings) as s:
        targets = [d for d in s.exec(select(Device).where(Device.revoked == False)) if selectors.matches(d, terms)]  # noqa: E712
        out = {"selector": select_, "targets": [{"id": d.id, "name": d.name, "package_scheme": d.package_scheme}
                                                for d in targets], "dry_run": dry_run}
        if dry_run:
            src = ThemeSource.load(Path(source).expanduser())
            out.update({"theme_id": src.meta["id"], "version": src.meta["version"]})
            return out
        # earlier pushes stay active underneath: the newest matching one wins, and withdrawing it (theme_rollback)
        # brings the previous one back
        a = ThemeAssignment(selector=select_, theme_id=built["theme_id"], name=built["name"], version=built["version"],
                            respring=respring)
        s.add(a)
        s.commit()
        out.update({"assignment": a.id, **built,
                    "note": "devices pick it up at their next check-in (every 15 min) or with `ark theme sync`; "
                            "the theme must be enabled once in the device's engine"})
        return out


def assignments(settings: Settings) -> list[dict]:
    with session(settings) as s:
        rows = s.exec(select(ThemeAssignment).order_by(ThemeAssignment.created_at.desc()).limit(200)).all()
        return [r.model_dump(mode="json") for r in rows]


def unassign(settings: Settings, assignment_id: str) -> bool:
    with session(settings) as s:
        a = s.get(ThemeAssignment, assignment_id)
        if not a or not a.active:
            return False
        a.active = False
        s.add(a)
        s.commit()
        return True


def for_device(settings: Settings, s, dev: Device) -> tuple[ThemeAssignment, dict] | None:
    scheme = BY_ARCH.get(dev.package_scheme or "")
    if not scheme:
        return None
    for a in s.exec(select(ThemeAssignment).where(ThemeAssignment.active == True)  # noqa: E712
                    .order_by(ThemeAssignment.created_at.desc())):
        try:
            if not selectors.matches(dev, selectors.parse(a.selector)):
                continue
        except selectors.SelectorError:
            continue
        p = _manifest_path(settings, a.theme_id, a.version, scheme.name)
        if p.exists():
            return a, json.loads(p.read_text())
    return None


def manifest_text(a: ThemeAssignment, m: dict) -> str:
    head = (f"THEME_ID={m['theme_id']}\nNAME={m['name']}\nVERSION={m['version']}\nSCHEME={m['scheme']}\n"
            f"MANIFEST={m['manifest']}\nRESPRING={1 if a.respring else 0}\n")
    return head + "".join(f"F {f['sha256']} {f['size']} {f['path']}\n" for f in m["files"])
