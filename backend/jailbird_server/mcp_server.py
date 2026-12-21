"""Jailbird MCP server — `fleet` (Phase 1, read-only), `repo` and `theme` (Phase 2).

Talks to the backend's HTTPS admin API (pinned to the home CA, admin token from the OS keychain),
so it works the same whether the backend runs on this machine or another one at home.
Tool names use underscores (`fleet_list`) because MCP clients require [A-Za-z0-9_-]; they map
1:1 to the catalog's dotted names (`fleet.list`) in docs/mcp/MCP_TOOL_CATALOG.md.

Register with Claude Code (from the repo root this is already in .mcp.json):
  claude mcp add jailbird -- jailbird-mcp
"""
from __future__ import annotations

import logging
import os
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .config import Settings
from .credentials import load_token

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
# Catalog risk class "change": reversible, logged. "destructive": recoverable from what the tool keeps first.
CHANGE = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False)
DESTRUCTIVE = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=False)

mcp = MCPServer(
    "jailbird",
    instructions=(
        "Jailbird fleet tools. Every jailbroken device that enrolls with the home backend is in the fleet. "
        "Use fleet_list or fleet_select to find devices (selectors like 'platform=ios chip=A9 os>=13'), "
        "fleet_get for one device in full, fleet_health_history for battery/health trends. "
        "fleet_* tools are read-only. The Jailbird APT repo (served at /repo/ by the home backend, one repo for "
        "every scheme: iphoneos-arm rootful, iphoneos-arm64 rootless, iphoneos-arm64e roothide): repo_list, "
        "repo_build (theme.json or package.json folder -> one .deb per scheme, staged), repo_upload, repo_publish "
        "(staged -> live, regenerates Packages/Release), repo_remove (to trash, recoverable). theme_list and "
        "theme_build cover themes (one source -> WinterBoard, Anemone and SnowBoard layouts). Every change tool "
        "accepts dry_run and is written to the audit log."
    ),
)


class Backend:
    def __init__(self, settings: Settings | None = None, client: httpx.Client | None = None):
        self.settings = settings or Settings.load()
        self._client = client

    def client(self) -> httpx.Client:
        if self._client is None:
            url = os.environ.get("JAILBIRD_URL", f"https://127.0.0.1:{self.settings.https_port}")
            token = load_token(self.settings)
            if not token:
                raise RuntimeError("No admin token found. Run `jailbird init` (or set JAILBIRD_TOKEN).")
            ca = self.settings.tls_dir / "ca.crt"
            self._client = httpx.Client(base_url=url, headers={"Authorization": f"Bearer {token}"},
                                        verify=str(ca) if ca.exists() else True,
                                        timeout=httpx.Timeout(20, read=300))  # builds can take a while
        return self._client

    def get(self, path: str, **params) -> Any:
        return self._send("GET", path, params={k: v for k, v in params.items() if v is not None})

    def post(self, path: str, json: Any = None, content: bytes | None = None) -> Any:
        return self._send("POST", path, json=json, content=content)

    def _send(self, method: str, path: str, **kw) -> Any:
        try:
            r = self.client().request(method, path, **kw)
        except httpx.ConnectError as e:
            raise RuntimeError(f"Backend not reachable ({e}). Is `jailbird serve` running?") from e
        if r.status_code >= 400:
            try:
                detail = r.json().get("detail")
            except ValueError:
                detail = r.text
            raise RuntimeError(f"{r.status_code}: {detail}")
        return r.json()


backend = Backend()


@mcp.tool(annotations=READ_ONLY)
def fleet_list(select: str = "all") -> dict[str, Any]:
    """List enrolled devices with status: identity, iOS, jailbreak, battery, last check-in.

    select: group selector, space-separated terms that must all match. 'all' = everything.
      Keys: name, platform, chip, product_type, os, build, package_scheme, jailbreak, revoked, seen_within.
      Ops: =  !=  ~ (glob)  and for os: >= <= > <.  seen_within takes 30m / 12h / 7d.
      Examples: 'platform=ios os<10', 'chip=A9 seen_within=1d', 'name~iPad*'.
    """
    return backend.get("/v1/admin/devices", select=select)


@mcp.tool(annotations=READ_ONLY)
def fleet_get(device: str) -> dict[str, Any]:
    """One device in full: identity, iOS build, package scheme, jailbreak, battery, installed packages,
    latest diagnostics and the last check-in. `device` is the device id or its exact name."""
    return backend.get(f"/v1/admin/devices/{device}")


@mcp.tool(annotations=READ_ONLY)
def fleet_select(select: str) -> dict[str, Any]:
    """Resolve a group selector to the matching devices (id + name only), for targeting a group.
    Same selector syntax as fleet_list."""
    out = backend.get("/v1/admin/devices", select=select)
    return {"count": out["count"], "devices": [{"id": d["id"], "name": d["name"]} for d in out["devices"]]}


@mcp.tool(annotations=READ_ONLY)
def fleet_health_history(device: str, days: int = 30) -> dict[str, Any]:
    """Check-in history for one device over the last `days` days, newest first: iOS build, battery level,
    battery health %, cycle count, temperature, charging, transport. Use it to spot battery wear or
    a device that stopped checking in."""
    return backend.get(f"/v1/admin/devices/{device}/history", days=days)


