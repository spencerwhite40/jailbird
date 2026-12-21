#!/usr/bin/env python3
"""Verify an APT repository snapshot stored as zip parts (e.g. the Saurik/Telesphoreo or Procursus snapshots):
every .deb is checked against the size and MD5/SHA1/SHA256 that the repository's own Packages indexes publish,
and each part's MANIFEST*.sha256 is re-checked.

    python3 -I verify_apt_snapshot.py part1.zip part2.zip ...   [--json report.json]

Reads only; prints a summary, exits 1 if anything mismatches. Indexes inside the parts can be plain, .gz, .bz2 or
.xz; 'Filename:' paths are resolved relative to the repository root (the first path component in the zip).
"""
from __future__ import annotations

import bz2
import gzip
import hashlib
import json
import lzma
import sys
import zipfile
from pathlib import PurePosixPath


def parse_packages(text: str):
    rec = {}
    for line in text.splitlines() + [""]:
        if not line.strip():
            if rec:
                yield rec
            rec = {}
            continue
        if line[0] in " \t" or ":" not in line:
            continue
        k, v = line.split(":", 1)
        rec[k.strip()] = v.strip()


def unpack(name: str, data: bytes) -> str | None:
    try:
        if name.endswith(".bz2"):
            data = bz2.decompress(data)
        elif name.endswith(".gz"):
            data = gzip.decompress(data)
        elif name.endswith(".xz") or name.endswith(".lzma"):
            data = lzma.decompress(data)
        elif "." in PurePosixPath(name).name:
            return None
        return data.decode("utf-8", "replace")
    except Exception:  # noqa: BLE001 - a broken index is reported via counts, not fatal
        return None


def main(argv: list[str]) -> int:
    out_json = None
    if "--json" in argv:
        i = argv.index("--json")
        out_json = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    zips = [zipfile.ZipFile(p) for p in argv]
    members = {}
    for z in zips:
        for n in z.namelist():
            members[n] = z
    expected: dict[str, dict] = {}
    indexes = 0
    for n, z in members.items():
        base = PurePosixPath(n).name
        if not base.startswith("Packages"):
            continue
        text = unpack(base, z.read(n))
        if text is None:
            continue
        indexes += 1
        root = n.split("/", 1)[0]
        for r in parse_packages(text):
            fn = r.get("Filename")
            if not fn:
                continue
            key = f"{root}/{fn.lstrip('./')}".replace("/./", "/")
            expected.setdefault(key, {k: r.get(k) for k in ("Size", "MD5sum", "SHA1", "SHA256", "Package", "Version")})
    report = {"indexes": indexes, "debs_in_indexes": len(expected), "checked": 0, "ok": 0, "mismatch": [],
              "not_in_snapshot": 0, "debs_without_index_entry": 0, "manifest_mismatch": []}
    for n, z in members.items():
        if n.endswith(".deb"):
            e = expected.get(n.replace("/./", "/"))
            if not e:
                report["debs_without_index_entry"] += 1
                continue
            data = z.read(n)
            report["checked"] += 1
            bad = []
            if e["Size"] and int(e["Size"]) != len(data):
                bad.append("size")
            for field, algo in (("MD5sum", "md5"), ("SHA1", "sha1"), ("SHA256", "sha256")):
                if e.get(field) and hashlib.new(algo, data).hexdigest() != e[field].lower():
                    bad.append(field)
            if bad:
                report["mismatch"].append({"file": n, "failed": bad})
            else:
                report["ok"] += 1
    report["not_in_snapshot"] = sum(1 for k in expected if k not in members)
    for n, z in members.items():
        if PurePosixPath(n).name.startswith("MANIFEST") and n.endswith(".sha256"):
            for line in z.read(n).decode().splitlines():
                h, f = line.split("  ", 1)
                zz = members.get(f)
                if not zz or hashlib.sha256(zz.read(f)).hexdigest() != h:
                    report["manifest_mismatch"].append(f)
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in report.items()}, indent=1))
    if out_json:
        with open(out_json, "w") as f:
            json.dump(report, f, indent=1)
    return 1 if report["mismatch"] or report["manifest_mismatch"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
