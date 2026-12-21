"""Packages, jailbreak verification, processes, audit query and the kill switch.

Command builders and parsers are tested on the real output formats of dpkg-query, apt-get -s, apt-cache and ps;
the API path runs against an in-process SSH server (the same stand-in as test_phase5_ssh) that answers like a
rootless Procursus device."""
import asyncio
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from jailbird_server import control, devicectl as dc, remote
from jailbird_server.app import create_app
from jailbird_server.db import session
from jailbird_server.models import Device, utcnow
from test_phase3 import _free_port
from test_phase5_ssh import FakeDevice, token  # noqa: F401

LAN = ("192.168.1.30", 40000)


# --- builders and parsers --------------------------------------------------------------------------------------
def test_prefix_and_path_follow_scheme():
    assert dc.prefix("iphoneos-arm64") == "/var/jb"
    assert dc.prefix("iphoneos-arm") == "" and dc.prefix("iphoneos-arm64e") == ""
    assert dc.env("iphoneos-arm64").startswith("PATH=/var/jb/usr/local/sbin:")
    assert "/var/jb" not in dc.env("iphoneos-arm")


def test_pkg_command_validation_and_quoting():
    assert "apt-get -y -s install com.arkproject.agent" in dc.pkg_command(
        "install", "iphoneos-arm", ["com.arkproject.agent"], dry_run=True)
    assert "apt-get -y upgrade" in dc.pkg_command("upgrade", "iphoneos-arm64")
    assert "--only-upgrade openssh" in dc.pkg_command("upgrade", "iphoneos-arm64", ["openssh"])
    assert "/var/jb/etc/apt/sources.list.d/*.sources" in dc.pkg_command("sources", "iphoneos-arm64")
    assert dc.pkg_command("update", "iphoneos-arm", dry_run=True).endswith("echo 'would run: apt-get update'")
    for bad in (["x; rm -rf /"], ["$(id)"], ["Foo"], []):
        with pytest.raises(dc.DeviceCtlError):
            dc.pkg_command("remove", "iphoneos-arm", bad)
    with pytest.raises(dc.DeviceCtlError):
        dc.pkg_command("search", "iphoneos-arm", query="a'b")
    with pytest.raises(dc.DeviceCtlError):
        dc.pkg_command("purge", "iphoneos-arm")
    # every argument that reaches the shell parses back to itself
    cmd = dc.pkg_command("show", "iphoneos-arm", ["libc++1=1:1.0-1", "a.b+c"])
    assert "libc++1=1:1.0-1" in cmd


def test_parsers():
    lst = "openssh\t9.7p1\tiphoneos-arm64\tinstall ok installed\nold\t1\tiphoneos-arm64\tdeinstall ok config-files\n" \
          "gone\t\t\tunknown ok not-installed\n"
    assert dc.parse_list(lst) == [{"package": "openssh", "version": "9.7p1", "arch": "iphoneos-arm64"}]
    sim = ("Reading package lists...\nInst libssl3 (3.2.1 Procursus:1900/main [iphoneos-arm64])\n"
           "Inst openssh [9.6p1] (9.7p1 Procursus:1900/main [iphoneos-arm64])\nRemv oldtweak [1.0]\n"
           "Conf libssl3 (3.2.1 Procursus:1900/main [iphoneos-arm64])\n")
    plan = dc.parse_simulation(sim)
    assert plan["install"] == [{"package": "libssl3", "from": None, "to": "3.2.1"}]
    assert plan["upgrade"] == [{"package": "openssh", "from": "9.6p1", "to": "9.7p1"}]
    assert plan["remove"] == [{"package": "oldtweak", "version": "1.0"}]
    assert dc.parse_search("zebra - The Zebra package manager\n") == [
        {"package": "zebra", "description": "The Zebra package manager"}]
    ps = "  PID USER     %CPU %MEM COMM\n    1 root      0.0  0.1 /sbin/launchd\n  412 mobile    3.2  4.0 /System/Library/CoreServices/SpringBoard.app/SpringBoard\n"
    rows = dc.parse_ps(ps)
    assert rows[1]["pid"] == 412 and rows[1]["command"].endswith("SpringBoard")


ROOTLESS = ("uid=0\nkernel=23.5.0\nmachine=iPhone14,2\nmarker=/var/jb/.procursus_strapped\n"
            "marker=/var/jb/.installed_dopamine\napp=Sileo\nvarjb=1\ndpkg=/var/jb/usr/bin/dpkg\n"
            "apt=/var/jb/usr/bin/apt-get\ndpkg_arch=iphoneos-arm64\nark=1.2.0\n")


