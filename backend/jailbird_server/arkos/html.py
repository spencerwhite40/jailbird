"""ARKOS pages at the Basic level.

Rules for this file (docs/ARKOS.md, "Levels"): HTML 4 only. Layout with tables, colour with bgcolor and <font>,
no <script>, no <style>, no CSS layout, no web fonts, no images. Every page must read correctly in a browser from
2010 and in a text browser. Every value that came from a person or a device goes through esc().
The richer levels are added on top later; they never replace this one.
"""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from html import escape as esc
from typing import Any, Iterable, Optional
from urllib.parse import quote

from .util import num

FACE = "Courier New, Courier, monospace"
NIGHT = {"bg": "#050906", "fg": "#33FF66", "dim": "#1FBE4E", "light": "#B4FFC4", "bar": "#125C28", "hot": "#B4FFC4", "hot_fg": "#000000"}
DAY = {"bg": "#F2FFF4", "fg": "#063D14", "dim": "#2E6B3C", "light": "#000000", "bar": "#BFE8C8", "hot": "#063D14", "hot_fg": "#FFFFFF"}
_pal: ContextVar[dict] = ContextVar("arkos_palette", default=NIGHT)


@dataclass
class Ctx:
    day: str = "DAY -"
    who: Optional[str] = None            # signed-in name
    level: str = "none"                  # admin | full | simple | open | none
    key: str = ""                        # form key of the signed-in person
    theme: str = "night"
    sos: int = 0                         # open SOS calls
    needs: int = 0                       # open NEEDS SOMEONE items
    out: bool = False                    # this person is signed out of the house


def use_theme(theme: str) -> None:
    _pal.set(DAY if theme == "day" else NIGHT)


def P(k: str) -> str:
    return _pal.get()[k]


def f(text: str, size: int = 4, color: str | None = None) -> str:
    return f'<font face="{FACE}" size="{size}" color="{color or P("fg")}">{text}</font>'


def e(text: Any, size: int = 4, color: str | None = None) -> str:
    return f(esc(str(text)), size, color)


def a(href: str, text: str, size: int = 4, color: str | None = None) -> str:
    return f'<a href="{esc(href)}">{f(esc(text), size, color or P("light"))}</a>'


def btn(href: str, text: str) -> str:
    return f'{f("[ ", 4, P("dim"))}{a(href, text)}{f(" ]", 4, P("dim"))}'


def gap(h: int = 6) -> str:
    return f'<table border="0" cellpadding="0" cellspacing="0"><tr><td height="{h}"></td></tr></table>'


def box(title: str, inner: str) -> str:
    return (f'<table width="100%" border="1" bordercolor="{P("fg")}" cellpadding="8" cellspacing="0">'
            f'<tr><td bgcolor="{P("bar")}">{e(title, 4, P("light"))}</td></tr><tr><td>{inner}</td></tr></table>{gap()}')


def table(title: str, head: Iterable[str], rows: Iterable[tuple[list[Any], bool]], empty: str = "Nothing here yet.",
          note_rows: dict[int, str] | None = None) -> str:
    head, rows = list(head), list(rows)
    n = max([1, len(head)] + [len(cells) for cells, _ in rows])
    out = (f'<table width="100%" border="1" bordercolor="{P("fg")}" cellpadding="6" cellspacing="0">'
           f'<tr><td colspan="{n}" bgcolor="{P("bar")}">{e(title, 4, P("light"))}</td></tr>')
    if head:
        out += "<tr>" + "".join(f"<td>{e(h, 3, P('dim'))}</td>" for h in head) + "</tr>"
    any_row = False
    for i, (cells, hot) in enumerate(rows):
        any_row = True
        bg = f' bgcolor="{P("hot")}"' if hot else ""
        color = P("hot_fg") if hot else P("fg")
        out += f"<tr{bg}>" + "".join(
            f"<td>{c[5:] if isinstance(c, str) and c.startswith('RAW::') else e(c, 3, color)}</td>" for c in cells) + "</tr>"
        if note_rows and i in note_rows:
            out += f'<tr{bg}><td colspan="{n}">{e(note_rows[i], 3, color)}</td></tr>'
    if not any_row:
        out += f'<tr><td colspan="{n}">{e(empty, 3, P("dim"))}</td></tr>'
    return out + f"</table>{gap()}"


def raw(html: str) -> str:
    return "RAW::" + html


def kv(pairs: Iterable[tuple[str, Any]]) -> str:
    rows = "".join(f'<tr><td align="left">{e(k, 3, P("light"))}</td><td align="right">{e(v, 3)}</td></tr>' for k, v in pairs)
    return f'<table width="100%" border="0" cellpadding="2" cellspacing="0">{rows}</table>'


