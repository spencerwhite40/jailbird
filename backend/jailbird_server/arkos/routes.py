"""ARKOS routes for people on a device: /os/* on both listeners. The home-network guard is the gate. Reading is open
to anyone at home; writing needs a signed-in person (or, until the first person is added, a typed name).
The admin API for the same data is arkos/admin.py."""
from __future__ import annotations

from datetime import timedelta
from typing import Callable, Optional
from urllib.parse import parse_qs, unquote

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import select

from .. import notify
from ..config import Settings
from ..db import session
from ..models import Person, SosCall, StockItem, utcnow
from . import auth, board, core, html, library, messages, people, sensors, stores, upkeep
from .util import aware, clean

MAX_FORM = 16_384


def register(app: FastAPI, settings: Settings, audit: Callable, master: bytes) -> None:
    def cfg() -> dict:
        return Settings.load(settings.data_dir).arkos or {}

    def alert_cfg() -> dict:
        return Settings.load(settings.data_dir).alerts

    async def read_form(request: Request) -> dict[str, str]:
        raw = await request.body()
        if len(raw) > MAX_FORM:
            raise HTTPException(413)
        return {k: v[0] for k, v in parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True).items()}

    class Visit:
        """Who is asking, and the frame every page is drawn in."""
        def __init__(self, request: Request, s, form: dict[str, str] | None = None):
            self.s, self.request, self.form = s, request, form or {}
            self.cookie = request.cookies.get(auth.COOKIE)
            self.ident = auth.identify(s, master, self.cookie, self.form.get("who"))
            self.addr = request.client.host if request.client else "?"
            self.person: Optional[Person] = s.get(Person, self.ident.person_id) if self.ident and self.ident.person_id else None
            if self.person and (self.person.last_seen is None or utcnow() - aware(self.person.last_seen) > timedelta(seconds=60)):
                self.person.last_seen = utcnow()
                s.add(self.person)
            c = cfg()
            log_day = core.day_number(core.parse_day(c.get("day_one")), core.local_today())
            level = self.ident.level if self.ident else "none"
            name = self.ident.name if self.ident and self.ident.person_id else None
            self.ctx = html.Ctx(
                day=f"DAY {log_day}" if log_day else "DAY -", who=name, level=level,
                key=auth.form_key(master, self.cookie) if self.person else "",
                theme="day" if request.cookies.get("ark_theme") == "day" else "night",
                sos=len(board.open_sos(s)), out=bool(name and people.open_trip(s, name)))
            html.use_theme(self.ctx.theme)

        @property
        def name(self) -> str:
            return self.ident.name if self.ident else ""

        @property
        def family(self) -> bool:
            return bool(self.person and self.person.family)

        def check_key(self) -> None:
            if self.person and self.form.get("k") != auth.form_key(master, self.cookie):
                raise HTTPException(403, "this form is out of date: go back and reload the page")

        def actor(self) -> str:
            return f"os:{self.name or self.addr}"

    def to(path: str) -> RedirectResponse:
        return RedirectResponse(path, status_code=303)

    def need_writer(v: Visit):
        """None when this visitor may write; otherwise where to send them."""
        if v.ident is None:
            return to("/os/signin")
        if not v.ident.can_write:
            return to("/os/")
        v.check_key()
        return None

    def page(text: str, status: int = 200) -> HTMLResponse:
        return HTMLResponse(text, status_code=status)

    # ------------------------------------------------------------ home, sign-in, theme
    @app.get("/os", include_in_schema=False)
    def os_root():
        return RedirectResponse("/os/", status_code=302)

    @app.get("/os/", response_class=HTMLResponse)
    def os_home(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            h = core.home(s, cfg(), alert_cfg(), v.ctx.who, v.ctx.level, v.family)
            s.commit()
            return html.simple_home(v.ctx, h) if v.ctx.level == "simple" else html.home(v.ctx, h)

    def _names(s) -> list[tuple[str, str]]:
        return [(p.name, p.level) for p in s.exec(select(Person).where(Person.active == True).order_by(Person.name))]  # noqa: E712

    @app.get("/os/signin", response_class=HTMLResponse)
    def os_signin(request: Request, name: Optional[str] = Query(default=None, max_length=24)):
        with session(settings) as s:
            v = Visit(request, s)
            names = _names(s)
            picked = name if name and any(n == name for n, _ in names) else ""
            person = s.exec(select(Person).where(Person.name == picked)).first() if picked else None
            if person and person.level == "simple" and person.pin_hash is None:
                r = to("/os/")
                r.set_cookie(auth.COOKIE, auth.make_cookie(master, person.id), max_age=auth.SESSION_DAYS * 86400, httponly=True,
                             samesite="lax", path="/os")
                return r
            return html.signin(v.ctx, names, None, picked)

    @app.post("/os/signin")
    async def os_signin_post(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s)
            person = s.exec(select(Person).where(Person.name == form.get("name", ""), Person.active == True)).first()  # noqa: E712
            if person is None:
                return page(html.signin(v.ctx, _names(s), "Pick a name first."), 400)
            ok, why = auth.check_pin(s, person, form.get("pin", ""))
            audit(s, f"os:{v.addr}", "arkos.signin" if ok else "arkos.signin.failed", person.id, name=person.name)
            s.commit()
            if not ok:
                return page(html.signin(v.ctx, _names(s), why, person.name), 403)
            r = to("/os/")
            r.set_cookie(auth.COOKIE, auth.make_cookie(master, person.id), max_age=auth.SESSION_DAYS * 86400, httponly=True,
                         samesite="lax", path="/os")
            return r

    @app.get("/os/signout")
    def os_signout():
        r = to("/os/signin")
        r.delete_cookie(auth.COOKIE, path="/os")
        return r

    @app.get("/os/theme")
    def os_theme(request: Request):
        now_day = request.cookies.get("ark_theme") == "day"
        r = to("/os/")
        r.set_cookie("ark_theme", "night" if now_day else "day", max_age=400 * 86400, path="/os")
        return r

    # ------------------------------------------------------------ people
    @app.get("/os/people", response_class=HTMLResponse)
    def os_people(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            out = html.people(v.ctx, people.board(s, cfg()))
            s.commit()
            return out

    @app.get("/os/leave", response_class=HTMLResponse)
    def os_leave(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            if v.ident is None:
                return to("/os/signin")
            default = (utcnow().astimezone() + timedelta(hours=2)).strftime("%H:00")
            return html.leave(v.ctx, people.board(s, cfg())["places"], None, default)

    @app.post("/os/leave")
    async def os_leave_post(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            bad = need_writer(v)
            if bad:
                return bad
            place = form.get("other") if (form.get("place") in (None, "", "Other") or form.get("other")) else form.get("place")
            try:
                if v.ident.level == "open" and not clean(form.get("who"), 24):
                    raise ValueError("type your name")
                t = people.leave(s, v.name, place or "", people.parse_back_by(form.get("back_by", "")), form.get("with", ""))
            except ValueError as e:
                return page(html.leave(v.ctx, people.board(s, cfg())["places"], str(e), form.get("back_by", "")), 400)
            audit(s, v.actor(), "arkos.leave", None, place=t.place)
            s.commit()
        return to("/os/people")

    def _trip_action(kind: str):
        async def handler(request: Request):
            form = await read_form(request) if request.method == "POST" else {}
            with session(settings) as s:
                v = Visit(request, s, form)
                if request.method == "GET":
                    if v.ident is None:
                        return to("/os/signin")
                    word = "I AM BACK" if kind == "back" else "ONE MORE HOUR"
                    body = html.box(word, html.form(v.ctx, f"/os/{kind}", "", word, ask_name=True))
                    return page(html.page(v.ctx, "ARK people", "ARK://people", body, refresh=None))
                bad = need_writer(v)
                if bad:
                    return bad
                (people.back if kind == "back" else people.extend)(s, v.name)
                audit(s, v.actor(), f"arkos.{kind}", None)
                s.commit()
            return to("/os/people")
        return handler

    app.add_api_route("/os/back", _trip_action("back"), methods=["GET", "POST"], response_class=HTMLResponse)
    app.add_api_route("/os/later", _trip_action("later"), methods=["GET", "POST"], response_class=HTMLResponse)

    # ------------------------------------------------------------ messages
    @app.get("/os/talk", response_class=HTMLResponse)
    def os_talk(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            return html.talk(v.ctx, messages.channels_for(s, v.ctx.who, v.ctx.level, v.family))

    def _chan(v: Visit, chan: str) -> tuple[str, str]:
        chan = unquote(chan)
        if not messages.can_read(chan, v.ctx.who, v.ctx.level, v.family):
            raise HTTPException(404)
        label = chan if not chan.startswith("dm:") else next((n for n in chan[3:].split("|") if n != v.ctx.who), chan)
        return chan, label

    @app.get("/os/talk/{chan:path}", response_class=HTMLResponse)
    def os_channel(chan: str, request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            chan, label = _chan(v, chan)
            if v.ctx.who:
                messages.mark_read(s, v.ctx.who, chan)
            can = v.ident is not None and messages.can_post(chan, v.ctx.who, v.ctx.level, v.family)
            out = html.channel(v.ctx, label, chan, messages.read(s, chan), can, None)
            s.commit()
            return out

    @app.post("/os/talk/{chan:path}")
    async def os_channel_post(chan: str, request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            if v.ident is None:
                return to("/os/signin")
            v.check_key()
            chan, label = _chan(v, chan)
            if not messages.can_post(chan, v.ctx.who, v.ctx.level, v.family):
                raise HTTPException(403)
            try:
                if v.ident.level == "open" and not clean(form.get("who"), 24):
                    raise ValueError("type your name")
                messages.post(s, chan, v.name, form.get("text", ""))
            except ValueError as e:
                return page(html.channel(v.ctx, label, chan, messages.read(s, chan), True, str(e)), 400)
            if v.ctx.who:
                messages.mark_read(s, v.ctx.who, chan)
            s.commit()
        return to(str(request.url.path))

    # ------------------------------------------------------------ SOS and open items
    @app.get("/os/sos", response_class=HTMLResponse)
    def os_sos(request: Request, sent: int = 0):
        with session(settings) as s:
            return html.sos(Visit(request, s).ctx, sent=bool(sent))

    @app.post("/os/sos")
    async def os_sos_post(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            v.check_key()
            who = v.ctx.who or clean(form.get("who"), 24) or f"someone at {v.addr}"
            where = clean(form.get("where"), 60)
            recent = s.exec(select(SosCall).where(SosCall.who == who, SosCall.closed_at == None,  # noqa: E711
                                                  SosCall.at >= utcnow() - timedelta(minutes=2))).first()
            if recent is None:                      # a double press is one call
                s.add(SosCall(who=who, where_text=where, source=v.addr))
                messages.post(s, "EMERGENCY", who, "SOS" + (f" at {where}" if where else ""))
                audit(s, f"os:{who}", "arkos.sos", None, where=where)
                s.commit()
                try:
                    notify.send(settings, f"ARK SOS: {who}", f"{who} needs help" + (f" at {where}" if where else ""), "critical")
                except Exception:
                    pass                            # the call is recorded and on every screen whatever the channel does
        return to("/os/sos?sent=1")

    @app.get("/os/alerts", response_class=HTMLResponse)
    def os_alerts(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            g = board.gather(s, cfg(), alert_cfg())
            s.commit()
            return html.alerts(v.ctx, g)

    @app.post("/os/alerts/{what}")
    async def os_alert_act(what: str, request: Request):
        if what not in ("take", "close"):
            raise HTTPException(404)
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            bad = need_writer(v)
            if bad:
                return bad
            key = form.get("key", "")
            board.gather(s, cfg(), alert_cfg())
            s.flush()
            try:
                if what == "take":
                    board.ack(s, key, v.name)
                elif key.startswith("sos:"):
                    call = s.get(SosCall, key[4:])
                    if call and call.closed_at is None:
                        call.closed_by, call.closed_at = v.name, utcnow()
                        s.add(call)
                        messages.post(s, "EMERGENCY", v.name, f"All clear: SOS from {call.who} is closed")
                audit(s, v.actor(), f"arkos.alert.{what}", None, key=key)
            except ValueError:
                pass
            s.commit()
        return to("/os/alerts")

    # ------------------------------------------------------------ stores
    def by_name() -> bool:
        return bool(cfg().get("stores_by_name", True))

    def no_simple(v: Visit):
        return to("/os/") if v.ctx.level == "simple" else None

    @app.get("/os/stores", response_class=HTMLResponse)
    def os_stores(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            return no_simple(v) or html.stores(v.ctx, stores.summary(s))

    @app.get("/os/stores/c/{category}", response_class=HTMLResponse)
    def os_stores_cat(category: str, request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            if category not in stores.CATEGORIES:
                raise HTTPException(404)
            return no_simple(v) or html.stock_table(v.ctx, category.upper(), stores.all_status(s, category=category))

    def _item_page(v: Visit, s, item_id: str, err: str | None = None, confirm_qty: str = "", status: int = 200):
        it = s.get(StockItem, item_id)
        if it is None or not it.active:
            raise HTTPException(404)
        now = utcnow()
        st = stores.status(it, stores.events_for(s, it.id), now, now.astimezone().date())
        return page(html.stock_item(v.ctx, st, stores.history(s, it.id, 20, by_name()), err, confirm_qty), status)

    @app.get("/os/stores/item/{item_id}", response_class=HTMLResponse)
    def os_stores_item(item_id: str, request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            return no_simple(v) or _item_page(v, s, item_id)

    @app.get("/os/stores/use", response_class=HTMLResponse)
    def os_stores_use(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            return no_simple(v) or html.stock_quick(v.ctx, stores.frequent(s))

    @app.post("/os/stores/log")
    async def os_stores_log(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            kind, item_id = form.get("kind", "use"), form.get("item", "")
            if kind == "use":                       # anyone at home may record what they took
                if v.ctx.level == "simple":
                    return to("/os/")
                v.check_key()
            else:
                bad = need_writer(v)
                if bad:
                    return bad
            who = v.name if by_name() else ""
            try:
                qty = float(form.get("qty", "").replace(",", "."))
                stores.log(s, item_id, kind, qty, who, confirm=form.get("confirm") == "1")
            except stores.OverShelf as e:
                return _item_page(v, s, item_id, str(e), form.get("qty", ""), 409)
            except ValueError as e:
                return _item_page(v, s, item_id, "Enter an amount as a number." if "float" in str(e) else str(e), status=400)
            audit(s, v.actor(), f"arkos.stock.{kind}", item_id, qty=qty)
            s.commit()
        return to(f"/os/stores/item/{item_id}")

    @app.post("/os/stores/undo")
    async def os_stores_undo(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            bad = need_writer(v)
            if bad:
                return bad
            item_id = form.get("item", "")
            try:
                stores.undo(s, form.get("event", ""), v.name if by_name() else "", is_admin=v.ident.level == "admin")
            except ValueError as e:
                return _item_page(v, s, item_id, str(e), status=400)
            audit(s, v.actor(), "arkos.stock.undo", item_id)
            s.commit()
        return to(f"/os/stores/item/{item_id}")

    @app.get("/os/stores/new", response_class=HTMLResponse)
    def os_stores_new(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            if v.ident is None or not v.ident.can_write:
                return to("/os/signin")
            return html.stock_new(v.ctx, stores.CATEGORIES, None)

    @app.post("/os/stores/new")
    async def os_stores_new_post(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            bad = need_writer(v)
            if bad:
                return bad
            try:
                if s.exec(select(StockItem).where(StockItem.name == clean(form.get("name"), 40), StockItem.active == True)).first():  # noqa: E712
                    raise ValueError("there is already an item with that name")
                par = float(form["par"].replace(",", ".")) if form.get("par") else None
                qty = float(form["qty"].replace(",", ".")) if form.get("qty") else None
                it = stores.set_item(s, form.get("name", ""), form.get("category"), form.get("unit", ""), form.get("shelf", ""),
                                     par, form.get("expires", ""))
                s.flush()
                if qty is not None:
                    stores.log(s, it.id, "count", qty, v.name if by_name() else "")
            except ValueError as e:
                s.rollback()
                return page(html.stock_new(v.ctx, stores.CATEGORIES, "Par and amount are numbers." if "float" in str(e) else str(e)), 400)
            audit(s, v.actor(), "arkos.stock.item", it.id, name=it.name)
            s.commit()
            return to(f"/os/stores/item/{it.id}")

    @app.get("/os/stores/count", response_class=HTMLResponse)
    def os_stores_count(request: Request, shelf: Optional[str] = Query(default=None, max_length=12)):
        with session(settings) as s:
            v = Visit(request, s)
            if v.ident is None or not v.ident.can_write:
                return to("/os/signin")
            sm = stores.summary(s)
            rows = stores.all_status(s, shelf=shelf) if shelf else []
            return html.stock_count(v.ctx, sm["shelves"], shelf.upper() if shelf else None, rows, None)

    @app.post("/os/stores/count")
    async def os_stores_count_post(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            bad = need_writer(v)
            if bad:
                return bad
            shelf = form.get("shelf", "")
            n = 0
            try:
                for k, val in form.items():
                    if k.startswith("q_") and val.strip():
                        stores.log(s, k[2:], "count", float(val.replace(",", ".")), v.name if by_name() else "")
                        n += 1
            except ValueError:
                s.rollback()
                return page(html.stock_count(v.ctx, stores.summary(s)["shelves"], shelf, stores.all_status(s, shelf=shelf),
                                             "Every amount must be a number. Nothing was saved."), 400)
            audit(s, v.actor(), "arkos.stock.count", None, shelf=shelf, items=n)
            s.commit()
        return to("/os/stores")

    @app.get("/os/stores/history", response_class=HTMLResponse)
    def os_stores_history(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            return no_simple(v) or html.stock_history(v.ctx, stores.history(s, None, 200, by_name()))

    @app.get("/os/stores/find", response_class=HTMLResponse)
    def os_stores_find(request: Request, q: str = Query(default="", max_length=40)):
        with session(settings) as s:
            v = Visit(request, s)
            return no_simple(v) or html.stock_find(v.ctx, clean(q, 40), stores.find(s, q) if q else [])

    # ------------------------------------------------------------ ask
    @app.get("/os/ask", response_class=HTMLResponse)
    def os_ask(request: Request, q: str = Query(default="", max_length=300)):
        with session(settings) as s:
            v = Visit(request, s)
            r = library.ask(settings, s, q) if clean(q, 300) else None
            return html.ask(v.ctx, r, library.status(settings))

    @app.get("/os/library/{doc_id}", response_class=HTMLResponse)
    def os_library(doc_id: int, request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            d = library.document(settings, doc_id)
            if d is None:
                raise HTTPException(404)
            return html.library_doc(v.ctx, d)

    # ------------------------------------------------------------ site
    @app.get("/os/site", response_class=HTMLResponse)
    def os_site(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            today = utcnow().astimezone().date()
            return no_simple(v) or html.site(v.ctx, sensors.view(s), core.network(s, alert_cfg()), upkeep.jobs(s, today),
                                              upkeep.events(s, 5))

    @app.get("/os/network", response_class=HTMLResponse)
    def os_network(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            return html.network(v.ctx, core.network(s, alert_cfg()))

    @app.get("/os/upkeep", response_class=HTMLResponse)
    def os_upkeep(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            return no_simple(v) or html.upkeep(v.ctx, upkeep.jobs(s, utcnow().astimezone().date()), None)

    @app.post("/os/upkeep/{what}")
    async def os_upkeep_act(what: str, request: Request):
        if what not in ("done", "new"):
            raise HTTPException(404)
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            bad = need_writer(v)
            if bad:
                return bad
            today = utcnow().astimezone().date()
            try:
                if what == "done":
                    upkeep.done(s, form.get("job", ""), v.name, today)
                else:
                    if not v.ident.is_admin:
                        raise ValueError("only an admin adds upkeep jobs")
                    upkeep.set_job(s, form.get("name", ""), int(form.get("every") or 30))
            except ValueError as e:
                s.rollback()
                msg = "How often is a number of days." if "int()" in str(e) else str(e)
                return page(html.upkeep(v.ctx, upkeep.jobs(s, today), msg), 400)
            audit(s, v.actor(), f"arkos.upkeep.{what}", form.get("job") or form.get("name"))
            s.commit()
        return to("/os/upkeep")

    @app.get("/os/events", response_class=HTMLResponse)
    def os_events(request: Request):
        with session(settings) as s:
            v = Visit(request, s)
            return no_simple(v) or html.events(v.ctx, upkeep.events(s, 100), None)

    @app.post("/os/events")
    async def os_events_post(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            bad = need_writer(v)
            if bad:
                return bad
            try:
                kind = form.get("kind", "event")
                if kind not in ("event", "repair"):
                    raise ValueError("kind is event or repair")
                upkeep.add_event(s, kind, form.get("title", ""), form.get("text", ""), form.get("equipment", ""), v.name)
            except ValueError as e:
                return page(html.events(v.ctx, upkeep.events(s, 100), str(e)), 400)
            audit(s, v.actor(), "arkos.event", None, title=clean(form.get("title"), 80))
            s.commit()
        return to("/os/events")

    # ------------------------------------------------------------ day log
    @app.get("/os/log", response_class=HTMLResponse)
    def os_log(request: Request, day: Optional[str] = Query(default=None, max_length=10)):
        with session(settings) as s:
            v = Visit(request, s)
            return html.daylog(v.ctx, core.daylog(s, cfg(), core.parse_day(day)))

    @app.post("/os/log")
    async def os_log_add(request: Request):
        form = await read_form(request)
        with session(settings) as s:
            v = Visit(request, s, form)
            bad = need_writer(v)
            if bad:
                return bad
            try:
                if v.ident.level == "open" and not clean(form.get("who"), 24):
                    raise ValueError("a note needs a name and some text")
                core.add_note(s, v.name, form.get("text", ""), f"os:{v.addr}")
            except ValueError as e:
                return page(html.daylog(v.ctx, core.daylog(s, cfg()), str(e)), 400)
            audit(s, v.actor(), "arkos.log.add", None, who=v.name)
            s.commit()
        return to("/os/log")
