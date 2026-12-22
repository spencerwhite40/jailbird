"""ARKOS: the home board, sign-in, people, messages, SOS and open items, served to any browser on the home network
at the Basic level (HTML 4, no scripts, no style sheets) on both listeners."""
import asyncio
from datetime import date, timedelta

import pytest
from sqlmodel import select

from arkos_helpers import assert_basic, client, key, post, sign_in
from jailbird_server import mcp_server, security
from jailbird_server.arkos import auth, board, core, messages, people
from jailbird_server.cli import _new_token
from jailbird_server.config import Settings
from jailbird_server.db import session
from jailbird_server.models import AlertState, Device, LogNote, Message, Person, SosCall, Trip, utcnow
from jailbird_server.tls import ensure_certs


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    return {"Authorization": f"Bearer {_new_token(settings, 'test')}"}


def add_people(settings):
    with session(settings) as s:
        people.set_person(s, "Sam", "admin", "123456", family=True)
        people.set_person(s, "Ada", "full", "1234", family=True)
        people.set_person(s, "Jo", "full", "4321")
        people.set_person(s, "Guest", "simple")
        s.commit()


def test_day_number_and_tally():
    d1 = date(2026, 7, 29)
    assert core.day_number(d1, d1) == 1
    assert core.day_number(d1, date(2026, 12, 22)) == 147
    assert core.day_number(d1, d1 - timedelta(days=1)) is None
    assert core.day_number(None, d1) is None
    assert core.tally(22) == [5, 5, 5, 5, 2]
    assert core.tally(5) == [5] and core.tally(1) == [1] and core.tally(31) == [5] * 6 + [1]
    assert core.parse_day("2026-02-30") is None and core.parse_day("x") is None


PAGES = ("/os/", "/os/people", "/os/talk", "/os/talk/ALL", "/os/sos", "/os/alerts", "/os/stores", "/os/stores/use",
         "/os/stores/history", "/os/stores/find", "/os/stores/find?q=rice", "/os/ask", "/os/ask?q=water", "/os/site",
         "/os/network", "/os/upkeep", "/os/events", "/os/log", "/os/signin", "/os/leave", "/os/back", "/os/stores/new",
         "/os/stores/count")


def test_every_page_is_basic_level_for_everyone_on_both_listeners(settings, token):
    with session(settings) as s:
        s.add(Device(name="ipod-4", last_seen=utcnow(), battery_level=64, battery_health=71, extra={"role": "reader", "who": "Guest"}))
        s.commit()
    for listener in ("https", "http-legacy"):
        c = client(settings, listener)                       # open mode: nobody set up yet
        for path in PAGES:
            r = c.get(path)
            assert r.status_code == 200, (listener, path, r.status_code)
            assert_basic(r.text, (listener, path))
        assert c.get("/os").status_code == 302
    add_people(settings)
    for who, pin in (("Ada", "1234"), ("Guest", ""), (None, None)):
        c = client(settings, "http-legacy")
        if who:
            sign_in(c, who, pin)
        for theme in ("night", "day"):
            for path in PAGES:
                r = c.get(path)
                assert r.status_code in (200, 303), (who, path, r.status_code)
                if r.status_code == 200:
                    assert_basic(r.text, (who, theme, path))
            c.get("/os/theme")                               # flips the theme cookie
    net = client(settings).get("/os/network").text
    assert "ipod-4" in net and "reader" in net and "64%" in net and "battery worn" in net
    # the legacy listener still serves nothing from the admin API
    assert client(settings, "http-legacy").get("/v1/admin/os/home", headers=token).status_code == 404


def test_home_network_only(settings):
    assert client(settings, addr=("8.8.8.8", 1)).get("/os/").status_code == 403


def test_open_mode_then_sign_in_is_required(settings, token):
    c = client(settings, "http-legacy")
    r = c.post("/os/log", data={"who": "Sam", "text": "first hard <b>frost</b>"})
    assert r.status_code == 303 and r.headers["location"] == "/os/log"
    page = c.get("/os/log").text
    assert "Sam:" in page and "&lt;b&gt;frost&lt;/b&gt;" in page and "<b>frost" not in page
    assert c.post("/os/log", data={"who": "", "text": "x"}).status_code == 400
    assert c.post("/os/log", content="who=a&text=" + "x" * 20000).status_code == 413
    with session(settings) as s:
        assert s.exec(select(LogNote)).one().text == "first hard <b>frost</b>"
    add_people(settings)                                     # the first person ends open mode
    r = c.post("/os/log", data={"who": "Sam", "text": "typed names no longer count"})
    assert r.status_code == 303 and r.headers["location"] == "/os/signin"
    sign_in(c, "Ada", "1234")
    assert c.post("/os/log", data={"text": "no form key"}).status_code == 403
    assert post(c, "/os/log", text="creek fence mended").status_code == 303
    assert "Ada:" in c.get("/os/log").text
    audit = client(settings).get("/v1/admin/audit", params={"action": "arkos.log"}, headers=token).json()
    assert len(audit) == 2


