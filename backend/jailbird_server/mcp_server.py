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

from . import knowledge as kn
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
        "accepts dry_run and is written to the audit log. Knowledge (no device needed): jb_plan (best jailbreak route "
        "for a device/iOS/host), knowledge_matrix, dev_platform (mandatory before building for a device), "
        "knowledge_recipes, knowledge_devplatform, knowledge_sources, vault_search, archive_status, host_profiles. "
        "theme_push sends a theme to a fleet selector at runtime (no reinstall); theme_rollback withdraws it. "
        "Playbooks: jb_playbook (versioned plan for device+iOS+host), jb_playbooks, jb_record_run. "
        "USB (this machine, no jailbreak): device_list, device_info, diag_battery, diag_full (records health "
        "history), device_crash_reports, device_apps, device_screenshot, device_power (confirm required). "
        "ssh_run runs a root command on a device over SSH (audited, host key pinned); jb_verify, pkg_query, "
        "pkg_change (apt, dry run first), proc_list/proc_control do the common ones safely. audit_query searches "
        "the action log. control_stop_all is the kill switch (only the owner resumes). Devices: fleet_register makes a pairing code for `ark enroll`; fleet_retire revokes a device. "
        "ARKOS is what people see on a device (/os/ in any browser at home): arkos_home is the board, arkos_alerts "
        "everything open (SOS, NEEDS SOMEONE, notes), arkos_people/arkos_trip the sign-out board, arkos_messages, "
        "arkos_stores/arkos_stock_log the storehouse, arkos_ask the library and site log, arkos_upkeep, arkos_events, "
        "arkos_sensors, arkos_log_read the day log; backend_backup copies the records."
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


@mcp.tool(annotations=READ_ONLY)
def jb_verify(device: str) -> dict[str, Any]:
    """Is the device jailbroken right now (over SSH): root, bootstrap markers (Procursus, Dopamine, palera1n,
    unc0ver, Elucubratus), package managers (Cydia/Sileo/Zebra/Installer), dpkg/apt, roothide jbroot, the
    package scheme dpkg reports (stored as the device's scheme of record) and the ARK agent version.
    Run it after a reboot to see whether a semi-tethered jailbreak needs re-running."""
    return backend.get(f"/v1/admin/devices/{device}/jb/verify")


@mcp.tool(annotations=READ_ONLY)
def pkg_query(device: str, action: str = "list", packages: list[str] | None = None,
              query: str | None = None) -> dict[str, Any]:
    """Read a device's packages over SSH. action: list (installed, with versions), search (query against the
    device's sources), show (packages' full records), sources (its repo list files). Paths follow the device's
    package scheme (rootless under /var/jb)."""
    if action not in ("list", "search", "show", "sources"):
        raise ValueError("pkg_query action is list, search, show or sources; changes go through pkg_change")
    return backend.get(f"/v1/admin/devices/{device}/pkg", action=action, packages=packages or None, query=query)


@mcp.tool(annotations=CHANGE)
def pkg_change(device: str, action: str, packages: list[str] | None = None, dry_run: bool = True) -> dict[str, Any]:
    """Change a device's packages with apt over SSH. action: update (refresh sources), install, remove, upgrade
    (named packages, or everything when none named). dry_run (default True) runs apt's own simulation and
    returns the plan (what gets installed, upgraded, removed, including dependencies); run again with
    dry_run=False to apply. Removing a jailbreak's core packages can break it: read the plan. Audited."""
    if action not in ("update", "install", "remove", "upgrade"):
        raise ValueError("pkg_change action is update, install, remove or upgrade")
    return backend.post(f"/v1/admin/devices/{device}/pkg",
                        json={"action": action, "packages": packages or [], "dry_run": dry_run})


@mcp.tool(annotations=READ_ONLY)
def proc_list(device: str, daemons: bool = False) -> dict[str, Any]:
    """Processes on a device (pid, user, cpu, mem, command), or with daemons=True the launchd job list."""
    return backend.get(f"/v1/admin/devices/{device}/proc", daemons=daemons)


@mcp.tool(annotations=CHANGE)
def proc_control(device: str, action: str, name: str) -> dict[str, Any]:
    """kill: killall a process by name (e.g. SpringBoard to respring). restart: stop and start a launchd job by
    label (e.g. com.arkproject.agent). Audited."""
    if action not in ("kill", "restart"):
        raise ValueError("proc_control action is kill or restart")
    return backend.post(f"/v1/admin/devices/{device}/proc", json={"action": action, "name": name})


@mcp.tool(annotations=READ_ONLY)
def audit_query(action: str | None = None, device: str | None = None, who: str | None = None,
                days: float | None = None, limit: int = 100) -> list[dict[str, Any]]:
    """Search the action log, newest first. action: prefix such as 'ssh.', 'pkg.install', 'theme.';
    device: id or name; who: actor substring; days: only the last N days. Use it to answer 'what changed on X'
    or before repeating something that may already have run."""
    return backend.get("/v1/admin/audit", action=action, target=device, who=who, days=days, limit=limit)


@mcp.tool(annotations=READ_ONLY)
def control_status() -> dict[str, Any]:
    """Is the kill switch on, who set it, when and why."""
    return backend.get("/v1/admin/control")


@mcp.tool(annotations=CHANGE)
def control_stop_all(reason: str) -> dict[str, Any]:
    """Kill switch: halt every action across the fleet now (all admin changes refused; reads and check-ins keep
    working). Use it the moment something is going wrong. Only the owner can resume (CLI or Command Center),
    so say in reason what happened."""
    return backend.post("/v1/admin/control/stop", json={"reason": reason})


@mcp.tool(annotations=READ_ONLY)
def fw_list(identifier: str, fresh: bool = False) -> dict[str, Any]:
    """Every IPSW for a device model (identifier like iPhone10,3 or iPod4,1): version, build, Apple's signing status
    right now, size, published SHA-1/SHA-256, download URL, and whether it is already archived on the home server.
    Also returns CPID/BDID and board configs. Signing status is cached 10 minutes; fresh=True re-checks."""
    return backend.get(f"/v1/admin/fw/{identifier}", fresh=fresh or None)


@mcp.tool(annotations=READ_ONLY)
def fw_signing_watch(select: str = "all") -> dict[str, Any]:
    """For each device matching the fleet selector: is the iOS it runs still signed (so it could be restored to the
    same version), what Apple signs for that model right now, and whether any signed version is older than what
    it runs. Use it before any restore/upgrade decision and to spot signing windows about to matter."""
    return backend.get("/v1/admin/fw/signing", select=select)