def field(label: str, name: str, size: int = 12, maxlength: int = 40, value: str = "", kind: str = "text") -> str:
    return (f'{e(label, 3, P("dim"))} <input type="{kind}" name="{esc(name)}" size="{size}" maxlength="{maxlength}" '
            f'value="{esc(value)}"> ')


def choice(label: str, name: str, options: Iterable[str], selected: str = "") -> str:
    opts = "".join(f'<option value="{esc(o)}"{" selected" if o == selected else ""}>{esc(o)}</option>' for o in options)
    return f'{e(label, 3, P("dim"))} <select name="{esc(name)}">{opts}</select> '


def form(ctx: Ctx, action: str, inner: str, submit: str, ask_name: bool = False) -> str:
    """ask_name: in open mode (nobody set up yet) a write is signed with a typed name."""
    hidden = f'<input type="hidden" name="k" value="{esc(ctx.key)}">' if ctx.key else ""
    who = field("Name", "who", 8, 24) if ask_name and ctx.level == "open" else ""
    return (f'<form method="post" action="{esc(action)}"><p>{hidden}{who}{inner}'
            f'<input type="submit" value="{esc(submit)}"></p></form>')


def note(text: str) -> str:
    return f"<p>{e(text, 3, P('light'))}</p>"


def error(text: str | None) -> str:
    if not text:
        return ""
    return (f'<table width="100%" border="0" cellpadding="8" cellspacing="0"><tr><td bgcolor="{P("hot")}">'
            f'{e(text, 4, P("hot_fg"))}</td></tr></table>{gap()}')


def page(ctx: Ctx, title: str, crumb: str, body: str, refresh: int | None = 60, nav: bool = True) -> str:
    use_theme(ctx.theme)
    meta = f'<meta http-equiv="refresh" content="{refresh}">' if refresh else ""
    who = e(ctx.who, 3, P("dim")) + f(" &middot; ", 3, P("dim")) if ctx.who else ""
    right = who + a("/os/log", ctx.day, 3)
    banner = ""
    if ctx.sos:
        banner = (f'<table width="100%" border="0" cellpadding="8" cellspacing="0"><tr><td bgcolor="{P("hot")}" align="center">'
                  f'<a href="/os/alerts">{f("!! SOS: SOMEONE NEEDS HELP !!", 5, P("hot_fg"))}</a></td></tr></table>{gap()}')
    foot = ""
    if nav:
        links = [("/os/", "HOME")]
        if ctx.level != "simple":
            links += [("/os/people", "PEOPLE"), ("/os/talk", "TALK"), ("/os/stores", "STORES"), ("/os/ask", "ASK"),
                      ("/os/site", "SITE")]
        else:
            links += [("/os/talk", "TALK"), ("/os/ask", "READ")]
        foot = "<p>" + " ".join(btn(h, t) for h, t in links) + "</p>"
        foot += "<p>" + btn("/os/sos", "SOS")
        if ctx.level in ("none",):
            foot += " " + btn("/os/signin", "SIGN IN")
        elif ctx.level != "open":
            foot += " " + btn("/os/signout", "SIGN OUT")
        foot += " " + btn("/os/theme", "NIGHT SCREEN" if ctx.theme == "day" else "DAY SCREEN") + "</p>"
    return (
        '<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">\n'
        f'<html><head><meta http-equiv="Content-Type" content="text/html; charset=utf-8">{meta}'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{esc(title)}</title></head>\n"
        f'<body bgcolor="{P("bg")}" text="{P("fg")}" link="{P("light")}" vlink="{P("light")}" alink="{P("fg")}">\n'
        f'<table width="100%" border="0" cellpadding="4" cellspacing="0"><tr><td align="left">{e(crumb, 3, P("dim"))}</td>'
        f'<td align="right">{right}</td></tr></table>\n{banner}{body}\n{foot}</body></html>\n'
    )


def panel(title: str, state: str, line: str, href: str | None, alert: bool = False, dim: bool = False) -> str:
    bg = P("hot") if alert else P("bg")
    fg = P("hot_fg") if alert else (P("dim") if dim else P("fg"))
    sub = P("hot_fg") if alert else (P("dim") if dim else P("light"))
    big = f(esc(state), 6, fg)
    if href and not dim:
        big = f'<a href="{esc(href)}">{big}</a>'
    return (f'<table width="100%" border="1" bordercolor="{P("dim") if dim else P("fg")}" cellpadding="8" cellspacing="0">'
            f'<tr><td bgcolor="{bg}">{e(title, 3, P("hot_fg") if alert else P("dim"))}<br>{big}<br>{e(line, 3, sub)}</td></tr></table>'
            f'{gap()}\n')


