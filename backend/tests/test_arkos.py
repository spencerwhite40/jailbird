"""ARKOS slice 1: home board, network screen and day log, served to any browser on the home network at the Basic
level (HTML 4, no scripts, no style sheets), on both listeners; the same data for the admin API and MCP."""
import asyncio
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from jailbird_server import mcp_server, security
from jailbird_server.app import create_app
from jailbird_server.arkos import core
from jailbird_server.cli import _new_token
from jailbird_server.config import Settings
from jailbird_server.db import session
from jailbird_server.models import Device, LogNote, utcnow
from jailbird_server.tls import ensure_certs

LAN = ("192.168.1.50", 50000)


def client(settings, listener="https", addr=LAN):
    return TestClient(create_app(settings, listener), client=addr, follow_redirects=False)


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    return {"Authorization": f"Bearer {_new_token(settings, 'test')}"}


def test_day_number_and_tally():
    d1 = date(2026, 7, 29)
    assert core.day_number(d1, d1) == 1
    assert core.day_number(d1, date(2026, 12, 22)) == 147
    assert core.day_number(d1, d1 - timedelta(days=1)) is None
    assert core.day_number(None, d1) is None
    assert core.tally(22) == [5, 5, 5, 5, 2]
    assert core.tally(5) == [5] and core.tally(1) == [1] and core.tally(31) == [5] * 6 + [1]
    assert core.parse_day("2026-02-30") is None and core.parse_day("x") is None


def test_pages_are_basic_level_on_both_listeners(settings, token):
    with session(settings) as s:
        s.add(Device(name="ipod-4", last_seen=utcnow(), battery_level=64, battery_health=71,
                     extra={"role": "reader", "who": "Guest"}))
        s.add(Device(name="quiet-one"))
        s.commit()
    for listener in ("https", "http-legacy"):
        c = client(settings, listener)
        for path in ("/os/", "/os/network", "/os/log"):
            r = c.get(path)
            assert r.status_code == 200, (listener, path)
            page = r.text.lower()
            assert page.startswith("<!doctype html public"), path
            for banned in ("<script", "<style", "display:", "flex", "grid", "@font-face", "http://", "https://", "<img"):
                assert banned not in page, (path, banned)
        assert c.get("/os").status_code == 302
    net = client(settings).get("/os/network").text
    assert "ipod-4" in net and "reader" in net and "Guest" in net and "64%" in net
    assert "battery worn" in net                       # the alert is spelled out under the device
    home = client(settings).get("/os/").text
    assert "fault" in home and "not set up" in home    # unbuilt areas are shown dimmed, not hidden
    # the legacy listener still serves nothing from the admin API
    assert client(settings, "http-legacy").get("/v1/admin/os/home", headers=token).status_code == 404


def test_home_network_only(settings):
    assert client(settings, addr=("8.8.8.8", 1)).get("/os/").status_code == 403


def test_day_log_note_from_a_device_is_escaped_and_audited(settings, token):
    c = client(settings, "http-legacy")
    r = c.post("/os/log", content="who=Sam&text=first+hard+%3Cb%3Efrost%3C%2Fb%3E",
               headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert r.status_code == 303 and r.headers["location"] == "/os/log"
    page = c.get("/os/log").text
    assert "Sam:" in page and "&lt;b&gt;frost&lt;/b&gt;" in page and "<b>frost" not in page
    assert c.post("/os/log", content="who=&text=x").status_code == 400
    assert c.post("/os/log", content="who=a&text=" + "x" * 5000).status_code == 413
    with session(settings) as s:
        note = s.exec(__import__("sqlmodel").select(LogNote)).one()
        assert note.source == "os:192.168.1.50" and note.text == "first hard <b>frost</b>"
    audit = client(settings).get("/v1/admin/audit", params={"action": "arkos."}, headers=token).json()
    assert [a["action"] for a in audit] == ["arkos.log.add"]


def test_admin_api_settings_log_and_counters(settings, token):
    c = client(settings)
    assert c.get("/v1/admin/os/home").status_code == 401
    today = core.local_today()
    day_one = (today - timedelta(days=146)).isoformat()
    rain = (today - timedelta(days=6)).isoformat()
    r = c.post("/v1/admin/os/settings", headers=token,
               json={"site_name": "Bear Run", "day_one": day_one, "counters": {"Rain": rain, "Gone": rain}})
    assert r.status_code == 200 and r.json()["day_one"] == day_one
    assert c.post("/v1/admin/os/settings", headers=token, json={"counters": {"Gone": None}}).json()["counters"] == {"Rain": rain}
    assert c.post("/v1/admin/os/settings", headers=token, json={"day_one": "soon"}).status_code == 422
    assert Settings.load(settings.data_dir).arkos["site_name"] == "Bear Run"
    home = c.get("/v1/admin/os/home", headers=token).json()
    assert home["day"] == 147 and home["site"]["state"] == "no devices" and home["site_name"] == "Bear Run"
    log = c.post("/v1/admin/os/log", headers=token, json={"who": "Lee", "text": "creek fence mended"}).json()
    assert log["day"] == 147 and log["since"] == [["Rain", 6]] and log["notes"][0]["who"] == "Lee"
    assert log["tally"] == core.tally(today.day)
    page = c.get("/os/log").text
    assert "DAY 147" in page and "creek fence mended" in page
    assert ("<strike>||||</strike>" in page) == (today.day >= 5)
    old = c.get("/v1/admin/os/log", params={"day": (today - timedelta(days=1)).isoformat()}, headers=token).json()
    assert old["day"] == 146 and old["notes"] == [] and old["is_today"] is False and old["next"] == today.isoformat()
    assert c.get("/v1/admin/os/log", params={"day": "nope"}, headers=token).status_code == 422
    assert "DAY 146" in c.get("/os/log", params={"day": old["date"]}).text


def test_mcp_tools_registered():
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert {"arkos_home", "arkos_network", "arkos_log_read", "arkos_log_add", "arkos_settings"} <= names
