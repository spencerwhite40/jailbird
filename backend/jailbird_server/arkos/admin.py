"""The admin API for ARKOS (/v1/admin/os/*): the same data the screens show, plus the things only an admin does
(people, sensors, settings, the library index, backups). The Command Center and the MCP server use it.
Also the one endpoint sensor boards call: POST /v1/reading."""
from __future__ import annotations

from typing import Any, Callable, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlmodel import select

from ..config import Settings
from ..db import session
from ..models import Person, Sensor, SosCall, StockItem, UpkeepJob, utcnow
from . import auth, backup, board, core, library, messages, people, sensors, stores, upkeep

SETTING_KEYS = ("site_name", "day_one", "on_call", "on_watch", "places", "grace_minutes", "escalate_minutes",
                "stores_by_name", "library_dirs", "model", "backup_dir", "backup_keep")


class NoteIn(BaseModel):
    who: str = Field(min_length=1, max_length=core.MAX_WHO)
    text: str = Field(min_length=1, max_length=core.MAX_NOTE)


class OsSettingsIn(BaseModel):
    site_name: Optional[str] = Field(default=None, max_length=40)
    day_one: Optional[str] = Field(default=None, description="YYYY-MM-DD: day 1 of the day log")
    counters: Optional[dict[str, Optional[str]]] = None
    on_call: Optional[str] = Field(default=None, max_length=24)
    on_watch: Optional[str] = Field(default=None, max_length=24)
    places: Optional[list[str]] = Field(default=None, max_length=12)
    grace_minutes: Optional[int] = Field(default=None, ge=0, le=720)
    escalate_minutes: Optional[int] = Field(default=None, ge=1, le=720)
    stores_by_name: Optional[bool] = None
    library_dirs: Optional[list[str]] = Field(default=None, max_length=20)
    model: Optional[dict[str, Any]] = Field(default=None, description='{"url": "http://127.0.0.1:8081", "name": "..."}; {} turns it off')
    backup_dir: Optional[str] = Field(default=None, max_length=400)
    backup_keep: Optional[int] = Field(default=None, ge=1, le=365)


class PersonIn(BaseModel):
    name: str = Field(min_length=1, max_length=24)
    level: Optional[str] = None
    pin: Optional[str] = Field(default=None, max_length=12)
    family: Optional[bool] = None
    active: Optional[bool] = None


class MessageIn(BaseModel):
    channel: str = Field(min_length=1, max_length=80)
    sender: str = Field(min_length=1, max_length=24)
    text: str = Field(min_length=1, max_length=messages.MAX_TEXT)


class TripIn(BaseModel):
    person: str = Field(min_length=1, max_length=24)
    action: str = Field(pattern="^(leave|back|later)$")
    place: str = Field(default="", max_length=40)
    back_by: str = Field(default="", max_length=5, description="HH:MM local time")
    with_whom: str = Field(default="", max_length=40)


class AckIn(BaseModel):
    key: str = Field(min_length=1, max_length=120)
    who: str = Field(min_length=1, max_length=24)
    close: bool = False


class ItemIn(BaseModel):
    name: str = Field(default="", max_length=40)
    item_id: Optional[str] = None
    category: Optional[str] = None
    unit: Optional[str] = None
    shelf: Optional[str] = None
    par: Optional[float] = None
    expires: Optional[str] = None
    active: Optional[bool] = None


class StockLogIn(BaseModel):
    item: str = Field(min_length=1, max_length=40, description="item id or exact name")
    kind: str = Field(pattern="^(use|add|count)$")
    qty: float
    who: str = Field(default="", max_length=24)
    confirm: bool = False


class JobIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    every_days: Optional[int] = None
    last_done: Optional[str] = None
    note: Optional[str] = None
    active: Optional[bool] = None
    done_by: Optional[str] = Field(default=None, max_length=24, description="set to mark the job done today")


class EventIn(BaseModel):
    kind: str = Field(default="event", pattern="^(event|repair|upkeep)$")
    title: str = Field(min_length=1, max_length=80)
    text: str = Field(default="", max_length=2000)
    equipment: str = Field(default="", max_length=40)
    who: str = Field(default="", max_length=24)


class SensorIn(BaseModel):
    key: str = Field(min_length=1, max_length=40)
    name: Optional[str] = None
    area: Optional[str] = None
    unit: Optional[str] = None
    low: Optional[float] = None
    high: Optional[float] = None
    stale_minutes: Optional[int] = None
    depletes: Optional[bool] = None
    active: Optional[bool] = None
    new_token: bool = False


