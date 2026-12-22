"""ARKOS pages at the Basic level.

Rules for this file (docs/ARKOS.md, "Levels"): HTML 4 only. Layout with tables, colour with bgcolor and <font>,
no <script>, no <style>, no CSS layout, no web fonts, no images. Every page must read correctly in a browser from
2010 and in a text browser. Every value that came from a person or a device goes through esc().
The richer levels are added on top later; they never replace this one.
"""
from __future__ import annotations

from html import escape as esc
from typing import Any

BG, FG, DIM, LIGHT = "#050906", "#33FF66", "#1FBE4E", "#B4FFC4"
FACE = "Courier New, Courier, monospace"


def _font(text: str, size: int = 4, color: str = FG) -> str:
    return f'<font face="{FACE}" size="{size}" color="{color}">{text}</font>'


def page(title: str, crumb: str, right: str, body: str, refresh: int | None = 60) -> str:
    meta = f'<meta http-equiv="refresh" content="{refresh}">' if refresh else ""
    return (
        '<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">\n'
        f'<html><head><meta http-equiv="Content-Type" content="text/html; charset=utf-8">{meta}'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{esc(title)}</title></head>\n"
        f'<body bgcolor="{BG}" text="{FG}" link="{LIGHT}" vlink="{LIGHT}" alink="#FFFFFF">\n'
        f'<table width="100%" border="0" cellpadding="4" cellspacing="0"><tr><td align="left">{_font(esc(crumb), 3, DIM)}</td>'
        f'<td align="right">{_font(right, 3, DIM)}</td></tr></table>\n{body}\n</body></html>\n'
    )


def panel(title: str, state: str, line: str, href: str | None, alert: bool = False, dim: bool = False) -> str:
    bg = LIGHT if alert else BG
    fg = "#000000" if alert else (DIM if dim else FG)
    sub = "#000000" if alert else (DIM if dim else LIGHT)
    head = _font(esc(title), 3, "#000000" if alert else DIM)
    big = _font(esc(state), 6, fg)
    if href and not dim:
        big = f'<a href="{esc(href)}">{big}</a>'
    return (f'<table width="100%" border="1" bordercolor="{DIM if dim else FG}" cellpadding="8" cellspacing="0">'
            f'<tr><td bgcolor="{bg}">{head}<br>{big}<br>{_font(esc(line), 3, sub)}</td></tr></table>'
            f'<table border="0" cellpadding="0" cellspacing="0"><tr><td height="6"></td></tr></table>\n')


def _day(h: dict[str, Any]) -> str:
    return f"DAY {h['day']}" if h.get("day") else "DAY -"


def home(h: dict[str, Any]) -> str:
    built = {"site": panel("SITE", h["site"]["state"], h["site"]["line"], "/os/network", alert=h["site"]["alert"])}
    names = {"people": "PEOPLE", "messages": "MESSAGES", "stores": "STORES", "ask": "ASK"}
    body = ""
    for key in ("people", "messages", "site", "stores", "ask"):
        body += built.get(key) or panel(names[key], "not set up", "coming in a later build", None, dim=True)
    n = h["notes_today"]
    body += panel("DAY LOG", _day(h), f"{h['weekday']} {h['date']} - {n} note" + ("" if n == 1 else "s") + " today", "/os/log")
    right = f'<a href="/os/log">{_font(esc(_day(h)), 3, LIGHT)}</a>'
    return page(f"{h['site_name']} home", "ARK://home", right, body)


def _cell(text: str, color: str = FG, align: str = "left") -> str:
    return f'<td align="{align}">{_font(esc(str(text)), 3, color)}</td>'