# ---------------------------------------------------------------- home
def home(ctx: Ctx, h: dict[str, Any]) -> str:
    body = ""
    for p in h["panels"]:
        body += panel(p["title"], p["state"], p["line"], p["href"], alert=p.get("alert", False), dim=p.get("dim", False))
    acts = []
    if ctx.level in ("admin", "full", "open"):
        acts.append(btn("/os/back", "I AM BACK") if ctx.out else btn("/os/leave", "I AM LEAVING"))
    if h.get("alerts"):
        acts.append(btn("/os/alerts", f"{h['alerts']} OPEN ITEMS"))
    body += "<p>" + " ".join(acts) + "</p>" if acts else ""
    return page(ctx, f"{h['site_name']} home", "ARK://home", body)


def simple_home(ctx: Ctx, h: dict[str, Any]) -> str:
    def big(href, word, line):
        return (f'<table width="100%" border="1" bordercolor="{P("fg")}" cellpadding="18" cellspacing="0"><tr><td align="center">'
                f'<a href="{href}">{f(word, 7, P("fg"))}</a><br>{e(line, 3, P("dim"))}</td></tr></table>{gap(10)}')
    body = big("/os/talk/ALL", "TALK", "message everyone") + big("/os/ask", "READ", "library and first aid")
    body += (f'<table width="100%" border="0" cellpadding="24" cellspacing="0"><tr><td align="center" bgcolor="{P("hot")}">'
             f'<a href="/os/sos">{f("SOS", 7, P("hot_fg"))}</a></td></tr></table>')
    return page(ctx, f"{h['site_name']} home", "ARK://simple", body, nav=False) \
        .replace("</body>", f"<p>{btn('/os/signout', 'SIGN OUT')}</p></body>")


def signin(ctx: Ctx, names: list[tuple[str, str]], err: str | None, selected: str = "") -> str:
    rows = [([raw(a(f"/os/signin?name={quote(n)}", n, 4, P("hot_fg") if n == selected else None)),
              lvl.upper() if lvl != "simple" else "NO PIN / SIMPLE"], n == selected) for n, lvl in names]
    body = error(err) + table("WHO IS USING THIS?", [], rows, "Nobody has been set up yet.")
    if selected:
        body += form(ctx, "/os/signin", f'<input type="hidden" name="name" value="{esc(selected)}">'
                     + field(f"PIN for {selected}", "pin", 8, 12, kind="password"), "SIGN IN")
    return page(ctx, "ARK sign in", "ARK://lock", body, refresh=None)


# ---------------------------------------------------------------- people
def people(ctx: Ctx, b: dict[str, Any]) -> str:
    rows = []
    for r in b["people"]:
        if r["out"]:
            where = f"{r['place']}" + (f" with {r['with']}" if r["with"] else "")
            rows.append(([r["name"], where, f"back {r['back_by']}" + (" OVERDUE" if r["overdue"] else "")], r["overdue"]))
        else:
            rows.append(([r["name"], "in", ""], False))
    body = table(f"PEOPLE = {b['in']} of {b['total']} in", ["WHO", "WHERE", ""], rows, "Nobody has been set up yet.")
    extra = []
    if b["on_watch"]:
        extra.append(("On watch tonight", b["on_watch"]))
    extra.append(("Overdue alarm after", f"{b['grace_minutes']} min"))
    body += box("NOTES", kv(extra))
    if ctx.level in ("admin", "full", "open"):
        body += "<p>" + (btn("/os/back", "I AM BACK") + " " + btn("/os/later", "ONE MORE HOUR") if ctx.out
                         else btn("/os/leave", "I AM LEAVING")) + "</p>"
    return page(ctx, "ARK people", "ARK://people", body)


def leave(ctx: Ctx, places: list[str], err: str | None, back_default: str) -> str:
    inner = (choice("Going to", "place", places + ["Other"]) + field("or", "other", 12, 40) + "<br><br>"
             + field("Back by (HH:MM)", "back_by", 5, 5, back_default) + field("With", "with", 10, 40) + "<br><br>")
    body = error(err) + box("WHERE ARE YOU GOING?", form(ctx, "/os/leave", inner, "GO", ask_name=True))
    body += note("If you are not back by then, plus the grace period, everyone is told.")
    return page(ctx, "ARK leaving", "ARK://leave", body, refresh=None)