@mcp.tool(annotations=CHANGE)
def fw_fetch(identifier: str, buildid: str, dry_run: bool = True) -> dict[str, Any]:
    """Download one IPSW into the home server's firmware archive (data/firmware/<identifier>/), verified against
    the published SHA-1/SHA-256 before it is kept. Runs in the background: returns a job id, follow it with
    fw_jobs. dry_run (default True) shows the URL, size and destination first. IPSWs are several GB."""
    return backend.post("/v1/admin/fw/fetch", json={"identifier": identifier, "buildid": buildid, "dry_run": dry_run})


@mcp.tool(annotations=READ_ONLY)
def fw_jobs() -> list[dict[str, Any]]:
    """IPSW downloads on the home server: state (running/done/failed), bytes so far, hashes when done."""
    return backend.get("/v1/admin/fw/jobs")


@mcp.tool(annotations=CHANGE)
def fw_blobs_save(device: str, versions: list[str] | None = None, dry_run: bool = False) -> dict[str, Any]:
    """Save SHSH blobs (tsschecker) for a device, into the home server's data/blobs/<ECID>/. versions: e.g.
    ['6.1.6']; none = every version Apple signs for its model right now (the usual case: save while you can).
    Needs the device's ECID and board config from one USB read (diag_full). dry_run shows the commands."""
    return backend.post(f"/v1/admin/devices/{device}/blobs/save", json={"versions": versions or [], "dry_run": dry_run})


@mcp.tool(annotations=READ_ONLY)
def fw_blobs_list(device: str) -> dict[str, Any]:
    """SHSH blobs saved for a device: file, version, build, ticket type (APTicket / img4), generator, sha256,
    and whether the file is a well-formed ticket plist."""
    return backend.get(f"/v1/admin/devices/{device}/blobs")


@mcp.tool(annotations=CHANGE)
def schedule_add(kind: str, every_minutes: int = 1440, select: str = "all") -> dict[str, Any]:
    """Add a recurring backend job. kind: blobs (save SHSH blobs for every signed version not yet saved, for
    matching devices with an ECID on record), routes (re-plan devices; a better jailbreak route is recorded and
    notified), tools (new releases of the archived tools' GitHub repos, recorded and notified), signing (signing snapshot; changes are recorded in the audit log as
    schedule.signing_changed), alerts (critical fleet alerts recorded as schedule.alert), arkos (tells the person on
    call about new ARKOS open items and everyone once one goes untaken; may run every minute), backup (copies the
    records), library (indexes new library files for Ask). Runs inside `jailbird serve`, at most every 15 minutes
    (arkos: every minute), paused while the kill switch is on."""
    return backend.post("/v1/admin/schedules", json={"kind": kind, "every_minutes": every_minutes, "select": select})


@mcp.tool(annotations=READ_ONLY)
def schedule_list() -> list[dict[str, Any]]:
    """Recurring jobs: kind, interval, selector, enabled, last run, next run and the last result."""
    return backend.get("/v1/admin/schedules")


@mcp.tool(annotations=CHANGE)
def schedule_remove(schedule_id: str) -> dict[str, Any]:
    """Disable a recurring job (kept, with its history)."""
    return backend.post(f"/v1/admin/schedules/{schedule_id}/remove")


@mcp.tool(annotations=CHANGE)
def schedule_run(schedule_id: str) -> dict[str, Any]:
    """Run a recurring job now and return its result."""
    return backend.post(f"/v1/admin/schedules/{schedule_id}/run")


@mcp.tool(annotations=CHANGE)
def notify_send(title: str, message: str = "", level: str = "info") -> dict[str, Any]:
    """Tell Spencer something: level info | action (something finished) | decision (needs his call) | physical
    (needs hands on a device: DFU buttons, cable) | critical. Always recorded in the audit log; delivered to his
    phone only if a channel is set (settings.json `notify`: ntfy or webhook). Works during a kill-switch stop."""
    return backend.post("/v1/admin/notify", json={"title": title, "message": message, "level": level})


@mcp.tool(annotations=CHANGE)
def jb_update_watch(select: str = "all", host: str = "generic-windows-amd-desktop") -> dict[str, Any]:
    """Re-plan every matching device through the toolbox's decision path and compare with its last snapshot:
    reports devices whose best route changed (stay/restore, recipe, untethered vs semi, requirements,
    alternatives) after a toolbox update or an iOS change. Stores the new snapshot on each device."""
    return backend.post(f"/v1/admin/jb/update-watch?select={select}&host={host}")


@mcp.tool(annotations=READ_ONLY)
def backend_status() -> dict[str, Any]:
    """The home backend itself: version, uptime, listener ports, kill-switch state, fleet size, recurring jobs and
    their last result, storage used by vault/firmware/blobs/repo/database, free disk, notification channel."""
    return backend.get("/v1/admin/status")


@mcp.tool(annotations=READ_ONLY)
def backend_logs(lines: int = 200, match: str | None = None) -> dict[str, Any]:
    """Tail of the backend's own log (data/logs/backend.log), optionally only lines containing `match`."""
    return backend.get("/v1/admin/logs", lines=lines, match=match)


@mcp.tool(annotations=CHANGE)
def host_add(name: str, address: str, user: str, os: str = "linux", port: int = 22,
             profile: str | None = None) -> dict[str, Any]:
    """Register a computer the fleet runs tools on (os: windows | macos | linux; profile: a host_profiles id for
    jb_plan). Returns the backend's SSH public key and where to put it on that host; nothing is installed on the
    host by this call."""
    return backend.post("/v1/admin/hosts", json={"name": name, "address": address, "user": user, "os": os,
                                                 "port": port, "profile": profile})


@mcp.tool(annotations=READ_ONLY)
def host_list() -> dict[str, Any]:
    """Registered host computers (address, OS, user, pinned host key, profile) and the backend's public key."""
    return backend.get("/v1/admin/hosts")


@mcp.tool(annotations=DESTRUCTIVE)
def host_exec(host: str, command: str | None = None, applescript: str | None = None, timeout: float = 120,
              dry_run: bool = False) -> dict[str, Any]:
    """Run a shell command on a registered host over SSH (PowerShell/cmd on Windows OpenSSH, sh on macOS/Linux),
    or on a Mac an AppleScript (osascript) to drive GUI apps such as old iTunes or PwnageTool. Host key pinned on
    first contact; every call audited. dry_run shows the exact command."""
    return backend.post(f"/v1/admin/hosts/{host}/exec", json={"command": command, "applescript": applescript,
                                                              "timeout": timeout, "dry_run": dry_run})


@mcp.tool(annotations=CHANGE)
def host_retire(host: str) -> dict[str, Any]:
    """Stop using a registered host (kept in history)."""
    return backend.post(f"/v1/admin/hosts/{host}/retire")


