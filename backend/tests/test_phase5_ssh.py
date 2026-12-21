"""Phase 5 groundwork: ssh.run. An in-process asyncssh server stands in for a device's OpenSSH: the backend key
from the sealed enrollment payload authorizes it, the host key is pinned on first use and a changed one refused,
every call is audited, and the MCP tool is marked destructive."""
import asyncio
import os
import shutil
import subprocess
import threading
import time

import asyncssh
import pytest
from fastapi.testclient import TestClient

from jailbird_server import pairing, remote, security
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.db import session
from jailbird_server.models import CheckIn
from jailbird_server.tls import ensure_certs
from test_phase3 import AGENT, _free_port, enroll, pair


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    return _new_token(settings, "test")


class FakeDevice:
    """OpenSSH stand-in: accepts only the keys in `authorized`, runs 'echo ...' / 'id -u' / 'exit N'."""
    def __init__(self, authorized: str, port: int):
        self.authorized, self.port = authorized, port
        self.host_key = asyncssh.generate_private_key("ssh-ed25519")
        self.loop = asyncio.new_event_loop()
        self.ready = threading.Event()
        self.commands: list[str] = []

    async def _handle(self, process):
        cmd = process.command or ""
        self.commands.append(cmd)
        if cmd.startswith("echo "):
            process.stdout.write(cmd[5:] + "\n")
            process.exit(0)
        elif cmd == "id -u":
            process.stdout.write("0\n")
            process.exit(0)
        elif cmd.startswith("exit "):
            process.stderr.write("bye\n")
            process.exit(int(cmd[5:]))
        elif cmd == "sleep":
            await asyncio.sleep(10)
            process.exit(0)
        else:
            process.exit(127)

    def start(self):
        def run():
            asyncio.set_event_loop(self.loop)
            self.server = self.loop.run_until_complete(asyncssh.create_server(
                asyncssh.SSHServer, "127.0.0.1", self.port, server_host_keys=[self.host_key],
                authorized_client_keys=asyncssh.import_authorized_keys(self.authorized),
                process_factory=self._handle, sftp_factory=True))
            self.ready.set()
            self.loop.run_forever()
        threading.Thread(target=run, daemon=True).start()
        assert self.ready.wait(10)
        return self

    def stop(self):
        self.loop.call_soon_threadsafe(self.server.close)
        self.loop.call_soon_threadsafe(self.loop.stop)


def test_enroll_delivers_backend_key(settings, token):
    c = TestClient(create_app(settings, "https"), client=("192.168.1.9", 1))
    p = pair(c, token)
    out = pairing.open_sealed(p["code"], "ab" * 16, enroll(c, p["code"], "ab" * 16).json())
    assert out["SSH_PUBKEY"].startswith("ssh-ed25519 ") and out["SSH_PUBKEY"].endswith(" ark-project")
    assert out["SSH_PUBKEY"] == remote.keypair(settings)[1]
    assert "PRIVATE" not in str(out)


def test_ssh_run_pin_and_audit(settings, token):
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    h = {"Authorization": f"Bearer {token}"}
    p = pair(c, token, name="dev")
    out = pairing.open_sealed(p["code"], "ab" * 16, enroll(c, p["code"], "ab" * 16).json())
    dev = out["DEVICE_ID"]
    assert c.post(f"/v1/admin/devices/{dev}/ssh", json={"command": "id -u"}, headers=h).status_code == 409  # no address
    with session(settings) as s:          # as if it had checked in from the LAN
        s.add(CheckIn(device_id=dev, transport="https", remote_addr="127.0.0.1"))
        s.commit()
    port = _free_port()
    c.post(f"/v1/admin/devices/{dev}/ssh/settings", json={"ssh_port": port}, headers=h)
    fake = FakeDevice(out["SSH_PUBKEY"], port).start()
    try:
        dry = c.post(f"/v1/admin/devices/{dev}/ssh", json={"command": "id -u", "dry_run": True}, headers=h).json()
        assert dry["dry_run"] and dry["host"] == "127.0.0.1" and not fake.commands
        r = c.post(f"/v1/admin/devices/{dev}/ssh", json={"command": "echo hello ark"}, headers=h).json()
        assert r["exit_status"] == 0 and r["stdout"] == "hello ark\n" and r["user"] == "root"
        pinned = c.get(f"/v1/admin/devices/{dev}", headers=h).json()["extra"]["ssh_hostkey"]
        assert pinned == r["host_key"] and pinned.startswith("SHA256:")
        r = c.post(f"/v1/admin/devices/{dev}/ssh", json={"command": "exit 3"}, headers=h).json()
        assert r["exit_status"] == 3 and r["stderr"] == "bye\n"
        t = c.post(f"/v1/admin/devices/{dev}/ssh", json={"command": "sleep", "timeout": 1}, headers=h)
        assert t.status_code == 502 and "timed out" in t.json()["detail"]
    finally:
        fake.stop()
    # same address, different host key: refused until the pin is cleared
    imposter = FakeDevice(out["SSH_PUBKEY"], port).start()
    try:
        bad = c.post(f"/v1/admin/devices/{dev}/ssh", json={"command": "echo x"}, headers=h)
        assert bad.status_code == 502 and "host key changed" in bad.json()["detail"] and not imposter.commands
        c.post(f"/v1/admin/devices/{dev}/ssh/settings", json={"forget_hostkey": True}, headers=h)
        assert c.post(f"/v1/admin/devices/{dev}/ssh", json={"command": "echo ok"}, headers=h).json()["stdout"] == "ok\n"
    finally:
        imposter.stop()
    # a key that isn't the backend's is not accepted by the device
    stranger = FakeDevice(asyncssh.generate_private_key("ssh-ed25519").export_public_key().decode(), _free_port()).start()
    try:
        c.post(f"/v1/admin/devices/{dev}/ssh/settings", json={"ssh_port": stranger.port, "forget_hostkey": True}, headers=h)
        r = c.post(f"/v1/admin/devices/{dev}/ssh", json={"command": "echo x"}, headers=h)
        assert r.status_code == 502 and not stranger.commands
    finally:
        stranger.stop()
    runs = [e for e in c.get("/v1/admin/audit", headers=h).json() if e["action"] == "ssh.run"]
    assert len(runs) >= 5 and any(e["detail"].get("exit_status") == 3 for e in runs)
    assert any("error" in e["detail"] for e in runs)