# ---------------------------------------------------------------- messages
def talk(ctx: Ctx, chans: list[dict[str, Any]]) -> str:
    def row(c):
        hot = c["new"] > 0
        return ([raw(a("/os/talk/" + quote(c["channel"], safe=""), c["label"], 4, P("hot_fg") if hot else None)),
                 f"{c['new']} new" if hot else "", c["last"]], hot)
    rows = [row(c) for c in chans if not c["direct"]]
    body = table("CHANNELS", [], rows)
    direct = [row(c) for c in chans if c["direct"]]
    if direct:
        body += table("DIRECT", [], direct)
    body += note("Messages are kept on the site server. An admin with access to the server could read them.")
    return page(ctx, "ARK talk", "ARK://talk", body)


def channel(ctx: Ctx, label: str, chan: str, msgs: list[dict[str, Any]], can_post: bool, err: str | None) -> str:
    inner = "".join(f"{e(m['at'] + ' ' + m['sender'], 3, P('dim'))}<br>{e(m['text'], 4, P('light'))}<br><br>" for m in msgs) \
        or e("No messages yet.", 3, P("dim"))
    body = error(err) + box(label, inner)
    if can_post:
        body += form(ctx, "/os/talk/" + quote(chan, safe=""), field("", "text", 28, 500), "SEND", ask_name=True)
    else:
        body += note("Sign in to write here.")
    body += "<p>" + btn("/os/talk", "CHANNELS") + "</p>"
    return page(ctx, f"ARK talk {label}", "ARK://talk", body, refresh=30)


def sos(ctx: Ctx, sent: bool = False) -> str:
    if sent:
        body = box("SOS SENT", e("Everyone on the network has been told. Stay where you are if you can.", 5, P("light")))
        return page(ctx, "ARK SOS", "ARK://sos", body, refresh=None)
    inner = field("Where are you", "where", 20, 60) + "<br><br>"
    hidden = f'<input type="hidden" name="k" value="{esc(ctx.key)}">' if ctx.key else ""
    who = "" if ctx.who else field("Your name", "who", 10, 24) + "<br><br>"
    body = (f'<form method="post" action="/os/sos">{hidden}'
            f'<table width="100%" border="1" bordercolor="{P("fg")}" cellpadding="14" cellspacing="0"><tr><td align="center">'
            f'{e("This tells everyone you need help.", 5, P("light"))}<br><br>{who}{inner}'
            '<input type="submit" value="   SEND SOS   "></td></tr></table></form>'
            f'<p>{btn("/os/", "CANCEL")}</p>')
    body += note("Away from the buildings a phone cannot reach anyone: use the SOS button on your radio.")
    return page(ctx, "ARK SOS", "ARK://sos", body, refresh=None, nav=False)


def alerts(ctx: Ctx, g: dict[str, Any]) -> str:
    words = {"sos": "SOS", "needs": "NEEDS SOMEONE", "note": "NOTE"}
    body = ""
    for level in ("sos", "needs", "note"):
        rows = []
        for it in [i for i in g["items"] if i["level"] == level]:
            cells: list[Any] = [it["title"], it["line"]]
            if level != "note":
                if it["acked_by"]:
                    state = f"{it['acked_by']} has it"
                else:
                    state = f"open {it['minutes']} min" + (" - EVERYONE" if it["escalated"] else "")
                cells.append(state)
                act = ""
                if ctx.level in ("admin", "full", "open") and not it["acked_by"]:
                    act += form(ctx, "/os/alerts/take", f'<input type="hidden" name="key" value="{esc(it["key"])}">', "I HAVE IT",
                                ask_name=True)
                if level == "sos" and ctx.level in ("admin", "full", "open"):
                    act += form(ctx, "/os/alerts/close", f'<input type="hidden" name="key" value="{esc(it["key"])}">', "ALL CLEAR",
                                ask_name=True)
                cells.append(raw(act))
            rows.append((cells, level != "note" and not it["acked_by"]))
        if rows or level != "sos":
            body += table(words[level], [], rows, "None.")
    if g["on_call"]:
        body += note(f"On call: {g['on_call']}. Unanswered items go to everyone after {g['escalate_minutes']} min.")
    return page(ctx, "ARK open items", "ARK://alerts", body, refresh=30)


# ---------------------------------------------------------------- stores
def _age(days: int | None) -> str:
    return "never" if days is None else ("today" if days == 0 else f"{days} d ago")


def _left(r: dict[str, Any]) -> str:
    return f"{r['days_left']} d" if r["days_left"] is not None else "no history yet"