@mcp.tool(annotations=CHANGE)
def device_agent(device: str, command: str) -> dict[str, Any]:
    """Run an ARK agent command on an enrolled device over SSH. command: status | info | checkin (report now) |
    theme-sync (apply the assigned theme and respring) | respring | safemode (crash SpringBoard into
    Substrate/ElleKit safe mode to recover from a bad tweak). Audited."""
    return backend.post(f"/v1/admin/devices/{device}/agent", json={"command": command})


@mcp.tool(annotations=CHANGE)
def pkg_sources(device: str, action: str, name: str, url: str | None = None, update: bool = True) -> dict[str, Any]:
    """Add or remove an apt repository on a device, in a file the backend owns (sources.list.d/ark-<name>.list,
    under /var/jb on rootless). Typical: add the home ARK repo (https://<server>:8443/repo/ on iOS 10+,
    http://<server>:8080/repo/ on iOS 2-9). update runs apt-get update after. The package managers' own lists
    are never edited."""
    return backend.post(f"/v1/admin/devices/{device}/sources",
                        json={"action": action, "name": name, "url": url, "update": update})


@mcp.tool(annotations=CHANGE)
def jb_prepare(playbook_id: str, host: str | None = None, dry_run: bool = True) -> dict[str, Any]:
    """Before running a playbook: list every file its tools need for the playbook's host OS, each proven by
    SHA-256 from the repo's toolbox or the home vault, plus what's missing and why. With a registered host
    (host_add) and dry_run=False, copy them to ~/ark-work/<playbook>/ on that host over SFTP and re-check each
    hash there. Downloads nothing from the internet."""
    return backend.post(f"/v1/admin/playbooks/{playbook_id}/prepare", json={"host": host, "dry_run": dry_run})


@mcp.tool(annotations=CHANGE)
def repo_mirror(base: str, dists: list[str] | None = None, dry_run: bool = True, limit: int | None = None) -> dict[str, Any]:
    """Mirror an external APT repository into the home vault (archive layer 4): every .deb checked against the
    repo's own Packages hashes (SHA256/SHA1/MD5 + size), indexes stored too, already-held files skipped so a
    rerun resumes. Flat repos: base only (e.g. https://repo.chariz.com/). Dists repos: base + dists (e.g.
    https://apt.saurik.com/ with ['ios/1443.00', 'tangelo-3.7']). dry_run (default) counts packages and bytes
    first. Runs in the background on the home server; follow it with repo_mirror_jobs."""
    return backend.post("/v1/admin/mirror", json={"base": base, "dists": dists, "dry_run": dry_run, "limit": limit})


@mcp.tool(annotations=READ_ONLY)
def repo_mirror_jobs() -> list[dict[str, Any]]:
    """Mirror jobs: indexes read, packages planned, stored, already held, failures (first 50) and state."""
    return backend.get("/v1/admin/mirror")


@mcp.tool(annotations=CHANGE)
def archive_fill(kind: str, targets: list[str] | None = None, dry_run: bool = True, max_gb: float = 50) -> dict[str, Any]:
    """Run an archive job on the home server (toolbox/README.md, archive completeness plan). kind=github: every
    release asset of every tool repo (toolbox/vault/github_tool_repos.json, or targets as owner/repo), checked
    against GitHub's published digest, into the vault (layer 4). kind=ipsw: every IPSW for the given models (or
    all in firmware_links.json), checked against published hashes, into data/firmware (layer 3). dry_run (default)
    counts files and bytes first; max_gb caps one run, and it always leaves 20 GB (or 5% of the disk) free. Resumable."""
    return backend.post("/v1/admin/archive/fill", json={"kind": kind, "targets": targets, "dry_run": dry_run,
                                                         "max_gb": max_gb})


@mcp.tool(annotations=READ_ONLY)
def archive_jobs() -> list[dict[str, Any]]:
    """Archive jobs: planned files and bytes, stored, already held, missing repos/models, failures."""
    return backend.get("/v1/admin/archive/jobs")


@mcp.tool(annotations=READ_ONLY)
def diag_compare(device: str, days: int = 90) -> dict[str, Any]:
    """A device against its own history over the last `days`: battery health, cycles and temperature then vs now
    (with health loss per 30 days), temperature range, and whether iOS changed. Spots a battery wearing fast."""
    return backend.get(f"/v1/admin/devices/{device}/compare", days=days)


@mcp.tool(annotations=READ_ONLY)
def fleet_alerts() -> dict[str, Any]:
    """Everything in the fleet that needs attention, worst first: battery too hot (warn/critical), battery
    worn below the health threshold, held on charge at full for days (always-plugged nodes: swelling risk),
    low battery not charging, and devices that stopped checking in. Thresholds are owner settings
    (settings.json `alerts`), returned with the result. Run this first when asked how the fleet is doing."""
    return backend.get("/v1/admin/alerts")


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


@mcp.tool(annotations=DESTRUCTIVE)
def ssh_run(target: str, command: str, timeout: float = 60, dry_run: bool = False) -> dict[str, Any]:
    """Run a shell command as root on an enrolled device over SSH (the backend connects with its own key, which
    the device installed at pairing). Returns exit_status, stdout, stderr. Anything is possible here, so check
    dev_platform/fleet_get first and prefer dry_run for anything that changes the device. The host key is pinned
    on first contact; a changed key is refused. Every call is audited.
    target: device id or name. Needs OpenSSH on the device and a check-in from its LAN address."""
    return backend.post(f"/v1/admin/devices/{target}/ssh", json={"command": command, "timeout": timeout,
                                                                "dry_run": dry_run})


@mcp.tool(annotations=DESTRUCTIVE)
def ssh_run_group(select: str, command: str, timeout: float = 60, dry_run: bool = True) -> dict[str, Any]:
    """Run one root command on every enrolled device matching a fleet selector ('all', 'os<10', 'chip=A9'), one
    after another; per-device exit status/output or error. dry_run defaults to TRUE here (lists the targets): pass
    dry_run=False to actually run it. Audited."""
    return backend.post("/v1/admin/ssh/group", json={"select": select, "command": command, "timeout": timeout,
                                                     "dry_run": dry_run})


@mcp.tool(annotations=READ_ONLY)
def ssh_file_get(target: str, path: str, save_to: str | None = None) -> dict[str, Any]:
    """Read a file from an enrolled device over SFTP (as root). save_to: write it to this path on this machine and
    return only the size; otherwise text files come back as text (binary as base64). Limit 50 MB."""
    import base64
    out = backend.post(f"/v1/admin/devices/{target}/files/get", json={"path": path})
    data = base64.b64decode(out["content_b64"])
    if save_to:
        with open(os.path.expanduser(save_to), "wb") as f:
            f.write(data)
        return {"path": path, "bytes": len(data), "saved_to": save_to}
    try:
        return {"path": path, "bytes": len(data), "text": data.decode("utf-8")}
    except UnicodeDecodeError:
        return {"path": path, "bytes": len(data), "content_b64": out["content_b64"]}


