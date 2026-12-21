"""Commands the backend runs on a paired device over SSH: packages (apt/dpkg), jailbreak verification, processes.

Everything here builds a POSIX-sh command line and parses its output, so it works the same on every era: Telesphoreo
apt on iOS 2-9, Procursus apt on rootful and rootless iOS 11+, roothide (jbroot paths look rootful to the shell).
Paths come from the package scheme the device reported (CLAUDE.md: never guessed), and every name that reaches the
shell is validated first; nothing is interpolated unquoted.
"""
from __future__ import annotations

import re
import shlex
from typing import Any

PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+.\-]{0,127}(=[A-Za-z0-9.+~:\-]{1,64})?$")
SEARCH_RE = re.compile(r"^[A-Za-z0-9 .+\-_]{1,64}$")
PROC_RE = re.compile(r"^[A-Za-z0-9._\-]{1,128}$")


class DeviceCtlError(ValueError):
    pass


def prefix(scheme: str | None) -> str:
    """Install prefix by package scheme: rootless lives under /var/jb, rootful and roothide (jbroot) at /."""
    return "/var/jb" if scheme == "iphoneos-arm64" else ""


def env(scheme: str | None) -> str:
    p = prefix(scheme)
    dirs = [f"{p}{d}" for d in ("/usr/local/sbin", "/usr/local/bin", "/usr/sbin", "/usr/bin", "/sbin", "/bin")] if p else []
    path = ":".join(dirs + ["/usr/local/sbin", "/usr/local/bin", "/usr/sbin", "/usr/bin", "/sbin", "/bin"])
    return f"PATH={path}; export PATH; DEBIAN_FRONTEND=noninteractive; export DEBIAN_FRONTEND; "


def _pkgs(packages: list[str] | None, need: bool) -> list[str]:
    packages = [p.strip() for p in (packages or []) if p.strip()]
    if need and not packages:
        raise DeviceCtlError("name at least one package")
    bad = [p for p in packages if not PKG_RE.match(p)]
    if bad:
        raise DeviceCtlError(f"not a package name: {', '.join(bad)}")
    return packages


PKG_ACTIONS = ("list", "search", "show", "sources", "update", "install", "remove", "upgrade")
CHANGING = {"update", "install", "remove", "upgrade"}


def pkg_command(action: str, scheme: str | None, packages: list[str] | None = None, query: str | None = None,
                dry_run: bool = False) -> str:
    p = prefix(scheme)
    sim = " -s" if dry_run else ""
    if action == "list":
        cmd = "dpkg-query -W -f='${Package}\\t${Version}\\t${Architecture}\\t${Status}\\n'"
    elif action == "search":
        if not query or not SEARCH_RE.match(query):
            raise DeviceCtlError("search needs a query of letters, digits, spaces and .+-_")
        cmd = f"apt-cache search {shlex.quote(query)}"
    elif action == "show":
        cmd = "apt-cache show " + " ".join(shlex.quote(x) for x in _pkgs(packages, True))
    elif action == "sources":
        cmd = (f"for f in {p}/etc/apt/sources.list {p}/etc/apt/sources.list.d/*.list "
               f"{p}/etc/apt/sources.list.d/*.sources; do [ -f \"$f\" ] && echo \"### $f\" && cat \"$f\"; done; true")
    elif action == "update":
        if dry_run:
            return env(scheme) + "echo 'would run: apt-get update'"
        cmd = "apt-get update"
    elif action == "install":
        cmd = f"apt-get -y{sim} install " + " ".join(shlex.quote(x) for x in _pkgs(packages, True))
    elif action == "remove":
        cmd = f"apt-get -y{sim} remove " + " ".join(shlex.quote(x) for x in _pkgs(packages, True))
    elif action == "upgrade":
        pk = _pkgs(packages, False)
        cmd = (f"apt-get -y{sim} install --only-upgrade " + " ".join(shlex.quote(x) for x in pk)) if pk \
            else f"apt-get -y{sim} upgrade"
    else:
        raise DeviceCtlError(f"unknown action {action!r}; one of {', '.join(PKG_ACTIONS)}")
    return env(scheme) + cmd + " 2>&1"