def stores(ctx: Ctx, sm: dict[str, Any]) -> str:
    rows = []
    for c in sm["categories"]:
        left = f"{c['days_left']} d ({c['first_out']} first)" if c["days_left"] is not None else "not enough history"
        flags = ", ".join(x for x in (f"{c['low']} low" if c["low"] else "", f"{c['expiring']} expiring" if c["expiring"] else "") if x)
        counted = "never counted" if c["never_counted"] == c["items"] else f"oldest count {_age(c['oldest_count_days'])}"
        hot = bool(c["low"])
        rows.append(([raw(a("/os/stores/c/" + quote(c["category"]), c["category"].upper(), 3, P("hot_fg") if hot else None)),
                      left, flags, counted], hot))
    body = table("STORES = days left at the current rate of use", ["CATEGORY", "LEFT", "", "COUNTED"], rows,
                 "No items yet. Add the first one.")
    if sm["low"]:
        body += table("LOW", ["ITEM", "HAVE", "PAR", "SHELF"],
                      [([raw(a("/os/stores/item/" + r["id"], r["name"], 3, P("hot_fg"))), r["have_text"], num(r["par"]), r["shelf"]], True)
                       for r in sm["low"]])
    acts = [btn("/os/stores/use", "LOG USE"), btn("/os/stores/find", "FIND")]
    if ctx.level in ("admin", "full", "open"):
        acts += [btn("/os/stores/new", "ADD ITEM"), btn("/os/stores/count", "COUNT"), btn("/os/stores/history", "HISTORY")]
    body += "<p>" + " ".join(acts) + "</p>"
    return page(ctx, "ARK stores", "ARK://stores", body)


def stock_table(ctx: Ctx, title: str, rows: list[dict[str, Any]], crumb: str = "ARK://stores") -> str:
    trs = [([raw(a("/os/stores/item/" + r["id"], r["name"], 3, P("hot_fg") if r["low"] else None)), r["have_text"],
             "" if r["par"] is None else num(r["par"]), r["shelf"], r["expires"] or "", _left(r), _age(r["counted_days"])],
            r["low"]) for r in rows]
    body = table(title, ["ITEM", "HAVE", "PAR", "SHELF", "EXPIRES", "LEFT", "COUNTED"], trs, "Nothing found.")
    body += "<p>" + btn("/os/stores", "STORES") + " " + btn("/os/stores/use", "LOG USE") + "</p>"
    return page(ctx, "ARK stores", crumb, body)


def stock_item(ctx: Ctx, r: dict[str, Any], hist: list[dict[str, Any]], err: str | None, confirm_qty: str = "") -> str:
    facts = [("On hand", r["have_text"]), ("Par level", "-" if r["par"] is None else num(r["par"])), ("Shelf", r["shelf"] or "-"),
             ("Expires", r["expires"] or "-"), ("Lasts", _left(r)), ("Last counted", _age(r["counted_days"]))]
    body = error(err) + box(f"{r['name'].upper()} ({r['category']})", kv(facts))
    item = f'<input type="hidden" name="item" value="{esc(r["id"])}">'
    if confirm_qty:
        body += form(ctx, "/os/stores/log", item + '<input type="hidden" name="kind" value="use"><input type="hidden" name="confirm" '
                     f'value="1"><input type="hidden" name="qty" value="{esc(confirm_qty)}">', f"YES, TAKE {confirm_qty}", ask_name=True)
    body += box("TAKE", form(ctx, "/os/stores/log", item + '<input type="hidden" name="kind" value="use">'
                             + field(f"Amount ({r['unit']})" if r["unit"] else "Amount", "qty", 6, 10), "TAKE", ask_name=True))
    if ctx.level in ("admin", "full", "open"):
        body += box("ADD OR COUNT", form(ctx, "/os/stores/log", item + choice("", "kind", ["add", "count"])
                                         + field("Amount", "qty", 6, 10), "RECORD", ask_name=True))
    rows = []
    for h in hist:
        undo = ""
        if ctx.level in ("admin", "full", "open"):
            undo = form(ctx, "/os/stores/undo", f'<input type="hidden" name="event" value="{esc(h["id"])}">'
                        f'<input type="hidden" name="item" value="{esc(r["id"])}">', "UNDO", ask_name=True)
        rows.append(([h["at"], h["kind"], f"{num(h['qty'])} {h['unit']}".strip(), h["who"], raw(undo)], False))
    body += table("HISTORY", ["WHEN", "", "AMOUNT", "WHO", ""], rows)
    body += "<p>" + btn("/os/stores", "STORES") + "</p>"
    return page(ctx, f"ARK {r['name']}", "ARK://stores", body, refresh=None)


