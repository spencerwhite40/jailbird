"""Phase 6 groundwork: versioned playbooks generated from the toolbox plan, the attended-only gate until a
recorded passing run, run history, test-log entries, and the MCP tools."""
import json

import pytest
from fastapi.testclient import TestClient

from jailbird_server import pairing, playbooks, security
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.tls import ensure_certs
from test_phase3 import enroll, pair


@pytest.fixture
def client(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    settings.log_runs_to_repo = False
    tok = _new_token(settings, "test")
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    c.headers["Authorization"] = f"Bearer {tok}"
    return c


def test_generate_version_gate_and_runs(settings, client):
    pb = client.post("/v1/admin/playbooks/generate", json={"target": "iPod4,1", "version": "6.1.6",
                                                           "host": "tower-windows"}).json()
    assert pb["version"] == 1 and pb["status"] == "untested" and not pb["unattended_allowed"]
    assert pb["key"].startswith("iPod4,1|") and pb["key"].endswith("|tower-windows")
    ph = pb["doc"]["phases"][0]
    assert ph["phase"] == "jailbreak" and ph["recipe"] and ph["steps"] and "fallback_ladder" in ph
    again = client.post("/v1/admin/playbooks/generate", json={"target": "iPod4,1", "version": "6.1.6",
                                                              "host": "tower-windows"}).json()
    assert again["unchanged"] and again["id"] == pb["id"]
    with pytest.raises(playbooks.PlaybookError):
        playbooks.assert_unattended_ok(settings, pb["id"])
    r = client.post(f"/v1/admin/playbooks/{pb['id']}/runs", json={"outcome": "failed", "notes": "Device not found in DFU"}).json()
    assert r["playbook_status"] == "untested" and not r["unattended_allowed"]
    assert client.post(f"/v1/admin/playbooks/{pb['id']}/runs", json={"outcome": "maybe"}).status_code == 422
    r = client.post(f"/v1/admin/playbooks/{pb['id']}/runs", json={"outcome": "passed", "notes": "rear port"}).json()
    assert r["playbook_status"] == "tested" and r["unattended_allowed"]
    playbooks.assert_unattended_ok(settings, pb["id"])
    full = client.get(f"/v1/admin/playbooks/{pb['id']}").json()
    assert [x["outcome"] for x in full["runs"]] == ["failed", "passed"]
    lst = client.get("/v1/admin/playbooks", params={"identifier": "iPod4,1"}).json()
    assert lst[0]["runs"] == ["failed", "passed"] and "doc" not in lst[0]
    client.post(f"/v1/admin/playbooks/{pb['id']}/retire")
    with pytest.raises(playbooks.PlaybookError):
        playbooks.assert_unattended_ok(settings, pb["id"])


def test_changed_content_is_a_new_untested_version(settings, client, monkeypatch):
    first = client.post("/v1/admin/playbooks/generate", json={"target": "iPhone8,4", "version": "15.8.3"}).json()
    client.post(f"/v1/admin/playbooks/{first['id']}/runs", json={"outcome": "passed"})
    orig = playbooks._doc_from_plan
    monkeypatch.setattr(playbooks, "_doc_from_plan", lambda plan: {**orig(plan), "toolbox_changed": True})
    second = client.post("/v1/admin/playbooks/generate", json={"target": "iPhone8,4", "version": "15.8.3"}).json()
    assert second["version"] == 2 and second["status"] == "untested" and not second["unattended_allowed"]


def test_fleet_device_target_and_test_log(settings, client, tmp_path, monkeypatch):
    from jailbird_server import knowledge
    p = pair(client, client.headers["Authorization"].split()[1], name="se1")
    pairing.open_sealed(p["code"], "ab" * 16, enroll(client, p["code"], "ab" * 16, product_type="iPhone8,4",
                                                     os_version="15.8.3").json())
    pb = client.post("/v1/admin/playbooks/generate", json={"target": "se1"}).json()
    assert pb["key"].startswith("iPhone8,4|")
    fake_repo = tmp_path / "repo"
    (fake_repo / "toolbox" / "hosts").mkdir(parents=True)
    monkeypatch.setattr(knowledge, "repo_root", lambda: fake_repo)
    out = playbooks.record_run(settings, pb["id"], "partial", device="se1", notes="needed a second try")
    entry = json.loads((fake_repo / "toolbox" / "hosts" / "test_log.jsonl").read_text().splitlines()[-1])
    assert entry["device"] == "iPhone8,4" and entry["result"] == "partial" and entry["fleet_device"] and out["test_log"]


def test_mcp_playbook_tools(settings, client):
    import asyncio
    from jailbird_server import mcp_server as m
    m.backend._client = client
    names = {t.name for t in asyncio.run(m.mcp.list_tools())}
    assert {"jb_playbook", "jb_playbooks", "jb_record_run"} <= names
    pb = m.jb_playbook("iPod4,1", "6.1.6", host="tower-windows")
    assert m.jb_record_run(pb["id"], "passed")["unattended_allowed"]
    assert m.jb_playbooks("iPod4,1")[0]["status"] == "tested"