def parse_list(out: str) -> list[dict[str, str]]:
    rows = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 4 and parts[3].endswith("installed") and "not-installed" not in parts[3]:
            rows.append({"package": parts[0], "version": parts[1], "arch": parts[2]})
    return rows


SIM_RE = re.compile(r"^(Inst|Remv|Conf|Purg) (\S+)(?: \[([^\]]+)\])?(?: \(([^ )]+))?")


def parse_simulation(out: str) -> dict[str, list[dict[str, Any]]]:
    plan: dict[str, list[dict[str, Any]]] = {"install": [], "remove": [], "upgrade": []}
    for line in out.splitlines():
        m = SIM_RE.match(line.strip())
        if not m or m.group(1) == "Conf":
            continue
        verb, name, old, new = m.groups()
        if verb == "Inst":
            (plan["upgrade"] if old else plan["install"]).append({"package": name, "from": old, "to": new})
        else:
            plan["remove"].append({"package": name, "version": old})
    return plan


def parse_search(out: str) -> list[dict[str, str]]:
    rows = []
    for line in out.splitlines():
        if " - " in line:
            name, desc = line.split(" - ", 1)
            rows.append({"package": name.strip(), "description": desc.strip()})
    return rows


# --- jailbreak verification -------------------------------------------------------------------------------------
# Markers by bootstrap, from each jailbreak's own layout (toolbox/devplatform sources: Procursus, Dopamine,
# palera1n, roothide, Elucubratus/Telesphoreo).
MARKERS = {
    "/.bootstrapped": "Elucubratus/Chimera/Odyssey-era bootstrap",
    "/.procursus_strapped": "Procursus rootful",
    "/var/jb/.procursus_strapped": "Procursus rootless",
    "/var/jb/.installed_dopamine": "Dopamine",
    "/var/jb/.installed_palera1n": "palera1n rootless",
    "/.installed_palera1n": "palera1n rootful",
    "/.installed_unc0ver": "unc0ver",
    "/.cydia_no_stash": "Cydia (stashing disabled)",
}
APPS = {
    "Cydia": ["/Applications/Cydia.app"],
    "Sileo": ["/Applications/Sileo.app", "/var/jb/Applications/Sileo.app"],
    "Zebra": ["/Applications/Zebra.app", "/var/jb/Applications/Zebra.app"],
    "Installer": ["/Applications/Installer.app"],
}


def verify_command() -> str:
    lines = ['PATH=/var/jb/usr/bin:/var/jb/bin:/usr/bin:/bin:/usr/sbin:/sbin; export PATH',
             'echo "uid=$(id -u 2>/dev/null)"', 'echo "kernel=$(uname -r 2>/dev/null)"',
             'echo "machine=$(uname -m 2>/dev/null)"']
    for path in MARKERS:
        lines.append(f'[ -e {shlex.quote(path)} ] && echo "marker={path}"')
    for app, paths in APPS.items():
        for path in paths:
            lines.append(f'[ -d {shlex.quote(path)} ] && echo "app={app}"')
    lines += ['[ -d /var/jb ] && echo "varjb=1"',
              'for d in /var/containers/Bundle/Application/.jbroot-*; do [ -d "$d" ] && echo "jbroot=$d"; done',
              'command -v dpkg >/dev/null 2>&1 && echo "dpkg=$(command -v dpkg)"',
              'command -v apt-get >/dev/null 2>&1 && echo "apt=$(command -v apt-get)"',
              'command -v dpkg >/dev/null 2>&1 && echo "dpkg_arch=$(dpkg --print-architecture 2>/dev/null)"',
              'command -v ark >/dev/null 2>&1 && echo "ark=$(ark info 2>/dev/null | sed -n s/^version=//p)"',
              'true']
    return "\n".join(lines)


