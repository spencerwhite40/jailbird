"""Jailbird MCP server — Phase 1 tools: the `fleet` namespace (read-only).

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

mcp = MCPServer(
    "jailbird",
    instructions=(
        "Jailbird fleet tools. Every jailbroken device that enrolls with the home backend is in the fleet. "
        "Use fleet_list or fleet_select to find devices (selectors like 'platform=ios chip=A9 os>=13'), "
        "fleet_get for one device in full, fleet_health_history for battery/health trends. "
        "All Phase 1 tools are read-only."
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
                                        verify=str(ca) if ca.exists() else True, timeout=20)
        return self._client

    def get(self, path: str, **params) -> Any:
        try:
            r = self.client().get(path, params={k: v for k, v in params.items() if v is not None})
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


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    mcp.run("stdio")


if __name__ == "__main__":
    main()
