"""device_syslog, device_files_*, device_profiles against stand-ins shaped like pymobiledevice3's services."""
import asyncio

import pytest

pytest.importorskip("pymobiledevice3")

from jailbird_server import mcp_server, usbdev  # noqa: E402
from test_phase5_usb import fake_usb  # noqa: E402,F401


class Svc:
    def __init__(self, ld):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


class FakeSyslog(Svc):
    async def watch(self):
        for i in range(10_000):
            yield f"Dec 21 SpringBoard[{i}] line {i}" if i % 2 else b"kernel: \xff bytes"
            await asyncio.sleep(0)


class FakeAfc(Svc):
    files = {"/DCIM/100APPLE/IMG_0001.JPG": b"\xff\xd8jpeg"}

    async def listdir(self, p):
        return ["100APPLE"] if p == "/DCIM" else ["IMG_0001.JPG"]

    async def stat(self, p):
        return {"st_ifmt": "S_IFDIR", "st_size": 0} if p.endswith("100APPLE") else {"st_ifmt": "S_IFREG", "st_size": 6}

    async def get_file_contents(self, p):
        return self.files[p]


class FakeMC(Svc):
    async def get_profile_list(self):
        return {"ProfileMetadata": {"com.corp.mdm": {"PayloadDisplayName": "Corp MDM", "PayloadOrganization": "Corp"}}}


@pytest.fixture
def svcs(monkeypatch, fake_usb):  # noqa: F811
    from pymobiledevice3.services import afc, mobile_config, syslog
    monkeypatch.setattr(syslog, "SyslogService", FakeSyslog)
    monkeypatch.setattr(afc, "AfcService", FakeAfc)
    monkeypatch.setattr(mobile_config, "MobileConfigService", FakeMC)


def test_syslog_bounded_and_filtered(svcs):
    out = mcp_server.device_syslog(seconds=1, match="springboard", max_lines=50)
    assert out["count"] == 50 and out["truncated"] and all("SpringBoard" in x for x in out["lines"])
    raw = usbdev.run(usbdev.syslog(None, 1, 3))
    assert raw["lines"][0] == "kernel: \ufffd bytes"


def test_files_and_profiles(svcs, tmp_path):
    ls = mcp_server.device_files_list("/DCIM")
    assert ls["entries"] == [{"name": "100APPLE", "type": "dir", "bytes": 0}]
    got = mcp_server.device_files_pull("DCIM/100APPLE/IMG_0001.JPG", str(tmp_path / "a.jpg"))
    assert got["bytes"] == 6 and (tmp_path / "a.jpg").read_bytes().startswith(b"\xff\xd8")
    with pytest.raises(Exception):
        mcp_server.device_files_list("/../../private")
    assert mcp_server.device_profiles()["profiles"][0]["name"] == "Corp MDM"


class FakeIP(Svc):
    done = []

    async def install_from_local(self, path):
        FakeIP.done.append(("install", path))

    async def uninstall(self, bid):
        FakeIP.done.append(("remove", bid))


def test_apps_install_remove(fake_usb, monkeypatch, tmp_path):  # noqa: F811
    from pymobiledevice3.services import installation_proxy
    monkeypatch.setattr(installation_proxy, "InstallationProxyService", FakeIP)
    ipa = tmp_path / "Odyssey.ipa"
    ipa.write_bytes(b"PK\x03\x04ipa")
    out = mcp_server.device_app_install(str(ipa))
    assert out["sha256"] and FakeIP.done[-1] == ("install", str(ipa))
    with pytest.raises(Exception):
        mcp_server.device_app_install(str(tmp_path / "x.txt"))
    assert mcp_server.device_app_remove("org.coolstar.odyssey")["dry_run"]
    assert mcp_server.device_app_remove("org.coolstar.odyssey", confirm=True)["removed"] == "org.coolstar.odyssey"
    with pytest.raises(Exception):
        mcp_server.device_app_remove("a;b", confirm=True)


def test_usb_tunnel(monkeypatch):
    """A stand-in forwarder with the real one's shape: start() listens and serves until stop()."""
    import socket
    from pymobiledevice3 import tcp_forwarder

    class Fwd:
        def __init__(self, serial, dst, src, listening_event=None, usbmux_connection_type=None):
            self.src, self.ev, self.stopped = src, listening_event, asyncio.Event()

        async def start(self, address="127.0.0.1"):
            async def h(r, w):
                w.write(b"SSH-2.0-OpenSSH_fake\r\n"); await w.drain(); w.close()
            srv = await asyncio.start_server(h, address, self.src)
            self.ev.set()
            await self.stopped.wait()
            srv.close()

        def stop(self):
            self.stopped.set()
    monkeypatch.setattr(tcp_forwarder, "UsbmuxTcpForwarder", Fwd)
    from test_phase3 import _free_port
    port = _free_port()
    out = mcp_server.device_usb_tunnel("start", "UDID1", 22, port)
    assert out["ssh"] == f"ssh -p {port} root@127.0.0.1"
    assert mcp_server.device_usb_tunnel("start", "UDID1", 22, port)["already_running"]
    with socket.create_connection(("127.0.0.1", port), 3) as sk:
        assert sk.recv(64).startswith(b"SSH-2.0")
    assert mcp_server.device_usb_tunnel("list")[0]["local_port"] == port
    assert mcp_server.device_usb_tunnel("stop", local_port=port)["stopped"]
    assert mcp_server.device_usb_tunnel("list") == []


def test_backup_job(fake_usb, monkeypatch, tmp_path):  # noqa: F811
    import time
    from pymobiledevice3.services import mobilebackup2

    class MB(Svc):
        async def backup(self, full=True, backup_directory=".", progress_callback=None):
            for p in (10, 55, 100):
                progress_callback(p)
            (tmp_path / "bk" / "Manifest.db").write_bytes(b"x")
    monkeypatch.setattr(mobilebackup2, "Mobilebackup2Service", MB)
    job = mcp_server.device_backup("start", str(tmp_path / "bk"))
    for _ in range(100):
        j = [x for x in mcp_server.device_backup("list") if x["id"] == job["id"]][0]
        if j["state"] != "running":
            break
        time.sleep(0.02)
    assert j["state"] == "done" and j["percent"] == 100.0 and (tmp_path / "bk" / "Manifest.db").exists()
    with pytest.raises(RuntimeError):
        mcp_server.device_backup("start")
