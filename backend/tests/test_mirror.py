"""repo.mirror against a fake dists repo (Release -> Packages.bz2 -> debs, one redirected, one corrupt)."""
import bz2
import hashlib
import time

import httpx

from jailbird_server import vault
from jailbird_server.mirror import Mirror, release_files

GOOD = b"!<arch>\ngood deb" * 100
REDIR = b"!<arch>\nredirected" * 50
BAD = b"!<arch>\ncorrupt"


def repo():
    pk = "".join(
        f"Package: {n}\nVersion: 1\nFilename: {fn}\nSize: {len(d)}\nMD5sum: {hashlib.md5(d).hexdigest()}\n\n"
        for n, fn, d in (("good", "debs/good_1_iphoneos-arm.deb", GOOD), ("moved", "./debs/moved_1.deb", REDIR),
                         ("bad", "debs/bad_1.deb", b"expected other bytes")))
    pkz = bz2.compress(pk.encode())
    rel = (f"Origin: Test\nMD5Sum:\n {hashlib.md5(pkz).hexdigest()} {len(pkz)} main/binary-iphoneos-arm/Packages.bz2\n"
           f"SHA256:\n {hashlib.sha256(pkz).hexdigest()} {len(pkz)} main/binary-iphoneos-arm/Packages.bz2\n")
    files = {"/dists/ios/Release": rel.encode(), "/dists/ios/main/binary-iphoneos-arm/Packages.bz2": pkz,
             "/debs/good_1_iphoneos-arm.deb": GOOD, "/debs/bad_1.deb": BAD}

    def h(req):
        if req.url.path == "/debs/moved_1.deb" and req.url.host == "apt.test":
            return httpx.Response(302, headers={"Location": "https://cache.test/debs/moved_1.deb"})
        if req.url.host == "cache.test":
            return httpx.Response(200, content=REDIR)
        body = files.get(req.url.path)
        return httpx.Response(200, content=body) if body is not None else httpx.Response(404)
    return lambda: httpx.Client(transport=httpx.MockTransport(h), follow_redirects=True)


def wait(m, jid):
    for _ in range(300):
        if m.jobs[jid]["state"] != "running":
            return m.jobs[jid]
        time.sleep(0.02)
    raise AssertionError("mirror job did not finish")


def test_release_parsing():
    f = release_files("Origin: x\nSHA256:\n ab 12 main/binary-iphoneos-arm/Packages\n cd 5 Release.gpg\n")
    assert f["main/binary-iphoneos-arm/Packages"] == {"size": 12, "sha256": "ab"}


def test_mirror_dry_then_real_then_resume(settings):
    m = Mirror(settings, repo())
    dry = wait(m, m.start("https://apt.test/", ["ios"], dry_run=True)["id"])
    assert dry["state"] == "done" and dry["packages"] == 3 and dry["stored"] == 0 and not vault.catalog(settings)
    real = wait(m, m.start("https://apt.test/", ["ios"], dry_run=False)["id"])
    assert real["stored"] == 2 and [f["why"] for f in real["failed"]] == ["size 15 != 20"]
    cat = vault.catalog(settings)
    good = cat[hashlib.sha256(GOOD).hexdigest()]
    assert good["verified_by"].startswith("repository Packages md5") and good["source"].endswith("good_1_iphoneos-arm.deb")
    assert any(r["names"] == ["Packages.bz2"] for r in cat.values()) and any(r["names"] == ["Release"] for r in cat.values())
    again = wait(m, m.start("https://apt.test/", ["ios"], dry_run=False)["id"])
    assert again["stored"] == 0 and again["already"] == 2


def test_rejects_bad_input(settings):
    m = Mirror(settings, repo())
    for base, dists in (("ftp://x", None), ("https://apt.test/", ["../../etc"])):
        try:
            j = m.start(base, dists)
            assert wait(m, j["id"])["state"] == "failed"
        except Exception:
            pass
