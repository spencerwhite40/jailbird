"""ARKOS stores: quantities are derived from use, add and count events and never overwritten."""
from datetime import timedelta

import pytest
from sqlmodel import select

from arkos_helpers import client, post, sign_in
from jailbird_server import security
from jailbird_server.arkos import people, stores
from jailbird_server.cli import _new_token
from jailbird_server.db import session
from jailbird_server.models import StockEvent, utcnow
from jailbird_server.tls import ensure_certs


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    return {"Authorization": f"Bearer {_new_token(settings, 'test')}"}


def ev(s, item, kind, qty, days_ago=0.0, who="Ada"):
    s.add(StockEvent(item_id=item.id, kind=kind, qty=qty, who=who, at=utcnow() - timedelta(days=days_ago)))


def test_quantity_is_derived_and_days_left_waits_for_history(settings):
    client(settings)
    now = utcnow()
    today = now.astimezone().date()
    with session(settings) as s:
        rice = stores.set_item(s, "Rice", "food", "lb", "a2", par=100, expires=(today + timedelta(days=30)).isoformat())
        salt = stores.set_item(s, "Salt", "food", "lb", "A1", par=20)
        s.flush()
        assert rice.shelf == "A2"
        ev(s, rice, "add", 50, 40)
        ev(s, rice, "use", 10, 39)
        ev(s, rice, "count", 200, 30)          # a count replaces everything before it
        ev(s, rice, "use", 30, 20)
        ev(s, rice, "use", 30, 10)
        ev(s, rice, "add", 40, 5)
        ev(s, salt, "count", 25, 3)
        ev(s, salt, "use", 1, 2)               # two days of history: no days-left figure yet
        s.commit()
        now = utcnow()
        st = stores.status(rice, stores.events_for(s, rice.id), now, today)
        assert st["have"] == 180 and st["have_text"] == "180 lb" and st["low"] is False
        assert st["expiring"] is True and st["expires_in_days"] == 30
        assert st["counted_days"] == 30
        assert st["days_left"] == 90           # 60 lb used in the last 30 days = 2 a day; 180 / 2
        sst = stores.status(salt, stores.events_for(s, salt.id), now, today)
        assert sst["have"] == 24 and sst["days_left"] is None and sst["enough_history"] is False
        sm = stores.summary(s)
        food = sm["categories"][0]
        assert food["category"] == "food" and food["items"] == 2 and food["first_out"] == "Rice" and food["days_left"] == 90
        assert food["oldest_count_days"] == 30 and sm["shelves"] == ["A1", "A2"] and sm["low"] == []
        assert [r["name"] for r in sm["expiring"]] == ["Rice"]
        with pytest.raises(ValueError):
            stores.set_item(s, "Nails", "hardware")
        with pytest.raises(ValueError):
            stores.set_item(s, "Nails")                         # a new item needs a category
        with pytest.raises(ValueError):
            stores.log(s, rice.id, "use", 0, "Ada")
        with pytest.raises(stores.OverShelf):
            stores.log(s, rice.id, "use", 500, "Ada")
        stores.log(s, rice.id, "use", 500, "Ada", confirm=True)  # allowed once confirmed
        s.commit()
        st = stores.status(rice, stores.events_for(s, rice.id), utcnow(), today)
        assert st["have"] == -320 and st["out"] and st["low"]


def test_undo_rules(settings):
    client(settings)
    with session(settings) as s:
        oil = stores.set_item(s, "Lamp oil", "fuel", "qt", "C1", par=4)
        s.flush()
        stores.log(s, oil.id, "count", 6, "Ada")
        e = stores.log(s, oil.id, "use", 2, "Ada")
        s.commit()
        assert stores.on_hand(stores.events_for(s, oil.id)) == 4
        with pytest.raises(ValueError):
            stores.undo(s, e.id, "Jo")                           # only whoever entered it
        with pytest.raises(ValueError):
            stores.undo(s, e.id, "Ada", now=utcnow() + timedelta(minutes=6))   # only the last five minutes
        stores.undo(s, e.id, "Jo", is_admin=True, now=utcnow() + timedelta(hours=3))   # an admin can, any time
        s.commit()
        assert stores.on_hand(stores.events_for(s, oil.id)) == 6
        with pytest.raises(ValueError):
            stores.undo(s, e.id, "Ada")                          # already undone
        assert s.exec(select(StockEvent)).all().__len__() == 2   # the undone row is kept, marked, not deleted