def test_mcp_ssh_tools_marked(settings, token):
    from jailbird_server import mcp_server as m
    tools = {t.name: t for t in asyncio.run(m.mcp.list_tools())}
    assert tools["ssh_run"].annotations.destructive_hint and not tools["ssh_run"].annotations.read_only_hint
    assert "ssh_settings" in tools


@pytest.mark.skipif(not all(shutil.which(t) for t in ("dash", "curl", "openssl")) or os.name == "nt",
                    reason="needs dash, curl, openssl on a POSIX host")
def test_agent_installs_backend_key(settings, token, tmp_path):
    import io
    import tarfile
    import uvicorn
    from jailbird_server.repo.package import build_package
    from test_phase2 import members
    settings.http_port = _free_port()
    srv = uvicorn.Server(uvicorn.Config(create_app(settings, "http-legacy"), host="127.0.0.1", port=settings.http_port,
                                        log_level="error"))
    threading.Thread(target=srv.run, daemon=True).start()
    for _ in range(100):
        if srv.started:
            break
        time.sleep(0.05)
    deb = build_package(AGENT, ["rootful"])["rootful"]
    with tarfile.open(fileobj=io.BytesIO(members(deb)["data.tar.gz"])) as t:
        (tmp_path / "ark").write_bytes(t.extractfile("./usr/bin/ark").read())
    sshd = tmp_path / "root-ssh"
    sshd.mkdir()
    (sshd / "authorized_keys").write_text("ssh-ed25519 AAAAOWNERKEY owner@laptop\nssh-ed25519 AAAAOLD ark-project\n")
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    env = {**os.environ, "ARK_CONF_DIR": str(tmp_path / "conf"), "ARK_SSH_DIR": str(sshd), "ARK_OS_VERSION": "6.1.6",
           "ARK_PACKAGE_SCHEME": "iphoneos-arm", "NO_PROXY": "*", "no_proxy": "*", "http_proxy": "", "HTTP_PROXY": ""}
    try:
        r = subprocess.run(["dash", str(tmp_path / "ark"), "enroll", f"127.0.0.1:{settings.http_port}",
                            pair(c, token)["code"]], env=env, capture_output=True, text=True, timeout=60)
    finally:
        srv.should_exit = True
    assert "enrolled as" in r.stdout, r.stderr
    keys = (sshd / "authorized_keys").read_text().splitlines()
    assert keys[0] == "ssh-ed25519 AAAAOWNERKEY owner@laptop"          # the owner's own keys are kept
    assert keys[1] == remote.keypair(settings)[1] and len(keys) == 2   # old ARK key replaced, not stacked
    assert oct(sshd.stat().st_mode)[-3:] == "700" and oct((sshd / "authorized_keys").stat().st_mode)[-3:] == "600"


def test_files_and_group(settings, token, tmp_path):
    import base64
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    h = {"Authorization": f"Bearer {token}"}
    devs = []
    for name in ("a", "b"):
        p = pair(c, token, name=name)
        out = pairing.open_sealed(p["code"], "ab" * 16, enroll(c, p["code"], "ab" * 16, os_version="15.0").json())
        devs.append(out["DEVICE_ID"])
    with session(settings) as s:
        s.add(CheckIn(device_id=devs[0], transport="https", remote_addr="127.0.0.1"))
        s.commit()
    port = _free_port()
    c.post(f"/v1/admin/devices/{devs[0]}/ssh/settings", json={"ssh_port": port}, headers=h)
    fake = FakeDevice(remote.keypair(settings)[1], port).start()
    target = tmp_path / "prefs.plist"
    target.write_text("old")
    try:
        put = c.post(f"/v1/admin/devices/{devs[0]}/files/put", headers=h,
                     json={"path": str(target), "content_b64": base64.b64encode(b"new").decode(), "mode": "644"}).json()
        assert target.read_text() == "new" and put["backup"] and open(put["backup"]).read() == "old"
        got = c.post(f"/v1/admin/devices/{devs[0]}/files/get", headers=h, json={"path": str(target)}).json()
        assert base64.b64decode(got["content_b64"]) == b"new"
        assert c.post(f"/v1/admin/devices/{devs[0]}/files/get", headers=h,
                      json={"path": str(tmp_path / "nope")}).status_code == 502
        dry = c.post("/v1/admin/ssh/group", headers=h, json={"select": "os>=15", "command": "echo hi", "dry_run": True}).json()
        assert dry["count"] == 2 and not fake.commands
        res = c.post("/v1/admin/ssh/group", headers=h, json={"select": "os>=15", "command": "echo hi"}).json()
        by = {r["device_id"]: r for r in res["results"]}
        assert by[devs[0]]["stdout"] == "hi\n" and "no address" in by[devs[1]]["error"]
    finally:
        fake.stop()
