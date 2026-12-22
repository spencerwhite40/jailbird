"""ARKOS: upkeep, the event log, sensor readings, Ask and the library, backups, and the scheduled jobs."""
import json
import sqlite3
from datetime import timedelta

import httpx
import pytest
from sqlmodel import select

from arkos_helpers import assert_basic, client, post, sign_in
from jailbird_server import scheduler, security
from jailbird_server.arkos import backup, board, library, people, sensors, upkeep
from jailbird_server.cli import _new_token, main
from jailbird_server.config import Settings
from jailbird_server.db import session
from jailbird_server.models import Person, Reading, Schedule, SiteEvent, utcnow
from jailbird_server.tls import ensure_certs


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    return {"Authorization": f"Bearer {_new_token(settings, 'test')}"}


def test_upkeep_and_event_log(settings, token):
    with session(settings) as s:
        people.set_person(s, "Sam", "admin", "123456")
        people.set_person(s, "Ada", "full", "1234")
        s.commit()
    today = utcnow().astimezone().date()
    api = client(settings)
    jobs = api.post("/v1/admin/os/upkeep", headers=token, json={"name": "Water filter", "every_days": 30,
                    "last_done": (today - timedelta(days=40)).isoformat()}).json()
    assert jobs[0]["overdue"] and jobs[0]["due_in_days"] == -10
    api.post("/v1/admin/os/upkeep", headers=token, json={"name": "Generator oil", "every_days": 90, "last_done": today.isoformat()})
    assert api.post("/v1/admin/os/upkeep", headers=token, json={"name": "x", "every_days": 0}).status_code == 422
    ada = sign_in(client(settings), "Ada", "1234")
    page = ada.get("/os/upkeep").text
    assert "10 d overdue" in page and "in 90 d" in page and "NEW JOB" not in page      # only an admin adds jobs
    assert "Upkeep due: Water filter" in ada.get("/os/alerts").text
    assert post(ada, "/os/upkeep/new", name="Chimney", every="365").status_code == 400
    job_id = jobs[0]["id"]
    assert post(ada, "/os/upkeep/done", job=job_id).status_code == 303
    with session(settings) as s:
        assert upkeep.jobs(s, today)[0]["name"] == "Water filter" and upkeep.jobs(s, today)[0]["due_in_days"] == 30
        ev = s.exec(select(SiteEvent)).one()
        assert ev.kind == "upkeep" and ev.title == "Water filter" and ev.who == "Ada"
    sam = sign_in(client(settings), "Sam", "123456")
    assert post(sam, "/os/upkeep/new", name="Chimney", every="365").status_code == 303
    assert post(sam, "/os/upkeep/new", name="Bad", every="often").status_code == 400
    assert "never done" in sam.get("/os/upkeep").text
    assert post(ada, "/os/events", kind="repair", title="Generator would not start", equipment="generator",
                text="Fuel valve was shut. Opened it; started on the second try.").status_code == 303
    assert post(ada, "/os/events", kind="repair", title="").status_code == 400
    assert post(ada, "/os/events", kind="upkeep", title="x").status_code == 400         # upkeep lines come from DONE
    page = ada.get("/os/events").text
    assert "Generator would not start (generator)" in page and "Fuel valve was shut" in page
    evs = api.get("/v1/admin/os/events", headers=token, params={"kind": "repair"}).json()
    assert len(evs) == 1 and evs[0]["who"] == "Ada"
    log = ada.get("/os/log").text                       # the day log fills itself from what happened
    assert "Repair" in log and "Generator would not start" in log and "Upkeep" in log
    site = ada.get("/os/site").text
    assert "No sensors report yet" in site and "Chimney" in site and "Generator would not start" in site
    assert_basic(site)


