"""One source asset set -> theme packages for every engine and scheme (CLAUDE.md: never hand-duplicate a theme).

Theme source folder:
  theme.json            {"id": "com.jailbird.theme.default", "name": "Jailbird", "version": "1.0.0",
                         "author": "...", "maintainer": "...", "description": "..."}
  icons/<bundle id>.png square master icons (1024px recommended), named by app bundle identifier
  wallpaper.png         optional home-screen wallpaper
  lockscreen.png        optional lock-screen wallpaper

What gets emitted, and where each rule comes from (archived sources in toolbox/devplatform/sources and the
engines' own code):
- Icons/<bundle id>.png, @2x, @3x  - WinterBoard's lookup: `Icons%@/%@.png` keyed by bundle identifier,
  with @2x/@2x~ipad scale variants (WinterBoard Library.mm, $pathForIcon$ / $useScale$).
- IconBundles/<bundle id>-large.png, @2x, @3x - the IconBundles format Anemone ("backwards compatible with
  existing Bundles, Folders, IconBundles" themes) and SnowBoard ("supports theme formats from all other popular
  theming engines") read.
- Wallpaper.png / LockBackground.png (+@2x) - WinterBoard's wallpaper names (Library.mm).
- Installed to /Library/Themes/<Name>.theme (WinterBoard.wiki: "WinterBoard themes are installed to
  /Library/Themes"; Anemone's settings manager uses the same folder).
- Per scheme: rootful iphoneos-arm at /Library/Themes, depends on `winterboard | com.spark.snowboard`
  (Anemone 2 and 3 both Provide `winterboard` - anemone/odyssey repo Packages); rootless iphoneos-arm64 at
  /var/jb/Library/Themes, depends on SnowBoard (the only rootless engine - rule THEME-ENGINES); roothide
  iphoneos-arm64e at jbroot-relative /Library/Themes, depends on SnowBoard. Same package id and version for all
  three, which APT supports (Rootless.wiki).
"""
from __future__ import annotations

import io
import json
import plistlib
import re
from dataclasses import dataclass
from pathlib import Path

from .deb import DebFile, DebSpec, build
from .schemes import ROOTFUL, ROOTHIDE, ROOTLESS, SCHEMES, Scheme

ID_RE = re.compile(r"^[a-z0-9][a-z0-9.+-]{1,}$")
VER_RE = re.compile(r"^[0-9][A-Za-z0-9.+~-]*$")
BUNDLE_RE = re.compile(r"^[A-Za-z0-9.-]+$")

# Icon point sizes (iPhone home screen): 57pt pre-iOS 7 (WinterBoard era), 60pt iOS 7+ (IconBundles "-large").
WB_SIZES = {"": 57, "@2x": 114, "@3x": 171}
IB_SIZES = {"": 60, "@2x": 120, "@3x": 180}
DEPENDS = {"rootful": "winterboard | com.spark.snowboard", "rootless": "com.spark.snowboard",
           "roothide": "com.spark.snowboard"}


class ThemeError(ValueError):
    pass


@dataclass
class ThemeSource:
    root: Path
    meta: dict

    @classmethod
    def load(cls, root: Path) -> "ThemeSource":
        root = Path(root)
        mf = root / "theme.json"
        if not mf.exists():
            raise ThemeError(f"{mf} missing")
        meta = json.loads(mf.read_text())
        for k in ("id", "name", "version"):
            if not meta.get(k):
                raise ThemeError(f"theme.json needs '{k}'")
        if not ID_RE.match(meta["id"]):
            raise ThemeError("theme id must be lowercase letters, digits, . + - (e.g. com.jailbird.theme.default)")
        if not VER_RE.match(meta["version"]):
            raise ThemeError("version must start with a digit (e.g. 1.0.0)")
        if not re.match(r"^[A-Za-z0-9 _.()-]+$", meta["name"]):
            raise ThemeError("theme name may only use letters, digits, spaces and _ . ( ) -")
        icons = root / "icons"
        if not icons.is_dir() or not any(icons.glob("*.png")):
            raise ThemeError("icons/ must contain at least one <bundle id>.png")
        for p in icons.glob("*.png"):
            if not BUNDLE_RE.match(p.stem):
                raise ThemeError(f"icon {p.name}: file name must be an app bundle identifier")
        return cls(root, meta)

    def icons(self) -> dict[str, bytes]:
        return {p.stem: p.read_bytes() for p in sorted((self.root / "icons").glob("*.png"))}


def _resize(png: bytes, px: int) -> bytes:
    try:
        from PIL import Image
    except ImportError:  # engines scale on their own; size variants are an optimisation
        return png
    with Image.open(io.BytesIO(png)) as im:
        im = im.convert("RGBA")
        if im.width != im.height:
            raise ThemeError("icons must be square")
        out = io.BytesIO()
        im.resize((px, px), Image.LANCZOS).save(out, format="PNG", optimize=True)
        return out.getvalue()


def _wallpaper(png: bytes, scale: int) -> bytes:
    if scale == 1:
        try:
            from PIL import Image
            with Image.open(io.BytesIO(png)) as im:
                out = io.BytesIO()
                im.convert("RGB").resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS).save(out, "PNG")
                return out.getvalue()
        except ImportError:
            return png
    return png


def theme_files(src: ThemeSource, scheme: Scheme) -> list[DebFile]:
    base = scheme.path(f"/Library/Themes/{src.meta['name']}.theme")
    files: list[DebFile] = []
    info = {"Name": src.meta["name"], "CFBundleIdentifier": src.meta["id"], "Version": src.meta["version"],
            "Author": src.meta.get("author", ""), "GeneratedBy": "Jailbird theme pipeline"}
    files.append(DebFile(f"{base}/Info.plist", plistlib.dumps(info, fmt=plistlib.FMT_XML)))
    for bundle, png in src.icons().items():
        if scheme is ROOTFUL:  # WinterBoard only exists on rootful jailbreaks
            for suf, px in WB_SIZES.items():
                files.append(DebFile(f"{base}/Icons/{bundle}{suf}.png", _resize(png, px)))
        for suf, px in IB_SIZES.items():
            files.append(DebFile(f"{base}/IconBundles/{bundle}-large{suf}.png", _resize(png, px)))
    for src_name, dst in (("wallpaper.png", "Wallpaper"), ("lockscreen.png", "LockBackground")):
        p = src.root / src_name
        if p.exists():
            data = p.read_bytes()
            files.append(DebFile(f"{base}/{dst}@2x.png", data))
            files.append(DebFile(f"{base}/{dst}.png", _wallpaper(data, 1)))
    return files


def build_theme(root: Path, schemes: list[str] | None = None, mtime: int = 0) -> dict[str, bytes]:
    """Returns {scheme name: .deb bytes} for each requested scheme (default: all three)."""
    src = ThemeSource.load(root)
    out = {}
    for name in schemes or list(SCHEMES):
        if name not in SCHEMES:
            raise ThemeError(f"unknown scheme {name}")
        scheme = SCHEMES[name]
        control = {
            "Package": src.meta["id"], "Name": src.meta["name"], "Version": src.meta["version"],
            "Architecture": scheme.arch, "Section": "Themes", "Depends": DEPENDS[name],
            "Description": src.meta.get("description", f"{src.meta['name']} theme"),
            "Maintainer": src.meta.get("maintainer", src.meta.get("author", "Jailbird")),
            "Author": src.meta.get("author", "Jailbird"), "Tag": "purpose::extension, role::enduser",
        }
        out[name] = build(DebSpec(control=control, files=theme_files(src, scheme), mtime=mtime))
    return out