def test_storehouse_screens_end_to_end(settings, token):
    with session(settings) as s:
        people.set_person(s, "Ada", "full", "1234")
        people.set_person(s, "Guest", "simple")
        s.commit()
    anon = client(settings, "http-legacy")
    assert anon.get("/os/stores/new").status_code == 303        # adding needs a sign-in
    c = sign_in(client(settings, "http-legacy"), "Ada", "1234")
    assert post(c, "/os/stores/new", name="Flour", category="food", unit="lb", shelf="a3", par="80", qty="60").status_code == 303
    assert post(c, "/os/stores/new", name="Flour", category="food").status_code == 400        # no duplicates
    assert post(c, "/os/stores/new", name="Bad", category="food", par="lots").status_code == 400
    assert post(c, "/os/stores/new", name="AA cells", category="parts", unit="", shelf="D1", par="12", qty="20").status_code == 303
    with session(settings) as s:
        flour = next(r for r in stores.all_status(s) if r["name"] == "Flour")
    home = c.get("/os/").text
    assert "1 low" in home and "Flour" in home
    st = c.get("/os/stores").text
    assert "FOOD" in st and "PARTS" in st and "LOW" in st and "not enough history" in st and "oldest count today" in st
    assert "Flour" in c.get("/os/stores/c/food").text and c.get("/os/stores/c/hats").status_code == 404
    assert "Flour" in c.get("/os/stores/use").text              # the quick list
    assert "A3" in c.get("/os/stores/find", params={"q": "flo"}).text
    assert "AA cells" in c.get("/os/stores/find", params={"q": "d1"}).text     # a shelf code finds its items
    # anyone at home may record what they took, signed in or not (here: not), and it is written down as unsigned
    item = f"/os/stores/item/{flour['id']}"
    assert anon.post("/os/stores/log", data={"item": flour["id"], "kind": "use", "qty": "5"}).status_code == 303
    assert anon.post("/os/stores/log", data={"item": flour["id"], "kind": "add", "qty": "5"}).headers["location"] == "/os/signin"
    assert post(c, "/os/stores/log", item=flour["id"], kind="use", qty="2,5").status_code == 303   # a comma is a decimal point
    assert post(c, "/os/stores/log", item=flour["id"], kind="use", qty="some").status_code == 400
    r = post(c, "/os/stores/log", item=flour["id"], kind="use", qty="500")
    assert r.status_code == 409 and "more than the shelf holds" in r.text and "YES, TAKE 500" in r.text
    page = c.get(item).text
    assert "52.5 lb" in page and "UNDO" in page and "no history yet" in page
    hist = client(settings).get("/v1/admin/os/stores/history", headers=token, params={"item": "Flour"}).json()
    assert [h["kind"] for h in hist] == ["use", "use", "count"] and hist[0]["who"] == "Ada" and hist[1]["who"] == ""
    assert post(c, "/os/stores/undo", event=hist[0]["id"], item=flour["id"]).status_code == 303
    assert "55 lb" in c.get(item).text
    # count a shelf: empty boxes are skipped, a bad number saves nothing
    assert "COUNT WHICH SHELF" in c.get("/os/stores/count").text
    assert "COUNT SHELF A3" in c.get("/os/stores/count", params={"shelf": "a3"}).text
    assert post(c, "/os/stores/count", shelf="A3", **{f"q_{flour['id']}": "lots"}).status_code == 400
    assert post(c, "/os/stores/count", shelf="A3", **{f"q_{flour['id']}": "90"}).status_code == 303
    assert "90 lb" in c.get(item).text and "1 low" not in c.get("/os/").text
    assert "Flour" in c.get("/os/stores/history").text and "Ada" in c.get("/os/stores/history").text
    # logging without names is a site setting
    client(settings).post("/v1/admin/os/settings", headers=token, json={"stores_by_name": False})
    post(c, "/os/stores/log", item=flour["id"], kind="use", qty="1")
    with session(settings) as s:
        assert s.exec(select(StockEvent).order_by(StockEvent.at.desc())).first().who == ""
    guest = sign_in(client(settings), "Guest")
    assert guest.get("/os/stores").status_code == 303 and guest.post("/os/stores/log", data={"item": flour["id"], "qty": "1"}).status_code == 303
    with session(settings) as s:                                 # the simple level cannot touch the records
        assert stores.on_hand(stores.events_for(s, flour["id"])) == 89


def test_stores_admin_api(settings, token):
    c = client(settings)
    h = token
    r = c.post("/v1/admin/os/stores/item", headers=h, json={"name": "Propane cyl", "category": "fuel", "unit": "", "shelf": "yard", "par": 2})
    assert r.status_code == 200 and r.json()["shelf"] == "YARD" and r.json()["have"] == 0
    assert c.post("/v1/admin/os/stores/item", headers=h, json={"name": "Thing", "category": "hats"}).status_code == 422
    assert c.post("/v1/admin/os/stores/log", headers=h, json={"item": "Propane cyl", "kind": "count", "qty": 3, "who": "Sam"}).json()["have"] == 3
    assert c.post("/v1/admin/os/stores/log", headers=h, json={"item": "Propane cyl", "kind": "use", "qty": 9}).status_code == 409
    assert c.post("/v1/admin/os/stores/log", headers=h, json={"item": "Propane cyl", "kind": "use", "qty": 2}).json()["low"] is True
    assert c.post("/v1/admin/os/stores/log", headers=h, json={"item": "nope", "kind": "use", "qty": 1}).status_code == 404
    out = c.get("/v1/admin/os/stores", headers=h, params={"category": "fuel"}).json()
    assert out["summary"]["low"][0]["name"] == "Propane cyl" and len(out["items"]) == 1
    alerts = c.get("/v1/admin/os/alerts", headers=h).json()
    assert alerts["items"][0]["level"] == "note" and "Propane cyl low" in alerts["items"][0]["title"]
    r = c.post("/v1/admin/os/stores/item", headers=h, json={"name": "Propane cyl", "active": False})
    assert r.status_code == 200 and c.get("/v1/admin/os/stores", headers=h).json()["items"] == []