def test_sensors_token_states_days_left(settings, token):
    api = client(settings)
    made = api.post("/v1/admin/os/sensors", headers=token, json={"key": "Water.Tank", "name": "Water tank", "area": "water",
                    "unit": "gal", "low": 300, "stale_minutes": 30, "depletes": True}).json()
    tok = made["token"]
    assert made["key"] == "water.tank" and len(tok) > 20
    again = api.post("/v1/admin/os/sensors", headers=token, json={"key": "water.tank", "high": 2600}).json()
    assert "token" not in again                          # shown once
    assert api.post("/v1/admin/os/sensors", headers=token, json={"key": "bad key!"}).status_code == 422
    assert api.post("/v1/admin/os/sensors", headers=token, json={"key": "x", "area": "moon"}).status_code == 422
    shed = api.post("/v1/admin/os/sensors", headers=token, json={"key": "shed.temp", "name": "Battery shed", "area": "temp",
                    "unit": "F", "low": 35, "high": 95}).json()["token"]
    board_ = client(settings, "http-legacy")             # a sensor board may be an old device or a bare microcontroller
    assert board_.post("/v1/reading", json={"key": "water.tank", "value": 1450}).status_code == 401
    assert board_.post("/v1/reading", json={"key": "water.tank", "value": 1450}, headers={"X-Sensor-Token": "wrong"}).status_code == 401
    assert board_.post("/v1/reading", json={"key": "nope", "value": 1}, headers={"X-Sensor-Token": tok}).status_code == 401
    assert board_.post("/v1/reading", json={"key": "water.tank", "value": "wet"}, headers={"X-Sensor-Token": tok}).status_code == 422
    r = board_.post("/v1/reading", json={"readings": [{"key": "water.tank", "value": 1450, "token": tok},
                                                      {"key": "shed.temp", "value": 101, "token": shed}]})
    assert r.json() == {"ok": True, "recorded": 2}
    view = {v["key"]: v for v in api.get("/v1/admin/os/sensors", headers=token).json()}
    assert view["water.tank"]["state"] == "ok" and view["water.tank"]["text"] == "1450 gal" and view["water.tank"]["days_left"] is None
    assert view["shed.temp"]["state"] == "high"
    alerts = api.get("/v1/admin/os/alerts", headers=token).json()
    assert alerts["counts"]["needs"] == 1 and alerts["items"][0]["title"] == "Battery shed high"
    home = api.get("/os/").text
    assert "1 needs someone" in home and "Battery shed high" in home
    site = api.get("/os/site").text
    assert "WATER" in site and "1450 gal" in site and "HIGH" in site
    assert_basic(site)
    now = utcnow()
    with session(settings) as s:                         # a week of a tank falling 100 gal a day
        sn = next(x for x in s.exec(select(sensors.Sensor)) if x.key == "water.tank")
        for r in s.exec(select(Reading).where(Reading.sensor_id == sn.id)):
            s.delete(r)
        for d in range(6, -1, -1):
            s.add(Reading(sensor_id=sn.id, value=900 + 100 * d, at=now - timedelta(days=d, minutes=1)))
        s.add(Reading(sensor_id=sn.id, value=1, at=now - timedelta(days=500)))
        s.commit()
        v = next(x for x in sensors.view(s, now) if x["key"] == "water.tank")
        assert v["value"] == 900 and v["days_left"] == 9.0
        later = next(x for x in sensors.view(s, now + timedelta(hours=2)) if x["key"] == "water.tank")
        assert later["state"] == "stale" and later["days_left"] is None      # an old number is not trusted for a forecast
        g = board.gather(s, {}, {}, now=now + timedelta(hours=2), remember=False)
        assert any(i["title"] == "Water tank: no reading" and i["level"] == "note" for i in g["items"])
        assert sensors.prune(s, now) == 1
        s.commit()
    api.post("/v1/admin/os/sensors", headers=token, json={"key": "shed.temp", "new_token": True})
    assert board_.post("/v1/reading", json={"key": "shed.temp", "value": 70}, headers={"X-Sensor-Token": shed}).status_code == 401


LIB = {
    "water/disinfection.md": "# Emergency water disinfection\n\nFilter out grit first.\n\n## Boiling\n\nBring water to a rolling boil "
                             "for one minute, then let it cool covered.\n\n## Bleach\n\nUse unscented household bleach.",
    "power/generator.txt": "Generator no-start chart\n\nCheck the fuel valve is open, then the tank level, then the starting battery, "
                           "then the spark plug.",
    "manual.html": "<html><head><style>p{color:red}</style><script>alert(1)</script></head><body><h1>Wood stove</h1>"
                   "<p>Keep 36 inches of clearance to combustibles &amp; clean the chimney yearly.</p></body></html>",
    "skip.bin": "not indexed",
}


def make_library(settings):
    root = settings.data_dir / "library"
    for rel, text in LIB.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return root


