"""Phase 4 tests: theme push at runtime. Manifests per scheme, content-addressed assets, newest-matching
assignment, rollback, the signed device endpoint, and the real `ark` agent syncing a theme folder end to end."""
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient
from PIL import Image

from checkin_stub import sign
from jailbird_server import pairing, security
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.repo.package import build_package
from jailbird_server.tls import ensure_certs
from test_phase2 import members
from test_phase3 import AGENT, _free_port, enroll, pair


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    return _new_token(settings, "test")


def make_theme(root, version, icons=("com.apple.mobilesafari", "com.apple.Preferences"), color=(0, 200, 80)):
    if root.exists():
        shutil.rmtree(root)
    (root / "icons").mkdir(parents=True)
    for b in icons:
        Image.new("RGBA", (256, 256), color + (255,)).save(root / "icons" / f"{b}.png")
    (root / "theme.json").write_text(json.dumps({"id": "com.example.push", "name": "Push Test", "version": version}))
    return root


def signed_get(c, dev_id, secret, path, nonce):
    ts = str(int(time.time()))
    sig = sign(secret, "GET", path.split("?")[0], ts, nonce, b"")     # JB1 signs the path without the query
    return c.get(path, headers={"X-Jailbird-Device": dev_id, "X-Jailbird-Timestamp": ts, "X-Jailbird-Nonce": nonce,
                                "X-Jailbird-Signature": sig})


def device(c, token, name, scheme, osv):
    p = pair(c, token, name=name)
    out = pairing.open_sealed(p["code"], "ab" * 16,
                              enroll(c, p["code"], "ab" * 16, package_scheme=scheme, os_version=osv).json())
    return out["DEVICE_ID"], out["SECRET"]


def test_push_manifests_assets_and_rollback(settings, token, tmp_path):
    c = TestClient(create_app(settings, "https"), client=("192.168.1.5", 1))
    legacy = TestClient(create_app(settings, "http-legacy"), client=("192.168.1.6", 1))
    h = {"Authorization": f"Bearer {token}"}
    old_id, old_sec = device(c, token, "old", "iphoneos-arm", "6.1.6")
    new_id, new_sec = device(c, token, "new", "iphoneos-arm64", "18.7")
    assert signed_get(legacy, old_id, old_sec, "/v1/device/theme", "01" * 16).status_code == 204   # nothing yet
    src = make_theme(tmp_path / "t", "1.0")
    dry = c.post("/v1/admin/themes/push", json={"source": str(src), "dry_run": True}, headers=h).json()
    assert len(dry["targets"]) == 2 and not c.get("/v1/admin/themes/assignments", headers=h).json()
    v1 = c.post("/v1/admin/themes/push", json={"source": str(src)}, headers=h).json()
    assert v1["schemes"]["rootful"]["files"] > v1["schemes"]["rootless"]["files"]          # WinterBoard Icons/ rootful only
    r = signed_get(legacy, old_id, old_sec, "/v1/device/theme", "02" * 16)
    assert r.status_code == 200 and "NAME=Push Test\n" in r.text and "SCHEME=rootful\n" in r.text
    lines = [ln.split(" ", 3) for ln in r.text.splitlines() if ln.startswith("F ")]
    assert any(p[3] == "Icons/com.apple.mobilesafari@2x.png" for p in lines)
    for _, sha, size, path in lines:
        blob = legacy.get(f"/assets/{sha}")
        assert blob.status_code == 200 and hashlib.sha256(blob.content).hexdigest() == sha and len(blob.content) == int(size)
    js = signed_get(c, new_id, new_sec, "/v1/device/theme?format=json", "0a" * 16).json()
    assert js["scheme"] == "rootless" and js["files"] and all(".." not in f["path"] for f in js["files"])
    rl = signed_get(c, new_id, new_sec, "/v1/device/theme", "03" * 16)
    assert "SCHEME=rootless\n" in rl.text and "Icons/" not in rl.text
    assert signed_get(c, new_id, new_sec, "/v1/device/theme", "03" * 16).status_code == 409   # replay
    assert signed_get(c, new_id, "0" * 64, "/v1/device/theme", "04" * 16).status_code == 401  # forged
    assert c.get("/assets/../jailbird.db").status_code == 404 and c.get("/assets/" + "a" * 64).status_code == 404
    # check-in carries the manifest hash so the agent knows when to sync
    body = b"{}"
    ts = str(int(time.time()))
    ck = legacy.post("/v1/checkin", content=body, headers={
        "X-Jailbird-Device": old_id, "X-Jailbird-Timestamp": ts, "X-Jailbird-Nonce": "05" * 16,
        "X-Jailbird-Signature": sign(old_sec, "POST", "/v1/checkin", ts, "05" * 16, body)}).json()
    assert ck["theme_name"] == "Push Test" and len(ck["theme_manifest"]) == 64
    # a targeted push beats 'all' for the device it names; rollback restores the previous theme
    v2 = c.post("/v1/admin/themes/push", json={"source": str(make_theme(tmp_path / "t", "2.0", color=(200, 0, 0))),
                                               "select": "name=old"}, headers=h).json()
    assert "VERSION=2.0\n" in signed_get(legacy, old_id, old_sec, "/v1/device/theme", "06" * 16).text
    assert "VERSION=1.0\n" in signed_get(c, new_id, new_sec, "/v1/device/theme", "07" * 16).text
    assert c.post(f"/v1/admin/themes/assignments/{v2['assignment']}/remove", headers=h).status_code == 200
    assert "VERSION=1.0\n" in signed_get(legacy, old_id, old_sec, "/v1/device/theme", "08" * 16).text
    assert {"theme.push", "theme.unassign"} <= {e["action"] for e in c.get("/v1/admin/audit", headers=h).json()}


