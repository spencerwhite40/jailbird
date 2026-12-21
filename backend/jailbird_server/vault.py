"""The vault on the home server (catalog: vault.*): every tool/dependency file, stored once by SHA-256 and checked
against the recorded index before it's accepted.

Index: toolbox/vault/vault_index.json in the repo — one entry per file: asset name, bytes, sha256 (computed at
download time) and/or sha384 (publisher-supplied), source URL, how it was verified. Storage: <data>/vault/blobs/
<sha256>, plus <data>/vault/catalog.json (what's stored, under which names, verified how).

import: hash every file in a folder (e.g. the laptop's vault-upload) and classify it
  verified  - its sha256 matches an index entry (or its sha384 matches a publisher hash): stored
  mismatch  - the name matches an index entry but the hash doesn't (corrupt/truncated/replaced): NOT stored
  unknown   - not in the index: stored only with accept_unknown=True, marked unverified
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from . import knowledge as kn
from .config import Settings


class VaultError(ValueError):
    pass


def _dir(settings: Settings) -> Path:
    d = settings.data_dir / "vault"
    (d / "blobs").mkdir(parents=True, exist_ok=True)
    return d


def index() -> list[dict]:
    p = kn.repo_root() / "toolbox" / "vault" / "vault_index.json"
    return json.loads(p.read_text()) if p.exists() else []


def catalog(settings: Settings) -> dict:
    p = _dir(settings) / "catalog.json"
    return json.loads(p.read_text()) if p.exists() else {}


def _save(settings: Settings, cat: dict) -> None:
    p = _dir(settings) / "catalog.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cat, indent=1, sort_keys=True))
    tmp.replace(p)


def _hashes(path: Path) -> tuple[str, str, int]:
    h256, h384, n = hashlib.sha256(), hashlib.sha384(), 0
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h256.update(chunk)
            h384.update(chunk)
            n += len(chunk)
    return h256.hexdigest(), h384.hexdigest(), n


def _base(name: str) -> str:
    """Asset names gain folder prefixes as files move (gh2__x, deps__github__x, g3__x); compare on the last part."""
    return name.split("__", 1)[-1] if name.startswith(("gh2__", "g3__", "deps__")) else name


def import_folder(settings: Settings, folder: str, accept_unknown: bool = False, dry_run: bool = False) -> dict:
    root = Path(folder).expanduser()
    if not root.is_dir():
        raise VaultError(f"{root} is not a folder")
    idx = index()
    by256 = {e["sha256"]: e for e in idx if e.get("sha256")}
    by384 = {e["sha384"]: e for e in idx if e.get("sha384")}
    by_name: dict[str, dict] = {}
    for e in idx:
        for key in {e.get("asset", ""), _base(e.get("asset", ""))}:
            if key:
                by_name[key] = e
    cat = catalog(settings)
    out = {"verified": [], "mismatch": [], "unknown": [], "already": 0, "dry_run": dry_run}
    for f in sorted(p for p in root.rglob("*") if p.is_file()):
        sha, sha384, size = _hashes(f)
        entry = by256.get(sha) or by384.get(sha384)
        name = f.name
        if sha in cat and entry:
            out["already"] += 1
            continue
        if entry:
            status, how = "verified", ("sha256 recorded at download" if entry.get("sha256") == sha
                                       else "publisher sha384")
        else:
            named = by_name.get(name) or by_name.get(_base(name))
            if named:
                out["mismatch"].append({"file": name, "bytes": size, "sha256": sha, "expected_sha256": named.get("sha256"),
                                        "expected_bytes": named.get("bytes")})
                continue
            status, how = "unknown", "not in the index"
        rec = {"names": sorted(set(cat.get(sha, {}).get("names", []) + [name])), "bytes": size, "sha256": sha,
               "sha384": sha384, "status": status, "verified_by": how,
               "source": (entry or {}).get("from")}
        if status == "unknown" and not accept_unknown:
            out["unknown"].append({"file": name, "bytes": size, "sha256": sha})
            continue
        if not dry_run:
            blob = _dir(settings) / "blobs" / sha
            if not blob.exists():
                shutil.copyfile(f, blob)
            cat[sha] = rec
        out["verified" if status == "verified" else "unknown"].append({"file": name, "bytes": size, "sha256": sha})
    if not dry_run:
        _save(settings, cat)
    out["counts"] = {k: len(out[k]) for k in ("verified", "mismatch", "unknown")} | {"already": out["already"]}
    return out


def search(settings: Settings, query: str) -> list[dict]:
    terms = [t for t in query.lower().split() if t]
    cat = catalog(settings)
    return [{"sha256": sha, **{k: r[k] for k in ("names", "bytes", "status", "verified_by", "source")}}
            for sha, r in cat.items() if all(t in (" ".join(r["names"]) + " " + (r.get("source") or "")).lower() for t in terms)]


def fetch(settings: Settings, sha256: str, dest: str | None = None) -> dict:
    cat = catalog(settings)
    rec = cat.get(sha256)
    if not rec:
        raise VaultError("not in the vault")
    blob = _dir(settings) / "blobs" / sha256
    got, _, _ = _hashes(blob)
    if got != sha256:
        raise VaultError(f"stored copy is corrupt (sha256 {got}); restore it from the source: {rec.get('source')}")
    if dest:
        d = Path(dest).expanduser()
        if d.is_dir():
            d = d / rec["names"][0]
        shutil.copyfile(blob, d)
        return {"path": str(d), "sha256": sha256, "bytes": rec["bytes"]}
    return {"path": str(blob), "sha256": sha256, "bytes": rec["bytes"], "names": rec["names"]}


def verify(settings: Settings) -> dict:
    cat = catalog(settings)
    bad = []
    for sha in cat:
        blob = _dir(settings) / "blobs" / sha
        if not blob.exists() or _hashes(blob)[0] != sha:
            bad.append(sha)
    idx = index()
    stored = set(cat)
    missing = [e.get("asset") for e in idx if e.get("sha256") and e["sha256"] not in stored]
    return {"stored": len(cat), "corrupt_or_missing_blobs": bad, "index_entries": len(idx),
            "index_entries_not_stored": len(missing), "not_stored_sample": missing[:25]}