def stock_quick(ctx: Ctx, items: list[Any]) -> str:
    cells = [f'<td align="center" width="33%">{a("/os/stores/item/" + it.id, it.name, 5)}</td>' for it in items]
    rows = "".join("<tr>" + "".join(cells[i:i + 3]) + "</tr>" for i in range(0, len(cells), 3))
    inner = (f'<table width="100%" border="1" bordercolor="{P("fg")}" cellpadding="16" cellspacing="0">{rows}</table>'
             if cells else e("No items yet.", 3, P("dim")))
    body = f"<p>{e('WHAT DID YOU TAKE?', 5)}</p>{inner}{gap()}<p>{btn('/os/stores/find', 'FIND ANOTHER')} {btn('/os/stores', 'STORES')}</p>"
    return page(ctx, "ARK log use", "ARK://stores/use", body, refresh=None)


def stock_new(ctx: Ctx, cats: Iterable[str], err: str | None) -> str:
    inner = (field("Name", "name", 16, 40) + choice("Category", "category", list(cats)) + "<br><br>"
             + field("Unit", "unit", 5, 12) + field("Shelf", "shelf", 5, 12) + field("Par", "par", 5, 10) + "<br><br>"
             + field("Expires (YYYY-MM-DD)", "expires", 10, 10) + field("On hand now", "qty", 6, 10) + "<br><br>")
    body = error(err) + box("NEW ITEM", form(ctx, "/os/stores/new", inner, "ADD ITEM", ask_name=True))
    body += "<p>" + btn("/os/stores", "STORES") + "</p>"
    return page(ctx, "ARK new item", "ARK://stores/new", body, refresh=None)


def stock_count(ctx: Ctx, shelves: list[str], shelf: str | None, rows: list[dict[str, Any]], err: str | None) -> str:
    body = error(err)
    if not shelf:
        body += box("COUNT WHICH SHELF?", " ".join(btn("/os/stores/count?shelf=" + quote(sh), sh) for sh in shelves)
                    or e("No shelves yet: give items a shelf.", 3, P("dim")))
    else:
        inner = "".join(f'{e(r["name"], 4, P("light"))} {e("(now " + r["have_text"] + ")", 3, P("dim"))} '
                        f'<input type="text" name="q_{esc(r["id"])}" size="6" maxlength="10"><br><br>' for r in rows)
        inner += f'<input type="hidden" name="shelf" value="{esc(shelf)}">'
        body += box(f"COUNT SHELF {shelf}", form(ctx, "/os/stores/count", inner, "SAVE COUNT", ask_name=True)
                    if rows else e("Nothing on this shelf.", 3, P("dim")))
        body += note("Leave a box empty to skip that item.")
    body += "<p>" + btn("/os/stores", "STORES") + "</p>"
    return page(ctx, "ARK count", "ARK://stores/count", body, refresh=None)


def stock_history(ctx: Ctx, hist: list[dict[str, Any]]) -> str:
    rows = [([h["at"], h["kind"], h["item"], f"{num(h['qty'])} {h['unit']}".strip(), h["who"]], False) for h in hist]
    body = table("WHO TOOK WHAT", ["WHEN", "", "ITEM", "AMOUNT", "WHO"], rows) + "<p>" + btn("/os/stores", "STORES") + "</p>"
    return page(ctx, "ARK stores history", "ARK://stores/history", body)


def stock_find(ctx: Ctx, q: str, rows: list[dict[str, Any]]) -> str:
    search = f'<form method="get" action="/os/stores/find"><p>{field("Item or shelf", "q", 16, 40, q)}<input type="submit" value="FIND"></p></form>'
    if not q:
        return page(ctx, "ARK find", "ARK://stores/find", search + "<p>" + btn("/os/stores", "STORES") + "</p>", refresh=None)
    page_html = stock_table(ctx, f"FOUND FOR {q.upper()}", rows, "ARK://stores/find")
    return page_html.replace("<table", search + "<table", 2).replace(search + "<table", "<table", 1)