@pytest.mark.skipif(not all(shutil.which(t) for t in ("dash", "curl", "openssl")) or os.name == "nt",
                    reason="needs dash, curl, openssl on a POSIX host")
def test_agent_applies_pushed_theme(settings, token, tmp_path):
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
    with tarfile.open(fileobj=io.BytesIO(members(deb)["data.tar.gz"])) as t:
        (tmp_path / "ark").write_bytes(t.extractfile("./usr/bin/ark").read())
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    h = {"Authorization": f"Bearer {token}"}
    themes = tmp_path / "Themes"
    env = {**os.environ, "ARK_CONF_DIR": str(tmp_path / "conf"), "ARK_THEMES_DIR": str(themes),
           "ARK_OS_VERSION": "18.7", "ARK_OS_BUILD": "X", "ARK_PRODUCT_TYPE": "iPhone12,3",
           "ARK_PACKAGE_SCHEME": "iphoneos-arm64", "ARK_JAILBREAK": "test", "NO_PROXY": "*", "no_proxy": "*",
           "http_proxy": "", "https_proxy": "", "HTTP_PROXY": "", "HTTPS_PROXY": ""}
    run = lambda *a: subprocess.run(["dash", str(tmp_path / "ark"), *a], env=env, capture_output=True, text=True,  # noqa: E731
                                    timeout=120)
    try:
        r = run("enroll", f"127.0.0.1:{settings.http_port}", pair(c, token, name="se")["code"])
        assert r.returncode == 0, r.stderr
        assert "no theme assigned" in run("theme", "sync").stdout
        c.post("/v1/admin/themes/push", json={"source": str(make_theme(tmp_path / "src", "1.0"))}, headers=h)
        r = run("checkin")                                  # check-in sees the new manifest and syncs by itself
        assert r.returncode == 0, r.stderr
        tdir = themes / "Push Test.theme"
        icon = tdir / "IconBundles" / "com.apple.Preferences-large@2x.png"
        assert icon.exists() and Image.open(icon).size == (120, 120) and (tdir / "Info.plist").exists()
        assert not (tdir / "Icons").exists()                # rootless: no WinterBoard layout
        assert "0 file(s) changed" in run("theme", "sync").stdout          # nothing to do the second time
        # v2 drops an icon and recolors the other: changed files replaced, dropped files removed
        c.post("/v1/admin/themes/push", json={"source": str(make_theme(tmp_path / "src", "2.0",
                                                                        icons=("com.apple.mobilesafari",),
                                                                        color=(255, 0, 0)))}, headers=h)
        r = run("theme", "sync")
        assert r.returncode == 0 and not icon.exists(), r.stdout + r.stderr
        saf = tdir / "IconBundles" / "com.apple.mobilesafari-large.png"
        assert Image.open(saf).convert("RGB").getpixel((30, 30))[0] > 200
        # a tampered asset on the server is refused and nothing is marked as applied
        man = (tmp_path / "conf" / "theme.manifest").read_text()
        c.post("/v1/admin/themes/push", json={"source": str(make_theme(tmp_path / "src", "3.0", color=(1, 2, 3)))},
               headers=h)
        blobs = settings.data_dir / "theme_store" / "blobs"
        for b in blobs.iterdir():
            if b.stat().st_mtime > time.time() - 5:
                b.write_bytes(b"tampered")
        r = run("theme", "sync")
        assert r.returncode != 0 and "failed" in r.stderr
        assert (tmp_path / "conf" / "theme.manifest").read_text() == man
        assert "theme:" in run("status").stdout
    finally:
        for srv in servers:
            srv.should_exit = True
