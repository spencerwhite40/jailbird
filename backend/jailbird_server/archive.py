"""archive.fill: the archive jobs that need the home server's open internet and disk (toolbox/README.md, "Archive
completeness plan"). Both are background jobs, resumable, and skip what is already held.

- github  layer 4, every version of every tool: every release asset of every repo in
          toolbox/vault/github_tool_repos.json (or the repos given). Each asset's SHA-256 is checked against the
          `digest` GitHub publishes for it when present, otherwise recorded at download. Stored in the vault.
- ipsw    layer 3, every IPSW: every firmware in toolbox/matrix/firmware_links.json for the given models (or all),
          verified like fw_fetch (published SHA-1/SHA-256 when the IPSW API has them), stored in data/firmware.
          Stops at max_gb so a run can't fill the disk.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

import httpx

from . import knowledge as kn
from . import vault
from .config import Settings

REPO_RE = re.compile(r"^[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+$")


class ArchiveError(Exception):
    pass


def _client() -> httpx.Client:
    h = {"User-Agent": "ARK-Project archive (home server)", "Accept": "application/vnd.github+json"}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return httpx.Client(timeout=httpx.Timeout(30, read=600), follow_redirects=True, headers=h)


class Archiver:
    def __init__(self, settings: Settings, firmware=None, client_factory: Callable[[], httpx.Client] | None = None,
                 api: str = "https://api.github.com"):
        self.settings, self.firmware, self.api = settings, firmware, api.rstrip("/")
        self.client_factory = client_factory or _client
        self.jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def start(self, kind: str, targets: list[str] | None = None, dry_run: bool = True,
              max_gb: float = 50.0) -> dict[str, Any]:
        if kind not in ("github", "ipsw"):
            raise ArchiveError("kind is github or ipsw")
        if kind == "github":
            targets = targets or json.loads((kn.repo_root() / "toolbox/vault/github_tool_repos.json").read_text())["repos"]
            bad = [t for t in targets if not REPO_RE.match(t)]
            if bad:
                raise ArchiveError(f"not owner/repo: {bad[:5]}")
        job = {"id": uuid.uuid4().hex[:12], "kind": kind, "targets": len(targets or []) or "all", "dry_run": dry_run,
               "max_gb": max_gb, "state": "running", "planned_files": 0, "planned_bytes": 0, "stored": 0,
               "already": 0, "bytes_stored": 0, "missing_targets": [], "failed": [], "started": time.time()}
        self.jobs[job["id"]] = job
        run = self._github if kind == "github" else self._ipsw
        threading.Thread(target=self._guard, args=(run, job, targets), daemon=True).start()
        return dict(job)

    def _guard(self, run, job, targets):
        try:
            run(job, targets)
            job["state"] = "done"
        except Exception as e:  # noqa: BLE001
            job.update(state="failed", error=str(e)[:500])
        finally:
            job["finished"] = time.time()

    def _budget_ok(self, job, more: int) -> bool:
        return job["bytes_stored"] + more <= job["max_gb"] * 1e9

    # -- github ------------------------------------------------------------------------------------------------
    def _github(self, job: dict, repos: list[str]) -> None:
        with self.client_factory() as c:
            known = set(vault.catalog(self.settings))
            for repo in repos:
                page, assets = 1, []
                while True:
                    r = c.get(f"{self.api}/repos/{repo}/releases", params={"per_page": 100, "page": page})
                    if r.status_code == 404:
                        job["missing_targets"].append(repo)
                        break
                    if r.status_code == 403 and "rate limit" in r.text.lower():
                        raise ArchiveError("GitHub API rate limit: set GITHUB_TOKEN for the server and rerun")
                    r.raise_for_status()
                    rels = r.json()
                    for rel in rels:
                        for a in rel.get("assets", []):
                            assets.append((rel.get("tag_name"), a))
                    if len(rels) < 100:
                        break
                    page += 1
                for tag, a in assets:
                    job["planned_files"] += 1
                    job["planned_bytes"] += int(a.get("size") or 0)
                    digest = (a.get("digest") or "").removeprefix("sha256:").lower() or None
                    if job["dry_run"]:
                        continue
                    if digest and digest in known:
                        job["already"] += 1
                        continue
                    if not self._budget_ok(job, int(a.get("size") or 0)):
                        job["stopped_at_budget"] = True
                        return
                    name = f"{repo.replace('/', '__')}__{tag}__{a.get('name')}"
                    try:
                        d = c.get(a["browser_download_url"])
                        d.raise_for_status()
                        data = d.content
                        sha = hashlib.sha256(data).hexdigest()
                        if digest and sha != digest:
                            raise ArchiveError("sha256 differs from GitHub's published digest")
                        if a.get("size") and int(a["size"]) != len(data):
                            raise ArchiveError("size differs from the release asset's size")
                        how = "GitHub asset digest" if digest else "sha256 at download (no published digest)"
                        if self._store(data, name, a["browser_download_url"], how):
                            job["stored"] += 1
                            job["bytes_stored"] += len(data)
                            known.add(sha)
                        else:
                            job["already"] += 1
                    except Exception as e:  # noqa: BLE001
                        job["failed"].append({"file": a.get("browser_download_url"), "why": str(e)[:200]})

    def _store(self, data: bytes, name: str, source: str, how: str) -> bool:
        sha = hashlib.sha256(data).hexdigest()
        with self._lock:
            cat = vault.catalog(self.settings)
            if sha in cat:
                if name not in cat[sha]["names"]:
                    cat[sha]["names"] = sorted(set(cat[sha]["names"]) | {name})
                    vault._save(self.settings, cat)
                return False
            blob = vault._dir(self.settings) / "blobs" / sha
            tmp = blob.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(blob)
            cat[sha] = {"names": [name], "bytes": len(data), "sha256": sha, "sha384": hashlib.sha384(data).hexdigest(),
                        "status": "verified", "verified_by": how, "source": source}
            vault._save(self.settings, cat)
            return True

    # -- ipsw ----------------------------------------------------------------------------------------------------
    def _ipsw(self, job: dict, idents: list[str] | None) -> None:
        if self.firmware is None:
            raise ArchiveError("no firmware service")
        self.settings.data_dir.mkdir(parents=True, exist_ok=True)
        links = json.loads((kn.repo_root() / "toolbox/matrix/firmware_links.json").read_text())
        idents = idents or sorted(links)
        free = shutil.disk_usage(self.settings.data_dir).free
        job["disk_free_gb"] = round(free / 1e9, 1)
        for ident in idents:
            try:
                info = self.firmware.device(ident)
            except Exception as e:  # noqa: BLE001
                job["missing_targets"].append(f"{ident}: {e}")
                continue
            for fw in info["firmwares"]:
                job["planned_files"] += 1
                job["planned_bytes"] += int(fw.get("filesize") or 0)
                if job["dry_run"]:
                    continue
                dest = self.firmware.local_path(info["identifier"], fw)
                if dest.exists():
                    job["already"] += 1
                    continue
                size = int(fw.get("filesize") or 0)
                du = shutil.disk_usage(self.settings.data_dir)
                reserve = min(20e9, du.total * 0.05)          # always leave room for the database and everything else
                if not self._budget_ok(job, size) or size > du.free - reserve:
                    job["stopped_at_budget"] = True
                    return
                sub = {"dest": str(dest), "done_bytes": 0}
                self.firmware._download(sub, fw)
                if sub.get("state") == "done":
                    job["stored"] += 1
                    job["bytes_stored"] += size
                else:
                    job["failed"].append({"file": fw.get("url"), "why": sub.get("error")})

    def list_jobs(self) -> list[dict]:
        return [dict(j, failed=j["failed"][:50], failed_count=len(j["failed"]))
                for j in sorted(self.jobs.values(), key=lambda j: -j["started"])]