def test_pins_lockout_and_cookies(settings):
    with session(settings) as s:
        with pytest.raises(ValueError):
            people.set_person(s, "Boss", "admin", "1234")          # an admin PIN is 6+ digits
        with pytest.raises(ValueError):
            people.set_person(s, "Kit", "full")                     # full needs a PIN
        with pytest.raises(ValueError):
            people.set_person(s, "Kit", "full", "12ab")
        s.rollback()
    add_people(settings)
    c = client(settings)
    for _ in range(auth.MAX_FAILS):
        assert c.post("/os/signin", data={"name": "Ada", "pin": "0000"}).status_code == 403
    r = c.post("/os/signin", data={"name": "Ada", "pin": "1234"})   # right PIN, but locked for a minute
    assert r.status_code == 403 and "wait" in r.text
    with session(settings) as s:
        p = s.exec(select(Person).where(Person.name == "Ada")).one()
        assert p.pin_hash and "1234" not in p.pin_hash and p.locked_until is not None
        p.locked_until = utcnow() - timedelta(seconds=1)
        s.add(p)
        s.commit()
    sign_in(c, "Ada", "1234")
    assert "Ada" in c.get("/os/").text
    master = security.load_or_create_master_key(settings)
    good = auth.make_cookie(master, "abc")
    assert auth.read_cookie(master, good) == "abc"
    assert auth.read_cookie(master, good[:-1] + ("0" if good[-1] != "0" else "1")) is None
    assert auth.read_cookie(master, auth.make_cookie(master, "abc", now=1.0)) is None      # long expired
    assert auth.read_cookie(b"other-key", good) is None
    # a person switched off can no longer act with an old cookie
    with session(settings) as s:
        people.set_person(s, "Ada", active=False)
        s.commit()
    assert c.post("/os/log", data={"text": "x"}).headers["location"] == "/os/signin"


def test_simple_level_gets_three_buttons_and_no_records(settings):
    add_people(settings)
    c = sign_in(client(settings), "Guest")
    home = c.get("/os/").text
    assert "TALK" in home and "READ" in home and "SOS" in home and "STORES" not in home
    assert c.get("/os/stores").status_code == 303 and c.get("/os/site").status_code == 303
    assert post(c, "/os/talk/ALL", text="hello from the barn").status_code == 303
    assert c.get("/os/talk/FAMILY").status_code == 404
    assert post(c, "/os/log", text="guests do not write the log").headers["location"] == "/os/"


def test_people_board_sign_out_and_overdue(settings, token):
    add_people(settings)
    with pytest.raises(ValueError):
        people.parse_back_by("soon")
    assert people.parse_back_by("16:00") > utcnow()                # a time already past means tomorrow
    c = sign_in(client(settings), "Jo", "4321")
    assert post(c, "/os/leave", place="Other", other="", back_by="16:00").status_code == 400
    assert post(c, "/os/leave", place="Woodlot", back_by="25:99").status_code == 400
    back_by = (utcnow().astimezone() + timedelta(hours=2)).strftime("%H:%M")
    assert post(c, "/os/leave", place="Woodlot", back_by=back_by, **{"with": "the dog"}).status_code == 303
    page = c.get("/os/people").text
    assert "Woodlot with the dog" in page and "3 of 4 in" in page and "I AM BACK" in page
    assert "Jo out" in c.get("/os/").text
    with session(settings) as s:                                   # make the return time 20 minutes ago
        t = s.exec(select(Trip)).one()
        t.back_by = utcnow() - timedelta(minutes=20)
        s.add(t)
        s.commit()
        b = people.board(s, {})
        assert [r["name"] for r in b["overdue"]] == ["Jo"] and b["out"] == 1
        assert people.board(s, {"grace_minutes": 30})["overdue"] == []      # the grace period is a setting
    home = c.get("/os/").text
    assert "Jo overdue" in home and "1 OPEN ITEMS" in home
    assert "Jo is overdue" in c.get("/os/alerts").text
    assert post(c, "/os/later").status_code == 303                # "fine, one more hour"
    with session(settings) as s:
        assert people.board(s, {})["overdue"] == []
    assert post(c, "/os/back").status_code == 303
    assert "4 of 4 in" in c.get("/os/people").text
    board_ = client(settings).post("/v1/admin/os/trip", headers=token,
                                   json={"person": "Ada", "action": "leave", "place": "Gate", "back_by": "23:59"}).json()
    assert board_["out"] == 1 and board_["people"][0]["place"] == "Gate"


