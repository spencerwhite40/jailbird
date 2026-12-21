"""archive.fill: GitHub release assets checked against the published digest; IPSW fill with a byte budget."""
import hashlib
import time

import httpx

import test_firmware as tf
from jailbird_server import vault
from jailbird_server.archive import Archiver
from jailbird_server.firmware import Firmware

A = b"tool v1" * 1000
B = b"tool v2" * 900


def gh(req):
    if req.url.path == "/repos/dev/tool/releases":
        return httpx.Response(200, json=[
            {"tag_name": "v2", "assets": [{"name": "tool.ipa", "size": len(B), "digest": "sha256:" + hashlib.sha256(B).hexdigest(),
                                           "browser_download_url": "https://dl.test/v2/tool.ipa"}]},
            {"tag_name": "v1", "assets": [{"name": "tool.ipa", "size": len(A), "browser_download_url": "https://dl.test/v1/tool.ipa"},
                                          {"name": "bad.zip", "size": 3, "digest": "sha256:" + "0" * 64,
                                           "browser_download_url": "https://dl.test/v1/bad.zip"}]}])
    if req.url.path.startswith("/repos/"):
        return httpx.Response(404, json={})
    return httpx.Response(200, content={"/v2/tool.ipa": B, "/v1/tool.ipa": A, "/v1/bad.zip": b"xyz"}[req.url.path])


def wait(a, jid):
    for _ in range(300):
        if a.jobs[jid]["state"] != "running":
            return a.jobs[jid]
        time.sleep(0.02)
    raise AssertionError


def test_github_every_version(settings):
    a = Archiver(settings, None, lambda: httpx.Client(transport=httpx.MockTransport(gh)), api="https://api.test")
    dry = wait(a, a.start("github", ["dev/tool", "gone/repo"])["id"])
    assert dry["planned_files"] == 3 and dry["missing_targets"] == ["gone/repo"] and not vault.catalog(settings)
    real = wait(a, a.start("github", ["dev/tool"], dry_run=False)["id"])
    assert real["stored"] == 2 and real["failed"][0]["why"].startswith("sha256 differs")
    cat = vault.catalog(settings)
    assert cat[hashlib.sha256(B).hexdigest()]["verified_by"] == "GitHub asset digest"
    assert cat[hashlib.sha256(A).hexdigest()]["names"] == ["dev__tool__v1__tool.ipa"]
    again = wait(a, a.start("github", ["dev/tool"], dry_run=False)["id"])
    assert again["stored"] == 0 and again["already"] == 2
    assert wait(a, a.start("github", ["dev/tool"], dry_run=False, max_gb=1e-9)["id"]).get("stopped_at_budget")


def test_ipsw_fill(settings):
    fw = Firmware(settings, tf.factory)
    a = Archiver(settings, fw)
    dry = wait(a, a.start("ipsw", ["iPod4,1"])["id"])
    assert dry["planned_files"] == 2
    real = wait(a, a.start("ipsw", ["iPod4,1"], dry_run=False)["id"])
    assert real["stored"] == 1 and "SHA-1" in real["failed"][0]["why"]        # the mock's 6.1.5 hash is wrong
    assert wait(a, a.start("ipsw", ["iPod4,1"], dry_run=False)["id"])["already"] == 1
