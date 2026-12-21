"""Minimal, deterministic .deb writer/reader (ar archive: debian-binary, control.tar.gz, data.tar.gz).

Compatibility choices, deliberately conservative so the oldest Cydia/dpkg can install the result:
gzip for both tarballs (not xz/zstd), GNU tar headers with "./"-prefixed names like dpkg-deb
produces, root:wheel ownership (0:0), 0755 directories, explicit parent directory entries.
Validated against the real `dpkg-deb` in the test suite.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import tarfile
from dataclasses import dataclass, field

CONTROL_ORDER = ["Package", "Name", "Version", "Architecture", "Description", "Maintainer", "Author",
                 "Section", "Priority", "Depends", "Pre-Depends", "Recommends", "Conflicts", "Replaces",
                 "Provides", "Installed-Size", "Homepage", "Depiction", "SileoDepiction", "Icon", "Tag"]
SCRIPTS = ("preinst", "postinst", "prerm", "postrm", "extrainst_")


@dataclass
class DebFile:
    path: str                 # absolute install path, e.g. /Library/Themes/X.theme/Info.plist
    data: bytes
    mode: int = 0o644


@dataclass
class DebSpec:
    control: dict[str, str]
    files: list[DebFile] = field(default_factory=list)
    scripts: dict[str, str] = field(default_factory=dict)   # name -> script text (made 0755)
    mtime: int = 0                                           # fixed for reproducible builds


def format_control(fields: dict[str, str]) -> str:
    keys = [k for k in CONTROL_ORDER if k in fields] + sorted(k for k in fields if k not in CONTROL_ORDER)
    lines = []
    for k in keys:
        v = str(fields[k]).strip()
        if not v:
            continue
        if "\n" in v:  # multi-line description: continuation lines start with a space; blank lines are " ."
            first, *rest = v.split("\n")
            v = first + "".join("\n " + (r if r.strip() else ".") for r in rest)
        lines.append(f"{k}: {v}")
    return "\n".join(lines) + "\n"


def _tar_gz(entries: list[tuple[str, bytes | None, int]], mtime: int) -> bytes:
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.GNU_FORMAT) as t:
        for name, data, mode in entries:
            ti = tarfile.TarInfo(name)
            ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = mtime, 0, 0, "root", "wheel"
            if data is None:
                ti.type, ti.mode = tarfile.DIRTYPE, 0o755
                t.addfile(ti)
            else:
                ti.size, ti.mode = len(data), mode
                t.addfile(ti, io.BytesIO(data))
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=mtime) as g:
        g.write(raw.getvalue())
    return out.getvalue()


def _ar(members: list[tuple[str, bytes]], mtime: int) -> bytes:
    out = io.BytesIO()
    out.write(b"!<arch>\n")
    for name, data in members:
        hdr = f"{name:<16}{mtime:<12}{0:<6}{0:<6}{'100644':<8}{len(data):<10}`\n".encode()
        assert len(hdr) == 60
        out.write(hdr)
        out.write(data)
        if len(data) % 2:
            out.write(b"\n")
    return out.getvalue()


def build(spec: DebSpec) -> bytes:
    for req in ("Package", "Version", "Architecture"):
        if not spec.control.get(req):
            raise ValueError(f"control field {req} is required")
    dirs: set[str] = set()
    for f in spec.files:
        parts = f.path.strip("/").split("/")[:-1]
        for i in range(1, len(parts) + 1):
            dirs.add("/".join(parts[:i]))
    data_entries: list[tuple[str, bytes | None, int]] = [("./", None, 0o755)]
    data_entries += [(f"./{d}/", None, 0o755) for d in sorted(dirs)]
    data_entries += [(f"./{f.path.strip('/')}", f.data, f.mode) for f in sorted(spec.files, key=lambda f: f.path)]
    size_kb = max(1, (sum(len(f.data) for f in spec.files) + 1023) // 1024)
    control = dict(spec.control)
    control.setdefault("Installed-Size", str(size_kb))
    ctl_entries: list[tuple[str, bytes | None, int]] = [("./", None, 0o755),
                                                        ("./control", format_control(control).encode(), 0o644)]
    for name, text in sorted(spec.scripts.items()):
        if name not in SCRIPTS:
            raise ValueError(f"unsupported maintainer script {name}")
        ctl_entries.append((f"./{name}", text.replace("\r\n", "\n").encode(), 0o755))
    return _ar([("debian-binary", b"2.0\n"),
                ("control.tar.gz", _tar_gz(ctl_entries, spec.mtime)),
                ("data.tar.gz", _tar_gz(data_entries, spec.mtime))], spec.mtime)


def read_control(deb: bytes) -> dict[str, str]:
    """Parse the control file out of a .deb (gz/xz/zst-less: gz, xz and uncompressed control tarballs)."""
    if not deb.startswith(b"!<arch>\n"):
        raise ValueError("not a .deb (ar) file")
    pos, members = 8, {}
    while pos + 60 <= len(deb):
        hdr = deb[pos:pos + 60]
        name = hdr[:16].decode().strip().rstrip("/")
        size = int(hdr[48:58].decode().strip())
        members[name] = deb[pos + 60:pos + 60 + size]
        pos += 60 + size + (size % 2)
    ctl_name = next((n for n in members if n.startswith("control.tar")), None)
    if not ctl_name:
        raise ValueError("no control archive")
    with tarfile.open(fileobj=io.BytesIO(members[ctl_name]), mode="r:*") as t:
        for m in t.getmembers():
            if m.name.lstrip("./") == "control":
                return parse_control(t.extractfile(m).read().decode("utf-8", "replace"))
    raise ValueError("no control file")


def parse_control(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    key = None
    for line in text.splitlines():
        if not line.strip():
            continue
        if line[0] in " \t" and key:
            fields[key] += "\n" + line[1:]
        elif ":" in line:
            key, v = line.split(":", 1)
            key = key.strip()
            fields[key] = v.strip()
    return fields


def digests(data: bytes) -> dict[str, str]:
    return {"MD5sum": hashlib.md5(data).hexdigest(), "SHA1": hashlib.sha1(data).hexdigest(),
            "SHA256": hashlib.sha256(data).hexdigest(), "Size": str(len(data))}