def test_library_index_search_and_ask(settings, token):
    api = client(settings)
    assert api.get("/v1/admin/os/library", headers=token).json()["documents"] == 0
    assert "NOT IN THE LIBRARY" in api.get("/os/ask", params={"q": "how do I boil water"}).text
    root = make_library(settings)
    out = api.post("/v1/admin/os/library/index", headers=token).json()
    assert out["documents"] == 3 and out["added"] == 3 and out["passages"] >= 4 and out["missing_folders"] == []
    assert api.post("/v1/admin/os/library/index", headers=token).json()["added"] == 0      # nothing changed: nothing redone
    hits = library.search(settings, "how long do I boil water?")
    assert hits and hits[0]["heading"] == "Boiling" and "rolling boil" in hits[0]["text"] and hits[0]["source"] == "disinfection.md"
    stove = library.search(settings, "chimney clearance")
    assert stove[0]["title"] == "Wood stove" and "alert(1)" not in stove[0]["text"] and "&" in stove[0]["text"]
    assert library.search(settings, "zzzz qqqq") == [] and library.search(settings, "?!") == []
    assert library.search(settings, 'boil" OR 1=1 --')[0]["heading"] == "Boiling"         # punctuation is not query syntax
    page = api.get("/os/ask", params={"q": "boil water"}).text
    assert "WHAT THE LIBRARY SAYS" in page and "rolling boil" in page and "OPEN THE PAGE" in page
    assert_basic(page)
    doc = api.get(f"/os/library/{hits[0]['doc_id']}").text
    assert "Emergency water disinfection" in doc and "Bleach" in doc
    assert_basic(doc)
    assert api.get("/os/library/9999").status_code == 404
    # the site's own history answers "has this happened before"
    api.post("/v1/admin/os/events", headers=token, json={"kind": "repair", "title": "Generator would not start",
             "text": "Fuel valve was shut.", "equipment": "generator", "who": "Ada"})
    r = api.get("/v1/admin/os/ask", headers=token, params={"q": "generator will not start"}).json()
    assert r["passages"][0]["kind"] == "site" and "Fuel valve was shut" in r["passages"][0]["text"]
    assert any(p["kind"] == "library" for p in r["passages"]) and r["careful"] is True and r["answered_by"] == "search only"
    assert "safety topic" in api.get("/os/ask", params={"q": "generator will not start"}).text
    # changed and removed files are picked up
    (root / "power/generator.txt").write_text("Generator no-start chart\n\nFirst check the oil level sensor.")
    (root / "manual.html").unlink()
    out = library.index(settings)
    assert out["updated"] == 1 and out["removed"] == 1 and out["documents"] == 2
    assert library.search(settings, "chimney") == [] and "oil level" in library.search(settings, "generator oil")[0]["text"]
    assert library.index(settings, full=True)["added"] == 2


def test_a_local_model_answers_only_from_the_passages(settings):
    make_library(settings)
    library.index(settings)
    seen = {}

    def reply(text, status=200):
        def handler(request: httpx.Request):
            seen["url"], seen["body"] = str(request.url), json.loads(request.content)
            return httpx.Response(status, json={"choices": [{"message": {"content": text}}]})
        return httpx.Client(transport=httpx.MockTransport(handler))

    st = Settings.load(settings.data_dir)
    st.arkos = {"model": {"url": "http://127.0.0.1:8081/", "name": "small-local"}}
    st.save()
    with session(settings) as s:
        r = library.ask(settings, s, "how long to boil water", reply("Boil for one minute, then cool it covered [1]."))
        assert r["answer"].startswith("Boil for one minute") and r["answered_by"] == "server model (small-local)"
        assert seen["url"] == "http://127.0.0.1:8081/v1/chat/completions"
        prompt = seen["body"]["messages"]
        assert "ONLY the numbered passages" in prompt[0]["content"] and "rolling boil" in prompt[1]["content"]
        assert seen["body"]["temperature"] == 0
        for bad in (reply("NOT IN THE LIBRARY"), reply("anything", 500), reply("")):
            r = library.ask(settings, s, "how long to boil water", bad)
            assert r["answer"] is None and r["answered_by"] == "search only" and r["passages"]     # the passages still stand
        seen.clear()
        r = library.ask(settings, s, "zzzz qqqq", reply("made up"))
        assert r["found"] is False and r["answer"] is None and seen == {}                         # nothing found: the model is not asked