# ---------------------------------------------------------------- ask
def ask(ctx: Ctx, r: dict[str, Any] | None, lib: dict[str, Any]) -> str:
    search = (f'<form method="get" action="/os/ask"><p>{field("", "q", 26, 300, r["question"] if r else "")}'
              '<input type="submit" value="ASK"></p></form>')
    body = search
    if r is None:
        body += note(f"Searches {lib['documents']} documents in the library and the site's own log.")
        return page(ctx, "ARK ask", "ARK://ask", body, refresh=None)

    def passages() -> str:
        out = ""
        for i, p in enumerate(r["passages"], 1):
            head = f"[{i}] {p['title']}" + (f" / {p['heading']}" if p["heading"] else "")
            link = a(f"/os/library/{p['doc_id']}#p{p['n']}", "OPEN THE PAGE", 3) if p["kind"] == "library" else e(p["source"], 3, P("dim"))
            out += f"{e(head, 3, P('dim'))}<br>{e(p['text'], 4, P('light'))}<br>{link}<br><br>"
        return out
    if not r["found"]:
        body += box("NOT IN THE LIBRARY", e("Nothing in the library or the site log matches that. Try other words.", 4, P("light")))
        return page(ctx, "ARK ask", "ARK://ask", body, refresh=None)
    answer = box(f"ANSWER ({r['answered_by']})", e(r["answer"], 4, P("light"))) if r["answer"] else ""
    sources = box("FROM THE LIBRARY" if r["answer"] else "WHAT THE LIBRARY SAYS", passages())
    if r["careful"]:
        body += note("This is a safety topic: read the source pages first. A summary can be wrong.") + sources + answer
    else:
        body += answer + sources
    return page(ctx, "ARK ask", "ARK://ask", body, refresh=None)


def library_doc(ctx: Ctx, d: dict[str, Any]) -> str:
    inner = ""
    for p in d["parts"]:
        head = f"{e(p['heading'], 4, P('fg'))}<br>" if p["heading"] else ""
        inner += f'<a name="p{p["n"]}"></a>{head}{e(p["body"], 4, P("light"))}<br><br>'
    body = box(f"{d['title']} ({d['source']})", inner) + "<p>" + btn("/os/ask", "ASK") + "</p>"
    return page(ctx, d["title"], "ARK://library", body, refresh=None)


# ---------------------------------------------------------------- site
def site(ctx: Ctx, sens: list[dict[str, Any]], net: dict[str, Any], jobs: list[dict[str, Any]], evs: list[dict[str, Any]]) -> str:
    words = {"power": "POWER", "water": "WATER", "temp": "TEMPERATURES", "site": "SITE"}
    body = ""
    for area in ("power", "water", "temp", "site"):
        rows = []
        for sn in [x for x in sens if x["area"] == area]:
            age = "never" if sn["age_minutes"] is None else ("now" if sn["age_minutes"] < 2 else f"{sn['age_minutes']} min ago")
            left = f"{sn['days_left']} d left" if sn["days_left"] is not None else ""
            state = {"ok": "", "low": "LOW", "high": "HIGH", "stale": "NO READING", "never": "NO READING"}[sn["state"]]
            rows.append(([sn["name"], sn["text"], left, age, state], sn["state"] in ("low", "high")))
        if rows:
            body += table(words[area], ["WHAT", "NOW", "", "READ", ""], rows)
    if not sens:
        body += box("SITE SENSORS", e("No sensors report yet. Power, water and temperature readings appear here once sensor "
                                      "boards are added.", 3, P("dim")))
    faults = sum(int(v) for v in net["counts"].values())
    body += box("ARK NETWORK", kv([("Devices heard today", f"{net['seen_today']} of {net['total']}"), ("Device alerts", faults)])
                + "<br>" + btn("/os/network", "NETWORK"))
    due = [j for j in jobs if j["overdue"] or j["never_done"] or j["due_in_days"] <= 14]
    body += table("DUE SOON", ["JOB", "DUE"], [([j["name"], "never done" if j["never_done"] else
                                                (f"{-j['due_in_days']} d overdue" if j["overdue"] else f"in {j['due_in_days']} d")],
                                               j["overdue"]) for j in due], "Nothing due in the next two weeks.")
    body += table("LATEST EVENTS", ["WHEN", "", "WHAT"], [([x["at"], x["kind"], x["title"]], False) for x in evs[:5]])
    body += "<p>" + btn("/os/upkeep", "UPKEEP") + " " + btn("/os/events", "EVENTS") + " " + btn("/os/alerts", "OPEN ITEMS") + "</p>"
    return page(ctx, "ARK site", "ARK://site", body)


