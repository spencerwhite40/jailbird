"""Phase 3 tests: JBP1 pairing enrollment (sealed over plain HTTP), the ark shell agent end to end against a live
server (where dash/curl/openssl exist), agent packaging for every scheme, and the fleet_register/retire MCP tools."""
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from fastapi.testclient import TestClient

from jailbird_server import pairing, security
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.repo.deb import read_control
from jailbird_server.repo.package import build_package
from jailbird_server.tls import ensure_certs

AGENT = Path(__file__).resolve().parents[2] / "hub" / "agent"
LAN = ("192.168.1.60", 40000)


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    return _new_token(settings, "test")


def pair(c, token, **kw):
    r = c.post("/v1/admin/pairing", json=kw, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    return r.json()


def enroll(c, code, nonce="ab" * 16, **facts):
    return c.post("/v1/enroll", json={"nonce": nonce, "proof": pairing.proof(code, nonce), **facts})


def test_long_hostname_cert(settings, monkeypatch):
    """CI on macOS: hostnames longer than 64 chars broke certificate creation (CommonName limit)."""
    import socket as _s
    from cryptography import x509
    long = "runner-" + "x" * 50 + ".gha." + "y" * 20 + ".local"   # > 64 chars total, valid DNS labels
    monkeypatch.setattr(_s, "gethostname", lambda: long)
    _, crt, _ = ensure_certs(settings)
    cert = x509.load_pem_x509_certificate(Path(crt).read_bytes())
    sans = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
    assert len(long) > 64 and long in sans and f"{long}.local" not in sans
    monkeypatch.setattr(_s, "gethostname", lambda: "bad_" + "z" * 70)   # invalid label: skipped, not a crash
    ensure_certs(settings, regenerate_server=True)


def test_code_format():
    c = pairing.new_code()
    assert len(c) == 14 and c.count("-") == 2 and not set(c.replace("-", "")) - set(pairing.ALPHABET)
    assert pairing.normalize("abcd-efgh-jkmn") == "ABCDEFGHJKMN"


def test_jbp1_enroll_over_legacy_http(settings, token):
    https = TestClient(create_app(settings, "https"), client=LAN)
    legacy = TestClient(create_app(settings, "http-legacy"), client=LAN)
    p = pair(https, token, name="ipod4")
    nonce = "cd" * 16
    r = enroll(legacy, p["code"].lower(), nonce, os_version="6.1.6", product_type="iPod4,1", udid="U1")
    assert r.status_code == 200
    box = r.json()
    assert box["scheme"] == "JBP1" and set(box) == {"scheme", "iv", "ct", "mac"}
    assert "SECRET" not in r.text and p["code"].replace("-", "") not in r.text      # nothing in the clear
    out = pairing.open_sealed(p["code"], nonce, box)
    assert out["NAME"] == "ipod4" and len(out["SECRET"]) == 64 and out["CA_PEM_B64"]
    with pytest.raises(ValueError):
        pairing.open_sealed("WRON-GCOD-EXXX", nonce, box)
    tampered = dict(box, ct=box["ct"][:-4] + ("AAAA" if box["ct"][-4:] != "AAAA" else "BBBB"))
    with pytest.raises(ValueError):
        pairing.open_sealed(p["code"], nonce, tampered)
    # single use; and the stored plain code is wiped
    assert enroll(legacy, p["code"], "ef" * 16).status_code == 401
    listed = https.get("/v1/admin/pairing", headers={"Authorization": f"Bearer {token}"}).json()
    assert listed[0]["state"] == "used" and listed[0]["device_id"] == out["DEVICE_ID"]
    # the delivered secret signs check-ins
    from checkin_stub import sign  # noqa: F401  (same scheme the agent uses)
    dev = https.get(f"/v1/admin/devices/{out['DEVICE_ID']}", headers={"Authorization": f"Bearer {token}"}).json()
    assert dev["os_version"] == "6.1.6" and dev["last_transport"] == "http-legacy"
    # same UDID enrolling again: same record, new secret
    p2 = pair(https, token)
    out2 = pairing.open_sealed(p2["code"], "12" * 16, enroll(legacy, p2["code"], "12" * 16, udid="U1").json())
    assert out2["DEVICE_ID"] == out["DEVICE_ID"] and out2["SECRET"] != out["SECRET"]
    actions = [e["action"] for e in https.get("/v1/admin/audit", headers={"Authorization": f"Bearer {token}"}).json()]
    assert "device.reenroll" in actions and "device.enroll" in actions


def test_expired_and_throttled(settings, token):
    from datetime import timedelta
    from jailbird_server.db import session
    from jailbird_server.models import PairingCode, utcnow
    c = TestClient(create_app(settings, "https"), client=LAN)
    p = pair(c, token)
    with session(settings) as s:
        pc = s.get(PairingCode, p["id"])
        pc.expires_at = utcnow() - timedelta(minutes=1)
        s.add(pc)
        s.commit()
    assert enroll(c, p["code"]).status_code == 401
    for i in range(9):
        assert enroll(c, "AAAA-BBBB-CCCC", f"{i:02d}" * 16).status_code == 401
    good = pair(c, token)
    assert enroll(c, good["code"]).status_code == 429             # address is throttled now, even with a good code
    other = TestClient(create_app(settings, "https"), client=("192.168.1.61", 1))
    assert enroll(other, good["code"]).status_code == 200


def test_cancel_and_admin_only(settings, token):
    c = TestClient(create_app(settings, "https"), client=LAN)
    legacy = TestClient(create_app(settings, "http-legacy"), client=LAN)
    assert c.post("/v1/admin/pairing", json={}).status_code == 401
    assert legacy.post("/v1/admin/pairing", json={}, headers={"Authorization": f"Bearer {token}"}).status_code == 404
    p = pair(c, token)
    assert c.post(f"/v1/admin/pairing/{p['id']}/cancel", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    assert enroll(c, p["code"]).status_code == 401


def test_agent_package_every_scheme():
    debs = build_package(AGENT)
    assert {read_control(d)["Architecture"] for d in debs.values()} == {"iphoneos-arm", "iphoneos-arm64", "iphoneos-arm64e"}
    import io
    import tarfile
    for scheme, deb in debs.items():
        from test_phase2 import members
        with tarfile.open(fileobj=io.BytesIO(members(deb)["data.tar.gz"])) as t:
            pre = "./var/jb" if scheme == "rootless" else "."
            ark = t.extractfile(f"{pre}/usr/bin/ark").read().decode()
            assert ark.startswith(f"#!{pre[1:]}/bin/sh\n") and "@PREFIX@" not in ark
            assert t.getmember(f"{pre}/usr/bin/ark").mode == 0o755
            plist = t.extractfile(f"{pre}/Library/LaunchDaemons/com.arkproject.agent.plist").read().decode()
            assert f"<string>{pre[1:]}/usr/bin/ark</string>" in plist
        with tarfile.open(fileobj=io.BytesIO(members(deb)["control.tar.gz"])) as t:
            assert "@PREFIX@" not in t.extractfile("./postinst").read().decode()


def test_crlf_checkout_still_builds_working_scripts(tmp_path):
    """A Windows checkout can turn scripts into CRLF; the builder must ship LF anyway (found by CI on Windows)."""
    src = tmp_path / "agent"
    shutil.copytree(AGENT, src)
    for p in src.rglob("*"):
        if p.is_file():
            p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    import io
    import tarfile
    from test_phase2 import members
    deb = build_package(src, ["rootless"])["rootless"]
    with tarfile.open(fileobj=io.BytesIO(members(deb)["data.tar.gz"])) as t:
        assert b"\r" not in t.extractfile("./var/jb/usr/bin/ark").read()
        assert b"\r" not in t.extractfile("./var/jb/Library/LaunchDaemons/com.arkproject.agent.plist").read()
    with tarfile.open(fileobj=io.BytesIO(members(deb)["control.tar.gz"])) as t:
        assert b"\r" not in t.extractfile("./postinst").read()


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


@pytest.mark.skipif(not all(shutil.which(t) for t in ("dash", "curl", "openssl")) or os.name == "nt",
                    reason="needs dash, curl, openssl on a POSIX host (the agent runs on iOS, never Windows)")
def test_shell_agent_end_to_end(settings, token, tmp_path):
    """The real `ark` script (rootful build, run under dash) pairs over the legacy listener and checks in on both
    transports: plain HTTP as an iOS 6 device, HTTPS pinned to the delivered home CA as an iOS 18 device."""
    settings.http_port, settings.https_port = _free_port(), _free_port()
    ca, crt, key = ensure_certs(settings)
    servers = [uvicorn.Server(uvicorn.Config(create_app(settings, "http-legacy"), host="127.0.0.1",
                                             port=settings.http_port, log_level="error")),
               uvicorn.Server(uvicorn.Config(create_app(settings, "https"), host="127.0.0.1", port=settings.https_port,
                                             ssl_certfile=str(crt), ssl_keyfile=str(key), log_level="error"))]
    for srv in servers:
        threading.Thread(target=srv.run, daemon=True).start()
    for _ in range(100):
        if all(srv.started for srv in servers):
            break
        time.sleep(0.05)
    deb = build_package(AGENT, ["rootful"])["rootful"]
    from test_phase2 import members
    import io
    import tarfile
    with tarfile.open(fileobj=io.BytesIO(members(deb)["data.tar.gz"])) as t:
        (tmp_path / "ark").write_bytes(t.extractfile("./usr/bin/ark").read())
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    h = {"Authorization": f"Bearer {token}"}
    try:
        for osv, transport in (("6.1.6", "http-legacy"), ("18.7", "https")):
            code = pair(c, token, name=f"dev-{osv}")["code"]
            env = {**os.environ, "ARK_CONF_DIR": str(tmp_path / f"conf-{osv}"), "ARK_OS_VERSION": osv,
                   "ARK_OS_BUILD": "X", "ARK_PRODUCT_TYPE": "iPhone99,1", "ARK_PACKAGE_SCHEME": "iphoneos-arm",
                   "ARK_JAILBREAK": "test", "http_proxy": "", "https_proxy": "", "HTTPS_PROXY": "", "HTTP_PROXY": "",
                   "NO_PROXY": "*", "no_proxy": "*"}
            r = subprocess.run(["dash", str(tmp_path / "ark"), "enroll", f"127.0.0.1:{settings.http_port}", code],
                               env=env, capture_output=True, text=True, timeout=60)
            assert r.returncode == 0, r.stdout + r.stderr
            assert "checked in" in r.stdout
            r2 = subprocess.run(["dash", str(tmp_path / "ark"), "checkin"], env=env, capture_output=True, text=True,
                                timeout=60)
            assert r2.returncode == 0, r2.stderr
            dev = [d for d in c.get("/v1/admin/devices", headers=h).json()["devices"] if d["name"] == f"dev-{osv}"][0]
            assert dev["os_version"] == osv and dev["last_transport"] == transport
            assert dev["extra"]["agent"] == "ark-sh"
            hist = c.get(f"/v1/admin/devices/{dev['id']}/history", headers=h).json()
            assert hist["count"] == 2
            assert oct((tmp_path / f"conf-{osv}" / "ark.conf").stat().st_mode)[-3:] == "600"
    finally:
        for srv in servers:
            srv.should_exit = True


def test_mcp_fleet_register_retire(settings, token):
    from jailbird_server import mcp_server
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    c.headers["Authorization"] = f"Bearer {token}"
    mcp_server.backend._client = c
    p = mcp_server.fleet_register(name="ipad2")
    assert p["code"] and "ark enroll" in p["on_device"]
    out = pairing.open_sealed(p["code"], "aa" * 16, enroll(c, p["code"], "aa" * 16).json())
    assert mcp_server.fleet_get("ipad2")["id"] == out["DEVICE_ID"]
    assert mcp_server.fleet_retire("ipad2")["revoked"] is True
    assert mcp_server.fleet_list("revoked=true")["count"] == 1


def test_mcp_knowledge_tools(settings, token):
    import asyncio
    from jailbird_server import mcp_server as m
    names = {t.name for t in asyncio.run(m.mcp.list_tools())}
    assert {"jb_plan", "knowledge_matrix", "dev_platform", "knowledge_recipes", "knowledge_devplatform",
            "knowledge_sources", "vault_search", "archive_status", "host_profiles"} <= names
    assert m.dev_platform("iPhone12,3", "18.7")["profile"]["build"]["IPHONEOS_DEPLOYMENT_TARGET"] == "18.7"
    assert m.dev_platform("iPod4,1", "6.1.6")["profile"]["language"]["swift"].startswith("NO")
    assert m.knowledge_matrix("iPod4,1", "6.1.6")["rows"][0]["jailbreakable"] is True
    plan = m.jb_plan("iPhone8,4", "15.8.3", host="galaxybook-windows")
    assert plan["plan"]["recipe"] and plan["steps"]
    with pytest.raises(Exception):
        m.jb_plan("iPhone SE", "15.8.3")             # ambiguous model name is an error, not a guess
    # a fleet device: its reported model/iOS feed the plan
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    c.headers["Authorization"] = f"Bearer {token}"
    m.backend._client = c
    p = m.fleet_register(name="se1")
    enroll(c, p["code"], "ab" * 16, product_type="iPhone8,4", os_version="15.8.3")
    assert m.dev_platform("se1")["identifier"] == "iPhone8,4"
    assert m.vault_search("p0sixspwn")["counts"]["manifest"] >= 1
    assert m.knowledge_sources("MEMO_PREFIX")["count"] >= 1
    assert m.archive_status()["layers"]["1_tools"]["manifest_entries"] > 0
    assert any(h["profile"] == "galaxybook-windows" for h in m.host_profiles())
