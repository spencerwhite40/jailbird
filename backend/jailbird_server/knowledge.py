"""Everything the project already knows, for the MCP tools (catalog: knowledge.*, dev.platform, jb.plan, vault.search,
archive.status, host profiles). Read-only, local: it reads the repo checkout Claude Code runs in, never the network.

Repo root: $JAILBIRD_REPO, else the checkout this package was installed from (editable install), else the first
parent of the working directory that has CLAUDE.md and toolbox/.
"""
from __future__ import annotations

import functools
import importlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

MAX = 50


class KnowledgeError(RuntimeError):
    pass


@functools.lru_cache(maxsize=1)
def repo_root() -> Path:
    cands = []
    if os.environ.get("JAILBIRD_REPO"):
        cands.append(Path(os.environ["JAILBIRD_REPO"]))
    cands.append(Path(__file__).resolve().parents[2])
    cwd = Path.cwd().resolve()
    cands += [cwd, *cwd.parents]
    for c in cands:
        if (c / "toolbox").is_dir() and (c / "CLAUDE.md").exists():
            return c
    raise KnowledgeError("ARK repo checkout not found: run Claude Code inside the jailbird repo or set JAILBIRD_REPO")


@functools.lru_cache(maxsize=None)
def _json(rel: str) -> Any:
    p = repo_root() / rel
    if not p.exists():
        raise KnowledgeError(f"{rel} is missing from the repo checkout")
    return json.loads(p.read_text(encoding="utf-8"))


def _hit(text: str, terms: list[str]) -> bool:
    t = text.lower()
    return all(x in t for x in terms)


def _terms(q: str) -> list[str]:
    return [x for x in q.lower().split() if x]


def _vkey(v: str | None) -> tuple:
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.]", (v or "0").split(" ")[0]))


# ---------------- devices, matrix, plans ----------------
def resolve_identifier(device: str) -> str:
    """Accepts an identifier (iPhone12,3) or a name fragment ('iPhone 11 Pro', 'ipod touch 4')."""
    by = _json("toolbox/devplatform/dev_platform_by_device.json")
    if device in by:
        return device
    low = device.lower().replace("(", "").replace(")", "")
    exact = [k for k, v in by.items() if v.get("name", "").lower().replace("(", "").replace(")", "") == low]
    if len(exact) == 1:
        return exact[0]
    words = _terms(low.replace("th generation", "").replace("gen", ""))
    hits = [k for k, v in by.items() if _hit(v.get("name", "").lower().replace("th generation", ""), words)]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise KnowledgeError(f"no device matches '{device}'")
    raise KnowledgeError(f"'{device}' is ambiguous: " + ", ".join(f"{h} ({by[h]['name']})" for h in hits[:15]))


def matrix(device: str, version: str | None = None, build: str | None = None, limit: int = 20) -> dict:
    ident = resolve_identifier(device)
    rows = [r for r in _json("toolbox/matrix/jailbreak_matrix.json")["rows"] if r["device"] == ident]
    if build:
        rows = [r for r in rows if r.get("build") == build]
    elif version:
        rows = [r for r in rows if r.get("version") == version or r.get("version", "").startswith(version + " ")]
    keys = ("version", "build", "jailbreakable", "recipe", "recipe_type", "recipe_type_verified", "recipe_note",
            "alternatives", "plan", "ipsw")
    return {"identifier": ident, "name": rows[0]["device_name"] if rows else None, "count": len(rows),
            "rows": [{k: r.get(k) for k in keys} for r in rows[-limit:]],
            "note": None if len(rows) <= limit else f"showing the newest {limit} of {len(rows)}; pass version or build"}


def dev_platform(device: str, version: str) -> dict:
    ident = resolve_identifier(device)
    entry = _json("toolbox/devplatform/dev_platform_by_device.json")[ident]
    prof = _json("toolbox/devplatform/dev_profiles.json")
    key = next((v for k, v in entry["versions"].items() if k.split(" ")[0] == version), None)
    if key is None:  # nearest known version at or below
        known = sorted(((k.split(" ")[0], v) for k, v in entry["versions"].items()), key=lambda kv: _vkey(kv[0]))
        below = [v for k, v in known if _vkey(k) <= _vkey(version)]
        if not below:
            raise KnowledgeError(f"{ident} has no iOS at or below {version} in the dev-platform data")
        key = below[-1]
    if key not in prof:
        raise KnowledgeError(f"no dev profile {key}")
    return {"identifier": ident, "name": entry["name"], "soc": entry.get("soc"), "arch": entry.get("arch"),
            "profile_key": key, "profile": prof[key],
            "rules": "toolbox/devplatform/DEV_PLATFORM.md (each rule quotes its archived source)"}


def host_profiles() -> list[dict]:
    out = []
    for p in sorted((repo_root() / "toolbox/hosts/profiles").glob("*.json")):
        d = json.loads(p.read_text())
        out.append({"profile": p.stem, "label": d.get("label"), "host_os": d.get("host_os"),
                    "arch": d.get("cpu_arch") or d.get("arch")})
    return out