def test_backup_and_restore(settings, token, tmp_path):
    api = client(settings)
    api.post("/v1/admin/os/log", headers=token, json={"who": "Sam", "text": "before the backup"})
    drive = tmp_path / "drive"
    api.post("/v1/admin/os/settings", headers=token, json={"backup_dir": str(drive), "backup_keep": 2})
    out = api.post("/v1/admin/backup", headers=token).json()
    assert out["bytes"] > 0 and out["copied_to"] is None and "not there" in out["copy_error"]      # the drive is unplugged
    drive.mkdir()
    from datetime import datetime
    stamps = [datetime(2027, 1, d, 3, 0, 0) for d in (1, 2, 3)]
    outs = [backup.run(settings, now=t) for t in stamps]
    assert outs[-1]["copied_to"] and (drive / "ark-20270103-030000" / "jailbird.db").exists()
    assert (drive / "ark-20270103-030000" / "settings.json").exists()
    names = [b["name"] for b in api.get("/v1/admin/backup", headers=token).json()]
    assert names == ["ark-20270103-030000", "ark-20270102-030000"]                                 # only the newest two are kept
    assert len(list(drive.glob("ark-*"))) == 2
    api.post("/v1/admin/os/log", headers=token, json={"who": "Sam", "text": "after the backup"})
    assert len(api.get("/v1/admin/os/log", headers=token).json()["notes"]) == 2
    from jailbird_server import db
    db._engines.pop(str(settings.db_path)).dispose()                                               # the server is stopped
    res = backup.restore(settings, drive / "ark-20270103-030000")
    assert res["previous_kept_as"].endswith("before-restore")
    assert [n["text"] for n in client(settings).get("/v1/admin/os/log", headers=token).json()["notes"]] == ["before the backup"]
    with pytest.raises(FileNotFoundError):
        backup.restore(settings, tmp_path / "nowhere")
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "jailbird.db").write_bytes(b"this is not a database at all")
    with pytest.raises((RuntimeError, sqlite3.DatabaseError)):
        backup.restore(settings, bad)


def test_scheduled_jobs_and_cli(settings, token, capsys, monkeypatch):
    api = client(settings)
    h = token
    assert api.post("/v1/admin/schedules", headers=h, json={"kind": "arkos", "every_minutes": 1}).status_code == 200
    assert api.post("/v1/admin/schedules", headers=h, json={"kind": "backup", "every_minutes": 1}).status_code == 422
    assert api.post("/v1/admin/schedules", headers=h, json={"kind": "library", "every_minutes": 360}).status_code == 200
    assert api.post("/v1/admin/schedules", headers=h, json={"kind": "backup", "every_minutes": 1440}).status_code == 200
    sent = []
    monkeypatch.setattr(scheduler, "_notify", lambda st, title, message, level: sent.append((title, level)))
    api.post("/v1/admin/os/people", headers=h, json={"name": "Jo", "level": "full", "pin": "4321"})
    with session(settings) as s:
        people.leave(s, "Jo", "Creek", utcnow() - timedelta(hours=1))
        s.commit()
        jobs = {j.kind: j for j in s.exec(select(Schedule))}
    make_library(settings)
    assert scheduler.run_job(settings, None, jobs["arkos"]) == {"new": 1, "escalated": 0, "readings_dropped": 0}
    assert sent == [("ARK: Jo is overdue", "action")]
    assert scheduler.run_job(settings, None, jobs["library"])["documents"] == 3
    assert scheduler.run_job(settings, None, jobs["backup"])["bytes"] > 0
    d = str(settings.data_dir)
    capsys.readouterr()
    main(["--data", d, "os", "day-one", "2026-07-29"])
    main(["--data", d, "os", "site-name", "Bear Run"])
    main(["--data", d, "os", "person", "Sam", "--level", "admin", "--pin", "123456", "--family"])
    main(["--data", d, "os", "person", "Guest", "--level", "simple"])
    main(["--data", d, "os", "people"])
    out = capsys.readouterr().out
    assert '"day_one": "2026-07-29"' in out and "saved: Sam (admin)" in out and "Guest" in out and "123456" not in out.split("saved")[1]
    with pytest.raises(SystemExit):
        main(["--data", d, "os", "person", "Kit", "--level", "admin", "--pin", "1234"])
    with pytest.raises(SystemExit):
        main(["--data", d, "os", "day-one", "tomorrow"])
    main(["--data", d, "os", "person", "Guest", "--remove"])
    with session(settings) as s:
        assert s.exec(select(Person).where(Person.name == "Guest")).one().active is False
        assert s.exec(select(Person).where(Person.name == "Sam")).one().family is True
    main(["--data", d, "backup"])
    main(["--data", d, "library", "index"])
    main(["--data", d, "library", "status"])
    out = capsys.readouterr().out
    assert '"documents": 3' in out and "ark-" in out
    main(["--data", d, "schedules", "defaults"])
    out = capsys.readouterr().out
    assert "kept  arkos" in out and "added alerts every 15 min" in out
