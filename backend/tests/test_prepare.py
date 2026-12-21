"""jb.prepare: files for the playbook's host OS, proven by SHA-256, staged on a registered host and re-checked."""
import hashlib

from fastapi.testclient import TestClient

from jailbird_server import prepare, remote
from jailbird_server.app import create_app
from test_phase3 import _free_port
from test_phase5_ssh import FakeDevice, token  # noqa: F401


def test_prepare_and_stage(settings, token, tmp_path, monkeypatch):  # noqa: F811
    from jailbird_server import knowledge as kn
    if not (kn.repo_root() / "toolbox/releases/aquila/aquila.exe").exists():
        import pytest
        pytest.skip("toolbox/releases is not in this checkout (CI sparse checkout)")
    settings.log_runs_to_repo = False
    c = TestClient(create_app(settings, "https"), client=("192.168.1.60", 1))
    h = {"Authorization": f"Bearer {token}"}
    pb = c.post("/v1/admin/playbooks/generate", headers=h, json={"target": "iPod4,1", "version": "6.1.6"}).json()
    dry = c.post(f"/v1/admin/playbooks/{pb['id']}/prepare", headers=h, json={}).json()
    assert dry["dry_run"] and dry["host_os"] == "windows" and dry["tools"] == ["Aquila"]
    names = {f["file"]: f for f in dry["files"]}
    assert "aquila.exe" in names and "aquila_macos.zip" not in names and names["aquila.exe"]["source"] == "repo"

    mac = c.post("/v1/admin/playbooks/generate", headers=h, json={"target": "iPod4,1", "version": "6.1.6",
                                                                   "host": "macbook-air-10.12.6"}).json()
    mfiles = [f["file"] for f in c.post(f"/v1/admin/playbooks/{mac['id']}/prepare", headers=h, json={}).json()["files"]]
    assert "aquila_macos.zip" in mfiles and "aquila.exe" not in mfiles

    monkeypatch.chdir(tmp_path)                       # the stand-in SFTP server writes relative to cwd
    _, pub = remote.keypair(settings)
    srv = FakeDevice(pub, _free_port()).start()
    try:
        c.post("/v1/admin/hosts", headers=h, json={"name": "pc", "address": "127.0.0.1", "port": srv.port,
                                                    "user": "sw", "os": "windows"})
        out = c.post(f"/v1/admin/playbooks/{pb['id']}/prepare", headers=h, json={"host": "pc", "dry_run": False}).json()
        st = {x["file"]: x for x in out["staged"]}
        assert st["aquila.exe"]["verified_on_host"]
        landed = tmp_path / st["aquila.exe"]["dest"]
        assert hashlib.sha256(landed.read_bytes()).hexdigest() == names["aquila.exe"]["sha256"]
        assert c.get("/v1/admin/audit", headers=h, params={"action": "jb.prepare"}).json()[0]["detail"]["all_verified"]
    finally:
        srv.stop()


def test_platform_inference():
    assert prepare._platform_of({"filename": "x/Pangu9_v1.3.2.exe"}) == "windows"
    assert prepare._platform_of({"filename": "x/checkra1n-beta-0.12.4.dmg"}) == "macos"
    assert prepare._platform_of({"filename": "x/g1lbertJB-linux-x86_64.zip"}) == "linux"
    assert prepare._platform_of({"filename": "x/Odyssey.ipa"}) == "ios"
    assert prepare._platform_of({"platform": "Mac", "filename": "a.zip"}) == "mac"