def network(n: dict[str, Any], day: str) -> str:
    head = "".join(_cell(c, DIM) for c in ("DEVICE", "ROLE", "WHO", "BATT", "WEAR", "SEEN"))
    rows = ""
    for d in n["devices"]:
        alert = d["worst"] is not None
        c = "#000000" if alert else FG
        bg = f' bgcolor="{LIGHT}"' if alert else ""
        batt = "-" if d["battery"] is None else f"{d['battery']}%"
        wear = "-" if d["health"] is None else f"{d['health']}%"
        rows += (f"<tr{bg}>" + _cell(d["name"], c) + _cell(d["role"], c) + _cell(d["who"], c) + _cell(batt, c)
                 + _cell(wear, c) + _cell(d["seen"], c) + "</tr>")
        if alert:
            rows += f'<tr bgcolor="{LIGHT}"><td colspan="6">{_font(esc(", ".join(a.replace("_", " ") for a in d["alerts"])), 3, "#000000")}</td></tr>'
    if not n["devices"]:
        rows = f'<tr><td colspan="6">{_font("No devices yet. Pair one from the Command Center.", 3, LIGHT)}</td></tr>'
    title = f"DEVICES = {n['seen_today']} of {n['total']} heard today"
    body = (f'<table width="100%" border="1" bordercolor="{FG}" cellpadding="6" cellspacing="0">'
            f'<tr><td colspan="6" bgcolor="#125C28">{_font(esc(title), 4, LIGHT)}</td></tr><tr>{head}</tr>{rows}</table>'
            f'<p>{_font("[ ", 4, DIM)}<a href="/os/">{_font("HOME", 4, LIGHT)}</a>{_font(" ]", 4, DIM)}</p>')
    return page("ARK network", "ARK://network", esc(day), body)


def daylog(g: dict[str, Any], error: str | None = None) -> str:
    day = f"DAY {g['day']}" if g["day"] else "DAY -"
    marks = "&nbsp;&nbsp;".join("<strike>||||</strike>" if k == 5 else "|" * k for k in g["tally"])
    out = (f'<table width="100%" border="1" bordercolor="{FG}" cellpadding="8" cellspacing="0">'
           f'<tr><td bgcolor="#125C28">{_font(esc(f"{day} = {g['weekday']} {g['date']}"), 4, LIGHT)}</td></tr>'
           f'<tr><td>{_font(esc(g["month"].upper()), 3, DIM)}<br>{_font(marks, 6)}</td></tr>')
    if not g["day_one"]:
        out += f'<tr><td>{_font("Day 1 is not set yet. An admin sets it once.", 3, LIGHT)}</td></tr>'
    facts = "".join(f"<tr>{_cell(k, LIGHT)}{_cell(v, FG, 'right')}</tr>" for k, v in g["facts"]) \
        or f'<tr><td>{_font("Nothing recorded yet.", 3, DIM)}</td></tr>'
    out += (f'<tr><td>{_font("TODAY, SO FAR" if g["is_today"] else "THAT DAY", 3, DIM)}'
            f'<table width="100%" border="0" cellpadding="2" cellspacing="0">{facts}</table></td></tr>')
    notes = "".join(f'{_font(esc(n["at"] + " " + n["who"] + ":"), 3, DIM)} {_font(esc(n["text"]), 4, LIGHT)}<br>' for n in g["notes"]) \
        or _font("No notes.", 3, DIM)
    out += f'<tr><td>{_font("NOTES", 3, DIM)}<br>{notes}</td></tr>'
    if g["since"]:
        since = "".join(f"<tr>{_cell(k, LIGHT)}{_cell(v, FG, 'right')}</tr>" for k, v in g["since"])
        out += (f'<tr><td>{_font("DAYS SINCE", 3, DIM)}'
                f'<table width="100%" border="0" cellpadding="2" cellspacing="0">{since}</table></td></tr>')
    out += "</table>"
    if g["is_today"]:
        if error:
            out += f"<p>{_font(esc(error), 4, LIGHT)}</p>"
        out += ('<form method="post" action="/os/log"><p>'
                f'{_font("Name", 3, DIM)} <input type="text" name="who" size="10" maxlength="24"> '
                f'{_font("Line", 3, DIM)} <input type="text" name="text" size="24" maxlength="280"> '
                '<input type="submit" value="ADD A LINE"></p></form>')
    nav = f'<a href="/os/log?day={esc(g["prev"])}">{_font("&lt; DAY BEFORE", 4, LIGHT)}</a>'
    if g["next"]:
        nav += f' {_font("|", 4, DIM)} <a href="/os/log?day={esc(g["next"])}">{_font("DAY AFTER &gt;", 4, LIGHT)}</a>'
    out += f'<p>{nav} {_font("|", 4, DIM)} <a href="/os/">{_font("HOME", 4, LIGHT)}</a></p>'
    return page("ARK day log", "ARK://log", esc(day), out, refresh=None)