def test_messages_channels_unread_and_privacy(settings):
    add_people(settings)
    assert messages.dm("Sam", "Ada") == messages.dm("Ada", "Sam") == "dm:Ada|Sam"
    ada, jo = sign_in(client(settings), "Ada", "1234"), sign_in(client(settings), "Jo", "4321")
    assert post(ada, "/os/talk/ALL", text="fence is <down> by the creek").status_code == 303
    assert post(ada, "/os/talk/FAMILY", text="family only").status_code == 303
    assert post(ada, "/os/talk/" + messages.dm("Ada", "Jo").replace("|", "%7C"), text="bring wire").status_code == 303
    assert post(ada, "/os/talk/ALL", text="").status_code == 400
    home = jo.get("/os/").text
    assert "2 new" in home                                         # ALL and the direct message; not FAMILY
    talk = jo.get("/os/talk").text
    assert "FAMILY" not in talk and "Ada" in talk
    assert jo.get("/os/talk/FAMILY").status_code == 404           # not family
    assert jo.get("/os/talk/dm:Ada%7CSam").status_code == 404     # someone else's direct channel
    page = jo.get("/os/talk/ALL").text
    assert "fence is &lt;down&gt; by the creek" in page and "<down>" not in page
    assert "1 new" in jo.get("/os/").text                          # reading ALL cleared it
    assert "could read them" in talk                               # people are told where messages live
    anon = client(settings)
    assert "sign in" in anon.get("/os/").text.lower()
    assert anon.post("/os/talk/ALL", data={"text": "x"}).headers["location"] == "/os/signin"


def test_sos_reaches_everyone_and_is_taken_then_closed(settings, token, monkeypatch):
    sent = []
    monkeypatch.setattr("jailbird_server.arkos.routes.notify.send", lambda st, title, msg, level="info", **kw: sent.append((title, level)))
    add_people(settings)
    anon = client(settings, "http-legacy")                         # SOS needs no sign-in, and works on the old listener
    assert anon.post("/os/sos", data={"who": "Kit", "where": "north field"}).headers["location"] == "/os/sos?sent=1"
    anon.post("/os/sos", data={"who": "Kit", "where": "north field"})          # a double press is one call
    assert sent == [("ARK SOS: Kit", "critical")]
    with session(settings) as s:
        call = s.exec(select(SosCall)).one()
        assert s.exec(select(Message).where(Message.channel == "EMERGENCY")).one().text == "SOS at north field"
    ada = sign_in(client(settings), "Ada", "1234")
    for path in ("/os/", "/os/stores", "/os/log", "/os/ask"):      # the banner is on every page
        assert "SOS: SOMEONE NEEDS HELP" in ada.get(path).text, path
    assert "SOS from Kit" in ada.get("/os/").text
    k = f"sos:{call.id}"
    assert "EVERYONE" in ada.get("/os/alerts").text
    assert post(ada, "/os/alerts/take", key=k).status_code == 303
    assert "Ada is responding" in ada.get("/os/alerts").text
    assert post(ada, "/os/alerts/close", key=k).status_code == 303
    assert "SOS: SOMEONE NEEDS HELP" not in ada.get("/os/").text
    with session(settings) as s:
        assert s.get(SosCall, call.id).closed_by == "Ada"
        assert "All clear" in s.exec(select(Message).order_by(Message.at.desc())).first().text
    g = client(settings).get("/v1/admin/os/alerts", headers=token).json()
    assert g["counts"]["sos"] == 0


def test_needs_someone_is_told_once_then_escalates_then_forgotten(settings):
    add_people(settings)
    out = []
    send = lambda title, message, level: out.append((title, level, message))   # noqa: E731
    cfg = {"on_call": "Sam", "escalate_minutes": 10}
    t0 = utcnow()
    with session(settings) as s:
        people.leave(s, "Jo", "Creek", t0 - timedelta(minutes=30))
        s.commit()
        assert board.notify_new(s, settings, cfg, {}, send, now=t0) == {"new": 1, "escalated": 0}
        s.commit()
        assert out[0][0] == "ARK: Jo is overdue" and out[0][1] == "action" and "For: Sam" in out[0][2]
        assert board.notify_new(s, settings, cfg, {}, send, now=t0 + timedelta(minutes=5)) == {"new": 0, "escalated": 0}
        s.commit()
        assert board.notify_new(s, settings, cfg, {}, send, now=t0 + timedelta(minutes=11)) == {"new": 0, "escalated": 1}
        s.commit()
        assert out[1][1] == "critical" and "For: everyone" in out[1][2]
        assert board.notify_new(s, settings, cfg, {}, send, now=t0 + timedelta(minutes=30)) == {"new": 0, "escalated": 0}
        s.commit()
        g = board.gather(s, cfg, {}, now=t0 + timedelta(minutes=30))
        item = g["items"][0]
        assert item["escalated"] and item["minutes"] == 30
        board.ack(s, item["key"], "Ada")
        s.commit()
        item = board.gather(s, cfg, {}, now=t0 + timedelta(minutes=31))["items"][0]
        assert item["acked_by"] == "Ada" and not item["escalated"]
        people.back(s, "Jo")
        s.commit()
        assert board.gather(s, cfg, {})["items"] == []
        s.commit()
        assert s.exec(select(AlertState)).all() == []              # gone means forgotten: a recurrence starts fresh
        with pytest.raises(ValueError):
            board.ack(s, item["key"], "Ada")