def jb_plan(device: str, version: str | None = None, build: str | None = None, host: str = "generic-windows-amd-desktop",
            with_requirements: bool = False, state: dict | None = None) -> dict:
    """The toolbox's own decision path (toolbox/hosts/plan_for_device.py), not a re-implementation."""
    hosts_dir = repo_root() / "toolbox/hosts"
    hp = hosts_dir / "profiles" / f"{host}.json"
    if not hp.exists():
        raise KnowledgeError(f"no host profile '{host}'; have: {', '.join(h['profile'] for h in host_profiles())}")
    ident = resolve_identifier(device)
    if not build and version:
        rows = [r for r in _json("toolbox/matrix/jailbreak_matrix.json")["rows"]
                if r["device"] == ident and r.get("version") == version and not r.get("beta")]
        build = rows[-1]["build"] if rows else None
    st = {"identifier": ident, "build": build, "ios_version": version, "mode": "Normal", **(state or {})}
    if str(hosts_dir) not in sys.path:
        sys.path.insert(0, str(hosts_dir))
    mod = importlib.import_module("plan_for_device")
    return mod.plan(st, json.loads(hp.read_text()), with_requirements)


def recipes(query: str = "", recipe_id: str | None = None, limit: int = 10) -> dict:
    rs = _json("toolbox/recipes/recipes.json")["recipes"]
    if recipe_id:
        r = next((r for r in rs if r["id"] == recipe_id), None)
        if not r:
            raise KnowledgeError(f"no recipe {recipe_id}")
        return {"recipe": r}
    t = _terms(query)
    hits = [r for r in rs if _hit(json.dumps({k: r.get(k) for k in ("id", "tool", "kind", "jailbreak_type",
                                                                   "status", "applies_to")}), t)]
    return {"count": len(hits), "recipes": [{k: r.get(k) for k in ("id", "tool", "kind", "jailbreak_type", "status",
                                                                  "status_reason", "website")} for r in hits[:limit]],
            "note": "recipe_id=<id> returns one recipe in full (steps, variants, facts with quotes)"}


def devplatform_rules(query: str = "", limit: int = 10) -> dict:
    rules = _json("toolbox/devplatform/rules.json")["rules"]
    t = _terms(query)
    hits = [r for r in rules if _hit(json.dumps(r), t)] if t else rules
    return {"count": len(hits), "rules": hits[:limit]}


def sources(query: str, path: str | None = None, limit: int = 20) -> dict:
    """Search the archived primary documents (devplatform + recipe sources); with path, return that file."""
    root = repo_root()
    bases = [root / "toolbox/devplatform/sources", root / "toolbox/recipes/sources"]
    if path:
        p = (root / path).resolve()
        if not any(b.resolve() in p.parents for b in bases) or not p.is_file():
            raise KnowledgeError("path must be a file under toolbox/devplatform/sources or toolbox/recipes/sources")
        text = p.read_text(encoding="utf-8", errors="replace")
        return {"path": path, "bytes": len(text), "text": text[:60000], "truncated": len(text) > 60000}
    t = _terms(query)
    if not t:
        raise KnowledgeError("give a query or a path")
    hits = []
    for b in bases:
        for p in b.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in (".md", ".wiki", ".txt", ".json", ".html", ".rst", ".c",
                                                           ".h", ".m", ".sh", ".py", ".mk", ".control", ""):
                continue
            try:
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, 1):
                if _hit(line, t):
                    hits.append({"path": str(p.relative_to(root)), "line": i, "text": line.strip()[:300]})
                    if len(hits) >= limit:
                        return {"count": len(hits), "hits": hits, "note": "limit reached; narrow the query"}
    return {"count": len(hits), "hits": hits}


# ---------------- vault / archive ----------------
def vault_search(query: str, limit: int = 25) -> dict:
    t = _terms(query)
    if not t:
        raise KnowledgeError("give a query (tool name, device, chip, iOS version)")
    man = _json("manifest.json")
    tools = [x for x in man["tools"] if _hit(json.dumps(x), t)]
    legacy = [f for f in _json("toolbox/vault/legacy_archives_index.json")["files"] if _hit(f["path"] + " " + f["name"], t)]
    idx = [x for x in _json("toolbox/matrix/tools_index.json") if _hit(json.dumps(x), t)]
    return {"manifest": [{k: x.get(k) for k in ("id", "tool", "version", "device", "ios_range", "platform", "filename",
                                               "sha256", "size_bytes", "untethered", "environment_setup")} for x in tools[:limit]],
            "legacy_archives": [{"path": f["path"], "name": f["name"], "bytes": f["bytes"], "mega_handle": f["h"]}
                                for f in legacy[:limit]],
            "tools_index": idx[:limit],
            "counts": {"manifest": len(tools), "legacy_archives": len(legacy), "tools_index": len(idx)},
            "note": "manifest = checksum-verified files in the repo/vault; legacy_archives = TheLegacyArchives MEGA "
                    "index (fetch by handle); tools_index = every jailbreak tool known to the matrix"}


def archive_status() -> dict:
    root = repo_root()
    man = _json("manifest.json")
    legacy = _json("toolbox/vault/legacy_archives_index.json")
    missing = [x["filename"] for x in man["tools"] if x.get("filename") and not (root / x["filename"]).exists()]
    return {"layers": {
        "1_tools": {"manifest_entries": len(man["tools"]), "pending": len(man.get("pending", [])),
                    "files_not_in_this_checkout": len(missing)},
        "legacy_archives_index": {"files": len(legacy["files"]), "bytes": sum(f["bytes"] for f in legacy["files"])},
        "2_dependencies": "see toolbox/README.md (Archive completeness plan)",
        "3_every_ipsw": "standing requirement; starts when the AI server's storage is online",
        "4_every_tool_version": "standing requirement; starts when the AI server's storage is online"},
        "coverage": "toolbox/COVERAGE.md"}
