"""Firmware: every IPSW for a device with Apple's current signing status (from the IPSW Downloads API, which mirrors
Apple's own TSS answers), a fleet signing watch, and verified IPSW downloads into the data folder (archive layer 3:
every IPSW, CLAUDE.md). Downloads run in a background thread, stream to a .part file, are checked against the
published SHA-1 (and SHA-256 when given) and only then renamed into place.
"""
from __future__ import annotations

import hashlib
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

import httpx

from .config import Settings

API = "https://api.ipsw.me/v4"
IDENT_RE = re.compile(r"^[A-Za-z]+\d+,\d+$")
BUILD_RE = re.compile(r"^[0-9A-Za-z]{3,16}$")
CACHE_SECONDS = 600


class FirmwareError(Exception):
    pass


ClientFactory = Callable[[], httpx.Client]


def _default_client() -> httpx.Client:
    return httpx.Client(timeout=httpx.Timeout(30, read=120), follow_redirects=True,
                        headers={"User-Agent": "ARK-Project/1 (home fleet backend)"})


class Firmware:
    def __init__(self, settings: Settings, client_factory: ClientFactory | None = None, api: str = API):
        self.settings, self.api = settings, api.rstrip("/")
        self.client_factory = client_factory or _default_client
        self._cache: dict[str, tuple[float, dict]] = {}
        self.jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    @property
    def root(self) -> Path:
        return self.settings.data_dir / "firmware"

    def device(self, identifier: str, fresh: bool = False) -> dict[str, Any]:
        if not IDENT_RE.match(identifier or ""):
            raise FirmwareError(f"not a device identifier: {identifier!r} (e.g. iPhone10,3)")
        hit = self._cache.get(identifier)
        if hit and not fresh and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1]
        with self.client_factory() as c:
            r = c.get(f"{self.api}/device/{identifier}", params={"type": "ipsw"})
        if r.status_code == 404:
            raise FirmwareError(f"unknown device identifier {identifier}")
        if r.status_code >= 400:
            raise FirmwareError(f"firmware API answered {r.status_code}")
        d = r.json()
        fws = [{k: f.get(k) for k in ("version", "buildid", "signed", "filesize", "url", "sha1sum", "sha256sum",
                                        "releasedate")} for f in d.get("firmwares", [])]
        out = {"identifier": d.get("identifier", identifier), "name": d.get("name"), "cpid": d.get("cpid"),
               "bdid": d.get("bdid"), "boards": [b.get("boardconfig") for b in d.get("boards", []) if isinstance(b, dict)],
               "firmwares": fws, "signed": [f["version"] + " (" + f["buildid"] + ")" for f in fws if f["signed"]],
               "checked_at": time.time()}
        for f in fws:
            f["archived"] = self.local_path(out["identifier"], f).exists()
        self._cache[identifier] = (time.time(), out)
        return out

    def local_path(self, identifier: str, fw: dict) -> Path:
        name = Path(httpx.URL(fw["url"]).path).name if fw.get("url") else f"{identifier}_{fw['version']}_{fw['buildid']}.ipsw"
        return self.root / identifier / name

    def fleet_signing(self, devices: list[Any]) -> dict[str, Any]:
        """Per device: is the iOS it runs still signed, and what else is signed for its model right now."""
        rows, errors = [], []
        by_ident: dict[str, dict] = {}
        for d in devices:
            ident = d.product_type
            if not ident:
                rows.append({"device_id": d.id, "name": d.name, "note": "model unknown (no check-in or USB read yet)"})
                continue
            try:
                info = by_ident.get(ident) or self.device(ident)
                by_ident[ident] = info
            except FirmwareError as e:
                errors.append({"device_id": d.id, "name": d.name, "error": str(e)})
                continue
            cur = next((f for f in info["firmwares"] if d.os_build and f["buildid"] == d.os_build), None) \
                or next((f for f in info["firmwares"] if f["version"] == d.os_version), None)
            signed = [f for f in info["firmwares"] if f["signed"]]
            rows.append({"device_id": d.id, "name": d.name, "identifier": ident, "os_version": d.os_version,
                         "os_build": d.os_build, "current_signed": bool(cur and cur["signed"]),
                         "signed_now": [f"{f['version']} ({f['buildid']})" for f in signed],
                         "can_restore_to_older": any(_vkey(f["version"]) < _vkey(d.os_version or "0") for f in signed)})
        return {"devices": rows, "errors": errors}

    # --- downloads --------------------------------------------------------------------------------------------
    def fetch(self, identifier: str, buildid: str, dry_run: bool = False) -> dict[str, Any]:
        if not BUILD_RE.match(buildid or ""):
            raise FirmwareError(f"not a build id: {buildid!r}")
        info = self.device(identifier)
        fw = next((f for f in info["firmwares"] if f["buildid"] == buildid), None)
        if not fw:
            raise FirmwareError(f"{identifier} has no IPSW for build {buildid}")
        if not fw.get("url") or not str(fw["url"]).startswith(("https://", "http://")):
            raise FirmwareError("no download URL published for that build")
        dest = self.local_path(info["identifier"], fw)
        plan = {"identifier": info["identifier"], "version": fw["version"], "buildid": buildid, "url": fw["url"],
                "bytes": fw["filesize"], "dest": str(dest), "already_archived": dest.exists()}
        if dry_run or dest.exists():
            return {"dry_run": dry_run, **plan}
        with self._lock:
            for j in self.jobs.values():
                if j["dest"] == str(dest) and j["state"] == "running":
                    return {"job_id": j["id"], **plan, "note": "already downloading"}
            job = {"id": uuid.uuid4().hex[:12], "state": "running", "done_bytes": 0, "error": None,
                   "started": time.time(), **plan}
            self.jobs[job["id"]] = job
        threading.Thread(target=self._download, args=(job, fw), daemon=True).start()
        return {"job_id": job["id"], **plan}

    def _download(self, job: dict, fw: dict) -> None:
        dest = Path(job["dest"])
        part = dest.with_suffix(dest.suffix + ".part")
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            s1, s256 = hashlib.sha1(), hashlib.sha256()
            with self.client_factory() as c, c.stream("GET", fw["url"]) as r:
                if r.status_code >= 400:
                    raise FirmwareError(f"download answered {r.status_code}")
                with part.open("wb") as f:
                    for chunk in r.iter_bytes(1 << 20):
                        f.write(chunk)
                        s1.update(chunk)
                        s256.update(chunk)
                        job["done_bytes"] += len(chunk)
            if fw.get("sha1sum") and s1.hexdigest() != fw["sha1sum"].lower():
                raise FirmwareError("SHA-1 does not match the published value: file discarded")
            if fw.get("sha256sum") and s256.hexdigest() != fw["sha256sum"].lower():
                raise FirmwareError("SHA-256 does not match the published value: file discarded")
            part.replace(dest)
            job.update(state="done", sha256=s256.hexdigest(), sha1=s1.hexdigest(), finished=time.time())
        except Exception as e:  # noqa: BLE001 - reported on the job
            part.unlink(missing_ok=True)
            job.update(state="failed", error=str(e), finished=time.time())

    def list_jobs(self) -> list[dict[str, Any]]:
        return sorted(self.jobs.values(), key=lambda j: -j["started"])


def _vkey(v: str) -> tuple:
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.\s]", v or "0")[:4])