@mcp.tool(annotations=CHANGE)
def ssh_file_put(target: str, path: str, text: str | None = None, from_file: str | None = None,
                 mode: str | None = None, dry_run: bool = False) -> dict[str, Any]:
    """Write a file on an enrolled device over SFTP (as root), from text or a local file on this machine. An existing
    file is first renamed to <path>.ark-bak-<timestamp> (the backup is returned), and the new content is written to a
    temp name and moved into place. mode: octal like 644 or 755."""
    import base64
    if (text is None) == (from_file is None):
        raise RuntimeError("give exactly one of text or from_file")
    data = text.encode() if text is not None else open(os.path.expanduser(from_file), "rb").read()
    return backend.post(f"/v1/admin/devices/{target}/files/put",
                        json={"path": path, "content_b64": base64.b64encode(data).decode(), "mode": mode,
                              "dry_run": dry_run})


@mcp.tool(annotations=CHANGE)
def ssh_settings(target: str, host: str | None = None, port: int | None = None, user: str | None = None,
                 forget_hostkey: bool = False) -> dict[str, Any]:
    """Set how the backend reaches a device over SSH (host override, port e.g. 2222 for dropbear, user), or clear
    its pinned host key after the device was re-imaged or re-jailbroken (forget_hostkey)."""
    return backend.post(f"/v1/admin/devices/{target}/ssh/settings",
                        json={"ssh_host": host, "ssh_port": port, "ssh_user": user, "forget_hostkey": forget_hostkey})


# ---------------- jailbreak playbooks (Phase 6 groundwork) ----------------
@mcp.tool(annotations=CHANGE)
def jb_playbook(target: str, version: str | None = None, build: str | None = None,
                host: str = "generic-windows-amd-desktop", with_requirements: bool = False) -> dict[str, Any]:
    """Get the versioned jailbreak playbook for a device (identifier, model name or enrolled fleet device) on an
    iOS version/build with a host computer: every phase (restore route, jailbreak), blockers, host setup, device
    steps, the recipe's own steps (actor computer/device/either) and the fallback ladder. Same content -> same
    version; toolbox changes -> a new version, which starts untested. unattended_allowed is true only after a
    passing real-device run was recorded (jb_record_run)."""
    return backend.post("/v1/admin/playbooks/generate", json={"target": target, "version": version, "build": build,
                                                              "host": host, "with_requirements": with_requirements})


@mcp.tool(annotations=READ_ONLY)
def jb_playbooks(identifier: str | None = None) -> list[dict[str, Any]]:
    """Every playbook version (optionally for one identifier) with status untested/tested/retired and its runs."""
    return backend.get("/v1/admin/playbooks", identifier=identifier)


@mcp.tool(annotations=CHANGE)
def jb_record_run(playbook_id: str, outcome: str, device: str | None = None, notes: str = "",
                  step_results: list[Any] | None = None) -> dict[str, Any]:
    """Record a real-device run of a playbook: outcome passed | failed | partial, the fleet device, notes (exact
    error text, ladder rung used, cable/port) and per-step results. A passing run marks that version tested.
    Also appended to toolbox/hosts/test_log.jsonl in the repo."""
    return backend.post(f"/v1/admin/playbooks/{playbook_id}/runs", json={"outcome": outcome, "device": device,
                                                                          "notes": notes,
                                                                          "step_results": step_results or []})


# ---------------- USB devices (device.*, diag.*): on this machine, no jailbreak needed ----------------
from . import usbdev  # noqa: E402


def _usb(coro):
    try:
        return usbdev.run(coro)
    except usbdev.UsbError as e:
        raise RuntimeError(str(e)) from None


@mcp.tool(annotations=READ_ONLY)
def device_list() -> list[dict[str, Any]]:
    """iOS devices connected to THIS machine over USB (or usbmux Wi-Fi): UDID and connection type."""
    return _usb(usbdev.list_devices())


@mcp.tool(annotations=READ_ONLY)
def device_info(udid: str | None = None) -> dict[str, Any]:
    """Identity of a connected device read over USB (no jailbreak): model, board, iOS version/build, chip ID, ECID,
    serial, activation and passcode state, Wi-Fi/Bluetooth addresses, baseband, storage, battery level.
    udid: which device when several are plugged in (device_list)."""
    return _usb(usbdev.info(udid))


@mcp.tool(annotations=READ_ONLY)
def diag_battery(udid: str | None = None) -> dict[str, Any]:
    """Battery over USB from the IORegistry: level, cycle count, design vs full-charge capacity (true health %),
    temperature, voltage, current, charging/external power."""
    return _usb(usbdev.battery(udid))


@mcp.tool(annotations=CHANGE)
def diag_full(udid: str | None = None, record: bool = True) -> dict[str, Any]:
    """Full plug-in read: identity + storage + battery health + crash-report list, plus the matching dev profile and
    best jailbreak plan for the model/iOS it reports. record: store the reading in the fleet registry's health
    history (when the device is enrolled; it is matched by UDID)."""
    ident = _usb(usbdev.info(udid))
    batt = _usb(usbdev.battery(udid))
    try:
        crashes = _usb(usbdev.crash_reports(udid, limit=100))
    except RuntimeError as e:
        crashes = [f"unavailable: {e}"]
    out: dict[str, Any] = {"identity": ident, "battery": batt, "crash_reports": crashes}
    pt, ver = ident.get("ProductType"), ident.get("ProductVersion")
    if pt and ver:
        try:
            out["dev_platform"] = {k: v for k, v in kn.dev_platform(pt, ver).items() if k != "profile"}
            out["jb_plan"] = {k: v for k, v in kn.jb_plan(pt, ver, ident.get("BuildVersion")).items()
                              if k in ("plan", "result", "device_context")}
        except kn.KnowledgeError as e:
            out["knowledge"] = str(e)
    if record:
        try:
            out["fleet"] = backend.post("/v1/admin/usb-reading", json=usbdev.checkin_payload(ident, batt))
        except RuntimeError as e:
            out["fleet"] = f"not recorded: {e}"
    return out


@mcp.tool(annotations=READ_ONLY)
def device_crash_reports(udid: str | None = None, pull_to: str | None = None, match: str | None = None) -> Any:
    """Crash and kernel-panic logs on a connected device. Without pull_to: the list. With pull_to (a folder on this
    machine): copy them there (match: regex on names, e.g. 'panic'). A 'missing sensor' panic points at a bad part."""
    if pull_to:
        return {"pulled_to": _usb(usbdev.pull_crash_reports(pull_to, udid, match))}
    return _usb(usbdev.crash_reports(udid))