def test_admin_api_settings_log_and_counters(settings, token):
    c = client(settings)
    assert c.get("/v1/admin/os/home").status_code == 401
    today = core.local_today()
    day_one = (today - timedelta(days=146)).isoformat()
    rain = (today - timedelta(days=6)).isoformat()
    r = c.post("/v1/admin/os/settings", headers=token,
               json={"site_name": "Bear Run", "day_one": day_one, "counters": {"Rain": rain, "Gone": rain}, "on_call": "Sam",
                     "places": ["Barn", "Gate"], "grace_minutes": 20})
    assert r.status_code == 200 and r.json()["day_one"] == day_one and r.json()["places"] == ["Barn", "Gate"]
    assert c.post("/v1/admin/os/settings", headers=token, json={"counters": {"Gone": None}}).json()["counters"] == {"Rain": rain}
    assert c.post("/v1/admin/os/settings", headers=token, json={"day_one": "soon"}).status_code == 422
    assert Settings.load(settings.data_dir).arkos["site_name"] == "Bear Run"
    home = c.get("/v1/admin/os/home", headers=token).json()
    assert home["day"] == 147 and home["site"]["state"] == "all ok" and home["site_name"] == "Bear Run"
    assert [p["title"] for p in home["panels"]] == ["PEOPLE", "MESSAGES", "SITE", "STORES", "ASK", "DAY LOG"]
    log = c.post("/v1/admin/os/log", headers=token, json={"who": "Lee", "text": "creek fence mended"}).json()
    assert log["day"] == 147 and log["since"] == [["Rain", 6]] and log["notes"][0]["who"] == "Lee"
    page = c.get("/os/log").text
    assert "DAY 147" in page and "creek fence mended" in page
    assert ("<strike>||||</strike>" in page) == (today.day >= 5)
    old = c.get("/v1/admin/os/log", params={"day": (today - timedelta(days=1)).isoformat()}, headers=token).json()
    assert old["day"] == 146 and old["notes"] == [] and old["is_today"] is False and old["next"] == today.isoformat()
    assert c.get("/v1/admin/os/log", params={"day": "nope"}, headers=token).status_code == 422
    assert "DAY 146" in c.get("/os/log", params={"day": old["date"]}).text
    # people through the admin API: the PIN never comes back and never reaches the audit log
    p = c.post("/v1/admin/os/people", headers=token, json={"name": "Sam", "level": "admin", "pin": "246810"}).json()
    assert p["has_pin"] is True and "pin" not in p
    assert c.post("/v1/admin/os/people", headers=token, json={"name": "Kit", "level": "full"}).status_code == 422
    audit = c.get("/v1/admin/audit", params={"action": "arkos.person"}, headers=token).json()
    assert "246810" not in str(audit) and audit[0]["detail"]["pin_changed"] is True
    assert c.post("/v1/admin/os/messages", headers=token, json={"channel": "ALL", "sender": "Ezra", "text": "hi"}).status_code == 200
    assert c.get("/v1/admin/os/messages", headers=token).json()["messages"][0]["sender"] == "Ezra"
    assert c.post("/v1/admin/os/messages", headers=token, json={"channel": "nope", "sender": "x", "text": "x"}).status_code == 422


def test_mcp_tools_registered():
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    want = {"arkos_home", "arkos_network", "arkos_log_read", "arkos_log_add", "arkos_settings", "arkos_people",
            "arkos_person_set", "arkos_trip", "arkos_messages", "arkos_message_send", "arkos_alerts", "arkos_alert_ack",
            "arkos_stores", "arkos_stock_item_set", "arkos_stock_log", "arkos_stock_history", "arkos_upkeep",
            "arkos_upkeep_set", "arkos_events", "arkos_event_add", "arkos_sensors", "arkos_sensor_set", "arkos_ask",
            "arkos_library_status", "arkos_library_index", "backend_backup", "backend_backups"}
    assert want <= names