def parse_verify(out: str) -> dict[str, Any]:
    kv: dict[str, list[str]] = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv.setdefault(k.strip(), []).append(v.strip())
    one = lambda k: (kv.get(k) or [None])[0]  # noqa: E731
    markers = [{"path": m, "means": MARKERS.get(m, "")} for m in kv.get("marker", [])]
    apps = sorted(set(kv.get("app", [])))
    arch = one("dpkg_arch")
    if kv.get("jbroot"):
        scheme = "iphoneos-arm64e"
    elif arch in ("iphoneos-arm", "iphoneos-arm64", "iphoneos-arm64e"):
        scheme = arch
    else:
        scheme = None
    has_dpkg = bool(one("dpkg"))
    jailbroken = has_dpkg and bool(markers or apps or kv.get("jbroot") or one("varjb"))
    return {
        "jailbroken": jailbroken,
        "root": one("uid") == "0",
        "package_scheme": scheme,
        "dpkg": one("dpkg"), "apt": one("apt"),
        "markers": markers, "package_managers": apps,
        "jbroot": (kv.get("jbroot") or [None])[0],
        "kernel": one("kernel"), "machine": one("machine"),
        "ark_agent": one("ark") or None,
    }


# --- processes -------------------------------------------------------------------------------------------------
def proc_command(action: str, name: str | None = None) -> str:
    base = "PATH=/var/jb/usr/bin:/var/jb/bin:/usr/bin:/bin:/usr/sbin:/sbin:/var/jb/usr/sbin; export PATH; "
    if action == "list":
        return base + "ps -axo pid,user,%cpu,%mem,comm 2>/dev/null || ps aux"
    if action == "daemons":
        return base + "launchctl list 2>&1"
    if not name or not PROC_RE.match(name):
        raise DeviceCtlError("name a process or launchd label (letters, digits, . _ -)")
    q = shlex.quote(name)
    if action == "kill":
        return base + f"killall {q} 2>&1"
    if action == "restart":            # a launchd job by label: stop it and launchd's KeepAlive (or start) brings it back
        return base + f"launchctl stop {q} 2>&1; sleep 1; launchctl start {q} 2>&1; launchctl list {q} >/dev/null 2>&1 && echo running"
    raise DeviceCtlError("action is one of list, daemons, kill, restart")


def parse_ps(out: str) -> list[dict[str, Any]]:
    rows = []
    lines = out.splitlines()
    for line in lines[1:]:
        parts = line.split(None, 4)
        if len(parts) == 5 and parts[0].isdigit():
            rows.append({"pid": int(parts[0]), "user": parts[1], "cpu": parts[2], "mem": parts[3], "command": parts[4]})
    return rows


# --- sources (repos) -------------------------------------------------------------------------------------------
URL_RE = re.compile(r"^https?://[A-Za-z0-9.\-]+(:\d{1,5})?(/[A-Za-z0-9._~\-/]*)?$")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")


def source_command(action: str, scheme: str | None, name: str, url: str | None = None) -> str:
    """Add or remove an apt source in a file the backend owns (sources.list.d/ark-<name>.list), never touching
    the package managers' own lists. Flat repos (like the ARK repo) are written `deb <url> ./`."""
    if not NAME_RE.match(name or ""):
        raise DeviceCtlError("source name: lowercase letters, digits and -")
    path = f"{prefix(scheme)}/etc/apt/sources.list.d/ark-{name}.list"
    if action == "add":
        if not url or not URL_RE.match(url):
            raise DeviceCtlError("source url must be http(s)://host[:port]/path")
        line = f"deb {url.rstrip('/')}/ ./"
        return (env(scheme) + f"mkdir -p {shlex.quote(path.rsplit('/', 1)[0])} && "
                f"printf '%s\\n' {shlex.quote(line)} > {shlex.quote(path)} && cat {shlex.quote(path)}")
    if action == "remove":
        return env(scheme) + f"rm -f {shlex.quote(path)} && echo removed {shlex.quote(path)}"
    raise DeviceCtlError("action is add or remove")