@mcp.tool(annotations=READ_ONLY)
def device_apps(udid: str | None = None) -> list[dict[str, Any]]:
    """Installed apps on a connected device (bundle id, name, version, User/System)."""
    return _usb(usbdev.apps(udid))


@mcp.tool(annotations=READ_ONLY)
def device_screenshot(dest: str, udid: str | None = None) -> dict[str, Any]:
    """Screenshot of a connected device saved as PNG at dest (a path on this machine). Needs the developer disk
    image (iOS < 17) or developer mode."""
    return {"saved": _usb(usbdev.screenshot(dest, udid))}


@mcp.tool(annotations=READ_ONLY)
def device_syslog(seconds: float = 10, match: str | None = None, max_lines: int = 2000,
                  udid: str | None = None) -> dict[str, Any]:
    """Capture a connected device's live system log for `seconds` (max 120), keeping lines that contain `match`
    (case-insensitive) if given. Use it while reproducing a crash, a failed jailbreak step or a tweak problem."""
    return _usb(usbdev.syslog(udid, seconds, max_lines, match))


@mcp.tool(annotations=READ_ONLY)
def device_files_list(path: str = "/", udid: str | None = None) -> dict[str, Any]:
    """List a folder on a connected device's media partition over USB (AFC, no jailbreak): / , /DCIM, /Downloads,
    /iTunes_Control ... with type and size."""
    return _usb(usbdev.files_list(path, udid))


@mcp.tool(annotations=READ_ONLY)
def device_files_pull(path: str, dest: str, udid: str | None = None) -> dict[str, Any]:
    """Copy one file from a connected device's media partition (AFC) to dest on this machine; returns its sha256.
    Photos for data recovery live under /DCIM."""
    return _usb(usbdev.files_pull(path, dest, udid))


@mcp.tool(annotations=READ_ONLY)
def device_profiles(udid: str | None = None) -> dict[str, Any]:
    """Configuration profiles installed on a connected device (identifier, name, organization). An unknown MDM
    or VPN profile is worth checking before jailbreaking a second-hand device."""
    return _usb(usbdev.profiles(udid))


@mcp.tool(annotations=CHANGE)
def device_app_install(ipa_path: str, udid: str | None = None) -> dict[str, Any]:
    """Install an .ipa/.tipa from this machine onto a connected device over USB. Signed IPAs install anywhere;
    unsigned ones need AppSync Unified on a jailbroken device. Check the file against the vault first
    (vault_search / vault_verify): returns its sha256."""
    return _usb(usbdev.app_install(ipa_path, udid))


@mcp.tool(annotations=DESTRUCTIVE)
def device_app_remove(bundle_id: str, udid: str | None = None, confirm: bool = False) -> dict[str, Any]:
    """Uninstall an app (and its data) from a connected device. The app's data is gone unless backed up;
    confirm must be true, otherwise this only reports what would be removed."""
    if confirm and Settings.load().autonomy.get("destructive") == "dry_run_only":
        raise RuntimeError("destructive actions are set to dry-run only by the owner")
    if not confirm:
        return {"dry_run": True, "would_remove": bundle_id, "warning": "the app's data is deleted with it"}
    return _usb(usbdev.app_remove(bundle_id, udid))


@mcp.tool(annotations=CHANGE)
def device_usb_tunnel(action: str = "list", udid: str | None = None, device_port: int = 22,
                      local_port: int = 2222) -> Any:
    """Forward a local port on this machine to a port on a USB-connected device (what iproxy does), so SSH works
    over the cable when the device has no network. action: start | stop | list. After start:
    ssh -p <local_port> root@127.0.0.1. Listens on 127.0.0.1 only; lives as long as this MCP server process."""
    try:
        if action == "start":
            return usbdev.tunnel_start(udid, device_port, local_port)
        if action == "stop":
            return usbdev.tunnel_stop(local_port)
        return usbdev.tunnel_list()
    except usbdev.UsbError as e:
        raise RuntimeError(str(e)) from None


@mcp.tool(annotations=CHANGE)
def device_backup(action: str = "list", dest: str | None = None, udid: str | None = None,
                  full: bool = True) -> Any:
    """Local backup of a connected device (iTunes/Finder format, mobilebackup2) into dest on this machine, before
    anything risky (restore, jailbreak, removal). action: start (needs dest) | list (jobs with percent/state).
    Runs in the background. If backup encryption is on, the device encrypts with its own password; this tool
    never takes or stores one."""
    if action == "start":
        if not dest:
            raise RuntimeError("start needs dest (a folder on this machine)")
        return usbdev.backup_start(dest, udid, full)
    return usbdev.backup_jobs()


@mcp.tool(annotations=READ_ONLY)
def device_trust_status(udid: str | None = None) -> dict[str, Any]:
    """Is this machine paired (trusted) with the connected device. If not, unlock the device and tap Trust."""
    return _usb(usbdev.pair_status(udid))


@mcp.tool(annotations=DESTRUCTIVE)
def device_power(action: str, udid: str | None = None, confirm: bool = False) -> dict[str, Any]:
    """Reboot, shut down or put a connected device into recovery mode. action: reboot | shutdown | recovery.
    A reboot or shutdown ends a tethered or semi-tethered jailbreak until it is re-run (check fleet_get's jailbreak
    and knowledge_matrix's recipe_type first); recovery leaves the device in recovery until it is exited.
    confirm must be true; without it this only reports what would happen."""
    if action not in ("reboot", "shutdown", "recovery"):
        raise RuntimeError("action must be reboot, shutdown or recovery")
    if confirm and Settings.load().autonomy.get("destructive") == "dry_run_only":
        raise RuntimeError("destructive actions are set to dry-run only by the owner")
    if not confirm:
        return {"dry_run": True, "action": action, "udid": udid,
                "warning": "tethered/semi-tethered jailbreaks are lost until re-run; recovery needs exiting"}
    return _usb(usbdev.power(action, udid))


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


@mcp.tool(annotations=CHANGE)
def theme_push(source: str, select: str = "all", respring: bool = False, dry_run: bool = False) -> dict[str, Any]:
    """Push a theme to devices at runtime, no reinstall (Phase 4). source: theme folder (theme.json) on the backend
    machine. select: fleet selector for which devices get it ('all', 'os<10', 'name=ipad2'). The newest matching
    assignment wins per device. Devices apply it at their next check-in (every 15 min) or `ark theme sync`:
    only changed files are fetched, every file is hash-checked, files the theme dropped are removed.
    respring: devices respring as soon as the files are in place (otherwise the change shows at the next respring).
    The theme must have been enabled once in the device's engine (WinterBoard/Anemone/SnowBoard)."""
    return backend.post("/v1/admin/themes/push", json={"source": source, "select": select, "respring": respring,
                                                      "dry_run": dry_run})


