"""The Jailbird APT repo on disk: a flat repo (`deb <url>/repo/ ./`) readable by every package manager.

Layout (inside the server's data folder):
  repo/Release, repo/Packages(+.gz .bz2 .xz), repo/debs/<package>_<version>_<arch>.deb, repo/CydiaIcon.png

Why each piece (sources in toolbox/devplatform/sources):
- Release declares every scheme's architecture (iphoneos-arm iphoneos-arm64 iphoneos-arm64e): Sileo, Cydia and
  apt refuse a repo that doesn't list the device's architecture (Rootless.wiki; rule TWEAK-ROOTLESS).
- Packages in four compressions: old Cydia reads .bz2/.gz, apt and Sileo prefer .xz; the plain file is the fallback.
- MD5Sum, SHA1 and SHA256 sections in Release and MD5sum/SHA1/SHA256 per package, so old and new clients both verify.
- Versions are immutable: re-adding the same package/version/arch with different content is refused.
"""
from __future__ import annotations

import bz2
import gzip
import lzma
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

from .deb import digests, format_control, read_control
from .schemes import ALL_ARCHS

INDEX_FILES = ("Packages", "Packages.gz", "Packages.bz2", "Packages.xz")
SAFE = re.compile(r"[^A-Za-z0-9.+~-]")


@dataclass
class RepoMeta:
    origin: str = "ARK Project"
    label: str = "ARK Project"
    description: str = "ARK Project: themes, the ARK Hub and tools for every jailbreak era"
    suite: str = "stable"
    codename: str = "ark"
    version: str = "1.0"


class RepoError(ValueError):
    pass


class Repo:
    def __init__(self, root: Path, meta: RepoMeta | None = None):
        self.root = Path(root)
        self.debs = self.root / "debs"
        self.meta = meta or RepoMeta()

    def ensure(self) -> "Repo":
        self.debs.mkdir(parents=True, exist_ok=True)
        assets = Path(__file__).with_name("assets")
        for icon in ("CydiaIcon.png", "CydiaIcon@2x.png"):   # repo icon shown by Cydia, Sileo and Zebra
            if (assets / icon).exists() and not (self.root / icon).exists():
                shutil.copyfile(assets / icon, self.root / icon)
        if not (self.root / "Release").exists():
            self.rebuild()
        return self

    @staticmethod
    def filename_for(control: dict[str, str]) -> str:
        return "_".join(SAFE.sub("_", control[k]) for k in ("Package", "Version", "Architecture")) + ".deb"

    def add(self, deb: bytes, rebuild: bool = True) -> dict[str, str]:
        ctl = read_control(deb)
        for req in ("Package", "Version", "Architecture"):
            if not ctl.get(req):
                raise RepoError(f"package has no {req}")
        if ctl["Architecture"] not in ALL_ARCHS + ["all"]:
            raise RepoError(f"architecture {ctl['Architecture']} isn't one this repo serves ({', '.join(ALL_ARCHS)})")
        self.ensure()
        dest = self.debs / self.filename_for(ctl)
        if dest.exists():
            if dest.read_bytes() == deb:
                return {"file": f"debs/{dest.name}", "status": "unchanged", **{k: ctl[k] for k in ("Package", "Version", "Architecture")}}
            raise RepoError(f"{ctl['Package']} {ctl['Version']} ({ctl['Architecture']}) already exists with different "
                            "content; bump the version")
        dest.write_bytes(deb)
        if rebuild:
            self.rebuild()
        return {"file": f"debs/{dest.name}", "status": "added", **{k: ctl[k] for k in ("Package", "Version", "Architecture")}}

    def remove(self, package: str, version: str | None = None, arch: str | None = None) -> list[str]:
        removed = []
        for p in self.list_files():
            c = read_control(p.read_bytes())
            if c["Package"] == package and version in (None, c["Version"]) and arch in (None, c["Architecture"]):
                p.unlink()
                removed.append(p.name)
        if removed:
            self.rebuild()
        return removed

    def list_files(self) -> list[Path]:
        return sorted(self.debs.glob("*.deb")) if self.debs.exists() else []

    def packages(self) -> list[dict[str, str]]:
        out = []
        for p in self.list_files():
            data = p.read_bytes()
            c = read_control(data)
            c.update({"Filename": f"debs/{p.name}", **digests(data)})
            out.append(c)
        return sorted(out, key=lambda c: (c["Package"], c["Architecture"], c["Version"]))

    def rebuild(self) -> dict[str, object]:
        self.debs.mkdir(parents=True, exist_ok=True)
        pkgs = self.packages()
        text = "\n".join(format_control(p) for p in pkgs).encode()
        blobs = {"Packages": text,
                 "Packages.gz": gzip.compress(text, mtime=0),
                 "Packages.bz2": bz2.compress(text),
                 "Packages.xz": lzma.compress(text)}
        for name, data in blobs.items():
            tmp = self.root / (name + ".tmp")
            tmp.write_bytes(data)
            tmp.replace(self.root / name)
        lines = [f"Origin: {self.meta.origin}", f"Label: {self.meta.label}", f"Suite: {self.meta.suite}",
                 f"Version: {self.meta.version}", f"Codename: {self.meta.codename}",
                 f"Date: {format_datetime(datetime.now(timezone.utc), usegmt=True)}",
                 f"Architectures: {' '.join(ALL_ARCHS)}", "Components: main",
                 f"Description: {self.meta.description}"]
        for section, key in (("MD5Sum", "MD5sum"), ("SHA1", "SHA1"), ("SHA256", "SHA256")):
            lines.append(f"{section}:")
            for name, data in blobs.items():
                lines.append(f" {digests(data)[key]} {len(data):>16} {name}")
        tmp = self.root / "Release.tmp"
        tmp.write_text("\n".join(lines) + "\n")
        tmp.replace(self.root / "Release")
        return {"packages": len(pkgs), "architectures": sorted({p["Architecture"] for p in pkgs})}

    def set_icon(self, png: bytes) -> None:
        self.ensure()
        (self.root / "CydiaIcon.png").write_bytes(png)

    def wipe(self) -> None:
        if self.root.exists():
            shutil.rmtree(self.root)