@mcp.tool(annotations=CHANGE)
def fleet_register(name: str | None = None, ttl_minutes: int = 15) -> dict[str, Any]:
    """Add a device to the fleet: creates a one-time pairing code (single use, expires after ttl_minutes).
    On the device (with the ARK Agent package installed from the ARK repo) run: ark enroll <server> <code>.
    The device proves the code without sending it and receives its secret sealed (JBP1), so this is safe
    even over the plain-HTTP listener that iOS 2-9 devices use. name: what to call the device."""
    return backend.post("/v1/admin/pairing", json={"name": name, "ttl_minutes": ttl_minutes})


@mcp.tool(annotations=CHANGE)
def fleet_retire(device: str) -> dict[str, Any]:
    """Retire a device: revoke its secret so it can no longer check in (history is kept). Re-pair it with
    fleet_register to bring it back. device: id or exact name."""
    return backend.post(f"/v1/admin/devices/{device}/revoke")


# ---------------- repo (Phase 2) ----------------
@mcp.tool(annotations=READ_ONLY)
def repo_list() -> dict[str, Any]:
    """The Jailbird APT repo: every published package (id, version, architecture = package scheme, section,
    depends, sha256) and everything staged but not yet published. Devices add the repo as
    `https://<server>:8443/repo/` (iOS 10+) or `http://<server>:8080/repo/` (Cydia on iOS 2-9)."""
    return backend.get("/v1/admin/repo")


@mcp.tool(annotations=CHANGE)
def repo_build(source: str, schemes: list[str] | None = None, publish: bool = False,
               dry_run: bool = False) -> dict[str, Any]:
    """Build .debs from a source folder on the backend machine, one per package scheme, into staging.

    source: folder with theme.json (a theme: icons/<bundle id>.png, wallpaper.png, lockscreen.png) or
      package.json (any package: control fields + layout/ written at rootful paths + optional scripts/).
    schemes: any of rootful (iphoneos-arm), rootless (iphoneos-arm64, moved under /var/jb),
      roothide (iphoneos-arm64e). Default: every scheme the source declares.
    publish: also publish what was built. dry_run: build in memory and report, write nothing.
    A version already published with different content is reported as a conflict: bump the version."""
    return backend.post("/v1/admin/repo/build", json={"source": source, "schemes": schemes, "publish": publish,
                                                      "dry_run": dry_run})


@mcp.tool(annotations=CHANGE)
def repo_upload(path: str, publish: bool = False) -> dict[str, Any]:
    """Stage a prebuilt .deb from this machine (path on the machine running this MCP server). Use for packages
    built elsewhere (a tweak from the dev pipeline, a mirrored package). publish: also publish it now."""
    with open(os.path.expanduser(path), "rb") as f:
        data = f.read()
    staged = backend.post("/v1/admin/repo/upload", content=data)
    if publish:
        return {"staged": staged, **backend.post("/v1/admin/repo/publish", json={"files": [staged["file"]]})}
    return staged


@mcp.tool(annotations=CHANGE)
def repo_publish(files: list[str] | None = None, dry_run: bool = False) -> dict[str, Any]:
    """Publish staged packages (default: all staged) into the live repo and regenerate Packages
    (plain, .gz, .bz2, .xz) and Release (MD5Sum/SHA1/SHA256). Published versions are immutable."""
    return backend.post("/v1/admin/repo/publish", json={"files": files, "dry_run": dry_run})


@mcp.tool(annotations=DESTRUCTIVE)
def repo_remove(package: str, version: str | None = None, architecture: str | None = None,
                dry_run: bool = False) -> dict[str, Any]:
    """Take a package off the repo (all versions/schemes unless narrowed). The .debs move to the backend's
    trash/ folder, so it is recoverable; devices that installed it keep it until they remove it."""
    return backend.post("/v1/admin/repo/remove", json={"package": package, "version": version,
                                                       "architecture": architecture, "dry_run": dry_run})


# ---------------- theme (Phase 2) ----------------
@mcp.tool(annotations=READ_ONLY)
def theme_list() -> dict[str, Any]:
    """Theme sources the backend knows (its theme folders) with id, version, icon count, and which schemes of
    that version are published."""
    return backend.get("/v1/admin/themes")


@mcp.tool(annotations=CHANGE)
def theme_build(source: str, schemes: list[str] | None = None, publish: bool = False,
                dry_run: bool = False) -> dict[str, Any]:
    """Build one theme source into every engine's layout and every scheme: rootful (WinterBoard Icons/ +
    Anemone/SnowBoard IconBundles/, depends winterboard | com.spark.snowboard), rootless and roothide
    (IconBundles/, depends com.spark.snowboard). Same as repo_build on a theme.json folder."""
    return backend.post("/v1/admin/repo/build", json={"source": source, "schemes": schemes, "publish": publish,
                                                      "dry_run": dry_run, "kind": "theme"})


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    mcp.run("stdio")


if __name__ == "__main__":
    main()