@mcp.tool(annotations=READ_ONLY)
def theme_assignments() -> list[dict[str, Any]]:
    """Every theme push: selector, theme, version, respring, active or replaced, when."""
    return backend.get("/v1/admin/themes/assignments")


@mcp.tool(annotations=CHANGE)
def theme_rollback(assignment_id: str) -> dict[str, Any]:
    """Withdraw a theme push. Devices then follow the next-newest matching assignment (the previous theme)
    at their next sync; devices with none left keep the files they have."""
    return backend.post(f"/v1/admin/themes/assignments/{assignment_id}/remove")


# ---------------- knowledge, dev, jb, vault, host (local repo data; no device needed) ----------------
def _device_facts(target: str, version: str | None, build: str | None) -> tuple[str, str | None, str | None]:
    """A device identifier/name from the matrix, or an enrolled fleet device (its reported model and iOS)."""
    try:
        return kn.resolve_identifier(target), version, build
    except kn.KnowledgeError as first:
        try:
            d = backend.get(f"/v1/admin/devices/{target}")
        except RuntimeError:
            raise first from None
        if not d.get("product_type"):
            raise RuntimeError(f"fleet device {target} hasn't reported its model yet") from None
        return d["product_type"], version or d.get("os_version"), build or d.get("os_build")


@mcp.tool(annotations=READ_ONLY)
def jb_plan(target: str, version: str | None = None, build: str | None = None,
            host: str = "generic-windows-amd-desktop", with_requirements: bool = False) -> dict[str, Any]:
    """The best jailbreak route for a device on an iOS version, run through the toolbox's own decision path
    (matrix -> stay or restore route -> exact recipe variant -> environment plan for the host computer).

    target: an identifier (iPhone8,4), a model name ('iPod touch (4th generation)') or an enrolled fleet device
      (its reported model and iOS are used). version/build: the iOS on the device (build is exact).
    host: a host profile from host_profiles (which computer runs the tools). with_requirements: also consider
      routes needing SHSH blobs or hardware (Pi Pico etc.)."""
    ident, version, build = _device_facts(target, version, build)
    return kn.jb_plan(ident, version, build, host, with_requirements)


@mcp.tool(annotations=READ_ONLY)
def knowledge_matrix(target: str, version: str | None = None, build: str | None = None) -> dict[str, Any]:
    """Jailbreak matrix rows for a device: per iOS build, whether it's jailbreakable, the best tool, its type
    (untethered/semi-...), alternatives, the best plan and the IPSW link. Narrow with version or build."""
    ident, version, build = _device_facts(target, version, build)
    return kn.matrix(ident, version, build)


@mcp.tool(annotations=READ_ONLY)
def dev_platform(target: str, version: str | None = None) -> dict[str, Any]:
    """What anything built for this device + iOS must follow (toolbox/devplatform): ARCHS, deployment target,
    Xcode window, languages (Swift allowed or not), frameworks, package scheme(s), theme engines, and whether it
    can reach the backend over HTTPS. Mandatory before building, packaging or theming for a device."""
    ident, version, _ = _device_facts(target, version, None)
    if not version:
        raise RuntimeError("give the iOS version")
    return kn.dev_platform(ident, version)


@mcp.tool(annotations=READ_ONLY)
def knowledge_recipes(query: str = "", recipe_id: str | None = None) -> dict[str, Any]:
    """Jailbreak/restore recipes (toolbox/recipes): search by tool, kind or status, or get one in full by id
    (steps per variant, requirements, notices, and quoted facts from the guides)."""
    return kn.recipes(query, recipe_id)


@mcp.tool(annotations=READ_ONLY)
def knowledge_devplatform(query: str = "") -> dict[str, Any]:
    """Dev-platform rules (toolbox/devplatform/rules.json), each with the archived source it quotes.
    Search words all must match, e.g. 'rootless', 'armv6 xcode', 'swift runtime'."""
    return kn.devplatform_rules(query)


@mcp.tool(annotations=READ_ONLY)
def knowledge_sources(query: str = "", path: str | None = None) -> dict[str, Any]:
    """The archived primary documents behind every rule and recipe (Apple release notes, The Apple Wiki, Theos,
    jailbreak READMEs and source). query: words that must all appear on a line -> path:line hits.
    path: return that archived file's text."""
    return kn.sources(query, path)


@mcp.tool(annotations=READ_ONLY)
def vault_search(query: str) -> dict[str, Any]:
    """Find a tool, version or dependency: checksum-verified files in manifest.json (with environment_setup),
    the Legacy Archives (MEGA) index of 3,500+ files, and the matrix's index of every jailbreak tool."""
    return kn.vault_search(query)


@mcp.tool(annotations=CHANGE)
def vault_import(folder: str, accept_unknown: bool = False, dry_run: bool = True) -> dict[str, Any]:
    """Bring files into the home-server vault: every file in `folder` (on the backend machine) is hashed and checked
    against toolbox/vault/vault_index.json. verified -> stored by SHA-256; mismatch (name known, hash wrong:
    truncated/corrupt/replaced) -> refused; unknown -> listed, stored only with accept_unknown. dry_run defaults to
    true: run it once to see the report, then dry_run=False."""
    return backend.post("/v1/admin/vault/import", json={"folder": folder, "accept_unknown": accept_unknown,
                                                        "dry_run": dry_run})


@mcp.tool(annotations=READ_ONLY)
def vault_stored(query: str = "") -> list[dict[str, Any]]:
    """What the home-server vault actually holds (names, size, sha256, verified how, source). vault_search covers
    the indexes of what exists anywhere; this is what's on hand."""
    return backend.get("/v1/admin/vault", q=query)


@mcp.tool(annotations=READ_ONLY)
def vault_verify() -> dict[str, Any]:
    """Re-hash every stored vault file (corrupt or missing ones are listed) and report which index entries aren't
    stored yet."""
    return backend.get("/v1/admin/vault/verify")


@mcp.tool(annotations=CHANGE)
def vault_fetch(sha256: str, dest: str) -> dict[str, Any]:
    """Copy a vault file to this machine (dest: a folder or file path), re-verifying its SHA-256 on arrival.
    Use before running a recipe step that needs the tool."""
    import hashlib
    r = backend.client().get(f"/v1/admin/vault/blob/{sha256}")
    if r.status_code != 200:
        raise RuntimeError(f"{r.status_code}: {r.text[:200]}")
    if hashlib.sha256(r.content).hexdigest() != sha256:
        raise RuntimeError("download didn't match its SHA-256; not written")
    d = os.path.expanduser(dest)
    if os.path.isdir(d):
        import re
        cd = r.headers.get("content-disposition", "")
        m = re.search(r'filename="?([^";]+)', cd)
        d = os.path.join(d, m.group(1) if m else sha256)
    with open(d, "wb") as f:
        f.write(r.content)
    return {"path": d, "bytes": len(r.content), "sha256": sha256}