def upkeep(ctx: Ctx, jobs: list[dict[str, Any]], err: str | None) -> str:
    rows = []
    for j in jobs:
        due = "never done" if j["never_done"] else (f"{-j['due_in_days']} d overdue" if j["overdue"] else f"in {j['due_in_days']} d")
        act = ""
        if ctx.level in ("admin", "full", "open"):
            act = form(ctx, "/os/upkeep/done", f'<input type="hidden" name="job" value="{esc(j["id"])}">', "DONE", ask_name=True)
        rows.append(([j["name"], f"every {j['every_days']} d", j["last_done"] or "-", due, raw(act)], j["overdue"]))
    body = error(err) + table("UPKEEP", ["JOB", "HOW OFTEN", "LAST DONE", "DUE", ""], rows, "No upkeep jobs yet.")
    if ctx.level in ("admin", "open"):
        body += box("NEW JOB", form(ctx, "/os/upkeep/new", field("Job", "name", 16, 40) + field("Every (days)", "every", 4, 4),
                                    "ADD JOB", ask_name=True))
    body += "<p>" + btn("/os/site", "SITE") + "</p>"
    return page(ctx, "ARK upkeep", "ARK://upkeep", body, refresh=None)


def events(ctx: Ctx, evs: list[dict[str, Any]], err: str | None) -> str:
    body = error(err)
    if ctx.level in ("admin", "full", "open"):
        inner = (choice("", "kind", ["event", "repair"]) + field("What happened", "title", 22, 80) + "<br><br>"
                 + field("Equipment", "equipment", 12, 40) + field("Details", "text", 22, 2000) + "<br><br>")
        body += box("ADD TO THE LOG", form(ctx, "/os/events", inner, "ADD", ask_name=True))
    rows = [([x["at"], x["kind"], x["title"] + (f" ({x['equipment']})" if x["equipment"] else ""), x["who"]], False) for x in evs]
    notes = {i: x["text"] for i, x in enumerate(evs) if x["text"]}
    body += table("EVENTS AND REPAIRS", ["WHEN", "", "WHAT", "WHO"], rows, note_rows=notes)
    body += "<p>" + btn("/os/site", "SITE") + "</p>"
    return page(ctx, "ARK events", "ARK://events", body, refresh=None)


def network(ctx: Ctx, n: dict[str, Any]) -> str:
    rows, notes = [], {}
    for i, d in enumerate(n["devices"]):
        hot = d["worst"] is not None
        rows.append(([d["name"], d["role"], d["who"], "-" if d["battery"] is None else f"{d['battery']}%",
                      "-" if d["health"] is None else f"{d['health']}%", d["seen"]], hot))
        if hot:
            notes[i] = ", ".join(x.replace("_", " ") for x in d["alerts"])
    body = table(f"DEVICES = {n['seen_today']} of {n['total']} heard today", ["DEVICE", "ROLE", "WHO", "BATT", "WEAR", "SEEN"],
                 rows, "No devices yet. Pair one from the Command Center.", note_rows=notes)
    body += "<p>" + btn("/os/site", "SITE") + "</p>"
    return page(ctx, "ARK network", "ARK://network", body)


def daylog(ctx: Ctx, g: dict[str, Any], err: str | None = None) -> str:
    day = f"DAY {g['day']}" if g["day"] else "DAY -"
    marks = "&nbsp;&nbsp;".join("<strike>||||</strike>" if k == 5 else "|" * k for k in g["tally"])
    inner = f'{e(g["month"].upper(), 3, P("dim"))}<br>{f(marks, 6)}<br><br>'
    if not g["day_one"]:
        inner += e("Day 1 is not set yet. An admin sets it once.", 3, P("light")) + "<br><br>"
    inner += e("TODAY, SO FAR" if g["is_today"] else "THAT DAY", 3, P("dim"))
    inner += kv(g["facts"]) if g["facts"] else "<br>" + e("Nothing recorded yet.", 3, P("dim"))
    inner += "<br>" + e("NOTES", 3, P("dim")) + "<br>"
    inner += "".join(f'{e(n["at"] + " " + n["who"] + ":", 3, P("dim"))} {e(n["text"], 4, P("light"))}<br>' for n in g["notes"]) \
        or e("No notes.", 3, P("dim"))
    if g["since"]:
        inner += "<br>" + e("DAYS SINCE", 3, P("dim")) + kv(g["since"])
    body = error(err) + box(f"{day} = {g['weekday']} {g['date']}", inner)
    if g["is_today"] and ctx.level in ("admin", "full", "open"):
        body += form(ctx, "/os/log", field("Line", "text", 24, 280), "ADD A LINE", ask_name=True)
    nav = a(f"/os/log?day={g['prev']}", "< DAY BEFORE")
    if g["next"]:
        nav += f' {e("|", 4, P("dim"))} ' + a(f"/os/log?day={g['next']}", "DAY AFTER >")
    body += f"<p>{nav}</p>"
    return page(ctx, "ARK day log", "ARK://log", body, refresh=None)