class ReadingIn(BaseModel):
    key: Optional[str] = Field(default=None, max_length=40)
    value: Optional[float] = None
    token: Optional[str] = Field(default=None, max_length=80)
    readings: Optional[list[dict[str, Any]]] = Field(default=None, max_length=64)


def register(app: FastAPI, settings: Settings, admin: Callable, audit: Callable) -> None:
    def cfg() -> dict:
        return Settings.load(settings.data_dir).arkos or {}

    def alert_cfg() -> dict:
        return Settings.load(settings.data_dir).alerts

    def bad(e: Exception):
        raise HTTPException(422, str(e))

    # ---- sensor boards (both listeners; each sensor has its own token)
    @app.post("/v1/reading")
    def reading(body: ReadingIn, x_sensor_token: str = Header(default="")):
        rows = body.readings if body.readings is not None else [{"key": body.key, "value": body.value, "token": body.token}]
        if not rows:
            raise HTTPException(422, "no readings")
        n = 0
        with session(settings) as s:
            for r in rows:
                try:
                    sensors.record(s, str(r.get("key") or ""), str(r.get("token") or x_sensor_token), float(r.get("value")))
                    n += 1
                except PermissionError:
                    raise HTTPException(401, "unknown sensor or wrong token")
                except (TypeError, ValueError):
                    raise HTTPException(422, "each reading needs a key and a numeric value")
            s.commit()
        return {"ok": True, "recorded": n}

    # ---- home, network, day log, settings
    @app.get("/v1/admin/os/home")
    def os_home(actor: str = Depends(admin)):
        with session(settings) as s:
            out = {**core.home(s, cfg(), alert_cfg(), None, "open"), "settings": cfg()}
            s.commit()
            return out

    @app.get("/v1/admin/os/network")
    def os_network(actor: str = Depends(admin)):
        with session(settings) as s:
            return core.network(s, alert_cfg())

    @app.get("/v1/admin/os/log")
    def os_log(day: Optional[str] = Query(default=None, max_length=10), actor: str = Depends(admin)):
        if day and not core.parse_day(day):
            raise HTTPException(422, "day must be YYYY-MM-DD")
        with session(settings) as s:
            return core.daylog(s, cfg(), core.parse_day(day))

    @app.post("/v1/admin/os/log")
    def os_log_add(body: NoteIn, actor: str = Depends(admin)):
        with session(settings) as s:
            try:
                n = core.add_note(s, body.who, body.text, actor)
            except ValueError as e:
                bad(e)
            audit(s, actor, "arkos.log.add", None, who=n.who)
            s.commit()
            return core.daylog(s, cfg())

    @app.post("/v1/admin/os/settings")
    def os_settings(body: OsSettingsIn, actor: str = Depends(admin)):
        st = Settings.load(settings.data_dir)
        cur = dict(st.arkos or {})
        data = body.model_dump(exclude_none=True)
        if "day_one" in data and not core.parse_day(data["day_one"]):
            raise HTTPException(422, "day_one must be YYYY-MM-DD")
        counters = data.pop("counters", None)
        for k in SETTING_KEYS:
            if k in data:
                cur[k] = data[k].strip() if isinstance(data[k], str) else data[k]
        if body.counters is not None:
            have = dict(cur.get("counters") or {})
            for name, when in body.counters.items():
                name = " ".join(name.split())[:24]
                if when is None:
                    have.pop(name, None)
                elif not core.parse_day(when):
                    raise HTTPException(422, f"counter {name!r}: date must be YYYY-MM-DD")
                elif name:
                    have[name] = when
            cur["counters"] = have
        st.arkos = cur
        st.save()
        with session(settings) as s:
            safe = {k: ("set" if k == "model" else v) for k, v in data.items()}
            audit(s, actor, "arkos.settings", None, **safe, **({"counters": counters} if counters else {}))
            s.commit()
        return cur

    # ---- people, trips, messages, open items
    @app.get("/v1/admin/os/people")
    def os_people(actor: str = Depends(admin)):
        with session(settings) as s:
            return {"people": [people.view(p) for p in s.exec(select(Person).order_by(Person.name))],
                    "board": people.board(s, cfg())}

    @app.post("/v1/admin/os/people")
    def os_person_set(body: PersonIn, actor: str = Depends(admin)):
        with session(settings) as s:
            try:
                p = people.set_person(s, body.name, body.level, body.pin, body.family, body.active)
            except ValueError as e:
                bad(e)
            audit(s, actor, "arkos.person.set", p.id, name=p.name, level=p.level, pin_changed=body.pin is not None)
            s.commit()
            return people.view(p)

    @app.post("/v1/admin/os/trip")
    def os_trip(body: TripIn, actor: str = Depends(admin)):
        with session(settings) as s:
            try:
                if body.action == "leave":
                    people.leave(s, body.person, body.place, people.parse_back_by(body.back_by), body.with_whom)
                elif body.action == "back":
                    people.back(s, body.person)
                else:
                    people.extend(s, body.person)
            except ValueError as e:
                bad(e)
            audit(s, actor, f"arkos.{body.action}", None, person=body.person)
            s.commit()
            return people.board(s, cfg())

    @app.get("/v1/admin/os/messages")
    def os_messages(channel: str = Query(default="ALL", max_length=80), limit: int = Query(default=50, ge=1, le=500),
                    actor: str = Depends(admin)):
        with session(settings) as s:
            return {"channel": channel, "messages": messages.read(s, channel, limit)}

    @app.post("/v1/admin/os/messages")
    def os_message_send(body: MessageIn, actor: str = Depends(admin)):
        if body.channel not in messages.CHANNELS and not body.channel.startswith("dm:"):
            raise HTTPException(422, f"channel is one of {', '.join(messages.CHANNELS)} or dm:<a>|<b>")
        with session(settings) as s:
            try:
                m = messages.post(s, body.channel, body.sender, body.text)
            except ValueError as e:
                bad(e)
            audit(s, actor, "arkos.message", None, channel=body.channel, sender=m.sender)
            s.commit()
            return {"id": m.id}

    @app.get("/v1/admin/os/alerts")
    def os_alerts(actor: str = Depends(admin)):
        with session(settings) as s:
            g = board.gather(s, cfg(), alert_cfg())
            s.commit()
            return g

    @app.post("/v1/admin/os/alerts")
    def os_alert_ack(body: AckIn, actor: str = Depends(admin)):
        with session(settings) as s:
            board.gather(s, cfg(), alert_cfg())
            s.flush()
            try:
                board.ack(s, body.key, body.who)
            except ValueError as e:
                raise HTTPException(404, str(e))
            if body.close and body.key.startswith("sos:"):
                call = s.get(SosCall, body.key[4:])
                if call and call.closed_at is None:
                    call.closed_by, call.closed_at = body.who, utcnow()
                    s.add(call)
                    messages.post(s, "EMERGENCY", body.who, f"All clear: SOS from {call.who} is closed")
            audit(s, actor, "arkos.alert.close" if body.close else "arkos.alert.take", None, key=body.key, who=body.who)
            s.commit()
            return board.gather(s, cfg(), alert_cfg(), remember=False)

    # ---- stores
    def _item(s, ref: str) -> StockItem:
        it = s.get(StockItem, ref) or s.exec(select(StockItem).where(StockItem.name == ref, StockItem.active == True)).first()  # noqa: E712
        if it is None:
            raise HTTPException(404, f"no item {ref!r}")
        return it

    @app.get("/v1/admin/os/stores")
    def os_stores(category: Optional[str] = None, shelf: Optional[str] = None, actor: str = Depends(admin)):
        with session(settings) as s:
            return {"summary": stores.summary(s), "items": stores.all_status(s, category=category, shelf=shelf)}

    @app.post("/v1/admin/os/stores/item")
    def os_item_set(body: ItemIn, actor: str = Depends(admin)):
        with session(settings) as s:
            try:
                it = stores.set_item(s, body.name, body.category, body.unit, body.shelf, body.par, body.expires, body.active,
                                     body.item_id)
            except ValueError as e:
                bad(e)
            audit(s, actor, "arkos.stock.item", it.id, name=it.name)
            s.commit()
            now = utcnow()
            return stores.status(it, stores.events_for(s, it.id), now, now.astimezone().date())

    @app.post("/v1/admin/os/stores/log")
    def os_stock_log(body: StockLogIn, actor: str = Depends(admin)):
        with session(settings) as s:
            it = _item(s, body.item)
            try:
                stores.log(s, it.id, body.kind, body.qty, body.who, body.confirm)
            except stores.OverShelf as e:
                raise HTTPException(409, str(e))
            except ValueError as e:
                bad(e)
            audit(s, actor, f"arkos.stock.{body.kind}", it.id, qty=body.qty, who=body.who)
            s.commit()
            now = utcnow()
            return stores.status(it, stores.events_for(s, it.id), now, now.astimezone().date())

    @app.get("/v1/admin/os/stores/history")
    def os_stock_history(item: Optional[str] = None, limit: int = Query(default=100, ge=1, le=1000), actor: str = Depends(admin)):
        with session(settings) as s:
            return stores.history(s, _item(s, item).id if item else None, limit, True)

    # ---- upkeep, events
    @app.get("/v1/admin/os/upkeep")
    def os_upkeep(actor: str = Depends(admin)):
        with session(settings) as s:
            return upkeep.jobs(s, utcnow().astimezone().date())

    @app.post("/v1/admin/os/upkeep")
    def os_upkeep_set(body: JobIn, actor: str = Depends(admin)):
        with session(settings) as s:
            today = utcnow().astimezone().date()
            try:
                j = upkeep.set_job(s, body.name, body.every_days, body.last_done, body.note, body.active)
                s.flush()
                if body.done_by:
                    upkeep.done(s, j.id, body.done_by, today)
            except ValueError as e:
                bad(e)
            audit(s, actor, "arkos.upkeep.done" if body.done_by else "arkos.upkeep.set", j.id, name=j.name)
            s.commit()
            return upkeep.jobs(s, today)

    @app.get("/v1/admin/os/events")
    def os_events(limit: int = Query(default=100, ge=1, le=1000), kind: Optional[str] = None,
                  equipment: Optional[str] = None, actor: str = Depends(admin)):
        with session(settings) as s:
            return upkeep.events(s, limit, kind, equipment)

    @app.post("/v1/admin/os/events")
    def os_event_add(body: EventIn, actor: str = Depends(admin)):
        with session(settings) as s:
            try:
                e = upkeep.add_event(s, body.kind, body.title, body.text, body.equipment, body.who)
            except ValueError as err:
                bad(err)
            audit(s, actor, "arkos.event", None, title=e.title)
            s.commit()
            return {"id": e.id}

    # ---- sensors
    @app.get("/v1/admin/os/sensors")
    def os_sensors(actor: str = Depends(admin)):
        with session(settings) as s:
            return sensors.view(s)

    @app.post("/v1/admin/os/sensors")
    def os_sensor_set(body: SensorIn, actor: str = Depends(admin)):
        with session(settings) as s:
            try:
                sn, token = sensors.set_sensor(s, body.key, body.name, body.area, body.unit, body.low, body.high,
                                               body.stale_minutes, body.depletes, body.active, body.new_token)
            except ValueError as e:
                bad(e)
            audit(s, actor, "arkos.sensor.set", sn.id, key=sn.key, new_token=token is not None)
            s.commit()
            out = {"key": sn.key, "name": sn.name, "area": sn.area, "unit": sn.unit, "low": sn.low, "high": sn.high,
                   "stale_minutes": sn.stale_minutes, "depletes": sn.depletes, "active": sn.active}
            if token:
                out["token"] = token
                out["token_note"] = "shown once: put it on the sensor board (header X-Sensor-Token)"
            return out

    # ---- ask and the library
    @app.get("/v1/admin/os/ask")
    def os_ask(q: str = Query(min_length=1, max_length=300), actor: str = Depends(admin)):
        with session(settings) as s:
            return library.ask(settings, s, q)

    @app.get("/v1/admin/os/library")
    def os_library_status(actor: str = Depends(admin)):
        return library.status(settings)

    @app.post("/v1/admin/os/library/index")
    def os_library_index(full: bool = False, actor: str = Depends(admin)):
        out = library.index(settings, full=full)
        with session(settings) as s:
            audit(s, actor, "arkos.library.index", None, **{k: out[k] for k in ("documents", "added", "updated", "removed")})
            s.commit()
        return out

    # ---- backups
    @app.get("/v1/admin/backup")
    def backups(actor: str = Depends(admin)):
        return backup.listing(settings)

    @app.post("/v1/admin/backup")
    def backup_now(actor: str = Depends(admin)):
        try:
            out = backup.run(settings)
        except (RuntimeError, OSError) as e:
            raise HTTPException(500, str(e))
        with session(settings) as s:
            audit(s, actor, "backup.run", None, folder=out["folder"], copied_to=out["copied_to"], copy_error=out["copy_error"])
            s.commit()
        return out