@mcp.tool(annotations=READ_ONLY)
def archive_status() -> dict[str, Any]:
    """Archive completeness by layer (tools, dependencies, every IPSW, every tool version)."""
    return kn.archive_status()


@mcp.tool(annotations=READ_ONLY)
def host_profiles() -> list[dict[str, Any]]:
    """Computers the jailbreak tooling can run on (toolbox/hosts/profiles), for jb_plan's host argument."""
    return kn.host_profiles()


# ---------------- ARKOS: what people see on a device (docs/ARKOS.md) ----------------
@mcp.tool(annotations=READ_ONLY)
def arkos_home() -> dict[str, Any]:
    """The ARKOS home board as data: day number, one headline per area (people, messages, site, stores, ask, day log)
    with the worst one flagged, how many SOS and NEEDS SOMEONE items are open, and the ARKOS settings. People see
    the same thing at /os/ on any device."""
    return backend.get("/v1/admin/os/home")


@mcp.tool(annotations=READ_ONLY)
def arkos_network() -> dict[str, Any]:
    """The ARKOS network screen as data: every device with role, user, battery, battery health, last heard and its
    alerts, plus how many were heard today. Same rows as /os/network."""
    return backend.get("/v1/admin/os/network")


@mcp.tool(annotations=READ_ONLY)
def arkos_log_read(day: str | None = None) -> dict[str, Any]:
    """The day log for one day (YYYY-MM-DD, default today): day number since day 1, tally groups for the month,
    the day's automatic facts, signed notes, and the days-since counters."""
    return backend.get("/v1/admin/os/log", day=day)


@mcp.tool(annotations=CHANGE)
def arkos_log_add(who: str, text: str) -> dict[str, Any]:
    """Add one signed line to today's day log (who: up to 24 characters, text: up to 280). Audited. Returns today's log."""
    return backend.post("/v1/admin/os/log", json={"who": who, "text": text})


@mcp.tool(annotations=CHANGE)
def arkos_settings(site_name: str | None = None, day_one: str | None = None,
                   counters: dict[str, str | None] | None = None, on_call: str | None = None, on_watch: str | None = None,
                   places: list[str] | None = None, grace_minutes: int | None = None, escalate_minutes: int | None = None,
                   stores_by_name: bool | None = None, library_dirs: list[str] | None = None,
                   model: dict[str, Any] | None = None, backup_dir: str | None = None,
                   backup_keep: int | None = None) -> dict[str, Any]:
    """Set ARKOS settings; only the fields given change. site_name; day_one (YYYY-MM-DD, day 1 of the day log, set
    once); counters (days-since, {"Rain": "2026-12-16"}, a null date removes one); on_call (who gets NEEDS SOMEONE
    items first); on_watch (shown on the people board); places (the sign-out list); grace_minutes (before someone
    late becomes overdue, default 15); escalate_minutes (before an untaken item goes to everyone, default 10);
    stores_by_name (false logs stock use without names); library_dirs (folders Ask indexes); model ({"url": base URL
    of a local OpenAI-compatible server, "name": model} lets Ask write a short answer from the passages; {} turns it
    off); backup_dir (a second place every backup is copied to, e.g. a removable drive); backup_keep. Audited."""
    body = {k: v for k, v in locals().items() if v is not None}
    return backend.post("/v1/admin/os/settings", json=body)


@mcp.tool(annotations=READ_ONLY)
def arkos_people() -> dict[str, Any]:
    """Everyone set up on the site (name, level admin/full/simple, family, has a PIN, last seen) and the people
    board: who is in, who is out, where they said they were going, due back, and who is overdue."""
    return backend.get("/v1/admin/os/people")


@mcp.tool(annotations=CHANGE)
def arkos_person_set(name: str, level: str | None = None, pin: str | None = None, family: bool | None = None,
                     active: bool | None = None) -> dict[str, Any]:
    """Add or change a person. level: admin (PIN of 6+ digits), full (PIN of 4+ digits) or simple (TALK, READ and SOS
    only; may have no PIN). pin: digits only; it is stored hashed and never returned. family: may read the FAMILY
    channel. active=false removes them from sign-in without deleting what they wrote. Adding the first person ends
    open mode: from then on writing needs a sign-in. Audited (never the PIN)."""
    body = {k: v for k, v in {"name": name, "level": level, "pin": pin, "family": family, "active": active}.items() if v is not None}
    return backend.post("/v1/admin/os/people", json=body)


@mcp.tool(annotations=CHANGE)
def arkos_trip(person: str, action: str, place: str = "", back_by: str = "", with_whom: str = "") -> dict[str, Any]:
    """Sign someone out or back in on the people board. action: leave (needs place and back_by as HH:MM local time),
    back, or later (one more hour). Returns the board. Audited."""
    return backend.post("/v1/admin/os/trip", json={"person": person, "action": action, "place": place,
                                                   "back_by": back_by, "with_whom": with_whom})


@mcp.tool(annotations=READ_ONLY)
def arkos_messages(channel: str = "ALL", limit: int = 50) -> dict[str, Any]:
    """Read a channel, oldest first: ALL, FAMILY, EMERGENCY, or a direct channel dm:<name>|<name> (names in
    alphabetical order). Messages live on the site server; this reads them as an admin can."""
    return backend.get("/v1/admin/os/messages", channel=channel, limit=limit)


@mcp.tool(annotations=CHANGE)
def arkos_message_send(channel: str, sender: str, text: str) -> dict[str, Any]:
    """Post a message to a channel as `sender` (up to 500 characters). Audited."""
    return backend.post("/v1/admin/os/messages", json={"channel": channel, "sender": sender, "text": text})


@mcp.tool(annotations=READ_ONLY)
def arkos_alerts() -> dict[str, Any]:
    """Everything open on the site, worst first, at three levels: sos (someone called for help), needs (NEEDS
    SOMEONE: an overdue person, a critical device alert, a sensor out of range) and note (low or expiring stock,
    upkeep due, a sensor not reporting, lesser device alerts). Each sos/needs item has a key, how long it has been
    open, who took it, and whether it has passed to everyone."""
    return backend.get("/v1/admin/os/alerts")


@mcp.tool(annotations=CHANGE)
def arkos_alert_ack(key: str, who: str, close: bool = False) -> dict[str, Any]:
    """Take an open sos or needs item for `who` (key from arkos_alerts), so everyone sees someone has it.
    close=true on an SOS also ends it and posts "All clear" to EMERGENCY. Audited."""
    return backend.post("/v1/admin/os/alerts", json={"key": key, "who": who, "close": close})


