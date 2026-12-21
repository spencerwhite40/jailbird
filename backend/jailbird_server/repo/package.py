"""Generic package source -> one .deb per package scheme (catalog: repo.build).

Package source folder:
  package.json   {"Package": "com.jailbird.example", "Name": "...", "Version": "1.0.0", "Description": "...",
                  "Section": "...", "Depends": "...", "Author": "...", "Maintainer": "...",
                  "schemes": ["rootful", "rootless", "roothide"],          # optional, default: all three
                  "depends_by_scheme": {"rootless": "..."}}               # optional per-scheme override
  layout/        the payload, written at its rootful paths (layout/Library/..., layout/usr/bin/...).
                 rootless builds move it under /var/jb automatically (rule TWEAK-ROOTLESS);
                 roothide keeps jbroot-relative paths (rule TWEAK-ROOTHIDE).
  scripts/       optional maintainer scripts (preinst, postinst, prerm, postrm; extrainst_ for old Cydia).
  "modes": {"usr/libexec/helper": "4755"}   optional: explicit file modes (octal strings), e.g. setuid helpers
  "templated": ["usr/bin/*", "Library/LaunchDaemons/*.plist"]   optional: files (globs, relative to layout/)
                 in which @PREFIX@ becomes the scheme's install prefix ("" rootful/roothide, "/var/jb" rootless)
                 and @ARCH@ the Debian architecture. Maintainer scripts are always templated. Needed for
                 shebangs and launchd plists: rootless has no /bin/sh outside /var/jb, while roothide tools
                 take jbroot-based paths written like rootful ones (roothide.md, "Interact with bootstrap").

Compiled code is out of scope here: a Mach-O must be built for the device's ARCHS by the dev pipeline
(toolbox/devplatform) before it is laid out; this builder packages files, it does not compile them.
Executable bits: files under bin/, sbin/, libexec/ or with a shebang get 0755.
"""
from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path

from .deb import DebFile, DebSpec, build
from .schemes import SCHEMES

ID_RE = re.compile(r"^[a-z0-9][a-z0-9.+-]+$")
VER_RE = re.compile(r"^[0-9][A-Za-z0-9.+~:-]*$")
EXEC_DIRS = ("/bin/", "/sbin/", "/libexec/")
PASS_FIELDS = ("Name", "Description", "Section", "Depends", "Pre-Depends", "Conflicts", "Replaces", "Provides",
               "Recommends", "Author", "Maintainer", "Homepage", "Depiction", "SileoDepiction", "Icon", "Tag", "Priority")


class PackageError(ValueError):
    pass


def load_manifest(root: Path) -> dict:
    mf = root / "package.json"
    if not mf.exists():
        raise PackageError(f"{mf} missing")
    m = json.loads(mf.read_text())
    if not ID_RE.match(m.get("Package", "")):
        raise PackageError("Package must be a lowercase reverse-DNS id (letters, digits, . + -)")
    if not VER_RE.match(m.get("Version", "")):
        raise PackageError("Version must start with a digit")
    if not (root / "layout").is_dir():
        raise PackageError("layout/ folder missing")
    for s in m.get("schemes", list(SCHEMES)):
        if s not in SCHEMES:
            raise PackageError(f"unknown scheme {s}; use {', '.join(SCHEMES)}")
    return m


TEXT_SUFFIXES = (".sh", ".plist", ".conf", ".json", ".txt", ".strings", ".xml", ".md", ".cfg", ".py", ".pl")


def _normalize(rel: str, data: bytes, templated: bool) -> bytes:
    """CRLF -> LF for text a device reads (scripts, plists, configs), so a package built from a Windows checkout
    still runs: a shebang script with CRLF fails on iOS ("set: Illegal option -"). Binary files are untouched."""
    if b"\r\n" not in data or b"\x00" in data[:8192]:
        return data
    if templated or data.startswith(b"#!") or rel.lower().endswith(TEXT_SUFFIXES):
        return data.replace(b"\r\n", b"\n")
    return data


def _mode(rel: str, data: bytes) -> int:
    return 0o755 if any(d in "/" + rel for d in EXEC_DIRS) or data.startswith(b"#!") else 0o644


def build_package(root: Path, schemes: list[str] | None = None, mtime: int = 0) -> dict[str, bytes]:
    root = Path(root)
    m = load_manifest(root)
    wanted = schemes or m.get("schemes") or list(SCHEMES)
    layout = root / "layout"
    payload = [(p.relative_to(layout).as_posix(), p.read_bytes()) for p in sorted(layout.rglob("*")) if p.is_file()]
    if not payload:
        raise PackageError("layout/ is empty")
    scripts = {p.name: p.read_text() for p in sorted((root / "scripts").glob("*"))} if (root / "scripts").is_dir() else {}
    templated = m.get("templated") or []
    modes = {k.strip("/"): int(v, 8) for k, v in (m.get("modes") or {}).items()}
    for k, v in modes.items():
        if not 0 <= v <= 0o7777:
            raise PackageError(f"bad mode for {k}")
    out = {}
    for name in wanted:
        if name not in m.get("schemes", list(SCHEMES)):
            raise PackageError(f"{m['Package']} does not declare the {name} scheme")
        sch = SCHEMES[name]
        control = {"Package": m["Package"], "Version": m["Version"], "Architecture": sch.arch}
        control.update({k: m[k] for k in PASS_FIELDS if m.get(k)})
        dep = (m.get("depends_by_scheme") or {}).get(name)
        if dep is not None:
            control["Depends"] = dep
        sub = lambda b: b.replace(b"@PREFIX@", sch.prefix.encode()).replace(b"@ARCH@", sch.arch.encode())  # noqa: E731
        files = []
        for rel, data in payload:
            tpl = any(fnmatch.fnmatch(rel, g) for g in templated)
            data = _normalize(rel, data, tpl)
            files.append(DebFile(sch.path(rel), sub(data) if tpl else data, modes.get(rel, _mode(rel, data))))
        scr = {k: sub(v.encode()).decode() for k, v in scripts.items()}
        out[name] = build(DebSpec(control=control, files=files, scripts=scr, mtime=mtime))
    return out


def detect_kind(root: Path) -> str:
    root = Path(root)
    if (root / "theme.json").exists():
        return "theme"
    if (root / "package.json").exists():
        return "package"
    raise PackageError(f"{root} has neither theme.json nor package.json")
