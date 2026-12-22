"""Shared by the ARKOS tests."""
import re

from fastapi.testclient import TestClient

from jailbird_server.app import create_app

LAN = ("192.168.1.50", 50000)
# What the Basic level may never contain (docs/ARKOS.md): a 2010 browser must draw every page.
BANNED = ("<script", "<style", "style=", "display:", "@font-face", "<img", "<link", "onclick", "http://", "https://")
FORM = {"Content-Type": "application/x-www-form-urlencoded"}


def client(settings, listener="https", addr=LAN):
    return TestClient(create_app(settings, listener), client=addr, follow_redirects=False)


def key(c, path="/os/talk/ALL"):
    """The hidden form key of the signed-in person, read off a page the way a browser would send it back."""
    m = re.search(r'name="k" value="([0-9a-f]+)"', c.get(path).text)
    return m.group(1) if m else ""


def sign_in(c, name, pin=""):
    r = c.post("/os/signin", data={"name": name, "pin": pin})
    assert r.status_code == 303, r.text[-300:]
    return c


def post(c, path, **fields):
    fields.setdefault("k", key(c))
    return c.post(path, data=fields)


def assert_basic(text, where=""):
    low = text.lower()
    assert low.startswith("<!doctype html public"), where
    for banned in BANNED:
        assert banned not in low, (where, banned)
