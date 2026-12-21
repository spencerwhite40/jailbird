"""Repo operations shared by the API, the CLI and (through the API) the MCP tools.

Flow: build -> staging/ (nothing a device can see yet) -> publish -> repo/debs + regenerated index.
Removal moves the .deb to trash/ (recoverable) and regenerates the index.
"""
from __future__ import annotations

import shutil
import time
from pathlib import Path

from ..config import Settings
from .deb import digests, read_control
from .index import Repo, RepoError
from .schemes import ALL_ARCHS
from .package import PackageError, build_package, detect_kind
from .theme import ThemeError, ThemeSource, build_theme

BuildError = (RepoError, PackageError, ThemeError, ValueError)


class RepoService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.repo = Repo(settings.repo_dir)
        self.staging = settings.data_dir / "staging"
        self.trash = settings.data_dir / "trash"

    def ensure(self) -> "RepoService":
        self.repo.ensure()
        self.staging.mkdir(parents=True, exist_ok=True)
        return self

    # ---- read ----
    def summary(self) -> dict:
        self.ensure()
        return {"repo_path": "/repo/", "apt_line": "deb <server>/repo/ ./",
                "architectures": ALL_ARCHS,
                "packages": [{k: p.get(k) for k in ("Package", "Name", "Version", "Architecture", "Section", "Depends",
                                                    "Filename", "Size", "SHA256")} for p in self.repo.packages()],
                "staged": self.staged()}

    def staged(self) -> list[dict]:
        out = []
        for p in sorted(self.staging.glob("*.deb")) if self.staging.exists() else []:
            c = read_control(p.read_bytes())
            out.append({"file": p.name, "Package": c.get("Package"), "Version": c.get("Version"),
                        "Architecture": c.get("Architecture"), "Size": p.stat().st_size})
        return out

    def themes(self, roots: list[Path]) -> list[dict]:
        found = []
        for root in roots:
            if not root.is_dir():
                continue
            for mf in sorted(root.glob("*/theme.json")):
                try:
                    src = ThemeSource.load(mf.parent)
                    found.append({"source": str(mf.parent), "id": src.meta["id"], "name": src.meta["name"],
                                  "version": src.meta["version"], "icons": len(src.icons())})
                except BuildError as e:
                    found.append({"source": str(mf.parent), "error": str(e)})
        published = [p for p in self.repo.packages() if p.get("Section") == "Themes"] if self.repo.debs.exists() else []
        return [{**t, "published": sorted({p["Architecture"] for p in published if p["Package"] == t.get("id")
                                           and p["Version"] == t.get("version")})} for t in found]

    # ---- change ----
    def build(self, source: str, schemes: list[str] | None = None, publish: bool = False,
              dry_run: bool = False, kind: str = "auto") -> dict:
        root = Path(source).expanduser().resolve()
        if not root.is_dir():
            raise PackageError(f"source folder {root} not found")
        found = detect_kind(root)
        if kind not in ("auto", found):
            raise PackageError(f"{root} is a {found} source, not a {kind}")
        kind = found
        debs = build_theme(root, schemes) if kind == "theme" else build_package(root, schemes)
        results = []
        self.ensure()
        for scheme, data in debs.items():
            ctl = read_control(data)
            name = Repo.filename_for(ctl)
            entry = {"scheme": scheme, "file": name, "Package": ctl["Package"], "Version": ctl["Version"],
                     "Architecture": ctl["Architecture"], **{k: v for k, v in digests(data).items() if k in ("SHA256", "Size")}}
            existing = self.repo.debs / name
            if existing.exists() and existing.read_bytes() != data:
                entry["conflict"] = "this version is already published with different content; bump the version"
            if not dry_run:
                (self.staging / name).write_bytes(data)
            results.append(entry)
        out = {"kind": kind, "source": str(root), "dry_run": dry_run, "built": results}
        if publish and not dry_run:
            out["published"] = self.publish([r["file"] for r in results])
        return out

    def stage_upload(self, data: bytes) -> dict:
        ctl = read_control(data)
        self.ensure()
        name = Repo.filename_for(ctl)
        (self.staging / name).write_bytes(data)
        return {"file": name, "Package": ctl.get("Package"), "Version": ctl.get("Version"),
                "Architecture": ctl.get("Architecture"), **{k: v for k, v in digests(data).items() if k in ("SHA256", "Size")}}

    def publish(self, files: list[str] | None = None, dry_run: bool = False) -> dict:
        self.ensure()
        names = files if files is not None else [p.name for p in sorted(self.staging.glob("*.deb"))]
        results, errors = [], []
        for n in names:
            p = self.staging / Path(n).name
            if not p.exists():
                errors.append({"file": n, "error": "not staged"})
                continue
            if dry_run:
                results.append({"file": p.name, "status": "would publish"})
                continue
            try:
                results.append(self.repo.add(p.read_bytes(), rebuild=False))
                p.unlink()
            except RepoError as e:
                errors.append({"file": p.name, "error": str(e)})
        index = self.repo.rebuild() if not dry_run else None
        return {"published": results, "errors": errors, "index": index, "dry_run": dry_run}

    def remove(self, package: str, version: str | None = None, arch: str | None = None,
               dry_run: bool = False) -> dict:
        self.ensure()
        matches = []
        for p in self.repo.list_files():
            c = read_control(p.read_bytes())
            if c["Package"] == package and version in (None, c["Version"]) and arch in (None, c["Architecture"]):
                matches.append(p)
        if dry_run or not matches:
            return {"would_remove" if dry_run else "removed": [m.name for m in matches], "dry_run": dry_run}
        dest = self.trash / time.strftime("%Y%m%dT%H%M%S")
        dest.mkdir(parents=True, exist_ok=True)
        for m in matches:
            shutil.move(str(m), dest / m.name)
        self.repo.rebuild()
        return {"removed": [m.name for m in matches], "recoverable_in": str(dest), "dry_run": False}

    def rebuild(self) -> dict:
        self.ensure()
        return self.repo.rebuild()
