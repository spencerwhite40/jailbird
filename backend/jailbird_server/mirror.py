"""repo.mirror: copy an APT repository into the home vault, every file checked against the repository's own indexes.

Works for both layouts Cydia/Sileo/Zebra read:
- flat repos  (`deb <url> ./`):   <url>/Release, <url>/Packages{,.bz2,.gz,.xz}
- dists repos (`deb <url> <dist> <components>`): <url>/dists/<dist>/Release lists every Packages file with its hash

Each .deb's `Filename` is downloaded (redirects followed, e.g. apt.saurik.com -> cache.saurik.com), checked against
SHA256, else SHA1, else MD5sum, and Size, then stored by SHA-256 in data/vault/blobs with its source URL and how it
was verified. The indexes themselves are stored too. Files already in the vault are skipped, so a job can be run
again to resume. Runs in a background thread on the home server, which has the open internet the cloud tools lack.
"""
from __future__ import annotations

import bz2
import gzip
import hashlib
import lzma
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import httpx

from . import vault
from .config import Settings

DIST_RE = re.compile(r"^[A-Za-z0-9._\-/]{1,64}$")


class MirrorError(Exception):
    pass


def _client() -> httpx.Client:
    return httpx.Client(timeout=httpx.Timeout(30, read=300), follow_redirects=True,
                        headers={"User-Agent": "Telesphoreo APT-HTTP/1.0.592"})   # what Cydia sends; some repos gate on it


def _unpack(name: str, data: bytes) -> str:
    if name.endswith(".bz2"):
        data = bz2.decompress(data)
    elif name.endswith(".gz"):
        data = gzip.decompress(data)
    elif name.endswith((".xz", ".lzma")):
        data = lzma.decompress(data)
    return data.decode("utf-8", "replace")


def parse_stanzas(text: str) -> list[dict[str, str]]:
    out, rec, key = [], {}, None
    for line in text.splitlines():
        if not line.strip():
            if rec:
                out.append(rec)
            rec, key = {}, None
        elif line[0] in " \t" and key:
            rec[key] += "\n" + line.strip()
        elif ":" in line:
            key, v = line.split(":", 1)
            rec[key.strip()] = v.strip()
    if rec:
        out.append(rec)
    return out


def release_files(release_text: str) -> dict[str, dict[str, Any]]:
    """Paths listed in a Release file with their size and strongest hash."""
    files: dict[str, dict[str, Any]] = {}
    rec = parse_stanzas(release_text)
    rec = rec[0] if rec else {}
    for field, algo in (("MD5Sum", "md5"), ("SHA1", "sha1"), ("SHA256", "sha256")):
        for line in rec.get(field, "").splitlines():
            parts = line.split()
            if len(parts) == 3:
                h, size, path = parts
                files.setdefault(path, {"size": int(size)})[algo] = h.lower()
    return files


def _check(data: bytes, want: dict[str, Any]) -> str | None:
    if want.get("size") is not None and int(want["size"]) != len(data):
        return f"size {len(data)} != {want['size']}"
    for algo in ("sha256", "sha1", "md5"):
        if want.get(algo):
            got = hashlib.new(algo, data).hexdigest()
            return None if got == want[algo] else f"{algo} mismatch"
    return None


