#!/usr/bin/env python3
"""Build the ARK app + arkhelper into a package source per scheme, then (optionally) the .debs.

arm64 builds (iOS 7+ rootful, iOS 15+ rootless) run anywhere with clang + ld64.lld + ldid and an iPhoneOS SDK:
    python3 hub/app/build_app.py --sdk <iPhoneOS14.5.sdk> --ldid <ldid> --scheme rootless --out build/
Other slices need Apple's toolchain (devplatform rules ARCH-ARMV6 and the arm64e/armv7 notes): armv7 (A4-A6,
iOS 6-10) links only with Apple ld64 (Theos on a Mac or Theos with ld64 from cctools); roothide needs the roothide
Theos fork for jbroot(). For those, use the Theos Makefile in this folder. Check every target with dev_platform
(MCP) or toolbox/devplatform before building: ARCHS and the deployment target come from the device's profile.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = ["main.m", "ARKAppDelegate.m", "ARKRootViewController.m", "ARKPairViewController.m", "ARKThemeActivator.m"]
SCHEMES = {"rootful": {"prefix": "", "min_ios": "7.0", "define": []},
           "rootless": {"prefix": "/var/jb", "min_ios": "15.0", "define": ["-DROOTLESS"]}}


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"failed: {' '.join(cmd)}\n{r.stdout}{r.stderr}")


def build(sdk: Path, ldid: str, scheme: str, out: Path, clang: str) -> Path:
    cfg = SCHEMES[scheme]
    meta = json.loads((HERE / "control.json").read_text())
    src = out / f"pkg-{scheme}"
    if src.exists():
        shutil.rmtree(src)
    app = src / "layout" / "Applications" / "ARK.app"
    app.mkdir(parents=True)
    target = f"arm64-apple-ios{cfg['min_ios']}"
    common = [clang, "-target", target, "-isysroot", str(sdk), "-O2", "-fuse-ld=lld"]
    run(common + ["-fno-objc-arc", "-Wno-deprecated-declarations", "-Wno-enum-conversion",
                  *[str(HERE / f) for f in SOURCES], "-framework", "UIKit", "-framework", "Foundation",
                  "-framework", "CoreGraphics", "-o", str(app / "ARK")])
    helper = src / "layout" / "usr" / "libexec" / "arkhelper"
    helper.parent.mkdir(parents=True)
    run(common + [*cfg["define"], str(HERE / "arkhelper" / "arkhelper.c"), "-o", str(helper)])
    run([ldid, f"-S{HERE / 'app.entitlements'}", str(app / "ARK")])
    run([ldid, f"-S{HERE / 'helper.entitlements'}", str(helper)])
    info = (HERE / "Resources" / "Info.plist").read_text()
    (app / "Info.plist").write_text(info.replace("@VERSION@", meta["Version"]).replace("@MINIOS@", cfg["min_ios"]))
    for png in sorted((HERE / "Resources").glob("*.png")):
        shutil.copyfile(png, app / png.name)
    (src / "scripts").mkdir()
    (src / "scripts" / "postinst").write_text(
        "#!@PREFIX@/bin/sh\n"
        "chown root:wheel @PREFIX@/usr/libexec/arkhelper && chmod 4755 @PREFIX@/usr/libexec/arkhelper\n"
        "uicache -p @PREFIX@/Applications/ARK.app >/dev/null 2>&1 || uicache >/dev/null 2>&1 || "
        "su mobile -c uicache >/dev/null 2>&1\nexit 0\n")
    (src / "scripts" / "postrm").write_text(
        "#!@PREFIX@/bin/sh\nuicache >/dev/null 2>&1 || su mobile -c uicache >/dev/null 2>&1\nexit 0\n")
    pj = {**meta, "schemes": [scheme], "Depends": meta["Depends"] + f", firmware (>= {cfg['min_ios']})",
          "modes": {"usr/libexec/arkhelper": "4755", "Applications/ARK.app/ARK": "0755"}}
    (src / "package.json").write_text(json.dumps(pj, indent=2))
    return src


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sdk", required=True, type=Path)
    ap.add_argument("--ldid", default="ldid")
    ap.add_argument("--clang", default="clang")
    ap.add_argument("--scheme", action="append", choices=list(SCHEMES))
    ap.add_argument("--out", type=Path, default=Path("build"))
    ap.add_argument("--deb", action="store_true", help="also build the .debs (needs the backend package importable)")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for scheme in a.scheme or list(SCHEMES):
        src = build(a.sdk, a.ldid, scheme, a.out.resolve(), a.clang)
        print(f"{scheme}: package source {src}")
        if a.deb:
            sys.path.insert(0, str(HERE.parents[1] / "backend"))
            from jailbird_server.repo.package import build_package
            deb = build_package(src, [scheme])[scheme]
            name = a.out / f"com.arkproject.app_{json.loads((src / 'package.json').read_text())['Version']}_{scheme}.deb"
            name.write_bytes(deb)
            print(f"{scheme}: {name} ({len(deb)} bytes)")


if __name__ == "__main__":
    main()