def test_parse_verify():
    v = dc.parse_verify(ROOTLESS)
    assert v["jailbroken"] and v["root"] and v["package_scheme"] == "iphoneos-arm64"
    assert {m["path"] for m in v["markers"]} == {"/var/jb/.procursus_strapped", "/var/jb/.installed_dopamine"}
    assert v["package_managers"] == ["Sileo"] and v["ark_agent"] == "1.2.0"
    hide = dc.parse_verify("uid=0\njbroot=/var/containers/Bundle/Application/.jbroot-ABC\ndpkg=/usr/bin/dpkg\n"
                           "dpkg_arch=iphoneos-arm64e\n")
    assert hide["jailbroken"] and hide["package_scheme"] == "iphoneos-arm64e"
    stock = dc.parse_verify("uid=501\nkernel=23.5.0\n")
    assert not stock["jailbroken"] and stock["package_scheme"] is None and not stock["root"]


@pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX sh")
def test_verify_script_is_valid_sh_and_safe_on_stock_systems():
    out = subprocess.run(["sh", "-n", "-c", dc.verify_command()], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    out = subprocess.run(["sh", "-c", dc.verify_command()], capture_output=True, text=True)
    assert out.returncode == 0 and "uid=" in out.stdout


def test_proc_command():
    assert "launchctl stop com.arkproject.agent" in dc.proc_command("restart", "com.arkproject.agent")
    assert "killall SpringBoard" in dc.proc_command("kill", "SpringBoard")
    for bad in ("Spring Board", "x;y", None):
        with pytest.raises(dc.DeviceCtlError):
            dc.proc_command("kill", bad)


# --- through the API and SSH -------------------------------------------------------------------------------------
class ProcursusDevice(FakeDevice):
    """Answers like a rootless Procursus device for the commands devicectl sends."""
    async def _handle(self, process):
        cmd = process.command or ""
        self.commands.append(cmd)
        if "marker=" in cmd:
            process.stdout.write(ROOTLESS)
        elif "dpkg-query -W" in cmd:
            process.stdout.write("openssh\t9.7p1\tiphoneos-arm64\tinstall ok installed\n"
                                 "com.arkproject.agent\t1.2.0\tiphoneos-arm64\tinstall ok installed\n")
        elif "apt-get -y -s install" in cmd:
            process.stdout.write("Inst libcurl4 (8.5.0 ARK:ark/main [iphoneos-arm64])\n"
                                 "Inst com.arkproject.theme (1.0 ARK:ark/main [iphoneos-arm64])\n")
        elif "apt-get -y install" in cmd:
            process.stdout.write("Setting up com.arkproject.theme (1.0) ...\n")
        elif "ps -axo" in cmd:
            process.stdout.write("  PID USER %CPU %MEM COMM\n  77 mobile 1.0 2.0 SpringBoard\n")
        elif "killall" in cmd:
            pass
        elif "ark-home.list" in cmd:
            process.stdout.write("deb http://192.168.1.10:8080/repo/ ./\n")
        elif "ark safemode" in cmd:
            process.stdout.write("safe mode\n")
        else:
            process.exit(127)
            return
        process.exit(0)


@pytest.fixture
def lab(settings, token):  # noqa: F811
    c = TestClient(create_app(settings, "https"), client=LAN)
    _, pub = remote.keypair(settings)
    dev = ProcursusDevice(pub, _free_port()).start()
    with session(settings) as s:
        d = Device(name="rl", extra={"ssh_host": "127.0.0.1", "ssh_port": dev.port}, last_seen=utcnow())
        s.add(d)
        s.commit()
        did = d.id
    yield c, {"Authorization": f"Bearer {token}"}, did, dev
    dev.stop()


def test_verify_sets_scheme_then_pkg_flow(settings, lab):
    c, h, did, dev = lab
    v = c.get(f"/v1/admin/devices/{did}/jb/verify", headers=h).json()
    assert v["jailbroken"] and v["scheme_updated_from"] is None and v["package_scheme"] == "iphoneos-arm64"

    lst = c.get(f"/v1/admin/devices/{did}/pkg", headers=h, params={"action": "list"}).json()
    assert lst["count"] == 2 and dev.commands[-1].startswith("PATH=/var/jb/")

    plan = c.post(f"/v1/admin/devices/{did}/pkg", headers=h,
                  json={"action": "install", "packages": ["com.arkproject.theme"], "dry_run": True}).json()
    assert [p["package"] for p in plan["plan"]["install"]] == ["libcurl4", "com.arkproject.theme"]
    done = c.post(f"/v1/admin/devices/{did}/pkg", headers=h,
                  json={"action": "install", "packages": ["com.arkproject.theme"]}).json()
    assert done["ok"] and "Setting up" in done["output"]

    bad = c.post(f"/v1/admin/devices/{did}/pkg", headers=h, json={"action": "remove", "packages": ["a;reboot"]})
    assert bad.status_code == 400

    ps = c.get(f"/v1/admin/devices/{did}/proc", headers=h).json()
    assert c.get(f"/v1/admin/devices/{did}/pkg", headers=h, params={"action": "install"}).status_code == 400
    assert ps["processes"][0]["command"] == "SpringBoard"

    log = c.get("/v1/admin/audit", headers=h, params={"action": "pkg.", "target": "rl"}).json()
    assert [e["action"] for e in log] == ["pkg.install", "pkg.install", "pkg.list"]
    assert log[1]["detail"]["dry_run"] is True
    assert c.get("/v1/admin/audit", headers=h, params={"action": "jb.verify"}).json()[0]["target"] == did


def test_kill_switch(settings, lab):
    c, h, did, dev = lab
    n = len(dev.commands)
    st = c.post("/v1/admin/control/stop", headers=h, json={"reason": "testing"}).json()
    assert st["stopped"] and st["reason"] == "testing" and control.stopped(settings)
    r = c.post(f"/v1/admin/devices/{did}/pkg", headers=h, json={"action": "install", "packages": ["x"]})
    assert r.status_code == 423 and len(dev.commands) == n           # nothing reached the device
    assert c.get(f"/v1/admin/devices/{did}/pkg", headers=h, params={"action": "list"}).status_code == 200
    assert c.post(f"/v1/admin/devices/{did}/ssh", headers=h, json={"command": "echo hi"}).status_code == 423
    assert c.get("/v1/admin/devices", headers=h).status_code == 200    # reads keep working
    assert c.get("/v1/admin/control", headers=h).json()["stopped"]
    assert c.post("/v1/admin/control/resume", headers=h).json()["stopped"] is False
    assert c.post(f"/v1/admin/devices/{did}/pkg", headers=h, json={"action": "install", "packages": ["x"],
                                                                     "dry_run": True}).status_code == 200
    actions = [e["action"] for e in c.get("/v1/admin/audit", headers=h, params={"action": "control."}).json()]
    assert actions == ["control.resume", "control.stop"]


def test_mcp_surface():
    from jailbird_server import mcp_server
    tools = {t.name: t for t in asyncio.run(mcp_server.mcp.list_tools())}
    for name in ("jb_verify", "pkg_query", "proc_list", "audit_query", "control_status"):
        assert tools[name].annotations.read_only_hint, name
    for name in ("pkg_change", "proc_control", "control_stop_all"):
        assert not tools[name].annotations.read_only_hint, name
    assert not any("resume" in n for n in tools)          # only the owner resumes
    with pytest.raises(ValueError):
        mcp_server.pkg_query("x", action="install")
    with pytest.raises(ValueError):
        mcp_server.pkg_change("x", action="list")


def test_agent_commands(settings, lab):
    c, h, did, dev = lab
    r = c.post(f"/v1/admin/devices/{did}/agent", headers=h, json={"command": "safemode"}).json()
    assert r["exit_status"] == 0 and r["output"] == "safe mode\n" and dev.commands[-1].endswith("ark safemode 2>&1")
    assert c.post(f"/v1/admin/devices/{did}/agent", headers=h, json={"command": "rm -rf"}).status_code == 422
    assert c.get("/v1/admin/audit", headers=h, params={"action": "agent."}).json()[0]["action"] == "agent.safemode"


@pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX sh")
def test_source_command():
    add = dc.source_command("add", "iphoneos-arm64", "home", "https://192.168.1.10:8443/repo")
    assert "/var/jb/etc/apt/sources.list.d/ark-home.list" in add and "'deb https://192.168.1.10:8443/repo/ ./'" in add
    out = subprocess.run(["sh", "-n", "-c", add], capture_output=True)
    assert out.returncode == 0
    assert "rm -f /etc/apt/sources.list.d/ark-home.list" in dc.source_command("remove", "iphoneos-arm", "home")
    for bad in (("add", "Home", "https://x"), ("add", "h", "ftp://x"), ("add", "h", "https://x/$(id)"), ("drop", "h", None)):
        with pytest.raises(dc.DeviceCtlError):
            dc.source_command(bad[0], "iphoneos-arm", bad[1], bad[2])


def test_sources_api(settings, lab):
    c, h, did, dev = lab
    with session(settings) as s:
        d = s.get(Device, did); d.package_scheme = "iphoneos-arm"; s.add(d); s.commit()
    r = c.post(f"/v1/admin/devices/{did}/sources", headers=h, json={"action": "add", "name": "home",
               "url": "http://192.168.1.10:8080/repo/", "update": False})
    assert r.status_code == 200 and "ark-home.list" in dev.commands[-1]
    assert c.post(f"/v1/admin/devices/{did}/sources", headers=h, json={"action": "add", "name": "home",
                  "url": "javascript:x"}).status_code == 400