class Mirror:
    def __init__(self, settings: Settings, client_factory: Callable[[], httpx.Client] | None = None):
        self.settings = settings
        self.client_factory = client_factory or _client
        self.jobs: dict[str, dict[str, Any]] = {}
        self._cat_lock = threading.Lock()

    # -- discovery ---------------------------------------------------------------------------------------------
    def discover(self, base: str, dists: list[str] | None, c: httpx.Client) -> list[dict[str, Any]]:
        """Returns the Packages indexes to read: [{url, want(hash dict) | None, root}]."""
        base = base.rstrip("/") + "/"
        out: list[dict[str, Any]] = []
        if not dists:
            rel = c.get(urljoin(base, "Release"))
            listed = release_files(rel.text) if rel.status_code == 200 else {}
            for name in ("Packages.xz", "Packages.bz2", "Packages.gz", "Packages"):
                if name in listed or not listed:
                    r = c.head(urljoin(base, name))
                    if r.status_code == 200:
                        out.append({"url": urljoin(base, name), "want": listed.get(name), "root": base,
                                    "release": urljoin(base, "Release") if listed else None})
                        break
            return out
        for d in dists:
            if not DIST_RE.match(d):
                raise MirrorError(f"bad dist name {d!r}")
            rel_url = urljoin(base, f"dists/{d.strip('/')}/Release")
            r = c.get(rel_url)
            if r.status_code != 200:
                raise MirrorError(f"{rel_url}: HTTP {r.status_code}")
            listed = release_files(r.text)
            groups: dict[str, list[str]] = {}
            for path in listed:
                m = re.match(r"^(.*/)?Packages(\.(bz2|gz|xz))?$", path)
                if m:
                    groups.setdefault(m.group(1) or "", []).append(path)
            for folder, paths in groups.items():
                pick = next((p for ext in (".xz", ".bz2", ".gz", "") for p in paths if p.endswith("Packages" + ext)), None)
                if pick:
                    out.append({"url": urljoin(rel_url, pick), "want": listed[pick], "root": base, "release": rel_url})
        return out

    # -- jobs ----------------------------------------------------------------------------------------------------
    def start(self, base: str, dists: list[str] | None = None, dry_run: bool = False, limit: int | None = None) -> dict:
        if not re.match(r"^https?://[A-Za-z0-9.\-]+(:\d+)?(/[^\s]*)?$", base or ""):
            raise MirrorError("base must be an http(s) URL")
        job = {"id": uuid.uuid4().hex[:12], "base": base, "dists": dists, "dry_run": dry_run, "state": "running",
               "indexes": 0, "packages": 0, "bytes_planned": 0, "stored": 0, "already": 0, "failed": [],
               "bytes_stored": 0, "started": time.time(), "error": None}
        self.jobs[job["id"]] = job
        threading.Thread(target=self._run, args=(job, limit), daemon=True).start()
        return dict(job)

    def _store(self, data: bytes, name: str, source: str, how: str) -> bool:
        sha = hashlib.sha256(data).hexdigest()
        with self._cat_lock:
            cat = vault.catalog(self.settings)
            if sha in cat:
                rec = cat[sha]
                if name not in rec["names"]:
                    rec["names"] = sorted(set(rec["names"]) | {name})
                    vault._save(self.settings, cat)
                return False
            blob = vault._dir(self.settings) / "blobs" / sha
            tmp = blob.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(blob)
            cat[sha] = {"names": [name], "bytes": len(data), "sha256": sha,
                        "sha384": hashlib.sha384(data).hexdigest(), "status": "verified", "verified_by": how,
                        "source": source}
            vault._save(self.settings, cat)
            return True

    def _run(self, job: dict, limit: int | None) -> None:
        try:
            with self.client_factory() as c:
                idxs = self.discover(job["base"], job["dists"], c)
                if not idxs:
                    raise MirrorError("no Packages index found (wrong URL or dist?)")
                debs: list[tuple[str, dict, str]] = []
                for ix in idxs:
                    r = c.get(ix["url"])
                    if r.status_code != 200:
                        job["failed"].append({"file": ix["url"], "why": f"HTTP {r.status_code}"})
                        continue
                    bad = _check(r.content, ix["want"]) if ix["want"] else None
                    if bad:
                        job["failed"].append({"file": ix["url"], "why": "index " + bad})
                        continue
                    job["indexes"] += 1
                    if not job["dry_run"]:
                        how = "listed in Release" if ix["want"] else "index (repo has no Release hashes)"
                        self._store(r.content, Path(ix["url"]).name, ix["url"], how)
                        if ix.get("release"):
                            rr = c.get(ix["release"])
                            if rr.status_code == 200:
                                self._store(rr.content, "Release", ix["release"], "repository Release file")
                    for rec in parse_stanzas(_unpack(ix["url"], r.content)):
                        fn = rec.get("Filename")
                        if not fn:
                            continue
                        want = {"size": rec.get("Size"), "sha256": (rec.get("SHA256") or "").lower() or None,
                                "sha1": (rec.get("SHA1") or "").lower() or None,
                                "md5": (rec.get("MD5sum") or "").lower() or None}
                        debs.append((urljoin(ix["root"], fn.lstrip("./") if fn.startswith("./") else fn), want,
                                     f"{rec.get('Package')}_{rec.get('Version')}"))
                seen, uniq = set(), []
                for d in debs:
                    if d[0] not in seen:
                        seen.add(d[0])
                        uniq.append(d)
                job["packages"] = len(uniq)
                job["bytes_planned"] = sum(int(w["size"] or 0) for _, w, _ in uniq)
                if job["dry_run"]:
                    job["state"] = "done"
                    return
                known = {r.get("sha256") for r in vault.catalog(self.settings).values()}
                for url, want, label in uniq[:limit] if limit else uniq:
                    if want.get("sha256") and want["sha256"] in known:
                        job["already"] += 1
                        continue
                    try:
                        r = c.get(url)
                        if r.status_code != 200:
                            raise MirrorError(f"HTTP {r.status_code}")
                        bad = _check(r.content, want)
                        if bad:
                            raise MirrorError(bad)
                        algo = next(a for a in ("sha256", "sha1", "md5", "size") if want.get(a))
                        if self._store(r.content, Path(url).name, url, f"repository Packages {algo} ({label})"):
                            job["stored"] += 1
                            job["bytes_stored"] += len(r.content)
                        else:
                            job["already"] += 1
                    except Exception as e:  # noqa: BLE001 - per file, the job goes on
                        job["failed"].append({"file": url, "why": str(e)[:200]})
            job["state"] = "done"
        except Exception as e:  # noqa: BLE001
            job.update(state="failed", error=str(e)[:500])
        finally:
            job["finished"] = time.time()

    def list_jobs(self) -> list[dict]:
        return [dict(j, failed=j["failed"][:50], failed_count=len(j["failed"]))
                for j in sorted(self.jobs.values(), key=lambda j: -j["started"])]