@mcp.tool(annotations=READ_ONLY)
def arkos_stores(category: str | None = None, shelf: str | None = None) -> dict[str, Any]:
    """The storehouse: per category the items, how many are low or expiring, which runs out first and in how many
    days, and how old the oldest count is; then every item (optionally one category or one shelf) with quantity on
    hand, par, shelf, expiry, days left and days since it was counted. days_left is null until there are 14 days of
    recorded use."""
    return backend.get("/v1/admin/os/stores", category=category, shelf=shelf)


@mcp.tool(annotations=CHANGE)
def arkos_stock_item_set(name: str = "", item_id: str | None = None, category: str | None = None, unit: str | None = None,
                         shelf: str | None = None, par: float | None = None, expires: str | None = None,
                         active: bool | None = None) -> dict[str, Any]:
    """Add or change a stock item (found by item_id, else by name). category: food, water, fuel, medical, parts,
    tools, seed or trade goods. par: the level below which it shows as low. expires: YYYY-MM-DD ("" clears it).
    active=false retires it. Quantities are never set here: record a count with arkos_stock_log. Audited."""
    body = {k: v for k, v in locals().items() if v is not None}
    return backend.post("/v1/admin/os/stores/item", json=body)


@mcp.tool(annotations=CHANGE)
def arkos_stock_log(item: str, kind: str, qty: float, who: str = "", confirm: bool = False) -> dict[str, Any]:
    """Record a stock event for an item (id or exact name). kind: use (taken), add (stocked) or count (the shelf holds
    exactly this now). Taking more than the shelf holds is refused with 409 unless confirm=true. Every event is its
    own row; the quantity on hand is derived, so nothing is overwritten. Returns the item's new status. Audited."""
    return backend.post("/v1/admin/os/stores/log", json={"item": item, "kind": kind, "qty": qty, "who": who, "confirm": confirm})


@mcp.tool(annotations=READ_ONLY)
def arkos_stock_history(item: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    """Who took, added or counted what, newest first; for one item (id or exact name) or everything."""
    return backend.get("/v1/admin/os/stores/history", item=item, limit=limit)


@mcp.tool(annotations=READ_ONLY)
def arkos_upkeep() -> list[dict[str, Any]]:
    """Upkeep jobs, most urgent first: how often, last done, due date, days until due, overdue or never done."""
    return backend.get("/v1/admin/os/upkeep")


@mcp.tool(annotations=CHANGE)
def arkos_upkeep_set(name: str, every_days: int | None = None, last_done: str | None = None, note: str | None = None,
                     active: bool | None = None, done_by: str | None = None) -> list[dict[str, Any]]:
    """Add or change an upkeep job (by name): every_days, last_done (YYYY-MM-DD), note, active. done_by=<name> marks
    it done today and writes an upkeep line into the event log. Returns the job list. Audited."""
    body = {k: v for k, v in locals().items() if v is not None}
    return backend.post("/v1/admin/os/upkeep", json=body)


@mcp.tool(annotations=READ_ONLY)
def arkos_events(limit: int = 100, kind: str | None = None, equipment: str | None = None) -> list[dict[str, Any]]:
    """The site's event and repair log, newest first; kind: event, repair or upkeep; equipment: exact name.
    Ask reads this log, so "has this happened before" has an answer."""
    return backend.get("/v1/admin/os/events", limit=limit, kind=kind, equipment=equipment)


@mcp.tool(annotations=CHANGE)
def arkos_event_add(title: str, kind: str = "event", text: str = "", equipment: str = "", who: str = "") -> dict[str, Any]:
    """Add a line to the event and repair log: kind event or repair, a short title, details, the equipment it
    concerns, who did it. Audited."""
    return backend.post("/v1/admin/os/events", json={"kind": kind, "title": title, "text": text, "equipment": equipment, "who": who})


@mcp.tool(annotations=READ_ONLY)
def arkos_sensors() -> list[dict[str, Any]]:
    """Every site sensor with its latest value, how old the reading is, its state (ok, low, high, stale, never),
    days left for a stock that runs down, and the last day of values."""
    return backend.get("/v1/admin/os/sensors")


@mcp.tool(annotations=CHANGE)
def arkos_sensor_set(key: str, name: str | None = None, area: str | None = None, unit: str | None = None,
                     low: float | None = None, high: float | None = None, stale_minutes: int | None = None,
                     depletes: bool | None = None, active: bool | None = None, new_token: bool = False) -> dict[str, Any]:
    """Add or change a sensor (key like water.tank or power.battery). area: power, water, temp or site. low/high:
    outside them it becomes a NEEDS SOMEONE item. stale_minutes: silence longer than this is noted. depletes=true
    for a stock that runs down (tank, propane) so days left is shown. A new sensor (or new_token=true) returns its
    token ONCE: the board sends POST /v1/reading {"key", "value"} with header X-Sensor-Token. Audited."""
    body = {k: v for k, v in locals().items() if v is not None}
    return backend.post("/v1/admin/os/sensors", json=body)


@mcp.tool(annotations=READ_ONLY)
def arkos_ask(q: str) -> dict[str, Any]:
    """Ask the site's library and its own log. Returns the matching passages with their sources (library documents,
    repairs, events, day-log notes), and, when a local model is configured and found the answer in those passages,
    a short answer citing them. answered_by says which; found=false means nothing matched. careful=true marks a
    medical or electrical topic where the source should be read before any summary."""
    return backend.get("/v1/admin/os/ask", q=q)


@mcp.tool(annotations=READ_ONLY)
def arkos_library_status() -> dict[str, Any]:
    """How many documents and passages the Ask index holds, which folders it reads, and whether full-text search is on."""
    return backend.get("/v1/admin/os/library")


@mcp.tool(annotations=CHANGE)
def arkos_library_index(full: bool = False) -> dict[str, Any]:
    """Index the library folders for Ask (text, Markdown and HTML files): only new and changed files, or everything
    with full=true. Returns counts and any folder that is missing. Audited."""
    return backend.post(f"/v1/admin/os/library/index?full={'true' if full else 'false'}")


@mcp.tool(annotations=CHANGE)
def backend_backup() -> dict[str, Any]:
    """Copy the records now: the database and settings into <data>/backups/ark-<time>/, checked for integrity, and
    on to backup_dir when one is set (copy_error says why if that drive is missing). Old copies beyond backup_keep
    are removed. Restoring is `jailbird restore <folder>` with the server stopped. Audited."""
    return backend.post("/v1/admin/backup")


@mcp.tool(annotations=READ_ONLY)
def backend_backups() -> list[dict[str, Any]]:
    """The backups on the server, newest first."""
    return backend.get("/v1/admin/backup")


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    mcp.run("stdio")


if __name__ == "__main__":
    main()
